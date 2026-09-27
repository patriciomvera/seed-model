"""Resumable EXP-006 runner. Evaluation exists but must not run before a later freeze."""
from __future__ import annotations
import argparse, hashlib, json, os, platform, sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent; sys.path.insert(0,str(HERE.parents[1]))
from seed_model.associative_memory import AssociativeMemoryConfig, CANDIDATE_LOCAL_V1
from seed_model.geometry import World, equilateral_triangle
from seed_model.memory_controller import AssociativeController
from seed_model.moving_prey import MovingPrey, MovingPreyConfig, new_lifetime, transition
from seed_model.pose import BodyPose
from seed_model.relative_motion_memory import RelativeMotionActionConfig
from seed_model.relative_motion_selector import RelativeMotionSelectorConfig
from seed_model.static_foraging import StaticForagingConfig
RECORD_SCHEMA=1
def sha(v): return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def cfg(): return json.loads((HERE/'config.json').read_text())
def scene(c,k,condition):
 w=c['world']; rf=k['reflection']; center=(w['triangle_center'][0],w['height']-w['triangle_center'][1] if rf else w['triangle_center'][1]); world=World(w['width'],w['height'],(equilateral_triangle(center,w['triangle_circumradius'],kind='inert_triangle'),)); p=c['prey']; prey=[]
 for i,(x,y) in enumerate(p['centers']):
  prey.append(MovingPrey(f'prey-{i}',(x,w['height']-y) if rf else (x,y),p['orbit_radius'],-k['phases'][i] if rf else k['phases'][i],-k['signs'][i] if rf else k['signs'][i],p['speed'],p['energy_yield'],p['radius'],p['reappearance_delay']))
 return MovingPreyConfig(world,tuple(prey),StaticForagingConfig(world,()),condition=='moving_slow',p['mouth_radius'],p['mouth_forward'])
def life(c,k,condition,arm,horizon):
 controller=AssociativeController(enabled=True,memory_config=AssociativeMemoryConfig(**c['legacy_memory'],representation=CANDIDATE_LOCAL_V1)); guidance=arm!='legacy_local_spatial'; relative=arm.startswith('relative_'); frozen=arm=='relative_frozen'; sc=scene(c,k,condition); st=new_lifetime(sc,BodyPose(**k['pose']),energy=c['initial']['energy'],controller=controller,spatial_memory_enabled=True,guidance_enabled=guidance,relative_motion_enabled=relative,relative_memory_config=RelativeMotionActionConfig(**c['relative_memory']),relative_selector_config=RelativeMotionSelectorConfig(c['relative_selector']['exploration_probability'],frozen)); rng=np.random.default_rng(k['controller_seed']); rows=[]; total=0.0
 for _ in range(horizon):
  before=st; result=transition(st,sc,controller_rng=rng,controller=controller); st=result.state; total+=result.observer.final_energy; diagnostic=st.guidance_diagnostics
  rows.append({'step':st.step_index,'energy_after':result.observer.final_energy,'captures':list(result.observer.consumed_identifiers),'issued_action':result.observer.issued_action,'authority':result.observer.motor_authority,'mode':result.decision.mode,'relative':None if diagnostic is None or diagnostic.relative_selection is None else {'eligible':diagnostic.relative_selection.eligible,'fallback':diagnostic.relative_selection.fallback_reason,'selected_key':diagnostic.relative_selection.selected_key,'exploration':diagnostic.relative_selection.used_exploration},'relative_update':None if diagnostic is None or diagnostic.relative_memory_update is None else {'new_keys':list(diagnostic.relative_memory_update.credited_keys),'reward':diagnostic.relative_memory_update.reward}})
  if st.terminal: break
 return {'case_id':k['case_id'],'condition':condition,'arm':arm,'T':st.step_index,'R':total/horizon,'terminal':st.terminal,'trace':rows}
def source_digest():
 root=HERE.parents[1]/'seed_model'; files=sorted(path for path in root.rglob('*.py')); return sha([(str(path.relative_to(root)),hashlib.sha256(path.read_bytes()).hexdigest()) for path in files])
