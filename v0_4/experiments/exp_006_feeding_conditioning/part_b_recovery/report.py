"""EXP-006B — Part B of EXP-006: descriptive fixed-pair reporting only."""
import csv
import hashlib
import io
import json
import math
from . import run, observer


def baseline_report(lives):
    lines=['# '+run.LABEL,'','## Original incident inventory before variant collection','',
        'Retrospectively selected cases; original checkpoint hashes verified. No original life was regenerated as a comparator. Ten independent baseline reruns are verification only.','',
        '| Case/arm | Original span | Type | Verified site | Attribution | First issued turn/forward | Actual rotation / translation | Escape / feeding after escape |',
        '| --- | --- | --- | --- | --- | --- | --- | --- |']
    for item in lives:
        if not item['incidents']:
            lines.append(f"| {item['case_id']}/{item['arm']} | none | no qualifying incident | unresolved | no stationary/failed-forward run of eight | — | — | — |")
        for x in item['incidents']:
            motion=x['first_actual_motion']
            lines.append(f"| {item['case_id']}/{item['arm']} | {x['start']}–{x['end']} | {', '.join(x['tags'])} | {', '.join(x['sites']) or 'unverified'} | {x['attribution']['classification']} | {x['first_issued']} | {motion['rotation_rad']:.6g} / {observer.translation({'body_motion':motion}):.6g} | {x['escape_step']} / {x['feeding_after_escape']} |")
    lines+=['','Full geometry, onset bearings, actual signed/absolute rotation, rejected translation/turn events and first solver events are in original_incidents.json. A report of corner/frontal trapping is unverified where this recorded evidence does not support it.']
    (run.HERE/'ORIGINAL_INCIDENTS.md').write_bytes(('\n'.join(lines)+'\n').encode('utf-8'))


def row_summary(case,arm,original,variant,comparisons,first):
    statuses = sorted({x['status'] for x in comparisons})
    return {'label':run.LABEL,'case_id':case['case_id'],'arm':arm,'first_intervention':first,
        'site_result':'; '.join(statuses) if statuses else 'no original qualifying incident',
        'stationary_count_original':original['stationary_count'],'stationary_count_pivot':variant['stationary_count'],
        'stationary_longest_original':original['stationary_longest'],'stationary_longest_pivot':variant['stationary_longest'],
        'rejected_translation_original':original['rejected_translation_events'],'rejected_translation_pivot':variant['rejected_translation_events'],
        'rejected_rotation_original':original['rejected_rotation_events'],'rejected_rotation_pivot':variant['rejected_rotation_events'],
        'failed_forward_original':original['failed_forward_attempts'],'failed_forward_pivot':variant['failed_forward_attempts'],
        'recovery_activations_original':original['recovery_activations'],'recovery_activations_pivot':variant['recovery_activations'],
        'verified_pivots':variant['verified_pivots'],'pivot_timeouts':variant['pivot_timeouts'],
        'actual_rotation_bouts':sum(abs(b['actual_rotation'])>observer.EPS for b in variant['recovery_bouts']),
        'captures_original':original['outcomes']['captures'],'captures_pivot':variant['outcomes']['captures'],
        'late_original':original['outcomes']['late_captures'],'late_pivot':variant['outcomes']['late_captures'],
        'exhaustion_original':original['outcomes']['terminal_step'],'exhaustion_pivot':variant['outcomes']['terminal_step'],
        'survivor_original':original['outcomes']['survivor'],'survivor_pivot':variant['outcomes']['survivor']}


