"""Readable all-case atlas and synchronized detailed playback from validated records."""
import json
import math
from .run import collect,read


def svg_panel(record,x,y,sc):
    # Fixed 300x340 panel; arena and energy chart have disjoint bounded regions.
    parts=[f'<g transform="translate({x},{y})"><rect width="300" height="340" rx="5" fill="#fff" stroke="#aaa"/>',
        f'<text x="12" y="22">{record["case_id"]} / {record["condition"]} · steps 1–1024</text>']
    def map_point(p): return (15+p[0]*22,45+(10-p[1])*22)
    parts.append('<rect x="15" y="45" width="264" height="220" fill="#f3f6f7" stroke="#ccc"/>')
    for obj in sc.world.objects:
        pts=' '.join(f'{map_point(p)[0]:.2f},{map_point(p)[1]:.2f}' for p in obj.vertices)
        parts.append(f'<polygon points="{pts}" fill="#888"/>')
    for i in range(len(record['roles'])):
        color=('#276db2','#ba477b')[i]; own=[r['organisms'][i] for r in record['trace']]
        points=' '.join(f'{map_point(o["pose"])[0]:.2f},{map_point(o["pose"])[1]:.2f}' for o in own if not o['terminal'])
        parts.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="1"/>')
        energy=' '.join(f'{15+j*264/1023:.2f},{320-o["energy"]*42:.2f}' for j,o in enumerate(own))
        parts.append(f'<polyline points="{energy}" fill="none" stroke="{color}" stroke-width="1.2"/>')
        for j,o in enumerate(own):
            if o['fed_ids']:
                px,py=map_point(o['pose']);parts.append(f'<circle cx="{px}" cy="{py}" r="3" fill="#23823c"/>')
            if o['contact']: parts.append(f'<path d="M {15+j*264/1023} 323 v 4" stroke="#d56a00"/>')
    parts+=['<text x="15" y="337">Energy: 1 → 1024; green=feed; orange=contact</text></g>']
    return ''.join(parts)


