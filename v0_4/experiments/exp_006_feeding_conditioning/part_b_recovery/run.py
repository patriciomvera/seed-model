"""EXP-006B — Part B of EXP-006: local fixed ten-life recovery follow-up."""
from __future__ import annotations
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from copy import deepcopy
from dataclasses import asdict
import hashlib
from pathlib import Path, PureWindowsPath
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0,str(ROOT))
from v0_4.experiments.exp_006_feeding_conditioning import run as part_a
from v0_4.experiments.exp_006_feeding_conditioning.validation import validate_rows
from v0_4.reference import recovery as inherited_recovery
from v0_4.reference.orientation import BodilyMotion
from v0_4.experiments.exp_006_feeding_conditioning.part_b_recovery import observer, adapter, controller

LABEL = observer.LABEL
CASES = ('007','026','030','020','031')
ARMS = ('L','D')
A_ID = '2b5e2158c3ea350412f6c0e0dda09b12e817ad5379b306826d9012fb1163384b'
A_COMMIT = '2f4631c4e272e838bd6068b9b3c76355548b4479'
atomic,read,sha = part_a.atomic,part_a.read,part_a.sha


def assignments():
    c,m,f = part_a.verified_inputs()
    if f['input_identity']!=A_ID or f['executable_commit']!=A_COMMIT:raise RuntimeError('Part A identity mismatch')
    selected = {x['case_id']:x for x in m['cases'] if x['case_id'] in CASES}
    return c,[(selected[cid],arm) for cid in CASES for arm in ARMS],m,f


def original(case,arm):
    c,_,m,f = assignments();root = part_a.root_for(f)
    path = root/'checkpoints'/f'{case["case_id"]}_{arm}.json.gz'
    index = {PureWindowsPath(x['path']).name:x for x in read(root/'raw_manifest.json')}
    published = index[path.name];digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest!=published['sha256'] or path.stat().st_size!=published['bytes']:raise RuntimeError('Part A compressed hash mismatch')
    envelope = read(path);expected = part_a.required(c,m,f,case,arm)
    if any(envelope.get(k)!=v for k,v in expected.items()) or not envelope['complete']:raise RuntimeError('Part A assignment mismatch')
    record = envelope['record']
    if sha(record)!=envelope['record_integrity']:raise RuntimeError('Part A canonical integrity mismatch')
    return record['autonomous'], {'label':LABEL,'case_id':case['case_id'],'arm':arm,
        'path':str(path),'bytes':path.stat().st_size,'sha256':digest,
        'record_integrity':envelope['record_integrity'],'autonomous_hash':sha(record['autonomous'])}


def annotate_original(life):
    value = deepcopy(life);state = inherited_recovery.RecoveryState()
    for row in value['trace']:
        own = row['organisms'][0]
        if own['authority']=='terminal':continue
        after = inherited_recovery.update(state,expected_forward=own['effective'][1],
            issued_turn=own['issued'][0],motion=BodilyMotion(**own['body_motion']))
        own['part_b_recovery'] = controller.diagnostic(state,after,BodilyMotion(**own['body_motion']),False)
        state = after
    return value


def scientific(life):
    keys = ('geometry','trace','outcomes','final_state','final_environment','rngs','allocation_rng')
    value = deepcopy({key:life[key] for key in keys})
    for row in value['trace']:
        row['organisms'][0].pop('part_b_recovery',None)
    return value


def signature(state,rngs,alloc,env):
    return sha({'state':asdict(state),'rngs':[r.bit_generator.state for r in rngs],
                'allocation_rng':alloc.bit_generator.state,'environment':env})


