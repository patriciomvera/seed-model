# EXP-007 — Two larvae competing for moving prey

## Findings after the fixed local collection

All 16 bundles, 160 worlds and 256 lives completed and passed the frozen mechanical checks. Original Part A recovery, 10-degree alignment, learning/motor support, resources and physics remain fixed. L/L and D/D are compared within the same fresh bundles. The total-effect interaction switches both animals together.

The primary L C−S reserve estimate is -0.172647 [-0.262044, -0.078537]. D C−S is -0.284732 [-0.384403, -0.186826]. The difference in those total effects is +0.112085 [+0.013465, +0.230047]. Both arms therefore lost reserve in full pairs in this cohort. L had a smaller estimated decline, but its solitary baseline was also lower (0.400734 versus D 0.483954). Full-pair means were 0.228088 and 0.199222. This does not establish a general L advantage, superior survival or social behavior.

For L, all three separate reserve component intervals (P−S, B−P and C−B) include zero. Those components are inconclusive at this workload even though their means are negative. For D, all three component intervals lie below zero. These successive environmental comparisons include downstream changes in trajectories, feeding and exposure; they are not independent causal mechanisms. The intervals are nominal exploratory intervals, not simultaneous coverage or a selection gate. The complete reserve component table is in [RESULTS.md](RESULTS.md).

## Paired feeding, survival and movement outcomes

Case means average the two roles first. Each entry is mean difference [nominal 95% whole-bundle interval], with all 16 bundles retained. Capture gaps include initial and terminal tails, including exhaustion. Moving rate uses active individual transitions. Survivor differences are fractions, so −0.25 is a 25 percentage-point decrease.

| Frozen endpoint | L C−S | D C−S | Difference in total effects (L−D) |
| --- | --- | --- | --- |
| R | -0.172647 [-0.262044, -0.078537] | -0.284732 [-0.384403, -0.186826] | +0.112085 [+0.013465, +0.230047] |
| captures | -5.906250 [-8.750000, -3.000000] | -8.375000 [-11.468750, -5.312500] | +2.468750 [-0.406250, +5.875000] |
| absorbed_energy | -1.164307 [-1.712775, -0.605713] | -1.720093 [-2.386597, -1.062863] | +0.555786 [-0.035779, +1.225717] |
| longest_capture_free | +244.781250 [+130.593750, +353.845312] | +361.531250 [+229.218750, +494.001562] | -116.750000 [-259.593750, +4.596094] |
| late_captures | -1.125000 [-1.875000, -0.468750] | -1.156250 [-2.187500, -0.218750] | +0.031250 [-0.843750, +1.000000] |
| survivor | -0.250000 [-0.406250, -0.125000] | -0.250000 [-0.468750, -0.031250] | +0.000000 [-0.187500, +0.187500] |
| moving_rate | -0.112775 [-0.199871, -0.025087] | -0.139806 [-0.231162, -0.055752] | +0.027031 [-0.064142, +0.130902] |
| absolute_capture_difference | -4.437500 [-8.312500, -0.437500] | -2.625000 [-6.125000, +0.750000] | -1.812500 [-6.750000, +3.312500] |

[CONTRAST_ESTIMATES.csv](CONTRAST_ESTIMATES.csv) provides all 72 frozen endpoint/contrast estimates and intervals, including every P−S, B−P and C−B comparison. [PAIRED_CONTRASTS.csv](PAIRED_CONTRASTS.csv) retains the 16 individual bundle contrasts. No transition-level pseudo-replication or historic-cohort comparison is used.

L captures decreased from 335 across the 32 matched solitary lives to 146 across 32 full-pair lives; D decreased from 397 to 129. Full C included six no-capture L lives and nine no-capture D lives. L survivors fell from 10/32 to 2/32; D from 11/32 to 3/32. The paired survival decrease is therefore the same 25 percentage points in both arms, despite the positive reserve interaction. Feeding and survival interaction intervals include zero.

No C dyad had two survivors: L had 14/16 dyads with zero and 2/16 with one; D had 13/16 with zero and 3/16 with one. L role 1 had zero survivors and role 2 had two; D had one and two. All 256 individual rows remain in [INDIVIDUALS.csv](INDIVIDUALS.csv), including reserve, captures, absorbed energy, gaps, late feeding, exhaustion and ledger components. The complete 0/1/2 and role tables for every condition are in RESULTS.md.

Absolute capture imbalance decreased in C, especially L, while feeding declined and many pairs exhausted. A smaller count difference is not evidence of fairer allocation or better feeding. [Fixed representative descriptions](REPRESENTATIVE_OBSERVATIONS.md) show the surviving/exhausted split in case 000, the identical L/D C outcomes in case 007, and actual retrieval-related turns in case 015. They are explicitly post-hoc descriptions of representatives fixed before collection.

## Allocation, depletion and energy

There were five observed simultaneous contest records among 1,285 shared-world captures across 96 P/B/C worlds. Each contested prey had exactly two eligible mouths and one award. All five awards went to role 1. The repeated case 001 L/D event and case 015 P/B event share their intentionally matched allocation streams; the five records are not independent fairness trials. Replay of the inherited uniform allocator and exact RNG draw/no-draw rules passed.

