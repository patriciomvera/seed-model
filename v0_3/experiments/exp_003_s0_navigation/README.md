# EXP-003 S0 navigation

This directory is the executable pre-run definition for the four-arm S0 navigation comparison. It is ready for the separately authorized evaluation, but contains no scientific evaluation records or conclusions.

From `v0_3/`, prepare only if rebuilding manifests is necessary, then run smoke:

```powershell
python experiments/exp_003_s0_navigation/run.py --verify-manifests
python experiments/exp_003_s0_navigation/run.py --smoke
python experiments/exp_003_s0_navigation/analyze.py --synthetic-check
```

The next bounded task may evaluate and analyze the frozen cohort with:

```powershell
python experiments/exp_003_s0_navigation/run.py --evaluate
python experiments/exp_003_s0_navigation/analyze.py
```

`--evaluate` is intentionally not run during preparation. It writes `results/evaluation.json.gz`; analysis produces summaries and SVG figures only from that saved payload.
