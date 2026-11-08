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
    run.report(value,root)
    report=HERE/'RESULTS.md';text=report.read_text(encoding='utf-8')
    notice=('\n**Prospective evidence audit FAILED.** The frozen probe RNG omitted the engineering '
        'case identity. Engineering and evaluation probe streams overlap for bundles000 '
        'and001 (49/49 draws match in both signs of L and D). Autonomous life streams '
        'remain disjoint. Conditioning numbers below are exploratory/descriptive, even '
        'where numerical criteria are met. They are not a valid prospective conditioning '
        'claim. The evidence-validity gate fails and feeding remains open.\n\n'
        'All32 assigned bundles are retained. No cases were excluded, parameters changed, '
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
    report.write_bytes(text.encode('utf-8'))
    paths=[report,root/'analysis.json',preserved,root/'prospective_integrity_audit.json',
        root/'raw_manifest.json',root/'playback.html',root/'playback_manifest.json',root/'playback_code_qa.json']
    paths+=list(root.glob('qa_case_*.png'))+[Path(__file__).resolve()]
    run.atomic(root/'artifact_manifest.json',{'freeze_commit':f['executable_commit'],
        'seal_commit':'8d77a77','input_identity':f['input_identity'],
        'prospective_validity':False,'record_integrity_valid':value['record_integrity_valid'],
        'post_freeze_audit_script':str(Path(__file__).resolve()),
        'artifacts':[{'path':str(p),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in paths if p.exists()]})
    print({'record_integrity_valid':value['record_integrity_valid'],'prospective_validity':False,
        'feeding_prerequisite_closed':False,'report':str(report),'playback':str(root/'playback.html')})


if __name__=='__main__':finalize()
