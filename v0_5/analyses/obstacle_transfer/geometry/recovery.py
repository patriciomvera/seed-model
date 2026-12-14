"""Post hoc test of a pending recovery bout at removal in the T to H order."""
from run import *
from analyze import write_csv,first_diff
def trial(i):
    c=case(i);uid=c['case_id']
    mid,_=block(c,birth(c,'T'),96)
    cp,z=block(c,geometry(c,mid,'H'),192)
    start=fork(c,cp)
    cfg,s,*rest=start
    own=s.controllers[0];re=own.recovery
    assert re.remaining>0 and all(v['limited'] for v in z['frames'][-5:])
    assert all(1.5<val<8.5 for v in z['frames'][-5:] for val in v['pose'][:2])
    changes={'TH':own,'R':replace(own,recovery=replace(re,remaining=0)),
             'E':replace(own,anchor=None,memory=replace(model_memory(rest[0]),completed_transitions=192))}
    arms={}
    for k,ctrl in changes.items():
        _,arms[k]=block(c,deepcopy((cfg,replace(s,controllers=(ctrl,)),*rest)),1024)
    return uid,json.loads(e.pilot.encoded(arms))
def model_memory(controller):return controller.new_memory_state()
def main(root,out,workers):
    assert __debug__
    out.mkdir(exist_ok=False)
    digests=json.loads((root/'digests.json').read_bytes())
    refs={}
    for k,h in digests.items():
        raw=gzip.decompress((root/'traces'/(k+'.json.gz')).read_bytes())
        assert hashlib.sha256(raw).hexdigest()==h
        r=json.loads(raw)
        if 'TH' in r['post'] and r['post']['TH']['frames'][0]['mode']=='recovery':
            refs[k]=r['post']['TH']
    assert len(refs)==11
    rows=[];checks={}
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for uid,arms in pool.map(trial,[int(k[1:]) for k in refs]):
            ref=refs[uid]
            assert arms['TH']==ref
            bef=ref['initial']['state']['controllers'][0]
            for k,a in arms.items():
                f=a['frames']
                expected=deepcopy(ref['initial'])
                temp=expected['state']['controllers'][0]
                if k=='R':temp['recovery']['remaining']=0
                if k=='E':
                    temp['anchor']=None
                    temp['memory'].update(entries=[],trace=[],update_count=0,query_count=0)
                assert expected==a['initial']
                assert f[0]['mode']==('recovery' if k!='R' else f[0]['mode'])
                if k=='R':assert f[0]['mode']!='recovery'
                if k=='E':assert f[0]['issued']==ref['frames'][0]['issued']
                rows.append(dict(case=uid,arm=k,pending=bef['recovery']['remaining'],has_memory=int(bool(bef['anchor'] or bef['memory']['entries'] or bef['memory']['trace'])),mode=f[0]['mode'],turn=round(math.degrees(f[0]['issued'][0]),6),
                    advance=f[0]['issued'][1],command=first_diff(f,ref['frames'],'issued',832),
                    pose=first_diff(f,ref['frames'],'pose',832),next_mode=f[1]['mode'],
                    catches=sum(bool(v['caught']) for v in f),alive=int(a['alive']),last=f[-1]['t']))
            del arms['TH']
            payload=e.pilot.encoded(arms)
            checks[uid]=hashlib.sha256(payload).hexdigest()
            (out/(uid+'.json.gz')).write_bytes(gzip.compress(payload,compresslevel=5,mtime=0))
    write_csv(out/'recovery.csv',rows)
    (out/'digests.json').write_text(json.dumps(checks,indent=2)+'\n')
    print('Rechecked',len(refs),'histories. Changed command at 193',sum(x['command']==193 for x in rows if x['arm']=='R'))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--workers',type=int,default=4);a=p.parse_args();main(a.data,a.out,a.workers)
