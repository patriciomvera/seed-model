"""Additional post hoc movement checks and breakdown of the two orders."""
from run import *
from analyze import records,write_csv,entries
from v0_4.reference.pose import BodyPose
from types import SimpleNamespace

def audit(root,output):
    rows=[];checks=0
    for r in records(root):
        c=r['case']
        for k,before in r['pre'].items():
            cfg,state,*_=birth(c,k[0])
            sequence=before['frames']
            for i in [0,47,95,96,143,191]:
                body=BodyPose(*sequence[i-1]['pose']) if i else state.poses[0]
                layout=k[0] if i<96 else k[-1]
                sc=replace(cfg,world=replace(cfg.world,objects=objects(c,layout)))
                assert b.valid_pose(sc.world,body,cfg.body)
                action=SimpleNamespace(effective=sequence[i]['effective'])
                _,p,_=b.solid.resolve_motion(replace(state,poses=(body,)),sc,{0:action})
                assert math.dist([p[0].x,p[0].y,p[0].heading],sequence[i]['pose'])<1e-10
                checks+=1
            f=r['post'][k]['frames'][:64]
            visits={n:entries(x,sequence[-1]['pose'],f) for n,x in c['sites'].items()}
            rows.append(dict(case=c['case_id'],history=k,first_command_mode=f[0]['mode'],
                T=int(bool(visits['T'])),H=int(bool(visits['H'])),
                first_site=min((t[0],n) for n,t in visits.items() if t)[1] if any(visits.values()) else 'neither',
                catches=sum(int(bool(x['caught'])) for x in f),sampled_steps=6))
        for k in r['omitted']:
            q=BodyPose(*r['pre'][k[0]]['frames'][95]['pose'])
            assert b.overlaps(cfg.body.polygon(q),objects(c,k[-1])[0])
    write_csv(output,rows)
    print('Rechecked',checks,'poses against the full collision solver.')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();audit(a.data,a.out)
