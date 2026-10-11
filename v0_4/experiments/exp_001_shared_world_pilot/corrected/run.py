"""Atomic resumable collection with frozen implementation and configuration identity."""
from __future__ import annotations
import argparse
from dataclasses import asdict
import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
sys.path.insert(0,str(ROOT))
from v0_4.reference.associative_memory import AssociativeMemoryConfig
from v0_4.reference.memory_controller import AssociativeController
from v0_4.reference.geometry import World,equilateral_triangle
from v0_4.reference.pose import BodyPose
from v0_4.reference.moving_prey import MovingPrey
from v0_4.seed_model.controller import birth
from v0_4.seed_model.embodiment import Body, valid_pose, overlaps
from v0_4.seed_model.world import WorldConfig,WorldState,transition

SCHEMA=3


def sha(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def config(): return json.loads((HERE/'config.json').read_text())


def seeded(c,domain,index):
    seed=int(hashlib.sha256(f'{domain}/{c["root_seed"]}/{index}'.encode()).hexdigest()[:16],16)
    return np.random.default_rng(seed)


def scene(c,case):
    w,p=c['world'],c['prey']; body=Body(**c['body']); reflected=case['reflection']
    center=w['triangle_center']; cy=w['height']-center[1] if reflected else center[1]
    world=World(w['width'],w['height'],(equilateral_triangle((center[0],cy),w['triangle_circumradius'],
        -w['triangle_orientation_rad'] if reflected else w['triangle_orientation_rad']),))
    prey=tuple(MovingPrey(f'prey-{i}',(x,w['height']-y if reflected else y),p['orbit_radius'],
        -case['phases'][i] if reflected else case['phases'][i],
        -case['signs'][i] if reflected else case['signs'][i],p['speed'],p['energy_yield'],
        body.prey_radius,p['reappearance_delay']) for i,(x,y) in enumerate(p['centers']))
    return WorldConfig(world,body,c['metabolic_cost'],c['moving'],False,body.mouth_radius,
                       body.mouth_forward,c['contact_substeps']),prey


def make_case(c,index,domain=None):
    domain=c['seed_domain'] if domain is None else domain
    g=seeded(c,domain+'/initial',index); initial=c['initial']; w=c['world']
    reflection=bool(g.integers(2)); poses=[]
    for right in (False,True):
        x=float(g.uniform(*initial['x_range'])); y=float(g.uniform(*initial['y_range']))
        h=math.radians(float(g.uniform(*initial['heading_degrees_range'])))
        if right: x,h=w['width']-x,math.pi-h
        if reflection: y,h=w['height']-y,-h
        poses.append([x,y,h])
    # Assignment uses a private start stream before controller seeds are allocated.
    if g.integers(2): poses.reverse()
    case={'case_id':f'{index:03d}','reflection':reflection,'poses':poses,
          'controller_seeds':[int(g.integers(2**63)) for _ in poses],
          'phases':[float(g.uniform(0,2*math.pi)) for _ in c['prey']['centers']],
          'signs':[1 if i%2==0 else -1 for i in range(len(c['prey']['centers']))],
          'allocation_seed':int(g.integers(2**63))}
    sc,_=scene(c,case)
    if not all(valid_pose(sc.world,BodyPose(*p),sc.body) for p in poses):
        raise ValueError('configured starting ranges produced an invalid body pose')
    if overlaps(sc.body.polygon(BodyPose(*poses[0])),sc.body.polygon(BodyPose(*poses[1]))):
        raise ValueError('overlapping starts')
    return case


def manifest(c):
    value={'schema':SCHEMA,'config_hash':sha(c),'seed_domain':c['seed_domain'],
           'cases':[make_case(c,i) for i in range(c['cases'])]}
    return {**value,'manifest_hash':sha(value)}


def atomic(path,value):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(path.name+'.tmp')
    data=json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    if path.name.endswith('.gz'): data=gzip.compress(data,mtime=0)
    with tmp.open('wb') as f: f.write(data); f.flush(); os.fsync(f.fileno())
    tmp.replace(path)


def read(path):
    path=Path(path); data=path.read_bytes()
    return json.loads(gzip.decompress(data) if path.name.endswith('.gz') else data)


def source_hashes():
    files=list((ROOT/'v0_4/reference').glob('*.py'))
    files += [ROOT/'v0_4/__init__.py',ROOT/'v0_4/experiments/__init__.py',HERE.parent/'__init__.py']
    files += [ROOT/'v0_4/seed_model'/f for f in ('__init__.py','controller.py','embodiment.py','world.py')]
    files += [HERE/f for f in ('__init__.py','run.py','analyze.py','render.py','config.json','case_manifest.json')]
    return {p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)}


