"""Inspect raw paired outcomes and rerun eight worlds in an isolated folder."""
from .simulate import pilot, FREEZE, HERE, life
import csv, json, gzip, statistics, tempfile, hashlib, argparse
from pathlib import Path
from collections import defaultdict

def check(out,rerun):
    digest=json.loads((out/'digests.json').read_bytes())
    raw={}
    for k,h in digest.items():
        payload=gzip.decompress((out/'traces'/(k+'.json.gz')).read_bytes())
        assert hashlib.sha256(payload).hexdigest()==h
        d=json.loads(payload)
        e=[(i,p['winner']+1) for i,f in enumerate(d['frames']) for p in f.get('claims',[])]
        first={w for t,w in e if t==e[0][0]}
        alive={i+1 for i,b in enumerate(d['frames'][-1]['bodies']) if b[4]}
        raw[k]=(first,alive)
    checked=0
    for r in csv.DictReader((out/'summary.csv').open(encoding='utf8')):
        metrics=defaultdict(int)
        for k,(first,surv) in raw.items():
            case,a,s,t=k.split('-')
            if int(t)==0 or a!=r['arm'] or s!=r['schedule'] or r['case'] not in ('all',case): continue
            i=int(t)
            fc,sc=raw[k[:-1]+'0']
            metrics['first']+=i in first
            metrics['first_control']+=i in fc
            metrics['survived']+=i in surv
            metrics['survived_control']+=i in sc
            metrics['gains']+=i in surv-sc
            metrics['losses']+=i in sc-surv
            metrics['target_first_survived']+=i in surv&first
            metrics['survivor_set_changed']+=surv!=sc
        for name,value in metrics.items():assert value==int(r[name]),(r,name,value)
        checked+=1
    assert checked==20
    print('Recomputed eight endpoints in all 20 summary rows from the 96 raw worlds.')
    if rerun:
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            (folder/'traces').mkdir()
            for i,k in enumerate(['000-B-F-0','001-C-R-1','001-C-R-2','002-B-R-4','002-C-F-5','003-C-F-5','003-B-F-2','000-C-R-3']):
                c,a,s,t=k.split('-')
                label,h=life((folder,FREEZE['cases']['pilot'][int(c)],a,s,int(t)))
                assert label==k and h==digest[k], ('Trace hash differs. Check platform and floating-point differences.',k)
                print('Reproduced',k,flush=True)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,default=HERE/'results')
    parser.add_argument('--repeat',action='store_true')
    args=parser.parse_args()
    check(args.out,args.repeat)
