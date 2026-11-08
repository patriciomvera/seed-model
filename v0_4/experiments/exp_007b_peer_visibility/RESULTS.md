# EXP-007B — Does seeing the other larva change the next turn?

Part B of EXP-007. New obstacle-free lives on the original assignments; completed EXP-007 remains read-only. Fixed local cohort: 16 cases, 32 base worlds, 64 individual lives, horizon 1,024. Only the ordinary visible base advances. Counterfactuals are discarded one-step branches.

## Immediate visual steering

Primary: fraction of qualifying onset observations with an absolute wrapped difference in issued steering above 1e-6 rad. Both bodies are alive and not geometrically contacting at the start. Onsets include birth and are never selected using their next-step outcome. Zero encounters means no estimate. Intervals are nominal 95% whole-case bootstrap intervals, stratified by mapping, conditional on nonzero sampled exposure; all assigned case rows, including empty ones, are retained.

| Arm | Primary changed/encounters [95% interval] | Qualifying cases/16 | Qualifying roles/32 | Toward / away / equal | Changed actual rotation |
| --- | --- | --- | --- | --- | --- |
| L | 34/380 = 0.089474 [0.061797, 0.120548] | 16/16 | 32/32 | 22 / 12 / 346 | 33 |
| D | 53/388 = 0.136598 [0.106742, 0.164804] | 16/16 | 32/32 | 34 / 19 / 335 | 53 |

Toward/away compares absolute residual bearing to the peer’s fixed pre-step center after each issued turn. It does not use future peer positions. Actual rotation is recorded separately from the issued command; contact and wall rollback can limit it. L and D encounter sets can differ, so their fractions do not isolate an effect of associative learning.

## Food occlusion and retrieval

| Arm / readout | Changed/eligible observations [95% interval] |
| --- | --- |
| L / food_masked | 4/38 = 0.105263 [0.000000, 0.200000] |
| L / food_not_masked | 30/342 = 0.087719 [0.060423, 0.120588] |
| L / visibility_zero_value | 41/380 = 0.107895 [0.079625, 0.140000] |
| L / retrieval_visible | 23/243 = 0.094650 [0.068548, 0.119522] |
| L / retrieval_hidden | 20/220 = 0.090909 [0.055556, 0.122807] |
| D / food_masked | 15/52 = 0.288462 [0.189655, 0.384615] |
| D / food_not_masked | 38/336 = 0.113095 [0.084906, 0.139241] |

Food masking means an aligned eye/bin won by the visible peer becomes a prey surface in the hidden re-render. Both total food-bin counts and newly revealed bins are retained. Hiding removes the peer only from the focal sensor, revealing the background; physical bodies and the peer action remain.

The L zero-value comparison preserves memory and the same eligible-choice draw, setting retrieved value to zero for rescoring. Retrieval rows use eligible-choice denominators; visibility rows use all qualifying onsets. No memory wipe or base update is involved. A neutral peer supplies no signed hue key by itself. Removing costly obstacles also removes that source of adverse reinforcement.

L eligible-choice diagnostics (selection changes can be overridden before issue): `{'visible': {'eligible': 243, 'retrieval_hits': 114, 'nonzero_values': 114, 'changed_selected_alternative': 23, 'changed_issued_steering': 23}, 'hidden': {'eligible': 220, 'retrieval_hits': 98, 'nonzero_values': 98, 'changed_selected_alternative': 20, 'changed_issued_steering': 20}}`.

## Overrides and physical consequences

| Arm/branch | Body rotated | Recovery override | Return override | Wall interference | Same-step peer contact |
| --- | --- | --- | --- | --- | --- |
| L/visible | 363 | 0 | 83 | 0 | 38 |
| L/hidden | 355 | 0 | 114 | 0 | 37 |
| D/visible | 375 | 0 | 96 | 0 | 38 |
| D/hidden | 369 | 0 | 105 | 0 | 39 |

These counts refer to qualifying focal onset observations. Same-step contact is not an exclusion criterion. Event rows retain issued angles, actual rotation and both branch flags. No static-object surface, collision or charge is present; boundary walls and original peer physics remain.

## Lives and complete case evidence

| Arm | Captures | Survivors /32 | 0/1/2 survivors per dyad | Mean reserve | Negative credited updates | Static charges | No-encounter cases |
| --- | --- | --- | --- | --- | --- | --- | --- |
| L | 407 | 10/32 | [6, 10, 0] | 0.430809 | 0 | 0.0 | none |
| D | 380 | 14/32 | [2, 14, 0] | 0.463508 | 0 | 0.0 | none |

Survival and captures describe the lives and are not the test of visual steering. CASE_COUNTS.csv retains all 32 case/arm rows, ROLE_COUNTS.csv all 64 assigned roles, INDIVIDUALS.csv all 64 lives, and ENCOUNTERS.csv every qualifying onset. Raw visibility onsets and contact exclusions are listed even when no onset qualifies.

