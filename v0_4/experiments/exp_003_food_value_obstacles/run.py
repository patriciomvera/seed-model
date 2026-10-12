"""New scene/orchestration only; immutable corrected transition and controller are reused."""
from __future__ import annotations
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from copy import deepcopy
from dataclasses import asdict, replace
import hashlib
import math
from pathlib import Path
import subprocess
import sys
import time
import numpy as np

HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[2]; sys.path.insert(0,str(ROOT))
from v0_4.experiments.exp_002_shared_world_evaluation import run as prior
from v0_4.seed_model import world as simulator
from v0_4.seed_model.controller import choose_action
from v0_4.reference.geometry import Polygon,World
from v0_4.reference.pose import BodyPose
from v0_4.experiments.exp_003_food_value_obstacles.observer import activate,diagnostics,Visits

SCHEMA=5
atomic,read,sha=prior.atomic,prior.read,prior.sha


def config(): return read(HERE/'config.json')


def cells(c): return [f'{v}_{o}_{f}' for v in c['visibility'] for o in c['obstacle_levels'] for f in c['food_yields']]


def scene(c,case,cell):
    if c['added_obstacles']['vertices']!=8: raise ValueError('handoff requires exact octagons')
    v,o,f=cell.split('_'); sc,prey=prior.scene(c,case); polygons=list(sc.world.objects)
    objects=[{'id':'triangle','center':[c['world']['triangle_center'][0],
        c['world']['height']-c['world']['triangle_center'][1] if case['reflection'] else c['world']['triangle_center'][1]]}]
    if o=='O2':
        for i,center in enumerate(c['added_obstacles']['centers']):
            radius=c['added_obstacles']['circumradius_body_lengths']*sc.body.length
            vertices=tuple((center[0]+radius*math.cos(k*math.pi/4),center[1]+radius*math.sin(k*math.pi/4)) for k in range(8))
            if case['reflection']: vertices=tuple((x,sc.world.height-y) for x,y in vertices)
            polygons.append(Polygon(vertices,'inert_octagon'))
            objects.append({'id':f'obstacle-{i}','center':[center[0],sc.world.height-center[1] if case['reflection'] else center[1]]})
    sc=replace(sc,world=World(sc.world.width,sc.world.height,tuple(polygons)))
    prey=tuple(replace(p,energy_yield=c['food_yields'][f][i]) for i,p in enumerate(prey))
    return sc,prey,objects


def initial_world(c,case,cell):
    sc,prey,objects=scene(c,case,cell)
    _,state,controllers,rngs,allocation,indices=prior.initial_world(c,case,'B')
    return sc,replace(state,prey=prey),controllers,rngs,allocation,objects


def outcomes(c,rows):
    result=[]
    for i in range(2):
        own=[row['organisms'][i] for row in rows]; energy=[o['energy'] for o in own]
        sources={identifier:[row['step'] for row in rows if identifier in row['organisms'][i]['fed_ids']] for identifier in ('prey-0','prey-1')}
        fed=[row['step'] for row in rows if row['organisms'][i]['fed_ids']]
        death=next((row['step'] for row in rows if row['organisms'][i]['terminal']),None)
        offered=sum(o['offered_energy'] for o in own); absorbed=sum(o['absorbed_energy'] for o in own)
        result.append({'role':i+1,'R':sum(energy)/c['horizon'],'terminal_step':death,'survivor':death is None,
            'final_energy':energy[-1],'captures':sum(len(o['fed_ids']) for o in own),'feeding_steps':fed,
            'first_capture':fed[0] if fed else None,'captures_by_source':{k:len(v) for k,v in sources.items()},
            'first_capture_by_source':{k:v[0] if v else None for k,v in sources.items()},
            'offered_energy':offered,'absorbed_energy':absorbed,'cap_loss':offered-absorbed,
            'metabolic_total':sum(o['metabolic_cost'] for o in own),'energy_history':energy,
            'active_pretransition_count':sum(o['authority']!='terminal' for o in own),
            'contact_transitions':sum(o['contact'] for o in own),'exposure_rays':sum(o['exposure_rays'] for o in own)})
    return result


def life(c,case,cell,instrument=True,diagnostic_horizon=None,include_signature=False):
    sc,state,controllers,rngs,alloc,objects=initial_world(c,case,cell); rows=[]
    window=c['analysis']['early_window'] if diagnostic_horizon is None else diagnostic_horizon
    visits=Visits(state.poses,objects,sc,c['analysis'])
    for _ in range(c['horizon']):
        before=state; copied=[deepcopy(g) for g in rngs]
        state,row=simulator.transition(state,sc,controllers,rngs,alloc,cell.startswith('C_'))
        ordinary=[]
        for i,own in enumerate(row['organisms']):
            mode=own['mode']
            if own['authority'] in ('return','recovery'):
                current=activate(before); rays=simulator.observe(current,sc,i,cell.startswith('C_'))
                mode=choose_action(current.controllers[i],rays,controllers[i],copied[i]).associative.decision.mode
            ordinary.append(mode)
        row['ordinary_modes']=ordinary
        if instrument and row['step']<=window:
            row['object_diagnostics']=diagnostics(before,sc,cell.startswith('C_'),row,objects,c['analysis']); visits.update(row)
        rows.append(row)
    geometry={'objects':[{**o,'vertices':p.vertices} for o,p in zip(objects,sc.world.objects)],
              'prey':[asdict(p) for p in initial_world(c,case,cell)[1].prey]}
    record={'case_id':case['case_id'],'condition':cell,'roles':[1,2],'horizon':c['horizon'],
        'geometry':geometry,'geometry_hash':sha(geometry),'trace':rows,'outcomes':outcomes(c,rows),
        'early_visits':visits.records,'diagnostic_horizon':min(window,c['horizon']) if instrument else 0}
    if include_signature:
        record['signature']={'state':asdict(state),'organism_rngs':[g.bit_generator.state for g in rngs],
                             'allocation_rng':alloc.bit_generator.state}
    return record


