# Windows reproduction

Run in the existing `C:\seed-world-model` checkout with the original `v0_5\experiments\five_larvae` pilot files in place. Python 3.13.0, NumPy 2.3.3 and SciPy 1.16.2 match the retained pilot. The analysis uses one worker and writes only to its chosen output directory. It reconstructs the original worlds and discards one-step variants locally.

```powershell
Set-Location -LiteralPath 'C:\seed-world-model'
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$analysis = '.\v0_5\experiments\five_larvae\foraging_analysis'
$out = Join-Path $analysis ('reproduction-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
python -B -m v0_5.experiments.five_larvae.foraging_analysis.analyze --out $out
if ($LASTEXITCODE -ne 0) { throw 'Foraging analysis failed' }
python -B (Join-Path $analysis 'package.py') --evidence $out --zip (Join-Path $out 'seed_v05_foraging_evidence.zip')
if ($LASTEXITCODE -ne 0) { throw 'Evidence packaging failed' }
```

To review a cited transition, open the retained replay, choose the case, and use the transition slider and the ±1 controls. Display IDs 1–5 correspond to `raw_index` 0–4. The case-specific seeds and initial poses are in `inputs.json`.

```powershell
Start-Process '.\v0_5\experiments\five_larvae\results\playback.html'
```
