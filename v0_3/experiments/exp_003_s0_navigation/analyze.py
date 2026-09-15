"""Frozen EXP-003 paired analysis; synthetic mode exercises arithmetic before evaluation."""
from __future__ import annotations
import argparse,gzip,json
from collections import defaultdict
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent; ARMS=('legacy_rom','recovery_rom','recovery_local','recovery_local_spatial'); CONTRASTS=(('spatial_minus_local','recovery_local_spatial','recovery_local'),('recovery_minus_legacy','recovery_rom','legacy_rom'),('local_minus_recovery','recovery_local','recovery_rom'),('spatial_minus_recovery','recovery_local_spatial','recovery_rom'))
def restricted_energy(trace,horizon=512): return sum(x['energy'] for x in trace)/horizon
def paired(records,seed):
    grouped=defaultdict(dict)
    for r in records: grouped[r['case_id']][r['arm']]=r
    if len(grouped)!=64 or any(set(x)!=set(ARMS) for x in grouped.values()): raise RuntimeError('incomplete four-arm case coverage')
    pairs=[{'case_id':k,'reflection':v[ARMS[0]]['reflection'],**v} for k,v in sorted(grouped.items())]
    if sum(p['reflection'] for p in pairs)!=32: raise RuntimeError('unbalanced reflection strata')
    gen=np.random.default_rng(seed); output={}
    for name,left,right in CONTRASTS:
        values=np.array([p[left]['R']-p[right]['R'] for p in pairs]); strata=[np.array([p[left]['R']-p[right]['R'] for p in pairs if p['reflection']==flag]) for flag in (False,True)]; samples=np.array([np.mean([gen.choice(s,len(s),replace=True).mean() for s in strata]) for _ in range(10000)])
        output[name]={'mean':float(values.mean()),'median':float(np.median(values)),'positive':int((values>0).sum()),'zero':int((values==0).sum()),'negative':int((values<0).sum()),'bootstrap_95':[float(x) for x in np.quantile(samples,[.025,.975],method='linear')]}
    return pairs,output
def synthetic_check():
    assert restricted_energy([{'energy':.5},{'energy':.0}],4)==.125
    records=[]
    for i in range(64):
        for n,arm in enumerate(ARMS): records.append({'case_id':f'{i:03d}','arm':arm,'reflection':bool(i%2),'R':i/1000+n/10000})
    pairs,contrasts=paired(records,202609150301); assert len(pairs)==64 and contrasts['spatial_minus_local']['positive']==64; print('synthetic analysis verified')
def figures(records,pairs):
    out=HERE/'results'; w,h,m=1000,500,50; values=[p['recovery_local_spatial']['R']-p['recovery_local']['R'] for p in pairs]
    dots=''.join(f'<circle cx="{m+i/(len(values)-1)*(w-2*m):.1f}" cy="{h/2-v*800:.1f}" r="3" fill="#1b9e77"/>' for i,v in enumerate(values))
    (out/'paired_reserve.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}"><rect width="100%" height="100%" fill="white"/><line x1="{m}" y1="{h/2}" x2="{w-m}" y2="{h/2}" stroke="black"/><text x="50" y="25">EXP-003 spatial minus local reserve: all cases</text>{dots}</svg>\n',encoding='utf-8')
    lines=[]
    for arm,color in zip(ARMS,('#555','#377eb8','#1b9e77','#d95f02')):
        group=[r for r in records if r['arm']==arm]; means=[np.mean([r['trace'][t]['energy'] if t<len(r['trace']) else 0 for r in group]) for t in range(512)]; points=' '.join(f'{m+t/511*(w-2*m):.1f},{h-m-x*(h-2*m):.1f}' for t,x in enumerate(means)); lines.append(f'<polyline fill="none" stroke="{color}" points="{points}"/>')
    (out/'mean_energy.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}"><rect width="100%" height="100%" fill="white"/><text x="50" y="25">EXP-003 mean energy: legacy, recovery, local, spatial</text>{"".join(lines)}</svg>\n',encoding='utf-8')
def main():
    p=argparse.ArgumentParser(); p.add_argument('--synthetic-check',action='store_true'); a=p.parse_args()
    if a.synthetic_check: synthetic_check(); return
    with gzip.open(HERE/'results'/'evaluation.json.gz','rt',encoding='utf-8') as h: payload=json.load(h)
    pairs,contrasts=paired(payload['records'],202609150301); out={'manifest_hash':payload['manifest_hash'],'config_hash':payload['config_hash'],'completed_cases':len(pairs),'completed_lifetimes':len(payload['records']),'quantile_method':'numpy linear','contrasts':contrasts}; (HERE/'results'/'analysis.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8'); figures(payload['records'],pairs); print(json.dumps(out,indent=2))
if __name__=='__main__': main()
