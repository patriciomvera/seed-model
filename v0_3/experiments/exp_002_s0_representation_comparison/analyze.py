"""Paired, stratified descriptive analysis for frozen EXP-002 records."""
from __future__ import annotations
import gzip,json
from collections import defaultdict
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
ARMS=('memory_disabled','scene_memory','local_memory')
def load():
 with gzip.open(HERE/'results'/'evaluation.json.gz','rt',encoding='utf-8') as h:return json.load(h)
def bootstrap(pairs, left, right, seed):
 rng=np.random.default_rng(seed); strata=[[p[left]['R']-p[right]['R'] for p in pairs if p['reflection']==r] for r in (False,True)]
 samples=np.array([np.mean(np.concatenate([rng.choice(x,len(x),replace=True) for x in strata])) for _ in range(10000)])
 return float(np.mean([p[left]['R']-p[right]['R'] for p in pairs])),[float(x) for x in np.quantile(samples,[.025,.975],method='linear')]
def svg_pairs(pairs,path):
 w,h,m=1000,500,50; vals=[p['local_memory']['R']-p['scene_memory']['R'] for p in pairs]; pts=[]
 for i,v in enumerate(vals): pts.append(f'<circle cx="{m+i/(len(vals)-1)*(w-2*m):.1f}" cy="{h/2-v*800:.1f}" r="3" fill="{ "#1b9e77" if v>=0 else "#d95f02"}"/>')
 path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}"><rect width="100%" height="100%" fill="white"/><line x1="{m}" y1="{h/2}" x2="{w-m}" y2="{h/2}" stroke="black"/><text x="50" y="25">EXP-002 local minus scene restricted reserve by case</text>{"".join(pts)}</svg>\n')
def svg_energy(records,path):
 w,h,m=1000,500,50; out=[]
 for arm,color in zip(ARMS,('#555','#377eb8','#1b9e77')):
  group=[r for r in records if r['arm']==arm]; means=[np.mean([r['trace'][t]['energy'] if t<len(r['trace']) else 0 for r in group]) for t in range(512)]; points=' '.join(f'{m+t/511*(w-2*m):.1f},{h-m-x*(h-2*m):.1f}' for t,x in enumerate(means)); out.append(f'<polyline fill="none" stroke="{color}" points="{points}"/>')
 path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}"><rect width="100%" height="100%" fill="white"/><text x="50" y="25">EXP-002 mean energy (disabled gray, scene blue, local green)</text>{"".join(out)}</svg>\n')
def main():
 payload=load(); records=payload['records']; grouped=defaultdict(dict)
 for r in records:grouped[r['case_id']][r['arm']]=r
 if len(grouped)!=64 or any(set(x)!=set(ARMS) for x in grouped.values()):raise RuntimeError('incomplete case/arm coverage')
 pairs=[{'case_id':k,'reflection':v['scene_memory']['reflection'],**v} for k,v in sorted(grouped.items())]
 contrasts={};
 for name,left,right in [('local_minus_scene','local_memory','scene_memory'),('scene_minus_disabled','scene_memory','memory_disabled'),('local_minus_disabled','local_memory','memory_disabled')]:contrasts[name]={'mean', 'bootstrap_95'} if False else dict(zip(('mean','bootstrap_95'),bootstrap(pairs,left,right,202609150201)))
 bodily={a:{'mean_R':float(np.mean([p[a]['R'] for p in pairs])),'mean_T':float(np.mean([p[a]['T'] for p in pairs])),'horizon_survivors':sum(p[a]['horizon_survivor'] for p in pairs),'terminals':sum(p[a]['terminal'] for p in pairs),'never_fed':sum(p[a]['first_feed'] is None for p in pairs)} for a in ARMS}
 memory={a:{k:sum(p[a]['metrics'][k] for p in pairs) for k in pairs[0][a]['metrics']} for a in ARMS}
 result={'manifest_hash':payload['manifest_hash'],'config_hash':payload['config_hash'],'completed_cases':len(pairs),'completed_lifetimes':len(records),'quantile_method':'numpy linear','contrasts':contrasts,'bodily':bodily,'memory':memory,'pairs':[{'case_id':p['case_id'],'reflection':p['reflection'],'R':{a:p[a]['R'] for a in ARMS}} for p in pairs]}
 out=HERE/'results';(out/'analysis.json').write_text(json.dumps(result,indent=2)+'\n');svg_pairs(pairs,out/'paired_reserve.svg');svg_energy(records,out/'mean_energy.svg');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
