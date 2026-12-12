"""Five-larva EXP-002. The only manipulated objects are the two prey schedules."""
from __future__ import annotations
import argparse, csv, gzip, hashlib, json, math, platform, sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, replace
from pathlib import Path
import numpy as np
import scipy
from v0_5.experiments.five_larvae import run as pilot, analysis, world

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FREEZE = json.loads((pilot.HERE/'results/freeze.json').read_bytes())
N = 1024
GAP = .72
TIP = '090b405e708b38c4509b1b3d6e0703941f6d6ef4'


def sha(path):
    return hashlib.sha256(path.read_bytes().replace(b'\r\n',b'\n')).hexdigest()


def inputs():
    assert pilot.digest(FREEZE) == 'aad010185c5628d71d00719d738d14b900667d8ae1eb8f13a406eab6b7266126'
    assert FREEZE['historical_config'] == pilot.INHERITED
    assert pilot.CONFIG == FREEZE['config'] and pilot.CONFIG['horizon'] == N
    used = {str(Path(m.__file__).resolve().relative_to(ROOT)).replace('\\','/')
        for name,m in list(sys.modules.items()) if name.startswith(('v0_4.', 'v0_5.experiments.five_larvae.')) and getattr(m,'__file__',None)}
    sources = {p:sha(ROOT/p) for p in FREEZE['sources'] if (ROOT/p).is_file()}
    assert all(h == FREEZE['sources'][p] for p,h in sources.items())
    # Parent package markers are outside EXP-001's source manifest. Verify the
    # two docstring-only files present in the full parent checkout separately.
    markers={'v0_4/experiments/__init__.py':'a14cc237651daa0d22ed24f489ea355e8bce7709205fd159ecedfcca7335efaf',
             'v0_4/__init__.py':'f8b494c99d9579b2247f1389332879c2e496957fa03b406110365cd819b49950'}
    for marker,expected in markers.items():
        if (ROOT/marker).exists():
            sources[marker]=sha(ROOT/marker)
            assert sources[marker]==expected
    assert not (used-set(sources)), used-set(sources)
    return dict(parent=TIP, protocol_sha256=sha(HERE/'PROTOCOL.md'), simulation_sha256=sha(Path(__file__)),
                freeze=pilot.digest(FREEZE), sources=sources, python=platform.python_version(),
                numpy=np.__version__,scipy=scipy.__version__,platform=platform.platform(),front_distance=GAP)


def angle(case, i, ordinal):
    key = f'seed/v05/exp002/phase/{case}/{i}/{ordinal}'.encode()
    return math.tau * (int.from_bytes(hashlib.sha256(key).digest()[:8],'big') >> 11) / (1<<53)


def opening(s, cfg, target):
    b = s.poses[target-1]
    p = s.prey[0]
    x,y = p.position(0)
    q = (b.x + GAP*math.cos(b.heading), b.y + GAP*math.sin(b.heading))
    p = replace(p, center=(p.center[0]+q[0]-x, p.center[1]+q[1]-y))
    assert math.dist(q,p.position(0)) < 1e-12
    assert GAP > cfg.mouth_forward + cfg.mouth_radius + p.prey_radius
    assert min(*p.center, cfg.world.width-p.center[0], cfg.world.height-p.center[1]) > p.radius+p.prey_radius
    assert min(math.dist(q,h.center) for h in s.poses) > .5+p.prey_radius
    assert math.dist(q,s.prey[1].position(0)) > 2*p.prey_radius
    return replace(s,prey=(p,s.prey[1]))


def life(job):
    folder,case,arm,schedule,target = job
    cid=case['case_id']
    key=f'{cid}-{arm}-{schedule}-{target}'
    cfg,s,models,rngs,alloc,appearance=pilot.initial_world(case)
    original=s.prey
    if target:
        s=opening(s,cfg,target)
        _,_,view=world.sensor.observe(s,cfg,target-1,appearance,pilot.ARMS[arm])
        assert view['contribution_bins']['prey-0']>0
    frames=[pilot.frame(s,cfg)]
    updates=[]
    returns=[]
    counts=[0,0]
    for t in range(1,N+1):
        # Replace the path while the prey is still absent. The original transition
        # activates it before sensing. No contact sweep bridges different orbits.
        pp=list(s.prey)
        for i,p in enumerate(pp):
            if p.available or p.reappears_at_step!=s.completed:
                continue
            counts[i]+=1
            source=original[i]
            if schedule=='R':
                theta=angle(cid,i,counts[i])
                source=replace(source,phase=theta-source.sign*source.angular_speed*s.completed)
            pp[i]=replace(source,available=False,reappears_at_step=s.completed)
            returns.append([t,i,counts[i],*pp[i].position(s.completed)])
        s=replace(s,prey=tuple(pp))
        previous=s
        s,e=world.transition(s,cfg,models,rngs,alloc,appearance,pilot.ARMS[arm])
        for i in sorted({q['winner'] for q in e['claims']}):
            positive=[list(x.key) for x in s.controllers[i].memory.entries
                      if x.last_update_transition==t and x.value>0]
            old=previous.controllers[i]
            updates.append([t,i+1,positive,s.controllers[i].anchor!=old.anchor and s.controllers[i].anchor is not None])
        frames.append({**pilot.frame(s,cfg),**e})
    analysis.verify_frames(frames,cfg)
    signature=pilot.digest({'state':asdict(s),'private_rngs':[r.bit_generator.state for r in rngs],
                            'allocation_rng':alloc.bit_generator.state})
    data=dict(key=key,case=cid,arm=arm,schedule=schedule,target=target,hue=case['food_hue'],
              frames=frames,updates=updates,returns=returns,final_digest=signature)
    payload=pilot.encoded(data)
    (folder/'traces'/(key+'.json.gz')).write_bytes(gzip.compress(payload,compresslevel=5,mtime=0))
    return key,hashlib.sha256(payload).hexdigest()


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,default=HERE/'results')
    parser.add_argument('--workers',type=int,default=1)
    args=parser.parse_args()
    receipt=inputs()
    folder=args.out.resolve()
    folder.mkdir(exist_ok=True,parents=True)
    (folder/'traces').mkdir(exist_ok=False)
    jobs=[(folder,c,a,s,k) for s in ('F','R') for k in range(6)
          for c in FREEZE['cases']['pilot'] for a in 'BC']
    receipt.update(jobs=[(c['case_id'],a,s,k) for _,c,a,s,k in jobs], workers=args.workers)
    pilot.write_json(folder/'design.json',receipt)
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        results={}
        for key,digest in pool.map(life,jobs):
            results[key]=digest
            print(f'{len(results):02d}/96  {key}',flush=True)
    assert len(results)==96
    pilot.write_json(folder/'digests.json',results)


if __name__=='__main__':
    main()
