# Exploratory feeding graphs — EXP-002

Recorded 2026-10-12, following Patricio Vera's suggestion to inspect feeding
patterns with simple graph analysis. This is a post-hoc probe using existing
records, not a new simulation or a prospective hypothesis test. It supplements
[V04-OBS-002](../V04_OBS_002_DIFFERENTIAL_SURVIVAL.md).

![Feeding allocation and capture succession graphs](feeding_graphs.svg)

## Main observations

**The weighted resource graph and the temporal graph describe different aspects
of feeding.** Some pairs use separate food sources within the observed window;
other pairs share both sources but capture unequal amounts. The temporal graph
also reveals more switching of capturer in C than a reference that preserves
each organism's capture total from each source.

This is a clue about temporal organization, not evidence of turn-taking,
communication, or cooperation. An edge from organism 1 to organism 2 means only
that organism 2 made the next unambiguously ordered capture.

## Data and scope

Source commit: `81539eb64f433793acd2a62e44da80a0b3308cd1`.
Input identity: `c7616a2f68041446eb3e154cd7d2fcd957f903ffc54db778c538289cd18e3185`.

The extraction reads the embedded `DATA` records from all 44 committed
`case_*.html` playback files. Their renderer retains `fed_ids`, organism roles,
terminal states, and energies from the experiment records. The compact extract
contains **4,098 captures, 176 worlds, and 264 lives**. Every individual's capture
count, feeding transitions, exhaustion time, and final energy match the original
`analysis.json`; no prey is claimed twice at the same transition in one world.
`feeding_events.json` identifies each source file by its Git blob hash.

The dyadic graphs use B and C only. Solitary A1/A2 records are retained for
validation, not combined into a fictitious shared feeding network. Node labels
are local to a world; pooled transition counts summarize repeated two-node
graphs, not interactions between organisms from different worlds.

Two post-hoc graph windows are reported:

1. **Early:** transitions 1–128, when every organism is alive. This reuses the
   formal experiment's early boundary, but the graph questions were not
   preregistered.
2. **Matched coexistence:** transitions 1 through the transition immediately
   before the first exhaustion anywhere in the matched B/C bundle. Both
   conditions use the same endpoint in each case. Endpoints range from 191 to
   894, median 223. No capture after a partner's disappearance enters these
   graphs. These windows remain dependent on observed mortality.

## 1. Weighted organism–resource graph

There are four nodes per paired world: two organisms and two renewable prey
slots. An edge's weight is the number of captures by that organism from that
slot. **P0 and P1 identify the recurring prey slots/orbits, not unique prey
individuals across reappearances.** All four nodes remain even if an organism
never feeds. A missing edge means no recorded capture in the window, not no
encounter, competition, or physical interference.

| Window | Condition | Captures | Neither fed | Only one fed | Both fed | Disjoint source use among pairs where both fed |
|---|---|---:|---:|---:|---:|---:|
| Early 128 | B | 206 | 1 | 11 | 32 | 6/32 |
| Early 128 | C | 132 | 3 | 16 | 25 | 5/25 |
| Matched coexistence | B | 406 | 0 | 11 | 33 | 1/33 |
| Matched coexistence | C | 322 | 1 | 13 | 30 | 3/30 |

For pairs where both feed, resource overlap is
`sum_j min(captures_1j / captures_1, captures_2j / captures_2)`.
It is zero for disjoint recorded source use and one for identical proportional
use. It is undefined when either organism has no captures.

In the matched window, mean overlap is **0.664 in B** and **0.644 in C**.
Conditioning on each organism's total and each prey slot's total, random
allocation gives exact expected means **0.688** and **0.637**, respectively.
The expectation enumerates the feasible 2×2 tables with hypergeometric weights.
These summaries do not establish systematic resource partitioning beyond that
simple reference. In particular, two of C's three disjoint graphs contain only
one capture per organism.

The top-row illustrations were selected **after analysis**:

- **C case 026:** highest capture count in the matched window, 33 captures
  through transition 894. Organism 1 takes 10 from P0 and 1 from P1; organism 2
  takes 9 from P0 and 13 from P1. Sharing both sources coexists with unequal
  capture totals (11 versus 22).
- **C case 036:** highest capture count among C's disjoint graphs, seven captures
  through transition 191. Organism 1 takes two from P1; organism 2 takes five
  from P0. This illustrates separation within a window, not an established
  specialization or an agreement to divide resources.

## 2. Directed capture-succession graph

