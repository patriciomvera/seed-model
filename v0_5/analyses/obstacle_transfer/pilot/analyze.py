"""Read all matched pilot traces, check interventions and tabulate the paired contrasts."""
import math,csv,json,hashlib,gzip,argparse
from pathlib import Path
from statistics import median
from copy import deepcopy
from collections import Counter
import numpy as np
HERE=Path(__file__).resolve().parent
arms=['own','swap','place','cue']
def read(folder):
    digests=json.loads((folder/'digests.json').read_text())
    for name,h in json.loads((folder/'design.json').read_text())['digest'].items():
        assert hashlib.sha256((HERE/name).read_bytes()).hexdigest()==h
    assert set(digests)=={f'O{i:02}' for i in range(64)}
    for key,digest in sorted(digests.items()):
        payload=gzip.decompress((folder/'traces'/(key+'.json.gz')).read_bytes())
        assert hashlib.sha256(payload).hexdigest()==digest
        record=json.loads(payload)
        assert record['case']['case_id']==key
        yield record
def inside(x,y,c):
    return any(abs(x-a)<.35 and abs(y-b)<.35 for a,b in c['blocks'])
def diff(a,b,field):
    return next((f['t'] for f,g in zip(a,b) if f[field]!=g[field]),None)
def analyze(folder):
    starts=[]; continuations=[]; comparisons=[];paired=[];n=0
    for record in read(folder):
        c,runs,both=record['case'],record['runs'],record['both']
        key=c['case_id']
        assert runs['B']['pre']['initial']==runs['C']['pre']['initial']
        assert both==all(runs[g]['pre']['alive'] for g in 'BC')
        pair=[]
        for g,other in [('B','C'),('C','B')]:
            runs_g=runs[g]
            pre=runs_g['pre'];f=pre['frames'];n+=len(f)
            def check_frames(frames,start):
                for j,fr in enumerate(frames,start):
                    assert fr['t']==j and 0<=fr['energy']<=1
                    assert not fr['caught'] or fr['prey'][int(fr['caught'][-1])]
                    for pos in fr['prey']:
                        if pos:assert not inside(*pos,c)
            check_frames(f,1)
            assert not any(inside(*r['pose'][:2],c) for r in f) if g=='B' else not any(r['seen'] or r['blocked'] for r in f)
            own=runs_g.get('own')
            alive=pre['alive']
            assert bool(own)==alive
            assert set(runs_g)==({'pre',*arms} if both else {'pre','own'} if alive else {'pre'})
            before=sum(bool(i['caught']) for i in f)
            later=sum(bool(i['caught']) for i in own['frames']) if own else 0
            starts.append(dict(pair=key,history=g,paired=int(both),axis=c['axis'],hue=c['food_hue'],sign=c['sign'],
                steps=len(f),pre_meals=before,alive512=int(alive),reserve512=f[-1]['energy'],
                saw_steps=sum(i['seen']>0 for i in f),limited_steps=sum(i['blocked'] for i in f),
                own_post_meals=later,own_total=before+later,own_alive=int(bool(own and own['alive']))))
            if not alive:continue
            outcomes={}
            for arm in arms if both else ['own']:
                rr=runs_g[arm];initial=rr['initial'];state=initial['state'];frames=rr['frames'];n+=len(frames)
                check_frames(frames,513)
                assert all(not i['seen'] and not i['blocked'] for i in frames)
                assert state['controllers'][0]['energy']==f[-1]['energy']
                assert [state['poses'][0][z] for z in ('x','y','heading')]==f[-1]['pose']
                assert frames[-1]['t']==1024 or not rr['alive']
                assert rr['alive']==(frames[-1]['energy']>0)
                if both:
                    donor=runs[other]['own']['initial']['state']['controllers'][0]
                    expected=deepcopy(own['initial'])
                    for field in (['anchor','memory'] if arm=='swap' else ['anchor'] if arm=='place' else ['memory'] if arm=='cue' else []):
                        expected['state']['controllers'][0][field]=donor[field]
                    assert expected==initial
                    assert frames[0]['prey']==runs[other]['own']['frames'][0]['prey']
                meals=[fr['t']-512 for fr in frames if fr['caught']]
                gain=[fr['t']-512 for fr in frames if fr['gain']>0]
                oc=[inside(*f[-1]['pose'][:2],c)]+[inside(*fr['pose'][:2],c) for fr in frames[:64]]
                entries=[i for i in range(1,len(oc)) if oc[i] and not oc[i-1]]
                enter=entries[0] if entries else None
                item=dict(pair=key,history=g,paired=int(both),arm=arm,opening_anchor=int(state['controllers'][0]['anchor'] is not None),
                    delay=meals[0] if meals else None,ate=int(bool(meals)),gain64=int(bool(gain and gain[0]<=64)),
                    meals128=sum(m<=128 for m in meals),meals=len(meals),late_meals=sum(m>384 for m in meals),alive=int(rr['alive']),
                    end=frames[-1]['t'],energy=frames[-1]['energy'],recovered=int(bool(gain and gain[0]<=64 and meals[-1]>384 and rr['alive'])),
                    start_inside=int(oc[0]),occupied64=int(any(oc[1:])),entry64=int(bool(entries)),entry_delay=enter,
                    return_steps=sum(fr['mode']=='return' for fr in frames),blocked_steps=sum(fr['blocked'] for fr in frames))
                continuations.append(item);outcomes[arm]=item
                if arm!='own':
                    base=own['frames']
                    comparisons.append(dict(pair=key,history=g,alternative=arm,
                        command=diff(base,frames,'issued'),pose=diff(base,frames,'pose'),
                        first_meals_delta=item['meals128']-outcomes['own']['meals128'],
                        meals_delta=item['meals']-outcomes['own']['meals'],survival_delta=item['alive']-outcomes['own']['alive'],
                        entry_delta=item['entry64']-outcomes['own']['entry64']))
            if both:
                b,d=(outcomes['own'],outcomes['swap']) if g=='B' else (outcomes['swap'],outcomes['own'])
                pair.append({k:b[k]-d[k] for k in ('meals128','meals','alive','entry64','occupied64','recovered','gain64')})
        if both:paired.append(dict(pair=key,**{k:(pair[0][k]+pair[1][k])/2 for k in pair[0]}))
    def summary(rows):
        out=dict(n=len(rows))
        for field in rows[0]:
            if all(isinstance(row[field],(int,float)) for row in rows):
                out[field]=sum(row[field] for row in rows)
        if 'delay' in rows[0]:
            delays=[r['delay'] for r in rows if r['delay'] is not None]
            out.update(median_delay=median(delays) if delays else None,immediate=delays.count(1))
        if 'command' in rows[0]:
            for k in ('command','pose'):
                out[k+'_changed']=sum(r[k] is not None for r in rows)
            for k in ('survival_delta','first_meals_delta','meals_delta','entry_delta'):
                out[k+'_signs']=[sum(int(np.sign(r[k])==j) for r in rows) for j in (1,0,-1)]
        return out
    res=dict(steps=n,pairs=len(paired),starts={},post={},changes={},estimates={})
    for g in ('B','C','all'):
        sub=lambda rows:[r for r in rows if (g=='all' or r['history']==g)]
        if g!='all':res['starts'][g]=summary(sub(starts))
        for arm in arms:
            res['post'][g+'_'+arm]=summary([r for r in sub(continuations) if r['arm']==arm and r['paired']])
            if arm!='own':res['changes'][g+'_'+arm]=summary([r for r in sub(comparisons) if r['alternative']==arm])
    ix=np.random.default_rng(51205).integers(len(paired),size=(10000,len(paired)))
    for field in list(paired[0])[1:]:
        a=np.array([x[field] for x in paired])
        res['estimates'][field]=[float(a.mean()),*np.percentile(a[ix].mean(axis=1),[2.5,97.5]).tolist()]
    for file,rows in [('starters',starts),('continuations',continuations),('within_host',comparisons),('paired_effects',paired)]:
        with (folder/(file+'.csv')).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
    (folder/'summary.json').write_text(json.dumps(res,indent=2)+'\n')
    print('Verified transitions',n,'Eligible pairs',len(paired));print(res['estimates'])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True)
    analyze(p.parse_args().data)
