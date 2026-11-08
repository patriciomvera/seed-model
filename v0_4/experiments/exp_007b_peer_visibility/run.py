"""EXP-007B local base lives, discarded one-step branches and separate freeze."""
from __future__ import annotations
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from copy import deepcopy
from dataclasses import asdict, replace
import hashlib
from pathlib import Path
import subprocess
import sys
import time
import numpy as np

HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[2]; sys.path.insert(0,str(ROOT))
if not __package__: __package__='v0_4.experiments.exp_007b_peer_visibility'
from v0_4.experiments.exp_007_dyadic_competition import run as original
from v0_4.reference.geometry import World
from v0_4.reference.pose import BodyPose
from v0_4.seed_model.embodiment import valid_pose, overlaps
from . import adapter, observer, counterfactual

LABEL='EXP-007B — Does seeing the other larva change the next turn?'
SOURCE_COMMIT='ec62185f7255053150fd2864333431e5bb9cec9a'
ARMS=('L','D'); MODES=('C',); SCHEMA=1
part_a=original.part_a
atomic, read, sha=original.atomic, original.read, original.sha


def config(): return read(HERE/'config.json')


def manifest(c):
    source=read(original.HERE/'case_manifest.json')
    value={'label':LABEL,'schema':SCHEMA,'source_commit':SOURCE_COMMIT,'source_manifest_hash':source['manifest_hash'],
        'config_hash':sha(c),'cases':deepcopy(source['cases']),'arms':list(ARMS),'modes':['C']}
    return {**value,'manifest_hash':sha(value)}


def engineering_cases(c): return original.manifest(c,'engineering',2)['cases']


def initial_world(c,case,arm,mode='C'):
    if mode!='C': raise ValueError('EXP-007B has only the ordinary physical visible base')
    sc,state,controllers,rngs,allocation,_,roles=original.initial_world(c,case,arm,'C')
    sc=replace(sc,world=World(sc.world.width,sc.world.height,()))
    return sc,state,controllers,rngs,allocation,(),roles


def stream_audit(c):
    entries=[deepcopy(x) for x in read(original.HERE/'stream_audit.json')['streams'] if x['partition']=='evaluation']
    eng=original.manifest(c,'engineering',2)
    seeds=[('mapping',eng['mapping_seed'])]+[(f'role_assignment/{h}',s) for h,s in eng['role_assignment_seeds'].items()]
    seeds += [(case['case_id']+'/'+k,v) for case in eng['cases'] for k,v in case['stream_seeds'].items()]
    for name,s in seeds:
        entries.append({'partition':'engineering','component':name,'seed':s,'initial_rng_fingerprint':sha(np.random.default_rng(s).bit_generator.state)})
    s=original.seed(c,'analysis','bootstrap',c['analysis']['bootstrap_seed'])
    entries.append({'partition':'analysis','component':'bootstrap','seed':s,'initial_rng_fingerprint':sha(np.random.default_rng(s).bit_generator.state)})
    if len({e['seed'] for e in entries})!=len(entries): raise RuntimeError('unexpected stream overlap')
    old={e['seed'] for e in read(original.HERE/'stream_audit.json')['streams']}
    if any(e['seed'] in old for e in entries if e['partition']!='evaluation'): raise RuntimeError('new engineering/analysis overlaps historical stream')
    for case in manifest(c)['cases']+engineering_cases(c):
        signatures={}
        for arm in ARMS:
            sc,state,_,rngs,allocation,properties,roles=initial_world(c,case,arm)
            if sc.world.objects or properties: raise RuntimeError('static geometry remains')
            for i,r in enumerate(rngs):
                if sha(r.bit_generator.state)!=sha(np.random.default_rng(case['controller_seeds'][i]).bit_generator.state): raise RuntimeError('actual private RNG mismatch')
            if sha(allocation.bit_generator.state)!=sha(np.random.default_rng(case['allocation_seed']).bit_generator.state): raise RuntimeError('actual allocation RNG mismatch')
            sig=sha(asdict(state))
            if signatures and signatures['birth']!=sig: raise RuntimeError('L/D birth not matched')
            signatures['birth']=sig
    return {'label':LABEL,'streams':entries,'evaluation_reused_intentionally':True,'new_partitions_disjoint':True,
        'actual_constructor_states_verified':True,'counterfactual_rngs':'independent exact clones; no new branch seed'}


