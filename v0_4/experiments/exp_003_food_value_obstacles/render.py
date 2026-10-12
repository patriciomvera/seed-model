"""Synchronized factorial playback; full representative diagnostics are passive reanalysis."""
from dataclasses import replace
import json
from types import SimpleNamespace
from .run import collection,bundles,scene,cells,atomic,read,sha
from .observer import diagnostics,Visits
from v0_4.seed_model.world import WorldState
from v0_4.reference.pose import BodyPose


def replay(c,case,cell,record):
    sc,prey,objects=scene(c,case,cell); poses=tuple(BodyPose(*p) for p in case['poses']); terminals=[False,False]
    visits=Visits(poses,objects,sc,c['analysis']); result=[]
    for row in record['trace']:
        available={p['id']:p['available'] for p in row['prey_before']}
        state=WorldState(poses,tuple(SimpleNamespace(terminal=t) for t in terminals),
            tuple(replace(p,available=available[p.identifier],reappears_at_step=None) for p in prey),row['step']-1)
        d=diagnostics(state,sc,cell.startswith('C_'),row,objects,c['analysis'])
        if 'object_diagnostics' in row and sha(row['object_diagnostics'])!=sha(d):
            raise RuntimeError('passive replay disagrees with collected early diagnostics')
        visits.update({**row,'object_diagnostics':d}); result.append(d)
        poses=tuple(BodyPose(*o['pose']) for o in row['organisms']); terminals=[o['terminal'] for o in row['organisms']]
    return {'diagnostics':result,'visits':visits.records,'source_record_integrity':sha(record),
            'geometry_hash':record['geometry_hash'],'definition':'passive full available-life; no controller/world transition executed'}


