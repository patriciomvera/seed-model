# V04-OBS-002 — Same programming, different survivors

**Recorded:** 2026-10-12 (America/Santiago).  
**Origin:** Patricio Vera's inspection of synchronized EXP-002 trajectories,
followed by an exploratory analysis of individual capture and energy records.  
**Status:** Second exploratory observation, recorded after inspecting the
completed cohort. This is model-level evidence of differentiated outcomes and
an interpretation of emergence, not a new prospective hypothesis verdict.

## Finding

**Organisms running the same individual controller can develop unequal feeding
histories and survival outcomes in a shared world, without assigning a winner,
a loser, or a dominance rule.**

The first observation, [V04-OBS-001](V04_OBS_001_JOINT_MOVEMENT.md), concerned
trajectories that look like accompaniment or coordination to an outside observer.
The second concerns differences between the individuals within those apparent
groups. Similar-looking movement patterns can coexist with markedly unequal
access to food and different survival outcomes.

"Same programming" means the same controller and update rules, not identical
positions, sensory inputs, random streams, internal states, or encounter
histories. Initial variation is part of the declared design. An advantage that
originates in a randomized starting condition is a valid experimental outcome;
it does not require an assigned superior organism.

The author's terms "astute," "winner," and "fitter" describe realized feeding
and survival in a particular run. The operational result is **differential
survival under a shared controller**, without inferring a measured intelligence
trait or a social rank.

## Evidence and provenance

The source is the completed EXP-002 evaluation: **44 bundles, 176 worlds,
264 lives**, each with a horizon of 1,024 transitions.

- Results commit: `81539eb64f433793acd2a62e44da80a0b3308cd1`.
- Prospective execution snapshot: `4ff1e18ae7d91733f6d21a4ffab7a37808973bd0`.
- Input identity: `c7616a2f68041446eb3e154cd7d2fcd957f903ffc54db778c538289cd18e3185`.
- [Protocol][protocol], [completed results][results],
  [individual outcomes and feeding steps][analysis], and
  [trajectory and playback views][views].

A1 and A2 are the separate solitary counterparts of the two initial roles.
B contains two organisms sharing resources and contact, with bodies visually
absent. C adds ordinary visual access to the other body. Both paired conditions
use the inherited individual controller.

The formal C−B restricted-reserve result remains −0.094106, with paired-case
95% interval [−0.152704, −0.037174]. This is an unfavorable total-visibility
contrast under the tested settings; resource competition is present in both B
and C. The new observation does not replace that result or resolve the
uncertain spatial contrasts.

## What the capture records show

### Unequal survival within pairs

| Pair outcome at transition 1,024 | B: shared world, invisible bodies | C: shared world, visible bodies |
|---|---:|---:|
| Both survive | 3 | 0 |
| Exactly one survives | 31 | 26 |
| Neither survives | 10 | 18 |
| Total pairs | 44 | 44 |

All 26 C survivors eventually became the only living organism in their world.
This does not mean every pair produced a survivor: both organisms exhausted in
18 of the 44 C worlds.

### Feeding differences already exist during coexistence

For each pair with exactly one eventual survivor, count both organisms' captures
through the companion's exhaustion transition, inclusive. Their observation
windows are therefore equal within each pair.

| Condition | Such pairs | Eventual survivor's captures | Companion's captures | Pairs where eventual survivor captured more / tied / less |
|---|---:|---:|---:|---:|
| B | 31 | 211 | 83 | 30 / 1 / 0 |
| C | 26 | 195 | 102 | 23 / 1 / 2 |

In C, the eventual survivors obtained 65.7% of these captures while both
organisms were still present. The feeding difference cannot be attributed
entirely to the survivors having more time to feed after their companions
disappeared. However, these groups are defined by the eventual outcome;
the comparison does not independently establish an intrinsic advantage.

### Feeding persists after the companion exhausts

The 26 C survivors made 627 captures in total: 195 during coexistence and 432
afterward. Thus 68.9% occurred after the companion's exhaustion. Because the
two periods have unequal lengths, pooled capture rates are also reported:

