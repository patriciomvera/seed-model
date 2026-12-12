# Seed Model v0.5 · EXP-004 | Crossed lines

**After exchanging memories, both larvae recovered quickly in 40 of 60 pairs.** One recovered quickly in 19 more pairs. In L60 neither met the time limit, although the horizontal larva eventually resumed feeding and survived. Across all eligible recipients, 99 of 120 met the full recovery criterion, compared with 108 of 120 copies retaining their own memories.

[Open the offline replay](results/Seed-EXP004.html) · [Protocol recorded before evaluation](https://github.com/patriciomvera/seed-world-model/blob/c077b9709d27c7acfeffad758a9e468d7721ee4c/v0_5/experiments/exp_004_crossed_lines/PROTOCOL.md) · [Individual comparisons](results/contrasts.csv) · [Reproduce](README.md)

## What moved between worlds

In each pair A hunted along a vertical line and B along a horizontal line in separate squares. At the end of step 512 each recipient stayed with its own body, energy, pose, private random state and prey. We gave it the partner's associative memory and food-place record. A copy kept its own memories. The first step that could differ within a recipient was 513.

The lines were visible only to the experimenter. Each prey stayed at its point until captured and reappeared at a new position along the same axis after eight absent steps. The matched schedules used the same sequence of distances by source and appearance number. Different capture times can change later exposure. The total effect includes those feedbacks.

## Before the exchange

| Original world | Alive at 512 | Captures | Mean per starter | Mean reserve at 512 |
| --- | ---: | ---: | ---: | ---: |
| A · Vertical | 61/64 | 790 | 12.34 | 0.792 |
| B · Horizontal | 63/64 | 817 | 12.77 | 0.835 |

The 128 starts include four early exhaustions. A exhausted in L05, L19 and L52. B exhausted in L25. Their four living partners continued privately with their own memories and were excluded from paired outcomes. No cases were replaced. The other 60 pairs contributed two recipients each. The results describe this eligible population. [Original lives](results/training.csv)

## Who adapted?

Recovery required a positive net energy gain within 64 steps of transfer, at least one catch during steps 897–1,024 and survival to 1,024. The first time limit represents one prey's nominal maintenance budget. The comparison windows covered equal durations.

| Condition | Recipients | Any catch | Median delay¹ | Gained by +64 | Recovered | Alive at end | Mean catches after 512 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Own · A | 60 | 58 | 19.5 | 56 | 53 | 55 | 11.98 |
| Full exchange · A | 60 | 59 | 27 | 49 | 45 | 52 | 12.20 |
| Own · B | 60 | 59 | 17 | 56 | 55 | 57 | 12.43 |
| Full exchange · B | 60 | 58 | 19.5 | 55 | 54 | 57 | 11.75 |
| **Own · both axes** | **120** | **117** | **18** | **112** | **108** | **112** | **12.21** |
| **Full exchange · both axes** | **120** | **117** | **23** | **104** | **99** | **109** | **11.98** |
| Place only | 120 | 116 | 21 | 107 | 103 | 110 | 12.08 |
| Exchange, discard new places | 120 | 117 | 23 | 104 | 87 | 104 | 13.13 |

¹ Steps to first positive gain among recipients with one. The first post-fork catch and first gain coincided in these runs. Missing events remain blank in [continuations](results/continuations.csv). Counts include all eligible copies of each arm, with zero additional catches after exhaustion.

Of the 109 survivors after exchange, **99 recovered quickly, nine recovered later and one had no capture in the last 128 steps**. Eleven exhausted their reserves, including three that never caught another prey. Both recipients survived in 49 pairs and one survived in each of the other 11.

The individual changes matter. Under exchange six recipients survived whose own copies exhausted, while nine exhausted whose own copies survived. At least one issued command changed in 98 of the 120 comparisons, with a different physical path in those same comparisons. Among the 102 recipients for whom both places were present, 89 recovered with exchanged memory and 97 with their own. This sensitivity check excludes empty-place transfers.

| Exchange minus own | Better / tied / worse | Mean change | 95% paired bootstrap interval |
| --- | ---: | ---: | ---: |
| Recovery | 6 / 99 / 15 | −7.5 percentage points | −15.0 to 0.0 |
| Survival | 6 / 105 / 9 | −2.5 percentage points | −9.2 to +4.2 |
| Post-fork captures | 43 / 32 / 45 | −0.23 | −1.03 to +0.58 |
| Captures in first 128 post-fork steps | 32 / 49 / 39 | −0.16 | −0.41 to +0.08 |
| Captures in final 128 steps | 40 / 42 / 38 | −0.10 | −0.44 to +0.25 |

The intervals are exploratory percentile estimates using 20,000 draws of 60 pairs with replacement, retaining both directions within each pair, seed 4004. They describe variation across these simulated cases. The aggregate differences leave uncertainty about the direction of a survival effect in new worlds. Vertical and horizontal results need replication before interpreting the apparent asymmetry. [All paired estimates](results/paired.csv)

## Did the trajectory follow the borrowed place?

The spatial analysis below was added after viewing the outcomes. To keep the same group across windows, it follows the 94 recipients who had both places available at the fork and survived under both conditions. This selection favors successful lives. The distance to a feeding line is the perpendicular distance of the body center. The donor point is the fixed body position of the partner at its last stored gain, even after the recipient has overwritten it.

| Steps after exchange | Own to original line | Exchange to original line | Own to donor point | Exchange to donor point |
| --- | ---: | ---: | ---: | ---: |
| 1–16 | 0.50 | 0.63 | 2.96 | 2.76 |
| 17–32 | 0.54 | 0.81 | 3.01 | 2.57 |
| 33–64 | 0.54 | 0.64 | 3.02 | 2.82 |
| 65–128 | 0.56 | 0.57 | 3.00 | 2.98 |
| 385–512 | 0.55 | 0.59 | 3.03 | 2.97 |

All distances are in body lengths. Early on, the exchanged copies were on average farther from their own feeding line and closer to the donor's place. Both gaps narrowed by steps 65–128. A second analysis retaining all copies alive through each window also shows a change in the line-distance gap from +0.234 at 17–32 to +0.013 at 65–128. [All windows and cohorts](results/spatial_summary.csv)

## What the memory controls show

- The controller stores one position of its own body at a positive net gain. The record can expire. In 110 of 120 transfers the donor had a place to give. Of those, 98 used it for at least one return command. Of these, 88 also issued a different command from their own control at some point. The count of 98 users happens to equal the count of 98 changed paths overall. These are different sets.
- Exchanging only the place record changed issued commands in 92 of 120 comparisons against own memory. Adding donor visual associations changed commands in 62 of 120 comparisons against the place-only branch. The sets overlap. The intervention transfers the entire place record, including its age and gain.
- A first local gain replaced the borrowed place in ordinary exchange. All 117 recipients that gained energy later used at least one newly acquired place for a return. Discarding each new place after its creation kept the initial hunt the same, then changed commands in 117 cases. Mean catches rose from 11.98 to 13.13 while recoveries fell from 99 to 87. Individual recovery was lost in 14 cases and gained in two. Mean catches and sustained feeding can move in opposite directions.

These runs demonstrate recovery of feeding after an imposed memory mismatch. Direct vision, inherited search, expiration and replacement of a remembered point can all contribute. The controller never receives a line label. The experiment leaves open whether any agent can learn a geometric rule about a line, and it does not establish a real-animal effect.

## Four places to start the replay

- **L17** illustrates two recoveries. A and B caught 11 and seven prey before the fork. Keeping their memories, the next gains took eight and 14 steps. With exchanged memories they took 47 and 57 steps. Both survived under both conditions.
- **L10 · B** shows a cost. The first different command came at 514. The own branch caught 16 more prey and survived. The exchange branch caught two and exhausted at 885.
- **L16 · A** shows a slower rescue. The own branch never caught again and exhausted at 745. With the horizontal donor memory, the first catch arrived at 664, followed by nine more. This survivor missed the early recovery threshold.
- **L51** shows why empty records matter. A had no place to give. Each own copy caught once and exhausted. Both exchanged copies caught 11 times and survived. B had received no place and retained access to the donor's visual associations.

## Audit trail

The protocol preceded the evaluation. An initial run stopped at a guard that required an exhausted partner to have reached step 512 even for an own-only continuation. The guard was limited to transfers, and all 64 cases were rerun from birth without changing seeds or criteria. The 22 previously complete case archives matched on rerun. The final package contains 128 opening segments and 484 continuations. Across 302,273 recorded transitions, the checks cover prey placement, return timing, energy, terminal status, incoming memories, preserved state and the common history before a new place write in the no-store control. [Validation counts](results/validation.json)