HTML=r'''<!doctype html><html lang="en"><meta charset="utf-8"><title>EXP-003 synchronized factorial trajectories</title>
<style>body{font:14px system-ui;background:#f2f5f7;color:#172734;margin:16px}header{position:sticky;top:0;z-index:2;background:#f2f5f7;padding:8px}.grid{display:grid;grid-template-columns:repeat(2,minmax(420px,1fr));gap:16px}.panel{background:white;border:1px solid #bbc;border-radius:8px;padding:12px}canvas{width:100%;height:auto}pre{font:12px monospace;white-space:pre-wrap;overflow-wrap:anywhere}button,select{margin:5px}</style>
<header><h1>EXP-003 · case __CASE__ · __LABEL__</h1><label>Visibility <select id="visibility"><option>Both</option><option>B</option><option>C</option></select></label>
<label>Food <select id="food"><option>U</option><option>H0</option><option>H1</option></select></label><label>Added obstacles <select id="obstacles"><option>O0</option><option>O2</option></select></label>
<button id="play">Play / pause</button><label>Completed transition <input id="time" type="range" min="1" max="__HORIZON__" value="1" style="width:35%"></label><b id="stamp"></b>
<p>All labels, prey yields and object diagnostics are observer-only. Blue/pink: roles; green: feeding; orange: pair rejection. Nearby blocked motion is NOT verified obstacle contact.</p></header>
<main class="grid"><section class="panel" data-condition="B"><h2>B</h2><canvas width="700" height="700"></canvas><pre></pre></section>
<section class="panel" data-condition="C"><h2>C</h2><canvas width="700" height="700"></canvas><pre></pre></section></main>
<script>const DATA=__DATA__;const BODY=__BODY__;const H=__HORIZON__;let playing=false;
function draw(){const t=Number(document.querySelector('#time').value),food=document.querySelector('#food').value,obstacles=document.querySelector('#obstacles').value;
document.querySelector('#stamp').textContent='t='+t;
for(const panel of document.querySelectorAll('.panel')){const v=panel.dataset.condition;panel.style.display=document.querySelector('#visibility').value==='Both'||document.querySelector('#visibility').value===v?'block':'none';
const w=DATA[v+'_'+obstacles+'_'+food],row=w.trace[t-1],ctx=panel.querySelector('canvas').getContext('2d'),pt=p=>[30+p[0]*50,30+(10-p[1])*50];
panel.querySelector('h2').textContent=v+' / '+obstacles+' / '+food;ctx.clearRect(0,0,700,700);ctx.fillStyle='#f5f7f8';ctx.fillRect(30,30,600,500);ctx.strokeStyle='#bbc';ctx.strokeRect(30,30,600,500);
for(const o of w.geometry.objects){ctx.beginPath();o.vertices.forEach((p,j)=>{let[x,y]=pt(p);j?ctx.lineTo(x,y):ctx.moveTo(x,y)});ctx.closePath();ctx.fillStyle=o.id==='triangle'?'#888':'#df9b40';ctx.fill();let[x,y]=pt(o.center);ctx.fillStyle='#555';ctx.font='12px system-ui';ctx.fillText(o.id,x+8,y-8)}
for(let i=0;i<2;i++){const color=i?'#b6477b':'#276db2';ctx.strokeStyle=color;ctx.lineWidth=1.3;ctx.beginPath();for(let j=0;j<t;j++){let[x,y]=pt(w.trace[j].organisms[i].pose);j?ctx.lineTo(x,y):ctx.moveTo(x,y)}ctx.stroke();const own=row.organisms[i];
if(!own.terminal){ctx.beginPath();BODY.forEach((p,j)=>{const q=own.pose;let[x,y]=pt([q[0]+Math.cos(q[2])*p[0]-Math.sin(q[2])*p[1],q[1]+Math.sin(q[2])*p[0]+Math.cos(q[2])*p[1]]);j?ctx.lineTo(x,y):ctx.moveTo(x,y)});ctx.closePath();ctx.fillStyle=color;ctx.fill()}
ctx.beginPath();w.trace.forEach((r,j)=>{const x=30+j*600/(H-1),y=640-r.organisms[i].energy*80;j?ctx.lineTo(x,y):ctx.moveTo(x,y)});ctx.stroke();for(let j=0;j<t;j++){const o=w.trace[j].organisms[i];if(o.fed_ids.length){ctx.fillStyle='#23823c';ctx.fillRect(30+j*600/(H-1),647,2,8)}if(o.contact){ctx.fillStyle='#d56a00';ctx.fillRect(30+j*600/(H-1),660,2,8)}}}
for(const p of row.prey_after){let[x,y]=pt(p.position);ctx.beginPath();ctx.ellipse(x,y,2,1.2,0,0,2*Math.PI);ctx.fillStyle='#23823c';ctx.strokeStyle='#23823c';p.available?ctx.fill():ctx.stroke();ctx.fillText(p.id+' yield='+w.geometry.prey.find(q=>q.identifier===p.id).energy_yield,x+5,y-5)}
ctx.strokeStyle='#333';ctx.beginPath();ctx.moveTo(30+(t-1)*600/(H-1),550);ctx.lineTo(30+(t-1)*600/(H-1),675);ctx.stroke();ctx.fillStyle='#333';ctx.fillText('Energy 0–1, t=1..'+H+'; marker synchronized with completed arena state.',30,695);
panel.querySelector('pre').textContent=row.organisms.map((o,i)=>{let text='role '+(i+1)+': E='+o.energy.toFixed(6)+'; ordinary='+row.ordinary_modes[i]+'; issued mode='+o.mode+'; authority='+o.authority+'; issued='+JSON.stringify(o.issued||null)+'\nfeeding='+o.fed_ids.join(',')+'; pair rejection='+o.contact+'; companion depth bins='+o.exposure_rays;
const visits=w.visits.filter(r=>r.role===i+1&&r.start<=t);text+='\nPost-state visit records: observed entries='+visits.filter(r=>!r.initially_inside).length+'; repeated='+visits.filter(r=>r.repeated_visit).length+'; initially inside='+visits.filter(r=>r.initially_inside).length+'; active='+visits.filter(r=>r.end===null||r.end>t).map(r=>r.object_id).join(',');
const d=row.object_diagnostics&&row.object_diagnostics[i];if(!d){return text+'\nObject diagnostics unavailable here (ordinary pages retain only early 1..128).'}
if(!d.eligible)return text+'\nNo living pre-decision object observation.';
text+='\nPre-decision diagnostics at t='+(t-1)+': contributing targets='+d.contributing_targets+(d.contributing_targets>1?' (multiple)':'');
return text+d.targets.map(e=>'\n'+e.id+': depth bins='+e.affected_bins+'; boundary='+e.boundary_distance.toFixed(3)+' L; '+e.response+'; projection='+(e.projected_displacement===null?'undefined':e.projected_displacement.toFixed(5))+'; intended='+e.intended_forward.toFixed(4)+'; actual='+e.actual_displacement.toFixed(4)+'; nearby blocked='+e.nearby_blocked_motion+'; contact attribution=unverified').join('')}).join('\n\n');}}
for(const id of ['time','food','obstacles','visibility'])document.querySelector('#'+id).addEventListener('input',draw);
document.querySelector('#play').onclick=()=>playing=!playing;setInterval(()=>{if(playing){const input=document.querySelector('#time');input.value=Number(input.value)%H+1;draw()}},100);draw();</script></html>'''


def slim(record,extra=None):
    traces=[]
    keys=('id','affected_bins','boundary_distance','response','projected_displacement','intended_forward','actual_displacement','nearby_blocked_motion')
    for j,row in enumerate(record['trace']):
        result={'ordinary_modes':row['ordinary_modes'],'organisms':[{k:o.get(k) for k in ('pose','energy','terminal','mode','authority','issued','fed_ids','contact','exposure_rays')}
                             for o in row['organisms']],'prey_after':row['prey_after']}
        ds=extra['diagnostics'][j] if extra else row.get('object_diagnostics')
        if ds is not None:
            result['object_diagnostics']=[{**{k:d.get(k) for k in ('eligible','contributing_targets')},
                'targets':[{k:e[k] for k in keys} for e in d['targets']]} for d in ds]
        traces.append(result)
    return {'geometry':record['geometry'],'trace':traces,'visits':extra['visits'] if extra else record['early_visits']}


