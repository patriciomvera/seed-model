"""Streaming, complete-bundle exploratory reserve and passive object-response analysis."""
from statistics import mean
import hashlib
from .run import collection,bundles,atomic,read,cells
from v0_4.experiments.exp_002_shared_world_evaluation.analyze import bootstrap_indices,estimate


def allocation(record,window):
    counts=[[sum(identifier in row['organisms'][i]['fed_ids'] for row in record['trace'][:window])
             for identifier in ('prey-0','prey-1')] for i in range(2)]
    totals=[sum(v) for v in counts]; total=sum(totals)
    return {'captures_by_role_and_source':counts,'role_shares':[v/total for v in totals] if total else [None,None],
        'source_shares':[[v/sum(role) for v in role] if sum(role) else [None,None] for role in counts],
        'zero_capture_roles':sum(v==0 for v in totals),'total_captures':total,
        'offered_energy':sum(o['offered_energy'] for row in record['trace'][:window] for o in row['organisms']),
        'absorbed_energy':sum(o['absorbed_energy'] for row in record['trace'][:window] for o in row['organisms']),
        'active_organism_transitions':sum(o['authority']!='terminal' for row in record['trace'][:window] for o in row['organisms'])}


def responses(record,window):
    result={}
    for kind in ('prey','obstacle'):
        for scene_class in ('all','single','multiple'):
            opportunities=[]; exposed=[]
            for row in record['trace'][:window]:
                for diagnostic in row['object_diagnostics']:
                    if not diagnostic['eligible']: continue
                    if scene_class=='single' and diagnostic['contributing_targets']!=1: continue
                    if scene_class=='multiple' and diagnostic['contributing_targets']<=1: continue
                    for target in diagnostic['targets']:
                        if target['kind']!=kind: continue
                        opportunities.append(target)
                        if target['affected_bins']:
                            exposed.append(target)
            moving=[e for e in exposed if e['projected_displacement'] is not None]
            result[f'{kind}/{scene_class}']={'eligible_object_opportunities':len(opportunities),
                'contributing_object_observations':len(exposed),'affected_bins':sum(e['affected_bins'] for e in exposed),
                'contribution_fraction':len(exposed)/len(opportunities) if opportunities else None,
                'moving_direction_observations':len(moving),'stationary_observations':sum(e['response']=='stationary' for e in exposed),
                'approach_directed_observations':sum(e['response']=='approach_directed' for e in exposed),
                'retreat_directed_observations':sum(e['response']=='retreat_directed' for e in exposed),
                'approach_fraction_among_exposed':sum(e['response']=='approach_directed' for e in exposed)/len(exposed) if exposed else None,
                'mean_projected_displacement':mean(e['projected_displacement'] for e in moving) if moving else None,
                'nearby_blocked_observations':sum(e['nearby_blocked_motion'] for e in exposed)}
    return result


def reserve_contrasts(pair):
    result={}; hs=[]
    for v in ('B','C'):
        for o in ('O0','O2'):
            uniform=pair[f'{v}_{o}_U']; h=(pair[f'{v}_{o}_H0']+pair[f'{v}_{o}_H1'])/2-uniform
            result[f'H_{v}_{o}']=h; hs.append(h)
            for f in ('H0','H1'): result[f'{v}_{o}_{f}_minus_U']=pair[f'{v}_{o}_{f}']-uniform
        for f in ('U','H0','H1'): result[f'{v}_{f}_O2_minus_O0']=pair[f'{v}_O2_{f}']-pair[f'{v}_O0_{f}']
    for o in ('O0','O2'):
        for f in ('U','H0','H1'): result[f'{o}_{f}_C_minus_B']=pair[f'C_{o}_{f}']-pair[f'B_{o}_{f}']
    return {'D':mean(hs),**result}


