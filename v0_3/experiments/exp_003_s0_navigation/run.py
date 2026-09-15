"""Frozen-input runner for the prospective EXP-003 S0 navigation comparison."""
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

def canonical_hash(value): return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def read_config(): return json.loads((HERE/'config.json').read_text(encoding='utf-8'))
def arm_options(config,arm):
    if arm not in config['arms']: raise ValueError(f'unknown arm {arm}')
    local=arm in ('recovery_local','recovery_local_spatial')
    return (AssociativeController(enabled=local,memory_config=AssociativeMemoryConfig(**config['memory'],representation=CANDIDATE_LOCAL_V1)) if local else None, arm!='legacy_rom', arm!='legacy_rom', arm=='recovery_local_spatial')
def make_case(config,index,phase):
    gen=rng(f'exp003/{phase}/initial',config['root_seed'],index); i=config['initial']; x=float(gen.uniform(*i['x_range'])); y=float(gen.uniform(*i['y_range'])); heading=math.radians(float(gen.uniform(*i['heading_degrees_range']))); reflection=bool(index%2)
    if reflection: y=config['world']['height']-y; heading=-heading
    return {'experiment_id':config['experiment_id'],'phase':phase,'case_id':f'{index:03d}','case_index':index,'reflection':reflection,'pose':{'x':x,'y':y,'heading':heading},'initial_seed':derive_seed(f'exp003/{phase}/initial',config['root_seed'],index),'controller_seed':derive_seed(f'exp003/{phase}/controller',config['root_seed'],index)}
def world_config(config,case):
    w=config['world']; reflect=case['reflection']; cy=w['height']-w['triangle_center'][1] if reflect else w['triangle_center'][1]; angle=-w['triangle_orientation_rad'] if reflect else w['triangle_orientation_rad']; world=World(w['width'],w['height'],(equilateral_triangle((w['triangle_center'][0],cy),w['triangle_circumradius'],angle,kind='inert_triangle'),)); f=config['food']; sites=[(x,w['height']-y) if reflect else (x,y) for x,y in f['sites']]
    return StaticForagingConfig(world,tuple(StaticFood(Food(x,y,f['radius'],f'site-{n}'),f['energy_yield'],f['reappearance_delay']) for n,(x,y) in enumerate(sites)))
def prepare(config,phase,count):
    cases=[make_case(config,n,phase) for n in range(count)]; manifest={'experiment_id':config['experiment_id'],'phase':phase,'config_hash':canonical_hash(config),'arms':config['arms'],'cases':cases}; manifest['manifest_hash']=canonical_hash(manifest); return manifest
def load_manifest(phase): return json.loads((HERE/f'{phase}_manifest.json').read_text(encoding='utf-8'))
def _manifest_hash(manifest):
    body={k:v for k,v in manifest.items() if k!='manifest_hash'}
    return canonical_hash(body)