def identity(c,m): return sha({'schema':SCHEMA,'config':sha(c),'manifest':m['manifest_hash'],'sources':source_hashes()})


def prepare():
    c=config(); atomic(HERE/'case_manifest.json',manifest(c))
    atomic(HERE/'execution_snapshot.json',{'schema':SCHEMA,'config':c,'manifest_hash':manifest(c)['manifest_hash'],
        'source_hashes':source_hashes(),'input_identity':identity(c,manifest(c)),
        'outputs':'results/<input_identity>/checkpoints/<case>_<condition>.json.gz; analysis.json; views/',
        'selection_rule':c['representative_rule'],'stopping_rule':'8 bundles, 32 worlds, 48 lives, 1024 transitions'})


def seal():
    frozen=read(HERE/'execution_snapshot.json'); c=config(); m=read(HERE/'case_manifest.json')
    if frozen['input_identity']!=identity(c,m): raise RuntimeError('snapshot sources changed')
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    for path,digest in frozen['source_hashes'].items():
        data=subprocess.check_output(['git','show',f'{commit}:{path}'],cwd=ROOT)
        if hashlib.sha256(data).hexdigest()!=digest:
            raise RuntimeError(f'uncommitted runtime input: {path}')
    atomic(HERE/'execution_record.json',{'executable_commit':commit,**frozen})
    return commit


def verified_inputs():
    c=config(); m=read(HERE/'case_manifest.json'); frozen=read(HERE/'execution_record.json')
    if m!=manifest(c) or frozen['input_identity']!=identity(c,m):
        raise RuntimeError('incompatible executable/configuration/manifest identity; refuse reuse')
    return c,m,frozen


def initial_world(c,case,condition):
    sc,prey=scene(c,case); indices=[0] if condition=='A1' else [1] if condition=='A2' else [0,1]
    controllers=tuple(AssociativeController(memory_config=AssociativeMemoryConfig(**c['memory'])) for _ in indices)
    states=tuple(birth(controller,c['initial']['energy']) for controller in controllers)
    state=WorldState(tuple(BodyPose(*case['poses'][i]) for i in indices),states,prey)
    rngs=tuple(np.random.default_rng(case['controller_seeds'][i]) for i in indices)
    return sc,state,controllers,rngs,np.random.default_rng(case['allocation_seed']),indices


def life(c,case,condition):
    sc,state,controllers,rngs,alloc,indices=initial_world(c,case,condition)
    rows=[]
    for _ in range(c['horizon']):
        state,row=transition(state,sc,controllers,rngs,alloc,condition=='C'); rows.append(row)
    outcomes=[]
    for i,role in enumerate(indices):
        own=[r['organisms'][i] for r in rows]; feeding=[r['step'] for r in rows if r['organisms'][i]['fed_ids']]
        death=next((r['step'] for r in rows if r['organisms'][i]['terminal']),None)
        outcomes.append({'role':role+1,'R':sum(o['energy'] for o in own)/c['horizon'],'terminal_step':death,
            'survivor':death is None,'captures':sum(len(o['fed_ids']) for o in own),
            'first_capture':feeding[0] if feeding else None,'feeding_steps':feeding,
            'absorbed_energy':sum(o['absorbed_energy'] for o in own),
            'offered_energy':sum(o['offered_energy'] for o in own),
            'metabolic_total':sum(o['metabolic_cost'] for o in own),
            'contact_transitions':sum(o['contact'] for o in own),
            'exposure_rays':sum(o['exposure_rays'] for o in own),
            'final_energy':own[-1]['energy'],'energy_history':[o['energy'] for o in own]})
    return {'case_id':case['case_id'],'condition':condition,'horizon':c['horizon'],
            'roles':[i+1 for i in indices],'outcomes':outcomes,'trace':rows}