def life(c,case,arm,mode='C',instrument=True):
    sc,state,controllers,rngs,allocation,properties,roles=initial_world(c,case,arm,mode)
    geometry=part_a.geometry(sc,state,properties,c,case)
    env=part_a.physical.new_environment(2,());rows=[];encounters=[];previous_visible=[False,False]
    initial={'state':asdict(state),'rngs':[deepcopy(r.bit_generator.state) for r in rngs],'allocation_rng':deepcopy(allocation.bit_generator.state)}
    for _ in range(c['horizon']):
        before=state; saved=counterfactual.snapshot(state,rngs,allocation,env) if instrument else None
        signatures=[sha({'state':asdict(s),'rng':r.bit_generator.state}) for s,r in zip(state.controllers,rngs)]
        proposals={}
        state,env,row=adapter.transition(state,sc,controllers,rngs,allocation,env,(),c['release_distance_body_lengths']*sc.body.length,
            part_a.prior.appearance(c,case),c['conditions'][arm],c['world_modes']['C'],roles,instrument=instrument,captured_proposals=proposals)
        row['controller_signatures_before']=signatures
        row['controller_signatures_after']=[sha({'state':asdict(s),'rng':r.bit_generator.state}) for s,r in zip(state.controllers,rngs)]
        if instrument:
            screen=counterfactual.screen(before,sc,row,previous_visible,c['analysis']['start_contact_tolerance'])
            post=counterfactual.snapshot(state,rngs,allocation,env)
            for i,s in enumerate(screen):
                if s['qualifies']: encounters.append(counterfactual.encounter(c,case,arm,sc,controllers,saved,i,proposals,row,post))
            if sha(counterfactual.snapshot(state,rngs,allocation,env))!=sha(post): raise RuntimeError('branches changed visible base')
            row['encounter_screen']=screen;previous_visible=[s['visible'] for s in screen]
        rows.append(row)
    return {'label':LABEL,'case_id':case['case_id'],'partition':case['partition'],'arm':arm,'mode':'C','mapping':case['food_hue'],
        'roles':roles,'horizon':c['horizon'],'initial':initial,'geometry':geometry,'trace':rows,'encounters':encounters,
        'outcomes':observer.outcomes(c,rows,roles) if instrument else None,'final_state':asdict(state),'final_environment':env,
        'rngs':[r.bit_generator.state for r in rngs],'allocation_rng':allocation.bit_generator.state}


