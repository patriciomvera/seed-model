# Seed Model v0.5 · Triangle, row, open water

Open **Seed-Geometry.html** locally in a browser. All frames and controls work offline. [RESULTS.md](RESULTS.md) gives the results. [PLAN.md](PLAN.md) records the exploratory design written before outcome collection. The blank and recovery checks were added after inspecting outcomes. This is a local supplement without an assigned experiment number or external registration.

- In view 02 start at birth, switch the middle barrier at 96 and clear the arena at 192. The test ends at 256. The original histories continue to 1,024 or exhaustion.
- In view 03 the two donors and C are shown until 192. Three C copies then start in the same physical state. Views 04 and 05 isolate the food place and visual associations.
- View 06 compares both donors with empty memory. View 07 selects only the 11 triangle → row histories with a pending recovery at removal. Select G57 and step from 192 to 193. The body, energy and random states are identical across its three recovery panels.

## Reproduce with PowerShell

Use an extracted archive, Git and Python 3.12. The original Linux environment used Python 3.12.16, NumPy 2.3.5 and SciPy 1.17.0. The existing Seed Model source is required for simulation. A clean checkout of the pinned revision can replace the clone step. Use fresh output directories and leave Python assertions enabled.

```powershell
python -B verify.py
git clone -c core.autocrlf=false https://github.com/patriciomvera/seed-model.git seed-source
git -C seed-source switch --detach bdbb2467671cc0b95e05b89656c5a0afb1143e13
if ((git -C seed-source rev-parse HEAD) -ne 'bdbb2467671cc0b95e05b89656c5a0afb1143e13') { throw 'Unexpected source revision' }
python -m venv .venv
$py = Join-Path $PWD '.venv\Scripts\python.exe'
& $py -m pip install numpy==2.3.5 scipy==1.17.0
$env:SEED_ROOT = (Resolve-Path .\seed-source).Path
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:PYTHONUTF8 = '1'
& $py -B preflight.py
& $py -B run.py --out rerun --workers 4
& $py -B analyze.py --data rerun
& $py -B verify.py --rerun rerun
& $py -B audit.py --data rerun --out repeated-order.csv
& $py -B blank.py --data rerun --out new-blank --workers 4
& $py -B recovery.py --data rerun --out new-recovery --workers 4
& $py -B build.py --data rerun --blank new-blank --recovery new-recovery --out replay.html
Start-Process .\replay.html
```

On Linux and macOS set equivalent environment variables with export. The standard-library verifier checks the distributed files and uncompressed main traces. Different platforms may yield floating-point differences. The viewer contains an interpretation specific to this exact dataset. Use it with matching results only. The package includes the prior pilot script unchanged as baseline.py for motion and sensing. Use run.py as the new entry point.

## Evidence guide

- data/design.json contains the source revision, input hashes and environment versions. data/digests.json contains one SHA-256 per uncompressed set. Each data/traces/G*.json.gz holds the full pre and post trajectories with starting states, random streams, issued and effective commands, prey, catches and terminal signatures. The opening records contain the donor state when relevant. The browser rounds positions for display. Numerical tests use the unrounded trajectories.
- data/sets.csv gives assignments and feasible orders. data/outcomes.csv has 701 continuations. Arm labels T, H and C are the original histories. TH and HT are the two orders. M, P and A prefixes mean both stores, place only and associations only. The final letter identifies the donor. All partial transfers stop at 256. A blank first capture or entry indicates none within its recorded window.
- data/sites.csv has one row per matched contrast. The first letter of tt, th, ht or hh identifies the donor or final layout, the second identifies the visited site. Pose and command fields give the first difference by step 256. The ever_pose field extends to the shared observation horizon. data/summary.json contains aggregate estimates and sensitivity checks.
- order_check.csv lists immediate controller modes and site occupancy by original history. blank/ and recovery/ contain separate follow-up traces, digests and CSV summaries. In recovery.csv the command and pose columns give the first difference from the original through their common lifetime.
- SHA256SUMS covers all distributed files except itself. The main run has 395,802 simulated steps. Counting the shared 96-step prefixes again in the order branches gives 407,802 stored transitions. Extra controls are separate.

## Verification

Off-grid checks tested occlusion, blocking, release, rejection of an invalid switch and equivalence of split and continuous histories. The main runs with seven and five workers matched byte for byte, including tables. The motion audit rechecked 1,902 steps against the full polygon solver. The offline viewer was exercised across 395 set/view combinations and all five CSV exports. Nothing in the parent repository was changed.
