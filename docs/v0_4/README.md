# Seed Model v0.4 — shared-world interaction

**Date:** 2026-10-10 (America/Santiago)

**Revision:** D0 — first design and preregistration draft

**Status:** Open to revision. No v0.4 implementation or experiment has been run
as part of this draft.

This is the canonical initial scope and success-criteria record for v0.4. It
starts planning after the [v0.3 closure](../v0_3/V0_3_CLOSURE.md), while preserving
the [original roadmap and subsequent evolution](../PROJECT_EVOLUTION.md).
It is not yet an executable experimental protocol: the choices listed below
must be resolved for each planned comparison.

## 1. Question and expected contribution

> How do behavior and energy acquisition change when two minimal organisms,
> each with individual experience, share resources and space, and what
> additional contribution does mutual visual access make?

The initial contribution is an interpretable comparison of solitary and paired
organisms, separating shared-world effects from the additional effect of
seeing the companion. Competition through resource depletion is already an
ecological interaction, even when the organisms do not see each other.

The purpose is to discover what the existing architecture produces in this
setting. Cooperation, alignment, following, avoidance, improved survival, and
learned social recognition are possible interpretations to investigate, not
required outcomes or behaviors to install in advance. Two organisms establish
a dyadic comparison; they do not establish behavior in larger groups.

## 2. Starting organism and architectural continuity

Use the EXP-005 `recovery_local_spatial` organism as the behavioral reference,
with historical executable
`e090753800d40ac90189357daa967de6edc546fe`. The closure contains its immutable
configuration, provenance, and interpretation.

Initially retain its local survival instinct, recovery, ideal bodily
self-orientation, bounded candidate-local associations, and acquired food-place
anchor with installed return. Each organism has its own energy, sensory view,
working state, memory, lifetime, and random-number stream. No organism receives
the other's hidden state, identity label, global position, or intentions.
Simulator and observer identifiers remain available for accounting only.

The initial comparison does not add social incentives, cooperative rewards,
new approach/avoidance rules, visual-motion guidance, or the relative-action
selector. A compact companion might already elicit inherited approach behavior;
that would not establish recognition of a conspecific or a learned social act.

Integrating the inherited encoder and learned latent predictor is an optional
future architectural investigation, not a prerequisite for this question.
Existing geometric prediction is also distinct from learned causal attribution.
The [instinct design law](../INSTINCT.md) continues to govern installed rules
and the distinction between installed and acquired behavior.

Implement the shared-world extension separately from frozen v0.3 records.
Record inherited components and any necessary simulator adaptations, rather
than silently modifying the historical reference.

## 3. Initial comparison conditions

These are separate experimental conditions, not extra control bodies placed
together in one world.

| Condition | Organisms and perception | Interpretation |
|---|---|---|
| A — solitary reference | One organism, with the inherited sensory and behavioral profile. | Behavior and energy acquisition without another consumer or body. |
| B — shared world without mutual visibility | Two independent organisms share food and physical space; neither body contributes a visual signal to the other. | Effects of another consumer/body without visual access to it. |
| C — shared world with mutual visibility | Same shared-world setup as B, but each body is included in the other's ordinary visual scene. | Additional effect of mutual visual access under the installed controller. |

B retains the same body collisions and bodily motion feedback as C. It is not
a condition with no possible sensory evidence of another body. Nonvisual
effects of contact and resource use remain possible.

In C, rendering a companion must use the same physical body in the ordinary
ray/occlusion process. There is no privileged social channel. Whether this
changes behavior through approach, avoidance, occlusion of food, or another
existing mechanism is something to inspect; C minus B is initially the total
effect of the visibility intervention.

B and C must share initial states, world/resource settings, and the declared
randomness scheme within each case bundle. Use a fixed total resource supply
across the initial conditions. A versus B therefore measures the combined
consequences of sharing that supply and physical space; it does not isolate
resource depletion from collisions.

