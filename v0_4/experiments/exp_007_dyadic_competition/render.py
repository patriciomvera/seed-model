"""EXP-007: all-case synchronized, two-larva observer playback."""
from dataclasses import asdict
import json
import hashlib
from . import run


def build(c,bundles,destination,freeze,engineering=False):
    data=[]
    for case,arms in bundles:
        item={'id':case['case_id'],'food_hue':case['food_hue'],'role_1_side':case['role_1_side'],'arms':{}}
        for arm in run.ARMS:
            item['arms'][arm]={}
            for mode in run.MODES:
                record=arms[arm][mode];sc,initial,_,_,_,_,roles=run.initial_world(c,case,arm,mode)
                count=[0]*len(roles);frames=[]
                for row in record['trace']:
                    bodies=[]
                    for i,o in enumerate(row['organisms']):
                        count[i]+=len(o['fed_ids']);hits=set()
                        for event in row['solver_events']:
                            if event['role']!=i+1:continue
                            command=o.get('effective',[0,0])[1 if event['phase']=='translation' else 0]
                            if abs(command)<=1e-6:continue
                            if event['pair']:hits.add('peer')
                            if event['wall']:hits.add('wall')
                            hits.update(event['object_ids'])
                        al=o.get('action_learning');motion=o.get('body_motion')
                        bodies.append([*o['pose'],o['energy'],o['terminal'],o['authority'],o.get('issued'),o.get('effective'),
                            o.get('ordinary'),[motion[k] for k in ('forward','lateral','rotation_rad')] if motion else None,
                            count[i],len(o['fed_ids']),sorted(hits),
                            [al[k] for k in ('value','draw','approach_probability','selected','retrieval')] if al else None])
                    frames.append({'b':bodies,'p':[[p['position'][0],p['position'][1],p['available']] for p in row['prey_after']],
                        'c':[next(j for j,p in enumerate(record['geometry']['prey']) if p['identifier']==claim['prey_id']) for claim in row['claims'] if len(claim['eligible'])>1],
                        'r':[next(j for j,p in enumerate(record['geometry']['prey']) if p['identifier']==identifier) for identifier in row['context']['replenishments']]})
                item['arms'][arm][mode]={'roles':roles,'geometry':record['geometry'],'body':sc.body.local_vertices(),
                    'initial_poses':[list(asdict(p).values()) for p in initial.poses],
                    'initial_prey':[[p.position(0,sc.moving)[0],p.position(0,sc.moving)[1],True] for p in initial.prey],
                    'prey_width':sc.body.length*sc.body.prey_width_ratio,'prey_radius':sc.body.prey_radius,'frames':frames}
        data.append(item)
    payload={'label':run.LABEL,'freeze_commit':freeze,'horizon':c['horizon'],'engineering_preview':engineering,'cases':data}
    destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_bytes(HTML.replace('__PAYLOAD__',json.dumps(payload,ensure_ascii=False,separators=(',',':'))).encode('utf-8'))
    run.atomic(destination.parent/'playback_manifest.json',{'label':run.LABEL,'path':str(destination),'bytes':destination.stat().st_size,
        'sha256':hashlib.sha256(destination.read_bytes()).hexdigest(),'cases':[x['id'] for x in data],
        'default_view':'C L/L next to C D/D; both roles','trails_default':False,'engineering_preview':engineering})
    print(run.LABEL,'playback',destination,flush=True)


def render():
    c,_,f=run.verified_inputs();build(c,run.bundles(),run.root_for(f)/'playback.html',f['freeze_commit'])


def preview():
    c=run.config();c['horizon']=128;cases=run.manifest(c,'engineering',2)['cases']
    bundles=[(case,{arm:{mode:run.read(run.HERE/'engineering_records'/f'{case["case_id"]}_{arm}_{mode}.json.gz') for mode in run.MODES} for arm in run.ARMS}) for case in cases]
    build(c,bundles,run.HERE/'engineering_preview'/'playback.html','ENGINEERING ONLY; NOT EVALUATION',True)


