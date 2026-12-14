"""Exploratory after inspecting L. Cross B's place and cue records at C's birth."""
import argparse
import json
import gzip
from dataclasses import replace,asdict
from pathlib import Path
from v0_4.reference.spatial_memory import FoodPlaceAnchor
from v0_4.reference.associative_memory import AssociationEntry
from .relay import scene, arena, block
from .replicate import record, pilot
from .seeds import L
from .analyze import first,write


def mixed(i, lives, place, cues):
    c=scene(i,'C')
    cfg,s,*rest=arena.birth(c,'C')
    own=s.controllers[0]
    a=lives['C'+place]['received']['anchor']
    entries=lives['C'+cues]['received']['entries']
    entries=tuple(AssociationEntry(**dict(v,key=tuple(v['key']))) for v in entries)
    agent=replace(own,anchor=FoodPlaceAnchor(**a) if a else None,memory=replace(own.memory,entries=entries))
    _,life=block(c,(cfg,replace(s,controllers=(agent,)),*rest),64)
    src=life['initial']['state']['controllers'][0]
    assert src['anchor']==a
    assert pilot.digest(src['memory']['entries'])==pilot.digest(lives['C'+cues]['received']['entries'])
    return life


def result(case, lives, hybrids):
    f={'TT':lives['CT']['frames'][:64], 'OO':lives['CO']['frames'][:64],
       'TO':hybrids['TO']['frames'], 'OT':hybrids['OT']['frames']}
    def diff(a,b):
        return first(f[a],f[b],'issued')
    def present(k):
        return bool(lives[k]['leaving']['anchor'])
    def rewritten(k):
        return present(k) and lives[k]['leaving']['anchor']['updated_transition']>-128
    return dict(case=case, full=diff('TT','OO'),place_fixed_T_cues=diff('TT','OT'),
        place_fixed_O_cues=diff('TO','OO'), cues_fixed_T_place=diff('TT','TO'),
        cues_fixed_O_place=diff('OT','OO'), A_places=int(present('AT'))+int(present('AO')),
        B_places=int(rewritten('BT'))+int(rewritten('BO')))


def generate(raw,out):
    out.mkdir(parents=True,exist_ok=False)
    rows=[]
    hashes={}
    for i in range(L):
        case=f'L3-{i:03}'
        lives=json.loads(gzip.decompress((raw/'L'/(case+'.json.gz')).read_bytes()))['lives']
        variants={k:mixed(i,lives,*k) for k in ('TO','OT')}
        for k in variants:
            init=variants[k]['initial']
            ref=lives['CT']['initial']
            assert init['rng']==ref['rng'] and init['alloc']==ref['alloc']
            assert pilot.digest(init['state']['prey'])==pilot.digest(ref['state']['prey'])
            assert pilot.digest(init['state']['poses'])==pilot.digest(ref['state']['poses'])
        rows.append(result(case,lives,json.loads(pilot.encoded(variants))))
        hashes[case]=record(out,case,variants)
    write(out,'components.csv',rows)
    (out/'hashes.json').write_text(json.dumps(hashes,indent=2,sort_keys=True)+'\n',encoding='utf8',newline='\n')
    print('Completed 64 sets of crossed records.')


if __name__=='__main__':
    if not __debug__: raise RuntimeError("Python assertions must be enabled")
    p=argparse.ArgumentParser()
    p.add_argument('--raw',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    generate(a.raw,a.out)
