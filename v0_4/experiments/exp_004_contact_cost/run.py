"""Fresh paired collection, atomic completed-world reuse and frozen source identity."""
from __future__ import annotations
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import asdict
import hashlib
from pathlib import Path
import subprocess
import sys
import time
import numpy as np

HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[2]; sys.path.insert(0,str(ROOT))
from v0_4.experiments.exp_003_food_value_obstacles import run as prior
from v0_4.experiments.exp_004_contact_cost import adapter
from v0_4.reference.pose import BodyPose
from v0_4.seed_model.embodiment import overlaps, valid_pose

SCHEMA=6
atomic,read,sha=prior.atomic,prior.read,prior.sha


def config(): return read(HERE/'config.json')


def initial_world(c,case,arm):
    sc,state,controllers,rngs,allocation,objects=prior.initial_world(c,case,'C_O2_U')
    properties=tuple(adapter.Interaction(o['id'],j,c['conditions'][arm] if j else 0,j>0) for j,o in enumerate(objects))
    return sc,state,controllers,rngs,allocation,properties


def outcomes(c,rows):
    result=prior.outcomes(c,rows)
    for i,o in enumerate(result):
        for field in ('metabolic_applied','contact_requested','contact_applied','cap_loss'):
            o[field]=sum(r['organisms'][i]['ledger'][field] for r in rows)
        o['contact_episodes']=sum(e['role']==i+1 for row in rows for e in row['episode_starts'])
        o['early_alive']=not rows[min(128,len(rows))-1]['organisms'][i]['terminal']
        o['early_energy']=rows[min(128,len(rows))-1]['organisms'][i]['energy']
    return result


def life(c,case,arm):
    sc,state,controllers,rngs,alloc,properties=initial_world(c,case,arm)
    env=adapter.new_environment(2,properties); rows=[]
    for _ in range(c['horizon']):
        state,env,row=adapter.transition(state,sc,controllers,rngs,alloc,env,properties,
            c['release_distance_body_lengths']*sc.body.length)
        rows.append(row)
    geometry={'objects':[{**asdict(p),'vertices':sc.world.objects[p.polygon_index].vertices} for p in properties],
              'prey':[asdict(p) for p in initial_world(c,case,arm)[1].prey]}
    return {'case_id':case['case_id'],'condition':arm,'roles':[1,2],'horizon':c['horizon'],
        'geometry':geometry,'geometry_hash':sha(geometry),'trace':rows,'outcomes':outcomes(c,rows),
        'final_environment':env,'final_signature':{'state':asdict(state),
            'organism_rngs':[g.bit_generator.state for g in rngs],'allocation_rng':alloc.bit_generator.state}}


def manifest(c):
    value={'schema':SCHEMA,'config_hash':sha(c),'seed_domain':c['seed_domain'],
        'cases':[prior.prior.make_case(c,i) for i in range(c['cases'])],'conditions':list(c['conditions'])}
    return {**value,'manifest_hash':sha(value)}


