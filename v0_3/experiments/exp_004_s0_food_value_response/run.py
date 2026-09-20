"""Frozen-input runner for EXP-004 fixed-source food-value response."""
from __future__ import annotations
import argparse, gzip, hashlib, json, math, platform, sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent; V03=HERE.parents[1]
if str(V03) not in sys.path: sys.path.insert(0,str(V03))
from seed_model.associative_memory import AssociativeMemoryConfig, CANDIDATE_LOCAL_V1
from seed_model.food import Food
from seed_model.geometry import World, equilateral_triangle
from seed_model.memory_controller import AssociativeController
from seed_model.pose import BodyPose
from seed_model.randomness import derive_seed, rng
from seed_model.spatial_memory import ARRIVAL_TOLERANCE
from seed_model.static_foraging import StaticFood, StaticForagingConfig, new_lifetime, transition

CONDITIONS=('uniform','far_high','near_high')
def canonical_hash(value): return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def read_config(): return json.loads((HERE/'config.json').read_text(encoding='utf-8'))
def arm_options(c,arm):
    if arm not in c['arms']: raise ValueError(f'unknown arm {arm}')
    local=arm in ('recovery_local','recovery_local_spatial')
    controller=AssociativeController(enabled=local,memory_config=AssociativeMemoryConfig(**c['memory'],representation=CANDIDATE_LOCAL_V1)) if local else None
    return controller,True,True,arm=='recovery_local_spatial'
def make_case(c,index,phase):
    namespace=f'exp004/{phase}/initial'; gen=rng(namespace,c['root_seed'],index); i=c['initial']; x=float(gen.uniform(*i['x_range'])); y=float(gen.uniform(*i['y_range'])); heading=math.radians(float(gen.uniform(*i['heading_degrees_range']))); reflection=bool(index%2)
    if reflection: y=c['world']['height']-y; heading=-heading
    return {'experiment_id':c['experiment_id'],'phase':phase,'case_id':f'{index:03d}','case_index':index,'reflection':reflection,'pose':{'x':x,'y':y,'heading':heading},'initial_seed':derive_seed(namespace,c['root_seed'],index),'controller_seed':derive_seed(f'exp004/{phase}/controller',c['root_seed'],index)}
def world_config(c,case,condition):
    if condition not in CONDITIONS: raise ValueError('unknown condition')
    w=c['world']; reflect=case['reflection']; cy=w['height']-w['triangle_center'][1] if reflect else w['triangle_center'][1]; angle=-w['triangle_orientation_rad'] if reflect else w['triangle_orientation_rad']; world=World(w['width'],w['height'],(equilateral_triangle((w['triangle_center'][0],cy),w['triangle_circumradius'],angle,kind='inert_triangle'),)); f=c['food']; sites=[(x,w['height']-y) if reflect else (x,y) for x,y in f['sites']]; yields=f['conditions'][condition]
    return StaticForagingConfig(world,tuple(StaticFood(Food(x,y,f['radius'],f'site-{n}'),yields[n],f['reappearance_delay']) for n,(x,y) in enumerate(sites)))
def prepare(c,phase,count):
    cases=[make_case(c,n,phase) for n in range(count)]; m={'experiment_id':c['experiment_id'],'phase':phase,'config_hash':canonical_hash(c),'arms':c['arms'],'conditions':list(CONDITIONS),'cases':cases}; m['manifest_hash']=canonical_hash(m); return m
def load_manifest(phase): return json.loads((HERE/f'{phase}_manifest.json').read_text(encoding='utf-8'))
def _validate_manifest(c,m,phase,count):
    body={k:v for k,v in m.items() if k!='manifest_hash'}
    if m.get('experiment_id')!=c['experiment_id'] or m.get('phase')!=phase or m.get('config_hash')!=canonical_hash(c) or m.get('manifest_hash')!=canonical_hash(body): raise RuntimeError('manifest identity mismatch')
    if m.get('arms')!=c['arms'] or m.get('conditions')!=list(CONDITIONS) or m.get('cases')!=[make_case(c,n,phase) for n in range(count)]: raise RuntimeError('manifest disagrees with deterministic generator')
    if sum(x['reflection'] for x in m['cases'])!=count//2: raise RuntimeError('invalid reflection balance')
