"""All-case common-snapshot one-step review plus separate base-life playback."""
import hashlib
import json
from dataclasses import asdict
from . import run


def frame(poses,energies,terminals,counts,prey,step,row=None):
    bodies=[]
    for i,(p,e,dead,count) in enumerate(zip(poses,energies,terminals,counts)):
        o=row['organisms'][i] if row else {}
        hits=[event for event in row['solver_events'] if event['role']==i+1] if row else []
        bodies.append([*p,e,dead,count,o.get('issued'),o.get('effective'),o.get('authority','snapshot'),
            o.get('body_motion'),any(x['pair'] for x in hits),any(x['wall'] for x in hits),o.get('action_learning')])
    return {'b':bodies,'p':[[p['position'][0],p['position'][1],p['available']] for p in prey],'t':step,
        'contests':sum(len(x['eligible'])>1 for x in row['claims']) if row else 0,
        'replenishments':row['context']['replenishments'] if row else []}


def from_row(row,counts):
    return frame([o['pose'] for o in row['organisms']],[o['energy'] for o in row['organisms']],
        [o['terminal'] for o in row['organisms']],counts,row['prey_after'],row['step'],row)


def build(c,bundles,destination,freeze,engineering=False):
    cases=[]
    for case,arms in bundles:
        sc,initial,*_=run.initial_world(c,case,'L');item={'id':case['case_id'],'food_hue':case['food_hue'],
            'body':sc.body.local_vertices(),'prey_width':sc.body.length*sc.body.prey_width_ratio,
            'prey_radius':sc.body.prey_radius,'geometry':arms['L']['C']['geometry'],'arms':{}}
        for arm in run.ARMS:
            r=arms[arm]['C'];counts=[0,0]
            first=frame([list(asdict(p).values()) for p in initial.poses],[.75,.75],[False,False],counts,
                [{'position':p.position(0,sc.moving),'available':True} for p in initial.prey],0)
            frames=[first]
            for row in r['trace']:
                counts=[counts[i]+len(o['fed_ids']) for i,o in enumerate(row['organisms'])];frames.append(from_row(row,counts))
            encounters=[]
            for e in r['encounters']:
                before_counts=[b[5] for b in frames[e['step']-1]['b']];saved=e['snapshot']['state']
                start=frame([list(p.values()) for p in saved['poses']], # Explicit order below avoids sorted JSON key order.
                    [o['energy'] for o in saved['controllers']],[o['terminal'] for o in saved['controllers']],before_counts,
                    e['branches']['visible']['row']['prey_before'],e['step']-1)
                for i,p in enumerate(saved['poses']):start['b'][i][:3]=[p['x'],p['y'],p['heading']]
                branches={}
                for name,b in e['branches'].items():
                    counts=[before_counts[i]+len(o['fed_ids']) for i,o in enumerate(b['row']['organisms'])]
                    branches[name]=from_row(b['row'],counts)
                encounters.append({'step':e['step'],'role':e['role'],'food_occlusion':e['food_occlusion'],
                    'metrics':e['metrics'],'snapshot_hash':e['snapshot_hash'],'start':start,'branches':branches})
            item['arms'][arm]={'frames':frames,'encounters':encounters}
        if item['geometry']['objects']: raise RuntimeError('playback retained static objects')
        cases.append(item)
    data={'label':run.LABEL,'freeze_commit':freeze,'engineering_preview':engineering,'horizon':c['horizon'],
        'default_case':'ENG000' if engineering else '008','cases':cases}
    destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_bytes(HTML.replace('__PAYLOAD__',json.dumps(data,ensure_ascii=False,separators=(',',':'))).encode('utf-8'))
    run.atomic(destination.parent/'playback_manifest.json',{'label':run.LABEL,'path':str(destination),'bytes':destination.stat().st_size,
        'sha256':hashlib.sha256(destination.read_bytes()).hexdigest(),'cases':[x['id'] for x in cases],
        'default_case':data['default_case'],'default_view':'common snapshot, visible versus focal-hidden one-step; both larvae in both panels',
        'trails_default':False,'engineering_preview':engineering})
    print(run.LABEL,'playback',destination,flush=True)


def render():
    c,_,f=run.verified_inputs();build(c,run.bundles(),run.root_for(f)/'playback.html',f['freeze_commit'])


def preview():
    c=run.config();c['horizon']=128
    bundles=[(case,{arm:{'C':run.read(run.HERE/'engineering_records'/f'{case["case_id"]}_{arm}.json.gz')} for arm in run.ARMS}) for case in run.engineering_cases(c)]
    build(c,bundles,run.HERE/'engineering_preview'/'playback.html','ENGINEERING ONLY',True)


