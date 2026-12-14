"""Post hoc O48 checks. Run from the root of the extracted pilot with SEED_ROOT set."""
import sys, gzip, hashlib, json, math, os
from pathlib import Path
from dataclasses import replace, asdict
from copy import deepcopy
from collections import Counter
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import simulate as sim
from v0_4.reference.pose import BodyPose
HERE=Path(__file__).resolve().parent
def load_case():
    raw = gzip.decompress(Path('data/traces/O48.json.gz').read_bytes())
    assert hashlib.sha256(raw).hexdigest()==json.loads(Path('data/digests.json').read_bytes())['O48']
    return json.loads(raw)
def tracked(c,cp,detailed=False):
    saved=sim.advance
    reports={}
    def observe(s,cfg,model,rng,alloc,appearance):
        t=s.completed+1
        x=s.controllers[0]
        new,pr,claims,seen,blocked=saved(s,cfg,model,rng,alloc,appearance)
        diag=pr.associative.action_learning
        reports[t]=dict(decision=diag,anchor=x.anchor.updated_transition if x.anchor else None,
            entries=[asdict(v) for v in x.memory.entries], authority=pr.authority, observation=None)
        if detailed and (t in (513,522) or 936<=t<=1024):
            rays,hues,meta=sim.sensor.observe(s,cfg,0,appearance,True)
            reports[t]['observation'] = meta['contribution_bins']
        return new,pr,claims,seen,blocked
    sim.advance=observe
    try:
        _,run=sim.block(c,cp,1024)
    finally:
        sim.advance=saved
    return run,reports
def edit(cp,**fields):
    cfg,s,*rest=deepcopy(cp)
    ctrl=replace(s.controllers[0],**fields)
    return (cfg,replace(s,controllers=(ctrl,)),*rest)
def match(r,t):
    return sim.e.pilot.encoded(r)==sim.e.pilot.encoded(t)
def distances(run,other):
    return [f['t'] for f,g in zip(run['frames'],other['frames']) if any(f[k]!=g[k] for k in ('pose','issued','mode','energy','caught'))]
def single_action(case,start,original,swap,step):
    # Restore the recipient's association after this one decision. The two
    # decision policies consume the very same draws on the critical step.
    other=swap[1].controllers[0].memory.entries
    normal=sim.w.choose_action
    def one(ctrl,rays,model,rng):
        if ctrl.completed+1!=step:
            return normal(ctrl,rays,model,rng)
        base=normal(ctrl,rays,model,deepcopy(rng))
        alternative=normal(replace(ctrl,memory=replace(ctrl.memory,entries=deepcopy(other))),rays,model,rng)
        assert alternative.associative.action_learning['draw']==base.associative.action_learning['draw']
        assert alternative.issued!=base.issued
        cd=replace(alternative.associative,memory_state=base.associative.memory_state)
        return replace(alternative,associative=cd)
    sim.w.choose_action=one
    try:
        _,result=sim.block(case,deepcopy(start),1024)
    finally:
        sim.w.choose_action=normal
    assert all(match(x,y) for x,y in zip(result['frames'][:step-513],original['frames'][:step-513]))
    return result
def totals():
    from analyze import read
    cnt=Counter()
    for r in read(Path('data')):
        if not r['both']:
            continue
        cnt['pairs']+=1
        hue=1 if r['case']['food_hue']=='red' else -1
        yes=''
        for g in 'BC':
            a=r['runs'][g]['own']['initial']['state']['controllers'][0]['memory']['entries']
            assert all(z['key']==[hue,0] for z in a)
            if a:yes+=g
            cnt[g]+=int(bool(a))
            cnt['entries']+=len(a)
        cnt['both_'+(yes or 'none')]+=1
    return dict(cnt)

def check_c(case,base,original,result):
    """A second implementation zeros only the returned score on one query.
    Entries, counters, learning and future calls keep the recipient's ordinary code.
    """
    from v0_4.reference import associative_memory as memory
    saved=memory.score
    def test(drop):
        events=[]
        def do_query(state,key,config):
            v,after=saved(state,key,config)
            if state.completed_transitions==521:
                assert key==(1,0) and v==0.18017578125
                events.append(v)
                if drop:
                    return 0.0,after
            return v,after
        memory.score=do_query
        try:
            _,out=sim.block(case,deepcopy(base),1024)
        finally:
            memory.score=saved
        assert len(events)==1
        return out
    assert match(test(False),original)
    assert match(test(True),result)
    assert result['frames'][-1]['t']==961 and not result['alive']
    assert sum(bool(f['caught']) for f in result['frames'])==4
    print('C: zeroing one score at 522 reproduced the entire alternate path and terminal signature. Unchanged-score control matched the original.')