def analyze():
    c,_,_,_=run.assignments();f=run.verified_inputs();root=run.root_for(f);details=[];rows=[];hashes=[]
    for case,arm,a,b in run.collection():
        old=observer.observe(a,case,arm,c);new=observer.observe(b,case,arm,c)
        comparisons=observer.compare_sites(old,new,b,case,arm,c)
        rows.append(row_summary(case,arm,old,new,comparisons,b['first_intervention']))
        details.append({'label':run.LABEL,'case_id':case['case_id'],'arm':arm,'original':old,'pivot':new,'site_comparisons':comparisons})
        p=root/'checkpoints'/f'{case["case_id"]}_{arm}.json.gz'
        hashes.append({'label':run.LABEL,'path':str(p),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
    result={'label':run.LABEL,'freeze_commit':f['freeze_commit'],'input_identity':f['input_identity'],
        'assigned_modified_lives':10,'completed_modified_lives':len(rows),'original_comparators':10,
        'verification_rerun_lives':10,'selection':'retrospective, descriptive; no population inference',
        'rows':rows,'details':details}
    run.atomic(root/'analysis.json',result);run.atomic(root/'raw_manifest.json',{'label':run.LABEL,'files':hashes})
    buffer=io.StringIO(newline='');writer=csv.DictWriter(buffer,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    (run.HERE/'RESULTS.csv').write_bytes(buffer.getvalue().encode('utf-8'))
    report(result,root)
    print(run.LABEL,'analyzed ten pairs',flush=True)


def report(a,root):
    lines=['# '+run.LABEL,'','Limited descriptive recovery check on five retrospectively selected Part A cases, each in L and D. Ten modified lives; ten stored original comparators; ten separate baseline verification reruns. No conditioning probes, R lives, new assignments, significance tests, feeding-gate reopening or migration run.','',
        f"Part B freeze: `{a['freeze_commit']}`. Input identity: `{a['input_identity']}`.",
        'Part A remains unchanged, including its 10-degree hunting alignment threshold, physics, learning, resources, source identity, checkpoints and seal.','',
        '## Ten paired comparisons','',
        'Counts are original → pivot. Rejected motions are individual attempted solver substeps; they are not independent contact episodes. Verified pivot means net committed-direction rotation reached 20 degrees within four active recovery attempts; it does not prove escape.','',
        '| Case/arm | Original-site result | Stationary count / longest | Rejected translation / rotation | Recovery activations | Rotating bouts / verified pivots / timeouts | Captures | Late captures | Exhaustion transition |',
        '| --- | --- | --- | --- | --- | --- | --- | --- | --- |']
    for x in a['rows']:
        lines.append(f"| {x['case_id']}/{x['arm']} | {x['site_result']} | {x['stationary_count_original']}→{x['stationary_count_pivot']} / {x['stationary_longest_original']}→{x['stationary_longest_pivot']} | {x['rejected_translation_original']}→{x['rejected_translation_pivot']} / {x['rejected_rotation_original']}→{x['rejected_rotation_pivot']} | {x['recovery_activations_original']}→{x['recovery_activations_pivot']} | {x['actual_rotation_bouts']} / {x['verified_pivots']} / {x['pivot_timeouts']} | {x['captures_original']}→{x['captures_pivot']} | {x['late_original']}→{x['late_pivot']} | {x['exhaustion_original'] or 'horizon'}→{x['exhaustion_pivot'] or 'horizon'} |")
    lines+=['','## Each original incident: recurrence, escape and feeding','',
        'Site visits are evaluated over the entire modified life, not only at the original time. An unvisited site is not a successful escape. A location is unresolved if recorded contacts do not identify one object, one boundary or a verified adjacent-boundary corner.','',
        '| Case/arm, original span | Verified site | Modified classification | Modified recurrent spans | Actual absolute turn at site / rotating steps | Escape step (original / modified) | Capture after escape (original / modified) |',
        '| --- | --- | --- | --- | --- | --- | --- |']
    for item in a['details']:
        for x in item['site_comparisons']:
            turn=f"{math.degrees(x['absolute_rotation_at_site']):.3f}° / {x['rotating_steps_at_site']}" if 'absolute_rotation_at_site' in x else 'not applicable'
            lines.append(f"| {item['case_id']}/{item['arm']}, {x['original_start']}–{x['original_end']} | {', '.join(x['sites']) or 'unverified'} | {x['status']} | {x.get('recurrent_intervals','—')} | {turn} | {x['original_escape']} / {x.get('escape_step','not applicable')} | {x['original_feeding_after_escape']} / {x.get('feeding_after_escape','not applicable')} |")
    lines+=['','Site rotation is accumulated on near-site active steps from the compared onset through its first net escape (or active ending). A null escape is death/horizon without the required net displacement of at least 0.5 body lengths from onset; it is not inferred from a pivot. Full onset geometry/bearings, in-place turns without rejected movement, failed-forward attempts/runs and every recovery bout (actual rotation, verified target, timeout, escape and later feeding) are retained in analysis.json. RESULTS.csv supplies additional ten-row fields.','',
        '## Scope and provenance','',
        'These cases were selected after Part A outcomes were viewed. Route divergence can remove or create encounters, and original RNG assignments do not force later draws to remain synchronized. The 020/L and 031/D controls can worsen: useful hunting is not required to be preserved by this test. No result supports a claim about the overall population or repairs Part A conditioning provenance. No second variant is run.','',
        f'Report: `{run.HERE / "RESULTS.md"}`',f'Playback: `{root / "playback.html"}`',f'Checkpoints: `{root / "checkpoints"}`','',
        '```powershell','Set-Location C:\\seed-world-model',
        'python v0_4/experiments/exp_006_feeding_conditioning/part_b_recovery/run.py --evaluate --workers 2',
        'python v0_4/experiments/exp_006_feeding_conditioning/part_b_recovery/run.py --validate --analyze --render',
        f"Start-Process '{root / 'playback.html'}'",'```','',
        'Never prepare or reseal Part A or this completed Part B snapshot. Compatible complete variant checkpoints are hash-validated and reused. Large local records/playback are represented by committed hash manifests. See ENGINEERING.md, baseline_hashes.json, baseline_parity.json and the separate Part B execution record.']
    (run.HERE/'RESULTS.md').write_bytes(('\n'.join(lines)+'\n').encode('utf-8'))