def life(case,arm,pivot_enabled):
    c,_,_,_ = assignments()
    sc,state,controllers,rngs,alloc,properties = part_a.initial_world(c,case,arm)
    geometry = part_a.geometry(sc,state,properties,c,case)
    env = part_a.physical.new_environment(1,properties);rows=[];signatures=[]
    initial = signature(state,rngs,alloc,env);first = None
    for _ in range(c['horizon']):
        signatures.append(signature(state,rngs,alloc,env))
        if pivot_enabled and first is None and not state.controllers[0].terminal and inherited_recovery.active(state.controllers[0].recovery):
            first = state.completed+1
        state,env,row = adapter.transition(state,sc,controllers,rngs,alloc,env,properties,
            c['release_distance_body_lengths']*sc.body.length,part_a.prior.appearance(c,case),c['conditions'][arm],
            pivot_enabled=pivot_enabled)
        rows.append(row)
    return {'label':LABEL,'case_id':case['case_id'],'arm':arm,'pivot_enabled':pivot_enabled,
        'initial_signature':initial,'pre_step_signatures':signatures,'first_intervention':first,
        'geometry':geometry,'trace':rows,'outcomes':part_a.outcomes(c,rows),
        'final_state':asdict(state),'final_environment':env,
        'rngs':[r.bit_generator.state for r in rngs],'allocation_rng':alloc.bit_generator.state}


def validate_life(value,case,arm,pivot_enabled):
    c,_,_,_ = assignments();sc,initial,controllers,_,_,properties = part_a.initial_world(c,case,arm)
    rows = value['trace']
    if len(rows)!=1024 or [r['step'] for r in rows]!=list(range(1,1025)):raise RuntimeError('Part B horizon mismatch')
    if sha(value['geometry'])!=sha(part_a.geometry(sc,initial,properties,c,case)):raise RuntimeError('geometry changed')
    memory = validate_rows(c,case,arm,rows,sc,initial,controllers[0],properties)
    if sha(asdict(memory))!=sha(value['final_state']['controllers'][0]['memory']):raise RuntimeError('final memory mismatch')
    if sha(value['outcomes'])!=sha(part_a.outcomes(c,rows)):raise RuntimeError('outcome mismatch')
    recovery = inherited_recovery.RecoveryState()
    for row in rows:
        own = row['organisms'][0]
        if own['authority']=='terminal':continue
        active = inherited_recovery.active(recovery)
        if (own['authority']=='recovery')!=active:raise RuntimeError('recovery authority mismatch')
        if active:
            expected = (recovery.turn_sign*controller.TARGET,0.0) if pivot_enabled else inherited_recovery.action(recovery)
            if sha(own['issued'])!=sha(expected):raise RuntimeError('recovery motor mismatch')
        motion = BodilyMotion(**own['body_motion'])
        updater = controller.update_recovery if pivot_enabled else inherited_recovery.update
        after = updater(recovery,expected_forward=own['effective'][1],issued_turn=own['issued'][0],motion=motion)
        if 'part_b_recovery' in own and sha(own['part_b_recovery'])!=sha(controller.diagnostic(recovery,after,motion,pivot_enabled)):
            raise RuntimeError('pivot body-feedback accounting mismatch')
        recovery = after
    if sha(asdict(recovery))!=sha(value['final_state']['controllers'][0]['recovery']):raise RuntimeError('final recovery mismatch')


