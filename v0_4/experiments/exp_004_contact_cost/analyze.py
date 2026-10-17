"""Small predeclared total-effect and exposure-aware encounter report."""
from collections import Counter
import hashlib
import numpy as np
from .run import collection,bundles,atomic


def bootstrap(values,a):
    seed=int(hashlib.sha256(f"{a['bootstrap_domain']}/{a['bootstrap_seed']}".encode()).hexdigest()[:16],16)
    values=np.asarray(values,dtype=float)
    indices=np.random.default_rng(seed).integers(len(values),size=(a['bootstrap_resamples'],len(values)))
    ci=np.quantile(values[indices].mean(axis=1),[.025,.975],method='linear')
    return {'mean':float(values.mean()),'ci95':ci.tolist(),'half_width':float((ci[1]-ci[0])/2),
            'contributing_bundles':len(values),'resamples':a['bootstrap_resamples'],'integer_seed':seed}


def episodes(record,followup=32):
    starts={e['episode_id']:dict(e) for row in record['trace'] for e in row['episode_starts']}
    ends={e['episode_id']:e for row in record['trace'] for e in row['episode_ends']}
    result=[]; h=record['horizon']
    for key,start in starts.items():
        end=ends.get(key); end_step=end['end'] if end else h
        samples=[e for row in record['trace'][start['start']-1:end_step] for e in row['solver_events']
                 if e['role']==start['role'] and start['object_id'] in e['object_ids']]
        if end and end_step<=start['start']+followup: classification='released' if end['ending']=='release' else 'died_before_release'
        elif h-start['start']<followup: classification='horizon_censored'
        else: classification='still_active_unreleased_at_32'
        result.append({**start,'end':end['end'] if end else None,'ending':end['ending'] if end else 'horizon_censored',
            'duration':end_step-start['start']+1,'repeated':start['sequence']>1,
            'followup32':classification,'subsequent_observations':min(followup,h-start['start']),
            'qualifying_substeps':len(samples),'qualifying_phases':dict(Counter(e['phase'] for e in samples)),
            'simultaneous_static_blockers':sum(len(e['object_ids'])>1 or e['wall'] for e in samples),
            'simultaneous_pair_blockers':sum(e['pair'] for e in samples)})
    return result


def window(record,end):
    rows=record['trace'][:end]; individuals=[]
    for i in range(2):
        active=sum(row['organisms'][i]['authority']!='terminal' for row in rows)
        captures=sum(len(row['organisms'][i]['fed_ids']) for row in rows)
        starts=[e for row in rows for e in row['episode_starts'] if e['role']==i+1]
        individuals.append({'role':i+1,'active_transitions':active,'captures':captures,'episode_starts':len(starts),
            'by_object':dict(Counter(e['object_id'] for e in starts)),
            'repeated_by_object':dict(Counter(e['object_id'] for e in starts if e['sequence']>1)),
            'capture_rate_per100':100*captures/active if active else None,
            'episode_rate_per100':100*len(starts)/active if active else None})
    active=sum(x['active_transitions'] for x in individuals); captures=sum(x['captures'] for x in individuals); starts=sum(x['episode_starts'] for x in individuals)
    return {'end':min(end,record['horizon']),'individuals':individuals,'active_transitions':active,
        'captures':captures,'episode_starts':starts,'capture_rate_per100':100*captures/active if active else None,
        'episode_rate_per100':100*starts/active if active else None}