HTML=r'''<!doctype html><html lang="en"><meta charset="utf-8"><title>Corrected EXP-001 trajectories</title>
<style>body{font:14px system-ui;background:#f1f4f5;margin:20px;color:#18252b}header{position:sticky;top:0;background:#f1f4f5;padding:10px;z-index:2}.grid{display:grid;grid-template-columns:repeat(2,minmax(420px,1fr));gap:16px}.panel{background:white;padding:12px;border:1px solid #ccd;border-radius:8px}canvas{width:100%;height:auto}pre{white-space:pre-wrap;font:12px monospace}button,select,input{margin:4px}h2{font-size:16px}</style>
<header><h1>Corrected EXP-001 · synchronized trajectories</h1><label>Case <select id="case"></select></label>
<button id="play">Play / pause</button><label>Completed transition <input id="time" type="range" min="1" max="1024" value="1" style="width:45%"></label><b id="stamp"></b>
<p>Blue/pink: matched roles; green: available prey; hollow: unavailable. Green markers: feeding, orange: contact. Authority and energy below each view.</p></header><main class="grid" id="grid"></main>
<script>const DATA=__DATA__;const REPS=__REPS__;const BODY=__BODY__;
const ids=[...new Set(DATA.map(r=>r.case_id))];let playing=false;
for(const id of ids){const opt=document.createElement('option');opt.value=id;opt.textContent=id+Object.entries(REPS).filter(([k,v])=>v===id).map(([k,v])=>' · '+k).join('');document.querySelector('#case').append(opt)}
for(const c of ['A1','A2','B','C']){const div=document.createElement('section');div.className='panel';div.innerHTML='<h2>'+c+'</h2><canvas width="700" height="540"></canvas><pre></pre>';div.dataset.condition=c;document.querySelector('#grid').append(div)}
function draw(){let t=Number(document.querySelector('#time').value);document.querySelector('#stamp').textContent='t='+t;
for(const panel of document.querySelectorAll('.panel')){const w=DATA.find(r=>r.case_id===document.querySelector('#case').value&&r.condition===panel.dataset.condition);if(!w)continue;
const row=w.trace[t-1],ctx=panel.querySelector('canvas').getContext('2d');ctx.clearRect(0,0,700,540);const pt=p=>[30+p[0]*50,30+(10-p[1])*36];
ctx.fillStyle='#f4f7f8';ctx.fillRect(30,30,600,360);ctx.strokeStyle='#bbc';ctx.strokeRect(30,30,600,360);
for(const vs of w.objects){ctx.beginPath();vs.forEach((p,j)=>{const [x,y]=pt(p);j?ctx.lineTo(x,y):ctx.moveTo(x,y)});ctx.closePath();ctx.fillStyle='#888';ctx.fill()}
for(let i=0;i<w.roles.length;i++){ctx.strokeStyle=i?'#ba477b':'#276db2';ctx.lineWidth=1.3;ctx.beginPath();for(let j=0;j<t;j++){const o=w.trace[j].organisms[i];const [x,y]=pt(o.pose);j?ctx.lineTo(x,y):ctx.moveTo(x,y)}ctx.stroke();
let o=row.organisms[i];if(!o.terminal){ctx.beginPath();BODY.forEach((v,j)=>{const p=o.pose,h=p[2];const [x,y]=pt([p[0]+Math.cos(h)*v[0]-Math.sin(h)*v[1],p[1]+Math.sin(h)*v[0]+Math.cos(h)*v[1]]);j?ctx.lineTo(x,y):ctx.moveTo(x,y)});ctx.closePath();ctx.fillStyle=i?'#ba477b':'#276db2';ctx.fill()}
ctx.beginPath();w.trace.forEach((r,j)=>{const x=30+j*600/1023,y=480-r.organisms[i].energy*70;j?ctx.lineTo(x,y):ctx.moveTo(x,y)});ctx.stroke();
for(let j=0;j<t;j++){let ro=w.trace[j].organisms[i];if(ro.fed_ids.length){ctx.fillStyle='#23823c';ctx.fillRect(30+j*600/1023,490,2,8)}if(ro.contact){ctx.fillStyle='#d56a00';ctx.fillRect(30+j*600/1023,500,2,8)}}}
for(const p of row.prey_after){const [x,y]=pt(p.position);ctx.beginPath();ctx.ellipse(x,y,3,2,0,0,Math.PI*2);ctx.fillStyle='#23823c';ctx.strokeStyle='#23823c';p.available?ctx.fill():ctx.stroke()}
ctx.strokeStyle='#222';ctx.beginPath();ctx.moveTo(30+(t-1)*600/1023,400);ctx.lineTo(30+(t-1)*600/1023,510);ctx.stroke();ctx.fillStyle='#333';ctx.font='13px system-ui';ctx.fillText('Energy 0–1; timeline 1–1024. Cursor synchronized with arena.',30,533);
panel.querySelector('pre').textContent=row.organisms.map((o,i)=>'role '+w.roles[i]+': E='+o.energy.toFixed(5)+'; '+o.mode+'; authority='+o.authority+'; issued='+JSON.stringify(o.issued||null)+'\nfeed='+o.fed_ids.join(',')+'; contact='+o.contact+'; companion exposure rays='+o.exposure_rays).join('\n\n');}}
document.querySelector('#time').oninput=draw;document.querySelector('#case').onchange=draw;document.querySelector('#play').onclick=()=>playing=!playing;setInterval(()=>{if(playing){const t=document.querySelector('#time');t.value=Number(t.value)%1024+1;draw()}},80);draw();</script></html>'''


def render():
    c,frozen,root,records=collect(); analysis=read(root/'analysis.json'); views=root/'views';views.mkdir(exist_ok=True)
    from .run import scene,make_case
    parts=['<svg xmlns="http://www.w3.org/2000/svg" width="1240" height="2830"><style>text{font:12px sans-serif}</style><text x="12" y="24">Corrected EXP-001 · all eight matched bundles · arena paths and energy timelines</text>']
    for n,record in enumerate(records):
        sc,_=scene(c,make_case(c,int(record['case_id'])))
        parts.append(svg_panel(record,10+(n%4)*305,40+(n//4)*348,sc))
    parts.append('</svg>');(views/'overview.svg').write_text(''.join(parts),encoding='utf-8',newline='\n')
    selected=set(analysis['representatives'].values()); slim=[]
    for r in records:
        sc,_=scene(c,make_case(c,int(r['case_id'])))
        rows=[]
        for row in r['trace']:
            rows.append({'organisms':[{k:o.get(k) for k in ('pose','energy','terminal','mode','authority','issued','fed_ids','contact','exposure_rays')} for o in row['organisms']],
                         'prey_after':row['prey_after']})
        slim.append({'case_id':r['case_id'],'condition':r['condition'],'roles':r['roles'],'trace':rows,
                     'objects':[o.vertices for o in sc.world.objects]})
    for name,data in [('synchronized',slim),('representatives',[r for r in slim if r['case_id'] in selected])]:
        content=HTML.replace('__DATA__',json.dumps(data,separators=(',',':'))).replace('__REPS__',json.dumps(analysis['representatives'])).replace('__BODY__',json.dumps(sc.body.local_vertices()))
        (views/f'{name}.html').write_text(content,encoding='utf-8',newline='\n')
    print('rendered all-case overview and synchronized detailed representatives',flush=True)
