"""Bounded per-case synchronized views, matched solitary overlay and dyadic traces."""
import json
from .run import collect, read, scene, make_case
from v0_4.experiments.exp_001_shared_world_pilot.corrected.render import HTML, svg_panel

EXTRA = r'''<section class="panel"><h2>Matched A1/A2 independent-path overlay</h2><canvas id="overlay" width="700" height="540"></canvas><pre id="overlay-text"></pre></section>
<section class="panel"><h2>Observer dyadic traces · B/C</h2><canvas id="dyadic" width="700" height="540"></canvas><pre id="dyadic-text"></pre></section>
<script>const OBS=__OBS__;const STARTS=__STARTS__;
function observerDraw(){let t=Number(document.querySelector('#time').value),id=document.querySelector('#case').value;
const w1=DATA.find(w=>w.case_id===id&&w.condition==='A1'),w2=DATA.find(w=>w.case_id===id&&w.condition==='A2');
const ctx=document.querySelector('#overlay').getContext('2d'),pt=p=>[30+p[0]*50,30+(10-p[1])*36];ctx.clearRect(0,0,700,540);ctx.strokeStyle='#bbc';ctx.strokeRect(30,30,600,360);
for(const [i,w] of [w1,w2].entries()){ctx.strokeStyle=i?'#ba477b':'#276db2';ctx.beginPath();let [sx,sy]=pt(STARTS[id][i]);ctx.moveTo(sx,sy);for(let j=0;j<t;j++){const [x,y]=pt(w.trace[j].organisms[0].pose);ctx.lineTo(x,y)}ctx.stroke();const o=w.trace[t-1].organisms[0];if(!o.terminal){const [x,y]=pt(o.pose);ctx.beginPath();ctx.arc(x,y,5,0,2*Math.PI);ctx.fillStyle=ctx.strokeStyle;ctx.fill()}}
const ar=OBS[id].A_overlay[t-1];document.querySelector('#overlay-text').textContent='t='+t+'; independent consumption, no pair contact; descriptive reference only.\n'+(ar.eligible?'separation='+ar.separation.toFixed(3)+' L; heading cosine='+ar.heading_cosine.toFixed(3)+'; realized alignment='+(ar.movement_alignment===null?'undefined (stationary)':ar.movement_alignment.toFixed(3)):'joint-alive overlay unavailable');
const dc=document.querySelector('#dyadic').getContext('2d');dc.clearRect(0,0,700,540);dc.font='13px system-ui';
for(const [k,key] of ['separation','heading_cosine','movement_alignment'].entries()){let top=35+k*150;dc.fillStyle='#333';dc.fillText(key+(k?' [-1,1]':' [0,15 L]')+' · gray = first 128 transitions',30,top-10);dc.fillStyle='#eef1f3';dc.fillRect(30,top,600*128/1024,110);dc.strokeStyle='#ccc';dc.strokeRect(30,top,600,110);
for(const [j,cond] of ['B','C'].entries()){dc.strokeStyle=j?'#bd477b':'#276db2';dc.beginPath();let pen=false;for(let s=0;s<t;s++){let v=OBS[id][cond][s][key];if(v===null){pen=false;continue}const x=30+s*600/1023,y=top+110-(k?(v+1)/2:v/15)*110;pen?dc.lineTo(x,y):dc.moveTo(x,y);pen=true}dc.stroke()}dc.strokeStyle='#222';dc.beginPath();dc.moveTo(30+(t-1)*600/1023,top);dc.lineTo(30+(t-1)*600/1023,top+110);dc.stroke()}
document.querySelector('#dyadic-text').textContent=['B','C'].map(cond=>{const r=OBS[id][cond][t-1],early=OBS[id][cond].slice(0,128).filter(r=>r.eligible),moving=early.filter(r=>r.both_moving),free=early.filter(r=>!r.pair_contact);return cond+' t='+t+': '+(r.eligible?'distance='+r.separation.toFixed(3)+' L; heading='+r.heading_cosine.toFixed(3)+'; movement='+(r.movement_alignment===null?'undefined':r.movement_alignment.toFixed(3)):'joint-alive observation unavailable')+'\nearly moving/eligible='+moving.length+'/'+early.length+'; contact-free moving/eligible='+free.filter(r=>r.both_moving).length+'/'+free.length+'; current contact='+r.pair_contact+'; exposure='+r.exposure_rays.join(',')}).join('\n\n');}
document.querySelector('#time').addEventListener('input',observerDraw);document.querySelector('#case').addEventListener('change',observerDraw);setInterval(observerDraw,80);observerDraw();</script>'''


