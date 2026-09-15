"""Frozen-input runner for the bounded EXP-002 S0 comparison."""
from __future__ import annotations
import argparse, gzip, hashlib, json, math, platform, sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent; V03=HERE.parents[1]
if str(V03) not in sys.path: sys.path.insert(0,str(V03))
from seed_model.associative_memory import AssociativeMemoryConfig, CANDIDATE_LOCAL_V1, SCENE_CONTEXT_V1
from seed_model.food import Food
from seed_model.geometry import World, equilateral_triangle
from seed_model.memory_controller import AssociativeController
from seed_model.pose import BodyPose
from seed_model.randomness import derive_seed, rng
from seed_model.static_foraging import StaticFood, StaticForagingConfig, new_lifetime, transition

def canonical_hash(value): return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def read_config(): return json.loads((HERE/'config.json').read_text(encoding='utf-8'))
def arm_controller(config, arm):
    enabled=arm != 'memory_disabled'; representation=CANDIDATE_LOCAL_V1 if arm=='local_memory' else SCENE_CONTEXT_V1
    return AssociativeController(enabled=enabled,memory_config=AssociativeMemoryConfig(**config['memory'],representation=representation))
def make_case(config,index,phase):
    gen=rng(f'exp002/{phase}/initial',config['root_seed'],index); initial=config['initial']
    x=float(gen.uniform(*initial['x_range'])); y=float(gen.uniform(*initial['y_range'])); heading=math.radians(float(gen.uniform(*initial['heading_degrees_range'])))
    reflection=bool(index%2)
    if reflection: y=config['world']['height']-y; heading=-heading
    return {'experiment_id':config['experiment_id'],'phase':phase,'case_id':f'{index:03d}','case_index':index,'reflection':reflection,'pose':{'x':x,'y':y,'heading':heading},'controller_seed':derive_seed(f'exp002/{phase}/controller',config['root_seed'],index)}
def world_config(config,case):
    w=config['world']; reflect=case['reflection']; cy=w['height']-w['triangle_center'][1] if reflect else w['triangle_center'][1]; angle=-w['triangle_orientation_rad'] if reflect else w['triangle_orientation_rad']
    world=World(w['width'],w['height'],(equilateral_triangle((w['triangle_center'][0],cy),w['triangle_circumradius'],angle,kind='inert_triangle'),))
    sites=[(x,w['height']-y) if reflect else (x,y) for x,y in config['food']['sites']]; f=config['food']
    return StaticForagingConfig(world,tuple(StaticFood(Food(x,y,f['radius'],f'site-{i}'),f['energy_yield'],f['reappearance_delay']) for i,(x,y) in enumerate(sites)))
def prepare(config,phase,count):
    cases=[make_case(config,i,phase) for i in range(count)]
    if not all(1.8<=c['pose']['x']<=2.2 and 0<c['pose']['y']<config['world']['height'] for c in cases): raise RuntimeError('invalid planned start')
    manifest={'experiment_id':config['experiment_id'],'phase':phase,'config_hash':canonical_hash(config),'arms':config['arms'],'cases':cases}; manifest['manifest_hash']=canonical_hash(manifest); return manifest
def status(memory,key,config):
    if memory is None: return 'not_queried'
    entry=next((x for x in memory.entries if x.key==key),None)
    if entry is None or memory.completed_transitions-entry.last_update_transition>config.retention_max_age:return 'unavailable'
    return 'positive' if entry.value>0 else 'negative' if entry.value<0 else 'zero'
