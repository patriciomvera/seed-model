"""EXP-007: fresh matched dyads, independent freeze and local atomic resume."""
from __future__ import annotations
import argparse
from concurrent.futures import ProcessPoolExecutor,as_completed
from copy import deepcopy
from dataclasses import asdict,replace
import hashlib
import math
from pathlib import Path
import subprocess
import sys
import time
import numpy as np

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];sys.path.insert(0,str(ROOT))
from v0_4.experiments.exp_006_feeding_conditioning import run as part_a
from v0_4.experiments.exp_006_feeding_conditioning.controller import CandidateController,CandidateConfig
from v0_4.seed_model.controller import birth
from v0_4.seed_model.embodiment import valid_pose,overlaps
from v0_4.reference.pose import BodyPose
from v0_4.experiments.exp_007_dyadic_competition import adapter,observer

LABEL='EXP-007 — Two larvae competing for moving prey'
ARMS=('L','D');MODES=('S1','S2','P','B','C');SCHEMA=10
atomic,read,sha=part_a.atomic,part_a.read,part_a.sha


def config():return read(HERE/'config.json')


def seed(c,partition,component,*parts):
    domain=c['seed_domain'] if partition=='evaluation' else c['engineering_domain'] if partition=='engineering' else c['analysis']['bootstrap_domain']
    return int(hashlib.sha256('/'.join(map(str,(domain,c['root_seed'],component,*parts))).encode()).hexdigest()[:16],16)