def baseline():
    c,jobs,_,_ = assignments();hashes=[];parity=[];incidents=[]
    for case,arm in jobs:
        source,receipt = original(case,arm);validate_life(source,case,arm,False)
        path = HERE/'verification_replays'/f'{case["case_id"]}_{arm}.json.gz'
        replay = read(path) if path.exists() else life(case,arm,False)
        if replay.get('pivot_enabled') is not False:raise RuntimeError('verification is not recovery-off')
        validate_life(replay,case,arm,False)
        if sha(scientific(replay))!=sha(source):raise RuntimeError(f'baseline replay mismatch {case["case_id"]}/{arm}')
        if not path.exists():atomic(path,replay)
        observed = observer.observe(annotate_original(source),case,arm,c)
        incidents.append({'label':LABEL,'case_id':case['case_id'],'arm':arm,**observed})
        hashes.append(receipt);parity.append({'label':LABEL,'case_id':case['case_id'],'arm':arm,
            'scientific_hash':sha(source),'initial_signature':replay['initial_signature'],
            'replay_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'exact_scientific_parity':True})
        print(LABEL,'baseline verified',case['case_id'],arm,flush=True)
    atomic(HERE/'baseline_hashes.json',{'label':LABEL,'baselines':hashes})
    atomic(HERE/'baseline_parity.json',{'label':LABEL,'verification_rerun_lives':10,'new_cases':0,'checks':parity})
    atomic(HERE/'original_incidents.json',{'label':LABEL,'lives':incidents})
    from v0_4.experiments.exp_006_feeding_conditioning.part_b_recovery.report import baseline_report
    baseline_report(incidents)


def source_hashes():
    hashes = part_a.source_hashes()
    for p in [part_a.HERE/'execution_record.json',part_a.root_for(read(part_a.HERE/'execution_record.json'))/'raw_manifest.json']:
        hashes[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    files = list(HERE.rglob('*.py'))+list(HERE.glob('*.cjs'))
    files += [HERE/n for n in ('PROTOCOL.md','config.json','baseline_hashes.json','baseline_parity.json','original_incidents.json')]
    hashes.update({p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    return dict(sorted(hashes.items()))


def identity():return sha({'label':LABEL,'sources':source_hashes(),'runtime':part_a.prior.prior.prior.prior.runtime()})


def prepare():
    c,jobs,_,_ = assignments()
    from v0_4.reference.instinct import APPROACH_ALIGN_DEG
    settings=read(HERE/'config.json')
    if settings['cases']!=list(CASES) or settings['arms']!=list(ARMS) or settings['horizon']!=c['horizon']:
        raise RuntimeError('Part B assignment/configuration mismatch')
    if APPROACH_ALIGN_DEG!=10 or settings['hunting_alignment_degrees']!=10 or settings['pivot_degrees']!=20 or settings['maximum_attempts']!=4:
        raise RuntimeError('Part B fixed motor settings changed')
    baseline_hashes = read(HERE/'baseline_hashes.json');parity = read(HERE/'baseline_parity.json')
    if len(baseline_hashes['baselines'])!=10 or len(parity['checks'])!=10:raise RuntimeError('missing baseline preflight')
    for case,arm in jobs:
        _,receipt = original(case,arm)
        if receipt not in baseline_hashes['baselines']:raise RuntimeError('baseline changed')
    atomic(HERE/'execution_snapshot.json',{'label':LABEL,'input_identity':identity(),'source_hashes':source_hashes(),
        'runtime':part_a.prior.prior.prior.prior.runtime(),'original_identity':A_ID,'original_commit':A_COMMIT,
        'assignments':[{'case':case,'arm':arm} for case,arm in jobs],
        'workload':{'modified_lives':10,'original_comparators':10,'verification_reruns':10,'horizon':1024}})


def seal():
    if (HERE/'execution_record.json').exists():raise RuntimeError('Part B seal exists; never reseal')
    f = read(HERE/'execution_snapshot.json')
    if f['input_identity']!=identity():raise RuntimeError('Part B prepared sources changed')
    commit = subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    for path,digest in f['source_hashes'].items():
        if hashlib.sha256(subprocess.check_output(['git','show',commit+':'+path])).hexdigest()!=digest:
            raise RuntimeError('uncommitted freeze source '+path)
    atomic(HERE/'execution_record.json',{**f,'freeze_commit':commit})
    print(LABEL,'sealed',commit,flush=True)


def verified_inputs():
    f = read(HERE/'execution_record.json')
    if f['input_identity']!=identity():raise RuntimeError('Part B frozen identity changed')
    assignments()
    return f


def root_for(f):return HERE/'results'/f['input_identity']


def validate(path,case,arm,f):
    envelope=read(path)
    if (envelope['label'],envelope['input_identity'],envelope['freeze_commit'],envelope['case_id'],envelope['arm'])!=(LABEL,f['input_identity'],f['freeze_commit'],case['case_id'],arm):
        raise RuntimeError('Part B checkpoint identity mismatch')
    if not envelope['complete'] or sha(envelope['record'])!=envelope['record_integrity']:raise RuntimeError('Part B checkpoint integrity mismatch')
    value=envelope['record'];validate_life(value,case,arm,True)
    replay=read(HERE/'verification_replays'/f'{case["case_id"]}_{arm}.json.gz')
    receipt=next(x for x in read(HERE/'baseline_parity.json')['checks'] if (x['case_id'],x['arm'])==(case['case_id'],arm))
    if hashlib.sha256((HERE/'verification_replays'/f'{case["case_id"]}_{arm}.json.gz').read_bytes()).hexdigest()!=receipt['replay_sha256']:raise RuntimeError('verification replay changed')
    boundary=value['first_intervention'];limit=1024 if boundary is None else boundary-1
    if value['initial_signature']!=receipt['initial_signature'] or value['pre_step_signatures'][:limit+int(boundary is not None)]!=replay['pre_step_signatures'][:limit+int(boundary is not None)]:
        raise RuntimeError('state/RNG prefix mismatch before intervention')
    for a,b in zip(value['trace'][:limit],replay['trace'][:limit]):
        if sha(a)!=sha(b):
            aa=deepcopy(a);bb=deepcopy(b)
            aa['organisms'][0].pop('part_b_recovery',None);bb['organisms'][0].pop('part_b_recovery',None)
            if sha(aa)!=sha(bb):raise RuntimeError('scientific prefix mismatch')
    return value


def write_variant(case,arm,path,f):
    value=life(case,arm,True)
    atomic(path,{'label':LABEL,'input_identity':f['input_identity'],'freeze_commit':f['freeze_commit'],
        'case_id':case['case_id'],'arm':arm,'complete':True,'record_integrity':sha(value),'record':value})
    validate(path,case,arm,f)


def evaluate(workers=2):
    f=verified_inputs();_,jobs,_,_=assignments();root=root_for(f);pending=[];reused=0;start=time.perf_counter()
    for case,arm in jobs:
        path=root/'checkpoints'/f'{case["case_id"]}_{arm}.json.gz'
        if path.exists():validate(path,case,arm,f);reused+=1
        else:pending.append((case,arm,path))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures={pool.submit(write_variant,case,arm,path,f):(case,arm) for case,arm,path in pending}
        for future in as_completed(futures):
            case,arm=futures[future];future.result();print(LABEL,'completed',case['case_id'],arm,flush=True)
    p=root/'collection_sessions.json';sessions=read(p) if p.exists() else []
    sessions.append({'label':LABEL,'new_modified_lives':len(pending),'reused':reused,'workers':workers,'seconds':time.perf_counter()-start})
    atomic(p,sessions)


def collection():
    f=verified_inputs();_,jobs,_,_=assignments();root=root_for(f)
    if any(not (root/'checkpoints'/f'{case["case_id"]}_{arm}.json.gz').exists() for case,arm in jobs):raise RuntimeError('incomplete Part B collection')
    for case,arm in jobs:
        baseline,_=original(case,arm)
        yield case,arm,annotate_original(baseline),validate(root/'checkpoints'/f'{case["case_id"]}_{arm}.json.gz',case,arm,f)


def main():
    if hasattr(sys.stdout,'reconfigure'):sys.stdout.reconfigure(encoding='utf-8')
    p=argparse.ArgumentParser(description=LABEL)
    for flag in ('baseline','prepare','seal','evaluate','validate','analyze','render'):p.add_argument('--'+flag,action='store_true')
    p.add_argument('--workers',type=int,default=2);args=p.parse_args()
    if args.baseline:baseline()
    if args.prepare:prepare()
    if args.seal:seal()
    if args.evaluate:evaluate(args.workers)
    if args.validate:print(LABEL,'validated modified lives',sum(1 for _ in collection()),flush=True)
    if args.analyze:
        from v0_4.experiments.exp_006_feeding_conditioning.part_b_recovery.report import analyze
        analyze()
    if args.render:
        from v0_4.experiments.exp_006_feeding_conditioning.part_b_recovery.render import render
        render()


if __name__=='__main__':main()