| Case | Arm/mode | Step | Prey | Eligible roles | Winner | Other claimant |
| --- | --- | --- | --- | --- | --- | --- |
| 001 | L/C | 16 | prey-1 | 1;2 | 1 | 2 |
| 001 | D/C | 16 | prey-1 | 1;2 | 1 | 2 |
| 004 | D/P | 491 | prey-1 | 1;2 | 1 | 2 |
| 015 | D/P | 68 | prey-0 | 1;2 | 1 | 2 |
| 015 | D/B | 68 | prey-0 | 1;2 | 1 | 2 |

[CONTESTS.csv](CONTESTS.csv) retains every contest. The other 1,280 shared-world captures were exclusive at their award transition. Capture/unavailability/replenishment describes sequential depletion and does not establish that the other animal saw, wanted or lost a vanished source. Four final captured-source replenishments fall outside the fixed horizon; the exact eight-transition absence schedule was validated, including horizon censoring.

Across all 256 lives, independent endpoint arithmetic gives 192 initial energy + 504.25 offered food = 538.3203125 applied metabolism + 54.44140625 applied static-object cost + 75.984375 cap loss + 27.50390625 final reserve. Absorbed food was 428.265625. Both per-life identities have exactly zero residual: initial + absorbed − applied costs = final, and offered = absorbed + cap loss. These totals are bookkeeping across independent worlds, not a pooled treatment estimand. The full transition validator separately checked every individual ledger and confirmed no peer-contact charge or energy transfer.

## Separation of contact, visibility and learning

P had zero peer-visible or peer-contact transitions. B had zero peer-visible transitions while registering actual pair rollback/contact. C registered living-peer surfaces and physical interference. Observer-drawn bodies in P/B are not controller inputs. Counts below are active role-transitions, not independent contacts or animals.

| Arm/mode | Active role-transitions | Peer visible | Verified peer contact | Peer translation rejected | Static translation rejected |
| --- | --- | --- | --- | --- | --- |
| L/P | 18968 | 0 | 0 | 0 | 3203 |
| L/B | 15522 | 0 | 1624 | 1421 | 2286 |
| L/C | 13139 | 4141 | 2098 | 2003 | 1554 |
| D/P | 18085 | 0 | 0 | 0 | 3268 |
| D/B | 15962 | 0 | 1854 | 1698 | 2504 |
| D/C | 12118 | 3535 | 2024 | 1983 | 1601 |

L/C recorded 1,163 retrieval transitions, 170 changed final actions against the same neutral draw, 157 changed actions with realized reorientation turns and nine with realized approach translation. These categories track the selected alternative; an approach can also turn. Peer/static rejection and overrides are retained separately. D had zero signed associative updates, retrievals or memory-changed actions. Visible surfaces co-occurring with retrieval do not identify the peer as the retrieved cue. Full sensory/action/motion chains remain in each checkpoint and playback inspector.

## Exposure and partner death

Every condition had all 4,096 scheduled early role-transitions observed (32 lives × 128); this is a measured result for these cases, not a general survival invariant. The engineering early-exhaustion fixture verifies partial coverage and zero tails. [EXPOSURE_WINDOWS.csv](EXPOSURE_WINDOWS.csv) includes all 40 condition/window rows, counts, contributing/missing lives, active denominators and equal-contributing-life rates per 100 active transitions. Undefined rates are blank in CSV and null in JSON.

| Arm/mode | Before death: contributing / missing lives | Before active steps | After death: contributing / missing lives | After active steps |
| --- | --- | --- | --- | --- |
| L/S | 0 / 32 | 0 | 0 / 32 | 0 |
| L/P | 26 / 6 | 10374 | 16 / 16 | 6000 |
| L/B | 28 / 4 | 8172 | 14 / 18 | 5794 |
| L/C | 30 / 2 | 8378 | 15 / 17 | 4207 |
| D/S | 0 / 32 | 0 | 0 / 32 | 0 |
| D/P | 25 / 7 | 8132 | 16 / 16 | 6479 |
| D/B | 27 / 5 | 7655 | 15 / 17 | 6452 |
| D/C | 29 / 3 | 6830 | 16 / 16 | 4468 |

Before includes the partner-death transition; after includes only strictly later focal-active transitions. Solitary worlds have no partner, so their partner-death and joint-alive rates are missing. All after-partner-death peer-visible and peer-contact counts are zero. These windows condition on survival and differ in coverage; they do not estimate a causal benefit from a partner dying.

The color-stratum primary means are green: -0.208627, red: -0.136666. These are descriptive frozen stratum means, not an added subgroup selection rule.

## Scope and reproducibility

No recognition, strategic competition, predation, schooling, migration clearance or reopening of EXP-006B follows from these results. There was no additional variant, optional extension or remote simulation. The exact local playback and resume commands, tests, validation, freeze and hash provenance are in [EXECUTION_CLOSURE.md](EXECUTION_CLOSURE.md) and RESULTS.md. Large raw records and playback remain local.
