# Seed Model v0.5 · EXP-004 | Crossed lines

**[View the recorded experiment](results/Seed-EXP004.html)** · [Findings](RESULTS.md) · [Protocol](PROTOCOL.md) · [Recipient comparisons](results/contrasts.csv)

Download the HTML and open it locally. The full replay runs offline. No server or Python installation is needed to view it.

At birth, A and B face the same way. A has food on a vertical line and B has food on a horizontal line. Both worlds use the same private controller seed within a case. Step 512 shows the saved state immediately after transfer and before any new action. The two left panels show A and the two right panels show B on a wide screen. On a narrow screen the panels stack by axis. The green copy keeps its memory. The purple copy gets the selected intervention.

- Press **First split** to see the first difference in displayed body pose between own and changed copies, in either world. **Next catch** advances to the next meal in any active panel. **End** compares final reserves and cumulative pre- and post-fork catches. The timeline counts completed steps.
- **L17** shows two delayed but successful hunts. **L10** shows one loss. **L16** shows a late recovery. **L51** shows a transfer with an empty place register. Use the pair menu for the other 60 cases. Four pairs have no eligible exchange.
- The gold diamond is the partner's remembered body position. A pale diamond indicates a locally acquired place. A record can expire. An orange marker shows a prey available for the displayed transition. A cross marks capture. The two colors of larvae and orange food are viewer conventions.
- Use the comparison menu to transfer only the place record or to transfer both memories and discard subsequent new places. The latter branch still updates associative memory. It can use the original donor place until replacement or expiry.

## Reproduce on Windows

Run from the repository root on the v0.5 pilot branch or from the extracted directory containing START.md. Use a clean Python 3.12 environment. The original run used CPython 3.12.16 on Linux, NumPy 2.3.5 and SciPy 1.17.0. Confirmed exact reproduction on the same platform with a different worker count. Floating-point behavior can vary between platforms. The portable archive includes the minimal earlier source files.

```powershell
$ErrorActionPreference = 'Stop'
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
$module = 'v0_5.experiments.exp_004_crossed_lines'
$out = Join-Path (Get-Location) ('exp004-repeat-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
python -m pip install numpy==2.3.5 scipy==1.17.0
if ($LASTEXITCODE) { throw 'Package installation failed' }
python -B -m "$module.verify"
if ($LASTEXITCODE) { throw 'Package validation failed' }
python -B -m "$module.simulate" --workers 2 --out "$out"
if ($LASTEXITCODE) { throw 'Simulation failed' }
foreach ($stage in @('analyze','spatial','viewer')) {
    python -B -m "$module.$stage" --out "$out"
    if ($LASTEXITCODE) { throw "Failed at $stage" }
}
python -B -m "$module.verify" --repeat "$out"
if ($LASTEXITCODE) { throw 'Repeat differed' }
Start-Process (Join-Path $out 'Seed-EXP004.html')
```

The repeat writes to a new directory. Verification checks package and source hashes, uncompressed traces, initial cases, protocol and configuration, all outcome tables and the complete HTML. Keep assertions enabled.

## Evidence map

| Path | Contents |
| --- | --- |
| PROTOCOL.md, config.json | Locked assignment and criteria. The full head at the time of the protocol is recorded in results/design.json. |
| simulate.py | Matched worlds, independent checkpoint copies, transfers and event tracing. |
| analyze.py, spatial.py | Primary counts and validation, paired bootstrap estimates and post hoc spatial analysis. |
| results/traces/L*.json.gz | One archive per pair. Each axis has one original history and its eligible continuations. Includes pre-action prey, captures, post-action pose, signed energy change, stored place timestamp, association updates and actions. The timestamp identifies the pose in the source history. |
| results/design.json, results/digests.json | Cases, generator seeds, source checksums and uncompressed case hashes. Only the first pose and its role seed enter the solitary trial. |
| results/training.csv, results/continuations.csv | All starts and branches. First catch and gain are offsets since the start of each segment. Unpaired own-only survivors have paired = 0. |
| results/contrasts.csv | One comparison per paired recipient. Action, use and pose divergence times are absolute. The two gain columns are delays from 512. |
| results/summary.csv, results/paired.csv | Totals, means and within-recipient contrasts. Higher values count as improvements for the outcomes in the latter file. |
| results/meals.csv, results/validation.json | Capture-level rows and validation counts. Pre-fork captures are stored once per original. |
| results/spatial.csv, results/spatial_summary.csv | Exploratory geometric measurements. Rows use both copies alive through each window. Separate summaries keep the same survivors across all windows. |
| viewer.py, viewer.html | Embedded data builder and HTML template. Display positions round to 1/4,000 body length, prey to 1/1,000,000, heading to 0.0001 radian, turn to 0.01 degree before label rounding. |
| verify.py, SHA256SUMS | Read-only validation and optional comparison with a new run. |
