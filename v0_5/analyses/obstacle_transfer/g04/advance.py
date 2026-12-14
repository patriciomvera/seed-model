"""Post hoc control of forward commands until the next capture or 64 steps."""
from probe import *
from v0_4.reference.energy import effective_action
from v0_4.reference.policy import MIN_FORWARD
from measure import tab,start
import numpy as np

def compare_speed(c,cp,first,branch):
    base=r.b.w.choose_action
    changed=[]
    done=False
    def choose(state,rays,controller,rng):
        nonlocal done
        z=base(state,rays,controller,rng)
        if state.anchor is not None and state.anchor.updated_transition>first:
            done=True
        if done or state.completed>=first+64:
            return z
        if branch=='keep_fallback' and z.used_return:
            assert z.decision.mode=='return' and z.issued[1]==MIN_FORWARD
            assert z.associative.decision.mode in ('explore','persist')
            advance=z.associative.decision.forward
        elif branch=='drop_short' and z.decision.mode in ('explore','persist'):
            assert z.authority=='proposal'
            advance=MIN_FORWARD
        else:return z
        if advance==z.issued[1]:return z
        changed.append(state.completed+1)
        issued=(z.issued[0],advance)
        return replace(z,decision=replace(z.decision,forward=advance),issued=issued,effective=effective_action(issued,state.energy))
    r.b.w.choose_action=choose
    try:
        _,z=r.block(c,deepcopy(cp),first+88)
    finally:
        r.b.w.choose_action=base
    assert len(z['frames'])>=64
    for f in z['frames']:
        if f['caught']:
            assert not changed or max(changed)<=f['t']
            break
    return z,changed

def one(job):
    i,folder,out=job;c=r.case(i);key=c['case_id']
    raw=gzip.decompress((folder/'traces'/(key+'.json.gz')).read_bytes())
    assert hashlib.sha256(raw).hexdigest()==json.loads((folder/'digests.json').read_bytes())[key]
    prior=json.loads(raw);first=prior['first']
    a,_=r.block(c,r.birth(c,'C'),192)
    cp,_=r.block(c,r.fork(c,a),first)
    rows=[];arms={}
    for branch in ['keep','keep_fallback','drop_short','drop']:
        z,edits=compare_speed(c,cp if branch.startswith('keep') else cp_edit(cp,anchor=None),first,branch)
        if branch in prior:
            assert not edits and eq(z,prior[branch])
        else:
            arms[branch]=z
            ref=prior[branch.split('_')[0]]
            assert eq(z['initial'],ref['initial'])
            ix=(edits[0]-first-1) if edits else 88
            assert eq(z['frames'][:ix],ref['frames'][:ix])
        f=z['frames'];m=next((j for j,v in enumerate(f,1) if v['caught']),None)
        positions=np.array([x['pose'][:2] for x in [start(z)]+f])
        dist=np.linalg.norm(np.diff(positions,axis=0),axis=1)
        rows.append(dict(case=key,branch=branch,changed=len(edits),delay88=m,ate64=int(bool(m and m<=64)),wait64=min(m or 64,64),
             source=f[m-1]['caught'] if m else None,prey_y=f[m-1]['prey'][int(f[m-1]['caught'][-1])][1] if m else None,
             path_to_catch=float(dist[:m].sum()) if m else None,span_to_catch=float(np.ptp(positions[:m+1,0])) if m else None,
             distance64=float(dist[:64].sum()),span64=float(np.ptp(positions[:65,0]))))
    payload=canonical(arms)
    (out/(key+'.json.gz')).write_bytes(gzip.compress(payload,5,mtime=0))
    return key,hashlib.sha256(payload).hexdigest(),rows

def main():
    assert __debug__
    p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--workers',type=int,default=4);a=p.parse_args()
    a.out.mkdir(exist_ok=False)
    rows=[];digests={}
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        for k,h,z in pool.map(one,[(i,a.data,a.out) for i in range(64)]):
            rows.extend(z);digests[k]=h
    tab(a.out/'advance.csv',rows)
    (a.out/'digests.json').write_text(json.dumps(digests,indent=2,sort_keys=True)+'\n')
    for key in ('keep','keep_fallback','drop_short','drop'):
        sub=[x for x in rows if x['branch']==key]
        print(key,'changed, fed, wait, path, span',sum(bool(x['changed']) for x in sub),sum(x['ate64'] for x in sub),
            [round(float(np.mean([x[n] for x in sub])),3) for n in ('wait64','distance64','span64')])
if __name__=='__main__':main()