def _validate_manifest(config,manifest,phase,count):
    if manifest.get('experiment_id')!=config['experiment_id'] or manifest.get('phase')!=phase: raise RuntimeError('manifest identity mismatch')
    if manifest.get('config_hash')!=canonical_hash(config) or manifest.get('manifest_hash')!=_manifest_hash(manifest): raise RuntimeError('manifest hash mismatch')
    cases=manifest.get('cases',[])
    if manifest.get('arms')!=config['arms'] or len(cases)!=count or len({x.get('case_id') for x in cases})!=count: raise RuntimeError('invalid case/arm coverage')
    expected=[make_case(config,n,phase) for n in range(count)]
    if cases!=expected: raise RuntimeError('manifest disagrees with deterministic case generator')
    if sum(x['reflection'] for x in cases)!=(count//2) or (count==2 and {x['reflection'] for x in cases}!={False,True}): raise RuntimeError('invalid reflection balance')
    if len({x['initial_seed'] for x in cases})!=count or len({x['controller_seed'] for x in cases})!=count: raise RuntimeError('case seeds are not unique')
def verify_manifests(config):
    ev,sm=load_manifest('evaluation'),load_manifest('smoke'); _validate_manifest(config,ev,'evaluation',64); _validate_manifest(config,sm,'smoke',2)
    if {x['initial_seed'] for x in ev['cases']} & {x['initial_seed'] for x in sm['cases']} or {x['controller_seed'] for x in ev['cases']} & {x['controller_seed'] for x in sm['cases']}: raise RuntimeError('smoke/evaluation seeds overlap')
def _trace_item(result, state_before):
    o=result.observer; after=result.state; anchor_before=state_before.anchor; ori_before=state_before.orientation; ori=after.orientation; return_active=after.return_state is not None and after.return_state.active
    distance_before=None if anchor_before is None or ori_before is None else math.hypot(anchor_before.x-ori_before.x,anchor_before.y-ori_before.y)
    distance_after=None if anchor_before is None or ori is None else math.hypot(anchor_before.x-ori.x,anchor_before.y-ori.y)
    inside_before=distance_before is not None and distance_before<=ARRIVAL_TOLERANCE; inside_after=distance_after is not None and distance_after<=ARRIVAL_TOLERANCE
    anchor_after=after.anchor; acquired=anchor_after is not None and (anchor_before is None or anchor_after!=anchor_before) and o.final_energy>state_before.organism.energy
    update=None if o.memory_update is None else {'reward':o.memory_update.reward,'credited_keys':list(o.memory_update.credited_keys),'fractions':list(o.memory_update.credit_fractions)}
    return {'step':after.step_index,'physical_pose':[after.organism.physical_pose.x,after.organism.physical_pose.y,after.organism.physical_pose.heading],'internal_pose':None if ori is None else [ori.x,ori.y,ori.heading_rad],'motion':None if o.bodily_motion is None else [o.bodily_motion.forward,o.bodily_motion.lateral,o.bodily_motion.rotation_rad],'energy_before':state_before.organism.energy,'energy':o.final_energy,'terminal':o.terminal,'fed_ids':list(o.consumed_identifiers),'actual_feeding':bool(o.consumed_identifiers),'positive_net_gain':o.final_energy>state_before.organism.energy,'offered_energy':o.offered_food_energy,'absorbed_energy':o.absorbed_food_energy,'ordinary_proposal_action':o.ordinary_proposal_action,'proposed_associative_key':o.proposed_associative_key,'issued_action':o.issued_action,'motor_authority':o.motor_authority,'selection_source':o.selection_source,'association_update':update,'recovery':None if after.recovery is None else [after.recovery.blocked_count,after.recovery.turn_sign,after.recovery.remaining],'anchor_before':None if anchor_before is None else [anchor_before.x,anchor_before.y,anchor_before.gain,anchor_before.updated_transition],'anchor_after':None if anchor_after is None else [anchor_after.x,anchor_after.y,anchor_after.gain,anchor_after.updated_transition],'anchor_acquired_or_replaced':acquired,'distance_to_prior_anchor_before':distance_before,'distance_to_prior_anchor_after':distance_after,'inside_prior_region_before':inside_before,'inside_prior_region_after':inside_after,'entered_prior_region':not inside_before and inside_after,'return_remaining':None if after.return_state is None else after.return_state.remaining,'directed_return':o.motor_authority=='return' and not inside_before,'local_search':o.motor_authority=='return' and inside_before,'geometric_arrival':not inside_before and inside_after,'return_active':return_active,'available_food':[x.available for x in after.foods]}
def run_life(config,case,arm,horizon,instrument=True):
    controller,orientation,recovery,spatial=arm_options(config,arm); scenario=world_config(config,case); state=new_lifetime(scenario,BodyPose(**case['pose']),energy=config['initial']['energy'],controller=controller,orientation_enabled=orientation,recovery_enabled=recovery,spatial_memory_enabled=spatial); generator=np.random.default_rng(case['controller_seed']); trace=[]; peak_entries=peak_trace=energy_sum=0; history=[]
    for _ in range(horizon):
        before=state; result=transition(state,scenario,controller=controller,controller_rng=generator); state=result.state
        energy_sum+=result.observer.final_energy; history.append((result.observer.ordinary_proposal_action,result.observer.issued_action,result.observer.motor_authority,repr(state)))
        if state.memory_state: peak_entries=max(peak_entries,len(state.memory_state.entries)); peak_trace=max(peak_trace,len(state.memory_state.trace))
        if instrument: trace.append(_trace_item(result,before))
        if state.terminal: break
    return {'experiment_id':config['experiment_id'],'phase':case['phase'],'case_id':case['case_id'],'arm':arm,'reflection':case['reflection'],'T':state.step_index,'terminal':state.terminal,'horizon_survivor':not state.terminal and state.step_index==horizon,'R':energy_sum/horizon,'final_energy':state.organism.energy,'peak_entries':peak_entries,'peak_trace':peak_trace,'trace':trace,'history_fingerprint':canonical_hash(history),'final_state_fingerprint':canonical_hash(repr(state)),'final_rng':generator.bit_generator.state}
def executable_identity(config,manifest):
    files=('config.json','evaluation_manifest.json','smoke_manifest.json','run.py','analyze.py','PROTOCOL.md')
    hashes={name:hashlib.sha256((HERE/name).read_bytes()).hexdigest() for name in files}
    return canonical_hash({'config_hash':canonical_hash(config),'manifest_hash':manifest['manifest_hash'],'files':hashes}),hashes
def _atomic_json(path,value):
    temp=path.with_suffix(path.suffix+'.tmp'); temp.write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8'); temp.replace(path)
def _validate_record(record,config,manifest,case,arm,horizon,identity):
    required={'experiment_id':config['experiment_id'],'phase':manifest['phase'],'case_id':case['case_id'],'arm':arm,'reflection':case['reflection'],'horizon':horizon,'initial_seed':case['initial_seed'],'controller_seed':case['controller_seed'],'input_identity':identity,'complete':True}
    if any(record.get(k)!=v for k,v in required.items()) or not isinstance(record.get('record'),dict): raise RuntimeError('incompatible checkpoint record')
def execute(config,manifest,horizon,checkpoint_root=None):
    identity,hashes=executable_identity(config,manifest); records=[]
    if checkpoint_root is not None: checkpoint_root.mkdir(parents=True,exist_ok=True)
    for case in manifest['cases']:
        for arm in manifest['arms']:
            path=None
            if checkpoint_root is not None:
                path=checkpoint_root/f"{case['case_id']}_{arm}.json"
                if path.exists():
                    saved=json.loads(path.read_text(encoding='utf-8')); _validate_record(saved,config,manifest,case,arm,horizon,identity); records.append(saved['record']); continue
            record=json.loads(json.dumps(run_life(config,case,arm,horizon)))
            if path is not None: _atomic_json(path,{'experiment_id':config['experiment_id'],'phase':manifest['phase'],'case_id':case['case_id'],'arm':arm,'reflection':case['reflection'],'initial_seed':case['initial_seed'],'controller_seed':case['controller_seed'],'horizon':horizon,'config_hash':canonical_hash(config),'manifest_hash':manifest['manifest_hash'],'input_identity':identity,'executable_inputs':hashes,'complete':True,'record':record})
            records.append(record)
        print(f"completed {manifest['phase']} case {case['case_id']}",flush=True)
    return records,identity,hashes
def smoke(config):
    verify_manifests(config); m=load_manifest('smoke'); records,_,_=execute(config,m,config['smoke_horizon']); checks=[]
    for case in m['cases']:
        for arm in m['arms']:
            a=run_life(config,case,arm,config['smoke_horizon'],True); b=run_life(config,case,arm,config['smoke_horizon'],False); checks.append(all(a[k]==b[k] for k in ('R','T','terminal','horizon_survivor','final_energy','peak_entries','peak_trace','history_fingerprint','final_state_fingerprint','final_rng')))
    if not all(checks): raise RuntimeError('instrumentation changed a smoke replay')
    out=HERE/'results'; out.mkdir(exist_ok=True); (out/'smoke.json').write_text(json.dumps({'records':records,'instrumentation_neutral':all(checks)},indent=2)+'\n',encoding='utf-8')
def main():
    p=argparse.ArgumentParser(); p.add_argument('--prepare',action='store_true'); p.add_argument('--verify-manifests',action='store_true'); p.add_argument('--smoke',action='store_true'); p.add_argument('--evaluate',action='store_true'); a=p.parse_args(); c=read_config()
    if a.prepare:
        for phase,count in [('evaluation',c['cases']),('smoke',c['smoke_cases'])]: (HERE/f'{phase}_manifest.json').write_text(json.dumps(prepare(c,phase,count),indent=2)+'\n',encoding='utf-8')
    if a.verify_manifests: verify_manifests(c); print('manifests verified')
    if a.smoke: smoke(c); print('smoke verified')
    if a.evaluate:
        verify_manifests(c); m=load_manifest('evaluation'); out=HERE/'results'; out.mkdir(exist_ok=True); identity,_=executable_identity(c,m); attempt=out/'attempts'/identity; attempt.mkdir(parents=True,exist_ok=True); payload_path=attempt/'evaluation.json.gz'
        if payload_path.exists(): raise RuntimeError('existing evaluation payload is preserved; refusing overwrite')
        records,identity,hashes=execute(c,m,c['horizon'],attempt/'checkpoints'); payload={'manifest_hash':m['manifest_hash'],'config_hash':canonical_hash(c),'input_identity':identity,'executable_inputs':hashes,'records':records,'python':sys.version,'platform':platform.platform()}
        with gzip.open(payload_path,'xt',encoding='utf-8') as h: json.dump(payload,h)
if __name__=='__main__': main()
