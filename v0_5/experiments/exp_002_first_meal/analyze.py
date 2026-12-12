"""Audit the paired runs and build a portable, offline, synchronized replay."""
import argparse, base64, csv, gzip, hashlib, json, math, statistics, struct
from pathlib import Path
from .simulate import HERE, N, GAP, FREEZE, pilot, angle, sha


def savecsv(f, rows):
    with f.open('w',encoding='utf-8',newline='') as out:
        w=csv.DictWriter(out,fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)


def ids(s):
    return '+'.join(map(str,s)) if s else 'none'


def blocks(frame,prior):
    return sorted({i for ev in frame.get('contacts',[]) if ev['phase']=='translation'
        for pr in ev['pairs'] for i in pr if frame['bodies'][i][4] and
        abs(frame['actions'][i]['effective'][1])-math.dist(prior['bodies'][i][:2],frame['bodies'][i][:2])>1e-6})


def pack(frames,blocked):
    # 25 little-endian words. 1/4096 body length. Longevity and reserve are exact.
    buf=bytearray()
    for fr,mask in zip(frames,blocked):
        vals=[]
        for x,y,h,e,live in fr['bodies']:
            vals.extend([round(x*4096),round(y*4096),round(h/math.tau*65536)%65536,round(e*256)])
        for x,y,live,_ in fr['prey']:
            vals.extend([round(x*4096),round(y*4096)] if live else [0,0])
        vals.append(mask)
        buf.extend(struct.pack('<25H',*vals))
    return base64.b64encode(buf).decode('ascii')


def audit_original(frames,original):
    worst=0
    for f,g in zip(frames,original,strict=True):
        assert f.get('claims')==g.get('claims') and f.get('contacts')==g.get('contacts')
        for b,c in zip(f['bodies'],g['bodies'],strict=True):
            assert b[3:]==c[3:]
            worst=max(worst,*(abs(x-y) for x,y in zip(b[:3],c[:3])))
        for b,c in zip(f['prey'],g['prey'],strict=True):
            assert b[2:]==c[2:]
            worst=max(worst,*(abs(x-y) for x,y in zip(b[:2],c[:2])))
        for a,b in zip(f.get('actions',[]),g.get('actions',[]),strict=True):
            if a is None:
                assert b is None
                continue
            assert (a['mode'],a['authority'])==(b['mode'],b['authority'])
            for prop in ['issued','effective']:
                worst=max(worst,*(abs(x-y) for x,y in zip(a[prop],b[prop])))
    assert worst < 1e-9
    return worst


