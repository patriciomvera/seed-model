"""Three histories plus an order check, using the original Seed v0.5 policy."""
from pathlib import Path
from copy import deepcopy
from dataclasses import asdict,replace
import argparse, time, math, gzip, platform, json, hashlib
from concurrent.futures import ProcessPoolExecutor
import baseline as b
import numpy as np
import scipy
e=b.e
HERE=Path(__file__).resolve().parent
KEY='open-geometry-v05-1'
INPUTS=['baseline.py','run.py','PLAN.md','preflight.py']
TRANSFERS={'MT':('T','both'),'MH':('H','both'),'PT':('T','place'),'PH':('H','place'),'AT':('T','cue'),'AH':('H','cue')}
def case(i):
    c=e.pilot.cases(f'{KEY}-{i//2:02}')[i%2]
    uid=f'G{i:02}'; y=1.4*(-1 if i%4<2 else 1)
    c.update(case_id=uid,axis='V',sites={'T':[5.,5-y],'H':[5.,5+y]},
             side=[[3.8,5+y],[6.2,5+y]],blocks=[[5.,5-y],[5.,5+y],[3.8,5+y],[6.2,5+y]])
    c['poses'][0]=[5.,5.,math.tau*e.draw(f'{KEY}/{uid}/heading')]
    return c
def objects(c,g):
    if g=='C':return ()
    return tuple(b.square(x,.70) for x in [c['sites'][g],*c['side']])
def food(c,j,phase,k,p):
    d=2.35+1.50*e.draw(f"{KEY}/{c['case_id']}/{phase}/{k}")
    target=(5.,5.+(2*j-1)*d)
    assert all(math.dist(target,s)>.9 for s in c['blocks'])
    return e.spawn(p,target)
def refresh(c,s,phase):
    return replace(s,prey=tuple(food(c,j,phase,0,p) for j,p in enumerate(s.prey)))
def geometry(c,cp,g):
    cfg,s,*rest=cp
    cfg=replace(cfg,world=replace(cfg.world,objects=objects(c,g)))
    if not b.valid_pose(cfg.world,s.poses[0],cfg.body):return None
    return cfg,s,*rest
def birth(c,g):
    cfg,s,*rest=e.birth(c,'V')
    cp=geometry(c,(cfg,refresh(c,s,'exposure'),*rest),g)
    assert cp
    return cp
def fork(c,cp,donor=None,kind='own'):
    cfg,s,*rest=geometry(c,deepcopy(cp),'C')
    assert s.completed==192 and not s.controllers[0].terminal
    own=s.controllers[0]
    if donor:
        src=donor[1].controllers[0]
        if kind in ('both','place'):own=replace(own,anchor=deepcopy(src.anchor))
        if kind in ('both','cue'):own=replace(own,memory=deepcopy(src.memory))
    s=replace(refresh(c,s,'open'),controllers=(own,))
    rest[-1]=[0,0]
    return cfg,s,*rest
def record(cp):
    cfg,s,model,rng,alloc,appearance,dev,idx=cp
    return dict(state=asdict(s),dev=asdict(dev),rng=deepcopy(rng.bit_generator.state),alloc=deepcopy(alloc.bit_generator.state),indices=idx[:])