def verify_manifests(c):
    ev,sm=load_manifest('evaluation'),load_manifest('smoke'); _validate_manifest(c,ev,'evaluation',c['cases']); _validate_manifest(c,sm,'smoke',c['smoke_cases'])
    if {x['initial_seed'] for x in ev['cases']} & {x['initial_seed'] for x in sm['cases']} or {x['controller_seed'] for x in ev['cases']} & {x['controller_seed'] for x in sm['cases']}: raise RuntimeError('smoke/evaluation seeds overlap')
def _trace_item(result,before):
    o=result.observer; after=result.state; ab=before.anchor; ob=before.orientation; oa=after.orientation
    db=None if ab is None or ob is None else math.hypot(ab.x-ob.x,ab.y-ob.y); da=None if ab is None or oa is None else math.hypot(ab.x-oa.x,ab.y-oa.y); inside_b=db is not None and db<=ARRIVAL_TOLERANCE; inside_a=da is not None and da<=ARRIVAL_TOLERANCE
    aa=after.anchor; acquired=aa is not None and (ab is None or aa!=ab) and o.final_energy>before.organism.energy
    update=None if o.memory_update is None else {'reward':o.memory_update.reward,'credited_keys':list(o.memory_update.credited_keys),'fractions':list(o.memory_update.credit_fractions)}
    return {'step':after.step_index,'physical_pose':[after.organism.physical_pose.x,after.organism.physical_pose.y,after.organism.physical_pose.heading],'internal_pose':None if oa is None else [oa.x,oa.y,oa.heading_rad],'energy_before':before.organism.energy,'energy':o.final_energy,'terminal':o.terminal,'fed_ids':list(o.consumed_identifiers),'offered_energy':o.offered_food_energy,'absorbed_energy':o.absorbed_food_energy,'net_energy':o.final_energy-before.organism.energy,'ordinary_proposal_action':o.ordinary_proposal_action,'issued_action':o.issued_action,'motor_authority':o.motor_authority,'selection_source':o.selection_source,'retrieval_hits':o.retrieval_hits,'candidate_scores':[[list(s.key),s.score] for s in o.candidate_scores],'association_update':update,'anchor_before':None if ab is None else [ab.x,ab.y,ab.gain,ab.updated_transition],'anchor_after':None if aa is None else [aa.x,aa.y,aa.gain,aa.updated_transition],'anchor_acquired_or_replaced':acquired,'distance_to_prior_anchor_before':db,'distance_to_prior_anchor_after':da,'entered_prior_region':not inside_b and inside_a,'directed_return':o.motor_authority=='return' and not inside_b,'local_search':o.motor_authority=='return' and inside_b,'available_food':[x.available for x in after.foods]}
def run_life(c,case,condition,arm,horizon,instrument=True):
    controller,orientation,recovery,spatial=arm_options(c,arm); scenario=world_config(c,case,condition); state=new_lifetime(scenario,BodyPose(**case['pose']),energy=c['initial']['energy'],controller=controller,orientation_enabled=orientation,recovery_enabled=recovery,spatial_memory_enabled=spatial); gen=np.random.default_rng(case['controller_seed']); trace=[]; energy_sum=peak_entries=peak_trace=0; history=[]
    for _ in range(horizon):
        before=state; result=transition(state,scenario,controller=controller,controller_rng=gen); state=result.state; energy_sum+=result.observer.final_energy; history.append((result.observer.issued_action,result.observer.motor_authority,repr(state)))
        if state.memory_state: peak_entries=max(peak_entries,len(state.memory_state.entries)); peak_trace=max(peak_trace,len(state.memory_state.trace))
        if instrument: trace.append(_trace_item(result,before))
        if state.terminal: break
    return {'experiment_id':c['experiment_id'],'phase':case['phase'],'case_id':case['case_id'],'condition':condition,'arm':arm,'reflection':case['reflection'],'T':state.step_index,'terminal':state.terminal,'horizon_survivor':not state.terminal and state.step_index==horizon,'R':energy_sum/horizon,'final_energy':state.organism.energy,'peak_entries':peak_entries,'peak_trace':peak_trace,'trace':trace,'history_fingerprint':canonical_hash(history),'final_state_fingerprint':canonical_hash(repr(state)),'final_rng':gen.bit_generator.state}