def confirm_path(case,refs,audit):
    f=refs['B']['own']['frames']
    for idx,(cx,cy) in enumerate(case['blocks']):
        windows=[v['t'] for v in f if v['t']>=936 and abs(v['pose'][0]-cx)<.35 and abs(v['pose'][1]-cy)<.35]
        assert windows==[[972,973],[958,959,960,961],[]][idx]
    for t in range(984,988):
        x=audit['B']['own'][t]
        assert x['observation']['walls']==154 and sum(x['observation'].values())==154
        assert f[t-513]['mode']=='avoid'
    assert all(v['mode']=='return' for v in f if v['t'] in (958,959,960,961,972,973))
    assert all(v['mode']!='avoid' for v in f if v['t']>=988)
    assert f[982-513]['caught']=='prey-0'
    for g in 'BC':
        for arm in sim.ARMS:
            for t,d in audit[g][arm].items():
                if t>545:
                    assert (not d['anchor'] or d['anchor']>512)
                    assert all(z['last_update_transition']>512 for z in d['entries'])
    assert not distances(refs['C']['swap'],refs['C']['cue'])
    assert distances(refs['B']['swap'],refs['B']['cue'])[0]==518
    print('Window and wall checks passed. All O48 opening records gone or updated by decision 546.')

def main():
    r=load_case()
    case=sim.build(48)
    assert match(case,r['case'])
    refs=r['runs']; cp={}
    audit={}
    for g in 'BC':
        cp[g],pre=sim.block(case,sim.birth(case,g),512)
        assert match(pre,refs[g]['pre'])
    for g,other,decision_step in [('B','C',513),('C','B',522)]:
        audit[g]={}
        for arm in sim.ARMS:
            start=sim.transfer(case,cp[g],cp[other],arm)
            run,decisions=tracked(case,start,True)
            assert match(run,refs[g][arm])
            audit[g][arm]=decisions
            i=decision_step-513
            print(g,arm,decision_step,decisions[decision_step],run['frames'][i]['issued'])
        assert not distances(refs[g]['own'],refs[g]['place'])
        base=sim.transfer(case,cp[g],cp[other],'own')
        ctrl=base[1].controllers[0]
        donor=cp[other][1].controllers[0]
        for a in ('own','place'):
            tmp=sim.transfer(case,cp[g],cp[other],a)
            # Change only the entry tuple. Keep query/update counters and trace untouched.
            alt=edit(tmp,memory=replace(ctrl.memory,entries=deepcopy(donor.memory.entries)))
            run,_=tracked(case,alt)
            test='cue' if a=='own' else 'swap'
            assert match(run['frames'],refs[g][test]['frames'])
            print('Only food entry in',g,a,'matches ALL frames of',test)
        tmp=sim.transfer(case,cp[g],cp[other],'swap')
        result=single_action(case,base,refs[g]['own'],tmp,decision_step)
        if g=='C':
            check_c(case,base,refs[g]['own'],result)
        result=json.loads(sim.e.pilot.encoded(result))
        print('Single action', g, 'diff vs cue', distances(result,refs[g]['cue'])[:2], 'vs swap', distances(result,refs[g]['swap'])[:2],
            'captures',sum(bool(i['caught']) for i in result['frames']), 'energy', result['frames'][-1]['energy'])
        (HERE/f'{g}_one.json').write_bytes(sim.e.pilot.encoded(result))
    confirm_path(case,refs,audit)
    print(totals())
    for t in range(978,1002):
        x=audit['B']['own'][t];f=refs['B']['own']['frames'][t-513]
        print(t, f['mode'],x['observation'],x['anchor'],x['entries'] if t in (982,983) else '')
    out=HERE/'audit.json'
    out.write_bytes(sim.e.pilot.encoded(audit))
if __name__=='__main__':main()
