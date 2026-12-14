"""Local follow-up. Reconstruct C only, verify against the original pilot, and fork at a catch."""
import argparse,json,gzip,hashlib,math
from pathlib import Path
from copy import deepcopy
from dataclasses import replace,asdict
from concurrent.futures import ProcessPoolExecutor
import run as r
HERE=Path(__file__).resolve().parent
def canonical(v):return r.e.pilot.encoded(v)
def eq(x,y):return canonical(x)==canonical(y)
def digest(v):return hashlib.sha256(canonical(v)).hexdigest()
def cp_edit(cp,**fields):
    cfg,s,*rest=deepcopy(cp)
    return (cfg,replace(s,controllers=(replace(s.controllers[0],**fields),)),*rest)
def runjob(job):
    i,out,source=job
    c=r.case(i);key=c['case_id']
    cp,pre=r.block(c,r.birth(c,'C'),192)
    start=r.fork(c,cp)
    _,post=r.block(c,deepcopy(start),1024)
    record=dict(pre=pre,post=post)
    if source:
        payload=gzip.decompress((source/'traces'/(key+'.json.gz')).read_bytes())
        assert hashlib.sha256(payload).hexdigest()==json.loads((source/'digests.json').read_bytes())[key]
        original=json.loads(payload)
        for name,x in record.items():
            assert eq(x['frames'],original[name]['C']['frames'])
            assert x['signature']==original[name]['C']['signature']
    if (HERE/'references.json').is_file():
        assert digest(record)==json.loads((HERE/'references.json').read_bytes())[key]
    first=next(x['t'] for x in post['frames'] if x['caught'])
    at,part=r.block(c,deepcopy(start),first)
    assert eq(part['frames'],post['frames'][:first-192])
    state=at[1].controllers[0]
    assert state.anchor.updated_transition==first and not state.return_state.active
    _,keep=r.block(c,deepcopy(at),first+88)
    _,drop=r.block(c,cp_edit(at,anchor=None),first+88)
    wanted=deepcopy(keep['initial']);wanted['state']['controllers'][0]['anchor']=None
    assert drop['initial']==wanted
    assert eq(keep['frames'],post['frames'][first-192:first-192+88])
    assert min(len(keep['frames']),len(drop['frames']))>=64
    result=dict(case=key,original=record,first=first,keep=keep,drop=drop)
    if i==4:
        assert first==314
        before,_=r.block(c,deepcopy(start),255)
        prev=before[1].controllers[0]
        assert prev.return_state.remaining==1 and prev.anchor.updated_transition==192
        _,control=r.block(c,deepcopy(before),344)
        assert eq(control['frames'],post['frames'][63:152])
        alt=cp_edit(before,return_state=replace(prev.return_state,remaining=65))
        _,ext=r.block(c,alt,344)
        exp=deepcopy(control['initial']);exp['state']['controllers'][0]['return_state']['remaining']=65
        assert exp==ext['initial'] and eq(ext['frames'][0]['pose'],control['frames'][0]['pose'])
        result['extended']=ext
    raw=canonical(result)
    (out/(key+'.json.gz')).write_bytes(gzip.compress(raw,5,mtime=0))
    return key,hashlib.sha256(raw).hexdigest(),digest(record)
def main():
    assert __debug__
    p=argparse.ArgumentParser();p.add_argument('--out',required=True,type=Path);p.add_argument('--source',type=Path)
    p.add_argument('--workers',type=int,default=4);a=p.parse_args()
    r.e.prev.previous.inputs()
    root=a.out/'traces';root.mkdir(parents=True,exist_ok=False)
    hashes={};refs={}
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        for case,sha,ref in pool.map(runjob,[(i,root,a.source) for i in range(64)]):
            hashes[case]=sha;refs[case]=ref
            print(case,sha[:12],flush=True)
    for k,v in [('digests',hashes),('references',refs)]:
        (a.out/(k+'.json')).write_text(json.dumps(v,indent=2,sort_keys=True)+'\n',encoding='utf-8')
if __name__=='__main__':main()
