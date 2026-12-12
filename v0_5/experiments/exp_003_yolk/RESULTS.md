# EXP-003 · How long can an internal reserve sustain a hunt?

**In the planned 64-step delay, 16 of 16 larvae survived with the yolk supplement and 10 of 16 survived with the usual reserve. All 16 also survived when the supplement was available immediately.** The extra energy explains the advantage in this comparison. We found no advantage specific to gradual delivery at that delay.

[Offline replay](results/Seed-EXP003.html) · [Protocol recorded before evaluation](https://github.com/patriciomvera/seed-world-model/blob/d7d8fcf6d84b52b331e44a1dbaa77d7640f2a792/v0_5/experiments/exp_003_yolk/PROTOCOL.md) · [Reproduction](README.md)

## Design

Each of 16 fresh starting cases was replayed in 24 separate worlds. A solitary larva could move and learn throughout its life. Two moving prey became available after the specified delay. No meal was guaranteed. Each line below reuses the same 16 cases. The three columns give survivors at step 1,024.

- **B** starts with 0.75 units of usable energy.
- **Y** starts with 0.75 usable units and a separate 0.25-unit pool that pays maintenance during the first 64 steps.
- **U** starts with 1 usable unit. Its total starting energy equals Y's.

All usable reserves have capacity 1. Only external absorption can earn associative credit. The inherited controller changes forward movement with usable energy and retains the same hunger rule. Yolk is a minimal simulated energy source. Body dimensions and motor capabilities at a given reserve remain fixed.

| Steps without prey | B | Y | U | Y gains vs B | Y losses vs B |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 15 | 16 | 15 | 1 | 0 |
| 32 | 13 | 15 | 15 | 3 | 1 |
| **64** | **10** | **16** | **16** | **6** | **0** |
| 96 | 7 | 15 | 15 | 9 | 1 |
| 128 | 5 | 14 | 14 | 11 | 2 |
| 160 | 1 | 10 | 10 | 10 | 1 |
| 192 | 0 | 3 | 3 | 3 | 0 |
| Never | 0 | 0 | 0 | 0 | 0 |

At delay 64 the paired survival difference was +37.5 percentage points. Ten cases survived under both B and Y. Six survived only under Y (E02, E09, E10, E11, E12, E15). All six B larvae missed every prey. In E09, prey appeared before step 65. B exhausted at 192, while Y and U captured at 86 and each finished with 39 captures. The first opportunity and the first capture are distinct events.

**More initial energy could also change a path for the worse.** In E13 at delay 128, B caught its first prey at 140 and made 39 captures. Y and U exhausted at 256 without ever catching prey. Different energy histories change the movement that precedes an encounter. Longer fasting endurance does not guarantee a better path.

## What distinguishes the two supplements?

With no prey during the first 64 steps, Y stays at 0.75 and U falls from 1 to 0.75. Forward motion is already at its maximum at 0.75. Neither profile reaches urgent hunger in this interval. At 64 the internal pool is empty and both states coincide. We verified equal states and random streams at 64 and at termination, plus identical subsequent frames in all 96 such pairs. This agreement follows from the implemented rules. It is a useful control on the accounting.

With prey present from the start, Y and U made their first capture on the same step in every pair. Later issued commands differed in 11 of 16 pairs. Survival differed in only one. The paired difference was +6.25 percentage points, with 15 joint survivors and one Y-only survivor. With a delay of 32, two pairs diverged in commands and none in survival.

**Storage limits matter.** Y can hold up to 1 unit of usable energy plus any remaining yolk. U has a single store capped at 1. At zero delay during steps 1–64, Y made 36 captures and absorbed 4.0 units across the 16 lives. Twenty captures added nothing because the store was full. U made 33 captures and absorbed 2.74609375 units. All 33 added some energy. This contrast includes headroom, the timing of maintenance, learning and subsequent movement. Equal starting totals alone do not isolate a biological property of yolk.

## E14 · A post hoc test of one remembered place

We selected E14 after observing the sole Y/U survival difference at zero delay. The two runs had the same issued actions and poses through step 26. Both caught prey at 13 and 26. At step 13, Y absorbed 0.25 and U absorbed 0.05078125. At 26, Y was full and gained nothing. U absorbed 0.05078125. Both ended that step with a full usable reserve. Their remembered food locations now referred to different encounters.

At step 27 both used the return mechanism. Y turned −20° toward the earlier location and U turned +20° toward the later one. We copied only the remembered coordinates from the other run after step 26. Each recipient kept its original memory timestamp, recorded gain, cue associations, physical state, energy and random streams. Each then continued autonomously.

| Recipient | Coordinates from step | Turn at 27 | Next catch | Total catches | Outcome |
| --- | ---: | ---: | ---: | ---: | --- |
| U original | 26 | +20° | 39 | 7 | Exhausted at 398 |
| U with Y's location | 13 | −20° | 42 | 41 | Alive at 1,024 |
| Y original | 13 | −20° | 42 | 36 | Alive at 1,024 |
| Y with U's location | 26 | +20° | 39 | 39 | Alive at 1,024 |

Changing the remembered coordinates alone reversed both turns. It also changed U's survival in this particular replay, even though U's next catch came three steps later. The reciprocal change did not kill Y. Copying the complete location record produced the same terminal signatures as copying coordinates alone in both directions. The result establishes sensitivity to a memory intervention in a selected case. It does not estimate a population effect or show that retaining an older place is generally better. The four modified trajectories are excluded from the planned analysis.

[Step 27 checks](results/diagnostics.json) · [Full follow-up](results/followup.json) · [Original lives](results/lives.csv) · [Paired comparisons](results/matched.csv)

## Verification and limits

- The 384 planned lives include 270,574 active transitions and 8,041 captures. Repetition reproduced all 16 complete trace digests. The analysis checked energy conservation, timing, absorption, movement scaling, anchor creation and credit across the records. The 48 no-food controls exhausted at 192 for B and 256 for Y and U. None acquired a food location or associative credit.
- An engineering case matched the original unmodified transition for 256 steps with the extension disabled. The 96 convergent comparisons were checked on structured states. Raw JSON signatures can differ because the empty internal pool serializes as either 0 or 0.0. Repeat runs of the same profile match byte for byte in the decompressed records.
- [Hernandez et al. (2018)](https://pubmed.ncbi.nlm.nih.gov/30089231/) motivated measuring when food becomes available. There is no calibrated conversion to biological time. This experiment has no growth, age-specific hunting rule or competition. All numerical conclusions refer to these cases and this simulated body.
- A prospective follow-up could vary the location update rule across fresh cases while holding the energy budget fixed. The relation between nutritional history and physical growth remains open.