Where the two paired organisms start from different poses or seeds, obtain
matched solitary counterparts for both roles in separate A worlds and average
them within the case. Role labels must not create unintended priority in
movement or food allocation. Exact start sampling and pairing remain to be
specified before evaluation.

**Initial environment proposal:** reuse the EXP-005 `moving_slow` profile and
its 1,024-transition horizon as a starting reference, with changes required
only for the additional organism and declared shared-world semantics. These
are provisional design choices, not newly validated settings. Do not begin
with a speed/distance/resource sweep.

## 4. Expectations to test

| ID | Provisional expectation | What would limit or contradict it |
|---|---|---|
| V04-H1 — shared-world consequences | Adding another organism changes per-organism energy acquisition and/or behavior relative to matched solitary lives. A reduction due to competition is plausible; no beneficial direction is required. | No resolved difference on the declared measures. This does not prove the organisms are independent in every respect. |
| V04-H2 — visual contribution | Mutual visibility changes behavior and/or reserve maintenance beyond shared resources and contact alone. The direction is open. | An unresolved reserve contrast and no supported behavioral difference on the declared measures. Visual access may have little useful influence under this controller. |

These are draft expectations, not established facts. Each operational claim
must name its measure. A trajectory difference does not substitute for a
failed reserve prediction, and a reserve difference does not prove recognition,
cooperation, learning, or a particular behavioral mechanism.

Acquired memory remains active in the reference profile, but this comparison
does not isolate its contribution. A separate memory ablation would be needed
for a new causal claim about memory.

## 5. Proposed measurements and analysis

**Proposed primary outcome:** full-horizon restricted reserve per organism,
using the v0.3 convention: sum post-transition bodily energy over the declared
horizon, divide by that horizon, and contribute zero after terminal exhaustion.
Average the two organisms within each paired case.

**Proposed primary contrast:** C minus B in case-level mean restricted reserve.
This asks whether mutual visibility improves or worsens reserve maintenance;
both signs are informative.

**Secondary comparison:** B minus the matched A mean for shared-world effects.
C minus A may be reported as the combined change. These are contemporaneous
v0.4 controls, not pooled comparisons against historical v0.3 outcomes.

Use paired differences and uncertainty estimates over independent case
bundles. Two organisms in the same world, their transitions, and repeated
captures are not independent replicates. A paired case-bootstrap 95% interval
is the starting analysis proposal; sample size, stratification, resampling
settings, and the final interpretation rule remain to be recorded.

Report individual outcomes alongside pair means: survival, feeding/capture
events, energy histories, and within-pair imbalance. A healthy organism must
not conceal an exhausted companion in the average.

Trajectories are part of the planned report, not an optional decoration:

- Show organism paths, food/prey state, energy, feeding, collisions, and issued
  action authority with synchronized time.
- Compare all conditions for selected matched cases, including the worst,
  typical, and best outcomes under a rule fixed before evaluation.
- Inspect inter-organism distance, relative heading, resource use, and actual
  visual exposure when available from observer records.
- Keep additional interesting examples, but identify them as post hoc rather
  than replacing the planned examples.

Event definitions and denominators must be stated. Proximity, similar heading,
or following the same resource do not by themselves demonstrate social
coordination. Observer knowledge of bodies or resources is not fed back into
the organisms.

## 6. What counts as success and completion

Engineering completion, a supported scientific finding, and version closure
are distinct decisions.

