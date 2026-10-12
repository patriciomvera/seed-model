# EXP-003 food value and inert obstacles

See [the prospective protocol](PROTOCOL.md), [configuration](config.json),
[engineering evidence](ENGINEERING.md) and the prepared execution snapshot.
The organism and previous experiments are unchanged. A new scene builder crosses
B/C visibility, O0/O2 inert polygons and U/H0/H1 per-resource yields. All object
labels, positions and diagnostic values are observer-only.

From repository root, after preserving the committed execution seal:

```powershell
python v0_4/experiments/exp_003_food_value_obstacles/run.py --evaluate --workers 4
python v0_4/experiments/exp_003_food_value_obstacles/run.py --validate
python v0_4/experiments/exp_003_food_value_obstacles/run.py --analyze --render
```

Compatible atomic completed worlds are reused. --max-worlds N bounds new writes
in a collection session, not the scientific stopping rule. Never prepare/reseal
at a later results commit. The fixed cohort is 64 independent bundles, 768 worlds,
1536 lives, horizon 1024, excluding the 24 engineering smoke cells.

Analysis streams one bundle at a time. Early diagnostics are collected passively;
longer representative diagnostics reconstruct existing sensory scenes without
rerunning organisms. Object contribution is not recognition, and nearby blocked
motion is not verified obstacle contact. Exact commands and event definitions
are in PROTOCOL.md; historical and biological interpretation limits remain.