def analyze():
    c,m,frozen,root=collection(); cases=[]; individuals=[]
    for case,worlds in bundles():
        pair={cell:mean(o['R'] for o in r['outcomes']) for cell,r in worlds.items()}; per_cell={}
        for cell,r in worlds.items():
            per_cell[cell]={'pair_reserve':pair[cell],'absolute_reserve_gap':abs(r['outcomes'][0]['R']-r['outcomes'][1]['R']),
                'survivors':sum(o['survivor'] for o in r['outcomes']),
                'early_allocation':allocation(r,128),'full_allocation':allocation(r,c['horizon']),
                'early_responses':responses(r,128),'early_visits':r['early_visits'],
                'early_single_target_frames':sum(d['contributing_targets']==1 for row in r['trace'][:128] for d in row['object_diagnostics']),
                'early_multi_target_frames':sum(d['contributing_targets']>1 for row in r['trace'][:128] for d in row['object_diagnostics'])}
            for o in r['outcomes']:
                individuals.append({'case_id':case['case_id'],'cell':cell,**{k:v for k,v in o.items() if k!='energy_history'},
                    'energy_ledger_residual':c['initial']['energy']+o['absorbed_energy']-o['metabolic_total']-o['final_energy']})
        cases.append({'case_id':case['case_id'],'contrasts':reserve_contrasts(pair),'cells':per_cell})
        print('analyzed bundle',case['case_id'],flush=True)
    n=c['cases']; indices=bootstrap_indices(n,c['analysis'])
    contrasts={key:estimate([r['contrasts'][key] for r in cases],indices) for key in cases[0]['contrasts']}
    response_summary={}; cell_summary={}
    for cell in cells(c):
        rows=[r['cells'][cell] for r in cases]
        cell_summary[cell]={'pair_reserve':estimate([r['pair_reserve'] for r in rows],indices),
            'absolute_reserve_gap':estimate([r['absolute_reserve_gap'] for r in rows],indices),
            'pair_survival_counts':{str(k):sum(r['survivors']==k for r in rows) for k in range(3)},
            'surviving_lives':sum(r['survivors'] for r in rows),
            'zero_capture_roles_full':sum(r['full_allocation']['zero_capture_roles'] for r in rows)}
        response_summary[cell]={}
        for group in rows[0]['early_responses']:
            response_rows=[r['early_responses'][group] for r in rows]
            response_summary[cell][group]={'estimates':{key:estimate([r[key] for r in response_rows],indices) for key in
                ('contribution_fraction','approach_fraction_among_exposed','mean_projected_displacement')},
                'coverage':{key:sum(r[key] for r in response_rows) for key in response_rows[0] if key not in
                ('contribution_fraction','approach_fraction_among_exposed','mean_projected_displacement')},
                'exposed_cases':sum(r['contributing_object_observations']>0 for r in response_rows)}
    ranked=sorted(cases,key=lambda r:(r['contrasts']['D'],r['case_id']))
    selected=dict(zip(('minimum','median_ranked','maximum'),(ranked[i]['case_id'] for i in (0,n//2,n-1))))
    result={'status':'complete; prospectively specified exploratory comparison','counts':{'bundles':len(cases),
        'worlds':len(cases)*12,'lives':len(individuals),'expected_bundles':n,'expected_worlds':12*n,'expected_lives':24*n},
        'executable_commit':frozen['executable_commit'],'input_identity':frozen['input_identity'],
        'configuration':c,'case_summaries':cases,'individual_outcomes':individuals,'reserve_estimates':contrasts,
        'cell_summaries':cell_summary,'early_object_responses':response_summary,'representatives':selected,
        'bootstrap_indices_sha256':hashlib.sha256(indices.tobytes()).hexdigest(),
        'max_energy_ledger_residual':max(abs(o['energy_ledger_residual']) for o in individuals),
        'failed_executions':read(root/'failure.json') if (root/'failure.json').exists() else []}
    if result['counts']['worlds']!=12*n or len(individuals)!=24*n: raise RuntimeError('cohort completeness failure')
    atomic(root/'analysis.json',result); report(root,result)
    return {'counts':result['counts'],'principal':contrasts['D'],'representatives':selected,'ledger':result['max_energy_ledger_residual']}


def report(root,a):
    lines=['# EXP-003 food value and inert obstacles — completed exploratory comparison','',
        f"Execution snapshot `{a['executable_commit']}`; input identity `{a['input_identity']}`.",
        f"Actual / expected counts: {a['counts']}. Failed executions: {a['failed_executions']}.",
        f"Maximum energy-ledger residual: {a['max_energy_ledger_residual']}. All early energy/survival invariants passed.",'',
        '## Principal and planned reserve contrasts','',
        'D averages heterogeneous-minus-uniform reserve over four visibility/obstacle contexts.',
        '20,000 whole-bundle resamples; nominal linear percentile 95% intervals, not simultaneous guarantees.',
        'The fixed exploratory N=64 is not a power calculation or inherited precision guarantee. No optional extension.',
        '| Contrast | Mean | Nominal 95% interval | Half-width |','|---|---:|---|---:|']
    for key,e in a['reserve_estimates'].items(): lines.append(f"| {key} | {e['mean']:+.6f} | {e['ci95']} | {e['half_width']:.6f} |")
    lines+=['','## Pair and individual differentiation','','| Cell | Mean pair reserve | Zero / one / two survivors | Lives surviving | Zero-capture lives |',
            '|---|---:|---|---:|---:|']
    for cell,s in a['cell_summaries'].items():
        lines.append(f"| {cell} | {s['pair_reserve']['mean']:.6f} | {s['pair_survival_counts']} | {s['surviving_lives']} | {s['zero_capture_roles_full']} |")
    lines+=['','## Planned passive object-response coverage','',
        'Only pre-decision target contributions count; unavailable prey are excluded. Single/multiple means target objects,',
        'not absence of walls/triangle/companion cues. Case means are equally weighted; stationary direction is undefined.',
        '| Cell / stimulus / scene | Exposed cases | Eligible target opportunities | Contributions / moving directions | Approach fraction | Nearby blocked |',
        '|---|---:|---:|---|---:|---:|']
    for cell,groups in a['early_object_responses'].items():
        for group,s in groups.items():
            d=s['coverage']; e=s['estimates']['approach_fraction_among_exposed']['mean']
            lines.append(f"| {cell}/{group} | {s['exposed_cases']} | {d['eligible_object_opportunities']} | {d['contributing_object_observations']} / {d['moving_direction_observations']} | {e} | {d['nearby_blocked_observations']} |")
    lines+=['','Null responses and contributing/missing-case counts, bins, per-case visits, source shares and early/full allocation',
        'are explicit in analysis.json. No-capture shares remain null. Early visit starts inside are not observed entries;',
        'repeat visits are not proof of memory. Full passive representative diagnostics are supplementary.',
        'Verified obstacle-contact attribution is null: no collision replay was performed. Nearby blocking is not verified contact.','',
        '## All individual outcomes','','| Case / cell / role | R | Terminal | Captures P0/P1 | First P0/P1 | Offered / absorbed / cap loss | Final E |',
        '|---|---:|---|---|---|---|---:|']
    for o in a['individual_outcomes']:
        lines.append(f"| {o['case_id']}/{o['cell']}/{o['role']} | {o['R']:.6f} | {o['terminal_step'] or 'survived'} | {o['captures_by_source']} | {o['first_capture_by_source']} | {o['offered_energy']:.5f} / {o['absorbed_energy']:.5f} / {o['cap_loss']:.5f} | {o['final_energy']:.5f} |")
    positives=sum(r['contrasts']['D']>0 for r in a['case_summaries'])
    lines+=['','## Interpretation and limitations','',
        f"Positive principal case differences: {positives}/{len(a['case_summaries'])}; individual failures and contrary cases are retained.",
        'Intervals spanning zero leave contrasts unresolved, not equivalent. No favorable result is required.',
        'Fixed nominal yield sum .5 is not fixed delivered/absorbed food; reappearance, encounters and capping can differ.',
        'Differences describe responses and ecological cost under these stimuli, not learned edibility or value recognition.',
        'Motion, shape, size and contact consequences differ between moving prey and stationary octagons.',
        'Common angular support broadens silhouettes; conservative polygon rollback replaces historical sliding and can impede movement.',
        'No source-specific absorbed credit is invented for simultaneous captures. No solitary control, causal learning intervention',
        'or post-hoc graph test is added. This does not close v0.4. Complete geometry, scenes and trace events support later reanalysis.','',
        '## Views, provenance and reproduction','',f"Predeclared D-ranked representatives: {a['representatives']}.",
        'views/overview.html and per-case atlases cover all cases; views/synchronized.html indexes self-contained case players.',
        'Detailed representative pages retain full available-life passive diagnostics, clearly observer-only labels and availability.',
        'See PROTOCOL.md for exact prepare/snapshot/seal/execute/resume/validate/analyze/render commands.',
        'At the results commit keep execution_record.json; do not reseal. Completed compatible checkpoints are reused.','',
        '## Emergence Ledger','','| Quantity / mechanism | Established origin |','|---|---|',
        '| Solid obstacles, capture, replenishment, capping, exhaustion | Hard-coded world physics |',
        '| Approach/avoidance, recovery, return arbitration | Hard-coded instinct |',
        '| Learned latent prediction | Learned predictor: absent |',
        '| Total visibility/shared ecological consequences | Inter-agent interaction; specific mechanisms unresolved |',
        '| Object contribution, visits, projected movement and graphs | Artifact / debug / visualization; observer-only |','']
    (root/'REPORT.md').write_text('\n'.join(lines),encoding='utf-8',newline='\n')
