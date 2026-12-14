"""Checks outside the 64 evaluation sets."""
from run import *
from types import SimpleNamespace
from v0_4.reference.pose import BodyPose
def main():
    for i in (100,102):
        c=case(i)
        for g in 'TH':
            cfg,s,model,rng,alloc,appearance,dev,idx=birth(c,g)
            sign=1 if c['sites'][g][1]>5 else -1
            clear=replace(cfg,world=replace(cfg.world,objects=()))
            p=BodyPose(5,5,sign*math.pi/2)
            def view(cfg):
                return b.sensor.observe(replace(s,poses=(p,)),cfg,0,appearance)[2]['contribution_bins']
            key='prey-1' if sign==1 else 'prey-0'
            assert view(cfg)['static-0'] and view(cfg)[key]==0 and view(clear)[key]>0
            st=replace(s,poses=(BodyPose(5,5+sign*.5,sign*math.pi/2),))
            cmd=SimpleNamespace(effective=(0.,.2))
            a=b.motion(st,cfg,cmd)[1][0]
            z=b.motion(st,clear,cmd)[1][0]
            assert (a.y-5)*sign<.56 and abs((z.y-5)*sign-.7)<1e-10
            assert a==b.solid.resolve_motion(st,cfg,{0:cmd})[1][0]
            assert geometry(c,(cfg,replace(st,poses=(BodyPose(*c['sites'][g],0.),))),g) is None
    r=run_one(108)
    for k in 'THC':
        s,t=block(r['case'],birth(r['case'],k),192)
        assert t['frames']==r['pre'][k]['frames'] and t['signature']==r['pre'][k]['signature']
    print('PASS. Occlusion, physical blocking, release, overlap rejection and uninterrupted history reproduction.')
if __name__=='__main__':main()
