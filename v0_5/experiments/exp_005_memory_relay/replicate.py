"""Paired replays through the original EXP-003 life function, with a pre-sensing hook."""
import argparse
import gzip
import hashlib
import math
from dataclasses import replace, asdict
from pathlib import Path
from unittest.mock import patch
from .seeds import e, replica, R, manifest

sim, pilot = e.prev, e.pilot
HERE = Path(__file__).resolve().parent


def record(folder, name, obj):
    payload = pilot.encoded(obj)
    target = folder / (name + ".json.gz")
    tmp = target.with_suffix(".tmp")
    tmp.write_bytes(gzip.compress(payload, compresslevel=3, mtime=0))
    tmp.replace(target)
    return hashlib.sha256(payload).hexdigest()


def run(case, arm, step=None, location=None):
    actual = sim.world.transition
    returns = {}
    def tap(state, cfg, models, rngs, alloc, appearance, visible):
        t = state.completed + 1
        own = state.controllers[0]
        if t == step:
            new = replace(own.anchor, x=location.x, y=location.y)
            agent = replace(own, anchor=new)
            assert replace(agent, anchor=own.anchor) == own
            state = replace(state, controllers=(agent,))
        rng = (rngs[0].bit_generator.state, alloc.bit_generator.state)
        out, info = actual(state, cfg, models, rngs, alloc, appearance, visible)
        if info['actions'][0]['mode'] == 'return' or t == step:
            returns[t] = (state, cfg, rng, appearance)
        return out, info
    with patch.object(sim.world, 'transition', tap):
        life = sim.life(case, arm, 0)
    return life, returns


def anchor(cp):
    return cp[0].controllers[0].anchor


def comparable(a, b):
    return (a[0].poses == b[0].poses and a[0].prey == b[0].prey
            and a[0].controllers[0].orientation == b[0].controllers[0].orientation
            and a[1].world == b[1].world and a[1].body == b[1].body
            and a[2] == b[2] and a[3] == b[3])


def pair(case):
    base, states = {}, {}
    for arm in 'YU':
        base[arm], states[arm] = run(case, arm)
    fy, fu = [base[a]["frames"] for a in "YU"]
    primary = historical = first = None
    exclusion = "identical commands"
    firstwrite = next((i for i,(a,b) in enumerate(zip(fy,fu),1) if a["anchor"] != b["anchor"]),None)
    prefix = True
    for t, (a,b) in enumerate(zip(fy,fu),1):
        joint = a["mode"] == b["mode"] == "return"
        valid = False
        if joint and prefix:
            y,u = [states[k][t] for k in "YU"]
            ay,au = anchor(y),anchor(u)
            valid = bool(ay and au and (ay.x,ay.y)!=(au.x,au.y) and comparable(y,u))
            if valid and primary is None:
                primary = t
        if a['issued'] != b['issued']:
            first = t
            if valid:
                historical = t
                exclusion = ""
            else:
                exclusion = "not two returns" if not joint else "unmatched prefix, coordinates or streams"
            break
        if a['pose'] != b['pose'] or a['captured'] != b['captured']:
            prefix = False
    if first is None and len(fy)!=len(fu):
        exclusion = "one life ended before a different command"
    branches, tests = {}, {}
    for t in sorted({x for x in (primary,historical) if x is not None}):
        y,u = [states[k][t] for k in 'YU']
        assert comparable(y,u)
        def percept(cp):
            obs = sim.world.sensor.observe(cp[0],cp[1],0,cp[3],True)
            return pilot.digest([[x.tolist() for x in group] for group in obs[:2]])
        vision = percept(y)
        assert vision == percept(u)
        ta,tb = anchor(y).updated_transition,anchor(u).updated_transition
        cap = bool(ta<tb and fy[tb-1]['captured'] and fy[tb-1]['captured']==fu[tb-1]['captured']
                   and fy[tb-1]['absorbed']==0<fu[tb-1]['absorbed']
                   and not fy[tb-1]['anchor'] and fu[tb-1]['anchor'])
        tests[str(t)] = dict(capped=cap, sensation=vision, rng=pilot.digest(y[2]),
                              Y=asdict(anchor(y)), U=asdict(anchor(u)))
        for arm,donor in [('U','Y'), ('Y','U')]:
            changed, observed = run(case,arm,t,anchor(states[donor][t]))
            old, new = states[arm][t], observed[t]
            assert comparable(old,new) and anchor(new)==replace(anchor(old), x=anchor(states[donor][t]).x, y=anchor(states[donor][t]).y)
            assert changed['opening']==base[arm]['opening']
            assert changed['frames'][:t-1]==base[arm]['frames'][:t-1]
            assert changed['frames'][t-1]['mode']=='return'
            branches[f'{arm}{t}']=changed
    return dict(case=case, base=base, primary=primary, historical=historical, first_command=first,
                first_write=firstwrite, excluded=exclusion, tests=tests, branches=branches)


def control():
    import json
    refs = sim.HERE/'results'
    row = pair(sim.cases()[14])
    assert row['historical']==27
    factual = json.loads(gzip.decompress((refs/'traces/E14.json.gz').read_bytes()))
    alt = json.loads(gzip.decompress((refs/'E14-branches.json.gz').read_bytes()))
    for arm in "YU":
        ref = next(r for r in factual if r['arm']==arm and not r['delay'])
        assert pilot.encoded(row['base'][arm])==pilot.encoded(ref)
        target = next(b['run'] for b in alt if b['intervention']=='location' and b['run']['arm']==arm)
        assert pilot.encoded(row['branches'][arm+'27'])==pilot.encoded(target)
    print('E14 historical positive control passed', flush=True)


if __name__ == '__main__':
    if not __debug__: raise RuntimeError("Python assertions must be enabled")
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--control-only',action='store_true')
    args=p.parse_args()
    sim.previous.inputs()
    control()
    if not args.control_only:
        manifest()
        args.out.mkdir(exist_ok=False,parents=True)
        for i in range(R):
            c=replica(i)
            print(c['case_id'],record(args.out,c['case_id'],pair(c)),flush=True)
