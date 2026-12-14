# Seed Model v0.5 · G04 follow-up

Open **Seed-G04.html** offline. View the first panel alongside the two branches following the catch at 314. Choose **One place removed** or **Forward distance** for any of the 128 cases. Press **64 moves** for the analysis window, **88 moves** for the original trail duration. The markers show the last feeding place and the positions of prey offered on each step. Width and distance are expressed in body lengths.

Read RESULTS.md, DESIGN.md and CHECK.md for findings, selection and the two local design notes. This is exploratory work, without a new registered experiment number. No parent file was edited. The package contains the geometry pilot code used to rebuild the clear histories, so it does not require the earlier ZIP.

## PowerShell reproduction

Use an extracted archive, Git, Python 3.12 and a clean checkout at the indicated revision. The original environment used Python 3.12.16 on Linux, NumPy 2.3.5 and SciPy 1.17.0. Other math libraries can change floating-point trajectories. Use fresh output directories and keep assertions enabled.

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
& $py -B probe.py --workers 4 --out rerun/data
& $py -B measure.py --data rerun/data
& $py -B advance.py --workers 4 --data rerun/data --out rerun/speed
& $py -B fresh.py --workers 4 --out rerun/fresh
& $py -B verify.py --rerun rerun
& $py -B build.py --root rerun --out replay.html
Start-Process .\replay.html
```

On Linux and macOS set the same environment variables using export. The replay template includes interpretation for these exact runs. Use it with matching digests only.

## Evidence

- **data/traces** contains the 64 original C histories and post-catch branches, with checkpoints and random states. Original movements and terminal signatures were checked against the geometry pilot in the initial run. The frozen references.json file checks the same reconstructed C lives on subsequent runs. To verify directly against the old archive, optionally add --source followed by the path to its extracted data folder when running probe.py.
- **data/windows.csv** covers the original matched windows and selected G04 windows. **data/splits.csv** lists first changed poses. **data/summary.json** contains paired contrasts. **speed/advance.csv** includes the four advance rules with the source, y coordinate, distance and delay to the next catch where observed. The extra branches are in speed/*.json.gz.
- **fresh/** contains all additional assignments, windows, four-arm traces and summary contrasts. The same fields and units apply. Each *.json.gz is compressed lossless JSON. The browser uses rounded positions. All reported analysis uses the source precision.
- **run.py** and **baseline.py** are unmodified supporting modules from the geometry pilot. Run the entry points above. The displayed data were reconstructed twice with six and five workers and compared byte for byte. Browser tests covered 512 branches at 64 steps, the G04 windows, controls, three CSV exports and screen widths from 320 to 1,310 pixels.
