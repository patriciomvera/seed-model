"""EXP-006B — Part B of EXP-006: synchronized recorded original/pivot playback."""
import json
import hashlib
from dataclasses import asdict
from . import run,observer


def build(pairs,destination,freeze,preview=False):
    c,_,_,_=run.assignments();data=[]
    for case,arm,a,b in pairs:
        sc,state,_,_,_,_=run.part_a.initial_world(c,case,arm)
        item={'id':case['case_id']+'/'+arm,'case_id':case['case_id'],'arm':arm,'food_hue':case['food_hue'],
              'control':(case['case_id'],arm) in (('020','L'),('031','D')),'panels':{}}
        for mode,life in [('original',a),('pivot',b)]:
            count=0;frames=[]
            for row in life['trace']:
                own=row['organisms'][0];count+=len(own['fed_ids'])
                sites,rejected=observer.hit_sites(row,sc) if own['authority']!='terminal' else ([],{'translation':0,'turn':0})
                d=own.get('part_b_recovery',{})
                frames.append({'pose':own['pose'],'energy':own['energy'],'terminal':own['terminal'],
                    'authority':own['authority'],'issued':own.get('issued'),'effective':own.get('effective'),
                    'motion':own.get('body_motion'),'fed':own['fed_ids'],'captures':count,
                    'verified_hits':sites,'rejected':rejected,'recovery':{k:d.get(k) for k in
                        ('activation','active_before','active_after','attempt','net_directed_rotation','verified_pivot','timeout')},
                    'prey':[[p['position'][0],p['position'][1],p['available']] for p in row['prey_after']]})
            item['panels'][mode]={'geometry':life['geometry'],'body':sc.body.local_vertices(),
                'initial_pose':list(asdict(state.poses[0]).values()),'frames':frames,
                'initial_prey':[[p.position(0,sc.moving)[0],p.position(0,sc.moving)[1],True] for p in state.prey],
                'prey_width':sc.body.length*sc.body.prey_width_ratio,'prey_radius':sc.body.prey_radius}
        data.append(item)
    payload={'label':run.LABEL,'freeze_commit':freeze,'engineering_recovery_off_preview':preview,'pairs':data}
    html=HTML.replace('__PAYLOAD__',json.dumps(payload,ensure_ascii=False,separators=(',',':')))
    destination.parent.mkdir(parents=True,exist_ok=True);destination.write_bytes(html.encode('utf-8'))
    run.atomic(destination.parent/'playback_manifest.json',{'label':run.LABEL,'path':str(destination),
        'sha256':hashlib.sha256(destination.read_bytes()).hexdigest(),'bytes':destination.stat().st_size,
        'pairs':[x['id'] for x in data],'trails_default':False,'engineering_recovery_off_preview':preview})
    print(run.LABEL,'playback',destination,flush=True)


def render():
    f=run.verified_inputs();build(list(run.collection()),run.root_for(f)/'playback.html',f['freeze_commit'])


def preview():
    _,jobs,_,_=run.assignments();pairs=[]
    for case,arm in jobs:
        a,_=run.original(case,arm)
        b=run.read(run.HERE/'verification_replays'/f'{case["case_id"]}_{arm}.json.gz')
        pairs.append((case,arm,run.annotate_original(a),b))
    build(pairs,run.HERE/'engineering_preview'/'playback.html','ENGINEERING RECOVERY-OFF REPLAY; NO VARIANT OUTCOMES',True)


