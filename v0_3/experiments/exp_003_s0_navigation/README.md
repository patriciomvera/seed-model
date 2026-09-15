# EXP-003 S0 navigation

This directory contains the completed four-arm S0 navigation comparison, its frozen execution inputs, checkpoints, compressed records, analysis, and report. The original pre-run freeze is preserved and was superseded by the runner-integrity correction used for execution.

From `v0_3/`, prepare only if rebuilding manifests is necessary, then run smoke:

```powershell
python experiments/exp_003_s0_navigation/run.py --verify-manifests
python experiments/exp_003_s0_navigation/run.py --smoke
python experiments/exp_003_s0_navigation/analyze.py --synthetic-check
```

The executed commands were:

```powershell
python experiments/exp_003_s0_navigation/run.py --evaluate
python experiments/exp_003_s0_navigation/analyze.py
```

The payload is retained under its input-identity attempt directory and copied to `results/evaluation.json.gz` for the existing analysis entry point. Missing horizon-survival and selected trajectory figures remain deferred.