HTML=r'''<!doctype html><html lang="en"><meta charset="utf-8"><title>EXP-007 — Two larvae competing for moving prey</title>
<style>body{background:#101923;color:#e8eef4;font:15px system-ui;margin:24px}h1{font-size:24px}.panels{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}canvas{background:#fafafa;width:100%;border:1px solid #789}button,select,input{padding:6px;margin:5px;background:#243949;color:white;border:1px solid #789}pre{white-space:pre-wrap;font-size:12px}#status{color:#b3e5ce}details{border-top:1px solid #789;padding:10px;margin-top:15px}</style>
<h1>EXP-007 — Two larvae competing for moving prey</h1><p>Observer view: role 1 has a blue outline; role 2 purple. Both larvae are drawn in P/B/C, including when their controllers cannot see one another. Gray peer surfaces are neutral. Food halos aid visibility around the true prey polygons. Proximity does not imply recognition or strategy.</p><p id="notice"></p>
<label>Case <select id="case"></select></label><label>World <select id="view"><option value="C">C — full pair</option><option value="P">P — prey only</option><option value="B">B — prey and contact</option><option value="S1">S1 — role 1 solitary</option><option value="S2">S2 — role 2 solitary</option></select></label><button id="play">Play</button><button id="back">−1</button><button id="step">+1</button><label>Transition <input id="time" type="range" min="0" value="0"><output id="number">0</output></label><label>Steps/second <select id="speed"><option>4</option><option selected>12</option><option>32</option></select></label><label><input id="trails" type="checkbox">Trails</label><p id="status"></p>
<div class="panels" id="panels"></div><details open><summary>Individual commands, realized motion, retrieval and verified contact</summary><div class="panels" id="inspect"></div></details><p id="snapshot"></p>
<script>
const DATA=__PAYLOAD__,el=id=>document.getElementById(id),arms=['L','D'];let index=0,tick=0,playing=false,last=0;
el('time').max=DATA.horizon;DATA.cases.forEach((c,i)=>{let o=document.createElement('option');o.value=i;o.textContent=c.id+' · food '+c.food_hue+' · role 1 '+c.role_1_side;el('case').append(o)});
arms.forEach(a=>{el('panels').insertAdjacentHTML('beforeend',`<section><h2>${a==='L'?'L — acquisition/retrieval enabled':'D — associative pathway disabled'}</h2><canvas id="canvas${a}" width="600" height="500"></canvas><pre id="energy${a}"></pre></section>`);el('inspect').insertAdjacentHTML('beforeend',`<pre id="inspect${a}"></pre>`)});
const rgb=x=>'rgb('+x.map(v=>Math.round(255*v)).join(',')+')',roleColor=r=>r===1?'#1673bc':'#9b50bb';
function polygon(ctx,v,fill,stroke){ctx.beginPath();v.forEach(([x,y],i)=>{i?ctx.lineTo(x*50,(10-y)*50):ctx.moveTo(x*50,(10-y)*50)});ctx.closePath();ctx.fillStyle=fill;ctx.fill();ctx.strokeStyle=stroke||fill;ctx.stroke()}
function ring(ctx,x,y,r,color,width=1){ctx.beginPath();ctx.arc(x*50,(10-y)*50,r,0,2*Math.PI);ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke();ctx.lineWidth=1}
function draw(){const c=DATA.cases[index],view=el('view').value;el('time').value=tick;el('number').textContent=tick;
const description={C:'shared prey + contact + peer visibility',B:'shared prey + contact; peer input hidden',P:'shared prey; contact off; peer input hidden',S1:'role 1 solitary world with full supply',S2:'role 2 solitary world with full supply'}[view];
el('notice').textContent=DATA.engineering_preview?'ENGINEERING PREVIEW: disjoint engineering cases only.':description+' · No social rule or Part B pivot. Original recovery and 10° hunting alignment retained.';
el('status').textContent=`Case ${c.id} · ${view}: ${description} · t=${tick}/${DATA.horizon} · food ${c.food_hue}; inert ${c.food_hue==='red'?'green':'red'} · trails ${el('trails').checked?'on':'off'}`;
arms.forEach(arm=>{const r=c.arms[arm][view],f=tick?r.frames[tick-1]:null,ctx=el('canvas'+arm).getContext('2d');ctx.clearRect(0,0,600,500);ctx.strokeStyle='#456';ctx.strokeRect(0,0,600,500);r.geometry.objects.forEach(o=>polygon(ctx,o.vertices,rgb(o.rgb),'#456'));
const food=r.geometry.prey[0].rgb;(f?f.p:r.initial_prey).forEach((q,j)=>{const src=r.geometry.prey[j];if(q[2]){let h=src.phase+src.sign*src.speed/src.radius*tick,v=[];for(let k=0;k<12;k++){const a=k*2*Math.PI/12,x=r.prey_radius*Math.cos(a),y=.5*r.prey_width*Math.sin(a);v.push([q[0]+Math.cos(h)*x-Math.sin(h)*y,q[1]+Math.sin(h)*x+Math.cos(h)*y])}ring(ctx,q[0],q[1],3,rgb(food));polygon(ctx,v,rgb(food))}if(f&&f.r.includes(j))ring(ctx,q[0],q[1],8,'#009f91',2);if(f&&f.c.includes(j))ring(ctx,q[0],q[1],12,'#e09500',3)});
const stats=[],inspection=[];r.roles.forEach((role,i)=>{const b=f?f.b[i]:[...r.initial_poses[i],.75,false,'birth',null,null,null,null,0,0,[],null],q=b.slice(0,3);
if(el('trails').checked){ctx.beginPath();ctx.strokeStyle=roleColor(role);[r.initial_poses[i],...r.frames.slice(0,tick).map(z=>z.b[i])].forEach((p,k)=>{k?ctx.lineTo(p[0]*50,(10-p[1])*50):ctx.moveTo(p[0]*50,(10-p[1])*50)});ctx.stroke()}
if(!b[4]){const[x,y,h]=q;polygon(ctx,r.body.map(([u,v])=>[x+u*Math.cos(h)-v*Math.sin(h),y+u*Math.sin(h)+v*Math.cos(h)]),'rgb(85,85,85)',roleColor(role))}
if(b[11]||b[12].length)ring(ctx,q[0],q[1],22,b[11]?'#00a0a0':'#d97700',2);
stats.push(`Role ${role}: energy ${b[3].toFixed(4)} · captures ${b[10]} · ${b[5]}${b[4]?' · exhausted':''}`);
inspection.push({role,issued:b[6],effective:b[7],ordinary_selected:b[8],actual_motion:b[9],verified_hits:b[12],memory:b[13]?{value:b[13][0],draw:b[13][1],approach_probability:b[13][2],selected:b[13][3],retrieval:b[13][4]}:null})});
el('energy'+arm).textContent=stats.join('\n')+`\nContested prey this step: ${f?f.c.length:0}; replenishments: ${f?f.r.length:0}`;el('inspect'+arm).textContent=JSON.stringify(inspection,null,2)});
el('snapshot').textContent=DATA.label+' · snapshot '+DATA.freeze_commit+' · Observer rings: amber contest/contact, teal capture/replenishment. Simulation transitions are not biological time.'}
el('case').onchange=()=>{index=+el('case').value;tick=0;playing=false;el('play').textContent='Play';draw()};el('view').onchange=draw;el('time').oninput=()=>{tick=+el('time').value;draw()};el('step').onclick=()=>{playing=false;el('play').textContent='Play';tick=Math.min(DATA.horizon,tick+1);draw()};el('back').onclick=()=>{playing=false;el('play').textContent='Play';tick=Math.max(0,tick-1);draw()};el('play').onclick=()=>{playing=!playing;el('play').textContent=playing?'Pause':'Play'};el('trails').onchange=draw;
function frame(now){if(playing&&now-last>1000/+el('speed').value){last=now;tick=Math.min(DATA.horizon,tick+1);draw();if(tick===DATA.horizon){playing=false;el('play').textContent='Play'}}requestAnimationFrame(frame)}draw();requestAnimationFrame(frame);
</script></html>'''