def required(c,m,frozen,case,condition):
    return {'schema':SCHEMA,'input_identity':frozen['input_identity'],'executable_commit':frozen['executable_commit'],
            'config_hash':sha(c),'manifest_hash':m['manifest_hash'],'case_id':case['case_id'],
            'condition':condition,'horizon':c['horizon']}


def validate(path,expected):
    try: saved=read(path)
    except (OSError,ValueError,EOFError) as exc: raise RuntimeError(f'corrupt checkpoint {path}') from exc
    if any(saved.get(k)!=v for k,v in expected.items()) or saved.get('complete') is not True:
        raise RuntimeError(f'incompatible checkpoint {path}')
    record=saved.get('record')
    if saved.get('record_integrity')!=sha(record): raise RuntimeError(f'checkpoint integrity failure {path}')
    if record['case_id']!=expected['case_id'] or record['condition']!=expected['condition'] or record['horizon']!=expected['horizon']:
        raise RuntimeError('checkpoint cell mismatch')
    if [r['step'] for r in record['trace']]!=list(range(1,expected['horizon']+1)):
        raise RuntimeError('incomplete world trace')
    expected_roles=[1] if expected['condition']=='A1' else [2] if expected['condition']=='A2' else [1,2]
    if record['roles']!=expected_roles or any(len(r['organisms'])!=len(expected_roles) for r in record['trace']):
        raise RuntimeError('checkpoint organism count mismatch')
    return record


def root_for(frozen): return HERE/'results'/frozen['input_identity']


def run(max_worlds=None):
    c,m,frozen=verified_inputs(); root=root_for(frozen)/'checkpoints'; completed=0
    for case in m['cases']:
        for condition in c['conditions']:
            path=root/f'{case["case_id"]}_{condition}.json.gz'; req=required(c,m,frozen,case,condition)
            if path.exists(): validate(path,req); continue
            if max_worlds is not None and completed>=max_worlds: return
            record=life(c,case,condition)
            atomic(path,{**req,'complete':True,'record_integrity':sha(record),'record':record})
            completed+=1; print(f'completed {case["case_id"]}/{condition}',flush=True)


def collect():
    c,m,frozen=verified_inputs(); root=root_for(frozen); records=[]
    for case in m['cases']:
        for condition in c['conditions']:
            path=root/'checkpoints'/f'{case["case_id"]}_{condition}.json.gz'
            if not path.exists(): raise RuntimeError(f'missing completed world: {path.name}')
            records.append(validate(path,required(c,m,frozen,case,condition)))
    if len(records)!=32 or sum(len(r['outcomes']) for r in records)!=48:
        raise RuntimeError('expected exactly 32 worlds and 48 organism lives')
    return c,frozen,root,records


def main():
    p=argparse.ArgumentParser();p.add_argument('--prepare',action='store_true');p.add_argument('--seal',action='store_true')
    p.add_argument('--pilot',action='store_true');p.add_argument('--max-worlds',type=int);p.add_argument('--analyze',action='store_true');p.add_argument('--render',action='store_true')
    a=p.parse_args()
    if a.prepare: prepare();print('prepared execution snapshot')
    if a.seal: print('sealed executable',seal())
    if a.pilot: run(a.max_worlds)
    if a.analyze:
        from v0_4.experiments.exp_001_shared_world_pilot.corrected.analyze import analyze
        print(json.dumps(analyze(),indent=2))
    if a.render:
        from v0_4.experiments.exp_001_shared_world_pilot.corrected.render import render
        render()

if __name__=='__main__':main()
