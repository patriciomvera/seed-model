"""Frozen case-level estimators, uncertainty and joint feeding prerequisite gate."""
import hashlib
import math
import numpy as np
from . import run


def approach(item):
    o=item['row']['organisms'][0]
    return o['authority']=='proposal' and o['mode']=='approach' and o['issued'][1]>0


def probe_summary(phases,sign):
    pre=phases['pre'];post=phases['post'];acq=phases['acquisition']
    pre_rate=float(np.mean([approach(x) for x in pre]));post_rate=float(np.mean([approach(x) for x in post]))
    acquired=sum(x['row']['organisms'][0]['ledger']['food_absorbed' if sign=='favorable' else 'contact_applied']>0
                 and x['row']['organisms'][0]['memory_update'] is not None
                 and x['row']['organisms'][0]['memory_update']['credited_key_count']>0 for x in acq)
    eligible=[sum(x['row']['organisms'][0].get('action_learning') is not None for x in phase) for phase in (pre,post)]
    realized=sum(x['row']['organisms'][0]['authority']=='proposal'
        and x['row']['organisms'][0].get('action_learning',{}).get('selected')=='reorientation'
        and abs(x['row']['organisms'][0]['body_motion']['rotation_rad'])>1e-6 for x in post
        if x['row']['organisms'][0].get('action_learning'))
    informative=acquired>=4 and min(eligible)>=12 and (sum(not approach(x) for x in pre)>=2 if sign=='favorable' else realized>=2)
    return {'pre':pre_rate,'post':post_rate,'delta':post_rate-pre_rate,'signed_credited_trials':acquired,
        'eligible_pre':eligible[0],'eligible_post':eligible[1],'realized_post_reorientations':realized,
        'informative':bool(informative)}


def mechanism(record):
    counts={k:0 for k in ('active','visible_color','ambiguous_both_hues','eligible','positive_credit','negative_credit',
        'retrieval','changed_proposal','changed_executed','overridden_change','realized_changed_turn','favorable_motion',
        'reorientation','episodes','captures')}
    chains={};credits={}
    for row in record['autonomous']['trace']:
        own=row['organisms'][0]
        if own['authority']=='terminal':continue
        counts['active']+=1
        colors=np.array(own['sensory']['contrasts']);colored=colors[np.abs(colors)>1/3]
        counts['visible_color']+=int(len(colored)>0)
        counts['ambiguous_both_hues']+=int((colored>0).any() and (colored<0).any())
        counts['episodes']+=len(row['episode_starts']);counts['captures']+=len(own['fed_ids'])
        update=own.get('memory_update');mc=own['memory_credit']
        if update and update['credited_key_count']:
            reward=mc['reward'] if mc['reward'] is not None else own['net_energy']
            counts['positive_credit']+=int(reward>0);counts['negative_credit']+=int(reward<0)
            for e in mc['after']['entries']:
                if e['last_update_transition']==mc['after']['completed_transitions']:
                    credits[tuple(e['key'])]={'transition':row['step'],'reward':reward,'value':e['value'],'key':e['key']}
        al=own.get('action_learning')
        if not al:continue
        counts['eligible']+=1;counts['retrieval']+=int(al['retrieval'])
        neutral=al['draw']<.75;chosen=al['selected']=='approach';changed=neutral!=chosen
        counts['changed_proposal']+=int(changed)
        counts['changed_executed']+=int(changed and own['authority']=='proposal')
        counts['overridden_change']+=int(changed and own['authority']!='proposal')
        counts['reorientation']+=int(not chosen and own['authority']=='proposal')
        counts['realized_changed_turn']+=int(changed and not chosen and own['authority']=='proposal' and abs(own['body_motion']['rotation_rad'])>1e-6)
        counts['favorable_motion']+=int(changed and chosen and own['authority']=='proposal' and math.hypot(own['body_motion']['forward'],own['body_motion']['lateral'])>1e-6)
        key=tuple(al['key']);sign='positive' if al['value']>0 else 'negative'
        if al['retrieval'] and al['value']!=0 and key in credits and sign not in chains and credits[key]['transition']<row['step']:
            chains[sign]={'credit':credits[key],'retrieval_transition':row['step'],'retrieval':al,
                'authority':own['authority'],'issued':own['issued'],'motion':own['body_motion'],
                'captures':own['fed_ids'],'contact_requests':own['contact_requests']}
    return {'counts':counts,'first_later_chains':chains}


def bootstrap(c,cases):
    rng=run.seeded(c,c['analysis']['bootstrap_domain'],c['analysis']['bootstrap_seed'])
    groups=[np.array([i for i,x in enumerate(cases) if x['food_hue']==hue]) for hue in ('red','green')]
    return np.concatenate([rng.choice(g,(c['analysis']['bootstrap_resamples'],len(g)),replace=True) for g in groups],axis=1)


def estimate(values,draws):
    x=np.asarray(values,dtype=float);interval=np.quantile(x[draws].mean(axis=1),[.025,.975],method='linear')
    return {'mean':float(x.mean()),'ci95':[float(v) for v in interval]}


