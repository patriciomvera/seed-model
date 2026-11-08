"""Local-only fixed cohort, prospective seal and atomic hash-validated resume."""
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

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from v0_4.experiments.exp_005_color_association import run as prior
from v0_4.experiments.exp_004_contact_cost import adapter as physical
from v0_4.experiments.exp_006_feeding_conditioning import adapter
from v0_4.experiments.exp_006_feeding_conditioning.controller import CandidateConfig, CandidateController, ReadOnlyController
from v0_4.seed_model.controller import birth
from v0_4.reference.pose import BodyPose
from v0_4.reference.geometry import Polygon, World
from v0_4.reference.orientation import bodily_motion
from v0_4.seed_model.embodiment import valid_pose, overlaps

atomic, read, sha = prior.atomic, prior.read, prior.sha
SCHEMA = 8


def config():
    return read(HERE/'config.json')


def seeded(c, domain, *parts):
    digest = hashlib.sha256('/'.join(map(str, (domain, c['root_seed'], *parts))).encode()).hexdigest()
    return np.random.default_rng(int(digest[:16], 16))


def manifest(c):
    hues = ['red']*(c['cases']//2)+['green']*(c['cases']//2)
    seeded(c, c['mapping_domain']).shuffle(hues)
    cases = [{**prior.prior.prior.prior.make_case(c, i), 'food_hue': hues[i]} for i in range(c['cases'])]
    value = {'schema': SCHEMA, 'config_hash': sha(c), 'cases': cases, 'conditions': list(c['conditions'])}
    return {**value, 'manifest_hash': sha(value)}


def initial_world(c, case, arm):
    old = deepcopy(c)
    old['conditions'] = {'C+': {'color': True, 'learning': True}}
    sc, state, _, rngs, alloc, properties = prior.initial_world(old, case, 'C+')
    controller = (prior.ChromaController(prior.ChromaConfig(**c['memory']), True) if arm == 'R'
                  else CandidateController(CandidateConfig(**c['candidate_memory']), arm == 'L', c['metabolic_cost']))
    state = replace(state, poses=(state.poses[0],), controllers=(birth(controller, c['initial']['energy']),))
    return sc, state, (controller,), (rngs[0],), alloc, properties


def geometry(sc, state, properties, c, case):
    colors = prior.appearance(c, case)
    return {'width': sc.world.width, 'height': sc.world.height,
        'objects': [{**asdict(p), 'vertices': sc.world.objects[p.polygon_index].vertices,
                     'rgb': colors['obstacles']} for p in properties],
        'prey': [{**asdict(p), 'rgb': colors['food']} for p in state.prey]}


def outcomes(c, rows):
    own = [r['organisms'][0] for r in rows]
    fed = [r['step'] for r in rows if r['organisms'][0]['fed_ids']]
    gaps = ([fed[0]-1]+[b-a-1 for a,b in zip(fed,fed[1:])]+[c['horizon']-fed[-1]]) if fed else [c['horizon']]
    return {'R': sum(o['energy'] for o in own)/c['horizon'],
        'captures': sum(len(o['fed_ids']) for o in own),
        'absorbed_energy': sum(o['absorbed_energy'] for o in own),
        'longest_capture_free': max(gaps),
        'late_captures': sum(len(r['organisms'][0]['fed_ids']) for r in rows if r['step'] >= 769),
        'survivor': not own[-1]['terminal'],
        'terminal_step': next((r['step'] for r in rows if r['organisms'][0]['terminal']), None),
        'active': sum(o['authority'] != 'terminal' for o in own),
        'moving': sum(math.hypot(o.get('body_motion',{}).get('forward',0), o.get('body_motion',{}).get('lateral',0)) > 1e-6 for o in own),
        'episodes': sum(len(r['episode_starts']) for r in rows)}


def life(c, case, arm):
    sc, state, controllers, rngs, alloc, properties = initial_world(c, case, arm)
    g = geometry(sc,state,properties,c,case)
    env = physical.new_environment(1, properties)
    rows = []
    for _ in range(c['horizon']):
        state,env,row = adapter.transition(state,sc,controllers,rngs,alloc,env,properties,
            c['release_distance_body_lengths']*sc.body.length,prior.appearance(c,case),c['conditions'][arm])
        rows.append(row)
    return {'geometry':g, 'trace':rows, 'outcomes':outcomes(c,rows),
        'final_state':asdict(state), 'final_environment':env,
        'rngs':[r.bit_generator.state for r in rngs], 'allocation_rng':alloc.bit_generator.state}


def probe_world(c, case, arm, sign, distance, retained=None):
    sc,state,controllers,_,alloc,_ = initial_world(c,case,arm)
    pose = BodyPose(2,5,0)
    center = (2+distance,5)
    polygons = ()
    properties = ()
    prey = ()
    if sign == 'favorable':
        p = state.prey[0]
        prey = (replace(p, center=(center[0]-p.radius,center[1]),phase=0,speed=0,available=True,reappears_at_step=None),)
    else:
        radius = c['added_obstacles']['circumradius_body_lengths']
        polygons = (Polygon(tuple((center[0]+radius*math.cos(k*math.pi/4), center[1]+radius*math.sin(k*math.pi/4)) for k in range(8)), 'inert_octagon'),)
        properties = (physical.Interaction('obstacle-0',0,c['contact_cost'],True),)
    sc = replace(sc,world=World(12,10,polygons),moving=False)
    own = birth(controllers[0],c['initial']['energy'])
    if retained is not None:
        own = replace(own,memory=retained)
    return sc,replace(state,poses=(pose,),controllers=(own,),prey=prey,completed=0),controllers,alloc,properties


def conditioning(c,case,arm,sign):
    """Transfer only acquired memory between standardized, actual one-step trials."""
    settings = c['probe']; retained = None; phases = {}
    for phase,count in [('familiarization',settings['familiarization']),('pre',settings['choices']),
                        ('acquisition',settings['acquisition']),('post',settings['choices'])]:
        rows = []
        for trial in range(count):
            distance = settings['acquisition_distance' if phase=='acquisition' else 'assessment_distance']
            sc,state,controllers,alloc,properties = probe_world(c,case,arm,sign,distance,retained)
            # Identical pre/post choice draws: trial noise cannot manufacture a change.
            rng = seeded(c,c['seed_domain'],'probe',case['case_id'],sign,'choice' if phase in ('pre','post') else phase,trial)
            enabled = controllers[0].enabled
            controller = replace(controllers[0],enabled=enabled and phase=='acquisition')
            # Read acquired values at post, but never complete an acquisition there.
            if phase == 'post': controller = controllers[0]
            if phase != 'acquisition': controller = ReadOnlyController(controller)
            after,env,row = adapter.transition(state,sc,(controller,),(rng,),alloc,
                physical.new_environment(1,properties),properties,c['release_distance_body_lengths'],
                prior.appearance(c,case),c['conditions'][arm])
            own = row['organisms'][0]
            if phase != 'acquisition' and (own['fed_ids'] or own['ledger']['contact_requested']):
                raise RuntimeError('probe has immediate consequence')
            if phase == 'acquisition': retained = after.controllers[0].memory
            rows.append({'trial':trial,'phase':phase,'initial_pose':asdict(state.poses[0]),
                'geometry':geometry(sc,state,properties,c,case),'row':row})
        phases[phase] = rows
    return phases


def bundle_arm(c,case,arm):
    return {'case_id':case['case_id'],'condition':arm,'mapping':case['food_hue'],
        'autonomous':life(c,case,arm),
        'conditioning':{sign:conditioning(c,case,arm,sign) for sign in ('favorable','unfavorable')}}


def source_hashes():
    hashes = prior.source_hashes()
    files = list(HERE.glob('*.py')) + list(HERE.glob('*.cjs')) + [HERE/n for n in ('config.json','case_manifest.json','PROTOCOL.md')]
    files += [ROOT/'v0_4/tests/test_exp006_feeding_conditioning.py']
    hashes.update({p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    return dict(sorted(hashes.items()))


def identity(c,m):
    return sha({'schema':SCHEMA,'config':c,'manifest':m,'sources':source_hashes(),'runtime':prior.prior.prior.prior.runtime()})


def prepare():
    c=config();m=manifest(c);atomic(HERE/'case_manifest.json',m)
    for case in m['cases']:
        sc,state,*_=initial_world(c,case,'R')
        if not valid_pose(sc.world,state.poses[0],sc.body):raise RuntimeError('invalid initial pose')
    atomic(HERE/'execution_snapshot.json',{'schema':SCHEMA,'config':c,'manifest_hash':m['manifest_hash'],
        'source_hashes':source_hashes(),'runtime':prior.prior.prior.prior.runtime(),'input_identity':identity(c,m)})


def seal():
    if (HERE/'execution_record.json').exists():raise RuntimeError('seal exists; never reseal')
    c=config();m=read(HERE/'case_manifest.json');f=read(HERE/'execution_snapshot.json')
    if f['input_identity']!=identity(c,m):raise RuntimeError('prepared sources changed')
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    for path,digest in f['source_hashes'].items():
        if hashlib.sha256(subprocess.check_output(['git','show',f'{commit}:{path}'],cwd=ROOT)).hexdigest()!=digest:
            raise RuntimeError('uncommitted source '+path)
    atomic(HERE/'execution_record.json',{'executable_commit':commit,**f})
    return commit


def verified_inputs():
    c=config();m=read(HERE/'case_manifest.json');f=read(HERE/'execution_record.json')
    if m!=manifest(c) or f['input_identity']!=identity(c,m):raise RuntimeError('incompatible frozen inputs')
    return c,m,f


def root_for(f):return HERE/'results'/f['input_identity']


def required(c,m,f,case,arm):
    return {'schema':SCHEMA,'input_identity':f['input_identity'],'executable_commit':f['executable_commit'],
        'case_id':case['case_id'],'condition':arm,'config_hash':sha(c),'manifest_hash':m['manifest_hash']}


def validate(path,expected,c,case):
    from v0_4.experiments.exp_006_feeding_conditioning.validation import validate_record
    envelope=read(path)
    if any(envelope.get(k)!=v for k,v in expected.items()) or not envelope.get('complete'):
        raise RuntimeError('checkpoint identity mismatch')
    r=envelope['record']
    if envelope['record_integrity']!=sha(r):raise RuntimeError('checkpoint integrity mismatch')
    validate_record(c,case,expected['condition'],r)
    return r


def write_world(c,case,arm,path,req):
    r=bundle_arm(c,case,arm)
    atomic(path,{**req,'complete':True,'record_integrity':sha(r),'record':r})
    validate(path,req,c,case)


def run(max_worlds=None,workers=2):
    c,m,f=verified_inputs();root=root_for(f);jobs=[];reused=0
    for case in m['cases']:
        for arm in c['conditions']:
            path=root/'checkpoints'/f'{case["case_id"]}_{arm}.json.gz';req=required(c,m,f,case,arm)
            if path.exists():validate(path,req,c,case);reused+=1
            else:jobs.append((case,arm,path,req))
    if max_worlds is not None:jobs=jobs[:max_worlds]
    start=time.perf_counter()
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures={pool.submit(write_world,c,case,arm,path,req):(case,arm) for case,arm,path,req in jobs}
        for index,future in enumerate(as_completed(futures),1):
            case,arm=futures[future]
            future.result()
            print(f'completed {case["case_id"]}/{arm} ({index}/{len(jobs)} new; {reused} reused)',flush=True)
    log=root/'collection_sessions.json';sessions=read(log) if log.exists() else []
    sessions.append({'new':len(jobs),'reused':reused,'workers':workers,'seconds':time.perf_counter()-start})
    atomic(log,sessions)


def bundles():
    c,m,f=verified_inputs();root=root_for(f)
    paths=[root/'checkpoints'/f'{case["case_id"]}_{arm}.json.gz' for case in m['cases'] for arm in c['conditions']]
    if any(not p.exists() for p in paths):raise RuntimeError('incomplete assigned cohort')
    for case in m['cases']:
        yield case,{arm:validate(root/'checkpoints'/f'{case["case_id"]}_{arm}.json.gz',required(c,m,f,case,arm),c,case) for arm in c['conditions']}


def main():
    p=argparse.ArgumentParser()
    for flag in ('prepare','seal','smoke','evaluate','validate','analyze','render'):p.add_argument('--'+flag,action='store_true')
    p.add_argument('--workers',type=int,default=2);p.add_argument('--max-worlds',type=int);a=p.parse_args()
    if a.smoke:
        from v0_4.experiments.exp_006_feeding_conditioning.engineering import smoke
        smoke()
    if a.prepare:prepare()
    if a.seal:print('sealed',seal(),flush=True)
    if a.evaluate:run(a.max_worlds,a.workers)
    if a.validate:print('validated',sum(len(w) for _,w in bundles()),'arm records',flush=True)
    if a.analyze:
        from v0_4.experiments.exp_006_feeding_conditioning.analyze import analyze
        print(analyze(),flush=True)
    if a.render:
        from v0_4.experiments.exp_006_feeding_conditioning.render import render
        render()


if __name__=='__main__':main()