def block(c,cp,stop):
    first=record(cp)
    cfg,s,model,rng,alloc,appearance,dev,idx=cp
    phase='exposure' if stop<=192 else 'open'
    if phase=='open':assert not cfg.world.objects and s.completed>=192
    frames=[]
    while s.completed<stop and not s.controllers[0].terminal:
        t=s.completed+1
        pp=list(s.prey)
        for j,p in enumerate(pp):
            if not p.available and p.reappears_at_step==s.completed:
                idx[j]+=1
                pp[j]=food(c,j,phase,idx[j],p)
        s=replace(s,prey=tuple(pp))
        bef=s.controllers[0]
        dev,body,adjusted=dev.prepare(cfg,model)
        audit=e.prev.CreditAudit(adjusted)
        new,prop,claims,seen,limited=b.advance(s,body,audit,rng,alloc,appearance)
        ctrl,pose=new.controllers[0],new.poses[0]
        assert ctrl.completed==dev.age==t
        assert (ctrl.anchor is not None and ctrl.anchor.updated_transition==t)==(ctrl.energy>bef.energy)
        assert audit.reward==ctrl.energy-max(0,bef.energy-body.metabolic_cost)
        assert len(claims)<=1
        if not body.world.objects:assert not (seen or limited)
        frames.append(dict(t=t,pose=[pose.x,pose.y,pose.heading],energy=ctrl.energy,yolk=dev.yolk,
            caught=claims[0]['prey'] if claims else None,prey=[p.position(t,False) if p.available else None for p in s.prey],
            place=ctrl.anchor.updated_transition if ctrl.anchor else None,mode=prop.decision.mode,
            issued=prop.issued,effective=prop.effective,seen=seen,limited=limited))
        s=new
    result=(cfg,s,model,rng,alloc,appearance,dev,idx)
    return result,dict(initial=first,frames=frames,alive=not s.controllers[0].terminal,signature=e.prev.signature(s,rng,alloc,dev))
def run_one(i,folder=None):
    c=case(i);pre={};post={};cp={};omitted=[]
    for g in 'THC':
        mid,a=block(c,birth(c,g),96)
        cp[g],z=block(c,deepcopy(mid),192)
        pre[g]=dict(initial=a['initial'],frames=a['frames']+z['frames'],signature=z['signature'],checkpoint96=a['signature'])
        if g=='C':continue
        other='H' if g=='T' else 'T'
        alt=geometry(c,mid,other)
        if alt is None:
            omitted.append(g+other)
            continue
        cp[g+other],zz=block(c,alt,192)
        assert zz['initial']==z['initial']
        pre[g+other]=dict(initial=a['initial'],frames=a['frames']+zz['frames'],signature=zz['signature'],checkpoint96=a['signature'])
    assert pre['T']['initial']==pre['H']['initial']==pre['C']['initial']
    for k in pre:
        start=fork(c,cp[k])
        _,after=block(c,start,1024)
        post[k]=after
    for k,(src,kind) in TRANSFERS.items():
        start=fork(c,cp['C'],cp[src],kind)
        _,after=block(c,start,1024 if kind=='both' else 256)
        expected=deepcopy(post['C']['initial'])
        for key in ('anchor','memory') if kind=='both' else ('anchor',) if kind=='place' else ('memory',):
            expected['state']['controllers'][0][key]=post[src]['initial']['state']['controllers'][0][key]
        assert expected==after['initial']
        post[k]=after
    assert all(len(q['frames'])>=64 for q in post.values())
    assert all(q['frames'][0]['prey']==post['C']['frames'][0]['prey'] for q in post.values())
    result=dict(case=c,pre=pre,post=post,omitted=omitted)
    if folder is None:return result
    raw=e.pilot.encoded(result)
    (folder/(c['case_id']+'.json.gz')).write_bytes(gzip.compress(raw,compresslevel=5,mtime=0))
    return c['case_id'],hashlib.sha256(raw).hexdigest()
def job(pair):return run_one(*pair)
if __name__=='__main__':
    assert __debug__
    p=argparse.ArgumentParser()
    p.add_argument('--out',required=True,type=Path)
    p.add_argument('--workers',type=int,default=4)
    a=p.parse_args()
    e.prev.previous.inputs()
    assert len({case(i)['controller_seeds'][0] for i in range(64)})==64
    f=a.out/'traces'
    f.mkdir(parents=True,exist_ok=False)
    receipt=dict(parent=b.REV,python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__,
      digest={n:hashlib.sha256((HERE/n).read_bytes()).hexdigest() for n in INPUTS})
    (a.out/'design.json').write_text(json.dumps(receipt,indent=2)+'\n')
    start=time.time();d={}
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        for k,h in pool.map(job,[(i,f) for i in range(64)]):
            d[k]=h
            print(k,h[:12],round(time.time()-start,1),flush=True)
    (a.out/'digests.json').write_text(json.dumps(d,sort_keys=True,indent=2)+'\n')
