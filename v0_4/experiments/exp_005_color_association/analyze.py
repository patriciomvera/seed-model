"""Stratified paired effects and separate cue/credit/retrieval/action evidence."""
from collections import Counter
import hashlib
import math
import numpy as np
from .run import collection,bundles,atomic,read
from .controller import merged_contrasts
from v0_4.reference.instinct import eye_bearings
from v0_4.experiments.exp_004_contact_cost.analyze import window,episodes


def intervals(cases,settings):
    seed=int(hashlib.sha256(f"{settings['bootstrap_domain']}/{settings['bootstrap_seed']}".encode()).hexdigest()[:16],16)
    rng=np.random.default_rng(seed);groups={h:np.array([j for j,c in enumerate(cases) if c['food_hue']==h]) for h in ('green','red')}
    if any(len(g)!=len(cases)//2 for g in groups.values()):raise RuntimeError('unbalanced mapping cohort')
    draws={h:g[rng.integers(len(g),size=(settings['bootstrap_resamples'],len(g)))] for h,g in groups.items()}
    indices=np.concatenate(list(draws.values()),axis=1);result={}
    def estimate(values,index):
        ci=np.quantile(values[index].mean(axis=1),[.025,.975],method='linear')
        return {'mean':float(values.mean()),'ci95':ci.tolist(),'half_width':float((ci[1]-ci[0])/2)}
    for contrast in ('C_plus_minus_G_plus','C_plus_minus_C0'):
        values=np.array([c[contrast] for c in cases]);result[contrast]={**estimate(values,indices),'mapping_strata':{}}
        for h,g in groups.items():
            ci=np.quantile(values[draws[h]].mean(axis=1),[.025,.975],method='linear')
            result[contrast]['mapping_strata'][h]={'cases':len(g),'mean':float(values[g].mean()),'ci95':ci.tolist(),'half_width':float((ci[1]-ci[0])/2)}
    return {'seed':seed,'resamples':settings['bootstrap_resamples'],'cases':len(cases),'contrasts':result}


def mixture(own,candidate):
    provenance=own['sensory']['provenance'];surfaces=np.array(provenance['winning_surfaces']);n=surfaces.shape[1];off=math.radians(30)
    bearings=np.concatenate([eye_bearings(n,off),eye_bearings(n,-off)])
    merged=surfaces.reshape(-1)[np.argsort(bearings,kind='stable')]
    bins=merged[candidate['segment_start']:candidate['segment_end']+1]
    labels=provenance['surface_labels'];counts=Counter('no_hit' if j<0 else labels[j] for j in bins)
    return {'surface_bin_counts':dict(counts),'total_bins':len(bins),
        'food_fraction':sum(v for k,v in counts.items() if k.startswith('prey-'))/len(bins),
        'inert_fraction':sum(v for k,v in counts.items() if k.startswith('static-'))/len(bins)}


def learning(record):
    counts=Counter();by_bin={str(k):Counter() for k in (-1,0,1)};chains=[];latest=[{},{}];seen=set();event_timelines={'positive':[],'negative':[]}
    for row in record['trace']:
        for i,own in enumerate(row['organisms']):
            if own['authority']=='terminal':continue
            cd=own['chromatic_decision'];counts['active_transitions']+=1
            if any(v!=0 for eye in own['sensory']['contrasts'] for v in eye):counts['nonneutral_input_transitions']+=1
            for j,d in enumerate(cd['candidates']):
                bin_=by_bin[str(d['chroma_bin'])];bin_['queries']+=1;bin_['retrievals']+=int(d['retrieval'])
                if d['score']<0:bin_['negative_score_queries']+=1
                if d['score']>0:bin_['positive_score_queries']+=1
                key=tuple(d['key']);prior=latest[i].get(key)
                if d['retrieval'] and prior:
                    sign='positive' if prior['value_after']>0 else 'negative' if prior['value_after']<0 else 'zero'
                    bucket=(i,sign)
                    if bucket not in seen:
                        seen.add(bucket);chains.append({'role':i+1,'polarity':sign,'key':key,'credit':prior,
                            'later_step':row['step'],'retrieval_age':d['entry_age'],'score':d['score'],
                            'median_contrast':d['median_contrast'],'mixture':mixture(own,d),'chosen':j==cd['chosen_index'],
                            'ranking_changed':cd['ranking_changed'],'executed_action_changed':cd['executed_action_changed'],
                            'authority':own['authority'],'issued':own['issued'],'effective':own['effective'],
                            'realized_motion':own['body_motion'],'captures':own['fed_ids'],'contact_applied':own['ledger']['contact_applied']})
            counts['candidate_queries']+=len(cd['candidates']);counts['retrievals']+=own['retrieval_hits']
            counts['ranking_changed']+=int(cd['ranking_changed']);counts['proposal_action_changed']+=int(cd['proposal_action_changed'])
            counts['executed_action_changed']+=int(cd['executed_action_changed'])
            counts['changed_proposal_overridden']+=int(cd['proposal_action_changed'] and own['authority']!='proposal')
            if cd['ranking_changed']:
                chosen=mixture(own,cd['candidates'][cd['chosen_index']]);neutral=mixture(own,cd['candidates'][cd['neutral_index']])
                delta=chosen['food_fraction']-neutral['food_fraction']
                counts['ranked_larger_food_fraction']+=int(delta>0);counts['ranked_smaller_food_fraction']+=int(delta<0)
                if cd['executed_action_changed']:
                    counts['executed_larger_food_fraction']+=int(delta>0);counts['executed_smaller_food_fraction']+=int(delta<0)
            credit=own['memory_credit'];counts['expired_keys']+=len(credit['expired']);counts['evicted_keys']+=len(credit['evicted'])
            for d in credit['credits']:
                key=tuple(d['key']);bin_=by_bin[str(d['chroma_bin'])];bin_['credits']+=1
                bin_['negative_value_updates']+=int(d['value_after']<0);bin_['positive_value_updates']+=int(d['value_after']>0)
                latest[i][key]={'step':row['step'],'reward':credit['reward'],**d}
                sign='positive' if d['value_after']>0 else 'negative' if d['value_after']<0 else 'zero'
                # First three update events per polarity per world, fixed before evaluation.
                if sign in event_timelines and len(event_timelines[sign])<3:event_timelines[sign].append({'step':row['step'],'role':i+1,'authority':own['authority'],
                    'credit':latest[i][key],'captures':own['fed_ids'],'contact_applied':own['ledger']['contact_applied']})
    return {'counts':dict(counts),'by_chroma_bin':{k:dict(v) for k,v in by_bin.items()},'first_credit_retrieval_chains':chains,
        'first_update_events':event_timelines}


def pair_blocking(record):
    roles=[];runs=[];start=None
    for i in range(2):
        active=[r for r in record['trace'] if r['organisms'][i]['authority']!='terminal']
        roles.append({'role':i+1,'active_transitions':len(active),'pair_blocked_transitions':sum(any(e['pair'] and e['role']==i+1 for e in r['solver_events']) for r in active),
            'actual_rotation_transitions':sum(abs(r['organisms'][i]['body_motion']['rotation_rad'])>1e-6 for r in active),
            'recovery_transitions':sum(r['organisms'][i]['authority']=='recovery' for r in active),
            'body_exposure_transitions':sum(r['organisms'][i]['exposure_rays']>0 for r in active),
            'body_exposure_bins':sum(r['organisms'][i]['exposure_rays'] for r in active)})
    for r in record['trace']:
        qualifies=all(o['authority']!='terminal' and math.hypot(o['body_motion']['forward'],o['body_motion']['lateral'])<=1e-6 and
            any(e['pair'] and e['role']==i+1 for e in r['solver_events']) for i,o in enumerate(r['organisms']))
        if qualifies and start is None:start=r['step']
        if not qualifies and start is not None:runs.append([start,r['step']-1]);start=None
    if start is not None:runs.append([start,record['horizon']])
    longest=max(runs,key=lambda x:x[1]-x[0],default=None)
    detailed=[]
    if longest:
        for i in range(2):
            own=[r['organisms'][i] for r in record['trace'][longest[0]-1:longest[1]]]
            detailed.append({'role':i+1,'rotation_transitions':sum(abs(o['body_motion']['rotation_rad'])>1e-6 for o in own),
                'recovery_transitions':sum(o['authority']=='recovery' for o in own),
                'body_exposure_transitions':sum(o['exposure_rays']>0 for o in own),'body_exposure_bins':sum(o['exposure_rays'] for o in own)})
    return {'roles':roles,'joint_stationary_pair_runs':runs,'longest_run':longest,'longest_run_length':longest[1]-longest[0]+1 if longest else 0,'longest_run_roles':detailed}


def analyze():
    c,m,f,root=collection();cases=[]
    for case,worlds in bundles():
        arms={}
        for arm,r in worlds.items():
            arms[arm]={'M':float(np.mean([o['R'] for o in r['outcomes']])),'individuals':r['outcomes'],
                'survivors':sum(o['survivor'] for o in r['outcomes']),'early':window(r,128),'full':window(r,c['horizon']),
                'episodes':episodes(r),'learning':learning(r),'pair_blocking':pair_blocking(r)}
        cases.append({'case_id':case['case_id'],'food_hue':case['food_hue'],'C_plus_minus_G_plus':arms['C+']['M']-arms['G+']['M'],
            'C_plus_minus_C0':arms['C+']['M']-arms['C0']['M'],'arms':arms})
    if len(cases)!=c['cases']:raise RuntimeError('incomplete analysis cohort')
    estimates=intervals(cases,c['analysis']);order=sorted(cases,key=lambda x:(x['C_plus_minus_G_plus'],x['case_id']))
    reps={label:order[rank]['case_id'] for label,rank in [('minimum',0),('upper_median',len(order)//2),('maximum',len(order)-1)]}
    summary={}
    for arm in c['conditions']:
        entries=[x['arms'][arm] for x in cases];lives=[o for x in entries for o in x['individuals']];counts=Counter()
        for entry in entries:counts.update(entry['learning']['counts'])
        summary[arm]={'survivors':sum(o['survivor'] for o in lives),'lives':len(lives),'captures':sum(o['captures'] for o in lives),
            'no_capture_lives':sum(o['captures']==0 for o in lives),'no_contact_lives':sum(o['contact_episodes']==0 for o in lives),
            'zero_one_two_survivor_worlds':{str(k):sum(x['survivors']==k for x in entries) for k in (0,1,2)},
            'contact_requested':sum(o['contact_requested'] for o in lives),'contact_applied':sum(o['contact_applied'] for o in lives),
            'learning_counts':dict(counts),'max_joint_pair_stationary_run':max(x['pair_blocking']['longest_run_length'] for x in entries),
            'windows':{w:{'active_transitions':sum(x[w]['active_transitions'] for x in entries),'captures':sum(x[w]['captures'] for x in entries),
                'episode_starts':sum(x[w]['episode_starts'] for x in entries),
                'equal_case_capture_rate_per100':float(np.mean([x[w]['capture_rate_per100'] for x in entries if x[w]['capture_rate_per100'] is not None])),
                'equal_case_episode_rate_per100':float(np.mean([x[w]['episode_rate_per100'] for x in entries if x[w]['episode_rate_per100'] is not None])),
                'contributing_cases':sum(x[w]['active_transitions']>0 for x in entries)} for w in ('early','full')}}
    result={'input_identity':f['input_identity'],'executable_commit':f['executable_commit'],'completed_bundles':len(cases),
        'completed_worlds':3*len(cases),'completed_lives':6*len(cases),'expected':{'bundles':c['cases'],'worlds':3*c['cases'],'lives':6*c['cases']},
        'estimates':estimates,'representatives':reps,'arm_summary':summary,'cases':cases}
    atomic(root/'analysis.json',result);write_report(root,result);return {'completed_worlds':3*len(cases),'estimates':estimates,'summary':summary,'representatives':reps}


def write_report(root,a):
    lines=['# EXP-005 color association: completed exploratory comparison','',f"Completed {a['completed_bundles']} bundles, {a['completed_worlds']} worlds, {a['completed_lives']} lives; horizon 1,024.",'',
        f"Execution snapshot `{a['executable_commit']}`; identity `{a['input_identity']}`.",'',
        '## Paired functional contrasts','', '20,000 whole-bundle resamples separately within the two 16-case mapping strata; nominal linear percentile intervals, no adaptive extension or multiplicity-adjusted confirmatory claim.','',
        '| Contrast / stratum | Mean | Nominal 95% interval | Half-width |','|---|---:|---|---:|']
    for name,x in a['estimates']['contrasts'].items():
        for label,v in [('both',x),*x['mapping_strata'].items()]:lines.append(f"| {name}/{label} | {v['mean']:+.8f} | [{v['ci95'][0]:+.8f}, {v['ci95'][1]:+.8f}] | {v['half_width']:.8f} |")
    lines+=['','## Outcomes and separate acquisition/action evidence','', '| Arm | Survivors | Captures | Applied contact cost | Retrieved candidates | Changed ranking / executed action | Longest pair block |','|---|---:|---:|---:|---:|---:|---:|']
    for arm,s in a['arm_summary'].items():
        n=s['learning_counts'];lines.append(f"| {arm} | {s['survivors']}/{s['lives']} | {s['captures']} | {s['contact_applied']:.6f} | {n.get('retrievals',0)} | {n.get('ranking_changed',0)}/{n.get('executed_action_changed',0)} | {s['max_joint_pair_stationary_run']} |")
    lines+=['','| Arm/window | Active transitions | Starts | Captures | Mean starts/100 | Mean captures/100 |','|---|---:|---:|---:|---:|---:|']
    for arm,s in a['arm_summary'].items():
        for name,w in s['windows'].items():lines.append(f"| {arm}/{name} | {w['active_transitions']} | {w['episode_starts']} | {w['captures']} | {w['equal_case_episode_rate_per100']:.6f} | {w['equal_case_capture_rate_per100']:.6f} |")
    lines+=['','Rates are formed within each case before equal-case averages. No-contact lives remain. Death is not avoidance. Full raw counts/exposure, entry/expiry/eviction and positive/negative cue-to-retrieval chains are in analysis.json.','',
        '## Every individual and case','', '| Case / food hue | C+−G+ | C+−C0 | Arm/role | R | Death | Captures by source 0/1 | First source 0/1 | Offered/absorbed | Cap loss | Contact requested/applied |','|---|---:|---:|---|---:|---:|---:|---|---:|---:|---:|']
    for case in a['cases']:
        for arm,w in case['arms'].items():
            for o in w['individuals']:lines.append(f"| {case['case_id']}/{case['food_hue']} | {case['C_plus_minus_G_plus']:+.6f} | {case['C_plus_minus_C0']:+.6f} | {arm}/{o['role']} | {o['R']:.6f} | {o['terminal_step']} | {o['captures_by_source']['prey-0']}/{o['captures_by_source']['prey-1']} | {o['first_capture_by_source']['prey-0']}/{o['first_capture_by_source']['prey-1']} | {o['offered_energy']:.6f}/{o['absorbed_energy']:.6f} | {o['cap_loss']:.6f} | {o['contact_requested']:.6f}/{o['contact_applied']:.6f} |")
    lines+=['','## Declared representatives and limitations','',f"Ranks 0,16,31 of C+−G+: {a['representatives']}.",'',
        '[Synchronized three-arm playback](views/synchronized.html) · [All-case overview](views/overview.html). Download views for local HTML playback.','',
        'Detectable hue, acquired conditional values, changed ranking, changed executed command and successful food acquisition are distinct evidence levels. C+−C0 includes geometric learning, not color alone. Keys retain geometry/action/energy; there is no context-free food concept, veto or durable edibility classification.','',
        'Observer mixtures are bin counts, not assigned targets. Equal-sum ideal RGB is not biological luminance. Conservative polygon/pair rollback remains; repeated blocking is not aggression. Retention/credit are short and conditional; fewer contacts may reflect mortality/speed. This exploratory comparison does not close v0.4.']
    (root/'REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8',newline='\n')
