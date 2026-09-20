"""Prospectively declared EXP-004 analysis and SVG figures."""
from __future__ import annotations
import argparse, gzip, json
from collections import defaultdict
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent; ARMS=('recovery_rom','recovery_local','recovery_local_spatial'); CONDITIONS=('uniform','far_high','near_high'); WINDOWS={'first':[1,512],'second':[513,1024],'full':[1,1024]}
def rows(trace,window):
    a,b=WINDOWS[window]; return [x for x in trace if a<=x['step']<=b]
def metric(record,window):
    r=rows(record['trace'],window); n0=sum(x['fed_ids'].count('site-0') for x in r); n1=sum(x['fed_ids'].count('site-1') for x in r); length=WINDOWS[window][1]-WINDOWS[window][0]+1
    return {'near':n0,'far':n1,'B':(n1-n0)/length,'R':sum(x['energy'] for x in r)/length,'feed_total':n0+n1,'far_share':None if n0+n1==0 else n1/(n0+n1),'offered':sum(x['offered_energy'] for x in r),'absorbed':sum(x['absorbed_energy'] for x in r),'net':sum(x['net_energy'] for x in r),'capped':sum(x['offered_energy']-x['absorbed_energy'] for x in r)}
def bundle(records):
    d=defaultdict(dict)
    for r in records: d[r['case_id']][(r['condition'],r['arm'])]=r
    if len(d)!=64 or any(len(x)!=9 for x in d.values()): raise RuntimeError('incomplete nine-cell case coverage')
    pairs=[]
    for k,v in sorted(d.items()): pairs.append({'case_id':k,'reflection':next(iter(v.values()))['reflection'],'cells':v})
    if sum(p['reflection'] for p in pairs)!=32: raise RuntimeError('unbalanced reflection strata')
    return pairs
def boot(values,reflections,seed):
    g=np.random.default_rng(seed); values=np.asarray(values,float); reflections=np.asarray(reflections,bool); strata=[values[~reflections],values[reflections]]; sample=np.array([np.mean([g.choice(s,len(s),replace=True).mean() for s in strata]) for _ in range(10000)])
    return {'mean':float(values.mean()),'median':float(np.median(values)),'positive':int((values>0).sum()),'zero':int((values==0).sum()),'negative':int((values<0).sum()),'denominator':len(values),'bootstrap_95':[float(x) for x in np.quantile(sample,[.025,.975],method='linear')]}
def discovery(record):
    seen={}; events=[]
    for x in record['trace']:
        for site in x['fed_ids']:
            if site not in seen: seen[site]=x['step']
            events.append(site)
    return {'first_site_0':seen.get('site-0'),'first_site_1':seen.get('site-1'),'both':len(seen)==2,'second_source_time':max(seen.values()) if len(seen)==2 else None,'sequence':events,'switches':sum(a!=b for a,b in zip(events,events[1:]))}