def manifest(c):
    value={'schema':SCHEMA,'config_hash':sha(c),'seed_domain':c['seed_domain'],
           'cases':[prior.make_case(c,i) for i in range(c['cases'])],'cells':cells(c)}
    return {**value,'manifest_hash':sha(value)}


def source_hashes():
    hashes=prior.source_hashes()
    files=list(HERE.glob('*.py'))+[HERE/n for n in ('config.json','case_manifest.json','PROTOCOL.md')]
    hashes.update({p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    return dict(sorted(hashes.items()))


def identity(c,m): return sha({'schema':SCHEMA,'configuration':c,'manifest':m,'sources':source_hashes(),'runtime':prior.runtime()})


def prepare():
    c=config(); m=manifest(c); atomic(HERE/'case_manifest.json',m)
    from v0_4.seed_model.embodiment import valid_pose
    for case in m['cases']:
        sc,_,_=scene(c,case,'B_O2_U')
        if not all(valid_pose(sc.world,BodyPose(*pose),sc.body) for pose in case['poses']):
            raise RuntimeError('invalid full-body start in O2')
    atomic(HERE/'execution_snapshot.json',{'schema':SCHEMA,'config':c,'manifest_hash':m['manifest_hash'],
        'source_hashes':source_hashes(),'runtime':prior.runtime(),'input_identity':identity(c,m),
        'stopping_rule':f"{c['cases']} bundles; {12*c['cases']} worlds; {24*c['cases']} lives; {c['horizon']} transitions"})


def seal():
    frozen=read(HERE/'execution_snapshot.json'); c=config(); m=read(HERE/'case_manifest.json')
    if frozen['input_identity']!=identity(c,m): raise RuntimeError('prepared inputs changed')
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    for path,digest in frozen['source_hashes'].items():
        if hashlib.sha256(subprocess.check_output(['git','show',f'{commit}:{path}'],cwd=ROOT)).hexdigest()!=digest:
            raise RuntimeError(f'uncommitted runtime input {path}')
    atomic(HERE/'execution_record.json',{'executable_commit':commit,**frozen}); return commit


def verified_inputs():
    c=config(); m=read(HERE/'case_manifest.json'); frozen=read(HERE/'execution_record.json')
    if m!=manifest(c) or frozen['input_identity']!=identity(c,m): raise RuntimeError('incompatible runtime/configuration identity')
    return c,m,frozen


def root_for(frozen): return HERE/'results'/frozen['input_identity']


def required(c,m,f,case,cell):
    return {'schema':SCHEMA,'input_identity':f['input_identity'],'executable_commit':f['executable_commit'],
        'config_hash':sha(c),'manifest_hash':m['manifest_hash'],'case_id':case['case_id'],'condition':cell,'horizon':c['horizon']}


def validate(path,expected,c=None):
    r=prior.validate(path,expected)
    if r['geometry_hash']!=sha(r['geometry']): raise RuntimeError('geometry integrity failure')
    if c is not None:
        recalculated=outcomes(c,r['trace'])
        if sha(recalculated)!=sha(r['outcomes']): raise RuntimeError('individual accounting mismatch')
        for i,o in enumerate(r['outcomes']):
            if abs(c['initial']['energy']+o['absorbed_energy']-o['metabolic_total']-o['final_energy'])>1e-12:
                raise RuntimeError('energy ledger mismatch')
            prior_energy=c['initial']['energy']; terminal=False
            for row in r['trace']:
                own=row['organisms'][i]
                if any(identifier not in ('prey-0','prey-1') for identifier in own['fed_ids']):
                    raise RuntimeError('inert obstacle or unknown object consumed')
                expected_cost=0 if terminal else c['metabolic_cost']
                offered=sum(c['food_yields'][r['condition'].split('_')[2]][int(identifier[-1])] for identifier in own['fed_ids'])
                if terminal and (own['fed_ids'] or own['energy']): raise RuntimeError('invalid terminal tail')
                after_cost=max(0,prior_energy-expected_cost); expected_energy=min(1,after_cost+offered)
                if any(abs(a-b)>1e-12 for a,b in ((own['energy'],expected_energy),(own['offered_energy'],offered),
                    (own['absorbed_energy'],expected_energy-after_cost),(own['metabolic_cost'],expected_cost))):
                    raise RuntimeError('transition energy ledger mismatch')
                prior_energy=own['energy']; terminal=own['terminal']
                if row['step']<=min(128,c['horizon']) and (terminal or own['energy']<c['initial']['energy']-row['step']*c['metabolic_cost']-1e-12):
                    raise RuntimeError('early invariant violation')
        if any('object_diagnostics' not in row for row in r['trace'][:min(128,c['horizon'])]):
            raise RuntimeError('missing early diagnostic')
    return r


def run(max_worlds=None,workers=4):
    c,m,f=verified_inputs(); root=root_for(f); jobs=[]; reused=0
    for case in m['cases']:
        for cell in cells(c):
            path=root/'checkpoints'/f'{case["case_id"]}_{cell}.json.gz'; req=required(c,m,f,case,cell)
            if path.exists(): validate(path,req,c); reused+=1
            else: jobs.append((case,cell,path,req))
    if max_worlds is not None: jobs=jobs[:max_worlds]
    start=time.perf_counter(); done=0
    # Bound in-flight results: checkpoint in each worker instead of retaining every trace in the parent.
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures={pool.submit(write_world,c,case,cell,path,req):(case,cell) for case,cell,path,req in jobs}
        for future in as_completed(futures):
            case,cell=futures[future]
            try: future.result()
            except Exception as exc:
                atomic(root/'failure.json',{'case_id':case['case_id'],'cell':cell,'error':repr(exc)}); raise
            done+=1; print(f'completed {case["case_id"]}/{cell} ({done}/{len(jobs)} new; {reused} reused)',flush=True)
    log=root/'collection_sessions.json'; sessions=read(log) if log.exists() else []
    sessions.append({'new_worlds':done,'reused_worlds':reused,'workers':workers,'wall_seconds':time.perf_counter()-start})
    atomic(log,sessions)


def write_world(c,case,cell,path,req):
    r=life(c,case,cell); atomic(path,{**req,'complete':True,'record_integrity':sha(r),'record':r}); validate(path,req,c)


def collection():
    c,m,f=verified_inputs(); root=root_for(f)
    missing=[f'{case["case_id"]}_{cell}' for case in m['cases'] for cell in cells(c)
             if not (root/'checkpoints'/f'{case["case_id"]}_{cell}.json.gz').exists()]
    if missing: raise RuntimeError(f'missing {len(missing)} completed worlds: {missing[:5]}')
    return c,m,f,root


def bundles():
    c,m,f,root=collection()
    for case in m['cases']:
        yield case,{cell:validate(root/'checkpoints'/f'{case["case_id"]}_{cell}.json.gz',required(c,m,f,case,cell),c) for cell in cells(c)}


def smoke():
    c=config(); c['horizon']=128; results=[]
    for i in range(2):
        case=prior.make_case(c,i,c['engineering_domain'])
        for cell in cells(c):
            r=life(c,case,cell,include_signature=True); plain=life(c,case,cell,False,include_signature=True)
            assert r['signature']==plain['signature']
            assert [{k:v for k,v in row.items() if k!='object_diagnostics'} for row in r['trace']]==plain['trace']
            if cell.endswith('O0_U'):
                old=prior.life(c,case,cell[0]); core=[{k:v for k,v in row.items() if k not in ('object_diagnostics','ordinary_modes')} for row in r['trace']]
                assert core==old['trace']
                sc,old_state,controllers,generators,allocation,_=prior.initial_world(c,case,cell[0])
                for _ in range(c['horizon']):
                    old_state,_=simulator.transition(old_state,sc,controllers,generators,allocation,cell[0]=='C')
                assert r['signature']=={'state':asdict(old_state),'organism_rngs':[g.bit_generator.state for g in generators],
                                        'allocation_rng':allocation.bit_generator.state}
            atomic(HERE/'engineering_smoke'/f'{i:03d}_{cell}.json.gz',r)
            results.append({'case':i,'cell':cell,'transitions':128,'neutrality':True,'legacy_trace_parity':cell.endswith('O0_U')})
            print('smoke',i,cell,flush=True)
    atomic(HERE/'smoke_checks.json',{'worlds':len(results),'lives':2*len(results),'checks':results})


def main():
    p=argparse.ArgumentParser()
    for flag in ('prepare','seal','smoke','evaluate','validate','analyze','render'): p.add_argument('--'+flag,action='store_true')
    p.add_argument('--workers',type=int,default=4); p.add_argument('--max-worlds',type=int); a=p.parse_args()
    if a.prepare: prepare()
    if a.seal: print('sealed',seal(),flush=True)
    if a.smoke: smoke()
    if a.evaluate: run(a.max_worlds,a.workers)
    if a.validate:
        count=sum(len(worlds) for _,worlds in bundles()); print('validated',count,'worlds',flush=True)
    if a.analyze:
        from v0_4.experiments.exp_003_food_value_obstacles.analyze import analyze
        print(analyze(),flush=True)
    if a.render:
        from v0_4.experiments.exp_003_food_value_obstacles.render import render
        render()


if __name__=='__main__': main()