| Level | Criterion |
|---|---|
| Functional implementation | Two organisms retain separate states and local inputs, act in a shared physical world, and consume each resource only according to the declared allocation rule. The visibility switch changes the intended visual access while preserving other configuration. |
| Inheritance and interpretability | Focused checks establish the inherited single-organism behavior and the new state/visibility/resource boundaries. Transition ordering, simultaneous claims on food, and terminal-body handling are explicit. Installed mechanisms and acquired state are distinguishable in the report. |
| Comparison delivered | The declared evaluation is completed or its shortfall is disclosed; compatible records, source/configuration identity, paired analysis, and planned trajectory views are available. Early termination through energy exhaustion is an outcome, not an execution failure. |
| Scientific interpretation | Report effect estimates, uncertainty, individual failures, and counterexamples. An interval excluding zero supports a directional reserve difference under the declared analysis; an interval spanning zero leaves the difference unresolved. Evidence for practical similarity requires a margin and rule chosen before evaluation. |
| Phase closure | The implemented comparison and its limits can be explained and shared, with a reproducible reference configuration and a dated disposition of open questions. Positive, unfavorable, or unresolved findings can all support closure. |

An incomplete campaign remains labeled partial; disclosing its shortfall does
not turn it into a completed campaign.

There is no required survival percentage, cooperation threshold, or requirement
that C outperform B. Stage completion does not mean all hypotheses are
supported. A behavioral result found during exploration can motivate a later
declared test; it cannot retrospectively become the original primary outcome.

If a concrete implementation defect prevents interpretation, report and fix
that defect. An unfavorable result with functioning instrumentation is not
itself a reason to retune or prolong the phase until it becomes favorable.

## 7. A revisable preregistration

This document is a guide for making decisions visible, not an instruction to
anticipate every edge case before allowing an organism to act.

During design and exploration, hypotheses, mechanisms, and settings may change.
Use short, dated amendments explaining the change, its reason, what evidence
has already been inspected, and which future comparison it affects. Preserve
earlier revisions in Git and keep original run identities. A separate task
document is not required for each adjustment.

Before a planned evaluation, record a compact experiment snapshot: question,
conditions, executable/configuration identity, cases and stopping rule,
outcomes, analysis, and trajectory-selection rule. Fix that comparison for its
execution, not the architecture for the remainder of the project.

After outcomes have been inspected, new analyses and changed mechanisms remain
welcome, with their timing labeled. Preserve the original comparison and
verdict; test the revised claim with new evaluation data when warranted.
Do not silently merge records from changed definitions or label an analysis
chosen after inspection as preregistered.

For a run-affecting bug, preserve the affected evidence, document its scope,
and decide whether it invalidates particular records or the comparison.
Resume an unchanged interrupted run from compatible checkpoints. Neither case
requires inventing outputs or erasing the development history.

## 8. Open choices and immediate next step

The next step is a small implementation of the shared-world and visibility
conditions, followed by bounded exploration of all three conditions. This
draft does not start those runs.

Before the first evaluated comparison, resolve:

- World/resource profile, starting poses and role pairing, and lifetime horizon.
- Shared transition ordering, physical contact, food contention, and what
  happens to a terminal organism's body.
- Number of independent case bundles, seed domains, execution identity, and
  resumable collection.
- Final outcome definitions, uncertainty procedure, any practical-effect
  margin, and deterministic trajectory selection.

Resolve these as the implementation becomes concrete. Use targeted engineering
checks for the new boundaries; a catalogue of hypothetical failures or a broad
parameter search is not an entry requirement.

## 9. Explicitly deferred questions

A responsive partner versus a non-contingent moving body is a possible later
extension. It would require a declared movement/replay construction and matched
appearance, contact, and resource semantics. It is not a fourth mandatory arm
of the initial shared-world question.

Also deferred: learned recognition of another agent; self/world attribution
through a learned predictor; learned food/non-food discrimination; new social
drives; larger groups; formal biological benchmark alignment; and full Seed 1.0
parameterization. The larval zebrafish remains a biological reference, not a
claim of equivalence for this dyadic model.

## 10. Dated decision log

| Date | Revision | Decision and evidence status |
|---|---|---|
| 2026-10-10 | D0 | Open v0.4 planning around shared-world effects and mutual visibility, using the closed EXP-005 organism as reference. Define revisable success criteria and proposed paired reserve/trajectory reporting. No v0.4 evidence inspected; no implementation or runs performed for this draft. |
