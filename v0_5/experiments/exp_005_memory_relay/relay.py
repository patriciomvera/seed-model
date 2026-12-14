"""Two memory transfers into newborn hosts. Never modify the agents' learning rules."""
import argparse
from copy import deepcopy
from dataclasses import asdict, replace
from pathlib import Path
from unittest.mock import patch

from v0_5.analyses.obstacle_transfer.geometry import baseline as arena
from .replicate import pilot, record
from .seeds import L, relay, manifest

LENGTH = {"A": 192, "B": 128, "C": 256}
ARMS = ("AT","AO","BT","BO","BN","CT","CO","CN","CZ")


def scene(i,who):
    c = relay(i,who)
    c['blocks'] = [arena.xy(c,q*c['sign'],lat) for q,lat in [(1.4,0.),(-1.4,-1.2),(-1.4,1.2)]]
    return c


def packet(agent):
    # Age is preserved across a change of clock. No extra lifetime on transfer.
    a, t = agent.anchor, agent.completed
    return (replace(a,updated_transition=a.updated_transition-t) if a else None,
            tuple(replace(k,last_update_transition=k.last_update_transition-t) for k in agent.memory.entries))


def describe(pkg):
    a,entries = pkg
    raw = dict(anchor=asdict(a) if a else None,entries=[asdict(x) for x in entries])
    return dict(**raw,sha256=pilot.digest(raw))


def install(cp, donor):
    cfg,s,*rest=cp
    host=s.controllers[0]
    assert host.completed == 0 and not host.memory.trace and not donor.terminal
    assert donor.memory.representation==host.memory.representation
    a,entries = packet(donor)
    assert (a is None or -256<=a.updated_transition<=0)
    assert all(-64<=v.last_update_transition<=0 for v in entries)
    after=replace(host,anchor=a,memory=replace(host.memory,entries=entries))
    assert replace(after,anchor=host.anchor,memory=host.memory)==host
    assert packet(after)==packet(donor)
    return (cfg,replace(s,controllers=(after,)),*rest)


def checks(real, log):
    """Clone the random generator before the real call. Never roll out a shadow."""
    def decide(state,rays,controller,rng):
        a, entries=state.anchor,state.memory.entries
        old=a is not None and a.updated_transition<=0
        new=a is not None and a.updated_transition>0
        imported_entries=tuple(v for v in entries if v.last_update_transition<=0)
        local_entries=tuple(v for v in entries if v.last_update_transition>0)
        before=rng.bit_generator.state
        actual=real(state,rays,controller,rng)
        cache={(a,entries):actual.issued}
        def alternate(place,keys):
            if (place,keys) not in cache:
                gen=deepcopy(rng)
                gen.bit_generator.state=before
                probe=replace(state,anchor=place,memory=replace(state.memory,entries=keys))
                cache[place,keys]=real(probe,rays,controller,gen).issued
            return cache[place,keys]
        log.append(dict(t=state.completed+1, issued=actual.issued,
                 has_incoming=bool(old or imported_entries),has_local=bool(new or local_entries),
                 place="incoming" if old else ("local" if new else "absent"),
                 without_incoming=alternate(None if old else a,local_entries),
                 without_local=alternate(None if new else a,imported_entries),
                 without_place=alternate(None,entries)))
        return actual
    return decide


def block(c,cp,stop):
    cfg,s,model,rng,alloc,appearance,dev,idx=cp
    # Each generation occupies its own exposure period, with a new birth clock.
    phase='pre'
    initial=dict(state=asdict(s),dev=asdict(dev),rng=rng.bit_generator.state,
                 alloc=alloc.bit_generator.state,indices=idx[:])
    frames=[]
    while s.completed<stop and not s.controllers[0].terminal:
        t=s.completed+1
        pp=list(s.prey)
        for j,p in enumerate(pp):
            if not p.available and p.reappears_at_step==s.completed:
                idx[j]+=1
                pp[j]=arena.spawn(c,phase,p,j,idx[j])
        s=replace(s,prey=tuple(pp))
        before=s.controllers[0]
        dev,body,adjusted=dev.prepare(cfg,model)
        audit=arena.e.prev.CreditAudit(adjusted)
        new,prop,claims,seen,blocked=arena.advance(s,body,audit,rng,alloc,appearance)
        own,pose=new.controllers[0],new.poses[0]
        gain=own.energy-before.energy
        assert (own.anchor is not None and own.anchor.updated_transition==t)==(gain>0)
        assert not (gain>0 and not claims) and len(claims)<=1
        assert own.completed==dev.age==t
        assert audit.reward==own.energy-max(0,before.energy-body.metabolic_cost)
        frames.append(dict(t=t,pose=[pose.x,pose.y,pose.heading],energy=own.energy,yolk=dev.yolk,
            gain=gain,credit=audit.reward,caught=claims[0]['prey'] if claims else None,
            prey=[p.position(t,False) if p.available else None for p in s.prey],
            anchor=asdict(own.anchor) if own.anchor else None,mode=prop.decision.mode,
            issued=prop.issued,effective=prop.effective,seen=seen,blocked=blocked))
        s=new
    return (cfg,s,model,rng,alloc,appearance,dev,idx),dict(initial=initial,frames=frames,
       alive=not s.controllers[0].terminal,signature=arena.e.prev.signature(s,rng,alloc,dev))


def series(i):
    cases={g:scene(i,g) for g in 'ABC'}
    assert len({tuple(c['poses'][0]) for c in cases.values()})==1
    assert len({c['food_hue'] for c in cases.values()})==1
    hosts, lives, tests = {}, {}, []
    for arm in ARMS:
        who,kind=arm
        c=cases[who]
        start=arena.birth(c,'B' if arm=='AT' else 'C')
        donor=({'BT':'AT','BO':'AO','CT':'BT','CO':'BO','CN':'BN'}).get(arm)
        if donor:
            start=install(start,hosts[donor])
        if arm=='CT':
            with patch.object(arena.w,'choose_action',checks(arena.w.choose_action,tests)):
                end,life=block(c,start,LENGTH[who])
        else:
            end,life=block(c,start,LENGTH[who])
        assert len(life['frames'])==LENGTH[who]
        assert who=='C' or life['alive']
        assert arm=='AT' or not any(f['seen'] or f['blocked'] for f in life['frames'])
        hosts[arm]=end[1].controllers[0]
        life.update(source=donor,received=describe(packet(start[1].controllers[0])),
                    leaving=describe(packet(hosts[arm])))
        if donor:
            assert lives[donor]['leaving']==life['received']
        lives[arm]=life
    for g,blank in zip('ABC',('AO','BN','CZ')):
        ref=lives[blank]['initial']
        for label,life in lives.items():
            if label[0]!=g:continue
            init=deepcopy(life['initial'])
            own=init['state']['controllers'][0]
            own['anchor']=None
            own['memory']['entries']=()
            assert init==ref
    assert len(tests)==256 and all(k['issued']==f['issued'] for k,f in zip(tests,lives['CT']['frames']))
    return dict(case=f"L3-{i:03}",scenes=cases,lives=lives,shadows=tests)


if __name__=='__main__':
    if not __debug__: raise RuntimeError("Python assertions must be enabled")
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    manifest()
    args.out.mkdir(exist_ok=False,parents=True)
    for i in range(L):
        data=series(i)
        print(data['case'],record(args.out,data['case'],data),flush=True)
