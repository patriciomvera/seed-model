"""Build browser fixtures only from the two declared engineering smoke bundles."""
from .run import config,HERE,read,cells
from .render import page,slim


def build():
    c=config();c['horizon']=128;views=HERE/'engineering_smoke'/'views';views.mkdir(exist_ok=True)
    for i in range(2):
        records={cell:read(HERE/'engineering_smoke'/f'{i:03d}_{cell}.json.gz') for cell in cells(c)}
        content=page(c,f'{i:03d}',{cell:slim(r) for cell,r in records.items()},'engineering fixture only')
        (views/f'case_{i:03d}.html').write_text(content,encoding='utf-8')
    (views/'synchronized.html').write_text('''<!doctype html><html><select id="case"><option>000</option><option>001</option></select><iframe id="player" src="case_000.html"></iframe><script>document.querySelector('#case').onchange=e=>document.querySelector('#player').src='case_'+e.target.value+'.html';</script></html>''',encoding='utf-8')


if __name__=='__main__':build()