HTML=r'''<!doctype html><html lang="en"><meta charset="utf-8"><title>EXP-007B — Part B of EXP-007</title>
<style>body{background:#101923;color:#e8eef4;font:15px system-ui;margin:20px}h1{font-size:23px}.panels{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}canvas{background:#fafafa;width:100%;border:1px solid #789}button,select,input{padding:6px;margin:5px;background:#243949;color:white;border:1px solid #789}pre{white-space:pre-wrap;font-size:12px}#status{color:#b3e5ce}</style>
<h1>EXP-007B — Does seeing the other larva change the next turn?</h1><p>Part B of EXP-007. Common-snapshot branches last one step and are discarded. Only the visible base life advances. Both physical bodies remain and the peer action is held fixed. Blue outline: role 1; purple: role 2; gold ring: focal. No static objects. Observer bodies remain drawn in the focal-hidden panel.</p>
<label>Case <select id="case"></select></label><label>View <select id="view"><option value="encounter">One-step encounter</option><option value="life">Visible base lives L/L versus D/D</option></select></label><label>Arm <select id="arm"><option>L</option><option>D</option></select></label><label>Onset <select id="event"></select></label><label><input id="zero" type="checkbox">L: retrieved value zero, same draw</label>
<p><button id="play">Play</button><button id="back">−1</button><button id="step">+1</button><label>Encounter phase <input id="phase" type="range" min="0" max="1" value="0"></label><label>Base transition <input id="time" type="range" min="0" value="0"></label><output id="number">0</output><label>Steps/second <select id="speed"><option>4</option><option selected>12</option><option>32</option></select></label><label><input id="trails" type="checkbox">Base-life trails</label></p>
<p id="status"></p><div class="panels"><section><h2 id="titleV"></h2><canvas id="canvasV" width="600" height="500"></canvas><pre id="energyV"></pre></section><section><h2 id="titleH"></h2><canvas id="canvasH" width="600" height="500"></canvas><pre id="energyH"></pre></section></div>
<pre id="inspect"></pre><p id="snapshot"></p>
<script>
const DATA=__PAYLOAD__,el=id=>document.getElementById(id);let index=DATA.cases.findIndex(c=>c.id===DATA.default_case),tick=0,phase=0,eventIndex=0,playing=false,last=0;
if(index<0)index=0;DATA.cases.forEach((c,i)=>{let o=document.createElement('option');o.value=i;o.textContent=c.id+' · food '+c.food_hue;el('case').append(o)});el('case').value=String(index);el('time').max=DATA.horizon;
const roleColor=r=>r===0?'#1673bc':'#9b50bb',rgb=c=>'rgb('+c.map(v=>Math.round(255*v)).join(',')+')';
function polygon(ctx,v,fill,stroke){ctx.beginPath();v.forEach(([x,y],i)=>i?ctx.lineTo(x*50,(10-y)*50):ctx.moveTo(x*50,(10-y)*50));ctx.closePath();ctx.fillStyle=fill;ctx.fill();ctx.strokeStyle=stroke||fill;ctx.stroke()}
function ring(ctx,x,y,r,color,width=1){ctx.beginPath();ctx.arc(x*50,(10-y)*50,r,0,Math.PI*2);ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke();ctx.lineWidth=1}
function events(){return DATA.cases[index].arms[el('arm').value].encounters}
function refill(){el('event').replaceChildren();events().forEach((e,i)=>{let o=document.createElement('option');o.value=i;o.textContent='t='+e.step+' · role '+e.role+(e.food_occlusion.masked_food?' · food occluded':'');el('event').append(o)});el('event').value='0';eventIndex=0;phase=0;playing=false;el('play').textContent='Play'}
function panel(side,c,f,focal,history){const ctx=el('canvas'+side).getContext('2d');ctx.clearRect(0,0,600,500);ctx.strokeStyle='#456';ctx.strokeRect(0,0,600,500);
f.p.forEach((q,j)=>{if(!q[2])return;const p=c.geometry.prey[j],h=p.phase+p.sign*p.speed/p.radius*f.t,v=[];for(let k=0;k<12;k++){let a=k*Math.PI/6,x=c.prey_radius*Math.cos(a),y=.5*c.prey_width*Math.sin(a);v.push([q[0]+Math.cos(h)*x-Math.sin(h)*y,q[1]+Math.sin(h)*x+Math.cos(h)*y])}ring(ctx,q[0],q[1],3,rgb(p.rgb));polygon(ctx,v,rgb(p.rgb))});
const stats=[];f.b.forEach((b,i)=>{if(history&&el('trails').checked){ctx.beginPath();ctx.strokeStyle=roleColor(i);history.forEach((q,k)=>k?ctx.lineTo(q.b[i][0]*50,(10-q.b[i][1])*50):ctx.moveTo(q.b[i][0]*50,(10-q.b[i][1])*50));ctx.stroke()}
if(!b[4]){polygon(ctx,c.body.map(([x,y])=>[b[0]+x*Math.cos(b[2])-y*Math.sin(b[2]),b[1]+x*Math.sin(b[2])+y*Math.cos(b[2])]),'rgb(85,85,85)',roleColor(i));if(i+1===focal)ring(ctx,b[0],b[1],25,'#d49b00',2)}if(b[10]||b[11])ring(ctx,b[0],b[1],21,b[10]?'#d97700':'#008c90',2);
stats.push('Role '+(i+1)+': energy '+b[3].toFixed(4)+' · captures '+b[5]+' · '+b[8]+(b[4]?' · exhausted':''))});el('energy'+side).textContent=stats.join('\n')+'\nContests '+f.contests+'; replenishments '+f.replenishments.length}
function draw(){const c=DATA.cases[index],arm=el('arm').value,life=el('view').value==='life',es=events(),e=es[eventIndex];el('phase').value=String(phase);el('time').value=String(tick);el('zero').disabled=life||arm!=='L'||!e;el('phase').disabled=life||!e;el('time').disabled=!life;el('event').disabled=life||!es.length;el('arm').disabled=life;
if(life){el('titleV').textContent='L/L — actual visible base';el('titleH').textContent='D/D — actual visible base';panel('V',c,c.arms.L.frames[tick],0,c.arms.L.frames.slice(0,tick+1));panel('H',c,c.arms.D.frames[tick],0,c.arms.D.frames.slice(0,tick+1));el('number').textContent=tick;el('status').textContent='Case '+c.id+' · actual base lives · t='+tick+'/'+DATA.horizon+' · food '+c.food_hue;el('inspect').textContent='Full-life view is separate from the one-step counterfactual comparison. No hidden branch advances a life.'}
else if(!e){el('titleV').textContent='Visible snapshot — no qualifying onset';el('titleH').textContent='Same snapshot — no qualifying onset';const f=c.arms[arm].frames[0];panel('V',c,f,0);panel('H',c,f,0);el('number').textContent=0;el('status').textContent='Case '+c.id+' / '+arm+': NO QUALIFYING ENCOUNTERS. Both panels show birth only; no one-step effect estimate.';el('inspect').textContent='No encounter is implied for this case/arm.'}
else{const zero=arm==='L'&&el('zero').checked,suffix=zero?'_zero_value':'',v=e.branches['visible'+suffix],h=e.branches['hidden'+suffix];el('titleV').textContent=arm+' — visible '+(phase?'one-step result':'common snapshot');el('titleH').textContent=arm+' — focal-hidden '+(phase?'one-step result':'common snapshot');panel('V',c,phase?v:e.start,e.role);panel('H',c,phase?h:e.start,e.role);el('number').textContent=phase;el('status').textContent='Case '+c.id+' / '+arm+' · onset t='+e.step+' · focal role '+e.role+' · '+(phase?'ONE STEP ONLY — discarded':'SAME PRE-DECISION SNAPSHOT')+' · food masked '+e.food_occlusion.masked_food+' · food bins V/H '+e.food_occlusion.visible_food_bins+'/'+e.food_occlusion.hidden_food_bins+' · revealed '+e.food_occlusion.revealed_food_bins;el('inspect').textContent=JSON.stringify({food_occlusion:e.food_occlusion,effect:e.metrics[zero?'visibility_zero_value':'visibility'],retrieval_visible:e.metrics.retrieval_visible||null,retrieval_hidden:e.metrics.retrieval_hidden||null,snapshot:e.snapshot_hash},null,2)}
el('snapshot').textContent=DATA.label+' · '+(DATA.engineering_preview?'ENGINEERING ONLY · ':'')+'freeze '+DATA.freeze_commit+' · trails '+(el('trails').checked?'on (base only)':'off')+' · snapshot/one-step branches are not independently evolving trajectories.'}
function stop(){playing=false;el('play').textContent='Play'}
el('case').onchange=()=>{index=+el('case').value;tick=0;refill();draw()};el('arm').onchange=()=>{refill();draw()};el('event').onchange=()=>{eventIndex=+el('event').value;phase=0;stop();draw()};el('view').onchange=()=>{stop();draw()};el('phase').oninput=()=>{phase=+el('phase').value;stop();draw()};el('time').oninput=()=>{tick=+el('time').value;stop();draw()};el('zero').onchange=draw;el('trails').onchange=draw;
function step(delta){stop();if(el('view').value==='life')tick=Math.max(0,Math.min(DATA.horizon,tick+delta));else phase=Math.max(0,Math.min(1,phase+delta));draw()}el('step').onclick=()=>step(1);el('back').onclick=()=>step(-1);el('play').onclick=()=>{playing=!playing;el('play').textContent=playing?'Pause':'Play'};
function frame(now){if(playing&&now-last>1000/+el('speed').value){last=now;if(el('view').value==='life'){tick=Math.min(DATA.horizon,tick+1);if(tick===DATA.horizon)stop()}else{phase=1;stop()}draw()}requestAnimationFrame(frame)}refill();draw();requestAnimationFrame(frame);
</script></html>'''
