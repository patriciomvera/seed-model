"""Frozen onset fractions; case/role denominators and retrieval remain separate."""
import hashlib
import numpy as np
from . import run
from v0_4.experiments.exp_007_dyadic_competition.analyze import csv_write


def fraction(n,d): return n/d if d else None


def estimate(counts,draws):
    x=np.asarray(counts,dtype=float);n=x[:,0].sum();d=x[:,1].sum()
    sampled=x[draws].sum(axis=1);valid=sampled[:,1]>0
    ci=np.quantile(sampled[valid,0]/sampled[valid,1],[.025,.975],method='linear').tolist() if valid.any() else [None,None]
    return {'changed':int(n),'encounters':int(d),'fraction':fraction(n,d),'ci95':ci,
        'bootstrap_defined':int(valid.sum()),'cases_with_encounters':int((x[:,1]>0).sum()),
        'equal_qualifying_case_mean':float(np.mean(x[x[:,1]>0,0]/x[x[:,1]>0,1])) if d else None}


def event_row(case,arm,e):
    x=e['metrics']['visibility'];v=x['visible'];h=x['hidden'];f=e['food_occlusion']
    return {'label':run.LABEL,'case_id':case['case_id'],'food_hue':case['food_hue'],'arm':arm,'role':e['role'],'step':e['step'],
        **f,'issued_changed':x['changed_issued_steering'],'issued_difference_rad':x['issued_angle_difference_rad'],
        'direction':x['direction'],'peer_pre_bearing_rad':x['peer_bearing_rad'],
        'actual_rotation_changed':x['changed_actual_rotation'],'actual_rotation_difference_rad':x['actual_rotation_difference_rad'],
        **{name+'/'+k:value[k] for name,value in [('visible',v),('hidden',h)] for k in
            ('authority','recovery_override','return_override','wall_interference','same_step_peer_contact','actual_rotation_rad','body_rotated')},
        'visible_issued_turn_rad':v['issued'][0],'hidden_issued_turn_rad':h['issued'][0],
        'retrieval_visible_eligible':v['action_learning'] is not None,'retrieval_hidden_eligible':h['action_learning'] is not None,
        'retrieval_visible_changed':e['metrics'].get('retrieval_visible',{}).get('changed_issued_steering'),
        'retrieval_hidden_changed':e['metrics'].get('retrieval_hidden',{}).get('changed_issued_steering')}


