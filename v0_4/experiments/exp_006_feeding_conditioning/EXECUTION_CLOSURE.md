# EXP-006 local execution closure

Execution freeze: `2f4631c4e272e838bd6068b9b3c76355548b4479`. Seal commit: `8d77a77`.
Pre-analysis procedural audit commit: `873d258`.
Input identity: `2b5e2158c3ea350412f6c0e0dda09b12e817ad5379b306826d9012fb1163384b`.
The final results commit is the commit containing this closure record.

## Decision and retained cohort

Feeding remains open; migration remains blocked. All 32 assigned bundles and
96 arm records completed locally, including every no-capture, exhausted and
insufficient-exposure case. All mechanical records validate, but prospective
conditioning validity fails because engineering/evaluation probe streams overlap
for cases 000/001. No replacement cohort, exclusion, tuning or resealing was used.
See PROVENANCE_AUDIT.md and RESULTS.md for both pre-freeze and post-freeze defects.

The autonomous life streams remain disjoint. L versus R restricted reserve is
+0.208766 [95% interval +0.125450,+0.294364], but L versus D is unresolved:
+0.037848 [-0.055877,+0.130810]. Mean captures R/L/D are 2.750/8.625/7.59375;
survivors are 0/4/4 of 32. L late feeders are 4/32. Its required survival and late
feeding floors are 16/32 each. Non-degradation is also unestablished.

The exploratory controlled effects are favorable +0.197266 [+.164062,+.232422]
and unfavorable inhibition +0.273438 [+.244141,+.302734], with 31/32 and 32/32
informative L bundles. The prospective defect prevents treating these as valid
confirmatory conditioning findings. Autonomous changed-command counts are
313 executed, 307 realized changed turns, zero favorable changed translations.

## Local execution and checks

- Collection: 96 new arm records, two local CPU workers, 510.4123803 seconds.
- Scheduled autonomous transitions: 98,304, including zero terminal tails.
- Controlled assay transitions: 9,408; total scheduled transitions: 107,712.
- Raw compressed checkpoint bytes: 76,176,747. Playback is a large self-contained
  local file (157,351,854 bytes after its explicit observer audit banner).
- Runtime: Python 3.13.0, NumPy 2.3.3, SciPy 1.16.2.
- Full v0.4 regression suite: 160 passed, two inherited Pillow warnings.
- Final focused suite: 8 passed. Disjoint-autonomous engineering smoke: two
  mappings, six lives plus controlled assays. The probe partition check gap is
  explicitly audited; the old successful parity checks do not cover it.
- Complete mechanical collection validation passed: hashes/assignments,
  sensory/key/credit arithmetic, physical geometry/captures, contact episodes,
  energy ledgers, terminal tails and endpoints.
- Original frozen numerical analysis/cases are preserved in
  frozen_mechanical_analysis.json. A direct canonical comparison confirms the
  post-freeze audit changes only validity/reporting metadata, not estimates or cases.
- Isolated playback JavaScript/DOM/canvas-stub checks: 32 cases,
  128 synchronized case/time states, controls passed.
- Registered representatives 000/026/020 at transition 128 were visually inspected
  from the actual canvas drawing commands, covering food-green and food-red.
- Live browser QA is unavailable: in-app localhost timed out and native Computer
  Use stopped because it could not verify Chrome's URL. Stub/frame checks do not
  prove browser layout, accessibility or trusted user-input integration.

No simulations ran in Codex Cloud, GitHub Actions or remote workers. The repository
has no GitHub Actions workflows. GitHub is source control only. Unrelated local
v0.3 changes remain untouched and unstaged.

## Exact local paths

Report: `C:\seed-world-model\v0_4\experiments\exp_006_feeding_conditioning\RESULTS.md`
Playback: `C:\seed-world-model\v0_4\experiments\exp_006_feeding_conditioning\results\2b5e2158c3ea350412f6c0e0dda09b12e817ad5379b306826d9012fb1163384b\playback.html`
Checkpoints: `C:\seed-world-model\v0_4\experiments\exp_006_feeding_conditioning\results\2b5e2158c3ea350412f6c0e0dda09b12e817ad5379b306826d9012fb1163384b\checkpoints`
Audited analysis: `C:\seed-world-model\v0_4\experiments\exp_006_feeding_conditioning\results\2b5e2158c3ea350412f6c0e0dda09b12e817ad5379b306826d9012fb1163384b\analysis.json`
Raw file hashes: `C:\seed-world-model\v0_4\experiments\exp_006_feeding_conditioning\results\2b5e2158c3ea350412f6c0e0dda09b12e817ad5379b306826d9012fb1163384b\raw_manifest.json`
Artifact hashes: `C:\seed-world-model\v0_4\experiments\exp_006_feeding_conditioning\results\2b5e2158c3ea350412f6c0e0dda09b12e817ad5379b306826d9012fb1163384b\artifact_manifest.json`

## PowerShell reproduction and resume

```powershell
Set-Location C:\seed-world-model
python v0_4/experiments/exp_006_feeding_conditioning/run.py --evaluate --workers 2
python v0_4/experiments/exp_006_feeding_conditioning/run.py --validate --analyze --render
python v0_4/experiments/exp_006_feeding_conditioning/audit/finalize.py
$exp006Results = 'C:\seed-world-model\v0_4\experiments\exp_006_feeding_conditioning\results\2b5e2158c3ea350412f6c0e0dda09b12e817ad5379b306826d9012fb1163384b'
node v0_4/experiments/exp_006_feeding_conditioning/verify_playback.cjs "$exp006Results\playback.html"
python v0_4/experiments/exp_006_feeding_conditioning/qa_frames.py "$exp006Results\playback_code_qa.json"
python v0_4/experiments/exp_006_feeding_conditioning/audit/finalize.py
```

Compatible complete arm checkpoints are validated and reused. Missing/partial
arms restart from their fixed assigned streams. Never prepare or reseal this run.
Always apply the explicit audit after regenerating frozen analysis. Playback is
self-contained and can be opened directly from its local file; no server is required.
