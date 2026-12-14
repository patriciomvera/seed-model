"""Post hoc open-water control. Never load a donor in the simulation."""
from run import *
from analyze import records, write_csv, first_diff
def trial(i):
    c=case(i)
    start,before=block(c,birth(c,'C'),192)
    cfg,s,model,rng,alloc,look,dev,idx=fork(c,start)
    own=s.controllers[0]
    empty=replace(model.new_memory_state(),completed_transitions=192)
    clean=replace(own,anchor=None,memory=empty)
    s=replace(s,controllers=(clean,))
    start=(cfg,s,model,rng,alloc,look,dev,idx)
    _,trial=block(c,start,256)
    return json.loads(e.pilot.encoded(dict(segment=trial,original=before['signature'])))
def main(root,output,workers):
    assert __debug__
    output.mkdir(exist_ok=False)
    rows=[];digests={}
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for orig,x in zip(records(root),pool.map(trial,range(64)),strict=True):
            k=orig['case']['case_id']
            ref=orig['post']
            assert x['original']==orig['pre']['C']['signature']
            run=x['segment']
            exp=deepcopy(ref['C']['initial'])
            ct=exp['state']['controllers'][0];ct['anchor']=None
            ct['memory'].update(entries=[],trace=[],update_count=0,query_count=0)
            assert exp==run['initial']
            payload=e.pilot.encoded(run)
            digests[k]=hashlib.sha256(payload).hexdigest()
            (output/(k+'.json.gz')).write_bytes(gzip.compress(payload,compresslevel=5,mtime=0))
            for a in ['MT','MH','C']:
                donor=ref[a]['initial']['state']['controllers'][0]
                no_data=not (donor['anchor'] or donor['memory']['entries'] or donor['memory']['trace'])
                alt=ref[a]['frames'][:64]
                eq=alt==run['frames']
                if no_data:assert eq
                rows.append(dict(case=k,comparison=a,empty_at_192=int(no_data),identical_frames=int(eq),
                    first_pose=first_diff(alt,run['frames'],'pose'),first_command=first_diff(alt,run['frames'],'issued')))
    write_csv(output/'blank.csv',rows)
    (output/'digests.json').write_text(json.dumps(digests,indent=2)+'\n')
    for tag in ['MT','MH','C']:
        col=[v for v in rows if v['comparison']==tag]
        print(tag, 'empty, full frames match, pose match', sum(v['empty_at_192'] for v in col),sum(v['identical_frames'] for v in col),sum(v['first_pose'] is None for v in col))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--data',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--workers',type=int,default=4)
    a=p.parse_args();main(a.data,a.out,a.workers)
