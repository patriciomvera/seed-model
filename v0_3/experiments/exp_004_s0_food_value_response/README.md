# EXP-004: fixed-source food-value response

EXP-004 is a completed prospective S0 experiment asking how use of two visually identical fixed food sources changes when their finite energetic yields are swapped, and how that response develops across one continuous 1,024-transition life. It reuses the installed organism exactly; yields, source identity, place, availability, and all traces are simulator/observer information, not controller inputs.

The frozen protocol is in [PROTOCOL.md](PROTOCOL.md), executable inputs and provenance are in [FREEZE_RECORD.md](FREEZE_RECORD.md), and results and interpretation are in [REPORT.md](REPORT.md). `results/evaluation.json.gz` is the compressed final observer payload; `results/analysis.json` and `results/figures/` are derived artifacts. Smoke is engineering-only and excluded from analysis.

The architecture has a candidate-local associative mechanism for visible local candidates and, in the spatial arm, one latest positively reinforcing food-place anchor. It has no source-value comparison list, food category, map, route, learned steering, or preference bonus.
