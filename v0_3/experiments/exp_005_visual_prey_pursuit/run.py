"""Resumable frozen-input runner for EXP-005."""
from __future__ import annotations
import argparse,gzip,hashlib,json,math,sys,os
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent; sys.path.insert(0,str(HERE.parents[1]))
from seed_model.associative_memory import AssociativeMemoryConfig,CANDIDATE_LOCAL_V1
from seed_model.geometry import World,equilateral_triangle
from seed_model.memory_controller import AssociativeController
from seed_model.instinct import read_local_field
from seed_model.moving_prey import MovingPrey,MovingPreyConfig,new_lifetime,observe,transition
from seed_model.pose import BodyPose
from seed_model.randomness import rng
from seed_model.static_foraging import StaticForagingConfig
CONDITIONS=('static_small','moving_slow')
def sha(x): return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def cfg(): return json.loads((HERE/'config.json').read_text())
def make_case(c,n,phase):
 g=rng(f'exp005/{phase}/initial',c['root_seed'],n); i=c['initial']; x=float(g.uniform(*i['x_range'])); y=float(g.uniform(*i['y_range'])); h=math.radians(float(g.uniform(*i['heading_degrees_range']))); reflection=bool(n%2)
 if reflection:y=c['world']['height']-y;h=-h
 e=rng(f'exp005/{phase}/environment',c['root_seed'],n)
 return {'case_id':f'{n:03d}','reflection':reflection,'pose':{'x':x,'y':y,'heading':h},'phases':[float(e.uniform(0,2*math.pi)) for _ in range(2)],'signs':[1 if n%2==0 else -1,-1 if n%2==0 else 1],'controller_seed':int(e.integers(0,2**63))}
def manifest(c,phase,count):
 m={'experiment_id':c['experiment_id'],'phase':phase,'config_hash':sha(c),'arms':c['arms'],'conditions':CONDITIONS,'cases':[make_case(c,n,phase) for n in range(count)]};m['manifest_hash']=sha(m);return m
def scene(c,k,q):
 w=c['world'];rf=k['reflection'];cy=w['height']-w['triangle_center'][1] if rf else w['triangle_center'][1];world=World(w['width'],w['height'],(equilateral_triangle((w['triangle_center'][0],cy),w['triangle_circumradius'],kind='inert_triangle'),));p=c['prey']; centers=[(x,w['height']-y) if rf else (x,y) for x,y in p['centers']]
 prey=tuple(MovingPrey(f'prey-{i}',centers[i],p['orbit_radius'],-k['phases'][i] if rf else k['phases'][i],-k['signs'][i] if rf else k['signs'][i],p['speed'],p['energy_yield'],prey_radius=p['radius'],reappearance_delay=p['reappearance_delay']) for i in range(2))
 return MovingPreyConfig(world,prey,StaticForagingConfig(world,()),q=='moving_slow',p['mouth_radius'],p['mouth_forward'])
RECORD_SCHEMA = 2

def life(c,k,q,a,horizon,trace=True):
 local=a!='recovery_rom'; controller=AssociativeController(enabled=True,memory_config=AssociativeMemoryConfig(**c['memory'],representation=CANDIDATE_LOCAL_V1)) if local else None;sc=scene(c,k,q);st=new_lifetime(sc,BodyPose(**k['pose']),energy=c['initial']['energy'],controller=controller,spatial_memory_enabled=a=='recovery_local_spatial');g=np.random.default_rng(k['controller_seed']); rows=[];total=0
 for z in range(horizon):
  before=st;r=transition(st,sc,controller_rng=g,controller=controller);st=r.state;total+=r.observer.final_energy
  if trace:
   _nearest,_obstacle,segments=read_local_field(observe(before,sc).ray_profiles)
   rows.append({'step':st.step_index,'energy':r.observer.final_energy,'fed_ids':list(r.observer.consumed_identifiers),'terminal':r.observer.terminal,'motor_authority':r.observer.motor_authority,'issued_action':r.observer.issued_action,'effective_action':r.observer.effective_action,'decision_mode':r.decision.mode,'selection_source':r.observer.selection_source,'compact_candidate_count':sum(s.is_compact for s in segments),'retrieval_hits':r.observer.retrieval_hits,'offered_energy':r.observer.offered_food_energy,'absorbed_energy':r.observer.absorbed_food_energy,'net_energy':r.observer.final_energy-before.organism.energy,'association_update':None if r.observer.memory_update is None else {'reward':r.observer.memory_update.reward,'credited_key_count':len(r.observer.memory_update.credited_keys),'evicted':r.observer.memory_update.evicted_key is not None},'anchor':None if st.anchor is None else [st.anchor.x,st.anchor.y],'pose':[st.organism.physical_pose.x,st.organism.physical_pose.y,st.organism.physical_pose.heading],'prey_before':[{'id':item.identifier,'position':item.position(before.step_index,sc.moving),'available':item.available} for item in before.prey],'prey_after':[{'id':item.identifier,'position':item.position(st.step_index,sc.moving),'available':item.available} for item in st.prey]})
  if st.terminal:break
 return {'case_id':k['case_id'],'reflection':k['reflection'],'condition':q,'arm':a,'T':st.step_index,'R':total/horizon,'terminal':st.terminal,'horizon_survivor':not st.terminal and st.step_index==horizon,'final_energy':st.organism.energy,'trace':rows}