def page(c,cid,worlds,label):
    sc,_,_=scene(c,{'reflection':False,'phases':[0,0],'signs':[1,-1]},'B_O0_U')
    return HTML.replace('__CASE__',cid).replace('__LABEL__',label).replace('__HORIZON__',str(c['horizon'])).replace(
        '__DATA__',json.dumps(worlds,separators=(',',':'))).replace('__BODY__',json.dumps(sc.body.local_vertices()))


def atlas(worlds,c):
    parts=['<svg xmlns="http://www.w3.org/2000/svg" width="1240" height="1050"><style>text{font:12px sans-serif}</style>']
    for n,(cell,r) in enumerate(worlds.items()):
        x=10+(n%4)*305;y=8+(n//4)*348
        parts.append(f'<g transform="translate({x},{y})"><rect width="300" height="340" fill="white" stroke="#aaa"/><text x="10" y="20">{r["case_id"]}/{cell}</text>')
        def p(q): return (15+q[0]*22,40+(10-q[1])*22)
        for o in r['geometry']['objects']:
            points=' '.join(f'{p(q)[0]:.2f},{p(q)[1]:.2f}' for q in o['vertices'])
            parts.append(f'<polygon points="{points}" fill="{"#888" if o["id"]=="triangle" else "#df9b40"}"/>')
        for i in range(2):
            color=('#276db2','#b6477b')[i]
            points=' '.join(f'{p(row["organisms"][i]["pose"])[0]:.2f},{p(row["organisms"][i]["pose"])[1]:.2f}' for row in r['trace'][::8] if not row['organisms'][i]['terminal'])
            energy=' '.join(f'{15+(row["step"]-1)*264/(c["horizon"]-1):.2f},{315-row["organisms"][i]["energy"]*40:.2f}' for row in r['trace'][::4])
            parts.extend([f'<polyline points="{points}" fill="none" stroke="{color}"/>',f'<polyline points="{energy}" fill="none" stroke="{color}"/>'])
        parts.append('<text x="12" y="335">Paths every 8 steps; energy every 4; full replay linked</text></g>')
    return ''.join(parts)+'</svg>'


def render():
    c,m,frozen,root=collection(); a=read(root/'analysis.json'); selected=set(a['representatives'].values())
    views=root/'views';views.mkdir(exist_ok=True); links=[]
    for case,worlds in bundles():
        cid=case['case_id']; data={cell:slim(r) for cell,r in worlds.items()}
        (views/f'case_{cid}.html').write_text(page(c,cid,data,'planned early diagnostics'),encoding='utf-8',newline='\n')
        (views/f'atlas_{cid}.svg').write_text(atlas(worlds,c),encoding='utf-8',newline='\n')
        links.append(f'<section><h2><a href="case_{cid}.html">Case {cid} synchronized playback</a></h2><img loading="lazy" width="1000" src="atlas_{cid}.svg" alt="12 matched cell trajectories for case {cid}"></section>')
        if cid in selected:
            detailed={}
            for cell,r in worlds.items():
                extra=replay(c,case,cell,r)
                atomic(root/'passive_representatives'/f'{cid}_{cell}.json.gz',
                       {'input_identity':frozen['input_identity'],'case_id':cid,'cell':cell,**extra})
                detailed[cell]=slim(r,extra)
            (views/f'detailed_{cid}.html').write_text(page(c,cid,detailed,'supplementary full available-life diagnostics'),encoding='utf-8',newline='\n')
        print('rendered bundle',cid,flush=True)
    rep_links=' '.join(f'<a href="detailed_{cid}.html">{label}: {cid}</a>' for label,cid in a['representatives'].items())
    (views/'overview.html').write_text('<!doctype html><html lang="en"><meta charset="utf-8"><title>EXP-003 all-case overview</title><style>body{font:14px system-ui}</style><h1>All 64 matched bundles · 12 cells each</h1>'+rep_links+''.join(links)+'</html>',encoding='utf-8')
    options=''.join(f'<option>{case["case_id"]}</option>' for case in m['cases'])
    (views/'synchronized.html').write_text(f'''<!doctype html><html lang="en"><meta charset="utf-8"><title>EXP-003 playback</title><style>body{{font:16px system-ui}}iframe{{width:100%;height:1900px;border:0}}</style>
<h1>EXP-003 · 64 bundles · synchronized factorial playback</h1><label>Case <select id="case">{options}</select></label> {rep_links}
<a href="overview.html">All-case overview</a><iframe id="player" title="Case playback" src="case_000.html"></iframe>
<script>document.querySelector('#case').onchange=e=>document.querySelector('#player').src='case_'+e.target.value+'.html';</script></html>''',encoding='utf-8')