| C survivor phase | Captures | Organism-transitions observed | Captures per 100 transitions |
|---|---:|---:|---:|
| Through companion exhaustion | 195 | 10,413 | 1.873 |
| After companion exhaustion | 432 | 16,211 | 2.665 |

The individual rate increased in 22 of 26 C survivors. This is consistent with
sustained effective feeding after becoming alone, but the before/after comparison
does not isolate why the rate changed. The companion's removal changes resource
consumption, contact, and visual input together; elapsed time and the focal
organism's state also differ.

As a descriptive check with equal exposure, compare the 128 transitions ending
at companion exhaustion with the next 128 transitions:

| Condition | Eligible survivors | Captures before, total (mean) | Captures after, total (mean) | Increased / unchanged / decreased |
|---|---:|---:|---:|---:|
| B | 31 | 78 (2.52) | 102 (3.29) | 18 / 3 / 10 |
| C | 25 | 54 (2.16) | 85 (3.40) | 17 / 3 / 5 |

![Mean captures in equal 128-transition windows before and after companion exhaustion, B and C](figures/V04_OBS_002_CAPTURE_WINDOWS.svg)

The figure exports the before/after capture comparison for this observation.
Its [rendering script](figures/render_obs002_capture_windows.py) derives the
values directly from the committed individual feeding records. From the
repository root, reproduce it with:

```bash
python docs/v0_4/figures/render_obs002_capture_windows.py
```

C case 043 is excluded from this check because its companion exhausts at
transition 953, leaving only 71 subsequent transitions. No shortened window
is substituted.

**These event-centered windows were chosen after inspection.** They are distinct
from EXP-002's prospectively declared spatial window covering transitions
1–128.

### Survivors retain substantial capture activity

| Condition | Survivors / lives | Mean captures per survivor | Range |
|---|---:|---:|---:|
| A1 and A2 combined | 71 / 88 | 27.20 | 20–36 |
| B | 37 / 88 | 25.22 | 16–32 |
| C | 26 / 88 | 24.12 | 16–31 |

These are descriptive summaries of selected survivors, not treatment effects
between comparable survivor populations. Capture counts and rates are measured;
a success rate per hunting attempt is not available without defining and
counting attempts. This analysis also does not establish an improvement over
earlier versions, which would require a compatible comparison.

## What the inspected cases reveal

The [synchronized trajectory viewer](figures/V04_OBS_002_TRAJECTORIES.html)
preserves the conversation visualization for inspection alongside this note.
Download the HTML and open it locally in a modern browser to use case selection,
the timeline, and playback; GitHub's source view does not execute it. It is
self-contained and makes no network requests for playback. Display labels are
translated into the project's working language; the embedded trajectory data
and playback logic are preserved. A overlays two independent solitary worlds.

The three representative cases were selected by the formal C−B reserve ordering:
002 is the minimum, 001 the upper median, and 000 the maximum. Their selection
rule preceded this feeding interpretation.

| C case | Individual outcome | Feeding sequence in relation to the companion |
|---|---|---|
| 000 | Role 1 survives with 19 captures; role 2 exhausts at 192 without feeding. | Role 1 captures once during coexistence and 18 times afterward. |
| 001 | Role 1 survives with 20 captures; role 2 exhausts at 192 without feeding. | Role 1 captures twice during coexistence and 18 times afterward. |
| 002 | Both capture twice and exhaust at 320. | Neither maintains feeding through the horizon. |

Feeding timing and absorbed energy matter alongside the count. Two additional
cases, selected after inspection to illustrate this distinction, show why:

- C case 028, role 2, captures **17** prey but last feeds at transition 639 and
  exhausts at 895, after 256 transitions without food.
- C case 007, role 1, captures **16** prey, last feeds at 940, and survives to
  1,024 with reserve 0.355469.

The initial reserve is 0.75, the cap is 1, basal expenditure is 1/256 per active
transition, and each capture offers 0.25. Energy above the cap is lost. A fully
absorbed capture funds 64 basal transitions; a full reserve funds 256 without
further feeding. Consequently, more captures do not guarantee survival when
their timing and absorption differ.