def executable_identity(c,m):
    files=('config.json','evaluation_manifest.json','smoke_manifest.json','run.py','analyze.py','PROTOCOL.md'); hashes={n:hashlib.sha256((HERE/n).read_bytes()).hexdigest() for n in files}; return canonical_hash({'config_hash':canonical_hash(c),'manifest_hash':m['manifest_hash'],'files':hashes}),hashes
def _atomic(path,value):
    tmp=path.with_suffix(path.suffix+'.tmp'); tmp.write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8'); tmp.replace(path)
def execute(c,m,horizon,root=None):
    identity,hashes=executable_identity(c,m); records=[]
    if root: root.mkdir(parents=True,exist_ok=True)
    for case in m['cases']:
      for condition in CONDITIONS:
       for arm in m['arms']:
        path=None if root is None else root/f"{case['case_id']}_{condition}_{arm}.json"
        required={'experiment_id':c['experiment_id'],'case_id':case['case_id'],'condition':condition,'arm':arm,'horizon':horizon,'input_identity':identity,'complete':True}
        if path and path.exists():
            saved=json.loads(path.read_text(encoding='utf-8'))
            if any(saved.get(k)!=v for k,v in required.items()): raise RuntimeError('incompatible checkpoint record')
            records.append(saved['record']); continue
        record=json.loads(json.dumps(run_life(c,case,condition,arm,horizon)))
        if path: _atomic(path,{**required,'record':record})
        records.append(record)
      print(f"completed {m['phase']} case {case['case_id']}",flush=True)
    return records,identity,hashes
def smoke(c):
    verify_manifests(c); m=load_manifest('smoke'); records,_,_=execute(c,m,c['smoke_horizon']); checks=[]
    for case in m['cases']:
     for cond in CONDITIONS:
      for arm in m['arms']:
       a=run_life(c,case,cond,arm,c['smoke_horizon'],True); b=run_life(c,case,cond,arm,c['smoke_horizon'],False); prefix=run_life(c,case,cond,arm,32,True); checks.append(all(a[k]==b[k] for k in ('R','T','terminal','final_energy','history_fingerprint','final_state_fingerprint','final_rng')) and a['trace'][:32]==prefix['trace'])
    out=HERE/'results'; out.mkdir(exist_ok=True); (out/'smoke.json').write_text(json.dumps({'records':records,'instrumentation_neutral_and_prefix_continuity':all(checks)},indent=2)+'\n',encoding='utf-8')
    if not all(checks): raise RuntimeError('smoke integrity failure')
def main():
 p=argparse.ArgumentParser(); p.add_argument('--prepare',action='store_true'); p.add_argument('--verify-manifests',action='store_true'); p.add_argument('--smoke',action='store_true'); p.add_argument('--evaluate',action='store_true'); a=p.parse_args(); c=read_config()
 if a.prepare:
  for phase,count in [('evaluation',c['cases']),('smoke',c['smoke_cases'])]: (HERE/f'{phase}_manifest.json').write_text(json.dumps(prepare(c,phase,count),indent=2)+'\n',encoding='utf-8')
 if a.verify_manifests: verify_manifests(c); print('manifests verified')
 if a.smoke: smoke(c); print('smoke verified')
 if a.evaluate:
  verify_manifests(c); m=load_manifest('evaluation'); out=HERE/'results'; out.mkdir(exist_ok=True); identity,_=executable_identity(c,m); attempt=out/'attempts'/identity; attempt.mkdir(parents=True,exist_ok=True); payload=out/'evaluation.json.gz'
  if payload.exists(): raise RuntimeError('evaluation payload exists; refusing overwrite')
  records,identity,hashes=execute(c,m,c['horizon'],attempt/'checkpoints')
  with gzip.open(payload,'xt',encoding='utf-8') as h: json.dump({'manifest_hash':m['manifest_hash'],'config_hash':canonical_hash(c),'input_identity':identity,'executable_inputs':hashes,'records':records,'python':sys.version,'platform':platform.platform()},h)
if __name__=='__main__': main()
