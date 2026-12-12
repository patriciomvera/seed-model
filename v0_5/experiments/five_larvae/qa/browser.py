"""Open the local replay in headless Edge and exercise its native controls."""

import argparse
import base64
import gzip
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from time import sleep
from urllib.request import urlopen

import websocket


class Browser:
    def __init__(self, socket):
        self.socket = socket
        self.serial = 0
        self.errors = []

    def call(self, method, **params):
        self.serial += 1
        self.socket.send(json.dumps({'id': self.serial, 'method': method, 'params': params}))
        while True:
            msg = json.loads(self.socket.recv())
            if (msg.get('method') == 'Runtime.exceptionThrown' or
                (msg.get('method') == 'Log.entryAdded' and msg['params']['entry']['level'] == 'error') or
                (msg.get('method') == 'Runtime.consoleAPICalled' and msg['params']['type'] == 'error')):
                self.errors.append(msg)
            if msg.get('id') == self.serial:
                assert 'error' not in msg, msg
                return msg['result']

    def js(self, expression):
        result = self.call('Runtime.evaluate', expression=expression, returnByValue=True)
        assert 'exceptionDetails' not in result, result
        return result['result'].get('value')

    def click(self, selector):
        x, y = self.js(f"(()=>{{const b=document.querySelector({selector!r}).getBoundingClientRect();"
                       "return [b.x+b.width/2,b.y+b.height/2]})()")
        for phase in ('mousePressed', 'mouseReleased'):
            self.call('Input.dispatchMouseEvent', type=phase, x=x, y=y, button='left', clickCount=1)

    def key(self, selector, key, code):
        self.js(f'document.querySelector({selector!r}).focus()')
        for phase in ('rawKeyDown', 'keyUp'):
            self.call('Input.dispatchKeyEvent', type=phase, key=key, windowsVirtualKeyCode=code)

    def change(self, selector, value, event):
        self.js(f"(()=>{{const e=document.querySelector({selector!r});e.value={json.dumps(value)};"
                f"e.dispatchEvent(new Event({event!r},{{bubbles:true}}));}})()")

    def screenshot(self, path):
        self.js('window.scrollTo(0,0)')
        result = self.call('Page.captureScreenshot', format='png', fromSurface=True)
        path.write_bytes(base64.b64decode(result['data']))


def wait_for(predicate):
    for _ in range(120):
        result = predicate()
        if result:
            return result
        sleep(.10)
    raise RuntimeError('Browser did not reach expected state')


