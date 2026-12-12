# Codex task | Seed v0.5 EXP-002

Use the supplied Seed-EXP002.zip on Windows. The experiment is already complete. First open the supplied results/Seed-EXP002.html locally for Patricio. This file works by itself in a recent browser. Then verify the evidence and reproduce the experiment in a fresh output folder when the parent checkout is available. Preserve the original pilot, historical evidence, other local changes, and supplied EXP-002 results. Do not push, publish, or change the organism. Keep project content in English.

## 1. Locate and verify

Find the extracted exp_002_first_meal directory and its SHA256SUMS. Verify listed bytes with SHA-256 before modifying anything. Treat the bundled results directory as read-only. Inspect AGENTS.md and Git status in C:\seed-world-model. The required parent is patriciomvera/seed-world-model, commit 090b405e708b38c4509b1b3d6e0703941f6d6ef4, branch codex/v0.5-five-larva-pilot. Use an isolated worktree at that commit if the current checkout differs. Do not switch branches in a dirty checkout. If necessary, fetch the named branch without publishing changes. Confirm that v0_5/experiments/five_larvae/results/traces.json.gz and freeze.json are present. Install only the new folder as v0_5/experiments/exp_002_first_meal in the isolated checkout. Never overwrite another copy.

## 2. Reproduce

Use an isolated Python environment. The supplied analysis was executed on Linux with Python 3.12.16, NumPy 2.3.5, and SciPy 1.17.0. Use a compatible Python 3.12 interpreter with these package versions where possible. Cross-platform floating-point differences can accumulate. Record exact versions. Run from the chosen repository root. These PowerShell commands assume the new folder is in place. A single worker is the conservative local default.

```powershell
$ErrorActionPreference = 'Stop'
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
$module = 'v0_5.experiments.exp_002_first_meal'
$here = Join-Path (Get-Location) 'v0_5\experiments\exp_002_first_meal'
$out = Join-Path $here ('repeat-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
python -B -m "$module.check"
if ($LASTEXITCODE) { throw 'Supplied evidence check failed' }
python -B -m "$module.simulate" --workers 1 --out $out
if ($LASTEXITCODE) { throw 'Simulation failed' }
python -B -m "$module.analyze" --out $out
if ($LASTEXITCODE) { throw 'Analysis failed' }
python -B -m "$module.check" --out $out
if ($LASTEXITCODE) { throw 'Summary check failed' }
Start-Process -FilePath (Join-Path $out 'Seed-EXP002.html')
```

## 3. Report back

- Check the 8 original controls, the 48 pre-return identities across schedules and all 96 trajectories. Compare all 80 matched rows against the supplied file. If exact hashes differ, distinguish numeric rounding from changes to any captures, energy, survival or conclusions. Keep both versions. Locate the first divergence and do not adjust the placement, random streams or outcomes to obtain agreement.
- Inspect the supplied and reproduced viewers in Edge or Chrome using local files. Check both return rules, B/C, cases 000–003 and all five IDs. Test play/pause, step, timeline, first/second meals, final outcomes and CSV. In 001 C with random returns, compare the offer to ID 2 with the offer to ID 1. Both should capture at step 2 in the supplied replay. The ID 2 offer yields a second meal at step 23, while ID 1 has no second meal when offered. Confirm the final identities directly against the CSV.
- Provide the local HTML path, exact reproduction commands, any discrepancies, and the four paired summaries. Separate being offered prey from catching it, and show missed offers. No new cohort or parameter search.
