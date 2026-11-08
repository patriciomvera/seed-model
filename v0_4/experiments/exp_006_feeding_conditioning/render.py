"""Actual all-case synchronized local playback; no idealized example trajectories."""
import json
import hashlib
from . import run


def render():
    c,m,f=run.verified_inputs();root=run.root_for(f);analysis=run.read(root/'analysis.json');data=[]
    ranks=sorted(analysis['cases'],key=lambda s:(s['arms']['L']['autonomous']['R']-s['arms']['R']['autonomous']['R'],s['case_id']))
    representatives=[ranks[i]['case_id'] for i in (0,len(ranks)//2,len(ranks)-1)]
    for case,arms in run.bundles():
        value={'id':case['case_id'],'mapping':case['food_hue'],'arms':{}}
        sc,state,*_=run.initial_world(c,case,'R')
        for arm,r in arms.items():
            a=r['autonomous'];frames=[]
            for row in a['trace']:
                own=row['organisms'][0]
                prey=[]
                for p in row['prey_after']:
                    source=next(x for x in a['geometry']['prey'] if x['identifier']==p['id'])
                    angle=source['phase']+source['sign']*source['speed']/source['radius']*row['step']
                    prey.append({'id':p['id'],'available':p['available'],
                        'vertices':sc.body.prey_polygon(p['position'],angle).vertices})
                frames.append({'pose':own['pose'],'energy':own['energy'],'terminal':own['terminal'],
                    'captures':own['fed_ids'],'contacts':own['contact_requests'],'authority':own['authority'],
                    'issued':own.get('issued'),'effective':own.get('effective'),'ordinary':own.get('ordinary'),
                    'motion':own.get('body_motion'),'learning':own.get('action_learning'),
                    'credit':own.get('memory_update'),'ledger':own['ledger'],'prey':prey})
            value['arms'][arm]={'geometry':a['geometry'],'initial_pose':list(run.asdict(state.poses[0]).values()),
                'initial_prey':[{'available':True,'vertices':sc.body.prey_polygon(p.position(0,sc.moving),p.phase).vertices} for p in state.prey],
                'body':sc.body.local_vertices(),'frames':frames,
                'probes':{sign:{phase:[{'trial':x['trial'],'issued':x['row']['organisms'][0]['issued'],
                    'motion':x['row']['organisms'][0]['body_motion'],'energy':x['row']['organisms'][0]['energy'],
                    'learning':x['row']['organisms'][0].get('action_learning'),'credit':x['row']['organisms'][0]['memory_update'],
                    'ledger':x['row']['organisms'][0]['ledger']} for x in items] for phase,items in phases.items()} for sign,phases in r['conditioning'].items()}}
        data.append(value)
    html=HTML.replace('__DATA__',json.dumps({'cases':data,'representatives':representatives,'snapshot':f['executable_commit']},separators=(',',':')))
    path=root/'playback.html';path.write_text(html,encoding='utf-8')
    run.atomic(root/'playback_manifest.json',{'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
        'cases':len(data),'representatives':representatives,'frames_per_arm':c['horizon'],'trails_default':False})
    print(path,flush=True)


HTML=r'''<!doctype html><html lang="en"><meta charset="utf-8"><title>Seed EXP-006 recorded playback</title>
<style>body{background:#101923;color:#e7edf2;font:15px system-ui;margin:24px}button,select,input{margin:5px;padding:6px;background:#233444;color:white;border:1px solid #789}h1{font-size:24px}.panels{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}canvas{background:#fafafa;width:100%;border:1px solid #718399}h2{font-size:18px}pre{white-space:pre-wrap;font-size:12px}#status{color:#aadac7}details{border-top:1px solid #567;margin-top:18px;padding:8px}label{white-space:nowrap}</style>
<h1>EXP-006 · synchronized recorded lives</h1><p>One organism per panel. R: inherited C+ · L: candidate learning · D: candidate disabled. Rendered hues are world properties; mapping labels are observer information. Three-pixel food halos aid visibility around the true prey polygons.</p>
<div><label>Case <select id="case"></select></label><button id="play">Play</button><button id="back">−1</button><button id="step">+1</button><label>Transition <input id="time" type="range" min="0" max="1024" value="0"><output id="number">0</output></label><label>Steps/second <select id="speed"><option>4</option><option selected>12</option><option>32</option></select></label><label><input id="trails" type="checkbox">Trails</label></div>
<p id="status"></p><div class="panels" id="panels"></div><details><summary>Selected command, realized motion and current ledger</summary><div class="panels" id="inspect"></div></details>
<details><summary>Controlled conditioning: actual pre/acquisition/post records</summary><label>Direction <select id="sign"><option>favorable</option><option>unfavorable</option></select></label><label>Phase <select id="phase"><option>pre</option><option>acquisition</option><option>post</option></select></label><label>Trial <input id="trial" type="number" min="0" max="15" value="0"></label><div class="panels" id="probe"></div></details>
<p id="snapshot"></p><script>
const DATA=__DATA__;const el=id=>document.getElementById(id);const arms=['R','L','D'];let tick=0,index=0,playing=false,last=0;
DATA.cases.forEach((c,i)=>{let o=document.createElement('option');o.value=i;o.textContent=c.id+' · food '+c.mapping+(DATA.representatives.includes(c.id)?' · registered representative':'');el('case').append(o)});
arms.forEach(a=>{el('panels').insertAdjacentHTML('beforeend',`<section><h2>${a}</h2><canvas id="canvas${a}" width="600" height="500"></canvas><p id="energy${a}"></p></section>`);el('inspect').insertAdjacentHTML('beforeend',`<pre id="inspect${a}"></pre>`);el('probe').insertAdjacentHTML('beforeend',`<pre id="probe${a}"></pre>`)});
const rgb=x=>'rgb('+x.map(v=>Math.round(255*v)).join(',')+')';
function polygon(ctx,vertices,fill,stroke){ctx.beginPath();vertices.forEach(([x,y],i)=>{i?ctx.lineTo(x*50,(10-y)*50):ctx.moveTo(x*50,(10-y)*50)});ctx.closePath();ctx.fillStyle=fill;ctx.fill();ctx.strokeStyle=stroke||fill;ctx.stroke()}
function draw(){let c=DATA.cases[index];el('time').value=tick;el('number').textContent=tick;el('status').textContent=`Case ${c.id} · Food ${c.mapping}; inert polygons ${c.mapping==='red'?'green':'red'} · transition ${tick}/1024 · trails ${el('trails').checked?'on':'off'}`;
arms.forEach(a=>{let r=c.arms[a],f=tick?r.frames[tick-1]:null,ctx=el('canvas'+a).getContext('2d');ctx.clearRect(0,0,600,500);ctx.strokeStyle='#345';ctx.strokeRect(0,0,600,500);r.geometry.objects.forEach(o=>polygon(ctx,o.vertices,rgb(o.rgb),'#445'));
let foodRGB=r.geometry.prey[0].rgb;(f?f.prey:r.initial_prey).filter(p=>p.available).forEach(p=>{let x=p.vertices.reduce((s,v)=>s+v[0],0)/p.vertices.length,y=p.vertices.reduce((s,v)=>s+v[1],0)/p.vertices.length;ctx.beginPath();ctx.arc(x*50,(10-y)*50,3,0,2*Math.PI);ctx.strokeStyle=rgb(foodRGB);ctx.stroke();polygon(ctx,p.vertices,rgb(foodRGB),rgb(foodRGB))});
if(el('trails').checked){ctx.beginPath();ctx.strokeStyle='#7b66bf';let poses=[r.initial_pose,...r.frames.slice(0,tick).map(x=>x.pose)];poses.forEach((p,i)=>{i?ctx.lineTo(p[0]*50,(10-p[1])*50):ctx.moveTo(p[0]*50,(10-p[1])*50)});ctx.stroke()}
let p=f?f.pose:r.initial_pose;if(!f||!f.terminal){let [x,y,h]=p;polygon(ctx,r.body.map(([u,v])=>[x+u*Math.cos(h)-v*Math.sin(h),y+u*Math.sin(h)+v*Math.cos(h)]),'#777',a==='L'?'#673dba':'#2170b7')}
if(f&&(f.captures.length||f.contacts.length)){ctx.beginPath();ctx.arc(p[0]*50,(10-p[1])*50,25,0,2*Math.PI);ctx.strokeStyle=f.captures.length?'#008a8a':'#df8a00';ctx.lineWidth=3;ctx.stroke();ctx.lineWidth=1}
let captures=r.frames.slice(0,tick).reduce((s,x)=>s+x.captures.length,0);el('energy'+a).textContent=`Energy ${(f?f.energy:.75).toFixed(4)} · captures ${captures} · ${f?f.authority:'birth'}${f&&f.terminal?' · exhausted':''}`;el('inspect'+a).textContent=a+'\n'+JSON.stringify(f?{selected:f.ordinary,issued:f.issued,effective:f.effective,realized:f.motion,learning:f.learning,credit:f.credit,ledger:f.ledger}:r.initial_pose,null,2);
el('probe'+a).textContent=a+'\n'+JSON.stringify(r.probes[el('sign').value][el('phase').value][Math.min(15,Math.max(0,+el('trial').value))],null,2)});el('snapshot').textContent='Execution snapshot '+DATA.snapshot+' · Simulation transitions have no biological time conversion.'}
el('case').onchange=()=>{index=+el('case').value;playing=false;el('play').textContent='Play';tick=0;draw()};el('time').oninput=()=>{tick=+el('time').value;draw()};el('step').onclick=()=>{playing=false;el('play').textContent='Play';tick=Math.min(1024,tick+1);draw()};el('back').onclick=()=>{playing=false;el('play').textContent='Play';tick=Math.max(0,tick-1);draw()};el('play').onclick=()=>{playing=!playing;el('play').textContent=playing?'Pause':'Play'};['trails','sign','phase','trial'].forEach(id=>el(id).onchange=draw);
function frame(now){if(playing&&now-last>1000/+el('speed').value){tick=Math.min(1024,tick+1);last=now;draw();if(tick===1024){playing=false;el('play').textContent='Play'}}requestAnimationFrame(frame)}draw();requestAnimationFrame(frame);
</script></html>'''
