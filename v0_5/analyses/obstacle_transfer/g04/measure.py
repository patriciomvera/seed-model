"""Metrics from the archived unrounded time series."""
import csv,json,gzip,hashlib,math,argparse
from pathlib import Path
import numpy as np
def read(root):
    d=json.loads((root/'digests.json').read_bytes())
    assert set(d)=={f'G{i:02}' for i in range(64)}
    for k,h in d.items():
        raw=gzip.decompress((root/'traces'/(k+'.json.gz')).read_bytes())
        assert hashlib.sha256(raw).hexdigest()==h
        r=json.loads(raw);assert r['case']==k
        yield r
def start(seg):
    s=seg['initial']['state'];a=s['controllers'][0]
    return dict(pose=[s['poses'][0][k] for k in ('x','y','heading')],energy=a['energy'],t=s['completed'],
            caught=None,prey=seg['frames'][0]['prey'],mode='start',place=a['anchor']['updated_transition'] if a['anchor'] else None)
def original(r):
    seg=r['original']['pre'];return [start(seg)]+seg['frames']+r['original']['post']['frames']
def metrics(r,group,frames):
    poses=np.array([x['pose'] for x in frames]);pos=poses[:,:2];xx=pos[:,0]
    f=frames[1:];n=len(f)
    d=np.linalg.norm(np.diff(pos,axis=0),axis=1)
    assert all(x['t']==frames[0]['t']+j for j,x in enumerate(frames))
    catches=[j for j,x in enumerate(f,1) if x['caught']]
    pairs=np.tri(n+1,k=-16,dtype=bool)
    near=np.sum((pos[:,None,:]-pos[None,:,:])**2,axis=2)<=.25
    aligned=np.cos(poses[:,None,2]-poses[None,:,2])>=math.cos(math.pi/4)
    rec=(near & aligned & pairs).any(axis=1)[16:]
    return dict(case=r['case'],window=group,start=f[0]['t'],end=f[-1]['t'],moves=n,span=float(np.ptp(xx)),distance=float(d.sum()),
        offset=float(np.mean(abs(xx[1:]-5))),recurrence=float(rec.mean()) if len(rec) else None,returns=sum(x['mode']=='return' for x in f),
        explore=sum(x['mode']=='explore' for x in f),cells=len(set(map(tuple,np.floor(pos).astype(int)))),
        catches=len(catches),ate=int(bool(catches)),delay=catches[0] if catches else None,
        capped_wait=catches[0] if catches else n,reserve=f[-1]['energy'])
def tab(path,rows):
    with path.open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
def compare(pairs):
    n=len(pairs)
    ix=np.random.default_rng(40464).integers(n,size=(10000,n))
    result={'n':n}
    for key in ['span','distance','offset','recurrence','catches','ate','capped_wait','returns','explore','cells','reserve']:
        x,y=np.array([[i[key],j[key]] for i,j in pairs]).T
        z=x-y
        result[key]=dict(left=float(x.mean()),right=float(y.mean()),diff=float(z.mean()),interval=np.percentile(z[ix].mean(axis=1),[2.5,97.5]).tolist(),
            smaller=int((z<0).sum()),larger=int((z>0).sum()),tie=int((z==0).sum()))
    return result
def analyze(root):
    summaries=[];byid={};changes=[]
    for r in read(root):
        path=original(r);n=len(path)-1;k=r['case'];w={}
        windows={'birth':path[:89],'refresh':path[192:281]}
        if n==1024 and path[-1]['energy']>0:windows['end']=path[936:]
        for branch in ['keep','drop']:
            z=r[branch];v=[start(z)]+z['frames']
            windows[branch+'64']=v[:65]
            if len(v)==89:windows[branch+'88']=v
        if k=='G04':
            for a,b in [(226,314),(256,314),(256,344),(192,314),(314,436),(902,1024)]:
                windows[str(a+1)+'-'+str(b)]=path[a:b+1]
            windows['extended58']=r['extended']['frames'][:59]
            windows['extended88']=r['extended']['frames']
        for key,f in windows.items():
            row=metrics(r,key,f);w[key]=row;summaries.append(row)
        byid[k]=w
        x,y=r['keep']['frames'],r['drop']['frames']
        changes.append(dict(case=k,first=r['first'],first_pose=next((i['t'] for i,j in zip(x,y) if i['pose']!=j['pose']),None),
          shorter_wait_keep=w['keep64']['capped_wait']<w['drop64']['capped_wait'],narrower_keep=w['keep64']['span']<w['drop64']['span']))
    contrasts={}
    for a,b in [('keep64','drop64'),('keep88','drop88'),('end','birth'),('end','refresh'),('refresh','birth')]:
        contrasts[a+'-'+b]=compare([(w[a],w[b]) for w in byid.values() if a in w and b in w])
    tab(root/'windows.csv',summaries);tab(root/'splits.csv',changes)
    (root/'summary.json').write_text(json.dumps(contrasts,indent=2)+'\n',encoding='utf-8')
    for key,q in contrasts.items():
        print(key,q['n'])
        for m in ['span','distance','offset','recurrence','ate','catches','capped_wait']:
            d=q[m];print(m,*[round(d[z],3) for z in ('left','right','diff')],[round(y,3) for y in d['interval']],d['smaller'],d['larger'])
    print('Different paths',sum(bool(q['first_pose']) for q in changes))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--data',required=True,type=Path)
    analyze(a.parse_args().data)