def run_life(config,case,arm,horizon, instrument=True):
    controller=arm_controller(config,arm); scenario=world_config(config,case); state=new_lifetime(scenario,BodyPose(**case['pose']),energy=config['initial']['energy'],controller=controller); generator=np.random.default_rng(case['controller_seed']); trace=[]; metrics={'approach':0,'multi':0,'queries':0,'hits_positive':0,'hits_zero':0,'hits_negative':0,'score_differences':0,'action_changes':0,'positive_action_changes':0,'updates_positive':0,'updates_zero':0,'updates_negative':0,'peak_entries':0,'peak_trace':0}; first_feed=None
    for step in range(1,horizon+1):
        before=state.memory_state; result=transition(state,scenario,controller=controller,controller_rng=generator); o=result.observer; selected=(result.state.memory_state.trace[-1].key if result.state.memory_state and result.state.memory_state.trace and result.decision.mode=='approach' else None)
        candidates=[]
        for item in o.candidate_scores:
            s=status(before,item.key,controller.memory_config); candidates.append({'key':item.key,'score':item.score,'status':s})
            if arm!='memory_disabled': metrics['queries']+=1; metrics['hits_positive']+=s=='positive'; metrics['hits_zero']+=s=='zero'; metrics['hits_negative']+=s=='negative'
        if result.decision.mode=='approach':
            metrics['approach']+=1; metrics['multi']+=len(candidates)>=2; metrics['score_differences']+=len({x['score'] for x in candidates})>1; changed=o.rom_action is not None and o.issued_action!=o.rom_action; metrics['action_changes']+=changed
            selected_status=next((x['status'] for x in candidates if x['key']==selected),'unavailable'); metrics['positive_action_changes']+=changed and selected_status=='positive'
        if o.memory_update:
            r=o.memory_update.reward; metrics['updates_positive']+=r>0; metrics['updates_zero']+=r==0; metrics['updates_negative']+=r<0
        if result.state.memory_state: metrics['peak_entries']=max(metrics['peak_entries'],len(result.state.memory_state.entries)); metrics['peak_trace']=max(metrics['peak_trace'],len(result.state.memory_state.trace))
        if o.consumed_identifiers and first_feed is None:first_feed=step
        trace.append({'step':step,'energy':o.final_energy,'terminal':o.terminal,'fed':len(o.consumed_identifiers),'rom_action':o.rom_action,'issued_action':o.issued_action,'selected_key':selected,'candidates':candidates,'update':None if o.memory_update is None else {'reward':o.memory_update.reward,'keys':o.memory_update.credited_keys}})
        state=result.state
        if state.terminal: break
    return {'experiment_id':config['experiment_id'],'phase':case['phase'],'case_id':case['case_id'],'arm':arm,'reflection':case['reflection'],'T':step,'terminal':state.terminal,'horizon_survivor':not state.terminal and step==horizon,'R':sum(x['energy'] for x in trace)/horizon,'final_energy':state.organism.energy,'first_feed':first_feed,'feeding_transitions':sum(x['fed']>0 for x in trace),'food_instances':sum(x['fed'] for x in trace),'metrics':metrics,'trace':trace}
def execute(config,manifest,horizon):
 records=[]
 for case in manifest['cases']:
  for arm in manifest['arms']: records.append(run_life(config,case,arm,horizon))
  print(f"completed {manifest['phase']} case {case['case_id']}",flush=True)
 return records
def main():
    p=argparse.ArgumentParser();p.add_argument('--prepare',action='store_true');p.add_argument('--smoke',action='store_true');p.add_argument('--evaluate',action='store_true');a=p.parse_args(); config=read_config(); results=HERE/'results'; results.mkdir(exist_ok=True)
    if a.prepare:
      for phase,count in [('evaluation',config['cases']),('smoke',config['smoke_cases'])]: (HERE/f'{phase}_manifest.json').write_text(json.dumps(prepare(config,phase,count),indent=2)+'\n',encoding='utf-8')
    if a.smoke:
      m=json.loads((HERE/'smoke_manifest.json').read_text()); (results/'smoke.json').write_text(json.dumps(execute(config,m,config['smoke_horizon']),indent=2)+'\n')
    if a.evaluate:
      m=json.loads((HERE/'evaluation_manifest.json').read_text()); payload={'manifest_hash':m['manifest_hash'],'config_hash':canonical_hash(config),'records':execute(config,m,config['horizon']),'python':sys.version,'platform':platform.platform()};
      with gzip.open(results/'evaluation.json.gz','wt',encoding='utf-8') as h:json.dump(payload,h)
if __name__=='__main__':main()
