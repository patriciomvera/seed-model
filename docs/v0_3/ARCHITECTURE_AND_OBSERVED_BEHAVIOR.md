# Seed Model v0.3 — instinct, orientation, memory and observed behavior

**Current status: v0.3 development stage CLOSED — 2026-10-10.** Read the
[canonical closure](V0_3_CLOSURE.md) for the immutable reference organism,
central EXP-005/006 findings, and supplementary EXP-007 provenance limits.

**Historical evidence snapshot: 2026-09-20, through EXP-004.** The component
diagram and earlier synthesis below describe that snapshot, not the later
guidance/relative-selector profiles. This document describes the
implemented organism and the behavior observed in the evaluated S0 worlds. It
does not amend frozen protocols, define a new experiment or replace the
canonical V03-H1–H4 hypotheses.

**2026-09-21 forward-looking note.** The [biological benchmark direction](BIOLOGICAL_BENCHMARK_DIRECTION.md)
uses this implemented architecture and evidence snapshot as a development foundation while
selecting larval zebrafish behavioral references and a separate computational comparator for
future evaluation. It does not recast the S0 experiments as biological validation.

The central result is architectural: explicit innate rules, a small internal
frame of reference and bounded acquired information can work together to
improve reserve maintenance and sustained feeding in the conditions tested.
The individual mechanisms do not need to be complex for their interaction to
produce useful trajectories and feeding patterns.

![Seed v0.3: component roles, action authority, feedback and observed system patterns](figures/seed_v03_architecture.svg)

[PNG version](figures/seed_v03_architecture.png) · [Reproducible diagram source](figures/build_diagram.py)

## What each component gives the organism

| Component | Permitted information | State and rule | Contribution to action | What it does not provide |
|---|---|---|---|---|
| **Instinct: local survival ROM** | Local binocular distance profiles, bodily energy, bounded pursuit state and controller RNG | Installed avoid, approach, persist and explore rules | A default action proposal even with no acquired memory | Food identities, nutritional labels, a remembered route or a learned survival objective |
| **Instinct: recovery** | Issued movement, weakness-adjusted expected forward movement and completed body-frame motion | Bounded blockage counter and turn bout; two blocked attempts trigger recovery | Escape turns when attempted movement produces insufficient progress | A food destination; recovery can act without a spatial anchor |
| **Orientation** | Completed forward/lateral displacement in pre-transition body axes and actual signed rotation | Ideal integration into newborn-relative position and heading | A frame in which a remembered place can be stored and its relative bearing computed | A world pose input, a map, external landmarks or drift correction |
| **Associative memory** | Local candidate/action/energy features and completed net energy changes | Bounded tabular associations, finite credit trace, retention and eviction; candidate-local reference: K=16, W=3, decay=0.5, learning rate=0.5, retention=12 transitions | Ranking among visible compact candidates during ROM approach | Recall of an unseen place, source-value comparison or unrestricted motor control |
| **Spatial memory** | Updated internal position and strictly positive completed net energy change | One replaceable anchor containing internal position, gain and update transition; maximum eligible age 256 | An acquired destination for installed return/search rules | A route, a map, a list of food sources or a comparison of their remembered yields |
| **Installed return/search rules** | Eligible anchor and current internal orientation | Bounded 64-transition attempt, 0.5-unit arrival tolerance, fixed steering/search rules | Return/search proposal below recovery, avoidance and visible approach | A learned steering policy or a guarantee of the shortest path |

The diagram groups installed return/search steering with innate action rules.
That is a conceptual grouping, not a claim that all those rules live in
`instinct.py`: return steering is implemented in `spatial_memory.py`, and the
integrated authority order is implemented in `static_foraging.py`.

Orientation is an internal reference state, not an acquired food memory.
Recovery uses completed bodily motion directly; it does not need the integrated
position to identify blockage. The current implementation enables its bodily
feedback through the orientation option.

## One continuous perception–action loop

1. Activate food due to reappear, then obtain current local rays and bodily
   energy. Reappearance information remains inside the simulator.
