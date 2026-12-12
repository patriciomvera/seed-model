# Seed v0.5 · EXP-003 | Internal reserves and independent feeding

Open **[Seed-EXP003.html](results/Seed-EXP003.html)** locally in a recent desktop browser. The file embeds all 384 planned lives and both coordinate interventions. No server, network connection or Python installation is needed for playback.

- **E09 · First hunt** opens the planned comparison at the end of yolk support. Select Next catch to reach step 86.
- **E14 · Memory test** opens the post hoc comparison at step 26. Press +1 to see the two directions, then End for survival. The middle panel has the copied coordinates. Use View to reverse the recipient or restore the three original lives.
- **E13 · Reversal** shows a baseline survivor whose two supplemented counterparts miss all prey.

Read [the prospective design](PROTOCOL.md) and [results with the post hoc follow-up](RESULTS.md). The standalone viewer is a display of recorded poses and decisions. It cannot modify the organism.

## Files

| Path | Contents |
| --- | --- |
| config.json, development.py | Three fixed profiles, matched delay grid, age and internal pool accounting. |
| simulate.py, engineering.py | Inherited simulation adapter and separate engineering checks. |
| analyze.py, diagnostics.py, followup.py | Raw-event analysis, matched state checks and separate E14 branches. |
| results/design.json, results/digests.json | Parent source hashes, configuration, initial cases, runtime and per-case uncompressed trace hashes. |
| results/traces/E*.json.gz | Each file contains 24 original lives from a single case. Initial state and full per-step records through exhaustion or the horizon. |
| results/lives.csv, results/captures.csv | All planned lives and capture events. Empty event times indicate no such event. Delay 1024 means never. |
| results/summary.csv, results/pairs.csv, results/matched.csv | Profile summaries, paired outcomes and individual contrasts. Positive changes favor Y. |
| results/validation.json, results/diagnostics.json | Accounting checks, counts, convergence and the post hoc one-step intervention. |
| results/followup.json, results/E14-branches.json.gz | Two factual comparisons and four modified continuations in the summary. The archive stores only the four modified lives. |
| viewer.py, viewer.html | Playback builder and HTML template. Positions round to 1/4000 body length, headings to 0.0001 radian and turns to 0.01 degree. |
| SHA256SUMS, verify.py | Evidence package hashes and optional independent-run comparison. |

## Reproduce on Windows

Run in the repository root on the v0.5 pilot branch with EXP-003 present, or in the extracted portable folder containing START.md. The portable snapshot includes the required earlier project code. Use Python 3.12 with NumPy 2.3.5 and SciPy 1.17.0. The original run used Python 3.12.16 on Linux. A clean environment is recommended. The following PowerShell commands write to a new directory. Keep assertions enabled.

```powershell
$ErrorActionPreference = 'Stop'
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
$module = 'v0_5.experiments.exp_003_yolk'
$out = Join-Path (Get-Location) ('exp003-repeat-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
$workers = 2
python -B -m "$module.verify"
if ($LASTEXITCODE) { throw 'Evidence validation failed' }
python -B -m "$module.engineering"
if ($LASTEXITCODE) { throw 'Engineering check failed' }
python -B -m "$module.simulate" --out $out --workers $workers
if ($LASTEXITCODE) { throw 'Simulation failed' }
python -B -m "$module.analyze" --out $out
if ($LASTEXITCODE) { throw 'Analysis failed' }
python -B -m "$module.diagnostics" --out $out --workers $workers
if ($LASTEXITCODE) { throw 'State or memory check failed' }
python -B -m "$module.followup" --out $out
if ($LASTEXITCODE) { throw 'Follow-up failed' }
python -B -m "$module.viewer" --out $out
if ($LASTEXITCODE) { throw 'Viewer build failed' }
python -B -m "$module.verify" --repeat $out
if ($LASTEXITCODE) { throw 'Repeat differs from the reference' }
Start-Process -FilePath (Join-Path $out 'Seed-EXP003.html')
```

Different platforms can accumulate floating-point differences. If a check fails, keep the original evidence and the new run. Compare the first differing event and the per-case outcomes before interpreting a mismatch. All input profiles are engineering choices. To study new profiles, use a separate experiment with its own validators and protocol.
