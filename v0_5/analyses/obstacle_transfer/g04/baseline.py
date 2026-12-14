"""Matched feeding histories with three removable barriers. Requires Seed Model."""
import os, sys, json, math, hashlib, gzip, time, platform, argparse
from pathlib import Path
from copy import deepcopy
from dataclasses import replace, asdict
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import scipy
sys.path.insert(0,os.environ.get('SEED_ROOT', os.getcwd()))
from v0_5.experiments.exp_004_crossed_lines import simulate as e
from v0_4.seed_model import world as solid
from v0_4.seed_model.embodiment import valid_pose,overlaps
from v0_4.reference.geometry import square
from v0_4.reference.orientation import bodily_motion
from v0_4.experiments.exp_006_feeding_conditioning.controller import LocalView
from v0_4.experiments.exp_005_color_association import sensor
w=e.world
HERE=Path(__file__).resolve().parent
REV='bdbb2467671cc0b95e05b89656c5a0afb1143e13'
KEY='obstacle-transfer-v05-pilot-1'
ARMS=('own','swap','place','cue')
SIDES=('B','C')
SIDE=.70
def build(i):
    cid=f'O{i:02d}'
    c=e.pilot.cases(f'{KEY}-{i//2:02d}')[i%2]
    c.update(case_id=cid,axis=('V','H')[(i//2)%2],sign=(-1,1)[(i//4)%2])
    c['poses'][0]=[5.,5.,math.tau*e.draw(KEY+'/'+cid+'/heading')]
    c['blocks']=[xy(c,q*c['sign'],s) for q,s in [(1.4,0.),(-1.4,-1.2),(-1.4,1.2)]]
    return c
def xy(c,q,s=0.):
    return (5+s,5+q) if c['axis']=='V' else (5+q,5+s)
def food(c,phase,j,k):
    u=e.draw(f"{KEY}/{c['case_id']}/{phase}/{j}/{k}")
    return xy(c,(2*j-1)*(2.35+1.5*u))
def spawn(c,phase,p,j,k):
    target=food(c,phase,j,k)
    assert all(math.dist(target,center)>.59 for center in c['blocks'])
    return e.spawn(p,target)
def obstacles(c):
    return tuple(square(center,SIDE) for center in c['blocks'])
def birth(c,side):
    cfg,s,model,rng,alloc,appearance,dev,idx=e.birth(c,c['axis'])
    cfg=replace(cfg,world=replace(cfg.world,objects=obstacles(c) if side=='B' else ()))
    s=replace(s,prey=tuple(spawn(c,'pre',p,j,0) for j,p in enumerate(s.prey)))
    assert valid_pose(cfg.world,s.poses[0],cfg.body)
    return (cfg,s,model,rng,alloc,appearance,dev,idx)
def transfer(c,cp,other,arm):
    cfg,s,model,rng,alloc,appearance,dev,idx=deepcopy(cp)
    before=s.controllers[0]
    assert not before.terminal and before.completed==512
    after=before
    if arm!='own':
        donor=other[1].controllers[0]
        assert not donor.terminal and donor.completed==512
        if arm in ('swap','place'):after=replace(after,anchor=deepcopy(donor.anchor))
        if arm in ('swap','cue'):after=replace(after,memory=deepcopy(donor.memory))
    assert replace(after,anchor=before.anchor,memory=before.memory)==before
    cfg=replace(cfg,world=replace(cfg.world,objects=()))
    s=replace(s,controllers=(after,),prey=tuple(spawn(c,'post',p,j,0) for j,p in enumerate(s.prey)))
    return (cfg,s,model,rng,alloc,appearance,dev,[0,0])
def nearby(cfg,pose,p):
    # A conservative broad phase. The full polygon is always inside this swept disc.
    radius=max(math.hypot(x,y) for x,y in cfg.body.local_vertices())+abs(p.effective[1])+1e-7
    items=[]
    for obj in cfg.world.objects:
        (xl,yl),_,(xh,yh),_=obj.vertices
        if math.hypot(max(xl-pose.x,0,pose.x-xh),max(yl-pose.y,0,pose.y-yh))<=radius:
            items.append(obj)
    return tuple(items)
def motion(s,cfg,p):
    items=nearby(cfg,s.poses[0],p) if cfg.world.objects else ()
    if items:
        narrow=replace(cfg,world=replace(cfg.world,objects=items))
        turned,moved,_=solid.resolve_motion(s,narrow,{0:p})
    else:
        bare=replace(cfg,world=replace(cfg.world,objects=())) if cfg.world.objects else cfg
        turned,moved,_=w.resolve_motion(s,bare,{0:p})
    return turned,moved,bool(items)
def advance(s,cfg,model,rng,alloc,appearance):
    before=s.controllers[0]; pose=s.poses[0]
    rays,chroma,meta=sensor.observe(s,cfg,0,appearance,True)
    seen=sum(n for label,n in meta['contribution_bins'].items() if label.startswith('static-'))
    proposal=w.choose_action(before,rays,LocalView(model,chroma),rng)
    turned,moved,near=motion(s,cfg,proposal)
    actual=moved[0]
    if cfg.world.objects:
        assert valid_pose(cfg.world,actual,cfg.body)
    theta,dx=proposal.effective
    obstruction=near and (abs(actual.heading-pose.heading-theta)>1e-8 or abs(math.dist(pose.center,actual.center)-abs(dx))>1e-8)
    prey,offered,claims=w.allocate_prey(s,cfg,turned,moved,(0,),alloc)
    mo=bodily_motion(pose,actual)
    after,_=w.complete(before,proposal,model,mo,offered[0],cfg.metabolic_cost)
    new=replace(s,poses=moved,controllers=(after,),prey=prey,completed=s.completed+1)
    return new,proposal,claims,seen,obstruction
def block(c,cp,stop):
    cfg,s,model,rng,alloc,appearance,dev,idx=cp
    phase='pre' if stop==512 else 'post'
    assert (phase=='pre') or not cfg.world.objects
    initial=dict(state=asdict(s),dev=asdict(dev),rng=rng.bit_generator.state,
                 alloc=alloc.bit_generator.state,indices=idx[:])
    frames=[]
    while s.completed<stop and not s.controllers[0].terminal:
        t=s.completed+1
        pp=list(s.prey)
        for j,p in enumerate(pp):
            if not p.available and p.reappears_at_step==s.completed:
                idx[j]+=1
                pp[j]=spawn(c,phase,p,j,idx[j])
        s=replace(s,prey=tuple(pp))
        before=s.controllers[0]
        dev,body,adjusted=dev.prepare(cfg,model)
        audit=e.prev.CreditAudit(adjusted)
        new,prop,claims,seen,blocked=advance(s,body,audit,rng,alloc,appearance)
        own,pose=new.controllers[0],new.poses[0]
        gain=own.energy-before.energy
        assert (own.anchor is not None and own.anchor.updated_transition==t)==(gain>0)
        assert not (gain>0 and not claims) and len(claims)<=1
        assert own.completed==dev.age==t
        assert audit.reward==own.energy-max(0,before.energy-body.metabolic_cost)
        assert not(phase=='post' and (seen or blocked))
        frames.append(dict(t=t,pose=[pose.x,pose.y,pose.heading],energy=own.energy,yolk=dev.yolk,
            gain=gain,credit=audit.reward,caught=claims[0]['prey'] if claims else None,
            prey=[p.position(t,False) if p.available else None for p in s.prey],
            anchor=asdict(own.anchor) if own.anchor else None,mode=prop.decision.mode,
            issued=prop.issued,effective=prop.effective,seen=seen,blocked=blocked))
        s=new
    return (cfg,s,model,rng,alloc,appearance,dev,idx),dict(initial=initial,frames=frames,
       alive=not s.controllers[0].terminal,signature=e.prev.signature(s,rng,alloc,dev))
def run(job):
    folder,i=job
    c=build(i)
    cp={}; runs={}
    for side in SIDES:
        cp[side],pre=block(c,birth(c,side),512)
        runs[side]=dict(pre=pre)
    assert runs['B']['pre']['initial']==runs['C']['pre']['initial']
    both=all(runs[k]['pre']['alive'] for k in SIDES)
    for side,other in (('B','C'),('C','B')):
        if not runs[side]['pre']['alive']:continue
        for arm in ARMS if both else ['own']:
            start=transfer(c,cp[side],cp[other],arm)
            _,rec=block(c,start,1024)
            runs[side][arm]=rec
            if both:
                baseline=deepcopy(runs[side]['own']['initial'])
                donor=cp[other][1].controllers[0]
                host=baseline['state']['controllers'][0]
                if arm in ('place','swap'):host['anchor']=asdict(donor.anchor) if donor.anchor else None
                if arm in ('cue','swap'):host['memory']=asdict(donor.memory)
                assert rec['initial']==baseline
    if both:assert runs['B']['own']['initial']['state']['prey']==runs['C']['own']['initial']['state']['prey']
    raw=e.pilot.encoded(dict(case=c,runs=runs,both=both))
    (folder/(c['case_id']+'.json.gz')).write_bytes(gzip.compress(raw,compresslevel=5,mtime=0))
    return c['case_id'],hashlib.sha256(raw).hexdigest()
def main():
    assert __debug__
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--workers',type=int,default=2)
    args=parser.parse_args()
    e.prev.previous.inputs()
    assert len({build(i)['controller_seeds'][0] for i in range(64)})==64
    folder=args.out/'traces'
    folder.mkdir(exist_ok=False,parents=True)
    receipt=dict(parent=REV,python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__,
                 digest={n:hashlib.sha256((HERE/n).read_bytes()).hexdigest() for n in ('PROTOCOL.md','simulate.py','engineering.py')})
    (args.out/'design.json').write_text(json.dumps(receipt,indent=2)+'\n')
    start=time.time()
    digests={}
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for k,d in pool.map(run,[(folder,i) for i in range(64)]):
            digests[k]=d
            print(k,d[:12],round(time.time()-start,1),flush=True)
    (args.out/'digests.json').write_text(json.dumps(digests,sort_keys=True,indent=2)+'\n')
if __name__=='__main__':main()
