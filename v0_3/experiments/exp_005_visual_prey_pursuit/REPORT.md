# EXP-005 report: visual pursuit of slow prey

## Primary result

The frozen primary endpoint, full-horizon restricted reserve in `moving_slow`, was higher for `recovery_local_spatial` than `recovery_rom` by **0.23854**. The stratified whole-case descriptive 95% interval was **[0.15559, 0.31801]**, with 50 positive, 0 tied, and 14 negative paired case bundles. Restricted reserve is the fixed-horizon mean of post-transition reserve with a zero tail after terminal exhaustion. This supports utility of the evaluated spatial-memory package in this frozen world; it does not establish learned food recognition, predictive interception, biological equivalence, or a separately identified effect of each package component.

The validated payload checksum is `e777f6c8a9907cd6f109ebe851d3d27246d750e9da91d5d6a88094c37887986d`. Analysis used frozen `analyze.py` SHA-256 `8214d6d7eeb56cbda65374648393b5342fd12c079a235943c2a489301d744f17`, input identity `ab45e4e42ac0d4a92d9cf42a7848def14025c632ee0e80bd4416acc6d230116f`, and bootstrap seed `202609210501`. It used 384 unique evaluation lives only.

## Condition and arm summary

Values are means over 64 lives per cell. First-capture time is conditional on capture; no-capture lives are reported separately. “Captured then terminal” means a life fed at least once but later exhausted.

| Condition | Arm | Survivors / terminal | Reserve | No capture; captured then terminal | Mean captures; rate | First capture: lives; mean step | Absorbed; cap loss |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| static_small | recovery_rom | 18 / 46 | 0.4161 | 6; 40 | 9.05; 0.00883 | 58; 32.95 | 1.9518; 0.3099 |
| static_small | recovery_local | 14 / 50 | 0.3928 | 3; 47 | 8.47; 0.00827 | 61; 37.89 | 1.8567; 0.2605 |
| static_small | recovery_local_spatial | 33 / 31 | 0.5932 | 3; 28 | 18.91; 0.01846 | 61; 37.89 | 2.7904; 1.9362 |
| moving_slow | recovery_rom | 14 / 50 | 0.3861 | 5; 45 | 8.28; 0.00809 | 59; 35.95 | 1.8044; 0.2659 |
| moving_slow | recovery_local | 10 / 54 | 0.3559 | 3; 51 | 7.56; 0.00739 | 61; 35.74 | 1.7033; 0.1873 |
| moving_slow | recovery_local_spatial | 38 / 26 | 0.6246 | 3; 23 | 17.31; 0.01691 | 61; 35.74 | 2.9791; 1.3491 |

The installed organism acquired moving food without acquired state: 59/64 moving ROM lives captured at least once. Capture is therefore not learning evidence. Most nonspatial moving terminals followed capture (45/50 ROM and 51/54 local), so mortality is not solely absence of capture; the records do not identify a unique cause for later exhaustion.

## Secondary findings and diagnostics

Local minus ROM was -0.02337 [-0.09745, 0.05053] in static and -0.03020 [-0.10044, 0.04135] in moving. Spatial minus local was +0.20047 [+0.11934, +0.28184] in static and +0.26874 [+0.19794, +0.33913] in moving. Moving minus static was -0.03007 [-0.12454, +0.06540] for ROM, -0.03690 [-0.11059, +0.03693] for local, and +0.03137 [-0.06959, +0.13129] for spatial. Thus the matched control does not support a universal moving-prey penalty or advantage.

The primary contrast was +0.15951 [+0.09284, +0.22802] early and +0.31757 [+0.20549, +0.42500] late; observed late-minus-early change was +0.15807. This is an exposure-and-survival-conditioned observation, not proof that time produced learning. Moving spatial recorded means of 831.41 association updates, 97.41 retrieval hits, and 280.78 return transitions; local recorded 606.38 updates and 129.92 hits but no returns. These show acquired mechanisms and their permitted behavior path were active, not that a particular retrieval caused a capture.

Mean observer-only ambiguous pursuit episodes were 81.80 moving spatial, 39.31 ROM, and 35.28 local; candidate-loss counts were 67.14, 28.94, and 24.81. Compact candidates are not attributable to prey identity, so these are not verified target losses. Unproductive-return and recovery-specific aggregate diagnostics were not frozen separately; no causal claim is made about them. Moving spatial capture rates across the four fixed windows were 0.02130, 0.01685, 0.01544, and 0.01404; ROM rates were 0.01379, 0.00940, 0.00580, and 0.00336. Fixed denominators retain deaths.

## Trajectories, execution, and limits

The frozen selection rule yielded case `031` (lowest moving spatial reserve, 0.06995), `049` (smallest primary advantage, -0.57835), and `035` (median moving spatial reserve, 0.76430). The [trajectory atlas](results/figures/trajectory_atlas.png) shows all moving arms and matched static spatial panels. Case `049` is a counterexample to universal spatial advantage; case `035` shows repeated spatial-arm meetings/returns alongside a longer-lived path. These are observations, not evidence that an anchor caused each encounter or that prey motion was predicted.

The pre-freeze exposure left no usable record; the corrected smoke was disjoint and excluded. Atomic checkpoints survived bounded execution interruptions. A truncated interrupted final assembly is preserved untracked; monitored collection produced the validated payload used here. No canonical replay was specified, so none was run. Limits include bin-center visual sampling, possible near-mouth gaps, 32-substep contact, periodic nonreactive edible prey, no moving nonfood, ideal internal integration, and no separate memory-energy cost. Larval zebrafish remains a behavioral reference and Malik's work a separate computational comparator. EXP-004 is historical context only because its geometry and capture mechanics differ.

Artifacts: [analysis](results/analysis.json), [summary](results/reporting_summary.json), [paired reserve](results/figures/paired_restricted_reserve.png), [survival/captures](results/figures/survival_and_capture_outcomes.png), [time series](results/figures/energy_and_cumulative_captures.png), and [windows](results/figures/within_life_windows.png).
