"""Descriptive checks added after looking at the relay. Rebuild from stored full precision."""
import argparse
import gzip
import hashlib
import json
import math
from pathlib import Path
from .analyze import first, write, L
from .components import result

def get(raw,case):
    return json.loads(gzip.decompress((raw/(case+'.json.gz')).read_bytes()))


def describe(raw,out):
    hybrids=[]
    rows=[]
    hashes=json.loads((raw/'components'/'hashes.json').read_bytes())
    for i in range(L):
        name=f'L3-{i:03}'
        d=get(raw/'L',name)
        lives=d['lives']
        h=get(raw/'components',name)
        assert hashlib.sha256(gzip.decompress((raw/'components'/(name+'.json.gz')).read_bytes())).hexdigest()==hashes[name]
        for k,life in h.items():
            host=life['initial']['state']['controllers'][0]
            assert host['anchor']==lives['C'+k[0]]['received']['anchor']
            assert host['memory']['entries']==lives['C'+k[1]]['received']['entries']
        x=result(name,lives,h)
        hybrids.append(x)
        a,b=(lives[k]['frames'] for k in ['CT','CO'])
        assert x['full']==first(a[:64],b[:64],'issued')
        def separation(t):
            return math.dist(a[t-1]['pose'][:2],b[t-1]['pose'][:2])
        def delta(t):
            return abs(math.degrees(a[t-1]['issued'][0]-b[t-1]['issued'][0]))
        def advance(t):
            return abs(a[t-1]['issued'][1]-b[t-1]['issued'][1])
        def write_step(frames):
            return next((v['t'] for v in frames if v['anchor'] and v['anchor']['updated_transition']==v['t']),None)
        t0=x['full']
        rows.append(dict(case=name,first=t0,turn_gap_at_first=delta(t0) if t0 else None,
            advance_gap_at_first=advance(t0) if t0 else None,
            largest_turn_gap=max(map(delta,range(1,65))),largest_advance_gap=max(map(advance,range(1,65))),
            max_separation64=max(map(separation,range(1,65))),distance_at64=separation(64),
            distance_at256=separation(256),first_CT_write=write_step(a),first_CO_write=write_step(b),
            n_early_different_catches=sum(m['caught']!=n['caught'] for m,n in zip(a[:64],b[:64]))))
    write(out,'components.csv',hybrids)
    write(out,'separation.csv',rows)
    assert (out/'components.csv').read_bytes()==(raw/'components'/'components.csv').read_bytes()
    stats={'sets':L,'place_T':sum(bool(r['place_fixed_T_cues']) for r in hybrids),
         'place_O':sum(bool(r['place_fixed_O_cues']) for r in hybrids),
         'cue_T':sum(bool(r['cues_fixed_T_place']) for r in hybrids),
         'cue_O':sum(bool(r['cues_fixed_O_place']) for r in hybrids),
         'place_any':sum(bool(r['place_fixed_T_cues'] or r['place_fixed_O_cues']) for r in hybrids),
         'cue_any':sum(bool(r['cues_fixed_T_place'] or r['cues_fixed_O_place']) for r in hybrids),
         'all_places':sum(r['A_places']==r['B_places']==2 for r in hybrids),
         'all_places_split':sum(r['A_places']==r['B_places']==2 and bool(r['full']) for r in hybrids),
         'over_one_length_in_64':sum(r['max_separation64']>1 for r in rows),
         'over_one_length_at_256':sum(r['distance_at256']>1 for r in rows),
         'early_catch_history_difference':sum(r['n_early_different_catches']>0 for r in rows)}
    (out/'exploratory.json').write_text(json.dumps(stats,indent=2,sort_keys=True)+'\n',encoding='utf8',newline='\n')
    return stats


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--raw',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    print(describe(args.raw,args.out))
