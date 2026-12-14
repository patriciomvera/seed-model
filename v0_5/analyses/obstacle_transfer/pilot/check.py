"""Audit actual moves and post hoc examples. No policy changes or replays of choices."""
from simulate import *
from analyze import read, inside
from types import SimpleNamespace
from statistics import median
from v0_4.reference.pose import BodyPose

def verify(folder):
    observed=[]
    for r in read(folder):
        name=r['case']['case_id'];i=int(name[1:])
        cfg,s,*_=birth(build(i),'B')
        pre=r['runs']['B']['pre']
        f=pre['frames']
        actual=s.poses[0]
        streak=worst=0
        # First and last blocked step and a deterministic sample of other real moves.
        indices=[j for j,fr in enumerate(f) if fr['blocked']]
        sample={len(f)//3,len(f)//2,len(f)-1}
        if indices:sample.update([indices[0],indices[-1]])
        for j,row in enumerate(f):
            result=BodyPose(*row['pose'])
            assert not inside(result.x,result.y,r['case'])
            if j in sample:
                _,body,_=solid.resolve_motion(replace(s,poses=(actual,)),cfg,{0:SimpleNamespace(effective=row['effective'])})
                assert math.dist(body[0].center,result.center)<1e-10 and abs(body[0].heading-result.heading)<1e-10
                assert valid_pose(cfg.world,result,cfg.body)
            streak=streak+1 if row['blocked'] else 0
            worst=max(worst,streak);actual=result
        observed.append(dict(pair=name,alive=pre['alive'],checks=len(sample),longest_limited_run=worst,terminal_limited_run=streak))
        if name=='O42':
            for a,b in (('swap','place'),('own','cue')):
                def path(arm):return [(q['pose'],q['issued'],q['energy'],q['caught']) for q in r['runs']['B'][arm]['frames']]
                assert path(a)==path(b)
        if name=='O02':
            assert [r['runs']['B'][k]['alive'] for k in ARMS]==[False,True,False,False]
    print('Original solver agrees on',sum(x['checks'] for x in observed),'sampled moves.')
    print('Limited in every one of the last 64 steps before early exhaustion:',sum(not x['alive'] and x['terminal_limited_run']>=64 for x in observed))
    (folder/'additional_checks.json').write_text(json.dumps(observed,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True)
    verify(p.parse_args().data)
