"""Synchronized two-arm playback from complete records; never reruns an organism."""
import json
from .run import collection,bundles,read
from v0_4.seed_model.embodiment import Body

HTML=r'''<!doctype html><html lang="en"><meta charset="utf-8"><title>EXP-004 contact-cost playback</title>
<style>body{font:14px system-ui;margin:16px;color:#182a36;background:#f3f6f8}header{background:#f3f6f8;position:sticky;top:0;padding:8px;z-index:1}.grid{display:grid;grid-template-columns:repeat(2,minmax(400px,1fr));gap:16px}.panel{padding:12px;background:white;border:1px solid #bcd;border-radius:8px}canvas{width:100%;height:auto}pre{font:12px monospace;white-space:pre-wrap;overflow-wrap:anywhere}button,select{margin:6px}</style>
<header><h1>EXP-004 · case __CASE__ · __LABEL__</h1><button id="play">Play / pause</button><label>Speed <select id="speed"><option value="1">1×</option><option value="4">4×</option><option value="16">16×</option></select></label><label>Completed transition <input id="time" type="range" min="1" max="__H__" value="1" style="width:40%"></label><b id="stamp"></b><p>World property K1: 1/64 per new octagon-contact episode; K0: zero. Object IDs, cost causes and all labels are observer-only. Discrete solver contact is not ingestion; speed is not biological time.</p></header>
<main class="grid"><section class="panel" data-arm="K0"><h2>K0</h2><canvas width="700" height="720"></canvas><pre></pre></section><section class="panel" data-arm="K1"><h2>K1</h2><canvas width="700" height="720"></canvas><pre></pre></section></main>
<script>const DATA=__DATA__,BODY=__BODY__,H=__H__;let playing=false;
function draw(){const t=Number(document.querySelector('#time').value);document.querySelector('#stamp').textContent='t='+t;
for(const panel of document.querySelectorAll('.panel')){const arm=panel.dataset.arm,w=DATA[arm],row=w.trace[t-1],ctx=panel.querySelector('canvas').getContext('2d'),pt=p=>[30+p[0]*50,30+(10-p[1])*50];ctx.clearRect(0,0,700,720);ctx.fillStyle='#f4f7f8';ctx.fillRect(30,30,600,500);ctx.strokeStyle='#bbc';ctx.strokeRect(30,30,600,500);
for(const o of w.geometry.objects){ctx.beginPath();o.vertices.forEach((p,j)=>{let[x,y]=pt(p);j?ctx.lineTo(x,y):ctx.moveTo(x,y)});ctx.closePath();ctx.fillStyle=o.episode_enabled?'#df9b40':'#888';ctx.fill();let[x,y]=pt(o.vertices[0]);ctx.font='12px system-ui';ctx.fillStyle='#555';ctx.fillText(o.object_id,x+8,y-8)}
for(let i=0;i<2;i++){const color=i?'#b6477b':'#276db2';ctx.strokeStyle=color;ctx.lineWidth=1.4;ctx.beginPath();for(let j=0;j<t;j++){let[x,y]=pt(w.trace[j].organisms[i].pose);j?ctx.lineTo(x,y):ctx.moveTo(x,y)}ctx.stroke();const own=row.organisms[i];if(!own.terminal){ctx.beginPath();BODY.forEach((p,j)=>{const q=own.pose;let[x,y]=pt([q[0]+Math.cos(q[2])*p[0]-Math.sin(q[2])*p[1],q[1]+Math.sin(q[2])*p[0]+Math.cos(q[2])*p[1]]);j?ctx.lineTo(x,y):ctx.moveTo(x,y)});ctx.closePath();ctx.fillStyle=color;ctx.fill()}
ctx.beginPath();w.trace.forEach((r,j)=>{let x=30+j*600/(H-1),y=630-r.organisms[i].energy*80;j?ctx.lineTo(x,y):ctx.moveTo(x,y)});ctx.stroke();for(let j=0;j<t;j++){const o=w.trace[j].organisms[i];if(o.fed_ids.length){ctx.fillStyle='#23823c';ctx.fillRect(30+j*600/(H-1),638+i*7,2,6)}if(o.contact_requests.length){ctx.fillStyle='#d66a00';ctx.fillRect(30+j*600/(H-1),658+i*7,3,6)}}}
for(const p of row.prey_after){let[x,y]=pt(p.position);ctx.beginPath();ctx.ellipse(x,y,2,1.2,0,0,2*Math.PI);ctx.fillStyle='#23823c';ctx.strokeStyle='#23823c';p.available?ctx.fill():ctx.stroke();ctx.fillText(p.id,x+5,y-5)}
ctx.strokeStyle='#333';ctx.beginPath();ctx.moveTo(30+(t-1)*600/(H-1),545);ctx.lineTo(30+(t-1)*600/(H-1),680);ctx.stroke();ctx.fillStyle='#333';ctx.fillText('Energy 0–1; green captures, orange episode starts; synchronized t=1..'+H,30,705);
panel.querySelector('pre').textContent=row.organisms.map((o,i)=>{const led=o.ledger,events=row.solver_events.filter(e=>e.role===i+1),starts=row.episode_starts.filter(e=>e.role===i+1),ends=row.episode_ends.filter(e=>e.role===i+1);return 'role '+(i+1)+': E='+o.energy.toFixed(6)+'; ordinary='+o.ordinary_mode+'; issued='+o.mode+'; authority='+o.authority+'\ncommand='+JSON.stringify(o.issued||null)+'; realized body motion='+JSON.stringify(o.body_motion||null)+'\nfood='+o.fed_ids.join(',')+'; offered='+o.offered_energy+'; absorbed='+o.absorbed_energy+'; cap loss='+led.cap_loss+'\nmetabolism requested/applied='+led.metabolic_requested+'/'+led.metabolic_applied+'; contact requested/applied='+led.contact_requested+'/'+led.contact_applied+'\nstarts='+starts.map(e=>e.episode_id).join(',')+'; endings='+ends.map(e=>e.episode_id+':'+e.ending).join(',')+'\nactive episodes='+Object.values(row.environment.latches[i]).filter(Boolean).map(e=>e.episode_id).join(',')+'; qualifying solver samples='+events.filter(e=>e.object_ids.length).length+'; pair rejection='+o.contact+'\nretrievals='+JSON.stringify(o.retrieval_hits??null)+'; selection='+JSON.stringify(o.selection_source??null)+'; candidate scores='+JSON.stringify(o.candidate_scores)+'\nselected local key='+JSON.stringify(o.selected_key??null)}).join('\n\n');}}
document.querySelector('#time').addEventListener('input',draw);document.querySelector('#play').onclick=()=>playing=!playing;setInterval(()=>{if(playing){const s=document.querySelector('#time');s.value=(Number(s.value)-1+Number(document.querySelector('#speed').value))%H+1;draw()}},100);draw();</script></html>'''


