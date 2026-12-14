"""Compute site-specific contrasts without access to the simulator."""
from pathlib import Path
from collections import Counter
from copy import deepcopy
import gzip,json,hashlib,csv,argparse
import numpy as np
HERE=Path(__file__).resolve().parent
def records(root):
    d=json.loads((root/'digests.json').read_bytes())
    assert set(d)=={f'G{i:02d}' for i in range(64)}
    for n,h in json.loads((root/'design.json').read_bytes())['digest'].items():
        assert hashlib.sha256((HERE/n).read_bytes()).hexdigest()==h
    for k,h in sorted(d.items()):
        raw=gzip.decompress((root/'traces'/(k+'.json.gz')).read_bytes())
        assert hashlib.sha256(raw).hexdigest()==h
        r=json.loads(raw)
        assert k==r['case']['case_id']
        yield r
def inside(center,f):
    return abs(center[0]-f[0])<.35 and abs(center[1]-f[1])<.35
def entries(center,start,frames):
    hits=[inside(center,start)]+[inside(center,x['pose']) for x in frames]
    return [193+i for i,(a,z) in enumerate(zip(hits,hits[1:])) if z and not a]
def first_diff(x,y,key,limit=64):
    return next((f['t'] for f,g in zip(x[:limit],y[:limit]) if f[key]!=g[key]),None)
def write_csv(path,rows):
    with path.open('w',newline='',encoding='utf-8') as out:
        w=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
def count(f):return sum(x['caught'] is not None for x in f)
def contrast(rows):
    if not rows:return {}
    v=np.array([q['difference'] for q in rows])
    ix=np.random.default_rng(319264).integers(0,len(rows),size=(10000,len(rows)))
    lo,hi=np.percentile(v[ix].mean(axis=1),[2.5,97.5])
    result={'n':len(v),'occupied':sum(x['tt']+x['hh'] for x in rows),'alternate':sum(x['th']+x['ht'] for x in rows),
        'mean':float(v.mean()),'interval':[float(lo),float(hi)],
        'fewer':int((v<0).sum()),'tie':int((v==0).sum()),'more':int((v>0).sum())}
    for f in ['command','pose','ever_pose','same_sites_different_path','same_sites','tt','th','ht','hh','T_vs_C','H_vs_C','inside']:
        result[f]=sum(bool(x[f]) for x in rows)
    return result
def analyze(root):
    report={};arms=[];comparisons=[];cases=[];total=unique=0
    for r in records(root):
        meta=r['case'];case=meta['case_id'];centers=meta['sites'];pre=r['pre'];post=r['post']
        assert pre['T']['initial']==pre['H']['initial']==pre['C']['initial']
        assert set(r['omitted'])=={'TH','HT'}-set(pre)
        cases.append(dict(case=case,food=meta['food_hue'],row='upper' if centers['H'][1]>5 else 'lower',
           TH=int('TH' in pre),HT=int('HT' in pre)))
        for k,seg in pre.items():
            if len(k)==2:assert seg['frames'][:96]==pre[k[0]]['frames'][:96]
            assert len(seg['frames'])==192 and seg['frames'][-1]['energy']>0
            total+=192;unique+=192 if len(k)==1 else 96
            for f in seg['frames']:
                a=k[0] if f['t']<=96 else k[-1]
                if a=='C':assert f['seen']==0 and not f['limited']
                else:assert all(not inside(p,f['pose']) for p in [centers[a],*meta['side']])
        assert set(post)==set(pre)|{'MT','MH','PT','PH','AT','AH'}
        start={};slots={}
        for k,seg in post.items():
            first=seg['initial'];state=first['state'];ctrl=state['controllers'][0]
            start[k]=[state['poses'][0][n] for n in ('x','y','heading')]
            orig='C' if k not in pre else k
            before=pre[orig]['frames']
            assert start[k]==before[-1]['pose'] and ctrl['energy']==before[-1]['energy']
            if k not in pre:
                wanted=deepcopy(post['C']['initial'])
                for field in {'M':['anchor','memory'],'A':['memory'],'P':['anchor']}[k[0]]:
                    wanted['state']['controllers'][0][field]=post[k[1]]['initial']['state']['controllers'][0][field]
                assert first==wanted
            f=seg['frames'];w=f[:64]
            assert len(w)==64 and f[0]['prey']==post['C']['frames'][0]['prey']
            assert all(x['t']==t and not x['seen'] and not x['limited'] for t,x in enumerate(f,193))
            end=256 if k[0] in 'AP' else 1024
            assert seg['alive']==(f[-1]['energy']>0) and (not seg['alive'] or f[-1]['t']==end)
            total+=len(f);unique+=len(f)
            row=dict(case=case,arm=k,pre_catches=count(before),saw=sum(int(x['seen']>0) for x in before),
                limited=sum(x['limited'] for x in before),reserve192=ctrl['energy'],place=int(ctrl['anchor'] is not None),
                cue=int(bool(ctrl['memory']['entries'])),catches64=count(w),alive256=int(w[-1]['energy']>0),
                first_catch=next((x['t'] for x in f if x['caught']),None),last=f[-1]['t'],planned_end=end,catches_open=count(f),
                alive_end=int(seg['alive']),reserve_end=f[-1]['energy'])
            for site,p in centers.items():
                ent=entries(p,start[k],w)
                row['start_'+site]=int(inside(p,start[k]))
                row['hit_'+site]=int(bool(ent))
                row['first_'+site]=ent[0] if ent else None
            slots[k]=row;arms.append(row)
        for name,x,y in [('memory','MT','MH'),('release','T','H'),('place','PT','PH'),('cue','AT','AH'),('order','HT','TH')]:
            if x not in slots or y not in slots:continue
            a,d=slots[x],slots[y]
            t,h=post[x]['frames'],post[y]['frames']
            tt,th,ht,hh=a['hit_T'],a['hit_H'],d['hit_T'],d['hit_H']
            p=first_diff(t,h,'pose')
            same=tt==ht and th==hh
            comparisons.append(dict(case=case,comparison=name,T_arm=x,H_arm=y,tt=tt,th=th,ht=ht,hh=hh,
                difference=(tt+hh-th-ht)/2,inside=int(any(v['start_'+site] for v in [a,d] for site in centers)),
                command=first_diff(t,h,'issued'),pose=p,ever_pose=first_diff(t,h,'pose',832),
                same_sites=int(same),same_sites_different_path=int(same and bool(p)),
                T_vs_C=first_diff(t,post['C']['frames'],'pose'),H_vs_C=first_diff(h,post['C']['frames'],'pose')))
    report.update(frames_including_shared_prefixes=total,simulated_steps=unique,
        orders={k:sum(x[k] for x in cases) for k in ['TH','HT']},arms={},contrasts={},outside={})
    for k in sorted({r['arm'] for r in arms}):
        sub=[r for r in arms if r['arm']==k]
        report['arms'][k]=dict(n=len(sub),**{f:sum(v[f] for v in sub) for f in ('pre_catches','saw','limited','place','cue','catches64','alive256','catches_open','alive_end','start_T','hit_T','start_H','hit_H')})
    for k in ('memory','release','order','place','cue'):
        sub=[r for r in comparisons if r['comparison']==k]
        report['contrasts'][k]=contrast(sub)
        report['outside'][k]=contrast([r for r in sub if not r['inside']])
    write_csv(root/'sets.csv',cases)
    write_csv(root/'outcomes.csv',arms)
    write_csv(root/'sites.csv',comparisons)
    (root/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
    print('Verified simulated transitions',unique)
    for k,z in report['contrasts'].items():print(k,z)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True)
    analyze(p.parse_args().data)