def analyze():
    c,m,f,root=collection(); cases=[]
    for case,worlds in bundles():
        arms={}
        for arm,r in worlds.items():
            ep=episodes(r,c['analysis']['followup_transitions'])
            arms[arm]={'M':float(np.mean([o['R'] for o in r['outcomes']])),'individuals':r['outcomes'],
                'survivors':sum(o['survivor'] for o in r['outcomes']),'episodes':ep,
                'episode_followup32':dict(Counter(e['followup32'] for e in ep)),
                'episode_endings':dict(Counter(e['ending'] for e in ep)),
                'early':window(r,128),'full':window(r,c['horizon'])}
        cases.append({'case_id':case['case_id'],'D':arms['K1']['M']-arms['K0']['M'],'arms':arms})
    if len(cases)!=c['cases']: raise RuntimeError('incomplete bundle analysis')
    principal=bootstrap([case['D'] for case in cases],c['analysis']); order=sorted(cases,key=lambda case:(case['D'],case['case_id']))
    representatives={label:order[rank]['case_id'] for label,rank in [('minimum',0),('upper_median',len(order)//2),('maximum',len(order)-1)]}
    summary={}
    for arm in c['conditions']:
        arms=[case['arms'][arm] for case in cases]; lives=[o for a in arms for o in a['individuals']]; ep=[e for a in arms for e in a['episodes']]
        summary[arm]={'lives':len(lives),'survivors':sum(o['survivor'] for o in lives),
            'zero_one_two_survivor_worlds':{str(k):sum(a['survivors']==k for a in arms) for k in (0,1,2)},
            'no_capture_lives':sum(o['captures']==0 for o in lives),'no_contact_lives':sum(o['contact_episodes']==0 for o in lives),
            'early_alive':sum(o['early_alive'] for o in lives),'early_min_energy':min(o['early_energy'] for o in lives),
            'episodes':len(ep),'repeated_episodes':sum(e['repeated'] for e in ep),
            'episode_endings':dict(Counter(e['ending'] for e in ep)),'followup32':dict(Counter(e['followup32'] for e in ep)),
            'per_object':{identifier:{'starts':sum(e['object_id']==identifier for e in ep),
                'repeated':sum(e['object_id']==identifier and e['repeated'] for e in ep)} for identifier in ('obstacle-0','obstacle-1')},
            'mean_episode_duration':float(np.mean([e['duration'] for e in ep])) if ep else None,
            'captures':sum(o['captures'] for o in lives),'food_offered':sum(o['offered_energy'] for o in lives),
            'food_absorbed':sum(o['absorbed_energy'] for o in lives),'cap_loss':sum(o['cap_loss'] for o in lives),
            'contact_requested':sum(o['contact_requested'] for o in lives),'contact_applied':sum(o['contact_applied'] for o in lives),
            'windows':{w:{'active_transitions':sum(a[w]['active_transitions'] for a in arms),
                'episode_starts':sum(a[w]['episode_starts'] for a in arms),'captures':sum(a[w]['captures'] for a in arms),
                'equal_case_episode_rate_per100':float(np.mean([a[w]['episode_rate_per100'] for a in arms])),
                'equal_case_capture_rate_per100':float(np.mean([a[w]['capture_rate_per100'] for a in arms])),
                'contributing_cases':len(arms)} for w in ('early','full')}}
    result={'input_identity':f['input_identity'],'executable_commit':f['executable_commit'],'completed_bundles':len(cases),
        'completed_worlds':2*len(cases),'completed_lives':4*len(cases),'expected':{'bundles':c['cases'],'worlds':2*c['cases'],'lives':4*c['cases']},
        'principal':principal,'representatives':representatives,'arm_summary':summary,'cases':cases,
        'limitations':['Total environmental effect, not isolated learning or debit-subtracted counterfactual.',
            'Conditional episodes are not independent experiments; counts depend on mortality/movement.',
            'Discrete conservative solver contact, not continuous contact or ingestion.',
            'Memory ranks approach candidates but cannot reject them all; no durable edibility knowledge established.',
            'Fixed exploratory N, nominal interval, no biological time calibration or phase closure.']}
    atomic(root/'analysis.json',result)
    lines=['# EXP-004 completed contact-cost comparison','',f"Completed {len(cases)}/{c['cases']} bundles, {2*len(cases)} worlds, {4*len(cases)} lives; horizon {c['horizon']}.",'',
        f"Execution snapshot `{f['executable_commit']}`; identity `{f['input_identity']}`.",'',
        f"Principal K1-minus-K0 pair reserve: {principal['mean']:+.8f}; nominal 95% percentile interval [{principal['ci95'][0]:+.8f}, {principal['ci95'][1]:+.8f}]; half-width {principal['half_width']:.8f}.",'',
        '20,000 paired whole-bundle resamples, linear quantiles; fixed practical N, no extension. Total environmental effect, not isolated learning.','',
        '## Arm totals and exposure-aware rates','',
        '| Arm | Survivors / lives | Captures | Episodes (repeated) | Requested / applied cost | Early alive |','|---|---:|---:|---:|---:|---:|']
    for arm,s in summary.items():
        lines.append(f"| {arm} | {s['survivors']}/{s['lives']} | {s['captures']} | {s['episodes']} ({s['repeated_episodes']}) | {s['contact_requested']:.6f} / {s['contact_applied']:.6f} | {s['early_alive']} |")
    lines+=['','Rates are computed within each case over both roles, then averaged equally across cases. Terminal transitions count as start-active.','',
        '| Arm / window | Starts | Captures | Active transitions | Mean starts/100 | Mean captures/100 |','|---|---:|---:|---:|---:|---:|']
    for arm,s in summary.items():
        for name,w in s['windows'].items(): lines.append(f"| {arm}/{name} | {w['episode_starts']} | {w['captures']} | {w['active_transitions']} | {w['equal_case_episode_rate_per100']:.6f} | {w['equal_case_capture_rate_per100']:.6f} |")
    lines+=['','## Episode follow-up and censoring','', 'Each episode uses the first 32 subsequent transitions. Death is never release; episodes, not independent cases, are these descriptive denominators.','']
    for arm,s in summary.items():
        lines.extend([f"{arm}: {s['episodes']} starts; follow-up categories {s['followup32']}; eventual endings {s['episode_endings']}; per-object counts {s['per_object']}. No-contact lives {s['no_contact_lives']}, no-capture lives {s['no_capture_lives']}; zero/one/two survivor worlds {s['zero_one_two_survivor_worlds']}.",''])
    lines+=['## Every individual and case','', '| Case | D | Arm/role | R | Death | Captures 0/1 | First 0/1 | Offered / absorbed | Cap loss | Contact requested / applied |','|---|---:|---|---:|---:|---:|---|---:|---:|---:|']
    for case in cases:
        for arm,a in case['arms'].items():
            for o in a['individuals']:
                lines.append(f"| {case['case_id']} | {case['D']:+.6f} | {arm}/{o['role']} | {o['R']:.6f} | {o['terminal_step']} | {o['captures_by_source']['prey-0']}/{o['captures_by_source']['prey-1']} | {o['first_capture_by_source']['prey-0']}/{o['first_capture_by_source']['prey-1']} | {o['offered_energy']:.6f}/{o['absorbed_energy']:.6f} | {o['cap_loss']:.6f} | {o['contact_requested']:.6f}/{o['contact_applied']:.6f} |")
    lines+=['','## Playback and limits','',f"Declared ranks 0,16,31: {representatives}.",'',
        '[Synchronized all-case playback](views/synchronized.html) · [All-case overview](views/overview.html). Download the views directory for local HTML execution.','',
        'Raw checkpoints retain complete energy/feeding, solver candidate events, episode latches, movement, ordinary/issued actions, authority and available candidate scores/retrievals. analysis.json retains every case/window raw count, exposure, rate and episode duration/censoring.','']
    lines += [f'- {limit}' for limit in result['limitations']]
    lines+=['','Next development option: separately authorize a minimal candidate-disengagement authority test with a learning control; it is not implemented or run here.']
    (root/'REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8',newline='\n')
    return {'completed_worlds':2*len(cases),'principal':principal,'summary':summary,'representatives':representatives}