def executable_identity(c,m):
 files=('config.json','evaluation_manifest.json','smoke_manifest.json','run.py','analyze.py')
 hashes={f:hashlib.sha256((HERE/f).read_bytes()).hexdigest() for f in files}
 return sha({'config_hash':sha(c),'manifest_hash':m['manifest_hash'],'files':hashes}),hashes
def atomic(path,value):
 path.parent.mkdir(parents=True,exist_ok=True); tmp=path.with_suffix('.tmp')
 with tmp.open('w',encoding='utf-8') as f: json.dump(value,f,separators=(',',':')); f.flush(); os.fsync(f.fileno())
 tmp.replace(path)
def required_record(c,m,mode,k,q,a,horizon,ident):
 return {'experiment_id':c['experiment_id'],'mode':mode,'case_id':k['case_id'],'condition':q,'arm':a,'horizon':horizon,'config_hash':sha(c),'manifest_hash':m['manifest_hash'],'input_identity':ident,'record_schema':RECORD_SCHEMA}
def validate_saved(path,required):
 try: saved=json.loads(path.read_text(encoding='utf-8'))
 except (OSError,json.JSONDecodeError) as exc: raise RuntimeError(f'corrupted checkpoint {path}') from exc
 if any(saved.get(x)!=y for x,y in required.items()) or not saved.get('complete'):
  raise RuntimeError(f'incompatible checkpoint {path}')
 if saved.get('record_integrity') != sha(saved.get('record')):
  raise RuntimeError(f'corrupted checkpoint {path}')
 return saved['record']
def run(c,m,horizon,root,mode,case_start=0,case_count=None,max_lifetimes=None):
 ident,_=executable_identity(c,m); out=[]; cases=m['cases'][case_start:None if case_count is None else case_start+case_count]
 completed=0
 for k in cases:
  for q in CONDITIONS:
   for a in m['arms']:
    if max_lifetimes is not None and completed >= max_lifetimes: return out
    path=root/f"{k['case_id']}_{q}_{a}.json"; required=required_record(c,m,mode,k,q,a,horizon,ident)
    if path.exists():
     out.append(validate_saved(path,required)); continue
    record=json.loads(json.dumps(life(c,k,q,a,horizon))); out.append(record)
    atomic(path,{**required,'complete':True,'record':record,'record_integrity':sha(record)}); completed+=1
    print(f'completed {mode} {k["case_id"]}/{q}/{a}',flush=True)
  print('completed',m['phase'],'case',k['case_id'],flush=True)
 return out
def collect(c,m,horizon,root,mode):
 ident,hashes=executable_identity(c,m); records=[]
 for k in m['cases']:
  for q in CONDITIONS:
   for a in m['arms']:
    p=root/f"{k['case_id']}_{q}_{a}.json"; required=required_record(c,m,mode,k,q,a,horizon,ident)
    if not p.exists(): raise RuntimeError(f'missing checkpoint {p.name}')
    records.append(validate_saved(p,required))
 return records,ident,hashes
def main():
 p=argparse.ArgumentParser();p.add_argument('--prepare',action='store_true');p.add_argument('--verify-manifests',action='store_true');p.add_argument('--smoke',action='store_true');p.add_argument('--evaluate',action='store_true');p.add_argument('--case-start',type=int,default=0);p.add_argument('--case-count',type=int);p.add_argument('--max-lifetimes',type=int);p.add_argument('--assemble',action='store_true');x=p.parse_args();c=cfg()
 if x.prepare:
  for phase,n in [('evaluation',c['cases']),('smoke',c['smoke_cases'])]:(HERE/f'{phase}_manifest.json').write_text(json.dumps(manifest(c,phase,n),indent=2)+'\n')
 if x.verify_manifests:
  for phase,n in [('evaluation',c['cases']),('smoke',c['smoke_cases'])]:
   m=json.loads((HERE/f'{phase}_manifest.json').read_text());assert m['manifest_hash']==sha({k:v for k,v in m.items() if k!='manifest_hash'}) and m['cases']==[make_case(c,i,phase) for i in range(n)]
 print('manifests verified')
 if x.smoke:
  m=json.loads((HERE/'smoke_manifest.json').read_text());ident,_=executable_identity(c,m);root=HERE/'results'/'smoke_attempts'/ident/'checkpoints';d=run(c,m,c['smoke_horizon'],root,'smoke',max_lifetimes=x.max_lifetimes)
  if x.max_lifetimes is not None and len(d) < 12:
   print('smoke batch persisted')
  else:
   all_records,_,_=collect(c,m,c['smoke_horizon'],root,'smoke');atomic(root.parent/'smoke.json',{'records':all_records,'input_identity':ident,'persistence_reuse_verified':len(d)==12});print('smoke verified')
 if x.evaluate:
  m=json.loads((HERE/'evaluation_manifest.json').read_text());run(c,m,c['horizon'],HERE/'results'/'attempts'/executable_identity(c,m)[0]/'checkpoints','evaluation',x.case_start,x.case_count,x.max_lifetimes)
 if x.assemble:
  m=json.loads((HERE/'evaluation_manifest.json').read_text());root=HERE/'results'/'attempts'/executable_identity(c,m)[0]/'checkpoints';records,ident,hashes=collect(c,m,c['horizon'],root,'evaluation')
  with gzip.open(HERE/'results'/'evaluation.json.gz','xt',encoding='utf-8') as f:json.dump({'records':records,'manifest_hash':m['manifest_hash'],'config_hash':sha(c),'input_identity':ident,'executable_inputs':hashes},f)
if __name__=='__main__':main()