2. Produce the innate proposal. If it is an approach decision, associative
   memory can rank the visible compact candidates.
3. Resolve motor authority: **recovery > avoidance > visible approach >
   remembered-place return/search > persist/explore**. Terminal exhaustion
   prevents another transition. Physical collision resolution applies to every
   issued action.
4. Execute the action through weakness and collision resolution. Resolve food
   contact, subtract metabolic cost and apply finite food energy up to capacity.
5. Complete the associative energy update. Only an actually issued approach
   contributes a new approach key; recovery/return overrides do not receive
   credit as if the displaced approach had executed. Previously eligible trace
   entries can still receive delayed credit under the existing rule.
6. Convert actual motion into body-frame feedback and integrate orientation.
   Update recovery working state from the completed movement. A strictly
   positive net energy change then acquires or replaces the spatial anchor at
   the **post-motion** internal position.
7. Carry the resulting organism state into the next decision.

Feeding is an event inside a life: it does not reset orientation, acquired
memory or the organism. A newborn resets these independently. Food contact
alone does not imply anchor acquisition; the completed net energy change must
be positive. The stored gain is currently not used to choose between multiple
remembered destinations.

The motion adapter is an explicit modeling shortcut. It uses resolved
simulator poses internally to expose ideal body-relative movement, rather than
giving global coordinates to the organism. Precision is ideal: sensor noise,
drift and landmark correction have not been evaluated here.

The following editable Mermaid view captures the functional loop. Signals are
split more precisely in the component table above.

```mermaid
flowchart TB
    S["Local rays and bodily energy"] --> I["Instinct and bounded recovery"]
    S --> M["Associations and one acquired place"]
    O["Birth-relative orientation"] -->|Internal frame| M
    O -->|Internal pose| A["Action authority"]
    I -->|Innate proposal| A
    M -->|Ranking or destination| A
    A --> P["Body and world resolution"]
    P -->|Next local observation| S
    P --> F["Permitted completed feedback"]
    F -->|Body-frame motion| O
    F -->|Movement result| I
    F -->|Net energy change| M
```

Global pose, food identifiers, nominal yields, availability, schedules and
researcher records remain simulator/observer information. The organism can
experience local geometry and bodily consequences without receiving their
hidden causes as labels. Complete trajectories are researcher records, not
the seed's memory.

## Installed, acquired and observed

| Category | Current examples |
|---|---|
| **Installed mechanisms** | Local ROM priorities; blockage detection and recovery; ideal motion sensing and integration; memory update/retention rules; return/search steering and authority |
| **Acquired content** | Association scores revised by experience; the latest internally located positive-gain place |
| **Observed system behavior** | Recovery from corner traps, altered trajectories, repeated source access, source switching, improved reserve maintenance and survival through the tested horizon |

Here, **emergent behavior** means the realized whole-life trajectory and feeding
pattern produced by the interaction of these mechanisms, acquired state and
environment. It does not mean that the agent invented recovery or return
steering. The spatial destination is acquired; the rule used to move toward it
is installed. The experiments measure particular architectural comparisons,
not an independent causal contribution for every component.

## Evidence from EXP-003

EXP-003 evaluated **64 paired cases × four arms = 256 lives**, with a
512-transition horizon and fixed, uniformly yielding food sources.

The reserve endpoint is mean post-transition energy over the fixed horizon,
with zero for the remainder after terminal exhaustion. Thus reserve maintenance
and survival are related but distinct outcomes.

| Arm | Mean restricted reserve | Horizon survivors |
|---|---:|---:|
| `legacy_rom` | 0.9241543 | 63/64 |
| `recovery_rom` | 0.9377412 | 64/64 |
| `recovery_local` | 0.9281602 | 64/64 |
| `recovery_local_spatial` | 0.9610279 | 64/64 |

Adding the spatial package to recovery plus local association increased mean
restricted reserve by **+0.0328677**, with a stratified whole-case bootstrap
95% interval **[+0.0299307, +0.0362185]**. All 64 paired differences were positive.
This supports the package's utility in this ecology; it does not isolate the
effects of destination content, return steering and local retention of the
agent near feeding opportunities.

