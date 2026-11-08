# EXP-006B — Part B of EXP-006

## Execution closure

Part B freeze: `dc73fdede7dfef81dbd8d9bec7b53a88c81e520b`. Pre-collection seal commit: `e89bf65`.
Part B identity: `9aaaa6685add238136315bf3e34fcb6017246f9fad0a20bedcedc9c6c714777a`.
Part A freeze: `2f4631c4e272e838bd6068b9b3c76355548b4479`; identity `2b5e2158c3ea350412f6c0e0dda09b12e817ad5379b306826d9012fb1163384b`. Part A remains unchanged.
The results SHA is the commit containing this closure record.

Assigned/completed modified lives: 10/10. Stored original comparators: 10.
Independent recovery-off verification lives: 10, exact scientific/final RNG parity.
No R or probe lives; no extra assignments or second variant. Modified collection
used two local workers and 42.076204 seconds. An actual resume
validated/reused all 10 complete records with zero new simulations. Birth and
state/RNG/environment prefixes matched through the first recovery intervention.

Checks: 12 focused engineering fixtures; 41 combined focused/inherited recovery/
contact regressions passed. All ten modified records pass canonical hash,
geometry/energy/capture/episode/sensory/memory/recovery/prefix validation.
Playback code/control/drawing checks passed ten pairs and 50 synchronized states;
all first-recovery/t128 frames were inspected. No native-browser QA is claimed.

The recurrence/escape conclusion is negative: the 026 triangle stall recurred with
actual rotation but no functional escape/feeding; 030 did not revisit the original
corner and cannot establish a corner fix. Every modified life exhausted; controls
020/L and 031/D lost sustained hunting. Detailed ten-row/incident/bout evidence and
worse/no-change results are in RESULTS.md, RESULTS.csv and analysis.json.

## Exact local artifacts and commands

Report: `C:\seed-world-model\v0_4\experiments\exp_006_feeding_conditioning\part_b_recovery\RESULTS.md`
Table: `C:\seed-world-model\v0_4\experiments\exp_006_feeding_conditioning\part_b_recovery\RESULTS.csv`
Playback: `C:\seed-world-model\v0_4\experiments\exp_006_feeding_conditioning\part_b_recovery\results\9aaaa6685add238136315bf3e34fcb6017246f9fad0a20bedcedc9c6c714777a\playback.html`
Checkpoints: `C:\seed-world-model\v0_4\experiments\exp_006_feeding_conditioning\part_b_recovery\results\9aaaa6685add238136315bf3e34fcb6017246f9fad0a20bedcedc9c6c714777a\checkpoints`
Raw hashes: `C:\seed-world-model\v0_4\experiments\exp_006_feeding_conditioning\part_b_recovery\results\9aaaa6685add238136315bf3e34fcb6017246f9fad0a20bedcedc9c6c714777a\raw_manifest.json`
Artifacts: `C:\seed-world-model\v0_4\experiments\exp_006_feeding_conditioning\part_b_recovery\results\9aaaa6685add238136315bf3e34fcb6017246f9fad0a20bedcedc9c6c714777a\artifact_manifest.json`

```powershell
Set-Location C:\seed-world-model
python v0_4/experiments/exp_006_feeding_conditioning/part_b_recovery/run.py --evaluate --workers 2
python v0_4/experiments/exp_006_feeding_conditioning/part_b_recovery/run.py --validate --analyze --render
$exp006bResults = 'C:\seed-world-model\v0_4\experiments\exp_006_feeding_conditioning\part_b_recovery\results\9aaaa6685add238136315bf3e34fcb6017246f9fad0a20bedcedc9c6c714777a'
node v0_4/experiments/exp_006_feeding_conditioning/part_b_recovery/verify_playback.cjs "$exp006bResults\playback.html"
python v0_4/experiments/exp_006_feeding_conditioning/part_b_recovery/qa_frames.py "$exp006bResults\playback_qa.json"
Start-Process "$exp006bResults\playback.html"
```

Never prepare/reseal Part A or an executed Part B snapshot. The frozen analyzer
reproduces all numerical/incident tables; the recorded interpretation section of
the committed report is a manual descriptive supplement. The original incident
inventory and verification receipts were committed before variant outcomes.
All simulation and artifact processing were local Windows work; GitHub is source
control only. Unrelated v0.3 modifications remain preserved and unstaged.