def analyze(out):
    design=json.loads((out/'design.json').read_bytes())
    hashes=json.loads((out/'digests.json').read_bytes())
    assert design['protocol_sha256']==sha(HERE/'PROTOCOL.md')
    assert design['simulation_sha256']==sha(HERE/'simulate.py')
    assert len(hashes)==96
    raw=gzip.decompress((pilot.HERE/'results/traces.json.gz').read_bytes())
    assert hashlib.sha256(raw).hexdigest()=='be3bbcbb2d142933eb87f6b4b7de08d7f6cc07b2a7658f0f23f5612edb1d91ff'
    orig=json.loads(raw)
    worlds,events,rows,pairs,summary,arms,returns=[],[],[],[],[],[],[]
    js={}
    metric={}
    base_error={}
    checks={}
    for key,h in sorted(hashes.items()):
        raw=gzip.decompress((out/'traces'/(key+'.json.gz')).read_bytes())
        assert hashlib.sha256(raw).hexdigest()==h
        d=json.loads(raw)
        case,a,s,k=d['case'],d['arm'],d['schedule'],d['target']
        assert key==d['key']==f'{case}-{a}-{s}-{k}'
        ctrl=f'{case}-{a}-{s}-0'
        f=d['frames']
        assert len(f)==1025
        base=orig[case+'-'+a]['frames']
        _,init,*_=pilot.initial_world(FREEZE['cases']['pilot'][int(case)])
        assert f[0]['bodies']==base[0]['bodies']
        assert all(abs(x-y)<1e-10 for x,y in zip(f[0]['prey'][1][:2],base[0]['prey'][1][:2]))
        if k:
            x,y,z=f[0]['bodies'][k-1][:3]
            assert math.dist(f[0]['prey'][0][:2],(x+GAP*math.cos(z),y+GAP*math.sin(z)))<1e-10
        if s=='F' and k==0:
            base_error[key]=audit_original(f,base)
        hits=[[t,q['winner']+1,int(q['prey'][-1])] for t,g in enumerate(f) for q in g.get('claims',[])]
        rets=d['returns']
        assert sorted((t+9,i) for t,r,i in hits if t+9<=N)==[(t,i) for t,i,n,x,y in rets]
        for t,i,n,x,y in rets:
            src=init.prey[i]
            theta=angle(case,i,n) if s=='R' else src.phase+src.sign*src.angular_speed*(t-1)
            assert math.dist((x,y),(src.center[0]+src.radius*math.cos(theta),src.center[1]+src.radius*math.sin(theta)))<1e-10
            returns.append(dict(world=key,step=t,source=i,ordinal=n,x_start=x,y_start=y))
        # Matched schedules have identical lives through the frame before first respawn.
        pre=pilot.digest(f[:rets[0][0]] if rets else f)
        if s=='R':
            assert checks[case,a,k]==pre
        else: checks[case,a,k]=pre
        times=[t for t,r,i in hits]
        first=min(times,default=None)
        firsts=sorted(set(r for t,r,i in hits if t==first))
        lead=next(((t,r) for t,r,i in hits if i==0),(None,None))
        surv=[j+1 for j,b in enumerate(f[-1]['bodies']) if b[4]]
        blocked=[sum(1<<i for i in blocks(fr,f[t-1])) if t else 0 for t,fr in enumerate(f)]
        credits={(t,r):bool(u) for t,r,u,_ in d['updates']}
        assert set(credits)==set((t,r) for t,r,i in hits)
        meta=dict(world=key,case=case,arm=a,schedule=s,assigned_id=k or None)
        worlds.append(dict(**meta,first_step=first,first_ids=ids(firsts),opening_source_step=lead[0],opening_source_winner=lead[1],
                           final_ids=ids(surv),alive=len(surv),captures=len(hits),total_blocks=sum(b.bit_count() for b in blocked)))
        for t,r,i in hits:
            events.append(dict(**meta,t=t,id=r,prey=i,positive_update_this_step=int(credits[t,r]),
                               energy_after=f[t]['bodies'][r-1][3]))
        ends=[]
        for j in range(5):
            r=j+1
            ts=[t for t,w,i in hits if w==r]
            end=next((t for t,g in enumerate(f) if not g['bodies'][j][4]),None)
            ends.append(end)
            row=dict(**meta,id=r,first=ts[0] if ts else None,second=ts[1] if len(ts)>1 else None,
                     ate_first=int(r in firsts),first_pos_update=next((t for t in ts if credits[t,r]),None),
                     early_captures=sum(t<=191 for t in ts),reserve_191=f[191]['bodies'][j][3],
                     blocks=sum((m>>j)&1 for m in blocked),captures=len(ts),exhausted=end,
                     active=end or N,survived=int(r in surv),final_reserve=f[-1]['bodies'][j][3])
            rows.append(row)
            metric[key,r]=row
        if k:
            old,new=metric[ctrl,k],metric[key,k]
            pairs.append(dict(**meta,control_first=old['first'],offered_first=new['first'],control_ate_first=old['ate_first'],
              offered_ate_first=new['ate_first'],first_ids=ids(firsts),first_step=first,opening_winner=lead[1],opening_step=lead[0],
              control_survived=old['survived'],offered_survived=new['survived'],delta=new['survived']-old['survived'],
              control_active=old['active'],offered_active=new['active'],steps_delta=new['active']-old['active'],
              control_survivors=ids(js[ctrl]['alive']),offered_survivors=ids(surv),
              early_delta=new['early_captures']-old['early_captures'],first_pos_update=new['first_pos_update']))
        js[key]=dict(alive=surv,ends=ends,eats=hits,credit=[[t,r] for (t,r),q in credits.items() if q],data=pack(f,blocked))
    assert len(rows)==480 and len(pairs)==80
    for s in 'RF':
        for arm in 'CB':
            for c in ['000','001','002','003','all']:
                items=[p for p in pairs if p['schedule']==s and p['arm']==arm and (c=='all' or p['case']==c)]
                def total(k):return sum(p[k] for p in items)
                assert len(items)==(20 if c=='all' else 5)
                def mean(k):return round(total(k)/len(items),3)
                stats=dict(schedule=s,arm=arm,case=c,n=len(items),first_control=total('control_ate_first'),
                  first=total('offered_ate_first'),survived_control=total('control_survived'),survived=total('offered_survived'),
                  gains=sum(x['delta']==1 for x in items),losses=sum(x['delta']==-1 for x in items),
                  both_alive=sum(x['offered_survived']==x['control_survived']==1 for x in items),
                  both_exhausted=sum(x['offered_survived']==x['control_survived']==0 for x in items),
                  target_first_survived=sum(x['offered_ate_first']*x['offered_survived'] for x in items),
                  survivor_set_changed=sum(x['control_survivors']!=x['offered_survivors'] for x in items),
                  target_won_source_zero=sum(x['assigned_id']==x['opening_winner'] for x in items),
                  mean_extra_active_steps=mean('steps_delta'),mean_extra_early_captures=mean('early_delta'))
                summary.append(stats)
                if c=='all':
                    arms.append(stats)
                    print(stats)
    for name,items in [('individuals',rows),('worlds',worlds),('captures',events),('returns',returns),
                       ('matched',pairs),('summary',summary)]:
        savecsv(out/(name+'.csv'),items)
    pilot.write_json(out/'validation.json',dict(pilot_numeric_max_absolute_error=base_error,
      pilot_exact_fields=['claims','contacts','survival','reserves','action mode and authority','availability'],
      pre_return_schedule_identities=len(checks),worlds=len(js),transitions=len(js)*1024,individuals=len(rows),
      captures=len(events),returns=len(returns),ties=sum('+' in d['first_ids'] for d in worlds)))
    data=dict(w=js,stats=arms)
    (out/'viewer_data.json').write_bytes(pilot.encoded(data))


def render(out):
    html=(HERE/'viewer.html').read_text(encoding='utf-8')
    assert html.count('@@DATA@@')==1
    (out/'Seed-EXP002.html').write_text(html.replace('@@DATA@@',(out/'viewer_data.json').read_text(encoding='utf-8')),encoding='utf-8')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,default=HERE/'results')
    parser.add_argument('--render-only',action='store_true')
    args=parser.parse_args()
    if not args.render_only:analyze(args.out)
    if (HERE/'viewer.html').exists(): render(args.out)