## Analysis procedure and checks

This note uses the source analysis's `individual_outcomes` and
`feeding_steps`; no simulation was rerun.

For all 264 lives, the number of distinct feeding transitions equals the
recorded capture count, and offered energy equals captures × 0.25. Starting
at 0.75, the energy history was reconstructed in transition order:

1. While active, subtract basal expenditure, flooring at zero.
2. Add 0.25 on a recorded feeding transition, capped at 1.
3. If the resulting reserve is zero, mark exhaustion and retain a zero tail.

Reconstructed terminal steps, final reserves, absorbed energy, and the
full-horizon mean reserve agree with the recorded outcomes within 1e−12.
This checks the consistency of the feeding interpretation with the recorded
energy accounting.

Let `d` be the companion's exhaustion transition. Coexistence covers
`1..d`; the subsequent period covers `d+1..1024`. The companion is present
at the start of transition `d` and removed on the next transition. Pooled
rates divide total captures by total observed organism-transitions, rather
than averaging individual rates. Equal windows cover `d−127..d` and
`d+1..d+128`, requiring both complete windows.

All new capture splits, survivor comparisons, and illustrative counterexamples
are exploratory. No additional confidence intervals or hypothesis tests are
introduced.

## Meaning for emergence and the project

The energy requirement for survival is explicitly programmed. What is
unassigned is **which individual obtains the useful feeding sequence and
survives**, and how that differentiation develops through the shared world.
The model therefore provides a concrete example of unequal realized outcomes
arising from common individual rules and different histories. It does not
require a new "winner" module.

Together, the two observations expose different levels of the same system:
an observer may perceive group organization in the trajectories while the
individual records reveal unequal feeding and survival. This is a useful
direction for the minimal laboratory: users can inspect a pattern, formulate a
question, and trace it back to recorded events and accounting.

This record does not establish learned superiority, dominance, heritable
fitness, or evolutionary selection across generations. The relative
contributions of starting conditions, random streams, acquired state, resource
encounters, visual interference, and contact remain questions. Angular
support broadening and conservative contact resolution remain relevant
implementation limitations.

Future studies could distinguish persistent individual advantages from
run-specific outcomes through declared seed and initial-condition comparisons,
or isolate particular interactions. Those are questions opened by this note,
not experiments implemented or authorized by it.

## Record disposition

Documentation only. The completed cohort, primary analysis, sealed execution
record, configurations, historical pilots, and runtime remain unchanged.
Resources are not tuned, the cohort is not extended, and v0.4 remains open.

[protocol]: https://github.com/patriciomvera/seed-world-model/blob/81539eb64f433793acd2a62e44da80a0b3308cd1/v0_4/experiments/exp_002_shared_world_evaluation/PROTOCOL.md
[results]: https://github.com/patriciomvera/seed-world-model/blob/81539eb64f433793acd2a62e44da80a0b3308cd1/v0_4/experiments/exp_002_shared_world_evaluation/RESULTS.md
[analysis]: https://github.com/patriciomvera/seed-world-model/blob/81539eb64f433793acd2a62e44da80a0b3308cd1/v0_4/experiments/exp_002_shared_world_evaluation/results/c7616a2f68041446eb3e154cd7d2fcd957f903ffc54db778c538289cd18e3185/analysis.json
[views]: https://github.com/patriciomvera/seed-world-model/tree/81539eb64f433793acd2a62e44da80a0b3308cd1/v0_4/experiments/exp_002_shared_world_evaluation/results/c7616a2f68041446eb3e154cd7d2fcd957f903ffc54db778c538289cd18e3185/views

## Exploratory feeding-graph follow-up — 2026-10-12

At the author's suggestion, a [simple graph probe](exploratory_feeding_graphs/README.md)
examines recorded organism–prey capture weights and capture succession. It
includes the complete event extract, per-world matrices, a figure, and
reproducible analysis. The temporal reference preserves each world's weighted
resource graph while reordering eligible capturer labels. The results open a
question about capture alternation; they do not establish social coordination
or change the formal evaluation. All graph definitions and interpretations are
post-hoc.
