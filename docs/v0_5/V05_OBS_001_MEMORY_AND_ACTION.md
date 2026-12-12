# V05-OBS-001 · The same path can leave different memories

**Featured finding · 12 December 2026 · Seed Model v0.5**

Two simulated larvae followed the same path, caught the same prey and reached the same position with full usable reserves. At their next decision, one turned −20° and the other +20°. **Changing just the two coordinates of the remembered food location exchanged their turns.** In one of the two replays that change also determined whether the larva reached the end of its life window.

Patricio Vera noticed the contrast while inspecting the [EXP-003 replay][viewer]. Many trajectories looked like exact copies. Why could a single change to memory separate them so visibly? This observation led to a post hoc analysis of every matched pair of the two equal-energy profiles. It has its own record because it asks a different question from the original [feeding protocol][protocol].

[Inspect the 128 pairs][pairs] · [Check all 22 interventions][copies] · [Reproduce the analysis][audit]

![E14 U followed the same path for 26 steps. Changing just the stored coordinates reversed the turn at 27. The original exhausted at 398, while the modified run reached 1,024.](figures/V05_OBS_001_E14.png)

*Two continuations of the same U larva in E14, with food available from the start. The left panel traces recorded positions through step 36. The right panel follows usable energy to exhaustion or the end of the run. The earlier place came from an encounter this larva had experienced itself.*

## The decisive event happened before the paths separated

The same program ran in separate worlds with matched starting poses, body geometry, prey, private random streams and total initial energy. **The energy was stored differently.** Y started with 0.75 usable units and 0.25 in a yolk pool that covered maintenance for 64 steps. U started with 1 usable unit. Each usable store was capped at 1. The distinction matters even when the two animals appear identical on screen.

| E14 | Y · Yolk | U · Up front |
| --- | --- | --- |
| Step 13, first shared capture | Absorbed 0.25 and stored the location | Absorbed 0.05078125 and stored the same location |
| Step 26, second shared capture | Already full, absorbed zero and retained the first place | Absorbed 0.05078125 and stored the second place |
| Before step 27 | Usable energy 1, remaining yolk 0.1484375 | Usable energy 1, no yolk |
| Step 27, return action | Turned −20° with the earlier place in memory | Turned +20° with the current place in memory |

The [controller](../../v0_4/seed_model/controller.py) updates the remembered food location when usable energy increases over the step. At step 26 the capture was common to both larvae. Its energetic consequence differed. A log of successful captures alone would miss the event that separated their memories.

At step 27, U was already at its remembered location. The [return rule](../../v0_4/reference/spatial_memory.py) prescribes a +20° turn within half a body length. Y's remembered place was about 2.93 body lengths away and its direction produced a −20° turn. The program specifies how to act on a location. The history of each body determines which location reaches that rule.

## What the exchange actually tested

For each eligible pair we reconstructed both original lives from birth. At the first different command, both controllers had selected a return. We verified identical poses, physical scenes, visual depths and colors, orientation estimates and random generator states before that decision. For each recipient we then copied only the other run's stored x and y. The original timestamp, recorded gain, learned cue values, energy, body and random streams stayed with the recipient. We let the simulation continue without further intervention.

| E14 continuation | Turn at 27 | Next capture | Total captures | Outcome |
| --- | ---: | ---: | ---: | --- |
| U, original | +20° | 39 | 7 | Exhausted at 398 |
| U, coordinates from Y | −20° | 42 | 41 | Alive at 1,024 |
| Y, original | −20° | 42 | 36 | Alive at 1,024 |
| Y, coordinates from U | +20° | 39 | 39 | Alive at 1,024 |

U reached its next prey **three steps later** in the continuation that survived. The change in its first turn had consequences well beyond the next meal. The reciprocal intervention also changed Y's route, and Y survived in both runs. Both animals had visited both locations. An observer performed the exchange. This experiment leaves communication between organisms open.

## How often did the paths split?

We examined the 16 starting cases at each of eight food delays, pairing Y with U. The original 384 lives include a third, lower-energy profile outside this comparison. Each pair is counted once per delay.

| Steps without prey | Identical routes, commands and captures | Different commands | Both returning at first different command |
| --- | ---: | ---: | ---: |
| 0 | 5 | 11 | 9 |
| 32 | 14 | 2 | 2 |
| 64, 96, 128, 160, 192 or never | 96 | 0 | 0 |
| **Total** | **115** | **13** | **11** |

The 96 delayed pairs are an expected control. By step 64 the two profiles reach the same energy state when no food has appeared. The remaining 32 comparisons account for all 13 divergences. E10 first differed in an issued persistence command after motion had already diverged. E11 first differed during approach. Both remain in the [census][pairs].

