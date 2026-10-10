"""Resumable frozen-input EXP-007 runner; it never changes organism behavior settings."""
import argparse, hashlib, json, os, platform, sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE.parents[1]))
from seed_model.associative_memory import AssociativeMemoryConfig,CANDIDATE_LOCAL_V1
from seed_model.geometry import World,equilateral_triangle
from seed_model.memory_controller import AssociativeController
from seed_model.moving_prey import MovingPrey,MovingPreyConfig,new_lifetime,transition
from seed_model.pose import BodyPose
from seed_model.relative_motion_memory import RelativeMotionActionConfig
from seed_model.relative_motion_selector import RelativeMotionSelectorConfig
from seed_model.static_foraging import StaticForagingConfig
SCHEMA=1
def sha(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def cfg():return json.loads((HERE/'config.json').read_text())
def source_digest():
 root=HERE.parents[1]/'seed_model';return sha([(str(p.relative_to(root)),hashlib.sha256(p.read_bytes()).hexdigest())for p in sorted(root.rglob('*.py'))])
def identity(c,m):return sha({'config':sha(c),'manifest':m['manifest_hash'],'runner':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'seed_model':source_digest()})
def scene(c,k,q):
 w=c['world'];rf=k['reflection'];center=(w['triangle_center'][0],w['height']-w['triangle_center'][1]if rf else w['triangle_center'][1]);world=World(w['width'],w['height'],(equilateral_triangle(center,w['triangle_circumradius'],kind='inert_triangle'),));p=c['prey'];prey=tuple(MovingPrey(f'prey-{i}',(x,w['height']-y)if rf else(x,y),p['orbit_radius'],-k['phases'][i]if rf else k['phases'][i],-k['signs'][i]if rf else k['signs'][i],p['speed'],p['energy_yield'],p['radius'],p['reappearance_delay'])for i,(x,y)in enumerate(p['centers']));return MovingPreyConfig(world,prey,StaticForagingConfig(world,()),q=='moving_slow',p['mouth_radius'],p['mouth_forward'])
def relcfg(c,arm):return RelativeMotionActionConfig(**(c['relative_delayed'] if arm=='relative_delayed' else c['relative_short']))
def life(c,k,q,arm,horizon):
 controller=AssociativeController(enabled=True,memory_config=AssociativeMemoryConfig(**c['legacy_memory'],representation=CANDIDATE_LOCAL_V1));rc=relcfg(c,arm);st=new_lifetime(scene(c,k,q),BodyPose(**k['pose']),energy=c['initial']['energy'],controller=controller,spatial_memory_enabled=True,guidance_enabled=True,relative_motion_enabled=True,relative_memory_config=rc,relative_selector_config=RelativeMotionSelectorConfig(c['relative_selector']['exploration_probability'],arm=='relative_frozen'));rng=np.random.default_rng(k['controller_seed']);rows=[];total=0.
 for _ in range(horizon):
  before=st;r=transition(st,scene(c,k,q),controller_rng=rng,controller=controller);st=r.state;total+=r.observer.final_energy;d=st.guidance_diagnostics;s=d.relative_selection if d else None;updates=[] if st.relative_memory_state is None else st.relative_memory_state.last_delayed_updates
  rows.append({'step':st.step_index,'energy_before':before.organism.energy,'energy_after':r.observer.final_energy,'captures':list(r.observer.consumed_identifiers),'issued_action':list(r.observer.issued_action),'mode':r.decision.mode,'authority':r.observer.motor_authority,'relative':None if s is None else {'eligible':s.eligible,'fallback':s.fallback_reason,'selected_key':s.selected_key,'exploration':s.used_exploration,'alternatives':[{'alternative':a.action.alternative,'score':a.score,'key':a.key}for a in s.alternatives]},'pending_return_count':0 if st.relative_memory_state is None else len(st.relative_memory_state.pending),'delayed_updates':[{'decision_transition':u.decision_transition,'duration':u.duration,'return':u.accumulated_return,'value_before':u.value_before,'value_after':u.value_after,'terminal_closed':u.terminal_closed}for u in updates],'pose':[st.organism.physical_pose.x,st.organism.physical_pose.y,st.organism.physical_pose.heading],'prey':[{'id':p.identifier,'position':p.position(st.step_index,q=='moving_slow'),'available':p.available}for p in st.prey],'spatial_return':r.observer.motor_authority=='return'})
  if st.terminal:break
 return {'case_id':k['case_id'],'reflection':k['reflection'],'condition':q,'arm':arm,'T':st.step_index,'terminal':st.terminal,'R':total/horizon,'final_energy':st.organism.energy,'censored_pending_count':0 if st.terminal else len(st.relative_memory_state.pending),'trace':rows}
def env():return {'python':platform.python_version(),'numpy':np.__version__}
def valid(s,required):
 if s.get('complete')is not True or s.get('schema')!=SCHEMA or any(s.get(k)!=v for k,v in required.items())or s.get('integrity')!=sha(s.get('record')):raise RuntimeError('incompatible or corrupt checkpoint')
 r=s['record'];
 if len(r.get('trace',()))!=r.get('T') or any(x['step']!=i+1 for i,x in enumerate(r['trace'])):raise RuntimeError('truncated checkpoint')
 return r
def atomic(p,x):
 p.parent.mkdir(parents=True,exist_ok=True);t=p.with_suffix('.tmp');t.write_text(json.dumps(x,separators=(',',':')),encoding='utf-8',newline='\n');t.replace(p)
def main():
 a=argparse.ArgumentParser();a.add_argument('--smoke',action='store_true');a.add_argument('--evaluate',action='store_true');a.add_argument('--assemble',action='store_true');a.add_argument('--max-lifetimes',type=int);a.add_argument('--case-start',type=int,default=0);a.add_argument('--case-count',type=int);x=a.parse_args();mode='smoke'if x.smoke else'evaluation';
 if x.assemble:mode='evaluation'
 c=cfg();m=json.loads((HERE/f'{mode}_manifest.json').read_text());ident=identity(c,m);root=HERE/'results'/f'{mode}_attempts'/ident/'checkpoints';records=[];done=0
 for k in m['cases'][x.case_start:None if x.case_count is None else x.case_start+x.case_count]:
  for q in m['conditions']:
   for arm in m['arms']:
    p=root/f'{k["case_id"]}_{q}_{arm}.json';need={'experiment_id':'EXP-007','mode':mode,'case_id':k['case_id'],'condition':q,'arm':arm,'horizon':m['horizon'],'input_identity':ident,'config_hash':sha(c),'manifest_hash':m['manifest_hash']}
    if p.exists():records.append(valid(json.loads(p.read_text()),need));continue
    if x.assemble:raise RuntimeError(f'missing checkpoint: {p.name}')
    if x.max_lifetimes is not None and done>=x.max_lifetimes:return
    r=life(c,k,q,arm,m['horizon']);atomic(p,{**need,'schema':SCHEMA,'complete':True,'record':r,'integrity':sha(r),'environment':env(),'git':os.popen('git rev-parse HEAD').read().strip()});records.append(r);done+=1;print(f'completed {mode} {k["case_id"]}/{q}/{arm}',flush=True)
 if x.assemble:
  import gzip
  with gzip.open(HERE/'results'/'evaluation.json.gz','wt',encoding='utf-8',newline='\n')as f:json.dump({'records':records,'input_identity':ident,'config_hash':sha(c),'manifest_hash':m['manifest_hash'],'environment':env(),'executable_commit':os.popen('git rev-parse HEAD').read().strip()},f,separators=(',',':'))
if __name__=='__main__':main()