def analyze():
    c,m,f=run.verified_inputs();root=run.root_for(f);cases=[];individuals=[];events=[];hashes=[];records={}
    for case,arms in run.bundles():
        for arm in run.ARMS:
            r=arms[arm]['C'];records[(case['case_id'],arm)]=r;es=r['encounters']
            events.extend(event_row(case,arm,e) for e in es)
            for o in r['outcomes']:
                individuals.append({'label':run.LABEL,'case_id':case['case_id'],'arm':arm,'food_hue':case['food_hue'],
                    **{k:v for k,v in o.items() if k!='windows'}})
            for role in (0,1,2):
                subset=es if role==0 else [e for e in es if e['role']==role]
                changes=sum(e['metrics']['visibility']['changed_issued_steering'] for e in subset)
                row={'label':run.LABEL,'case_id':case['case_id'],'food_hue':case['food_hue'],'arm':arm,'role':'both' if role==0 else role,
                    'encounters':len(subset),'changed_issued':changes,'fraction':fraction(changes,len(subset)),
                    'toward':sum(e['metrics']['visibility']['direction']=='toward' for e in subset),
                    'away':sum(e['metrics']['visibility']['direction']=='away' for e in subset),
                    'equal':sum(e['metrics']['visibility']['direction']=='equal' for e in subset),
                    'changed_actual_rotation':sum(e['metrics']['visibility']['changed_actual_rotation'] for e in subset),
                    'masked_food':sum(e['food_occlusion']['masked_food'] for e in subset),
                    'raw_visibility_onsets':sum(s['onset'] for row in r['trace'] for s in row['encounter_screen'] if role==0 or s['role']==role),
                    'excluded_start_contact':sum(s['onset'] and s['both_alive_at_start'] and s['start_contact'] for row in r['trace'] for s in row['encounter_screen'] if role==0 or s['role']==role)}
                cases.append(row)
            p=root/'checkpoints'/f'{case["case_id"]}_{arm}.json.gz'
            hashes.append({'path':str(p),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
    rng=np.random.default_rng(run.original.seed(c,'analysis','bootstrap',c['analysis']['bootstrap_seed']))
    draws=np.concatenate([rng.choice([i for i,x in enumerate(m['cases']) if x['food_hue']==h],size=(20000,8),replace=True) for h in ('red','green')],axis=1)
    summary={}
    for arm in run.ARMS:
        pairs=[(case,records[(case['case_id'],arm)]) for case in m['cases']]
        all_events=[e for _,r in pairs for e in r['encounters']]
        def est(predicate=lambda e:True,metric='visibility',eligible=None):
            rows=[]
            for _,r in pairs:
                es=[e for e in r['encounters'] if predicate(e) and (eligible is None or e['metrics'][metric]['visible']['action_learning'] is not None)]
                rows.append((sum(e['metrics'][metric]['changed_issued_steering'] for e in es),len(es)))
            return estimate(rows,draws)
        lives=[o for o in individuals if o['arm']==arm]
        s={'primary':est(),'food_masked':est(lambda e:e['food_occlusion']['masked_food']),
            'food_not_masked':est(lambda e:not e['food_occlusion']['masked_food']),
            'qualifying_roles':sum(any(e['role']==role for e in r['encounters']) for _,r in pairs for role in (1,2)),
            'roles_assigned':32,'cases_assigned':16,'no_encounter_cases':[case['case_id'] for case,r in pairs if not r['encounters']],
            'toward':sum(e['metrics']['visibility']['direction']=='toward' for e in all_events),
            'away':sum(e['metrics']['visibility']['direction']=='away' for e in all_events),
            'equal':sum(e['metrics']['visibility']['direction']=='equal' for e in all_events),
            'changed_actual_rotation':sum(e['metrics']['visibility']['changed_actual_rotation'] for e in all_events),
            'branch_counts':{name:{k:sum(e['metrics']['visibility'][name][k] for e in all_events) for k in
                ('body_rotated','recovery_override','return_override','wall_interference','same_step_peer_contact')} for name in ('visible','hidden')},
            'captures':sum(o['captures'] for o in lives),'survivors':sum(o['survivor'] for o in lives),
            'mean_R':float(np.mean([o['R'] for o in lives])),
            'zero_one_two_survivors':[sum(sum(o['survivor'] for o in r['outcomes'])==n for _,r in pairs) for n in (0,1,2)],
            'negative_credited_updates':sum(bool(o.get('memory_update') and o['memory_update']['credited_key_count'] and o['memory_update']['reward']<-1e-6) for _,r in pairs for row in r['trace'] for o in row['organisms']),
            'static_charges':sum(o['contact_applied'] for o in lives)}
        if arm=='L':
            s.update(visibility_zero_value=est(metric='visibility_zero_value'),
                retrieval_visible=est(metric='retrieval_visible',eligible=True),retrieval_hidden=est(metric='retrieval_hidden',eligible=True))
            s['retrieval_choice_counts']={}
            for scene in ('visible','hidden'):
                eligible=[e['metrics']['retrieval_'+scene] for e in all_events if e['metrics']['retrieval_'+scene]['visible']['action_learning'] is not None]
                s['retrieval_choice_counts'][scene]={'eligible':len(eligible),
                    'retrieval_hits':sum(x['visible']['action_learning']['retrieval'] for x in eligible),
                    'nonzero_values':sum(abs(x['visible']['action_learning']['value'])>1e-12 for x in eligible),
                    'changed_selected_alternative':sum(x['visible']['action_learning']['selected']!=x['hidden']['action_learning']['selected'] for x in eligible),
                    'changed_issued_steering':sum(x['changed_issued_steering'] for x in eligible)}
        summary[arm]=s
    result={'label':run.LABEL,'freeze_commit':f['freeze_commit'],'input_identity':f['input_identity'],
        'cases':16,'base_worlds':32,'individual_lives':64,'summary':summary,'case_role_counts':cases,'events':events,
        'bootstrap_draw_sha256':run.sha(draws.tolist()),'bootstrap_shape':list(draws.shape)}
    run.atomic(root/'analysis.json',result);run.atomic(root/'raw_manifest.json',{'label':run.LABEL,'files':hashes})
    np.savez_compressed(root/'bootstrap_draws.npz',draws=draws)
    csv_write(run.HERE/'CASE_COUNTS.csv',[x for x in cases if x['role']=='both'])
    csv_write(run.HERE/'ROLE_COUNTS.csv',[x for x in cases if x['role']!='both'])
    csv_write(run.HERE/'INDIVIDUALS.csv',individuals)
    if events: csv_write(run.HERE/'ENCOUNTERS.csv',events)
    else: (run.HERE/'ENCOUNTERS.csv').write_bytes(b'label,case_id,arm,role,step\n')
    report(result,root)
    print(run.LABEL,'analysis',summary,flush=True)


def fmt(x):
    if x['fraction'] is None: return f"no estimate (0/{x['encounters']} encounters)"
    return f"{x['changed']}/{x['encounters']} = {x['fraction']:.6f} [{x['ci95'][0]:.6f}, {x['ci95'][1]:.6f}]"


def report(a,root):
    lines=['# '+run.LABEL,'','Part B of EXP-007. New obstacle-free lives on the original assignments; completed EXP-007 remains read-only. Fixed local cohort: 16 cases, 32 base worlds, 64 individual lives, horizon 1,024. Only the ordinary visible base advances. Counterfactuals are discarded one-step branches.','',
        '## Immediate visual steering','',
        'Primary: fraction of qualifying onset observations with an absolute wrapped difference in issued steering above 1e-6 rad. Both bodies are alive and not geometrically contacting at the start. Onsets include birth and are never selected using their next-step outcome. Zero encounters means no estimate. Intervals are nominal 95% whole-case bootstrap intervals, stratified by mapping, conditional on nonzero sampled exposure; all assigned case rows, including empty ones, are retained.','',
        '| Arm | Primary changed/encounters [95% interval] | Qualifying cases/16 | Qualifying roles/32 | Toward / away / equal | Changed actual rotation |','| --- | --- | --- | --- | --- | --- |']
    for arm,s in a['summary'].items():
        lines.append(f"| {arm} | {fmt(s['primary'])} | {s['primary']['cases_with_encounters']}/16 | {s['qualifying_roles']}/32 | {s['toward']} / {s['away']} / {s['equal']} | {s['changed_actual_rotation']} |")
    lines+=['','Toward/away compares absolute residual bearing to the peer’s fixed pre-step center after each issued turn. It does not use future peer positions. Actual rotation is recorded separately from the issued command; contact and wall rollback can limit it. L and D encounter sets can differ, so their fractions do not isolate an effect of associative learning.','',
        '## Food occlusion and retrieval','', '| Arm / readout | Changed/eligible observations [95% interval] |','| --- | --- |']
    for arm,s in a['summary'].items():
        for name in ('food_masked','food_not_masked','visibility_zero_value','retrieval_visible','retrieval_hidden'):
            if name in s: lines.append(f'| {arm} / {name} | {fmt(s[name])} |')
    lines+=['','Food masking means an aligned eye/bin won by the visible peer becomes a prey surface in the hidden re-render. Both total food-bin counts and newly revealed bins are retained. Hiding removes the peer only from the focal sensor, revealing the background; physical bodies and the peer action remain.','',
        'The L zero-value comparison preserves memory and the same eligible-choice draw, setting retrieved value to zero for rescoring. Retrieval rows use eligible-choice denominators; visibility rows use all qualifying onsets. No memory wipe or base update is involved. A neutral peer supplies no signed hue key by itself. Removing costly obstacles also removes that source of adverse reinforcement.','',
        'L eligible-choice diagnostics (selection changes can be overridden before issue): `'+str(a['summary']['L']['retrieval_choice_counts'])+'`.','',
        '## Overrides and physical consequences','', '| Arm/branch | Body rotated | Recovery override | Return override | Wall interference | Same-step peer contact |','| --- | --- | --- | --- | --- | --- |']
    for arm,s in a['summary'].items():
        for name,b in s['branch_counts'].items(): lines.append('| '+arm+'/'+name+' | '+' | '.join(str(b[k]) for k in ('body_rotated','recovery_override','return_override','wall_interference','same_step_peer_contact'))+' |')
    lines+=['','These counts refer to qualifying focal onset observations. Same-step contact is not an exclusion criterion. Event rows retain issued angles, actual rotation and both branch flags. No static-object surface, collision or charge is present; boundary walls and original peer physics remain.','',
        '## Lives and complete case evidence','', '| Arm | Captures | Survivors /32 | 0/1/2 survivors per dyad | Mean reserve | Negative credited updates | Static charges | No-encounter cases |','| --- | --- | --- | --- | --- | --- | --- | --- |']
    for arm,s in a['summary'].items(): lines.append(f"| {arm} | {s['captures']} | {s['survivors']}/32 | {s['zero_one_two_survivors']} | {s['mean_R']:.6f} | {s['negative_credited_updates']} | {s['static_charges']} | {', '.join(s['no_encounter_cases']) or 'none'} |")
    lines+=['','Survival and captures describe the lives and are not the test of visual steering. CASE_COUNTS.csv retains all 32 case/arm rows, ROLE_COUNTS.csv all 64 assigned roles, INDIVIDUALS.csv all 64 lives, and ENCOUNTERS.csv every qualifying onset. Raw visibility onsets and contact exclusions are listed even when no onset qualifies.','',
        '| Case | Arm | Qualifying onsets | Changed issued | Fraction | Toward / away / equal | Food masked |','| --- | --- | --- | --- | --- | --- | --- |']
    for x in a['case_role_counts']:
        if x['role']=='both': lines.append(f"| {x['case_id']} | {x['arm']} | {x['encounters']} | {x['changed_issued']} | {x['fraction']} | {x['toward']} / {x['away']} / {x['equal']} | {x['masked_food']} |")
    lines+=['','## Reproduction and limits','',f"Freeze `{a['freeze_commit']}`; input identity `{a['input_identity']}`.",
        'Playback starts at 008 for illustration, with every case and both arms selectable. It shows the common snapshot followed by visible and hidden one-step outcomes, both larvae in each panel, focal role and food occlusion. A case with no qualifying encounter explicitly says so. Full-life L/D playback is separate within the same viewer; the encounter branches are not independently evolving trajectories. Trails default off.','',
        'A response establishes only an immediate effect of seeing a body or losing sight of prey. It does not establish peer recognition, intentional pursuit, a bite, or the absence of such behaviors in other circumstances. These reused assignments are not an independent replication of EXP-007. No migration, tuning, sweep, additional cohort or remote simulation was used.','',
        '```powershell',"Set-Location 'C:\\seed-world-model'",
        'python -m v0_4.experiments.exp_007b_peer_visibility.run --evaluate --workers 2 --validate --analyze --render',
        f"Start-Process '{root/'playback.html'}'",'```','',
        'Do not prepare or reseal completed EXP-007 or EXP-007B. Large checkpoints and playback remain local with committed hash manifests.']
    (run.HERE/'RESULTS.md').write_bytes(('\n'.join(lines)+'\n').encode('utf-8'))