**All 22 coordinate copies reproduced the other run's next command and resulting pose exactly.** The 11 pairs span ten starting cases. E04 occurs at two delays. Seven pairs exchanged turns of opposite sign. In four, the change was in turn magnitude. The mechanism is directly testable because the two controllers applied the same return rule to different stored places.

**Following each copy to the end** gave 14 increases, seven decreases and one tie in capture count relative to the recipient's original life. Survival changed once, in E14. The other 21 recipients survived with either location. The 22 directions are dependent interventions selected after inspecting the trajectories. The immediate effect is conditional on both controllers already returning. The survival result remains a case-specific finding. The two previously studied E14 directions are included once each.

### E00 · Different memories can also remain invisible

At zero delay, both larvae captured prey at steps 19 and 57. Y kept the place from 19 while U stored the place from 57. At step 60 they used those different coordinates and both issued +20°. At step 73 both stored the same new place. Across all 1,024 steps their poses, commands and captures matched exactly. Each caught 45 prey.

**E00 and E14 belong together.** An observer can watch two identical paths and miss an internal difference. Whether that difference becomes visible depends on the next situation in which the organism uses it.

> **A nod to Joseph Heller’s *Catch-22*.** Keep each larva’s memories and the conditions differ. Make their memories identical and we erase the very difference we came to study. We happened to run exactly 22 interventions. Connecting the dots is what we do at [simbionte.org](https://simbionte.org/).

## Questions for complexity, chaos and free will

**Complexity.** Which combinations of storage limits, memory updates and movement turn a difference inside the body into a lasting difference in its surroundings? E00 and E14 provide concrete contrasting cases for studying when a difference is damped or amplified.

**Chaos.** How does separation scale with the size of a perturbation? A future study could vary a remembered location by successively smaller amounts, measure separation over time and track crossings of the arrival and turning thresholds. A finite exchange can cross a decision boundary in one step. Establishing [chaotic dynamics](https://plato.stanford.edu/entries/chaos/) would require evidence beyond the trajectory split measured here.

**Agency and free will.** What does it mean for an action to depend on an organism's own history? In E14 an observer who knows the present scene, body pose and usable reserve is missing information relevant to the next action. A stored place carries some of that history into the present. This gives Seed an experimental question about the sources of behavioral control. The broader [question of free will](https://plato.stanford.edu/entries/freewill/) remains open. Replaying the complete original state and random streams reproduced the original decisions. Nothing in this record requires two futures to follow from an identical complete computational state.

## Evidence and next test

The [source study][study] and its protocol remain unchanged. The [reproduction package][audit] includes the code, the full pair census, the bidirectional interventions and the [22 continued lives][paths]. A second execution on the same inputs reproduced the tables and all 22 uncompressed trajectories exactly. To inspect E14 in the original viewer, select **E14 · Memory test**, advance from 26 to 27, then select **End**.

A prospective replication should select fresh cases and define when to probe **before** looking at the next action. Include returns with matching commands and different stored places, and cases in which no return occurs. Measure the first movement, time until paths separate or rejoin, captures and survival separately. That design can estimate how often a stored difference matters without selecting pairs because their actions already differed.

[protocol]: https://github.com/patriciomvera/seed-world-model/blob/af779bb1ff847db45e5b6dd14dcc67a6ea8c73df/v0_5/experiments/exp_003_yolk/PROTOCOL.md
[study]: https://github.com/patriciomvera/seed-world-model/blob/af779bb1ff847db45e5b6dd14dcc67a6ea8c73df/v0_5/experiments/exp_003_yolk/RESULTS.md
[viewer]: https://github.com/patriciomvera/seed-world-model/blob/af779bb1ff847db45e5b6dd14dcc67a6ea8c73df/v0_5/experiments/exp_003_yolk/results/Seed-EXP003.html
[audit]: https://github.com/patriciomvera/seed-world-model/blob/82496f85eb80b02f3f12012980a3c4b348ad9f12/v0_5/analyses/exp_003_memory/README.md
[pairs]: https://github.com/patriciomvera/seed-world-model/blob/82496f85eb80b02f3f12012980a3c4b348ad9f12/v0_5/analyses/exp_003_memory/evidence/pairs.csv
[copies]: https://github.com/patriciomvera/seed-world-model/blob/82496f85eb80b02f3f12012980a3c4b348ad9f12/v0_5/analyses/exp_003_memory/evidence/interventions.csv
[paths]: https://github.com/patriciomvera/seed-world-model/blob/82496f85eb80b02f3f12012980a3c4b348ad9f12/v0_5/analyses/exp_003_memory/evidence/continuations.json.gz