def source_hashes():
    hashes=original.source_hashes()
    inherited=[original.HERE/n for n in ('execution_record.json','raw_manifest.json') if (original.HERE/n).exists()]
    inherited += [original.HERE/'results'/read(original.HERE/'execution_record.json')['input_identity']/'raw_manifest.json']
    paths=inherited+list(HERE.rglob('*.py'))+list(HERE.glob('*.cjs'))+[HERE/n for n in ('PROTOCOL.md','config.json','case_manifest.json','stream_audit.json','ENGINEERING.md','engineering_checks.json','engineering_playback_checks.json','full_checks.xml','historical_integrity.json')]
    paths += [ROOT/'docs/v0_4/EXP_007B_PEER_VISIBILITY_CODEX_HANDOFF.md']
    hashes.update({p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
    return dict(sorted(hashes.items()))


def identity(c,m): return sha({'schema':SCHEMA,'configuration':c,'manifest':m,'source_hashes':source_hashes(),'runtime':original.part_a.prior.prior.prior.prior.runtime()})


def inherited_inputs():
    original.verified_inputs()
    for name in ('config.json','case_manifest.json','execution_record.json'):
        p=original.HERE/name
        if p.read_bytes()!=subprocess.check_output(['git','show',SOURCE_COMMIT+':'+p.relative_to(ROOT).as_posix()]): raise RuntimeError('historical input differs '+name)


def prepare():
    inherited_inputs();c=config();old=original.config()
    allowed={'experiment_id','label','engineering_domain','removed_static_objects','representative_rule','analysis','world_modes'}
    if any(c[k]!=v for k,v in old.items() if k not in allowed): raise RuntimeError('inherited setting changed')
    if c['horizon']!=1024 or c['cases']!=16 or c['world_modes']!={'C':old['world_modes']['C']}: raise RuntimeError('cohort or physics changed')
    m=manifest(c);atomic(HERE/'case_manifest.json',m);atomic(HERE/'stream_audit.json',stream_audit(c))
    atomic(HERE/'execution_snapshot.json',{'label':LABEL,'schema':SCHEMA,'input_identity':identity(c,m),'source_hashes':source_hashes(),
        'runtime':original.part_a.prior.prior.prior.prior.runtime(),'manifest_hash':m['manifest_hash'],'source_commit':SOURCE_COMMIT,
        'workload':{'cases':16,'base_worlds':32,'individual_lives':64,'horizon':1024}})


def seal():
    if (HERE/'execution_record.json').exists(): raise RuntimeError('EXP-007B seal exists; never reseal')
    c=config();m=read(HERE/'case_manifest.json');f=read(HERE/'execution_snapshot.json')
    if f['input_identity']!=identity(c,m): raise RuntimeError('prepared inputs changed')
    commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    for p,h in f['source_hashes'].items():
        if hashlib.sha256(subprocess.check_output(['git','show',commit+':'+p])).hexdigest()!=h: raise RuntimeError('uncommitted source '+p)
    atomic(HERE/'execution_record.json',{**f,'freeze_commit':commit});print(LABEL,'sealed',commit,flush=True)


def verified_inputs():
    inherited_inputs();c=config();m=read(HERE/'case_manifest.json');f=read(HERE/'execution_record.json')
    if m!=manifest(c) or f['input_identity']!=identity(c,m) or read(HERE/'stream_audit.json')!=stream_audit(c): raise RuntimeError('EXP-007B frozen identity changed')
    return c,m,f


def root_for(f): return HERE/'results'/f['input_identity']


def expected(c,m,f,case,arm):
    return {'label':LABEL,'schema':SCHEMA,'input_identity':f['input_identity'],'freeze_commit':f['freeze_commit'],
        'config_hash':sha(c),'manifest_hash':m['manifest_hash'],'case_id':case['case_id'],'arm':arm,'mode':'C'}


def validate(path,required,c,case):
    from .validation import validate_record
    e=read(path)
    if any(e.get(k)!=v for k,v in required.items()) or not e.get('complete') or sha(e['record'])!=e['record_integrity']: raise RuntimeError('checkpoint identity/integrity mismatch')
    validate_record(c,case,required['arm'],'C',e['record']);return e['record']


def write_world(c,m,f,case,arm,path):
    r=life(c,case,arm);atomic(path,{**expected(c,m,f,case,arm),'complete':True,'record_integrity':sha(r),'record':r})
    validate(path,expected(c,m,f,case,arm),c,case)


def evaluate(workers=2):
    c,m,f=verified_inputs();root=root_for(f);jobs=[];reused=0;start=time.perf_counter()
    for case in m['cases']:
        for arm in ARMS:
            p=root/'checkpoints'/f'{case["case_id"]}_{arm}.json.gz'
            if p.exists(): validate(p,expected(c,m,f,case,arm),c,case);reused+=1
            else: jobs.append((case,arm,p))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures={pool.submit(write_world,c,m,f,case,arm,p):(case,arm) for case,arm,p in jobs}
        for i,future in enumerate(as_completed(futures),1):
            case,arm=futures[future];future.result();print(LABEL,'completed',case['case_id'],arm,f'({i}/{len(jobs)} new; {reused} reused)',flush=True)
    p=root/'collection_sessions.json';sessions=read(p) if p.exists() else []
    sessions.append({'label':LABEL,'new_worlds':len(jobs),'reused_worlds':reused,'workers':workers,'seconds':time.perf_counter()-start});atomic(p,sessions)


def bundles():
    c,m,f=verified_inputs();root=root_for(f)
    if any(not (root/'checkpoints'/f'{case["case_id"]}_{arm}.json.gz').exists() for case in m['cases'] for arm in ARMS): raise RuntimeError('incomplete fixed cohort')
    for case in m['cases']:
        yield case,{arm:{'C':validate(root/'checkpoints'/f'{case["case_id"]}_{arm}.json.gz',expected(c,m,f,case,arm),c,case)} for arm in ARMS}


def main():
    if hasattr(sys.stdout,'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
    p=argparse.ArgumentParser(description=LABEL)
    for name in ('smoke','prepare','seal','evaluate','validate','analyze','render'): p.add_argument('--'+name,action='store_true')
    p.add_argument('--workers',type=int,default=2);args=p.parse_args()
    if args.smoke:
        from .engineering import smoke
        smoke()
    if args.prepare: prepare()
    if args.seal: seal()
    if args.evaluate: evaluate(args.workers)
    if args.validate: print(LABEL,'validated worlds',sum(2 for _ in bundles()),flush=True)
    if args.analyze:
        from .analyze import analyze
        analyze()
    if args.render:
        from .render import render
        render()


if __name__=='__main__': main()