def analysis(records,seed):
    pairs=bundle(records); refl=[p['reflection'] for p in pairs]; out={'completed_cases':len(pairs),'completed_lifetimes':len(records),'bootstrap_resamples':10000,'quantile_method':'numpy linear percentile','windows':WINDOWS,'primary':{},'yield_swap':{},'reserve_contrasts':{},'survival':{},'source_use':{},'discovery':{}}
    for arm in ARMS:
      out['yield_swap'][arm]={}
      for win in WINDOWS:
        vals=[]; bfar=[]; bnear=[]
        for p in pairs:
          f=metric(p['cells'][('far_high',arm)],win)['B']; n=metric(p['cells'][('near_high',arm)],win)['B']; u=metric(p['cells'][('uniform',arm)],win)['B']; vals.append(f-n); bfar.append(f-u); bnear.append(n-u)
        out['yield_swap'][arm][win]={'Q':boot(vals,refl,seed+len(out['yield_swap'])*31+len(win)),'far_high_minus_uniform_B':boot(bfar,refl,seed+7),'near_high_minus_uniform_B':boot(bnear,refl,seed+8)}
    out['primary']=out['yield_swap']['recovery_local_spatial']['second']['Q']
    for win in WINDOWS:
      for condition in CONDITIONS:
       for name,left,right in [('spatial_minus_local','recovery_local_spatial','recovery_local'),('spatial_minus_recovery','recovery_local_spatial','recovery_rom'),('local_minus_recovery','recovery_local','recovery_rom')]:
        vals=[metric(p['cells'][(condition,left)],win)['R']-metric(p['cells'][(condition,right)],win)['R'] for p in pairs]; out['reserve_contrasts'][f'{win}/{condition}/{left}']=boot(vals,refl,seed+13)
      for source_condition in CONDITIONS:
       for arm in ARMS:
        key=f'{win}/{source_condition}/{arm}'; ms=[metric(p['cells'][(source_condition,arm)],win) for p in pairs]; totals=np.array([[m['near'],m['far'],m['feed_total'],m['R'],m['offered'],m['absorbed'],m['net'],m['capped']] for m in ms]); shares=[m['far_share'] for m in ms if m['far_share'] is not None]
        out['source_use'][key]={'mean_near_events':float(totals[:,0].mean()),'mean_far_events':float(totals[:,1].mean()),'no_feeding_lives':int(sum(m['feed_total']==0 for m in ms)),'far_share_mean_positive_denominator':None if not shares else float(np.mean(shares)),'far_share_denominator':len(shares),'mean_R':float(totals[:,3].mean()),'mean_offered':float(totals[:,4].mean()),'mean_absorbed':float(totals[:,5].mean()),'mean_net':float(totals[:,6].mean()),'mean_capped':float(totals[:,7].mean())}
    for condition in CONDITIONS:
     for arm in ARMS:
      rs=[p['cells'][(condition,arm)] for p in pairs]; out['survival'][f'{condition}/{arm}']={'at_512':int(sum(r['T']>=512 and not (r['terminal'] and r['T']<512) for r in rs)),'at_1024':int(sum(r['horizon_survivor'] for r in rs)),'mean_restricted_lifetime':float(np.mean([r['T'] for r in rs])),'mean_final_reserve':float(np.mean([r['final_energy'] for r in rs]))}
      ds=[discovery(r) for r in rs]; out['discovery'][f'{condition}/{arm}']={'both_sources':int(sum(d['both'] for d in ds)),'both_denominator':64,'mean_second_source_time_observed_only':None if not any(d['both'] for d in ds) else float(np.mean([d['second_source_time'] for d in ds if d['both']])),'second_source_discovery_denominator':int(sum(d['both'] for d in ds)),'mean_switches':float(np.mean([d['switches'] for d in ds]))}
    return pairs,out
def svg(path,title,lines,w=1000,h=520):
    body=''.join(lines); path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><rect width="100%" height="100%" fill="white"/><text x="35" y="28" font-family="sans-serif" font-size="18">{title}</text>{body}</svg>\n',encoding='utf-8')
