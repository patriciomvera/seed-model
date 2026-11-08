# EXP-007 — Two larvae competing for moving prey

Fixed local cohort: 16/16 bundles, 160/160 worlds, 256/256 individual lives. Every assigned case, including deaths and no-capture lives, is retained.
Freeze: `12599aafa4b711602b9b97b7490c92b56105958a`. Input identity: `e78bd8680c293214e40163882c6387fa2cac5c54f4f71c0ed7a084c03071bb20`.

All arms retain EXP-006 Part A L/D, original recovery, 10-degree hunting alignment and unchanged resources/physics. S averages each role in its own full-supply solitary world; P shares prey only; B adds contact; C adds visibility/occlusion. No Part B pivot or social rule is used.

Nominal 95% percentile intervals use 20,000 paired whole-bundle bootstrap resamples, eight cases per color stratum. The cohort is exploratory with no precision guarantee or significance/selection gate. Successive environmental contrasts include downstream consequences and are not independent mechanisms.

## Restricted reserve contrasts

| Arm / contrast | Case-mean estimate [95% interval] |
| --- | --- |
| L / P−S | -0.045133 [-0.146870, +0.056215] |
| L / B−P | -0.070046 [-0.160733, +0.024873] |
| L / C−B | -0.057467 [-0.148923, +0.030193] |
| L / C−S | -0.172647 [-0.262044, -0.078537] |
| D / P−S | -0.117483 [-0.191235, -0.046237] |
| D / B−P | -0.075448 [-0.143709, -0.003585] |
| D / C−B | -0.091801 [-0.163093, -0.023362] |
| D / C−S | -0.284732 [-0.384403, -0.186826] |
| (L C−S) − (D C−S) | +0.112085 [+0.013465, +0.230047] |

Primary is L C−S. Switching both animals between L and D is a dyad-level matched control, not a focal-only memory effect.

## Individual feeding and survival

| Arm/mode | Mean R | Mean captures | Mean absorbed | Mean longest capture-free gap | Mean late captures | 0/1/2 survivors per bundle | Role 1 / role 2 survivors |
| --- | --- | --- | --- | --- | --- | --- | --- |
| L/S | 0.400734 | 10.469 | 2.194824 | 543.812 | 1.469 | [8, 6, 2] | 5/16 / 5/16 |
| L/P | 0.355601 | 8.688 | 1.908691 | 601.594 | 0.844 | [10, 6, 0] | 2/16 / 4/16 |
| L/B | 0.285555 | 6.844 | 1.421265 | 704.781 | 0.906 | [12, 4, 0] | 2/16 / 2/16 |
| L/C | 0.228088 | 4.562 | 1.030518 | 788.594 | 0.344 | [14, 2, 0] | 0/16 / 2/16 |
| D/S | 0.483954 | 12.406 | 2.616577 | 467.281 | 1.500 | [8, 5, 3] | 6/16 / 5/16 |
| D/P | 0.366471 | 9.156 | 1.832153 | 627.438 | 1.281 | [9, 7, 0] | 2/16 / 5/16 |
| D/B | 0.291024 | 6.875 | 1.482788 | 694.344 | 0.781 | [11, 5, 0] | 3/16 / 2/16 |
| D/C | 0.199222 | 4.031 | 0.896484 | 828.812 | 0.344 | [13, 3, 0] | 1/16 / 2/16 |

For S, the survivor count combines the two matched solitary lives, not a shared world. INDIVIDUALS.csv lists all 256 lives, role/start side, capture gaps, late feeding, reserve, exhaustion, energy components and early coverage. Full JSON retains every individual window; a healthy partner never replaces an exhausted individual.

## Capture imbalance

| Arm | S | P | B | C | C−S [95% interval] |
| --- | --- | --- | --- | --- | --- |
| L | 9.812 | 8.750 | 9.188 | 5.375 | -4.437500 [-8.312500, -0.437500] |
| D | 8.312 | 11.312 | 9.500 | 5.688 | -2.625000 [-6.125000, +0.750000] |

## Resource allocation, contact and visibility