def page(c,cid,worlds,label):
    keys=('energy','terminal','pose','ordinary_mode','mode','authority','issued','body_motion','fed_ids','offered_energy','absorbed_energy','ledger','contact_requests','contact','retrieval_hits','selection_source','candidate_scores','selected_key')
    data={}
    for arm,r in worlds.items():
        data[arm]={'geometry':r['geometry'],'trace':[{**{k:row[k] for k in ('prey_after','episode_starts','episode_ends','environment')},
            'organisms':[{k:o.get(k) for k in keys} for o in row['organisms']],
            'solver_events':[{k:e[k] for k in ('role','object_ids','wall','pair')} for e in row['solver_events']]} for row in r['trace']]}
    return HTML.replace('__CASE__',cid).replace('__LABEL__',label).replace('__H__',str(c['horizon'])).replace('__DATA__',json.dumps(data,separators=(',',':'))).replace('__BODY__',json.dumps(Body(**c['body']).local_vertices()))


def atlas(worlds,c):
    parts=['<svg xmlns="http://www.w3.org/2000/svg" width="660" height="380"><style>text{font:12px sans-serif}</style>']
    for j,(arm,r) in enumerate(worlds.items()):
        parts.append(f'<g transform="translate({j*330},0)"><rect x="2" y="2" width="325" height="370" fill="white" stroke="#bbc"/><text x="15" y="22">Case {r["case_id"]} / {arm}</text>')
        def pt(p):return (15+p[0]*24,38+(10-p[1])*24)
        for o in r['geometry']['objects']:
            points=' '.join(f'{pt(p)[0]:.2f},{pt(p)[1]:.2f}' for p in o['vertices'])
            parts.append(f'<polygon points="{points}" fill="#c99b62"/>')
        for i,color in enumerate(('#276db2','#b6477b')):
            path=' '.join(f'{pt(row["organisms"][i]["pose"])[0]:.2f},{pt(row["organisms"][i]["pose"])[1]:.2f}' for row in r['trace'][::4] if not row['organisms'][i]['terminal'])
            en=' '.join(f'{15+(row["step"]-1)*288/(c["horizon"]-1):.2f},{340-row["organisms"][i]["energy"]*50:.2f}' for row in r['trace'][::4])
            parts.extend([f'<polyline points="{path}" fill="none" stroke="{color}"/>',f'<polyline points="{en}" fill="none" stroke="{color}"/>'])
        parts.append('<text x="15" y="362">Paths/energy every 4; full replay linked</text></g>')
    return ''.join(parts)+'</svg>'


def render():
    c,m,f,root=collection(); a=read(root/'analysis.json'); views=root/'views'; views.mkdir(exist_ok=True)
    representatives={v:k for k,v in a['representatives'].items()}; links=[]
    for case,worlds in bundles():
        cid=case['case_id']; label=representatives.get(cid,'all-case coverage')
        (views/f'case_{cid}.html').write_text(page(c,cid,worlds,label),encoding='utf-8',newline='\n')
        (views/f'atlas_{cid}.svg').write_text(atlas(worlds,c),encoding='utf-8',newline='\n')
        links.append(f'<section><h2><a href="case_{cid}.html">Case {cid}: {label}</a></h2><img src="atlas_{cid}.svg" alt="Matched K0/K1 trajectories and energy" loading="lazy"></section>')
    rep=' '.join(f'<a href="case_{cid}.html">{label}: {cid}</a>' for label,cid in a['representatives'].items())
    (views/'overview.html').write_text('<!doctype html><html lang="en"><meta charset="utf-8"><title>EXP-004 overview</title><h1>All 32 matched K0/K1 cases</h1>'+rep+''.join(links)+'</html>',encoding='utf-8',newline='\n')
    options=''.join(f'<option>{case["case_id"]}</option>' for case in m['cases'])
    index=f'''<!doctype html><html lang="en"><meta charset="utf-8"><title>EXP-004 synchronized playback</title><style>body{{font:16px system-ui}}iframe{{width:100%;height:1900px;border:0}}</style><h1>EXP-004: 32 matched cases</h1><label>Case <select id="case">{options}</select></label> {rep} <a href="overview.html">Overview</a><iframe id="player" title="Synchronized K0/K1 playback" src="case_000.html"></iframe><script>document.querySelector('#case').onchange=e=>document.querySelector('#player').src='case_'+e.target.value+'.html';</script></html>'''
    (views/'synchronized.html').write_text(index,encoding='utf-8',newline='\n')
