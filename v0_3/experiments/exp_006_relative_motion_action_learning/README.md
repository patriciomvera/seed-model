# EXP-006: relative-motion action learning

**Status: completed fixed-input evaluation.** The compatible 512-cell evaluation payload,
prospective analysis, figures, and limitations are recorded in [REPORT.md](REPORT.md).

The protocol declares four matched arms: legacy local/spatial, guided local/spatial, relative
frozen, and relative adaptive. It does not execute lifetimes or report results. Generate and
validate deterministic prospective manifests only with:

```powershell
python experiments/exp_006_relative_motion_action_learning/manifest_tool.py --write --validate
```
