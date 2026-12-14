"""Read each trajectory. Never infer a decision from the trajectory drawing."""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import json
import math
from pathlib import Path
from statistics import NormalDist
from .seeds import R, L, manifest, e
from .relay import ARMS, LENGTH, scene
from .replicate import HERE

FREEZE = "bbd2f8408658108e02cccef206683112b2a062bb"
LOCK = {"PROTOCOL.md":"8b6628d5de54916af0dcf4677074522969839e07b83087aa0d59c326171c2f7c",
        "seeds.py":"8cca0c7a3b9df4553a3359f8891e564e17fcbf8bd4d0762d5de111fc1a7e229c"}
digest = e.pilot.digest

def write(out, name, rows):
    with (out/name).open('w',encoding='utf8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def first(a,b,k):
    return next((x['t'] for x,y in zip(a,b) if x[k]!=y[k]),None)


def wilson(k,n):
    if not n:
        return dict(k=k,n=n,rate=None,low=None,high=None)
    z=NormalDist().inv_cdf(.975)
    mean=(k+.5*z*z)/(n+z*z)
    half=z*math.sqrt(k*(n-k)/n+.25*z*z)/(n+z*z)
    return dict(k=k,n=n,rate=k/n,low=max(0,mean-half),high=min(1,mean+half))


def outcome(fr):
    return len(fr), sum(len(f['captured']) for f in fr),int(fr[-1]['energy']>0)


def check_eligibility(row):
    # Independent screen using only pre-decision writes in recorded frames.
    y,u=(row['base'][k]['frames'] for k in 'YU')
    place=[None,None]
    chance=historical=None
    for a,b in zip(y,u):
        t=a['t']
        if a['mode']==b['mode']=='return' and all(place) and place[0]!=place[1]:
            if not chance:chance=t
            if a['issued']!=b['issued']:historical=t
        if any(a[k]!=b[k] for k in ('issued','pose','captured')):break
        for j,x in enumerate((a,b)):
            if x['anchor']:place[j]=x['pose'][:2]
    # Matched pre-fork physical positions correspond to the internal frame for this census.
    assert row['primary']==chance and row['historical']==historical,(row['case']['case_id'],chance,historical)
    assert row['first_command']==first(y,u,'issued')


def replica_rows(row, screens, interventions):
    check_eligibility(row)
    base=row['base']
    case=row['case']['case_id']
    screen=dict(case=case,primary=row['primary'],historical=row['historical'],
                first_write=row['first_write'],first_command=row['first_command'],
                historical_exclusion=row['excluded'])
    for key,life in base.items():
        f=life['frames']
        assert len(f)==1024 or f[-1]['energy']==0
        screen[key+'_active'],screen[key+'_captures'],screen[key+'_alive']=outcome(f)
    screens.append(screen)
    assert set(row['branches'])=={a+str(t) for t in (row['primary'],row['historical']) if t for a in 'UY'}
    for step,meta in row['tests'].items():
        t=int(step)
        for a,b in [('U','Y'),('Y','U')]:
            ori=base[a]
            alt=row['branches'][a+step]
            fo,fa=ori['frames'],alt['frames']
            assert fo[:t-1]==fa[:t-1] and ori['opening']==alt['opening']
            x,y,z=fo[t-1],fa[t-1],base[b]['frames'][t-1]
            assert x['mode']==y['mode']==z['mode']=='return'
            assert len(fa)==1024 or fa[-1]['energy']==0
            duration,meals,survival=outcome(fo)
            d2,m2,s2=outcome(fa)
            interventions.append(dict(case=case,recipient=a,step=t,primary=int(t==row['primary']),
                    historical=int(t==row['historical']),cap_pattern=int(meta['capped']),
                    original_write=meta[a]['updated_transition'],donor_write=meta[b]['updated_transition'],
                    turn_deg=round(math.degrees(x['issued'][0]),7),copied_deg=round(math.degrees(y['issued'][0]),7),
                    matches_donor=int(y['issued']==z['issued']),pose_matches_donor=int(y['pose']==z['pose']),
                    changed_command=int(x['issued']!=y['issued']),first_split=first(fo,fa,'issued'),
                    first_pose_split=first(fo,fa,'pose'),active=duration,changed_active=d2,
                    catches=meals,changed_catches=m2,alive=survival,changed_alive=s2,switch=s2-survival,
                    sensor_sha256=meta['sensation'],rng_sha256=meta['rng'],
                    original_hash=ori['final'],changed_hash=alt['final']))


def describe(rows):
    k=len(rows)
    return dict(n=k,gains=sum(r['switch']==1 for r in rows),losses=sum(r['switch']==-1 for r in rows),
        stayed_alive=sum(r['alive']==r['changed_alive']==1 for r in rows),
        stayed_exhausted=sum(r['alive']==r['changed_alive']==0 for r in rows),
        matched=sum(r['matches_donor'] for r in rows),matched_pose=sum(r['pose_matches_donor'] for r in rows),
        cap_pattern=sum(r['cap_pattern'] for r in rows),immediate=sum(r['changed_command'] for r in rows),
        ever=sum(bool(r['first_split']) for r in rows),more=sum(r['changed_catches']>r['catches'] for r in rows),
        fewer=sum(r['changed_catches']<r['catches'] for r in rows),
        switches=[r['case'] for r in rows if r['switch']],rescues=[r['case'] for r in rows if r['switch']==1])


def relay_rows(row,runs,contrasts,probes):
    lives,case=row['lives'],row['case']
    assert set(lives)==set(ARMS)
    both=all((lives[k]['leaving']['anchor'] or {}).get('updated_transition',-128)>-128 for k in ('BT','BO'))
    for k,v in lives.items():
        frames=v['frames']
        a=v['received']
        d=v['leaving']
        before=a['anchor']
        after=d['anchor']
        assert len(frames)==LENGTH[k[0]]
        for pkg in (a,d):
            assert pkg['sha256']==digest({key:pkg[key] for key in ('anchor','entries')})
        if v['source']:assert lives[v['source']]['leaving']==a
        else:assert before is None and not a['entries']
        if k!='AT':assert not any(x['seen'] or x['blocked'] for x in frames)
        own=v['initial']['state']['controllers'][0]
        assert before==own['anchor'] and a['entries']==own['memory']['entries']
        assert own['completed']==own['memory']['completed_transitions']==0
        assert not own['memory']['trace'] and own['energy']==.75
        writes=[x['t'] for x in frames if x['anchor'] and x['anchor']['updated_transition']==x['t']]
        last=frames[-1]['anchor']
        assert after==({**last,'updated_transition':last['updated_transition']-len(frames)} if last else None)
        runs.append(dict(case=case,arm=k,source=v['source'],steps=len(frames),alive=int(v['alive']),
            captures=sum(bool(x['caught']) for x in frames),end_energy=frames[-1]['energy'],
            seen_steps=sum(bool(x['seen']) for x in frames),blocked_steps=sum(x['blocked'] for x in frames),
            received_place_age=-before['updated_transition'] if before else None,received_cues=len(a['entries']),
            first_local_write=writes[0] if writes else None,writes=len(writes),
            final_place_source=('local' if last['updated_transition']>0 else 'incoming') if last else 'empty',
            incoming=a['sha256'],outgoing=d['sha256'],final=v['signature']))
    for x,y in [('BT','BO'),('CT','CO'),('CT','CN'),('CN','CZ'),('CT','CZ')]:
        a,b=lives[x],lives[y]
        f,g=a['frames'],b['frames']
        t=first(f,g,'issued')
        pose=first(f,g,'pose')
        assert not t or a['received']!=b['received']
        if not t:assert not pose and all(i['caught']==j['caught'] for i,j in zip(f,g))
        def data(v):return v['received']
        def coords(v):
            z=data(v)['anchor']
            return (z['x'],z['y']) if z else None
        status='both' if coords(a) and coords(b) else 'one' if coords(a) or coords(b) else 'neither'
        contrasts.append(dict(case=case,contrast=x+'-'+y,input_diff=int(data(a)!=data(b)),places=status,
            location_diff=int(coords(a)!=coords(b)),cue_diff=int(data(a)['entries']!=data(b)['entries']),
            first_command=t,first_pose=pose,split64=int(bool(t and t<=64)),split_any=int(bool(t)),
            both_B_places_local=int(both),catches_left=sum(bool(v['caught']) for v in f),
            catches_right=sum(bool(v['caught']) for v in g),
            alive_left=int(a['alive']),alive_right=int(b['alive'])))
    assert len(row['shadows'])==256
    for r,f in zip(row['shadows'],lives['CT']['frames']):
        assert r['issued']==f['issued'] and r['t']==f['t']
        p=dict(case=case,step=r['t'],window='early' if r['t']<=64 else 'late',mode=f['mode'],
               incoming=int(r['has_incoming']),local=int(r['has_local']),place=r['place'])
        for key in ['incoming','local','place']:
            p[key+'_effect']=int(r['without_'+key]!=r['issued'])
            assert not p[key+'_effect'] or (p[key] if key!='place' else p[key]!='absent')
        probes.append(p)


def generate(raw,out):
    for name,value in LOCK.items():
        assert hashlib.sha256((HERE/name).read_bytes()).hexdigest()==value
    cases=manifest()
    hashes={}
    def read(section,c):
        data=gzip.decompress((raw/section/(c+'.json.gz')).read_bytes())
        hashes[c]=hashlib.sha256(data).hexdigest()
        return json.loads(data)
    screens,changes,lives,comparisons,probes=[],[],[],[],[]
    for i in range(R):
        row=read('R',f'R{i:03}')
        assert row['case']==cases[i]
        replica_rows(row,screens,changes)
    for i in range(L):
        row=read('L',f'L3-{i:03}')
        assert digest(row['scenes'])==digest({g:scene(i,g) for g in 'ABC'})
        relay_rows(row,lives,comparisons,probes)
    out.mkdir(exist_ok=False,parents=True)
    for name,rows in [('screen.csv',screens),('transfers.csv',changes),('lives.csv',lives),
                      ('contrasts.csv',comparisons),('probes.csv',probes)]:
        write(out,name,rows)
    study=dict(lock=FREEZE,screened=R,exclusions=dict(Counter(s['historical_exclusion'] for s in screens)))
    for key in ('primary','historical'):
        arms={a:describe([r for r in changes if r[key] and r['recipient']==a]) for a in 'UY'}
        arms['affected_worlds']=len(set(arms['U']['switches']+arms['Y']['switches']))
        study[key]=arms
    u=study['primary']['U']
    study['R_rate']=wilson(len(u['switches']),u['n'])
    study['R_example']=next(iter(u['rescues'] or u['switches'] or [r['case'] for r in screens if r['primary']]),None)
    links={}
    for key in sorted({x['contrast'] for x in comparisons}):
        rows=[x for x in comparisons if x['contrast']==key]
        assert len(rows)==L
        v=links[key]={k:sum(x[k] for x in rows) for k in ['input_diff','location_diff','cue_diff','split64',
                                                  'split_any','catches_left','catches_right','alive_left','alive_right']}
        v['paths']=sum(bool(x['first_pose']) for x in rows)
        v['more']=sum(x['catches_left']>x['catches_right'] for x in rows)
        v['fewer']=sum(x['catches_left']<x['catches_right'] for x in rows)
        if key=='CT-CO':
            study['L_rate']=wilson(v['split64'],L)
            local=[x for x in rows if x['both_B_places_local']]
            v['both_rewritten']=len(local)
            v['rewritten_split64']=sum(x['split64'] for x in local)
            v['rewritten_split_any']=sum(x['split_any'] for x in local)
            study['L_example']=next((x['case'] for x in local+rows if x['split64']),rows[0]['case'])
    study['contrasts']=links
    study['probes']={}
    for window in ('early','late'):
        rows=[x for x in probes if x['window']==window]
        results=study['probes'][window]={'steps':len(rows)}
        for label in ('incoming','local'):
            for kind in ('all','place'):
                match=[r for r in rows if (r[label] if kind=='all' else r['place']==label)]
                change=[r for r in match if r[(label if kind=='all' else 'place')+'_effect']]
                results[label+'_'+kind]=dict(available=len(match),eligible_sets=len(set(r['case'] for r in match)),
                    changes=len(change),changed_sets=len(set(r['case'] for r in change)))
    for file,obj in [('summary.json',study),('raw_sha256.json',hashes),('seeds.json',cases)]:
        (out/file).write_text(json.dumps(obj,indent=2,sort_keys=True,allow_nan=False)+'\n',encoding='utf8',newline='\n')
    return study


if __name__=='__main__':
    if not __debug__: raise RuntimeError("Python assertions must be enabled")
    p=argparse.ArgumentParser()
    p.add_argument('--raw',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    print(json.dumps(generate(args.raw,args.out),indent=2))