The spatial arm recorded 2,051 positive-gain anchor acquisitions/replacements,
8,105 directed-return actions, 4,951 local-search actions and 100 entries into a
previously remembered region. These demonstrate mechanism use. They do not
identify each feeding event as caused by recall. Four-corner engineering
regressions separately established escape in the specified controlled starts.

The associative addition was not uniformly beneficial: `recovery_local` minus
`recovery_rom` averaged **−0.0095810** reserve. More memory activity alone is not
evidence of better survival behavior.

Source: [frozen EXP-003 report](https://github.com/patriciomvera/seed-world-model/blob/46299ea6969978ce781c1bb5964f8d57c5733d9f/v0_3/experiments/exp_003_s0_navigation/REPORT.md).

## Evidence from EXP-004

EXP-004 evaluated **64 case bundles × three conditions × three arms = 576
lives**, with a continuous 1,024-transition horizon. A life was not restarted at
512. Conditions changed source yields while preserving the architecture,
source geometry and fixed reappearance rule.

“Near” and “far” describe source distance at birth, not a permanent travel cost.
Sources did not gain distinguishing nutritional labels in the agent's input.

| Food condition | Near / far nominal yield | Recovery ROM: reserve; survivors | + Local association: reserve; survivors | + Spatial memory: reserve; survivors |
|---|---|---|---|---|
| Uniform | 0.25 / 0.25 | 0.9398; 64/64 | 0.9317; 64/64 | 0.9633; 64/64 |
| Far-high | 0.0625 / 0.4375 | 0.9179; 64/64 | 0.9055; 64/64 | 0.9575; 64/64 |
| Near-high | 0.4375 / 0.0625 | 0.6621; 43/64 | 0.7959; 59/64 | 0.9560; 64/64 |

The spatial arm consumed from both sources in **every life across all three
conditions**. Its mean per-life fraction of feeding events at the far source
remained about **51–52%** when yields were swapped. Together with the reserve
and survival results, this supports robust repeated food access under the
evaluated yield assignments. It does not show deliberate diversification.

The primary second-half spatial yield-swap response was
**Q = −0.000916 feeding events/transition**, with a 95% stratified bootstrap
interval **[−0.002167, +0.000336]**: 23 positive, 16 zero and 25 negative case
differences. Here, for each condition, `B = (N_far − N_near) / 512`, and
`Q = B_far_high − B_near_high` in transitions 513–1,024. The result does **not**
support a positive allocation shift toward the source assigned higher yield.
Q also reflects activity and survival; it is not a direct test of internal
preference.

Local association had condition-dependent consequences: it reduced average
reserve relative to recovery alone in uniform and far-high, but increased
reserve and horizon survival in near-high. Its contribution should therefore
not be described as universally useful or universally harmful.

Longer observation established that the spatial arm's functioning persisted
through the declared horizon and exposed later failures in other arms. It
does not, by itself, establish that additional time improved learning.
EXP-003 and EXP-004 use different case cohorts; matching case numbers across
them is not an inferential pairing.

Nominal yield is not the same as absorbed benefit: energy is capped, and the
spatial arm lost about 11.6 nominal energy units per life to capping in each
condition. Any account of food value must distinguish offered energy, absorbed
energy and completed net energy change.

Sources: [frozen EXP-004 report](https://github.com/patriciomvera/seed-world-model/blob/b6f5e45a49dbfc1a6c1c78eb3e1d64fd3f5a0f3e/v0_3/experiments/exp_004_s0_food_value_response/REPORT.md),
[protocol](https://github.com/patriciomvera/seed-world-model/blob/b6f5e45a49dbfc1a6c1c78eb3e1d64fd3f5a0f3e/v0_3/experiments/exp_004_s0_food_value_response/PROTOCOL.md),
[analysis](https://github.com/patriciomvera/seed-world-model/blob/b6f5e45a49dbfc1a6c1c78eb3e1d64fd3f5a0f3e/v0_3/experiments/exp_004_s0_food_value_response/results/analysis.json).

## Closure update and current limits

**2026-10-10 closure update.** In moving_slow, EXP-005 local-plus-spatial minus
ROM reserve was +0.23854 [+0.15559, +0.31801]; adding the spatial package to local
association gave +0.26874 [+0.19794, +0.33913]. Storage and installed steering
were not separately ablated. EXP-006 adaptive-minus-frozen was -0.009091
[-0.067395, +0.052980], which did not demonstrate the intended reserve advantage.
Tested guidance-minus-legacy was unfavorable: -0.145416 [-0.233300, -0.056783].
These are restricted-reserve contrasts, not survival differences or general
verdicts about learning. The [closure](V0_3_CLOSURE.md) pins reports, protocols,
and full-precision analyses and preserves counterexamples.

EXP-005 and EXP-006 are the central moving-prey evidence (896 lives); EXP-007
is supplementary (384 lives) with an explicit executable-provenance limitation.
Motion detection, capture, acquired updates, or later improvement alone do not
demonstrate learned food significance, hunting, or biological equivalence.

**2026-09-21 EXP-005 update.** The completed frozen visual small-prey evaluation is recorded in
[`v0_3/experiments/exp_005_visual_prey_pursuit/`](../../v0_3/experiments/exp_005_visual_prey_pursuit/README.md).
Within its slow-moving-prey world, the local-plus-spatial package exceeded recovery ROM on the
predeclared restricted-reserve endpoint. This is evidence of utility in that evaluated world; it
does not establish biological validity, learned food recognition, or predictive interception.

- EXP-003/004 food is stationary with fixed reappearance; EXP-005 onward adds
  controlled static/slow-moving prey. Robustness is conditional on the evaluated
  worlds, yields, initial-state distributions and finite horizons; 64/64 survival
  in a static cohort does not mean universal or indefinite survival.
- Recovery and spatial return are different mechanisms. A return turn may
  temporarily increase distance to its anchor; neither optimal paths nor
  learned route improvements have been demonstrated.
- There is one replaceable spatial anchor, ideal motion integration and no
  learned source-value list. A hunger-driven survival objective does not imply
  a demonstrated nutritional preference.
- Memory has bounded state, but these experiments do not charge a separate
  energetic cost for storing, querying or updating it. Home-hardware
  performance of a future neural system has not been established.
- The inherited neural predictor/integrator and real encoder validation are
  outside the evaluated controller path. The orientation integrator described
  here is the implemented motion-state update, not that neural component.
- Full circadian dynamics, another autonomous prey agent and
  public website/API/MCP infrastructure remain future work.

**Historical direction, superseded by the 2026-10-10 closure.** The agreed
direction at the earlier stage was to continue locally and reserve Colab
for consideration in the final moving-food experiment. That prospective food
object can follow a researcher-controlled trajectory without receiving its
own agent policy. The trajectory must not be supplied to the seed. This is a
direction, not an implemented capability or a frozen experimental protocol.

## Implementation and evidence provenance

Implementation snapshot: `b6f5e45a49dbfc1a6c1c78eb3e1d64fd3f5a0f3e`.
Relevant package files are `instinct.py`, `recovery.py`, `orientation.py`,
`associative_memory.py`, `memory_controller.py`, `spatial_memory.py` and
`static_foraging.py` under `v0_3/seed_model/`.

- EXP-003 execution: `0a68de41904567e4a5618c86b23e5e3b68befef2`.
- EXP-003 published results: `46299ea6969978ce781c1bb5964f8d57c5733d9f`.
- EXP-004 freeze: `1fdae982640aeb4975a11a1e348859e986f3562f`.
- EXP-004 published results: `b6f5e45a49dbfc1a6c1c78eb3e1d64fd3f5a0f3e`.

This synthesis uses the named EXP-003 contrast and EXP-004 per-arm summaries;
it does not depend on the previously identified overwritten EXP-004
`spatial_minus_local` export. Correcting that analysis export is a separate
analysis-maintenance task and requires no new scientific lives.