| Case | Arm | Qualifying onsets | Changed issued | Fraction | Toward / away / equal | Food masked |
| --- | --- | --- | --- | --- | --- | --- |
| 000 | L | 27 | 0 | 0.0 | 0 / 0 / 27 | 0 |
| 000 | D | 49 | 8 | 0.16326530612244897 | 5 / 3 / 41 | 6 |
| 001 | L | 18 | 5 | 0.2777777777777778 | 3 / 2 / 13 | 1 |
| 001 | D | 15 | 3 | 0.2 | 2 / 1 / 12 | 1 |
| 002 | L | 18 | 3 | 0.16666666666666666 | 2 / 1 / 15 | 0 |
| 002 | D | 33 | 4 | 0.12121212121212122 | 3 / 1 / 29 | 4 |
| 003 | L | 24 | 2 | 0.08333333333333333 | 2 / 0 / 22 | 2 |
| 003 | D | 29 | 2 | 0.06896551724137931 | 1 / 1 / 27 | 2 |
| 004 | L | 4 | 0 | 0.0 | 0 / 0 / 4 | 1 |
| 004 | D | 4 | 0 | 0.0 | 0 / 0 / 4 | 1 |
| 005 | L | 37 | 4 | 0.10810810810810811 | 1 / 3 / 33 | 2 |
| 005 | D | 40 | 6 | 0.15 | 4 / 2 / 34 | 5 |
| 006 | L | 29 | 1 | 0.034482758620689655 | 1 / 0 / 28 | 4 |
| 006 | D | 23 | 6 | 0.2608695652173913 | 4 / 2 / 17 | 5 |
| 007 | L | 20 | 4 | 0.2 | 4 / 0 / 16 | 0 |
| 007 | D | 12 | 1 | 0.08333333333333333 | 0 / 1 / 11 | 2 |
| 008 | L | 11 | 1 | 0.09090909090909091 | 1 / 0 / 10 | 1 |
| 008 | D | 27 | 3 | 0.1111111111111111 | 1 / 2 / 24 | 3 |
| 009 | L | 19 | 3 | 0.15789473684210525 | 2 / 1 / 16 | 4 |
| 009 | D | 32 | 1 | 0.03125 | 1 / 0 / 31 | 1 |
| 010 | L | 22 | 1 | 0.045454545454545456 | 0 / 1 / 21 | 2 |
| 010 | D | 15 | 2 | 0.13333333333333333 | 1 / 1 / 13 | 3 |
| 011 | L | 36 | 4 | 0.1111111111111111 | 1 / 3 / 32 | 7 |
| 011 | D | 36 | 7 | 0.19444444444444445 | 6 / 1 / 29 | 8 |
| 012 | L | 26 | 2 | 0.07692307692307693 | 2 / 0 / 24 | 3 |
| 012 | D | 12 | 2 | 0.16666666666666666 | 1 / 1 / 10 | 1 |
| 013 | L | 27 | 1 | 0.037037037037037035 | 1 / 0 / 26 | 2 |
| 013 | D | 22 | 3 | 0.13636363636363635 | 1 / 2 / 19 | 5 |
| 014 | L | 24 | 1 | 0.041666666666666664 | 0 / 1 / 23 | 2 |
| 014 | D | 16 | 3 | 0.1875 | 3 / 0 / 13 | 2 |
| 015 | L | 38 | 2 | 0.05263157894736842 | 2 / 0 / 36 | 7 |
| 015 | D | 23 | 2 | 0.08695652173913043 | 1 / 1 / 21 | 3 |

## Reproduction and limits

Freeze `971c4f3a5ce74a114bf3fe7fcc07e9b578283fea`; input identity `ad7426668ff90e48deff7733ae1bb03e403c1f52b2d85b64720e6c2ad6c40ea3`.
Playback starts at 008 for illustration, with every case and both arms selectable. It shows the common snapshot followed by visible and hidden one-step outcomes, both larvae in each panel, focal role and food occlusion. A case with no qualifying encounter explicitly says so. Full-life L/D playback is separate within the same viewer; the encounter branches are not independently evolving trajectories. Trails default off.

A response establishes only an immediate effect of seeing a body or losing sight of prey. It does not establish peer recognition, intentional pursuit, a bite, or the absence of such behaviors in other circumstances. These reused assignments are not an independent replication of EXP-007. No migration, tuning, sweep, additional cohort or remote simulation was used.

```powershell
Set-Location 'C:\seed-world-model'
python -m v0_4.experiments.exp_007b_peer_visibility.run --evaluate --workers 2 --validate --analyze --render
Start-Process 'C:\seed-world-model\v0_4\experiments\exp_007b_peer_visibility\results\ad7426668ff90e48deff7733ae1bb03e403c1f52b2d85b64720e6c2ad6c40ea3\playback.html'
```

Do not prepare or reseal completed EXP-007 or EXP-007B. Large checkpoints and playback remain local with committed hash manifests.