def source_hashes():
    hashes=prior.source_hashes()
    paths=list(HERE.glob('*.py'))+list(HERE.glob('*.cjs'))+[HERE/n for n in ('config.json','case_manifest.json','PROTOCOL.md')]
    hashes.update({p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
    return dict(sorted(hashes.items()))


def identity(c,m): return sha({'schema':SCHEMA,'config':c,'manifest':m,'sources':source_hashes(),'runtime':prior.prior.runtime()})


def prepare():
    c=config(); m=manifest(c); atomic(HERE/'case_manifest.json',m)
    for case in m['cases']:
        sc,state,*_=initial_world(c,case,'K0')
        if not all(valid_pose(sc.world,p,sc.body) for p in state.poses): raise RuntimeError('invalid initial body')
    atomic(HERE/'execution_snapshot.json',{'schema':SCHEMA,'config':c,'manifest_hash':m['manifest_hash'],
        'source_hashes':source_hashes(),'runtime':prior.prior.runtime(),'input_identity':identity(c,m),
        'stopping_rule':f"{c['cases']} bundles; {2*c['cases']} worlds; {4*c['cases']} lives; {c['horizon']} transitions"})


def seal():
    if (HERE/'execution_record.json').exists(): raise RuntimeError('seal already exists; never reseal')
    f=read(HERE/'execution_snapshot.json'); c=config(); m=read(HERE/'case_manifest.json')
    if f['input_identity']!=identity(c,m): raise RuntimeError('prepared sources changed')
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    for path,digest in f['source_hashes'].items():
        if hashlib.sha256(subprocess.check_output(['git','show',f'{commit}:{path}'],cwd=ROOT)).hexdigest()!=digest:
            raise RuntimeError(f'uncommitted source {path}')
    atomic(HERE/'execution_record.json',{'executable_commit':commit,**f}); return commit


def verified_inputs():
    c=config(); m=read(HERE/'case_manifest.json'); f=read(HERE/'execution_record.json')
    if m!=manifest(c) or f['input_identity']!=identity(c,m): raise RuntimeError('incompatible executable/config/manifest/runtime')
    return c,m,f


def root_for(f): return HERE/'results'/f['input_identity']


def required(c,m,f,case,arm):
    return {'schema':SCHEMA,'input_identity':f['input_identity'],'executable_commit':f['executable_commit'],
        'config_hash':sha(c),'manifest_hash':m['manifest_hash'],'case_id':case['case_id'],'condition':arm,'horizon':c['horizon']}


def validate(path,expected,c,case):
    r=prior.prior.validate(path,expected)
    sc,state,_,_,_,properties=initial_world(c,case,r['condition'])
    geometry={'objects':[{**asdict(p),'vertices':sc.world.objects[p.polygon_index].vertices} for p in properties],
              'prey':[asdict(p) for p in state.prey]}
    if r['geometry_hash']!=sha(r['geometry']) or sha(geometry)!=r['geometry_hash']: raise RuntimeError('geometry mismatch')
    if sha(outcomes(c,r['trace']))!=sha(r['outcomes']): raise RuntimeError('individual outcomes mismatch')
    env=adapter.new_environment(2,properties); energies=[s.energy for s in state.controllers]; terminals=[False,False]
    for row in r['trace']:
        step=row['step']; events=row['solver_events']; poses=[BodyPose(*o['pose']) for o in row['organisms']]
        for event in events:
            i=event['role']-1
            if terminals[i] or event['phase'] not in ('turn','translation') or not 0<=event['substep']<sc.contact_substeps:
                raise RuntimeError('invalid solver event')
            polygon=sc.body.polygon(BodyPose(*event['candidate']))
            hits=[o.object_id for o in properties if overlaps(polygon,sc.world.objects[o.polygon_index])]
            wall=not all(1e-8<=x<=sc.world.width-1e-8 and 1e-8<=y<=sc.world.height-1e-8 for x,y in polygon.vertices)
            if hits!=event['object_ids'] or wall!=event['wall']: raise RuntimeError('false polygon collision attribution')
            if not valid_pose(sc.world,BodyPose(*event['accepted_before']),sc.body): raise RuntimeError('invalid solver accepted pose')
        env,starts,requests=adapter.start_episodes(env,events,properties,step)
        if sha(starts)!=sha(row['episode_starts']): raise RuntimeError('episode start mismatch')
        for i,own in enumerate(row['organisms']):
            offered=sum(.25 for identifier in own['fed_ids'] if identifier in ('prey-0','prey-1'))
            if len(set(own['fed_ids']))!=len(own['fed_ids']) or offered!=.25*len(own['fed_ids']): raise RuntimeError('invalid food identity')
            m=0 if terminals[i] else c['metabolic_cost']; contact=sum(e['requested_cost'] for e in requests[i])
            ledger=adapter.ledger(energies[i],m,contact,offered)
            # Exact numeric equality treats JSON 0 and 0.0 identically; no tolerance
            # or skipped fields. Source and whole-record integrity hashes stay strict.
            if ledger!=own['ledger'] or sha(requests[i])!=sha(own['contact_requests']): raise RuntimeError('energy ledger mismatch')
            final=min(1,ledger['after_debit']+offered)
            if own['energy']!=final or own['terminal']!=(final<=0) or own['metabolic_cost']!=m or own['offered_energy']!=offered or own['absorbed_energy']!=ledger['food_absorbed']:
                raise RuntimeError('consequence mismatch')
            if abs(final-energies[i]-ledger['food_absorbed']+ledger['metabolic_applied']+ledger['contact_applied'])>1e-12: raise RuntimeError('unbalanced ledger')
            if terminals[i] and (offered or contact or own['authority']!='terminal'): raise RuntimeError('inactive body charged or fed')
            if not valid_pose(sc.world,poses[i],sc.body): raise RuntimeError('invalid accepted body')
            energies[i]=final; terminals[i]=own['terminal']
        env,ends,gaps=adapter.finish_episodes(env,poses,terminals,sc,properties,step,c['release_distance_body_lengths']*sc.body.length)
        if sha(env)!=sha(row['environment']) or sha(ends)!=sha(row['episode_ends']) or sha(gaps)!=sha(row['polygon_separations']):
            raise RuntimeError('episode latch/release mismatch')
    if sha(env)!=sha(r['final_environment']): raise RuntimeError('final episode state mismatch')
    for i,o in enumerate(r['outcomes']):
        if abs(c['initial']['energy']+o['absorbed_energy']-o['metabolic_applied']-o['contact_applied']-o['final_energy'])>1e-12:
            raise RuntimeError('life ledger mismatch')
        if r['final_signature']['state']['controllers'][i]['energy']!=o['final_energy']: raise RuntimeError('final state mismatch')
    return r


def write_world(c,case,arm,path,req):
    r=life(c,case,arm); atomic(path,{**req,'complete':True,'record_integrity':sha(r),'record':r}); validate(path,req,c,case)


def run(max_worlds=None,workers=4):
    c,m,f=verified_inputs(); root=root_for(f); jobs=[]; reused=0
    for case in m['cases']:
        for arm in c['conditions']:
            path=root/'checkpoints'/f'{case["case_id"]}_{arm}.json.gz'; req=required(c,m,f,case,arm)
            if path.exists(): validate(path,req,c,case); reused+=1
            else: jobs.append((case,arm,path,req))
    if max_worlds is not None: jobs=jobs[:max_worlds]
    start=time.perf_counter(); done=0
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures={pool.submit(write_world,c,case,arm,path,req):(case,arm) for case,arm,path,req in jobs}
        for future in as_completed(futures):
            case,arm=futures[future]
            try: future.result()
            except Exception as exc:
                atomic(root/'failure.json',{'case_id':case['case_id'],'arm':arm,'error':repr(exc)}); raise
            done+=1; print(f'completed {case["case_id"]}/{arm} ({done}/{len(jobs)} new; {reused} reused)',flush=True)
    log=root/'collection_sessions.json'; sessions=read(log) if log.exists() else []
    sessions.append({'new_worlds':done,'reused_worlds':reused,'workers':workers,'wall_seconds':time.perf_counter()-start})
    atomic(log,sessions)


def collection():
    c,m,f=verified_inputs(); root=root_for(f)
    missing=[f'{case["case_id"]}_{arm}' for case in m['cases'] for arm in c['conditions'] if not (root/'checkpoints'/f'{case["case_id"]}_{arm}.json.gz').exists()]
    if missing: raise RuntimeError(f'missing {len(missing)} completed worlds: {missing[:5]}')
    return c,m,f,root


def bundles():
    c,m,f,root=collection()
    for case in m['cases']:
        yield case,{arm:validate(root/'checkpoints'/f'{case["case_id"]}_{arm}.json.gz',required(c,m,f,case,arm),c,case) for arm in c['conditions']}


def smoke():
    c=config(); c['horizon']=128; checks=[]
    for i in range(2):
        case=prior.prior.make_case(c,i,c['engineering_domain'])
        for arm in c['conditions']:
            r=life(c,case,arm); parity=None
            if arm=='K0':
                sc,state,ctrls,rngs,alloc,_=prior.initial_world(c,case,'C_O2_U')
                old=[]
                for _ in range(128): state,row=prior.simulator.transition(state,sc,ctrls,rngs,alloc,True); old.append(row)
                extra=('ledger','contact_requests','ordinary_mode','candidate_scores','selected_key')
                core=[{**row,'organisms':[{k:v for k,v in o.items() if k not in extra} for o in row['organisms']]} for row in r['trace']]
                core=[{k:v for k,v in row.items() if k in old[0]} for row in core]
                if sha(core)!=sha(old) or sha(r['final_signature'])!=sha({'state':asdict(state),'organism_rngs':[g.bit_generator.state for g in rngs],'allocation_rng':alloc.bit_generator.state}):
                    raise RuntimeError('zero-cost exact parity failed')
                parity=True
            atomic(HERE/'engineering_smoke'/f'{i:03d}_{arm}.json.gz',r)
            checks.append({'case':i,'arm':arm,'transitions':128,'zero_cost_exact_parity':parity})
            print('smoke',i,arm,flush=True)
    atomic(HERE/'smoke_checks.json',{'worlds':4,'lives':8,'checks':checks})


def main():
    p=argparse.ArgumentParser()
    for flag in ('prepare','seal','smoke','evaluate','validate','analyze','render'): p.add_argument('--'+flag,action='store_true')
    p.add_argument('--workers',type=int,default=4);p.add_argument('--max-worlds',type=int);a=p.parse_args()
    if a.smoke: smoke()
    if a.prepare: prepare()
    if a.seal: print('sealed',seal(),flush=True)
    if a.evaluate: run(a.max_worlds,a.workers)
    if a.validate: print('validated',sum(len(w) for _,w in bundles()),'worlds',flush=True)
    if a.analyze:
        from v0_4.experiments.exp_004_contact_cost.analyze import analyze
        print(analyze(),flush=True)
    if a.render:
        from v0_4.experiments.exp_004_contact_cost.render import render
        render()


if __name__=='__main__': main()
