"""EXP-007: fixed exploratory whole-bundle paired estimators and individual readouts."""
import csv
import hashlib
import io
import numpy as np
from . import run,observer

METRICS=('R','captures','absorbed_energy','longest_capture_free','late_captures','survivor','moving_rate','absolute_capture_difference')
COMPARISONS=(('P','S'),('B','P'),('C','B'),('C','S'))


def combined(arm):
    result={mode:{**observer.world_summary(arm[mode])['role_mean'],
                  'absolute_capture_difference':observer.world_summary(arm[mode])['absolute_capture_difference']} for mode in ('P','B','C')}
    solos=[arm['S1']['outcomes'][0],arm['S2']['outcomes'][0]]
    result['S']={k:sum(float(o[k]) for o in solos)/2 for k in METRICS if k!='absolute_capture_difference'}
    result['S']['absolute_capture_difference']=abs(solos[0]['captures']-solos[1]['captures'])
    return result


def bootstrap(c,cases):
    rng=np.random.default_rng(run.seed(c,'analysis','bootstrap',c['analysis']['bootstrap_seed']))
    return np.concatenate([rng.choice([i for i,case in enumerate(cases) if case['food_hue']==hue],
        size=(c['analysis']['bootstrap_resamples'],8),replace=True) for hue in ('red','green')],axis=1)


def estimate(values,draws):
    x=np.asarray(values,dtype=float);lo,hi=np.quantile(x[draws].mean(axis=1),[.025,.975],method='linear')
    return {'mean':float(x.mean()),'ci95':[float(lo),float(hi)],'n_bundles':len(x)}


