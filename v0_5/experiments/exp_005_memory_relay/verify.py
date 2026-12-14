"""Recompute the tables, validate hashed records and replay selected cases independently."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from .analyze import generate, digest
from .diagnostics import describe, get
from .replicate import pair, replica, control, HERE, sim
from .seeds import manifest
from .relay import series, arena, block, scene, install

def verify(raw,reference,rerun):
    with TemporaryDirectory() as tmp:
        new=Path(tmp)/'audit'
        summary=generate(raw,new)
        describe(raw,new)
        assert set(p.name for p in new.iterdir())==set(p.name for p in reference.iterdir())
        for p in sorted(new.iterdir()):
            if p.read_bytes()!=(reference/p.name).read_bytes():
                raise ValueError('Different output in '+p.name)
        print('Verified all tables, 128 replication worlds, 64 relay sets, 128 hybrid traces and source locks.',flush=True)
    new={seed for c in manifest() for seed in c['seeds'].values()}
    for prefix in ('obstacle-transfer-v05-pilot-1','open-geometry-v05-1'):
        for i in range(64):
            for old in sim.pilot.cases(f'{prefix}-{i:02}'):
                assert new.isdisjoint(old['seeds'].values())
    print('Also checked seed disjointness against the obstacle pilot and geometry sets.',flush=True)
    if not rerun:return
    control()
    for name in sorted(set(['R000',summary['R_example']]+summary['primary']['U']['switches'])):
        assert digest(pair(replica(int(name[1:]))))==digest(get(raw/'R',name))
        print('Matched',name,flush=True)
    for i in (0,1,4,63):
        c=scene(i,'A')
        end,_=block(c,arena.birth(c,'B'),192)
        b=scene(i,'B')
        end,_=block(b,install(arena.birth(b,'C'),end[1].controllers[0]),128)
        c=scene(i,'C')
        _,ct=block(c,install(arena.birth(c,'C'),end[1].controllers[0]),256)
        name=f'L3-{i:03}'
        ref=get(raw/'L',name)
        assert digest(series(i))==digest(ref)
        stored=ref['lives']['CT']
        assert digest(ct['frames'])==digest(stored['frames']) and ct['signature']==stored['signature']
        print('Matched full relay and uninstrumented C',name,flush=True)


if __name__=='__main__':
    if not __debug__:raise RuntimeError("Run with Python assertions enabled.")
    p=argparse.ArgumentParser()
    p.add_argument('--raw',type=Path,required=True)
    p.add_argument('--results',type=Path,default=HERE/'results')
    p.add_argument('--replay',action='store_true')
    args=p.parse_args()
    verify(args.raw,args.results,args.replay)