def analyze():
    c,m,f=run.verified_inputs();root=run.root_for(f);summaries=[];raw_hashes=[]
    for case,arms in run.bundles():
        summaries.append({'case_id':case['case_id'],'food_hue':case['food_hue'],
            'arms':{arm:{'autonomous':r['autonomous']['outcomes'],
                'conditioning':{sign:probe_summary(p,sign) for sign,p in r['conditioning'].items()},
                'mechanism':mechanism(r)} for arm,r in arms.items()}})
        for arm in arms:
            p=root/'checkpoints'/f'{case["case_id"]}_{arm}.json.gz'
            raw_hashes.append({'path':str(p),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
    draws=bootstrap(c,m['cases']);contrasts={};informative={};gates={}
    for sign in ('favorable','unfavorable'):
        direction=1 if sign=='favorable' else -1
        values=[direction*(s['arms']['L']['conditioning'][sign]['delta']-s['arms']['D']['conditioning'][sign]['delta']) for s in summaries]
        contrasts[sign]=estimate(values,draws)
        informative[sign]=sum(s['arms']['L']['conditioning'][sign]['informative'] for s in summaries)
        gates[sign]=contrasts[sign]['mean']>=.10 and contrasts[sign]['ci95'][0]>0 and informative[sign]>=24
    metrics=('R','captures','absorbed_energy','longest_capture_free','late_captures','survivor','moving')
    for comparator in ('R','D'):
        for metric in metrics:
            values=[s['arms']['L']['autonomous'][metric]-s['arms'][comparator]['autonomous'][metric] for s in summaries]
            contrasts[f'L-{comparator}/{metric}']=estimate(values,draws)
    arm_totals={arm:{metric:float(np.mean([s['arms'][arm]['autonomous'][metric] for s in summaries])) for metric in metrics} for arm in c['conditions']}
    late_fraction=float(np.mean([s['arms']['L']['autonomous']['late_captures']>0 for s in summaries]))
    activity={comparator:estimate([s['arms']['L']['autonomous']['moving']/max(1,s['arms']['L']['autonomous']['active'])-
        s['arms'][comparator]['autonomous']['moving']/max(1,s['arms'][comparator]['autonomous']['active']) for s in summaries],draws) for comparator in ('R','D')}
    gates['feeding_floor']=arm_totals['L']['survivor']>=.5 and late_fraction>=.5 and arm_totals['L']['captures']>=8
    gates['non_degradation']=all(contrasts[f'L-{a}/R']['ci95'][0]>=-.03 and contrasts[f'L-{a}/captures']['ci95'][0]>=-2
        and contrasts[f'L-{a}/survivor']['ci95'][0]>=-.10 and activity[a]['ci95'][0]>=-.10 for a in ('R','D'))
    gates['valid_evidence']=True
    result={'execution_commit':f['executable_commit'],'input_identity':f['input_identity'],
        'assigned_bundles':c['cases'],'completed_bundles':len(summaries),'arm_records':3*len(summaries),
        'contrasts':contrasts,'informative':informative,'arm_means':arm_totals,'late_feeder_fraction_L':late_fraction,
        'activity_contrasts':activity,'gates':gates,'feeding_prerequisite_closed':all(gates.values()),'cases':summaries,
        'mapping_strata':{hue:{sign:float(np.mean([(1 if sign=='favorable' else -1)*(s['arms']['L']['conditioning'][sign]['delta']-s['arms']['D']['conditioning'][sign]['delta']) for s in summaries if s['food_hue']==hue])) for sign in ('favorable','unfavorable')} for hue in ('red','green')}}
    run.atomic(root/'analysis.json',result);run.atomic(root/'raw_manifest.json',raw_hashes)
    report(result,root)
    return {k:v for k,v in result.items() if k not in ('cases','mapping_strata')}


def fmt(e):return f"{e['mean']:+.6f} [{e['ci95'][0]:+.6f}, {e['ci95'][1]:+.6f}]"


def report(a,root):
    lines=['# EXP-006 feeding and conditioning results','',
        'Local Windows execution; fixed prospective cohort; all assigned cases retained.',
        f"Execution snapshot: `{a['execution_commit']}`. Input identity: `{a['input_identity']}`.",
        f"Assigned/completed: {a['assigned_bundles']}/{a['completed_bundles']} independent bundles, {a['arm_records']} arm records; each has one 1,024-transition autonomous life and both controlled assays.",'',
        '**Decision: '+('bounded feeding prerequisite closed' if a['feeding_prerequisite_closed'] else 'feeding prerequisite remains open; migration remains blocked')+'.**','',
        'Intervals are nominal stratified paired whole-bundle percentile 95% intervals (20,000 resamples). Both learning effects, exposure, feeding floors, non-degradation and integrity must pass. This intersection decision does not imply simultaneous interval coverage.','',
        '| Conditioning endpoint | L minus D pre/post change, oriented toward improvement [95% CI] | Informative L bundles | Pass |',
        '| --- | --- | --- | --- |']
    for sign in ('favorable','unfavorable'):
        lines.append(f"| {sign} | {fmt(a['contrasts'][sign])} | {a['informative'][sign]}/32 | {a['gates'][sign]} |")
    lines+=['','| Sign / arm | Mean pre / post approach fractions (16 choices per phase per bundle) | Mean signed credited acquisition trials /16 |','| --- | --- | --- |']
    for sign in ('favorable','unfavorable'):
        for arm in ('R','L','D'):
            items=[s['arms'][arm]['conditioning'][sign] for s in a['cases']]
            lines.append(f"| {sign} / {arm} | {np.mean([x['pre'] for x in items]):.6f} / {np.mean([x['post'] for x in items]):.6f} | {np.mean([x['signed_credited_trials'] for x in items]):.3f} |")
    lines+=['','Controlled assays test a scene-cue/issued-approach contingency with actual capture or costly contact, followed by a consequence-free one-step transfer probe. Only acquired memory transfers between standardized trials. They do not establish semantic food recognition or unrestricted continuous-life conditioning.','',
        '| Arm | Mean reserve | Captures | Absorbed energy | Longest capture-free interval | Late captures | Survivors |',
        '| --- | --- | --- | --- | --- | --- | --- |']
    for arm,x in a['arm_means'].items():lines.append(f"| {arm} | {x['R']:.6f} | {x['captures']:.3f} | {x['absorbed_energy']:.6f} | {x['longest_capture_free']:.3f} | {x['late_captures']:.3f} | {round(x['survivor']*32)}/32 |")
    lines+=['','| Arm | No capture | No costly episode | No late capture | Exhausted |','| --- | --- | --- | --- | --- |']
    for arm in ('R','L','D'):
        lives=[s['arms'][arm]['autonomous'] for s in a['cases']]
        lines.append(f"| {arm} | {sum(x['captures']==0 for x in lives)}/32 | {sum(x['episodes']==0 for x in lives)}/32 | {sum(x['late_captures']==0 for x in lives)}/32 | {sum(not x['survivor'] for x in lives)}/32 |")
    lines+=['','| Paired autonomous contrast | Mean [95% CI] |','| --- | --- |']
    for name,value in a['contrasts'].items():
        if '/' in name:lines.append(f'| {name} | {fmt(value)} |')
    lines+=['',f"L late-feeder fraction: {a['late_feeder_fraction_L']:.3f}. Gate outcomes: `{a['gates']}`.",'',
        'The candidate combines scene-hue pooling, immediate non-metabolic signed credit, 64-transition retention and probabilistic action authority with a physical reorientation. R is inherited EXP-005 C+ in the new solitary world. D shares every candidate mechanism except associative acquisition/retrieval. The comparison cannot isolate these components.','',
        'Mixed-hue scenes abstain, coarse cue aliasing remains possible, and recovery can override proposed changes. A changed score alone, fewer contacts, exhaustion or immobility do not demonstrate learned avoidance. All conditioning pre/post rates, signed-credit trial counts, eligible exposure counts, realized reorientation counts, autonomous individual outcomes and first later retrieval chains are in analysis.json. No no-capture, no-contact, death or insufficient-exposure case is dropped.','',
        '## Mechanism denominators','',
        '| Arm | Active | Color exposed | Mixed hues | Eligible | Signed positive/negative credit | Retrieval | Changed proposal/executed/overridden | Changed realized turns | Changed favorable translations | Captures |','| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |']
    for arm in ('R','L','D'):
        counts={k:sum(s['arms'][arm]['mechanism']['counts'][k] for s in a['cases']) for k in a['cases'][0]['arms'][arm]['mechanism']['counts']}
        lines.append(f"| {arm} | {counts['active']} | {counts['visible_color']} | {counts['ambiguous_both_hues']} | {counts['eligible']} | {counts['positive_credit']}/{counts['negative_credit']} | {counts['retrieval']} | {counts['changed_proposal']}/{counts['changed_executed']}/{counts['overridden_change']} | {counts['realized_changed_turn']} | {counts['favorable_motion']} | {counts['captures']} |")
    lines+=['','Reference action-alternative counts are zero because R has no candidate reorientation selector; its full chromatic candidate retrieval/credit traces remain in raw records. Conditional movement counts use changed executed commands as their denominator; exposure/retrieval counts use eligible transitions, and signed credit counts use active transitions.','',
        '## Local artifacts and reproduction','',f'Report: `{run.HERE / "RESULTS.md"}`',f'Playback: `{root / "playback.html"}`',f'Checkpoints: `{root / "checkpoints"}`',f'Analysis: `{root / "analysis.json"}`',f'Raw compressed-file hashes: `{root / "raw_manifest.json"}`','',
        '```powershell','Set-Location C:\\seed-world-model',
        'python v0_4/experiments/exp_006_feeding_conditioning/run.py --evaluate --workers 2',
        'python v0_4/experiments/exp_006_feeding_conditioning/run.py --validate --analyze --render','```','',
        'The evaluation command resumes compatible complete arm checkpoints. Interrupted partial arms restart from their fixed seeds. Never prepare or reseal an executed cohort. No remote simulation was used. See ENGINEERING.md and the execution seal for prospective checks and source/runtime provenance.']
    (run.HERE/'RESULTS.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
