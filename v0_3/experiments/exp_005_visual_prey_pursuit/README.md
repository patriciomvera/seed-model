# EXP-005: visual pursuit of slow prey

**Status: completed frozen evaluation and analysis.**

This prospective experiment evaluates two small prey conditions across 64 paired case bundles and
three inherited controller/memory arms: 384 planned 1,024-transition lifetimes. It measures visual
food acquisition and the contribution of existing memory packages; it does not establish semantic
food recognition, predictive interception, or biological equivalence. See the frozen
[protocol](PROTOCOL.md), [freeze record](FREEZE_RECORD.md), [report](REPORT.md), and
[execution metadata](results/execution_metadata.json).

Validate the fixed inputs before execution:

```powershell
python experiments/exp_005_visual_prey_pursuit/run.py --verify-manifests
```

Run a bounded, resumable evaluation batch (this example writes at most six new lifetimes; it never
changes their 1,024-transition horizon):

```powershell
python experiments/exp_005_visual_prey_pursuit/run.py --evaluate --max-lifetimes 6
```

Resume with the same command until all completed records exist, then assemble the strictly complete
campaign payload:

```powershell
python experiments/exp_005_visual_prey_pursuit/run.py --evaluate --max-lifetimes 6
python experiments/exp_005_visual_prey_pursuit/run.py --assemble
python experiments/exp_005_visual_prey_pursuit/analyze.py
```

`--case-start` and `--case-count` select a deterministic case slice. Checkpoints are atomic,
per-lifetime records under `results/attempts/<input-identity>/checkpoints/`; incompatible or corrupt
records are rejected rather than reused. Smoke uses its separate manifest and output directory.