def identity(c,m): return sha({'config':sha(c),'manifest':m['manifest_hash'],'runner':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'manifest_tool':hashlib.sha256((HERE/'manifest_tool.py').read_bytes()).hexdigest(),'seed_model':source_digest()})
def atomic(path,value):
 path.parent.mkdir(parents=True,exist_ok=True); temp=path.with_suffix('.tmp')
 with temp.open('w',encoding='utf-8',newline='\n') as f: json.dump(value,f,separators=(',',':')); f.flush(); os.fsync(f.fileno())
 temp.replace(path)
def environment(): return {'python':platform.python_version(),'numpy':np.__version__}
def validate_checkpoint(saved, required):
 if saved.get('complete') is not True or saved.get('record_schema') != RECORD_SCHEMA: raise RuntimeError('incomplete or unsupported checkpoint')
 if any(saved.get(key)!=value for key,value in required.items()): raise RuntimeError('incompatible checkpoint envelope')
 record=saved.get('record')
 if not isinstance(record,dict) or saved.get('integrity') != sha(record): raise RuntimeError('corrupt checkpoint payload')
 if any(record.get(key)!=required[key] for key in ('case_id','condition','arm')): raise RuntimeError('checkpoint payload identifiers differ')
 horizon=required['horizon']; steps=record.get('trace'); total=record.get('T')
 if isinstance(total,bool) or not isinstance(total,int) or not 0 <= total <= horizon or not isinstance(steps,list) or len(steps)!=total: raise RuntimeError('truncated checkpoint payload')
 if any(item.get('step') != index + 1 for index,item in enumerate(steps)): raise RuntimeError('unordered checkpoint transitions')
 if bool(record.get('terminal')) != (total < horizon): raise RuntimeError('invalid checkpoint terminal status')
 if saved.get('provenance',{}).get('environment') != environment(): raise RuntimeError('incompatible checkpoint environment')
 return record
def main():
 p=argparse.ArgumentParser(); p.add_argument('--verify-manifests',action='store_true'); p.add_argument('--smoke',action='store_true'); p.add_argument('--evaluate',action='store_true'); p.add_argument('--max-lifetimes',type=int); a=p.parse_args(); c=cfg()
 if a.smoke and a.evaluate: p.error('--smoke and --evaluate are mutually exclusive')
 if a.max_lifetimes is not None and a.max_lifetimes < 1: p.error('--max-lifetimes must be positive')
 if a.verify_manifests or a.smoke or a.evaluate:
  from manifest_tool import validate
  for phase in ('evaluation','smoke'): validate(c,json.loads((HERE/f'{phase}_manifest.json').read_text()),phase)
 if not (a.smoke or a.evaluate): return
 mode='smoke' if a.smoke else 'evaluation'; m=json.loads((HERE/f'{mode}_manifest.json').read_text()); ident=identity(c,m); root=HERE/'results'/f'{mode}_attempts'/ident/'checkpoints'; done=0
 for k in m['cases']:
  for condition in m['conditions']:
   for arm in m['arms']:
    path=root/f'{k["case_id"]}_{condition}_{arm}.json'; required={'experiment_id':'EXP-006','mode':mode,'case_id':k['case_id'],'condition':condition,'arm':arm,'horizon':m['horizon'],'input_identity':ident,'config_hash':sha(c),'manifest_hash':m['manifest_hash']}
    if path.exists():
     validate_checkpoint(json.loads(path.read_text()),required)
     continue
    if a.max_lifetimes is not None and done>=a.max_lifetimes: return
    record=life(c,k,condition,arm,m['horizon']); atomic(path,{**required,'record_schema':RECORD_SCHEMA,'complete':True,'record':record,'integrity':sha(record),'provenance':{'environment':environment(),'git':os.popen('git rev-parse HEAD').read().strip()}}); done+=1; print(f'completed {mode} {k["case_id"]}/{condition}/{arm}',flush=True)
if __name__=='__main__': main()