def page(slim, analysis, body, obs, starts):
    html = HTML.replace('Corrected EXP-001', 'EXP-002 evaluation')
    html = html.replace('__DATA__', json.dumps(slim, separators=(',', ':')))
    html = html.replace('__REPS__', json.dumps(analysis['representatives'])).replace('__BODY__', json.dumps(body))
    extra = EXTRA.replace('__OBS__', json.dumps(obs, separators=(',', ':'))).replace('__STARTS__', json.dumps(starts))
    # Append extra panels to the existing grid after its four simulation panels initialize.
    html = html.replace('</html>', extra+'</html>')
    html = html.replace('<section class="panel"><h2>Matched', '<div class="grid"><section class="panel"><h2>Matched')
    html = html.replace('<script>const OBS=', '</div><script>const OBS=')
    return html


def render():
    c, frozen, root, records = collect(); a = read(root/'analysis.json'); obs = read(root/'observer_traces.json.gz')
    views = root/'views'; views.mkdir(exist_ok=True)
    cases = read(root.parents[1]/'case_manifest.json')['cases']; by_id = {case['case_id']: case for case in cases}
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1240" height="{40+348*c["cases"]}"><style>text{{font:12px sans-serif}}</style><text x="12" y="24">EXP-002 · all {c["cases"]} matched bundles · paths and energy timelines</text>']
    grouped = {}
    for n, record in enumerate(records):
        sc, _ = scene(c, by_id[record['case_id']]); parts.append(svg_panel(record, 10+(n%4)*305, 40+(n//4)*348, sc))
        rows = [{'organisms': [{k: o.get(k) for k in ('pose','energy','terminal','mode','authority','issued','fed_ids','contact','exposure_rays')}
                               for o in row['organisms']], 'prey_after': row['prey_after']} for row in record['trace']]
        grouped.setdefault(record['case_id'], []).append({'case_id': record['case_id'], 'condition': record['condition'],
            'roles': record['roles'], 'trace': rows, 'objects': [o.vertices for o in sc.world.objects]})
    (views/'overview.svg').write_text(''.join(parts)+'</svg>', encoding='utf-8', newline='\n')
    selected = set(a['representatives'].values()); detailed = []
    for cid, slim in grouped.items():
        content = page(slim, a, sc.body.local_vertices(), {cid: obs[cid]}, {cid: by_id[cid]['poses']})
        (views/f'case_{cid}.html').write_text(content, encoding='utf-8', newline='\n')
        if cid in selected: detailed.extend(slim)
    (views/'representatives.html').write_text(page(detailed, a, sc.body.local_vertices(),
        {cid: obs[cid] for cid in selected}, {cid: by_id[cid]['poses'] for cid in selected}), encoding='utf-8', newline='\n')
    options = ''.join(f'<option value="{cid}">{cid}</option>' for cid in grouped)
    index = f'''<!doctype html><html lang="en"><meta charset="utf-8"><title>EXP-002 all-case playback</title>
<style>body{{font:16px system-ui;margin:12px}}iframe{{width:100%;height:2600px;border:0}}header{{position:sticky;top:0;background:white;padding:8px}}</style>
<header><h1>EXP-002 · {c['cases']} synchronized bundles</h1><label>Case <select id="case">{options}</select></label>
<a href="representatives.html">Declared detailed representatives</a> · <a href="overview.svg">All-case atlas</a>
<p>Each case has A1/A2/B/C synchronized controls, independent A overlay and observer-only dyadic traces.</p></header>
<iframe id="player" title="Synchronized case playback" src="case_000.html"></iframe>
<script>document.querySelector('#case').onchange=e=>document.querySelector('#player').src='case_'+e.target.value+'.html';</script></html>'''
    (views/'synchronized.html').write_text(index, encoding='utf-8', newline='\n')
    print(f'rendered {len(grouped)} self-contained cases, atlas and detailed representatives', flush=True)
