"""Fixed prospective analysis for completed EXP-007 checkpoints."""
import gzip,json
from collections import defaultdict
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ARMS=('relative_short','relative_delayed','relative_frozen');CONDS=('static_small','moving_slow');W={'full':(1,1024),'w1':(1,256),'w2':(257,512),'w3':(513,768),'w4':(769,1024)}
def reserve(r,w='full'):a,b=W[w];return sum(x['energy_after']for x in r['trace']if a<=x['step']<=b)/(b-a+1)
def boot(vals,refl,seed):
 v=np.asarray(vals);f=np.asarray(refl);g=np.random.default_rng(seed);s=(v[~f],v[f]);d=np.mean(np.stack([x[g.integers(0,len(x),(10000,len(x)))].mean(1)for x in s]),0);return {'estimate':float(v.mean()),'descriptive_95':[float(x)for x in np.quantile(d,[.025,.975],method='linear')],'positive':int((v>0).sum()),'tied':int((v==0).sum()),'negative':int((v<0).sum()),'bootstrap_seed':seed}
def main():
 with gzip.open(HERE/'results'/'evaluation.json.gz','rt')as f:p=json.load(f)
 d=defaultdict(dict)
 for r in p['records']:d[r['case_id']][(r['condition'],r['arm'])]=r
 if len(d)!=64 or any(len(x)!=6 for x in d.values()):raise RuntimeError('incomplete coverage')
 b=[{'reflection':next(iter(x.values()))['reflection'],'cells':x}for _,x in sorted(d.items())];out={'coverage':384,'primary':{},'secondary':{},'outcomes':{}}
 def con(l,r,c,w,seed):return boot([reserve(x['cells'][(c,l)],w)-reserve(x['cells'][(c,r)],w)for x in b],[x['reflection']for x in b],seed)
 out['primary']=con('relative_delayed','relative_short','moving_slow','full',202610030701)
 for c in CONDS:
  for l,r in (('relative_delayed','relative_frozen'),('relative_delayed','relative_short')):
   for w in W:out['secondary'][f'{l}-{r}|{c}|{w}']=con(l,r,c,w,202610030701+len(out['secondary'])+1)
 for c in CONDS:
  for a in ARMS:
   rs=[x['cells'][(c,a)]for x in b];caps=[[z['step']for z in r['trace']if z['captures']]for r in rs];out['outcomes'][f'{c}|{a}']={'reserve':float(np.mean([reserve(r)for r in rs])),'survivors':sum(not r['terminal']and r['T']==1024 for r in rs),'captures':sum(map(len,caps)),'no_capture':sum(not x for x in caps),'mean_first_capture':None if not any(caps)else float(np.mean([x[0]for x in caps if x])),'mean_pending_censored':float(np.mean([r['censored_pending_count']for r in rs]))}
 out.update({k:p[k]for k in ('input_identity','config_hash','manifest_hash','environment','executable_commit')});(HERE/'results'/'analysis.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8',newline='\n');print(json.dumps(out['primary'],indent=2))
if __name__=='__main__':main()