def manifest(c,partition='evaluation',count=None):
    count=c['cases'] if count is None else count
    if count%2:raise ValueError('balanced mappings require an even count')
    mapping_seed=seed(c,partition,'mapping');hues=['red']*(count//2)+['green']*(count//2)
    np.random.default_rng(mapping_seed).shuffle(hues)
    left={};role_seeds={}
    for hue in ('red','green'):
        indices=[i for i,h in enumerate(hues) if h==hue];n=len(indices)
        flags=[True]*(n//2)+[False]*(n-n//2);role_seeds[hue]=seed(c,partition,'role_assignment',hue)
        np.random.default_rng(role_seeds[hue]).shuffle(flags)
        left.update(dict(zip(indices,flags)))
    cases=[]
    for i in range(count):
        streams={name:seed(c,partition,name,i) for name in ('initial','prey','controller_1','controller_2','allocation')}
        rng=np.random.default_rng(streams['initial']);reflection=bool(rng.integers(2));poses=[]
        for side in (0,1):
            x=float(rng.uniform(*c['initial']['x_range']));y=float(rng.uniform(*c['initial']['y_range']))
            h=math.radians(float(rng.uniform(*c['initial']['heading_degrees_range'])))
            if side:x,h=c['world']['width']-x,math.pi-h
            if reflection:y,h=c['world']['height']-y,-h
            poses.append([x,y,h])
        if not left[i]:poses.reverse()
        phases=np.random.default_rng(streams['prey']).uniform(0,2*math.pi,2).tolist()
        cases.append({'case_id':f'{i:03d}' if partition=='evaluation' else f'ENG{i:03d}',
            'partition':partition,'food_hue':hues[i],'role_1_side':'left' if left[i] else 'right',
            'reflection':reflection,'poses':poses,'controller_seeds':[streams['controller_1'],streams['controller_2']],
            'phases':phases,'signs':[1,-1],'allocation_seed':streams['allocation'],'stream_seeds':streams})
    value={'label':LABEL,'schema':SCHEMA,'partition':partition,'config_hash':sha(c),
        'mapping_seed':mapping_seed,'role_assignment_seeds':role_seeds,'cases':cases,'arms':list(ARMS),'modes':list(MODES)}
    return {**value,'manifest_hash':sha(value)}


def stream_audit(c):
    manifests=[manifest(c),manifest(c,'engineering',2)];items=[]
    for m in manifests:
        entries=[('mapping',m['mapping_seed'])]+[(f'role_assignment/{h}',s) for h,s in m['role_assignment_seeds'].items()]
        entries += [(case['case_id']+'/'+k,v) for case in m['cases'] for k,v in case['stream_seeds'].items()]
        for component,value in entries:
            items.append({'partition':m['partition'],'component':component,'seed':value,
                'initial_rng_fingerprint':sha(np.random.default_rng(value).bit_generator.state)})
    items.append({'partition':'analysis','component':'bootstrap','seed':seed(c,'analysis','bootstrap',c['analysis']['bootstrap_seed']),
        'initial_rng_fingerprint':sha(np.random.default_rng(seed(c,'analysis','bootstrap',c['analysis']['bootstrap_seed'])).bit_generator.state)})
    if len({i['seed'] for i in items})!=len(items) or len({i['initial_rng_fingerprint'] for i in items})!=len(items):
        raise RuntimeError('accidental stochastic-component overlap')
    # Verify actual constructor generators, not only descriptive domain strings.
    for m in manifests:
        for case in m['cases']:
            signatures={}
            for arm in ARMS:
                for mode in MODES:
                    _,state,_,rngs,allocation,_,roles=initial_world(c,case,arm,mode)
                    if sha(allocation.bit_generator.state)!=sha(np.random.default_rng(case['allocation_seed']).bit_generator.state):raise RuntimeError('allocation stream mismatch')
                    for i,role in enumerate(roles):
                        if sha(rngs[i].bit_generator.state)!=sha(np.random.default_rng(case['controller_seeds'][role-1]).bit_generator.state):raise RuntimeError('private stream mismatch')
                        sig=sha({'state':asdict(state.controllers[i]),'pose':asdict(state.poses[i]),'rng':rngs[i].bit_generator.state})
                        # L and D birth states are identical, enabling matched comparisons.
                        if role in signatures and sig!=signatures[role]:raise RuntimeError('birth state/stream is not matched')
                        signatures[role]=sig
    return {'label':LABEL,'all_components_disjoint_across_partitions':True,'intentional_matching':'same role within bundle across arms/world modes',
        'streams':items,'actual_constructor_streams_verified':True}


def initial_world(c,case,arm,mode):
    if arm not in ARMS or mode not in MODES:raise ValueError('unknown EXP-007 condition')
    old=deepcopy(c);old['conditions']={'C+':{'color':True,'learning':True}}
    sc,state,_,rngs,allocation,properties=part_a.prior.initial_world(old,case,'C+')
    roles=tuple(c['world_modes'][mode]['roles'])
    controllers=tuple(CandidateController(CandidateConfig(**c['candidate_memory']),arm=='L',c['metabolic_cost']) for _ in roles)
    state=replace(state,poses=tuple(state.poses[r-1] for r in roles),
        controllers=tuple(birth(ctrl,c['initial']['energy']) for ctrl in controllers))
    return sc,state,controllers,tuple(rngs[r-1] for r in roles),allocation,properties,roles


def life(c,case,arm,mode,instrument=True):
    sc,state,controllers,rngs,allocation,properties,roles=initial_world(c,case,arm,mode)
    geometry=part_a.geometry(sc,state,properties,c,case)
    env=part_a.physical.new_environment(len(roles),properties);rows=[]
    initial={'state':asdict(state),'rngs':[r.bit_generator.state for r in rngs],'allocation_rng':allocation.bit_generator.state}
    for _ in range(c['horizon']):
        before=[sha({'state':asdict(s),'rng':r.bit_generator.state}) for s,r in zip(state.controllers,rngs)]
        state,env,row=adapter.transition(state,sc,controllers,rngs,allocation,env,properties,
            c['release_distance_body_lengths']*sc.body.length,part_a.prior.appearance(c,case),c['conditions'][arm],
            c['world_modes'][mode],roles,instrument=instrument)
        row['controller_signatures_before']=before
        row['controller_signatures_after']=[sha({'state':asdict(s),'rng':r.bit_generator.state}) for s,r in zip(state.controllers,rngs)]
        rows.append(row)
    return {'label':LABEL,'case_id':case['case_id'],'partition':case['partition'],'arm':arm,'mode':mode,'mapping':case['food_hue'],
        'roles':roles,'horizon':c['horizon'],'initial':initial,'geometry':geometry,'trace':rows,
        'outcomes':observer.outcomes(c,rows,roles) if instrument else None,
        'final_state':asdict(state),'final_environment':env,
        'rngs':[r.bit_generator.state for r in rngs],'allocation_rng':allocation.bit_generator.state}


def source_hashes():
    hashes=part_a.source_hashes();p=part_a.HERE/'execution_record.json'
    hashes[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    paths=list(HERE.rglob('*.py'))+list(HERE.glob('*.cjs'))+[HERE/n for n in ('PROTOCOL.md','config.json','case_manifest.json','stream_audit.json')]
    hashes.update({p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
    return dict(sorted(hashes.items()))


def identity(c,m):return sha({'schema':SCHEMA,'configuration':c,'manifest':m,'source_hashes':source_hashes(),'runtime':part_a.prior.prior.prior.prior.runtime()})


def prepare():
    from v0_4.reference.instinct import APPROACH_ALIGN_DEG
    part_a.verified_inputs();c=config()
    inherited=part_a.config()
    for name in ('world','prey','body','initial','metabolic_cost','moving','contact_substeps','memory','candidate_memory','food_yields','added_obstacles','contact_cost','release_distance_body_lengths','terminal_body'):
        if c[name]!=inherited[name]:raise RuntimeError('Part A setting changed: '+name)
    if c['cases']!=16 or c['horizon']!=1024 or APPROACH_ALIGN_DEG!=10:raise RuntimeError('fixed workload/alignment changed')
    m=manifest(c);audit=stream_audit(c);atomic(HERE/'case_manifest.json',m);atomic(HERE/'stream_audit.json',audit)
    for case in m['cases']:
        sc,state,*_=initial_world(c,case,'L','C')
        if not all(valid_pose(sc.world,p,sc.body) for p in state.poses) or overlaps(sc.body.polygon(state.poses[0]),sc.body.polygon(state.poses[1])):
            raise RuntimeError('invalid birth geometry')
    for hue in ('red','green'):
        stratum=[x for x in m['cases'] if x['food_hue']==hue]
        if len(stratum)!=8 or sum(x['role_1_side']=='left' for x in stratum)!=4:raise RuntimeError('mapping/role imbalance')
    atomic(HERE/'execution_snapshot.json',{'label':LABEL,'schema':SCHEMA,'input_identity':identity(c,m),
        'source_hashes':source_hashes(),'runtime':part_a.prior.prior.prior.prior.runtime(),'manifest_hash':m['manifest_hash'],
        'workload':{'bundles':16,'worlds':160,'individual_lives':256,'horizon':1024},
        'part_a_commit':'2f4631c4e272e838bd6068b9b3c76355548b4479'})


def seal():
    if (HERE/'execution_record.json').exists():raise RuntimeError('EXP-007 seal exists; never reseal')
    f=read(HERE/'execution_snapshot.json');c=config();m=read(HERE/'case_manifest.json')
    if f['input_identity']!=identity(c,m):raise RuntimeError('prepared source identity changed')
    commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    for path,digest in f['source_hashes'].items():
        if hashlib.sha256(subprocess.check_output(['git','show',commit+':'+path])).hexdigest()!=digest:raise RuntimeError('uncommitted source '+path)
    atomic(HERE/'execution_record.json',{**f,'freeze_commit':commit});print(LABEL,'sealed',commit,flush=True)


def verified_inputs():
    part_a.verified_inputs();c=config();m=read(HERE/'case_manifest.json');f=read(HERE/'execution_record.json')
    if m!=manifest(c) or f['input_identity']!=identity(c,m):raise RuntimeError('EXP-007 frozen inputs changed')
    if read(HERE/'stream_audit.json')!=stream_audit(c):raise RuntimeError('actual stream audit mismatch')
    return c,m,f


def root_for(f):return HERE/'results'/f['input_identity']


def expected(c,m,f,case,arm,mode):
    return {'label':LABEL,'schema':SCHEMA,'input_identity':f['input_identity'],'freeze_commit':f['freeze_commit'],
        'config_hash':sha(c),'manifest_hash':m['manifest_hash'],'case_id':case['case_id'],'arm':arm,'mode':mode}


def validate(path,required,c,case):
    from v0_4.experiments.exp_007_dyadic_competition.validation import validate_record
    envelope=read(path)
    if any(envelope.get(k)!=v for k,v in required.items()) or not envelope.get('complete'):raise RuntimeError('checkpoint assignment/identity mismatch')
    value=envelope['record']
    if sha(value)!=envelope['record_integrity']:raise RuntimeError('checkpoint integrity mismatch')
    validate_record(c,case,required['arm'],required['mode'],value)
    return value


def write_world(c,m,f,case,arm,mode,path):
    value=life(c,case,arm,mode);required=expected(c,m,f,case,arm,mode)
    atomic(path,{**required,'complete':True,'record_integrity':sha(value),'record':value})
    validate(path,required,c,case)


def evaluate(workers=2):
    c,m,f=verified_inputs();root=root_for(f);jobs=[];reused=0;start=time.perf_counter()
    for case in m['cases']:
        for arm in ARMS:
            for mode in MODES:
                p=root/'checkpoints'/f'{case["case_id"]}_{arm}_{mode}.json.gz';req=expected(c,m,f,case,arm,mode)
                if p.exists():validate(p,req,c,case);reused+=1
                else:jobs.append((case,arm,mode,p))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures={pool.submit(write_world,c,m,f,case,arm,mode,p):(case,arm,mode) for case,arm,mode,p in jobs}
        for index,future in enumerate(as_completed(futures),1):
            case,arm,mode=futures[future];future.result();print(LABEL,'completed',case['case_id'],arm,mode,f'({index}/{len(jobs)} new; {reused} reused)',flush=True)
    p=root/'collection_sessions.json';sessions=read(p) if p.exists() else []
    sessions.append({'label':LABEL,'new_worlds':len(jobs),'reused_worlds':reused,'workers':workers,'seconds':time.perf_counter()-start})
    atomic(p,sessions)


def bundles():
    c,m,f=verified_inputs();root=root_for(f)
    if any(not (root/'checkpoints'/f'{case["case_id"]}_{arm}_{mode}.json.gz').exists() for case in m['cases'] for arm in ARMS for mode in MODES):
        raise RuntimeError('incomplete assigned cohort')
    for case in m['cases']:
        yield case,{arm:{mode:validate(root/'checkpoints'/f'{case["case_id"]}_{arm}_{mode}.json.gz',expected(c,m,f,case,arm,mode),c,case) for mode in MODES} for arm in ARMS}


def main():
    if hasattr(sys.stdout,'reconfigure'):sys.stdout.reconfigure(encoding='utf-8')
    p=argparse.ArgumentParser(description=LABEL)
    for flag in ('smoke','prepare','seal','evaluate','validate','analyze','render'):p.add_argument('--'+flag,action='store_true')
    p.add_argument('--workers',type=int,default=2);args=p.parse_args()
    if args.smoke:
        from v0_4.experiments.exp_007_dyadic_competition.engineering import smoke
        smoke()
    if args.prepare:prepare()
    if args.seal:seal()
    if args.evaluate:evaluate(args.workers)
    if args.validate:print(LABEL,'validated worlds',sum(10 for _ in bundles()),flush=True)
    if args.analyze:
        from v0_4.experiments.exp_007_dyadic_competition.analyze import analyze
        analyze()
    if args.render:
        from v0_4.experiments.exp_007_dyadic_competition.render import render
        render()


if __name__=='__main__':main()
