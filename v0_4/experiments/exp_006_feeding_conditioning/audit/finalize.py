"""Post-freeze procedural audit; does not change simulations or frozen estimators.

The frozen analyzer's validity flag only reflects mechanical record validation.
Preserve that output, then explicitly fail prospective validity for the discovered
engineering/evaluation probe stream overlap. No case or endpoint is changed.
"""
from copy import deepcopy
import hashlib
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parents[1]
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT))
from v0_4.experiments.exp_006_feeding_conditioning import run
from v0_4.experiments.exp_006_feeding_conditioning.analyze import report as write_report


def finalize():
    c,m,f=run.verified_inputs();root=run.root_for(f)
    audit=run.read(root/'prospective_integrity_audit.json')
    if audit['status']!='prospective_conditioning_integrity_failure':raise RuntimeError('unexpected audit')
    original=run.read(root/'analysis.json')
    preserved=root/'frozen_mechanical_analysis.json'
    if preserved.exists():
        baseline=run.read(preserved)
        if 'evidence_audit' not in original and run.sha(original)!=run.sha(baseline):
            raise RuntimeError('frozen numerical analysis changed')
    else:
        if 'evidence_audit' in original:raise RuntimeError('missing original analysis')
        baseline=original;run.atomic(preserved,baseline)
    value=deepcopy(baseline)
    value['record_integrity_valid']=value['gates']['valid_evidence']
    value['gates']['valid_evidence']=False
    value['feeding_prerequisite_closed']=False
    value['conditioning_claim_status']='exploratory: prospective probe partition integrity failed'
    value['evidence_audit']=audit
    run.atomic(root/'analysis.json',value)
    write_report(value,root)
    report=HERE/'RESULTS.md';text=report.read_text(encoding='utf-8')
    notice=('\n**Prospective evidence audit FAILED.** The frozen probe RNG omitted the engineering '
        'case identity. Engineering and evaluation probe streams overlap for bundles 000 '
        'and 001 (49/49 draws match in both signs of L and D). Autonomous life streams '
        'remain disjoint. Conditioning numbers below are exploratory/descriptive, even '
        'where numerical criteria are met. They are not a valid prospective conditioning '
        'claim. The evidence-validity gate fails and feeding remains open.\n\n'
        'All 32 assigned bundles are retained. No cases were excluded, parameters changed, '
        'seeds replaced, cohort extended or seal rewritten after this discovery. The '
        'original frozen mechanical analysis is preserved as '
        '`frozen_mechanical_analysis.json`; this explicit audit overrides only its '
        'prospective-validity assessment.\n\n'
        '**Playback QA limitation:** native browser QA was blocked by the tool\'s inability '
        'to verify Chrome\'s URL. The actual playback JavaScript passed isolated DOM/canvas '
        'stub checks and recorded drawing-command frames were visually inspected. Native '
        'layout, accessibility and user-input integration remain unverified.\n')
    title,rest=text.split('\n',1)
    text=title+'\n'+notice+rest
    text=text.replace('Informative L bundles | Pass |','Informative L bundles | Numerical criterion met (exploratory) |')
    text=text.replace('python v0_4/experiments/exp_006_feeding_conditioning/run.py --validate --analyze --render\n',
        'python v0_4/experiments/exp_006_feeding_conditioning/run.py --validate --analyze --render\n'
        'python v0_4/experiments/exp_006_feeding_conditioning/audit/finalize.py\n')
    text+='\nAfter regenerating frozen analysis, always apply the audit command above; otherwise its automatic mechanical-validity flag omits the documented procedural failure.\n'
    turns=sum(s['arms']['L']['mechanism']['counts']['realized_changed_turn'] for s in value['cases'])
    positive_motion=sum(s['arms']['L']['mechanism']['counts']['favorable_motion'] for s in value['cases'])
    changed=sum(s['arms']['L']['mechanism']['counts']['changed_executed'] for s in value['cases'])
    text+=('\n## Functional interpretation and negative findings\n\n'
        'The candidate improves reserve and captures versus inherited R, but its '
        'additional benefit over the matched disabled D is unresolved: the L-D '
        'reserve/capture intervals include zero. The installed alternative/exploration '
        'and other combined changes cannot be credited to associative learning alone.\n\n'
        'L meets the mean-capture floor (8.625 versus required 8), but only 4/32 '
        'survive and 4/32 feed late, versus the required 16/32 for each. '
        'Non-degradation is also unestablished: L-D reserve lower bound is below '
        '-.03, L-D survival below -.10, and L-R active translation-rate lower bound '
        'below -.10. These failures include uncertainty; they are not all established harms.\n\n'
        f'Within autonomous lives, {changed} changed final commands produce {turns} '
        f'realized changed turns and {positive_motion} realized favorable changed '
        'translations. Controlled transfer effects therefore do not establish '
        'bidirectional acquired behavior sustaining autonomous feeding. No semantic '
        'food recognition, biological conditioning equivalence or migration readiness '
        'is demonstrated.\n')
    report.write_bytes(text.encode('utf-8'))
    playback=root/'playback.html'
    if playback.exists():
        html=playback.read_text(encoding='utf-8')
        if 'id="prospective-audit"' not in html:
            title='<h1>EXP-006 · synchronized recorded lives</h1>'
            banner=('<p id="prospective-audit" style="padding:12px;border:2px solid #d99b47">'
                '<strong>Prospective evidence audit failed.</strong> Engineering/evaluation '
                'probe streams overlap for cases 000/001. Conditioning is exploratory; '
                'feeding remains open. These are the original recorded lives. '
                'Native browser QA was unavailable; source/data/canvas-stub checks passed.</p>')
            if title not in html:raise RuntimeError('playback title missing')
            original_manifest=run.read(root/'playback_manifest.json')
            if not (root/'frozen_playback_manifest.json').exists():
                run.atomic(root/'frozen_playback_manifest.json',original_manifest)
            playback.write_bytes(html.replace(title,title+banner,1).encode('utf-8'))
            run.atomic(root/'playback_manifest.json',{**original_manifest,
                'frozen_render_sha256':original_manifest['sha256'],
                'sha256':hashlib.sha256(playback.read_bytes()).hexdigest(),
                'post_freeze_observer_audit_banner':True})
    paths=[report,root/'analysis.json',preserved,root/'prospective_integrity_audit.json',
        root/'raw_manifest.json',root/'playback.html',root/'playback_manifest.json',root/'playback_code_qa.json',
        root/'frozen_playback_manifest.json',HERE/'EXECUTION_CLOSURE.md']
    paths+=list(root.glob('qa_case_*.png'))+[Path(__file__).resolve()]
    run.atomic(root/'artifact_manifest.json',{'freeze_commit':f['executable_commit'],
        'seal_commit':'8d77a77','input_identity':f['input_identity'],
        'prospective_validity':False,'record_integrity_valid':value['record_integrity_valid'],
        'post_freeze_audit_script':str(Path(__file__).resolve()),
        'artifacts':[{'path':str(p),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in paths if p.exists()]})
    print({'record_integrity_valid':value['record_integrity_valid'],'prospective_validity':False,
        'feeding_prerequisite_closed':False,'report':str(report),'playback':str(root/'playback.html')})


if __name__=='__main__':finalize()
