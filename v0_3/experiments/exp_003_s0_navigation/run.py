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
def verify_manifests(config):
    ev,sm=load_manifest('evaluation'),load_manifest('smoke');
    if ev['config_hash']!=canonical_hash(config) or sm['config_hash']!=canonical_hash(config): raise RuntimeError('manifest/config hash mismatch')
    if len(ev['cases'])!=64 or len(sm['cases'])!=2 or ev['arms']!=config['arms'] or sm['arms']!=config['arms']: raise RuntimeError('invalid planned coverage')
    if {x['reflection'] for x in sm['cases']}!={False,True} or sum(x['reflection'] for x in ev['cases'])!=32: raise RuntimeError('invalid reflection balance')
    ev_seeds={(x['initial_seed'],x['controller_seed']) for x in ev['cases']}; sm_seeds={(x['initial_seed'],x['controller_seed']) for x in sm['cases']}
    if ev_seeds & sm_seeds: raise RuntimeError('smoke/evaluation seeds overlap')
def _trace_item(result, state_before):
    o=result.observer; after=result.state; anchor=after.anchor; ori=after.orientation; return_active=after.return_state is not None and after.return_state.active; distance=None if anchor is None or ori is None else math.hypot(anchor.x-ori.x,anchor.y-ori.y)
    update=None if o.memory_update is None else {'reward':o.memory_update.reward,'credited_keys':list(o.memory_update.credited_keys),'fractions':list(o.memory_update.credit_fractions)}
    return {'step':after.step_index,'physical_pose':[after.organism.physical_pose.x,after.organism.physical_pose.y,after.organism.physical_pose.heading],'internal_pose':None if ori is None else [ori.x,ori.y,ori.heading_rad],'motion':None if o.bodily_motion is None else [o.bodily_motion.forward,o.bodily_motion.lateral,o.bodily_motion.rotation_rad],'energy_before':state_before.organism.energy,'energy':o.final_energy,'terminal':o.terminal,'fed_ids':list(o.consumed_identifiers),'offered_energy':o.offered_food_energy,'absorbed_energy':o.absorbed_food_energy,'proposal_action':o.rom_action if o.rom_action is not None else o.issued_action,'proposed_associative_key':o.proposed_associative_key,'issued_action':o.issued_action,'motor_authority':o.motor_authority,'selection_source':o.selection_source,'association_update':update,'recovery':None if after.recovery is None else [after.recovery.blocked_count,after.recovery.turn_sign,after.recovery.remaining],'anchor':None if anchor is None else [anchor.x,anchor.y,anchor.gain,anchor.updated_transition],'return_remaining':None if after.return_state is None else after.return_state.remaining,'directed_return':o.motor_authority=='return' and distance is not None and distance>ARRIVAL_TOLERANCE,'local_search':o.motor_authority=='return' and distance is not None and distance<=ARRIVAL_TOLERANCE,'geometric_arrival':distance is not None and distance<=ARRIVAL_TOLERANCE,'return_active':return_active,'available_food':[x.available for x in after.foods]}
def run_life(config,case,arm,horizon,instrument=True):
    controller,orientation,recovery,spatial=arm_options(config,arm); scenario=world_config(config,case); state=new_lifetime(scenario,BodyPose(**case['pose']),energy=config['initial']['energy'],controller=controller,orientation_enabled=orientation,recovery_enabled=recovery,spatial_memory_enabled=spatial); generator=np.random.default_rng(case['controller_seed']); trace=[]; peak_entries=peak_trace=0
    for _ in range(horizon):
        before=state; result=transition(state,scenario,controller=controller,controller_rng=generator); state=result.state
        if state.memory_state: peak_entries=max(peak_entries,len(state.memory_state.entries)); peak_trace=max(peak_trace,len(state.memory_state.trace))
        if instrument: trace.append(_trace_item(result,before))
        if state.terminal: break
    energies=[x['energy'] for x in trace] if instrument else []
    return {'experiment_id':config['experiment_id'],'phase':case['phase'],'case_id':case['case_id'],'arm':arm,'reflection':case['reflection'],'T':state.step_index,'terminal':state.terminal,'horizon_survivor':not state.terminal and state.step_index==horizon,'R':sum(energies)/horizon if instrument else None,'final_energy':state.organism.energy,'peak_entries':peak_entries,'peak_trace':peak_trace,'trace':trace,'final_rng':generator.bit_generator.state}
def execute(config,manifest,horizon):
    records=[]
    for case in manifest['cases']:
        records.extend(run_life(config,case,arm,horizon) for arm in manifest['arms']); print(f"completed {manifest['phase']} case {case['case_id']}",flush=True)
    return records
def smoke(config):
    verify_manifests(config); m=load_manifest('smoke'); records=execute(config,m,config['smoke_horizon']); checks=[]
    for case in m['cases']:
        for arm in m['arms']:
            a=run_life(config,case,arm,config['smoke_horizon'],True); b=run_life(config,case,arm,config['smoke_horizon'],False); checks.append(a['final_energy']==b['final_energy'] and a['final_rng']==b['final_rng'])
    if not all(checks): raise RuntimeError('instrumentation changed a smoke replay')
    out=HERE/'results'; out.mkdir(exist_ok=True); (out/'smoke.json').write_text(json.dumps({'records':records,'instrumentation_neutral':all(checks)},indent=2)+'\n',encoding='utf-8')
def main():
    p=argparse.ArgumentParser(); p.add_argument('--prepare',action='store_true'); p.add_argument('--verify-manifests',action='store_true'); p.add_argument('--smoke',action='store_true'); p.add_argument('--evaluate',action='store_true'); a=p.parse_args(); c=read_config()
    if a.prepare:
        for phase,count in [('evaluation',c['cases']),('smoke',c['smoke_cases'])]: (HERE/f'{phase}_manifest.json').write_text(json.dumps(prepare(c,phase,count),indent=2)+'\n',encoding='utf-8')
    if a.verify_manifests: verify_manifests(c); print('manifests verified')
    if a.smoke: smoke(c); print('smoke verified')
    if a.evaluate:
        verify_manifests(c); m=load_manifest('evaluation'); payload={'manifest_hash':m['manifest_hash'],'config_hash':canonical_hash(c),'records':execute(c,m,c['horizon']),'python':sys.version,'platform':platform.platform()}; out=HERE/'results'; out.mkdir(exist_ok=True)
        with gzip.open(out/'evaluation.json.gz','wt',encoding='utf-8') as h: json.dump(payload,h)
if __name__=='__main__': main()