def inspect(browser, output):
    traces = json.loads(gzip.decompress((output / 'traces.json.gz').read_bytes()))
    browser.call('Page.enable')
    browser.call('Runtime.enable')
    browser.call('Log.enable')
    browser.call('Emulation.setDeviceMetricsOverride', width=1440, height=1050, deviceScaleFactor=1, mobile=False)
    browser.call('Page.navigate', url=(output / 'playback.html').as_uri())
    wait_for(lambda: browser.js("document.readyState==='complete' && document.querySelectorAll('#case option').length===4"))
    assert browser.js("el('case').value==='000' && step===0")
    layout = browser.js("Array.from(document.querySelectorAll('canvas'), c=>{const b=c.getBoundingClientRect();"
                        "return [b.left,b.right,b.height,c.getContext('2d').getImageData(0,0,600,500).data.some(x=>x)];})")
    assert len(layout) == 2 and 0 <= layout[0][0] < layout[0][1] < layout[1][0] < layout[1][1] <= 1440
    assert all(h > 250 and painted for _, _, h, painted in layout)

    def status():
        return browser.js("[el('case').value,step,...arms.map(a=>el('status'+a).textContent),...arms.map(a=>el('prey'+a).textContent)]")

    browser.change('#time', 2, 'input')
    ordinary = []
    for tick in (2, 3, 4):
        current = status()
        assert current[:2] == ['000', tick] and all('5 alive' in line for line in current[2:4])
        assert all(not any(traces[f'000-{a}']['frames'][tick][k] for k in ('claims', 'contacts')) for a in 'BC')
        ordinary.append(current)
        if tick < 4:
            browser.click('#step')
    browser.screenshot(output / 'qa-ordinary.png')
    browser.click('#back')
    assert status()[1] == 3
    browser.change('#time', 25, 'input')
    with_trails = browser.js("el('canvasC').toDataURL()")
    browser.click('#trails')
    assert browser.js("!el('trails').checked") and browser.js("el('canvasC').toDataURL()") != with_trails
    browser.click('#trails')
    browser.screenshot(output / 'qa-contact.png')
    browser.click('#play')
    wait_for(lambda: status()[1] >= 30)
    browser.click('#play')
    end = status()[1]
    sleep(.2)
    assert status()[1] == end and browser.js("el('play').textContent==='Play'")

    event_checks = []
    terminal_checks = []
    captured = False
    split = False
    for case_index in range(4):
        ident = f'{case_index:03d}'
        browser.change('#case', ident, 'change')
        assert status()[:2] == [ident, 0]
        if not split:
            split_step = browser.js("current().arms.B.frames.findIndex((b,i)=>i>0 && arms.some(a=>"
                                    "current().arms[a].frames[i].groups.map(x=>x.length).sort().join() === '2,3'))")
            if split_step > 0:
                browser.change('#time', split_step, 'input')
                assert any('groups 3+2' in line for line in status()[2:4])
                split = status()
                browser.screenshot(output / 'qa-split.png')
        count = browser.js('events.length')
        if count:
            browser.change('#capture', '0', 'change')
            event = status()
            body = browser.js('events[0]')
            assert event[1] == body['step'] and any(f"ID {body['winner']} caught" in line for line in event[4:])
            assert browser.js("el('captureNote').textContent.includes('Consecutive nearby')")
            browser.click('#after')
            assert status()[1] == min(body['step'] + 8, 1024)
            if not captured:
                browser.change('#capture', '0', 'change')
                browser.screenshot(output / 'qa-capture.png')
                captured = True
            event_checks.append({'case': ident, 'indexed': count, 'first': body, 'status': event})
        else:
            assert browser.js("el('capture').options[0].text==='No nearby captures'")
            event_checks.append({'case': ident, 'indexed': 0})
        browser.key('#time', 'End', 35)
        assert status()[1] == 1024
        for arm in ('B', 'C'):
            raw = traces[f'{ident}-{arm}']['frames']
            actual = browser.js(f"Array.from(el('stats{arm}').children,x=>x.innerText)")
            assert len(actual) == 5
            for i, (line, body) in enumerate(zip(actual, raw[-1]['bodies'])):
                claims = sum(c['winner'] == i for f in raw[1:] for c in f['claims'])
                labels = line.splitlines()
                reserve = float(labels[1].removeprefix('Reserve '))
                assert labels[0] == f'ID {i+1}' and labels[2] == f'Captures {claims}'
                assert abs(reserve - body[3]) <= .000501
                assert ('Exhausted' in line) == (not body[4])
        terminal_checks.append(status())
    assert not browser.errors, browser.errors
    return {'ordinary': ordinary, 'split': split, 'captures': event_checks, 'terminal': terminal_checks,
            'checked': ['layout and canvas paint', 'deterministic default', 'step and scrub', 'play/pause',
                        'trail toggle', 'capture jump and follow-up', '40 terminal cells vs raw traces'], 'browser_errors': 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--edge', type=Path, default=Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'))
    args = parser.parse_args()
    output = args.output.resolve()
    with TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        process = subprocess.Popen([str(args.edge), '--headless=new', '--disable-gpu', '--no-first-run',
                                    '--remote-debugging-port=0', f'--user-data-dir={temp}', 'about:blank'],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            port_file = Path(temp) / 'DevToolsActivePort'
            wait_for(port_file.exists)
            port = port_file.read_text().splitlines()[0]

            def endpoint(path):
                with urlopen(f'http://127.0.0.1:{port}{path}', timeout=10) as response:
                    return json.load(response)

            tab = next(t for t in endpoint('/json/list') if t['type'] == 'page')
            socket = websocket.create_connection(tab['webSocketDebuggerUrl'], timeout=20, suppress_origin=True)
            try:
                report = {'browser': endpoint('/json/version')['Browser'], **inspect(Browser(socket), output)}
            finally:
                socket.close()
            (output / 'browser-qa.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
            print(json.dumps(report, indent=2))
        finally:
            process.terminate()
            process.wait(timeout=10)


if __name__ == '__main__':
    main()