| Arm/mode | Observed contests | Joint-alive world steps | Contest rate/100 joint steps | Replenishments | Mean unavailable prey/transition counts per world |
| --- | --- | --- | --- | --- | --- |
| L/S | 0 | 0 | None | 333 | 83.438 |
| L/P | 0 | 6484 | 0.0 | 278 | 139.000 |
| L/B | 0 | 4864 | 0.0 | 219 | 109.500 |
| L/C | 1 | 4466 | 0.02239140170174653 | 146 | 73.000 |
| D/S | 0 | 0 | None | 397 | 99.250 |
| D/P | 2 | 5803 | 0.03446493193175944 | 291 | 146.125 |
| D/B | 1 | 4755 | 0.02103049421661409 | 220 | 110.000 |
| D/C | 1 | 3825 | 0.026143790849673203 | 129 | 64.500 |

A simultaneous contest requires both mouths eligible for the same available prey. One uniform winner receives it; other claimants and exclusive captures are separate. Unavailability/reappearance describes sequential depletion only, not what an organism saw or wanted. No tie RNG is consumed without a tie. Body contact transfers no energy.

| Arm/mode | Early active role-steps | Joint-alive role-steps | Peer visible steps (all) | Peer contacts (all) | Peer translation blocks / static translation blocks (all) | Eligible / positive credit / negative credit / retrieval | Changed final / realized turn / realized translation (all) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| L/S | 4096 | 0 | 0 | 0 | 0 / 2766 | 4075 / 27 / 296 / 2593 | 424 / 408 / 12 |
| L/P | 4096 | 12968 | 0 | 0 | 0 / 3203 | 4636 / 28 / 265 / 2653 | 389 / 357 / 10 |
| L/B | 4096 | 9728 | 0 | 1624 | 1421 / 2286 | 3057 / 26 / 175 / 1620 | 244 / 225 / 4 |
| L/C | 4096 | 8932 | 4141 | 2098 | 2003 / 1554 | 2394 / 18 / 114 / 1163 | 170 / 157 / 9 |
| D/S | 4096 | 0 | 0 | 0 | 0 / 3667 | 4870 / 0 / 0 / 0 | 0 / 0 / 0 |
| D/P | 4096 | 11606 | 0 | 0 | 0 / 3268 | 3920 / 0 / 0 / 0 | 0 / 0 / 0 |
| D/B | 4096 | 9510 | 0 | 1854 | 1698 / 2504 | 3256 / 0 / 0 / 0 | 0 / 0 / 0 |
| D/C | 4096 | 7650 | 3535 | 2024 | 1983 / 1601 | 2127 / 0 / 0 / 0 | 0 / 0 / 0 |

Counts are recorded transitions, not independent animals; simultaneous static/peer rejection can contribute to both columns. Full JSON separates retrieval, changed proposals, overrides, motion, static/peer rotation blocking, visible surfaces, joint/early exposure and before/after-partner-death windows. Undefined rates stay null with zero contributing exposure. Death-conditioned summaries are descriptive; no 128-step survival invariant is assumed.

## Local artifacts and limits

Report: `C:\seed-world-model\v0_4\experiments\exp_007_dyadic_competition\RESULTS.md`
Playback: `C:\seed-world-model\v0_4\experiments\exp_007_dyadic_competition\results\e78bd8680c293214e40163882c6387fa2cac5c54f4f71c0ed7a084c03071bb20\playback.html`
Checkpoints: `C:\seed-world-model\v0_4\experiments\exp_007_dyadic_competition\results\e78bd8680c293214e40163882c6387fa2cac5c54f4f71c0ed7a084c03071bb20\checkpoints`

The default synchronized view is C L/L beside C D/D, both larvae in each panel, trails off. P/B/C and S1/S2 can be selected. Role outlines, individual energy/captures, contested prey, replenishment and verified contact are observer overlays. Representatives are fixed case IDs 000/007/015; all cases remain available.

This comparison does not establish strategic competition, recognition, aggression, predation or schooling, and does not clear migration or reopen EXP-006B. No cohort extension, parameter sweep or remote simulation was used.

```powershell
Set-Location C:\seed-world-model
python v0_4/experiments/exp_007_dyadic_competition/run.py --evaluate --workers 2
python v0_4/experiments/exp_007_dyadic_competition/run.py --validate --analyze --render
Start-Process 'C:\seed-world-model\v0_4\experiments\exp_007_dyadic_competition\results\e78bd8680c293214e40163882c6387fa2cac5c54f4f71c0ed7a084c03071bb20\playback.html'
```

Never prepare or reseal completed evidence. Compatible complete checkpoints are validated and reused; incomplete worlds restart from their fixed assignments. Large checkpoints/playback stay local with compressed/artifact hashes. See the independent execution seal and ENGINEERING.md.
