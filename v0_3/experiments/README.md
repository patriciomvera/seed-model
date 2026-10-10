# v0.3 experiments

**Status: v0.3 development stage CLOSED — 2026-10-10.**

The [canonical closure](../../docs/v0_3/V0_3_CLOSURE.md) separates the earlier
S0 evidence from central EXP-005/006 moving-prey evaluations (896 lives) and
supplementary EXP-007 (384 lives). These counts are not the total for all v0.3
experiments. Historical protocols and reports remain unchanged.

This directory preserves experiment designs and their auditable records. It is
not an authorization to run a campaign. Any future design must derive from the provisional
hypotheses and operational decisions in [the canonical v0.3 record](../../docs/v0_3/README.md),
declare the organism-accessible signals and action rule, and preserve passive observer records
as distinct from organism memory.

[`exp_001_s0_memory_pilot/`](exp_001_s0_memory_pilot/PROTOCOL.md) contains its fixed protocol,
configuration, prepared manifest, direct runner, analysis definition, auditable outputs, and
[report](exp_001_s0_memory_pilot/REPORT.md). Its conclusions are limited to that fixed pilot.
See the dated [EXP-001 erratum](../../docs/v0_3/EXP_001_ERRATA.md) for a smoke/evaluation overlap
identified after the frozen report; frozen experiment artifacts remain unchanged.

[`exp_002_s0_representation_comparison/`](exp_002_s0_representation_comparison/PROTOCOL.md)
contains the prospective three-arm S0 representation comparison, its frozen configuration and
manifests, runner, passive observer records, analysis, and report.

[`exp_003_s0_navigation/`](exp_003_s0_navigation/README.md) preserves the historical navigation experiment.

[`exp_004_s0_food_value_response/`](exp_004_s0_food_value_response/README.md) is the separate
prospective fixed-source food-value response experiment, with a three-condition, three-arm,
1,024-transition continuous-life evaluation and its own freeze, analysis, figures, and report.

[`exp_005_visual_prey_pursuit/`](exp_005_visual_prey_pursuit/README.md) is the completed
two-condition, three-arm visual small-prey evaluation. Its report keeps evaluated-world utility
distinct from biological validation and learned food recognition.

[`exp_006_relative_motion_action_learning/`](exp_006_relative_motion_action_learning/REPORT.md)
records the completed four-arm evaluation. Its intended adaptive-minus-frozen
reserve advantage was not demonstrated; the tested guidance implementation was
unfavorable in moving_slow. Frozen refers only to relative-action value learning.

[`exp_007_delayed_energy_return/`](exp_007_delayed_energy_return/REPORT.md)
preserves supplementary delayed-versus-short results. Read its
[provenance archive](exp_007_delayed_energy_return/PROVENANCE_ARCHIVE.md): the
available source matches the recorded input identity, but the historical Git
label does not identify a complete EXP-007 executable freeze.

**2026-09-21 forward-looking note.** The [biological benchmark direction](../../docs/v0_3/BIOLOGICAL_BENCHMARK_DIRECTION.md)
applies from EXP-005 planning onward. It records a selected reference family and comparator, not
an EXP-005 protocol or a relabeling of EXP-001–EXP-004 as biological validation experiments.