def figures(records,pairs,out):
    directory=HERE/'results'/'figures'; directory.mkdir(parents=True,exist_ok=True); m=70; w=1000; h=520; refl=[p['reflection'] for p in pairs]
    q=[metric(p['cells'][('far_high','recovery_local_spatial')],'second')['B']-metric(p['cells'][('near_high','recovery_local_spatial')],'second')['B'] for p in pairs]; lines=[f'<line x1="{m}" y1="260" x2="930" y2="260" stroke="black"/><text x="35" y="265" font-size="12">0</text>']+[f'<circle cx="{m+i*13}" cy="{260-v*900:.1f}" r="4" fill="{"#d95f02" if refl[i] else "#1b9e77"}"/><text x="{m+i*13-3}" y="500" font-size="8">{i:02d}</text>' for i,v in enumerate(q)]; svg(directory/'primary_q.svg','EXP-004 primary Q: spatial arm, transitions 513–1024 (green original, orange reflected)',lines)
    lines=[]
    for j,arm in enumerate(ARMS):
     for i,condition in enumerate(CONDITIONS):
      x=100+i*280; y=430-j*120; a=out['source_use'][f'full/{condition}/{arm}']; scale=4; lines += [f'<rect x="{x}" y="{y-a["mean_near_events"]*scale}" width="30" height="{a["mean_near_events"]*scale}" fill="#377eb8"/><rect x="{x+40}" y="{y-a["mean_far_events"]*scale}" width="30" height="{a["mean_far_events"]*scale}" fill="#e41a1c"/><text x="{x}" y="{y+15}" font-size="10">{condition}/{arm.replace("recovery_","")}</text>']
    svg(directory/'source_use.svg','Mean full-life source consumption: blue near/site-0, red far/site-1; n=64 per cell',lines)
    lines=[f'<line x1="{m}" y1="{h-m}" x2="930" y2="{h-m}" stroke="black"/><line x1="500" y1="50" x2="500" y2="{h-m}" stroke="#555" stroke-dasharray="5,5"/><text x="505" y="65" font-size="12">512</text>']
    for arm,color in zip(ARMS,['#377eb8','#1b9e77','#d95f02']):
     group=[r for r in records if r['condition']=='uniform' and r['arm']==arm]; pts=[]
     for t in range(1024): pts.append(f'{m+t/1023*860:.1f},{h-m-np.mean([r["trace"][t]["energy"] if t<len(r["trace"]) else 0 for r in group])*380:.1f}')
     lines.append(f'<polyline fill="none" stroke="{color}" points="{" ".join(pts)}"/><text x="{m}" y="{90+ARMS.index(arm)*16}" fill="{color}" font-size="12">uniform {arm}</text>')
    svg(directory/'mean_energy.svg','Mean energy over 1,024 transitions; terminal remainder is zero',lines)
    lines=[]
    for i,condition in enumerate(CONDITIONS):
     for j,arm in enumerate(ARMS):
      x=120+i*280+j*75; s=out['survival'][f'{condition}/{arm}']; lines += [f'<rect x="{x}" y="{450-s["at_512"]*5}" width="25" height="{s["at_512"]*5}" fill="#80b1d3"/><rect x="{x+28}" y="{450-s["at_1024"]*5}" width="25" height="{s["at_1024"]*5}" fill="#fb8072"/>']
    svg(directory/'survival.svg','Survival counts (n=64): blue at 512, red at 1,024',lines)
    selected=[]
    for condition in CONDITIONS:
     candidates=sorted(pairs,key=lambda p:(p['cells'][(condition,'recovery_local_spatial')]['R'],p['case_id']))[:1]; selected+= [(condition,p['case_id']) for p in candidates]
    lines=[]
    for row,(condition,cid) in enumerate(selected):
     for col,arm in enumerate(ARMS):
      r=next(p['cells'][(condition,arm)] for p in pairs if p['case_id']==cid); pts=' '.join(f'{80+col*300+x["physical_pose"][0]*16:.1f},{470-row*150-x["physical_pose"][1]*12:.1f}' for x in r['trace']); lines.append(f'<polyline fill="none" stroke="#333" points="{pts}"/><text x="{80+col*300}" y="{485-row*150}" font-size="10">{condition} case {cid} {arm}</text>')
    svg(directory/'trajectory_atlas.svg','Deterministic adverse-reserve trajectory atlas (one selected case per condition)',lines,w=1000,h=560)
def main():
 p=argparse.ArgumentParser(); p.add_argument('--synthetic-check',action='store_true'); a=p.parse_args()
 if a.synthetic_check:
  fake=[]
  for i in range(64):
   for c in CONDITIONS:
    for arm in ARMS: fake.append({'case_id':f'{i:03d}','condition':c,'arm':arm,'reflection':bool(i%2),'T':100,'terminal':True,'horizon_survivor':False,'R':0,'final_energy':0,'trace':[{'step':1,'fed_ids':[],'energy':.5,'offered_energy':0,'absorbed_energy':0,'net_energy':-.1}]})
  assert analysis(fake,202609200401)[1]['completed_lifetimes']==576; print('synthetic analysis verified'); return
 with gzip.open(HERE/'results'/'evaluation.json.gz','rt',encoding='utf-8') as h: payload=json.load(h)
 pairs,out=analysis(payload['records'],202609200401); out.update({k:payload[k] for k in ('manifest_hash','config_hash','input_identity','executable_inputs','python','platform')}); (HERE/'results'/'analysis.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8'); figures(payload['records'],pairs,out); print(json.dumps({'primary':out['primary'],'completed_lifetimes':out['completed_lifetimes']},indent=2))
if __name__=='__main__': main()
