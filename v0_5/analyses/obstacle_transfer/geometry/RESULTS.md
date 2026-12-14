# After the last barrier

Seed Model v0.5 · 14 December 2026 · Exploratory simulation

**A turn can outlast a barrier.** In 11 of 63 triangle → horizontal row → clear histories, the first open-water decision still completed an inherited recovery maneuver. Canceling that pending maneuver changed the first motor command in five of the 11 cases. This finding comes from a follow-up on the recorded histories.

**There was little consistent evidence that larvae avoided the site of a previous barrier.** Under the planned memory intervention, the same recipient took different paths in 55 of 64 comparisons. Its center entered the donor's previously occupied site in 84 of 128 continuations and the alternative site in 87. These counts can overlap.

## What happened in the third environment?

We kept food on both sides of the arena, with two flanking squares on a horizontal line. Reflecting the middle square across the center changed a triangle into a horizontal row. For the sequential question, a larva spent 96 steps with each arrangement. At step 192 all barriers disappeared and both prey refreshed. Age, position, hunger, learned memories and ongoing movements carried over. In each sequence we scored the two possible locations of the moving square, T for triangle tip and H for row center. We used the same regions for the always-clear group.

| History | Available | Both sites | T only | H only | Neither |
|---|---:|---:|---:|---:|---:|
| Triangle → row → clear | 63 | 21 | 8 | 16 | 18 |
| Row → triangle → clear | 62 | 22 | 11 | 20 | 9 |
| Clear throughout | 64 | 34 | 7 | 16 | 7 |

Each row covers steps 193–256. An entry requires the body center to cross from outside to inside at sampled steps. Starting inside does not itself count. An absence of entry can reflect position and food access. In the 63 triangle-first cases the first open-water mode was approach in 28, return to a feeding place in 14, recovery in 11, persistence in 4, avoidance in 4 and exploration in 2. These are controller modes. Different modes can emit the same command.

G59 could not switch from triangle to row at 96. G06 and G15 could not make the reverse switch. In each case the new obstacle would intersect the body. We retained all other branches. Among the 61 fully matched sets, the paths differed in every comparison. At least one entry occurred at the most recent site in 69 of 122 histories and at the first site in 70. The paired difference was −0.82 percentage points (95% descriptive interval −13.11 to +12.30). The two orders can lead to different positions, reserves and working states at removal.

## Separating memory from position

The parallel histories started at the center of separate arenas and kept the same layout for the first 192 steps. They shared food sequences and the private random streams within each set. Food timing could diverge after a catch. The extra test copied the two acquired stores of T or H into identical copies of C at 192. The C body, current pose, reserve, reflexes, random states and refreshed prey were identical across those copies. No label or barrier coordinate was supplied to the controller.

| Continuation | Catches 1–192 | Entered T | Entered H | Catches 193–256 | Catches 193–1,024 | Alive at 1,024 |
|---|---:|---:|---:|---:|---:|---:|
| Original T | 126 | 29 | 41 | 75 | 747 | 41/64 |
| Original H | 190 | 28 | 41 | 77 | 868 | 48/64 |
| Original C | 278 | 41 | 50 | 76 | 977 | 55/64 |
| C with both stores from T | 278 | 39 | 44 | 79 | 1,002 | 61/64 |
| C with both stores from H | 278 | 43 | 45 | 79 | 950 | 56/64 |

Early catches in the final two rows belong to the same C recipient. The last two rows are alternative continuations, not additional independent subjects. The two donor histories differ in feeding success and what records were available to copy. The survival counts are descriptive and should not be read as evidence that a triangular layout improves survival.

### Planned contrasts

A negative difference means less frequent entry into the previously occupied site. For each set we average the two within-path differences. The bootstrap resamples whole sets, preserving both directions, for 10,000 draws with seed 319264. The primary comparison uses both stores. The location-only and color-only checks copy one store while leaving the other intact. The location record includes its timestamp and gain.

| Comparison | Sets | Previously occupied | Alternative | Difference in percentage points | Descriptive 95% interval | Paths differ by 256 |
|---|---:|---:|---:|---:|---:|---:|
| Both stores, same C | 64 | 84/128 | 87/128 | −2.34 | −11.72 to +7.03 | 55 |
| Original T and H | 64 | 70/128 | 69/128 | +0.78 | −10.94 to +12.50 | 64 |
| Place alone, same C | 64 | 74/128 | 86/128 | −9.38 | −19.55 to +0.78 | 49 |
| Color alone, same C | 64 | 89/128 | 88/128 | +0.78 | −7.03 to +8.59 | 32 |
| Order, latest vs first | 61 | 69/122 | 70/122 | −0.82 | −13.11 to +12.30 | 61 |

The primary difference favored avoidance in 13 sets, reversed in 12 and tied in 39. Among the 55 with changed paths, the median first difference was two steps after release. In 24 of those sets both paths still visited the same subset of sites. Excluding four sets in which C started inside a scored region gave −4.17 percentage points (60 sets, interval −14.17 to +5.00). The location-only estimate is a lead to check with fresh sets. All intervals include zero.

## Follow-up controls chosen after reviewing the paths

**Empty food memory.** Triangle donors were empty in 38 of 64 sets and row donors in 16. Empty means no place, no active association and no eligibility trace. The three strongest apparent transfer examples were G30, G42 and G57. In each, the triangle copy entered only H and the row copy entered only T. The triangle donor was empty in all three. A separate run that zeroed both stores on C without consulting any donor reproduced all 64 recorded frames of the triangle continuation in each example. In G55 the entry pattern reversed. This check shows why a visually persuasive detour can arise without transferring any triangle-specific record.

**Pending movement.** All 11 triangle → row cases in recovery had restricted movement for at least the five steps before removal. Each had a pending turn after failed motion. All exited recovery after the first open step. We replayed the original and two alterations from the same checkpoint. R cancels only the remaining duration of the pending maneuver. E clears the food stores and keeps the maneuver. The original replay matched every frame and terminal signature in all 11. R changed the first command in G15, G17, G25, G30 and G57. Six other cases produced the same motor command through a different mode. E preserved the first command in all 11. Ten had already lacked active food records, so this last test has limited discriminatory power. Final survival status at 1,024 was unchanged for all 11.

**G57, a particularly severe case.** In the sequential triangle → row history, 191 of 192 movements were at least partly constrained. The larva had caught nothing and retained 0.25 usable reserve. At 193 the pending recovery issued −20° and 0.2 forward, reduced by hunger in execution. Canceling the pending recovery issued +20° without advancing. The original caught nine prey after removal and exhausted its reserve at 832. R caught two and exhausted it at 384. These are two continuations of the same simulated individual. The paired transfer example for G57 uses a different body and should be viewed separately.

## Limits

The inherited recovery state carries a short motor response across a change in the world. A food record can also affect movement, as can the absence of that record. The controller has no explicit store of barrier coordinates. Two-site entry is a specific behavioral test and cannot exclude subtler changes in route, caution or speed. The experiment tests one mirrored family of configurations with a fixed simulated body and a common food reset. It does not establish spatial mapping, general conditioning or a biological mechanism in living animals.