def csv_write(path,rows):
    text=io.StringIO(newline='');writer=csv.DictWriter(text,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
    path.write_bytes(text.getvalue().encode('utf-8'))


def analyze():
    c,m,f=run.verified_inputs();root=run.root_for(f);cases=[];individuals=[];worlds=[];hashes=[]
    for case,arms in run.bundles():
        values={arm:combined(arms[arm]) for arm in run.ARMS};case_row={'case_id':case['case_id'],'food_hue':case['food_hue'],'role_1_side':case['role_1_side'],'arms':values}
        cases.append(case_row)
        for arm in run.ARMS:
            for mode in run.MODES:
                r=arms[arm][mode];summary=observer.world_summary(r)
                worlds.append({'case_id':case['case_id'],'food_hue':case['food_hue'],'arm':arm,'mode':mode,'summary':summary,
                    'individual_outcomes':r['outcomes']})
                for o in r['outcomes']:
                    individuals.append({'label':run.LABEL,'case_id':case['case_id'],'food_hue':case['food_hue'],'arm':arm,'mode':mode,
                        'role':o['role'],'starting_side':case['role_1_side'] if o['role']==1 else ('right' if case['role_1_side']=='left' else 'left'),
                        **{k:o[k] for k in ('R','captures','absorbed_energy','longest_capture_free','late_captures','survivor','terminal_step','active_transitions','early_survivor','moving_rate','partner_death','final_energy','metabolic_applied','contact_applied','cap_loss')},
                        'early_active_coverage':o['windows']['early']['active_transitions'],'windows':o['windows']})
                p=root/'checkpoints'/f'{case["case_id"]}_{arm}_{mode}.json.gz'
                hashes.append({'path':str(p),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
    draws=bootstrap(c,m['cases']);contrasts={};paired=[]
    for arm in run.ARMS:
        for high,low in COMPARISONS:
            for metric in METRICS:
                key=f'{arm}/{high}-{low}/{metric}'
                contrasts[key]=estimate([x['arms'][arm][high][metric]-x['arms'][arm][low][metric] for x in cases],draws)
    for metric in METRICS:
        contrasts[f'interaction/{metric}']=estimate([(x['arms']['L']['C'][metric]-x['arms']['L']['S'][metric])-
             (x['arms']['D']['C'][metric]-x['arms']['D']['S'][metric]) for x in cases],draws)
    for x in cases:
        row={'label':run.LABEL,'case_id':x['case_id'],'food_hue':x['food_hue'],'role_1_side':x['role_1_side']}
        for arm in run.ARMS:
            for high,low in COMPARISONS:
                for metric in METRICS:row[f'{arm}/{high}-{low}/{metric}']=x['arms'][arm][high][metric]-x['arms'][arm][low][metric]
        for metric in METRICS:row[f'interaction/{metric}']=row[f'L/C-S/{metric}']-row[f'D/C-S/{metric}']
        paired.append(row)
    means={arm:{mode:{metric:float(np.mean([x['arms'][arm][mode][metric] for x in cases])) for metric in METRICS} for mode in ('S','P','B','C')} for arm in run.ARMS}
    survival={};resources={};exposures={}
    for arm in run.ARMS:
        for mode in ('S','P','B','C'):
            key=arm+'/'+mode
            lives=[x for x in individuals if x['arm']==arm and (x['mode'] in ('S1','S2') if mode=='S' else x['mode']==mode)]
            pair_survivors=[sum(x['survivor'] for x in lives if x['case_id']==case['case_id']) for case in m['cases']]
            survival[key]={'zero_one_two':[pair_survivors.count(n) for n in (0,1,2)],
                'by_role':{str(role):{'assigned':16,'survivors':sum(o['survivor'] for o in lives if o['role']==role),
                    'early_survivors':sum(o['early_survivor'] for o in lives if o['role']==role),
                    'early_coverage_transitions':sum(o['early_active_coverage'] for o in lives if o['role']==role)} for role in (1,2)}}
            for window in ('all','early','joint_alive','before_partner_death','after_partner_death'):
                contributing=[o['windows'][window] for o in lives if o['windows'][window]['active_transitions']]
                exposures[key+'/'+window]={'contributing_lives':len(contributing),'missing_lives':len(lives)-len(contributing),
                    'active_transitions':sum(o['active_transitions'] for o in contributing),
                    'counts':{name:sum(o['counts'][name] for o in contributing) for name in lives[0]['windows'][window]['counts']},
                    'equal_life_mean_rates':{name:float(np.mean([o['per_100_active'][name] for o in contributing])) if contributing else None for name in lives[0]['windows'][window]['counts']}}
            selected=[w for w in worlds if w['arm']==arm and (w['mode'] in ('S1','S2') if mode=='S' else w['mode']==mode)]
            joint=sum(w['summary']['joint_alive_transitions'] for w in selected)
            contests=sum(w['summary']['contests'] for w in selected)
            resources[key]={'worlds':len(selected),'observed_simultaneous_contests':contests,'joint_alive_world_transitions':joint,
                'contests_per_100_joint_alive':100*contests/joint if joint else None,
                'replenishments':sum(w['summary']['replenishments'] for w in selected),
                'mean_unavailable_prey_transitions_per_world':float(np.mean([sum(w['summary']['unavailable_prey_transitions'].values()) for w in selected]))}
    result={'label':run.LABEL,'freeze_commit':f['freeze_commit'],'input_identity':f['input_identity'],
        'assigned_bundles':16,'completed_bundles':len(cases),'worlds':len(worlds),'individual_lives':len(individuals),
        'primary':'L/C-S/R','contrasts':contrasts,'condition_means':means,'survival':survival,'resources':resources,
        'exposure_windows':exposures,'cases':cases,'individuals':individuals,'world_summaries':worlds,
        'mapping_stratum_primary':{h:float(np.mean([x['arms']['L']['C']['R']-x['arms']['L']['S']['R'] for x in cases if x['food_hue']==h])) for h in ('red','green')}}
    run.atomic(root/'analysis.json',result);run.atomic(root/'raw_manifest.json',{'label':run.LABEL,'files':hashes})
    csv_write(run.HERE/'INDIVIDUALS.csv',[{k:v for k,v in x.items() if k!='windows'} for x in individuals]);csv_write(run.HERE/'PAIRED_CONTRASTS.csv',paired)
    report(result,root)
    print(run.LABEL,'analyzed',len(cases),'bundles;',len(worlds),'worlds;',len(individuals),'lives',flush=True)
    print({key:contrasts[key] for key in ('L/C-S/R','L/P-S/R','L/B-P/R','L/C-B/R','D/C-S/R','D/P-S/R','D/B-P/R','D/C-B/R','interaction/R')},flush=True)


def fmt(e):return f"{e['mean']:+.6f} [{e['ci95'][0]:+.6f}, {e['ci95'][1]:+.6f}]"


def report(a,root):
    lines=['# '+run.LABEL,'',f"Fixed local cohort: {a['completed_bundles']}/16 bundles, {a['worlds']}/160 worlds, {a['individual_lives']}/256 individual lives. Every assigned case, including deaths and no-capture lives, is retained.",
        f"Freeze: `{a['freeze_commit']}`. Input identity: `{a['input_identity']}`.",'',
        'All arms retain EXP-006 Part A L/D, original recovery, 10-degree hunting alignment and unchanged resources/physics. S averages each role in its own full-supply solitary world; P shares prey only; B adds contact; C adds visibility/occlusion. No Part B pivot or social rule is used.','',
        'Nominal 95% percentile intervals use 20,000 paired whole-bundle bootstrap resamples, eight cases per color stratum. The cohort is exploratory with no precision guarantee or significance/selection gate. Successive environmental contrasts include downstream consequences and are not independent mechanisms.','',
        '## Restricted reserve contrasts','',
        '| Arm / contrast | Case-mean estimate [95% interval] |','| --- | --- |']
    for arm in ('L','D'):
        for high,low in COMPARISONS:lines.append(f"| {arm} / {high}−{low} | {fmt(a['contrasts'][f'{arm}/{high}-{low}/R'])} |")
    lines.append(f"| (L C−S) − (D C−S) | {fmt(a['contrasts']['interaction/R'])} |")
    lines+=['','Primary is L C−S. Switching both animals between L and D is a dyad-level matched control, not a focal-only memory effect.','',
        '## Individual feeding and survival','',
        '| Arm/mode | Mean R | Mean captures | Mean absorbed | Mean longest capture-free gap | Mean late captures | 0/1/2 survivors per bundle | Role 1 / role 2 survivors |',
        '| --- | --- | --- | --- | --- | --- | --- | --- |']
    for arm in ('L','D'):
        for mode in ('S','P','B','C'):
            x=a['condition_means'][arm][mode];s=a['survival'][arm+'/'+mode]
            lines.append(f"| {arm}/{mode} | {x['R']:.6f} | {x['captures']:.3f} | {x['absorbed_energy']:.6f} | {x['longest_capture_free']:.3f} | {x['late_captures']:.3f} | {s['zero_one_two']} | {s['by_role']['1']['survivors']}/16 / {s['by_role']['2']['survivors']}/16 |")
    lines+=['','For S, the survivor count combines the two matched solitary lives, not a shared world. INDIVIDUALS.csv lists all 256 lives, role/start side, capture gaps, late feeding, reserve, exhaustion, energy components and early coverage. Full JSON retains every individual window; a healthy partner never replaces an exhausted individual.','',
        '## Capture imbalance','', '| Arm | S | P | B | C | C−S [95% interval] |','| --- | --- | --- | --- | --- | --- |']
    for arm in ('L','D'):
        lines.append('| '+arm+' | '+' | '.join(f"{a['condition_means'][arm][m]['absolute_capture_difference']:.3f}" for m in ('S','P','B','C'))+' | '+fmt(a['contrasts'][arm+'/C-S/absolute_capture_difference'])+' |')
    lines+=['','## Resource allocation, contact and visibility','',
        '| Arm/mode | Observed contests | Joint-alive world steps | Contest rate/100 joint steps | Replenishments | Mean unavailable prey/transition counts per world |',
        '| --- | --- | --- | --- | --- | --- |']
    for arm in ('L','D'):
        for mode in ('S','P','B','C'):
            x=a['resources'][arm+'/'+mode]
            lines.append(f"| {arm}/{mode} | {x['observed_simultaneous_contests']} | {x['joint_alive_world_transitions']} | {x['contests_per_100_joint_alive']} | {x['replenishments']} | {x['mean_unavailable_prey_transitions_per_world']:.3f} |")
    lines+=['','A simultaneous contest requires both mouths eligible for the same available prey. One uniform winner receives it; other claimants and exclusive captures are separate. Unavailability/reappearance describes sequential depletion only, not what an organism saw or wanted. No tie RNG is consumed without a tie. Body contact transfers no energy.','',
        '| Arm/mode | Early active role-steps | Joint-alive role-steps | Peer visible steps (all) | Peer contacts (all) | Peer translation blocks / static translation blocks (all) | Eligible / positive credit / negative credit / retrieval | Changed final / realized turn / realized translation (all) |',
        '| --- | --- | --- | --- | --- | --- | --- | --- |']
    for arm in ('L','D'):
        for mode in ('S','P','B','C'):
            base=arm+'/'+mode;x=a['exposure_windows'][base+'/all']['counts']
            lines.append(f"| {base} | {a['exposure_windows'][base+'/early']['active_transitions']} | {a['exposure_windows'][base+'/joint_alive']['active_transitions']} | {x['peer_visible_transitions']} | {x['peer_contact']} | {x['peer_translation_rejected']} / {x['static_translation_rejected']} | {x['eligible_selector']} / {x['positive_credit']} / {x['negative_credit']} / {x['retrieval']} | {x['changed_final_action']} / {x['changed_realized_turn']} / {x['changed_realized_translation']} |")
    lines+=['','Counts are recorded transitions, not independent animals; simultaneous static/peer rejection can contribute to both columns. Full JSON separates retrieval, changed proposals, overrides, motion, static/peer rotation blocking, visible surfaces, joint/early exposure and before/after-partner-death windows. Undefined rates stay null with zero contributing exposure. Death-conditioned summaries are descriptive; no 128-step survival invariant is assumed.','',
        '## Local artifacts and limits','',f'Report: `{run.HERE/"RESULTS.md"}`',f'Playback: `{root/"playback.html"}`',f'Checkpoints: `{root/"checkpoints"}`','',
        'The default synchronized view is C L/L beside C D/D, both larvae in each panel, trails off. P/B/C and S1/S2 can be selected. Role outlines, individual energy/captures, contested prey, replenishment and verified contact are observer overlays. Representatives are fixed case IDs 000/007/015; all cases remain available.','',
        'This comparison does not establish strategic competition, recognition, aggression, predation or schooling, and does not clear migration or reopen EXP-006B. No cohort extension, parameter sweep or remote simulation was used.','',
        '```powershell','Set-Location C:\\seed-world-model',
        'python v0_4/experiments/exp_007_dyadic_competition/run.py --evaluate --workers 2',
        'python v0_4/experiments/exp_007_dyadic_competition/run.py --validate --analyze --render',
        f"Start-Process '{root/'playback.html'}'",'```','',
        'Never prepare or reseal completed evidence. Compatible complete checkpoints are validated and reused; incomplete worlds restart from their fixed assignments. Large checkpoints/playback stay local with compressed/artifact hashes. See the independent execution seal and ENGINEERING.md.']
    (run.HERE/'RESULTS.md').write_bytes(('\n'.join(lines)+'\n').encode('utf-8'))
