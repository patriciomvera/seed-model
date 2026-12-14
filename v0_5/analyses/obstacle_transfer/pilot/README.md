# Seed Model v0.5 · Obstacle transfer pilot

Open **Seed-v05-Obstacle-Transfer.html** in a desktop browser. The replay includes the complete set of pairs and works offline without a Python installation. The **O02** shortcut shows four copies of the same recipient. Press **End** to compare survival or **First split** to see where their movements first differ. Press **Birth** to watch the two original histories.

Read [RESULTS.md](RESULTS.md) for the findings, [PROTOCOL.md](PROTOCOL.md) for the local plan and [the parent experiment](https://github.com/patriciomvera/seed-model/tree/bdbb2467671cc0b95e05b89656c5a0afb1143e13/v0_5/experiments/exp_004_crossed_lines) for the source controller. This exploratory supplement has no official experiment number or external registration. The bundle leaves the parent checkout unchanged.

## Evidence

- `data/starters.csv` includes every initial larva, including pre-transfer losses. B means obstacles with food and C means food in open water.
- `data/continuations.csv` contains 184 matched continuations and 41 unmatched survivors. `own` keeps memory, `swap` copies both stores, `place` copies the food-location record and `cue` copies the visual associations. A blank delay means no later catch.
- `data/within_host.csv` reports alternative minus own outcomes. Command and pose fields are absolute first divergence steps. A blank means no observed divergence over the shared lifetime.
- `data/paired_effects.csv` reports B memory minus C memory averaged over the two directions in each complete pair. `data/summary.json` includes totals and bootstrap intervals. In its change counts the sign order is positive, zero, negative.
- `data/traces/O*.json.gz` contains lossless JSON per pair, including checkpoint and random states, transitions and end signatures. Frames store the prey offered on that step and the post-action body. The HTML rounds coordinates for display. Statistics come from the source traces.
- `data/design.json` records the source revision, runtime versions and local design hashes. `data/digests.json` contains SHA-256 hashes of uncompressed pair traces. `data/additional_checks.json` covers post hoc motion checks and runs of restricted movement. `SHA256SUMS` covers all distributed files except itself.

## Reproduce from PowerShell

Extract the archive, open PowerShell in the extracted folder and use Git and Python 3.12. The recorded environment used Python 3.12.16, NumPy 2.3.5 and SciPy 1.17.0. The same commands also work with an existing clean checkout by setting SEED_ROOT to its absolute path after verifying the exact revision. Use a new output directory each time. Keep Python assertions enabled.

```powershell
python -B verify.py
git clone -c core.autocrlf=false https://github.com/patriciomvera/seed-model.git seed-source
git -C seed-source switch --detach bdbb2467671cc0b95e05b89656c5a0afb1143e13
if ((git -C seed-source rev-parse HEAD) -ne 'bdbb2467671cc0b95e05b89656c5a0afb1143e13') { throw 'Unexpected revision' }
python -m venv .venv
$py = Join-Path $PWD '.venv\Scripts\python.exe'
& $py -m pip install numpy==2.3.5 scipy==1.17.0
$env:SEED_ROOT = (Resolve-Path .\seed-source).Path
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:PYTHONUTF8 = '1'
& $py -B engineering.py
& $py -B simulate.py --workers 4 --out rerun
& $py -B analyze.py --data rerun
& $py -B check.py --data rerun
& $py -B verify_places.py --data rerun
& $py -B verify.py --rerun rerun
& $py -B build.py --data rerun --out replay.html
Start-Process .\replay.html
```

The first command uses the Python standard library. Full simulation also requires the pinned parent repository. On Linux or macOS set the same environment variables with `export` and invoke the scripts with your environment's Python. One worker is sufficient. Different platforms or math libraries may yield floating-point differences. The final trace check compares decompressed content so compression metadata is irrelevant. The bundled HTML template includes the narrative and summary for this exact set of runs. Reuse it for matching traces only.

## Checks and scope

`engineering.py` runs cases outside the evaluation set to test vision, occlusion, collision, clear passage and agreement with four short parent histories. Pre-run fixture adjustments selected the intended axis and compared matching initial food states. The evaluation used all 64 assigned pairs once per run. `simulate.py` uses the obstacle-aware collision resolver from v0.4 for nearby objects and the v0.5 movement code elsewhere. It checks body validity during the obstacle phase. `analyze.py` verifies checkpoint interventions and produces the tables. `check.py` and `verify_places.py` add post hoc motion, example and place checks. `build.py` packs the recordings into a standalone HTML file.

For analysis without a new simulation, copy the data directory to a fresh directory, install NumPy and run `analyze.py`, `verify_places.py` and `build.py` against the copy. Keep the packaged originals unchanged for checksum verification.
