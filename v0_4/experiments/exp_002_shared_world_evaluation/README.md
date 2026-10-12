# EXP-002 shared-world evaluation

See [the prospective protocol](PROTOCOL.md), [effective configuration](config.json),
[planning calculation](planning.json) and [engineering evidence](ENGINEERING.md).
The corrected controller and simulator are reused without modification. This
experiment has independent configuration, seeds, manifest, seal and checkpoints.

The evaluation is complete. [Results and interpretation](RESULTS.md) link all
case/individual outcomes, uncertainty, synchronized views and actual runtime.

Prepare and commit the execution snapshot before any evaluation worlds, then
seal once. Results commits retain that executable reference rather than resealing.
Run from repository root:

```powershell
python v0_4/experiments/exp_002_shared_world_evaluation/run.py --evaluate --workers 4
python v0_4/experiments/exp_002_shared_world_evaluation/run.py --validate --analyze --render
```

`--max-worlds N` limits new checkpoint writes during a collection session. Valid
complete worlds are reused; missing or incompatible cohorts cannot be analyzed.
Use `--workers 1` for sequential collection; each world owns its frozen random
streams. Parallel scheduling does not alter dynamics. Do not prepare/reseal at
the completed results commit. Preserve all downloaded case HTML files beside
the synchronized index; each case itself is self-contained for local playback.

44 independent bundles imply 176 worlds and 264 lives. Reserve is the sole primary
inferential endpoint. Spatial results are planned secondary summaries and joint
movement remains exploratory; none establishes a social mechanism or closes v0.4.