HTML=r'''<!doctype html><html lang="en"><meta charset="utf-8"><title>EXP-006B — Part B of EXP-006</title>
<style>body{background:#101923;color:#e6edf3;font:15px system-ui;margin:24px}h1{font-size:24px}.panels{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}canvas{background:#fafafa;width:100%;border:1px solid #789}button,select,input{background:#203344;color:white;padding:6px;margin:5px;border:1px solid #789}pre{white-space:pre-wrap;font-size:13px}#status{color:#adddce}details{padding:10px;border-top:1px solid #789;margin-top:16px}</style>
<h1>EXP-006B — Part B of EXP-006</h1><p>Limited descriptive follow-up on retrospectively selected cases. Original versus recovery pivot; no population inference, new conditioning claim or feeding-gate reopening. Food halos aid visibility; true prey polygons remain inside them.</p>
<p id="notice"></p><label>Case/arm <select id="case"></select></label><button id="play">Play</button><button id="back">−1</button><button id="step">+1</button><label>Transition <input id="time" type="range" min="0" max="1024" value="0"><output id="number">0</output></label><label>Steps/second <select id="speed"><option>4</option><option selected>12</option><option>32</option></select></label><label><input id="trails" type="checkbox">Trails</label>
<p id="status"></p><div class="panels" id="panels"></div><details open><summary>Issued command, actual motion, recovery and verified solver hits</summary><div class="panels" id="inspect"></div></details><p id="snapshot"></p>
<script>
const DATA=__PAYLOAD__;const el=id=>document.getElementById(id);const modes=['original','pivot'];let index=0,tick=0,playing=false,last=0;
DATA.pairs.forEach((p,i)=>{let o=document.createElement('option');o.value=i;o.textContent=p.id+(p.control?' · sustained-hunt control':'');el('case').append(o)});
modes.forEach(m=>{el('panels').insertAdjacentHTML('beforeend',`<section><h2>${m==='original'?'Original recovery':'Recovery turns in place'}</h2><canvas id="canvas${m}" width="600" height="500"></canvas><p id="energy${m}"></p></section>`);el('inspect').insertAdjacentHTML('beforeend',`<pre id="inspect${m}"></pre>`)});
const rgb=x=>'rgb('+x.map(v=>Math.round(255*v)).join(',')+')';
function polygon(ctx,vertices,fill,stroke){ctx.beginPath();vertices.forEach(([x,y],i)=>{i?ctx.lineTo(x*50,(10-y)*50):ctx.moveTo(x*50,(10-y)*50)});ctx.closePath();ctx.fillStyle=fill;ctx.fill();ctx.strokeStyle=stroke||fill;ctx.stroke()}
function draw(){const p=DATA.pairs[index];el('time').value=tick;el('number').textContent=tick;el('status').textContent=`${DATA.label} · ${p.id} · t=${tick}/1024 · food ${p.food_hue}, inert ${p.food_hue==='red'?'green':'red'} · trails ${el('trails').checked?'on':'off'}`;
el('notice').textContent=DATA.engineering_recovery_off_preview?'ENGINEERING PREVIEW: right panel is an inherited recovery-off-switch verification replay, not a pivot life.':'Original and modified are independent recorded lives with matched birth/RNG assignments. A pivot is not proof of escape; compare site recurrence, motion and later feeding in RESULTS.md.';
modes.forEach(m=>{const r=p.panels[m],f=tick?r.frames[tick-1]:null,ctx=el('canvas'+m).getContext('2d');ctx.clearRect(0,0,600,500);ctx.strokeStyle='#567';ctx.strokeRect(0,0,600,500);r.geometry.objects.forEach(o=>polygon(ctx,o.vertices,rgb(o.rgb),'#456'));
const food=r.geometry.prey[0].rgb;(f?f.prey:r.initial_prey).forEach((q,i)=>{if(!q[2])return;const src=r.geometry.prey[i],h=src.phase+src.sign*src.speed/src.radius*tick,points=[];for(let k=0;k<12;k++){const a=k*2*Math.PI/12,x=r.prey_radius*Math.cos(a),y=.5*r.prey_width*Math.sin(a);points.push([q[0]+Math.cos(h)*x-Math.sin(h)*y,q[1]+Math.sin(h)*x+Math.cos(h)*y])}ctx.beginPath();ctx.arc(q[0]*50,(10-q[1])*50,3,0,2*Math.PI);ctx.strokeStyle=rgb(food);ctx.stroke();polygon(ctx,points,rgb(food))});
if(el('trails').checked){ctx.beginPath();ctx.strokeStyle=m==='original'?'#367bbc':'#8b61bd';[r.initial_pose,...r.frames.slice(0,tick).map(x=>x.pose)].forEach((q,i)=>{i?ctx.lineTo(q[0]*50,(10-q[1])*50):ctx.moveTo(q[0]*50,(10-q[1])*50)});ctx.stroke()}
const q=f?f.pose:r.initial_pose;if(!f||!f.terminal){const[x,y,h]=q;polygon(ctx,r.body.map(([u,v])=>[x+u*Math.cos(h)-v*Math.sin(h),y+u*Math.sin(h)+v*Math.cos(h)]),'#777',m==='original'?'#1673b7':'#7840b2')}
if(f&&(f.fed.length||f.verified_hits.length)){ctx.beginPath();ctx.arc(q[0]*50,(10-q[1])*50,25,0,2*Math.PI);ctx.strokeStyle=f.fed.length?'#009c9c':'#d57800';ctx.lineWidth=3;ctx.stroke();ctx.lineWidth=1}
el('energy'+m).textContent=`Energy ${(f?f.energy:.75).toFixed(4)} · captures ${f?f.captures:0} · ${f?f.authority:'birth'}${f&&f.terminal?' · exhausted':''}`;
el('inspect'+m).textContent=(m==='original'?'Original':'Pivot')+'\n'+JSON.stringify(f?{issued:f.issued,effective:f.effective,actual:f.motion,verified_hits:f.verified_hits,rejected_substeps:f.rejected,recovery:f.recovery,captures_this_step:f.fed}:r.initial_pose,null,2)});
el('snapshot').textContent=DATA.label+' · Part B snapshot '+DATA.freeze_commit+' · Simulation transitions have no biological time conversion.'}
el('case').onchange=()=>{index=+el('case').value;tick=0;playing=false;el('play').textContent='Play';draw()};el('time').oninput=()=>{tick=+el('time').value;draw()};el('step').onclick=()=>{playing=false;el('play').textContent='Play';tick=Math.min(1024,tick+1);draw()};el('back').onclick=()=>{playing=false;el('play').textContent='Play';tick=Math.max(0,tick-1);draw()};el('play').onclick=()=>{playing=!playing;el('play').textContent=playing?'Pause':'Play'};el('trails').onchange=draw;
function frame(now){if(playing&&now-last>1000/+el('speed').value){last=now;tick=Math.min(1024,tick+1);draw();if(tick===1024){playing=false;el('play').textContent='Play'}}requestAnimationFrame(frame)}draw();requestAnimationFrame(frame);
</script></html>'''
