"""Use a new block of 64 deterministic starts, without reselecting any cases."""
import advance as v
import measure as m
from probe import *
def trial(job):
    i,out=job;c=r.case(i);key=c['case_id']
    at,pre=r.block(c,r.birth(c,'C'),192)
    cp=r.fork(c,at)
    # Detect the first post-refresh catch before allocating the comparisons.
    _,life=r.block(c,deepcopy(cp),1024)
    t=next((x['t'] for x in life['frames'] if x['caught']),None)
    if not t or t>960:return key,None,None,None
    at,part=r.block(c,deepcopy(cp),t)
    assert eq(part['frames'],life['frames'][:t-192])
    assert at[1].controllers[0].anchor.updated_transition==t
    trial=dict(case=key,first=t,pre=pre,lead=part)
    rows=[]
    for arm in ('keep','drop','keep_fallback','drop_short'):
        start=at if arm.startswith('keep') else cp_edit(at,anchor=None)
        sg,edits=v.compare_speed(c,start,t,arm)
        if arm=='keep':assert eq(sg['frames'][:64],life['frames'][t-192:t-192+64])
        expect=deepcopy(trial['keep']['initial'] if arm!='keep' else sg['initial'])
        if arm.startswith('drop'):expect['state']['controllers'][0]['anchor']=None
        assert expect==sg['initial']
        trial[arm]=sg
        rows.append(m.metrics(trial,arm,[m.start(sg)]+sg['frames'][:64]))
    raw=canonical(trial)
    (out/(key+'.json.gz')).write_bytes(gzip.compress(raw,5,mtime=0))
    return key,hashlib.sha256(raw).hexdigest(),t,rows
def main():
    assert __debug__
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--workers',type=int,default=4)
    a=p.parse_args();a.out.mkdir(exist_ok=False)
    assert len({r.case(i)['controller_seeds'][0] for i in range(128)})==128
    d={};items=[];parts=[];log=[]
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        for k,chk,t,rows in pool.map(trial,[(i,a.out) for i in range(64,128)]):
            log.append(dict(case=k,included=int(chk is not None),first=t))
            if rows:
                d[k]=chk;items.extend(rows);parts.append(rows)
    m.tab(a.out/'all_starts.csv',log);m.tab(a.out/'windows.csv',items)
    stats={'keep-drop':m.compare([(x[0],x[1]) for x in parts]),'keep-variable':m.compare([(x[0],x[2]) for x in parts]),'drop-short':m.compare([(x[1],x[3]) for x in parts])}
    for name,data in [('digests',d),('summary',stats)]:
        (a.out/(name+'.json')).write_text(json.dumps(data,indent=2,sort_keys=True)+'\n')
    print('Included',len(d))
    for k in ['span','distance','catches','ate','capped_wait','recurrence']:print(k,stats['keep-drop'][k])
    for a in ['keep-variable','drop-short']:print(a,stats[a]['ate'])
if __name__=='__main__':main()