Nodes are the two organism roles. Each edge links the capturer of one event to
the capturer of the immediately following event in that world. Self-loops
represent the same organism capturing again; cross-edges represent a switch.
Only event order is encoded, not the time gap or causal influence.

Simultaneous captures have no declared internal order. Edges touching such a
group are omitted, and the analysis never bridges across it. The early window
contains two such groups in B and one in C; the matched window contains four
and two, respectively.

| Window | Condition | Cross-edges / all ordered edges | Observed switching | Reference switching, preserving resource weights | 95% reordered reference range |
|---|---|---:|---:|---:|---:|
| Early 128 | B | 78/158 | 49.4% | 47.5% | 42.4–51.9% |
| Early 128 | C | 48/88 | 54.5% | 47.0% | 39.8–53.4% |
| Matched coexistence | B | 162/350 | 46.3% | 45.9% | 41.7–50.3% |
| Matched coexistence | C | 143/273 | 52.4% | 45.2% | 40.3–49.8% |

For the matched window, the C graph has weights
`[[42, 68], [75, 88]]` (row = previous capturer, column = next capturer).
The B graph has weights `[[92, 80], [82, 96]]`.

The C excess over the resource-conditioned reference is **7.1 percentage
points** in the pooled matched window; B's is **0.4 points**. Giving equal weight
to each informative world instead of pooling edges yields excess switching of
**5.0 points for C** (30 worlds) and **0.5 points for B** (33 worlds). Informative
means there is at least one ordered edge and both roles appear in singleton
capture events. All worlds and missing-edge counts remain in `analysis.json`.

These are descriptive summaries with different contributing counts, not a
formal paired estimate of a C−B effect. The reference ranges are **not confidence
intervals**. The probe inspects multiple views and windows after the experiment;
being outside a reference range is not a prospective hypothesis verdict.

### What the reference preserves

For each world and window, preserve every event time and prey-slot identity.
Hold simultaneous events fixed. Within each prey slot, permute the capturer
labels among singleton events. This preserves the complete organism-by-prey
capture totals and therefore the weighted bipartite graph. It changes only
which eligible times carry each capturer label. It does not shuffle events
between worlds, conditions, or windows.

Two thousand reorderings use NumPy `default_rng` with seed `202610120517`.
The plotted reference mean is computed analytically; the range uses the linear
2.5th and 97.5th percentiles of the reordered pooled fractions. For adjacent
events from the same prey slot, expected repetition uses sampling without
replacement from that slot's role counts; for different slots it uses the dot
product of the two role-share vectors. The unconditioned, count-only expectation
is also retained in `analysis.json` for transparency.

This is a combinatorial ordering reference, not a physically executable
counterfactual. It does not preserve changing energy, location, controller
state, inter-capture intervals for each individual, or temporal changes in
opportunity. Such dynamics, including individual foraging cycles and contact,
can account for structure relative to the reference without social coordination.
In C's matched window, 72 of the 143 capturer switches also change prey slot;
71 remain on the same slot. Alternation is therefore not confined to either type.

## Interpretation and next questions

The graph view makes a useful distinction: **how food is distributed and how
captures are ordered are different observables**. Similar weighted resource
graphs can accompany different temporal sequences. C shows an exploratory
excess of capturer alternation relative to a reference that retains its observed
resource allocation, in both inspected windows. This is a candidate temporal
pattern to investigate, not a new social behavior assigned to the controller.

Existing movement and feeding records could next help distinguish individual
foraging cycles, local resource availability, geometric interference, and
changes in state. This probe does not introduce those additional analyses,
new resources, new simulations, or a formal coordination claim.

## Reproduction and files

From the repository root, with NumPy, SciPy, and Matplotlib available:

```bash
# Optional: rebuild the compact extract from the 44 pinned playback files.
python docs/v0_4/exploratory_feeding_graphs/extract.py
# Validate against original outcomes, compute graphs, and run label reorderings.
python docs/v0_4/exploratory_feeding_graphs/analyze.py
python docs/v0_4/exploratory_feeding_graphs/plot.py
```

- `feeding_events.json`: compact event extract and original source blob hashes.
- `analysis.json`: all per-world matrices, denominators, expectations, and summaries.
- `feeding_graphs.svg` / `feeding_graphs.png`: the figure above.
- `extract.py`, `analyze.py`, `plot.py`: reproducible extraction and analysis.

The formal EXP-002 records, runtime, resource settings, cohort, and primary
reserve analysis remain unchanged. No simulation or resealing is required.
