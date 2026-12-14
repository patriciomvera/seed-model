"""Off-grid checks, run before the 64 evaluation pairs."""
from simulate import *
from types import SimpleNamespace
from v0_4.reference.pose import BodyPose

def main():
    assert __debug__
    c=build(116)
    cfg,s,model,rng,alloc,appearance,dev,idx=birth(c,'B')
    assert c['axis']=='V' and c['sign']==1
    def visible(conf,st):
        return sensor.observe(st,conf,0,appearance)[2]['contribution_bins']
    clear=replace(cfg,world=replace(cfg.world,objects=()))
    view=replace(s,poses=(BodyPose(5,5,math.pi/2),))
    # Use the real ray sensor to verify occlusion of the forward bait.
    assert visible(cfg,view)['prey-1']==0 and visible(clear,view)['prey-1']>0
    assert visible(cfg,view)['static-0']>0
    def move(pose,th,dx,conf=cfg):
        test=replace(s,poses=(pose,))
        p=SimpleNamespace(effective=(th,dx))
        a,b,_=motion(test,conf,p)
        u,v,_=solid.resolve_motion(test,conf,{0:p})
        for x,y in [(a,u),(b,v)]:
            assert math.dist(x[0].center,y[0].center)<1e-11
            assert abs(x[0].heading-y[0].heading)<1e-11
        assert valid_pose(conf.world,b[0],conf.body)
        return b[0]
    pose=BodyPose(5,5.5,math.pi/2)
    assert move(pose,0.,.2).y<5.56 and abs(move(pose,0.,.2,clear).y-5.7)<1e-10
    assert abs(move(BodyPose(5,3.6,-math.pi/2),0.,.2).y-3.4)<1e-10
    gr=np.random.default_rng(1905)
    for _ in range(100):
        pose=BodyPose(*gr.uniform(.55,9.45,size=2),gr.uniform(0,math.tau))
        if valid_pose(cfg.world,pose,cfg.body):move(pose,gr.uniform(-.35,.35),.2)
    for j in range(4):
        case=build(120+j)
        x=birth(case,'C')
        _,old=e.step_block(case['case_id'],case['axis'],deepcopy(x),12,'pre')
        _,new=block(case,x,12)
        for a,b in zip(old['frames'],new['frames'],strict=True):
            assert all(a[k]==b[k] for k in ('pose','issued','energy','mode','effective','yolk','credit'))
        assert old['final']==new['signature']
    print('PASS: direct occlusion and release, collision and gate, motion parity, four 12-step clear histories.')
if __name__=='__main__':main()
