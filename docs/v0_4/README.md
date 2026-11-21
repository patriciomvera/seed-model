# Seed Model v0.4 — shared-world interaction

**Current status — 2026-11-21:** development stage CLOSED by Patricio Vera. Read the [canonical closure](V0_4_CLOSURE.md) for the achieved experience-to-action capability, observed autonomous feeding and specific remaining limits. [v0.5](../v0_5/README.md) is the selected next research direction. Earlier entries below preserve their dated scope.

**Date:** 2026-10-10 (America/Santiago)

**Revision:** D3 — minimal Flatland geometry scope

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
configuration, provenance, and interpretation. The v0.4 morphology adaptation
below changes the embodiment of this inherited controller and must receive its
own configuration identity; it is not an exact reproduction of EXP-005.

Initially retain its local survival instinct, recovery, ideal bodily
self-orientation, bounded candidate-local associations, and acquired food-place
anchor with installed return. Each organism has its own energy, sensory view,
working state, memory, lifetime, and random-number stream. No organism receives
the other's hidden state, identity label, global position, or intentions.
Simulator and observer identifiers remain available for accounting only.

The initial comparison does not add social incentives, cooperative rewards,
new approach/avoidance rules, visual-motion guidance, or the relative-action
selector. Depending on its projected geometry, a companion might already elicit
inherited approach or avoidance behavior; that would not establish recognition of a
conspecific or a learned social act.

Integrating the inherited encoder and learned latent predictor is an optional
future architectural investigation, not a prerequisite for this question.
Existing geometric prediction is also distinct from learned causal attribution.
The [instinct design law](../INSTINCT.md) continues to govern installed rules
and the distinction between installed and acquired behavior.

Implement the shared-world extension separately from frozen v0.3 records.
Record inherited components and any necessary simulator adaptations, rather
than silently modifying the historical reference.

## 2.1. Minimal size parameterization in Flatland

**Decision clarified, 2026-10-10:** for v0.4, parameterized morphology means
only simple geometric sizes and proportions: organism length/width and prey
dimensions relative to the organism. Use a simple fixed 2D larva-like outline
with a rounded front and tapering rear, scaled by those dimensions. The question
is how this embodied organism perceives and acts in its Flatland world.
The geometry used for contact and ordinary visual occlusion must be consistent.

[Westphal and O'Malley (2013)](https://doi.org/10.3389/fncir.2013.00108)
describe approximately 4 mm larvae at 5 days post-fertilization capturing
approximately 200 micrometre-long paramecia. Adopt **prey length / organism
total length = 0.05** as the nominal starting ratio: organism length `L = 1`,
prey length `0.05 L`. The 4 mm value is reference metadata. Record any chosen
width as a simple approximation unless sourced; prey length is not its radius.
A detailed anatomical measurement campaign is not required to begin.

Retain the abstract sensing, movement, capture, and energy mechanisms. Eye and
capture locations need only remain geometrically coherent with the simple
outline; reconstructing biological eyes or a mouth is not an additional task.
There is no digestive anatomy, skeleton, tissue, tail articulation, swimming
mechanism, hydrodynamics, water density/viscosity, daylight cycle, or illumination
model in this extension. Parameterizing sensory organs, species physiology,
locomotion, or environmental media belongs to later work; no general framework
for those mechanisms is required in v0.4.

Use the same size profile in A, B, and C, including new solitary controls.
Keep the historical disc reference for inheritance checks. Record the conversion
from legacy diameter units to body-length units so the geometric change is
explicit. Prey size does not automatically change energy yield, movement, or
replenishment. Check that the smaller prey is represented by the existing ray
sampling and downstream inputs; this is an implementation check, not a demand
for biological retinal calibration.

The larva provides relevant proportions and a point of comparison. It does not
supply a requirement to reconstruct the animal. Subsequent versions or other
researchers may add mechanisms when their questions require them.

## 2.2. Discrimination questions and biological comparison

This phase now includes food/non-food discrimination and responses to
similar-bodied organisms as research questions. Distinguish detecting a shape,
acquiring its significance through consequences, and recognizing a conspecific.
Additional senses and representations remain possible later investigations;
these questions do not require adding them to the initial implementation.
No sensor returns `food`, `same_species`, or simulator IDs.

The initial A/B/C comparison does not isolate learned discrimination. A later
discrimination probe should include non-food controls matched for apparent size
and motion, and an appropriate learning control before attributing an effect to
experience. Failure of two cues to remain distinguishable in the controller's
input calls for a representation check before a learning claim.

Plan a scoped external behavioral comparison at closure using available observables:
distance and angular error during approaches, turning, captures and failed
approaches under explicit event definitions. Report distances in body lengths.
[Trivedi and Bollmann (2013)](https://doi.org/10.3389/fncir.2013.00086) provide
measured approach sequences; [Bianco et al. (2011)](https://doi.org/10.3389/fnsys.2011.00101)
show different responses to small and large moving visual stimuli. Choose the
comparable assay and definitions before evaluation; these observations are
references to compare against, not target behaviors to install. Without a time
calibration, simulation transitions cannot be compared to biological seconds.

Developmental stage matters for the companion comparison.
[Dreosti et al. (2015)](https://doi.org/10.3389/fncir.2015.00039) found no
significant preference for a single visible companion at one week in their
assay, with stronger preference at two and three weeks; early movement coupling
was nevertheless present. Do not use older-fish social preference as the expected
outcome of the approximately 5-day morphological reference. Their partitioned
visual assay also differs from our shared resources/contact.

The comparison concerns selected observable behavior in this abstraction; it
requires neither replicating the biological environment nor adding missing
mechanisms to obtain a match. At closure, report agreements, discrepancies,
and unmodeled mechanisms separately.
Matching length ratios makes comparisons better specified; it does not establish
matching sensory resolution, locomotion, energy physiology, or biological validity.
Reserve remains the primary A/B/C outcome and spacing its key secondary outcome.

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
effect of the visibility intervention. This includes approach or avoidance driven
by projected body geometry, food occlusion, and any resulting changes in the
partner's behavior.
It does not isolate reciprocal responsiveness, social recognition, or the
contribution of each visual mechanism. Those mechanisms are part of the total
intervention being measured, not separate effects identified by C minus B.

B and C must share initial states, world/resource settings, and the declared
randomness scheme within each case bundle. Keep the same world-level resource
configuration across A, B, and C, without automatically doubling it for two
organisms. This fixes resource rules, not a guaranteed total amount of food
delivered during a life: in the inherited moving-prey profile, reappearance is
scheduled after capture, so encounter history can change realized availability.

A versus B describes the combined consequences of sharing those resources and
physical space. It does not isolate depletion from collisions or quantify an
effect beyond a pure-depletion null. Per-organism acquisition need not fall by
arithmetic alone: realized capture, replenishment, unused food, and reserve
capping depend on trajectories.

Where the two paired organisms start from different poses or seeds, obtain
matched solitary counterparts for both roles in separate A worlds and average
them within the case. Role labels must not create unintended priority in
movement or food allocation. Exact start sampling and pairing remain to be
specified before evaluation.

**Proposed food-claim tie rule:** a genuine simultaneous claim on the same
prey is allocated uniformly among eligible organisms, once for that prey.
Exclusive claims need no allocation draw. Use a dedicated simulator allocation
RNG, separate from organism/controller RNG, and record the allocation. A focused
role-exchange check must preserve the rule's symmetry: renamed roles must not
systematically win. Stochastic symmetry concerns matched randomness or the
distribution under relabeling, not identical outcomes from one arbitrary draw.

**Initial environment proposal:** reuse the EXP-005 `moving_slow` profile and
its 1,024-transition horizon as a starting reference, with changes required
for the additional organism, declared shared-world semantics, and the common
morphology adaptation in section 2.1. These are provisional design choices,
not newly validated settings. Do not begin
with a speed/distance/resource sweep.

## 4. Expectations to test

| ID | Role and provisional question | Interpretation |
|---|---|---|
| V04-RQ1 — shared-world consequences | Descriptive comparison of B with matched solitary A lives, including energy and behavior. Replaces D0's broad V04-H1. | Characterize shared-world effects without claiming a departure from a pure-depletion model. A depletion-only null is not part of the initial design. |
| V04-H2 — total visual effect on reserve | Does C minus B differ from zero in case-level mean restricted reserve? No beneficial direction is required. | Supports a total visual-access effect under the declared analysis, not reciprocal recognition or an isolated mechanism. |
| V04-H3 — spatial organization | Does C minus B differ in mean inter-organism separation over the matched joint-alive observation period defined below? Direction is open. | A measured spacing difference can coexist with unresolved reserve differences. It does not by itself establish affiliation, avoidance intent, or cooperation. |

These are draft questions, not established facts. Reserve and spacing receive
separate interpretations. A spatial result does not rescue an unsupported
reserve hypothesis, and an unresolved reserve contrast does not make a planned
spatial analysis post hoc. Neither result alone establishes learning.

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

**Predeclared key spatial outcome:** mean body-center separation in body-length
units, compared as C minus B within each case. The initial proposal uses the
same post-transition timestamps in both conditions, restricted to the prefix
during which both organisms are alive in both B and C. This avoids treating
stationary terminal bodies as social proximity or comparing unequal periods
within a case. Report that prefix duration, the number of contributing cases,
and time-resolved separation alongside the mean. Missing eligible observations
remain missing, not zero.

This is a joint-survival-limited spatial summary, not a full-horizon behavioral
effect independent of mortality. Survival differences and unequal exposure
across cases remain interpretive limits. The final time convention and any
planned fixed early window must be recorded before evaluation.

Reserve remains the primary endpoint; spacing is a key secondary outcome with
its own stated question and planned reporting. There is no composite rule that
declares the phase successful whenever either measure changes. Any later
formal joint claim must specify its multiple-outcome interpretation in advance.

Matched A trajectories from the two solitary roles may also be overlaid to
describe independent-path spacing under the same initial world profile.
They do not share depletion or contact, so contrasts with B or C include those
differences. Arbitrary cross-case pseudo-pairs can additionally mismatch prey
phase, layout, initial geometry, or survival exposure. Do not interpret such
a shuffle as evidence of social organization without an exchangeability
justification. The main spatial comparison uses the existing B control.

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
| Scientific interpretation | Report effect estimates, uncertainty, individual failures, and counterexamples. Interpret reserve and spacing separately under their declared analyses. An interval excluding zero supports a directional difference for that measure; an interval spanning zero leaves that difference unresolved. Evidence for practical similarity requires a margin and rule chosen before evaluation. |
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

The next step is a small implementation of the common morphology profile and
the shared-world/visibility conditions, followed by bounded exploration of all
three conditions. This draft does not start those runs.

Use a small number of case bundles at the proposed evaluation horizon for
this pilot, rather than relying only on a short smoke horizon to assess a
possible floor. Inspect early exhaustion, joint-alive duration, first capture,
reserve variation, and spatial-measure coverage, especially in B. This is a
feasibility check before setting evaluation size, not a search for a favorable
effect. Keep exploratory cases separate from subsequent evaluation.

The EXP-005 reference in moving_slow survived 38/64 lives (59.375%) at 1,024
transitions, as recorded in the v0.3 closure. The approximately 37% pooled
figure across several experimental profiles is not this organism's baseline.
The risk of a two-organism floor remains open; it cannot be inferred from
that pooled survival percentage alone. If the pilot is uninformative, record a
prospective change to the horizon or resource setting across the comparison,
or report that limitation, rather than silently retuning one condition.

Before the first evaluated comparison, resolve:

- Minimal body/prey sizes and proportions, legacy-unit mapping, sensor coverage,
  and the selected biological comparison observables.
- World/resource profile, starting poses and role pairing, and lifetime horizon.
- Shared transition ordering, physical contact, food contention, and what
  happens to a terminal organism's body.
- Number of independent case bundles, seed domains, execution identity, and
  resumable collection.
- Final reserve and spatial definitions, joint-alive time handling, uncertainty
  procedure, any practical-effect margin, and deterministic trajectory selection.

Resolve these as the implementation becomes concrete. Use targeted engineering
checks for the new boundaries; a catalogue of hypothetical failures or a broad
parameter search is not an entry requirement.

## 9. Explicitly deferred questions

A responsive partner versus a non-contingent moving body is a possible later
extension. It would require a declared movement/replay construction and matched
appearance, contact, and resource semantics. Replaying a partner's recorded
world trajectory does not guarantee the same relative visual input or food
occlusion once the focal organism takes a different path. A consuming versus
non-consuming replay body also changes resource competition; contact may
conflict with a forced path. These choices must be specified before interpreting
a live-versus-replay contrast as responsiveness. The initial total-visibility
question does not require this fourth arm.

Deferred from the initial A/B/C evaluation: causal tests of learned recognition
and food/non-food discrimination (section 2.2), self/world attribution through
a learned predictor, new social drives, larger groups, full biological
validation, and full Seed 1.0 parameterization. The morphology profile and
planned external comparison begin that longer-term benchmark direction; they
do not establish biological equivalence for this dyadic model.

## 10. Dated decision log

| Date | Revision | Decision and evidence status |
|---|---|---|
| 2026-10-10 | D0 | Open v0.4 planning around shared-world effects and mutual visibility, using the closed EXP-005 organism as reference. Define revisable success criteria and proposed paired reserve/trajectory reporting. No v0.4 evidence inspected; no implementation or runs performed for this draft. |
| 2026-10-10 | D1 | Review before implementation or v0.4 data: make RQ1 descriptive; clarify the total visual-access estimand; add planned spatial separation and its joint-survival limits; correct the reference survival figure and resource-supply wording; propose symmetric food-claim allocation and a small pilot at the planned horizon. Keep the three-condition scope and defer reciprocal-partner attribution. |
| 2026-10-10 | D2 | Incorporate the author's request for a parameterized larval body and biologically grounded prey/body size ratio; choose nominal 0.05 from published lengths, distinguish unresolved anatomical dimensions, and require consistent physical/sensory geometry across A/B/C. Add prospective discrimination questions and an age/assay-specific behavioral comparison at closure. Historical source/configuration and published studies inspected; no v0.4 implementation or outcomes inspected for this revision. |
| 2026-10-10 | D3 | Clarify the author's intended minimal scope: parameterize only geometric sizes/proportions within a simple Flatland outline. Retain abstract sensing, movement, capture, and energy; defer anatomy, locomotor mechanisms, environmental media, and lighting. Remove anatomical reconstruction and a general species-parameterization framework as entry requirements. Preserve the nominal 0.05 ratio and scoped behavioral comparison. Documentation clarification only; no implementation or runs performed. |

D0 remains available in [its original commit](https://github.com/patriciomvera/seed-world-model/blob/c7dcc25eb8da0922eb7464809aae3a4adc172674/docs/v0_4/README.md).
D1–D3 revise the design before the planned v0.4 implementation and runs.
They do not change v0.3 evidence or declare the proposed settings experimentally
validated.

## 11. Implementation deviation and correction — 2026-10-11

The first EXP-001 commits (`f8f7048`, `0485929`) branched before five governing
planning commits and incorrectly replaced this canonical record with a summary.
The original pilot used a simplified controller, global-pose anchor updates,
monocular center-origin rays, inconsistent disc/contact geometry, and altered
energy/world rules. Its archived results describe that simplified implementation
only; they do not validate the inherited EXP-005 organism or D3 design.

Main now merges the five canonical planning commits and preserves both pilot
commits. The D3 text above is restored from `9e2aa637b99ef36db4c4de56aef230d1ef85f270`.
Correction uses a version-owned historical source port, explicit embodiment and
synchronous shared-world adaptations, executable boundary tests, and a fresh
eight-bundle pilot. Original evidence remains separate and unchanged.

The corrected execution snapshot is `db46a6bf96c5d7dcd8a5d443090247a11b0cbd37`.
On 2026-10-11 the fresh cohort completed 8/8 bundles, 32/32 worlds and 48/48
lives at a 1,024-transition horizon after 94 engineering checks passed.
[Results, provenance and limitations](../../v0_4/experiments/exp_001_shared_world_pilot/corrected/RESULTS.md)
record short joint-alive coverage and exhaustion without changing resources.
This is exploratory implementation evidence, not a formal D3 hypothesis verdict.

## 12. First exploratory joint-movement finding — 2026-10-11

[V04-OBS-001 — joint movement without coordination rules](V04_OBS_001_JOINT_MOVEMENT.md)
records the author's qualitative observation that paired trajectories can look
like accompaniment or stalking without an explicit coordination rule in the
individual controller. It links the corrected pilot evidence and opens questions
about common environmental causes, interaction, temporal structure, recognition
and larger groups.

This interpretation was recorded after inspection. It is a candidate emergent
collective pattern, not a formal coordination result or a revision of the original
reserve/spacing comparison. The note changes documentation only; the sealed
execution, results and D3 design remain intact.

## 13. Formal reserve evaluation and exploratory movement — 2026-10-12

Following the corrected pilot and V04-OBS-001, the author authorized the
[formal handoff](FORMAL_EVALUATION_CODEX_HANDOFF.md). The
[prospective EXP-002 protocol](../../v0_4/experiments/exp_002_shared_world_evaluation/PROTOCOL.md)
fixes 44 fresh bundles, unchanged resources and a 1,024-transition horizon,
primary paired reserve uncertainty, a fixed early 128-transition spatial window,
the retained D3 joint-alive summary, and exploratory observer-only movement
definitions. These choices follow pilot inspection and precede new evaluation.
This amendment neither changes historical evidence nor closes v0.4.

The declared cohort subsequently completed 44/44 bundles, 176/176 worlds and
264/264 lives from execution snapshot `4ff1e18ae7d91733f6d21a4ffab7a37808973bd0`.
[Completed results](../../v0_4/experiments/exp_002_shared_world_evaluation/RESULTS.md)
report the unfavorable primary reserve contrast, achieved uncertainty wider
than planned, unresolved spacing contrasts and exploratory movement limitations.
The fixed cohort was not extended; historical pilot records remain intact.

## 14. Second exploratory finding: differential survival — 2026-10-12

[V04-OBS-002 — same programming, different survivors](V04_OBS_002_DIFFERENTIAL_SURVIVAL.md)
records a second observation originating in the author's trajectory inspection,
followed by analysis of individual EXP-002 capture histories. Organisms with the
same controller develop unequal feeding and survival outcomes without assigned
winners or a dominance rule. Randomized starting conditions and different
encounter histories are part of this result.

In condition C, 26 of 44 pairs have exactly one survivor and 18 have none.
During coexistence, the eventual survivor captures more than its companion in
23 of those 26 pairs. Feeding persists after the companion exhausts; the note
reports exposure-adjusted rates, explicitly post-hoc event-centered windows,
and examples showing why capture timing and absorbed energy matter as well as
capture counts.

This individual differentiation complements the apparent joint-movement
observation in V04-OBS-001. The capture analysis is descriptive and conditions
on eventual survival; it does not establish a stable ability trait or isolate
a causal mechanism. It leaves the formal reserve comparison and sealed
experimental records unchanged.

## 15. Next comparison: food value and two additional obstacles — 2026-10-12

**Status: agreed design direction, not a frozen protocol or an executed
experiment.** This addition follows inspection of EXP-002, both observational
notes and the exploratory feeding graphs. It records the author's decision to
keep the fundamental organism unchanged while varying food energy, followed by
the request to add two obstacles to observe responses to food and non-food
objects.

### Fixed organism and food-value comparison

Retain the current two-organism controller, perception, instinct, associative
memory, orientation, recovery, food-place anchor and action arbitration.
Keep the current moving-prey profile, body geometry, metabolism, initial reserve,
reserve cap, eight-transition replenishment delay and 1,024-transition horizon.
Three organisms remain a later extension requiring a generalization of physical
contact resolution.

Use the food-value assignments from the historical
[v0.3 EXP-004](../../v0_3/experiments/exp_004_s0_food_value_response/PROTOCOL.md),
applied to the two moving resource identities:

| Food condition | Resource 0 yield | Resource 1 yield |
|---|---:|---:|
| Uniform | 0.25 | 0.25 |
| Resource 0 high | 0.4375 | 0.0625 |
| Resource 1 high | 0.0625 | 0.4375 |

The swap is between matched worlds, not a mid-life reversal. Match initial
poses, prey phases and declared RNG initialization within a case, with separate
newborn states and generators for each cell. The nominal yield sum stays at
0.5; realized availability and absorbed energy can still differ through
captures, replenishment and reserve capping. Resource IDs and yields remain
simulator/observer information, never controller inputs.

### Additional obstacle condition

Compare the inherited world (which already contains the inert triangle) with
the same world plus **two stationary, inert, solid obstacles**. Keep the original
triangle in both variants. The additional obstacles participate in ordinary
visual occlusion and physical collision, provide no energy, cannot be consumed,
and do not disappear or replenish. They are world geometry, not zero-yield prey.

Use two identical compact obstacles as the initial design proposal. Before
execution, specify their polygon, dimensions, positions and orientation in the
configuration. Check sensory representation, valid initial body poses, clearance
from prey orbits, and accessible routes. Select geometry through these engineering
checks, not by searching for avoidance, pursuit or a preferred survival result.
The geometry must be consistent between sensing, contact and playback.

Cross the three food assignments with B/C visibility and the two obstacle
variants: 12 shared worlds and 24 organism lives per independent case bundle.
This preserves a contemporary uniform-food reference and permits an
added-obstacle comparison at each food assignment and visibility setting.
B still has body contact and shared depletion; C adds the companion's ordinary
visual contribution. All environmental obstacles remain visible in both.
New cases are required; historical cases remain reference evidence.

### What to observe

Retain individual and pair restricted reserve, survival, captures by resource,
offered and absorbed energy, and synchronized trajectories. For the obstacle
question, add passive observer diagnostics for actual visual exposure, approach
geometry, issued action versus realized movement, blocking/contact and repeated
returns. Attribute events to specific objects only when the observer geometry
supports that attribution; a global approach mode alone does not identify the
object being approached. State event thresholds and exposure denominators before
collection, including how ambiguous multi-object scenes are handled.

Obstacle identities, positions and diagnostic labels must never enter the
controller. Observer instrumentation must preserve actions, RNG consumption and
world evolution; verify this with a matched instrumentation-on/off check.
Verify the uniform, no-additional-obstacle path against the existing EXP-002
runtime on declared engineering cases before collecting new evidence.

Different reactions to stationary obstacles and moving prey would establish a
behavioral difference under those stimuli. This comparison also changes motion,
geometry, occlusion and contact opportunities; it does not isolate learned
edibility recognition. A later discrimination assay would need matched
appearance/motion and a learning control, as described in section 2.2. Approaching
an obstacle or returning after unrewarded contact is also an informative outcome.

The exact obstacle geometry, primary contrast, sample size and stopping rule,
analysis settings and trajectory selection remain to be specified in the new
prospective execution record. This planning amendment changes no runtime or
sealed records and starts no simulations.

### Execution handoff — 2026-10-12

The author requested the Codex implementation handoff after agreeing on the
unchanged organism and two additional obstacles. The
[EXP-003 task](FOOD_VALUE_OBSTACLES_CODEX_HANDOFF.md) now specifies the obstacle
geometry, a fixed exploratory cohort of 64 fresh bundles (768 worlds, 1,536
lives), a principal reserve contrast, observer diagnostics, engineering checks
and deliverables. These are prospective task decisions, not results or an
inherited precision guarantee. The task includes implementation, a committed
execution snapshot, collection, analysis, playback and a normal push to main.
No EXP-003 implementation or simulation was performed when writing this handoff.

### EXP-003 prospective execution record — 2026-10-12

The [implementation protocol](../../v0_4/experiments/exp_003_food_value_obstacles/PROTOCOL.md)
fixes the handoff's 64 fresh bundles, exact yield/obstacle factors, principal
paired reserve contrast, passive observer definitions, stopping rule and
D-ranked trajectory selection before evaluation execution. The organism and
all preceding sealed evidence remain unchanged. Nearby blocked motion is not
attributed to an obstacle without verified collision replay; that attribution
is explicitly unavailable in this comparison.

### EXP-003 completed comparison — 2026-10-12

The [completed results](../../v0_4/experiments/exp_003_food_value_obstacles/RESULTS.md)
record 64/64 fresh bundles, 768/768 worlds and 1,536/1,536 lives, collected
after execution snapshot `2bb250d8a97f3c1088bff176d30c3f6aa2ce691d`.
The principal heterogeneous-minus-uniform reserve estimate is -.054701,
with nominal whole-bundle bootstrap 95% interval [-.071759,-.038298].
Individual outcomes, contextual contrasts, feeding histories, coverage and
synchronized playback are retained. The organism, corrected pilot configuration
and prior records are unchanged. Object contribution and approach geometry do
not demonstrate learned food recognition; nearby blocked motion is not verified
obstacle contact. This comparison does not close v0.4.

## 16. Feeding discrimination and development scope — 2026-10-17

Following inspection of recurrent approaches to the additional obstacles, the
author requested a [record of the feeding limitation and deferred questions](FEEDING_DISCRIMINATION_SCOPE.md).
The note separates the qualitative observation from architectural constraints
and possible mechanisms. Geometric perception, short-lived associations, and
limited authority to reject approach candidates are relevant considerations;
their contribution to individual returns remains unresolved.

The agreed priority is a functional minimal laboratory that can be released
and iterated. Food acquisition and disengagement from unproductive interactions
are a practical direction for a future improvement, not a retroactive endpoint.
Full sensory discrimination, taste/odor/texture integration, detailed ingestion
mechanics, and specialized tasks such as opening shells are optional future work.
Investigating every alternative is not a prerequisite for advancing the phase.

No new mechanism or experiment is selected by this addition. EXP-003 analysis
remains open; the organism and sealed evidence are unchanged, and v0.4 is not
closed.

## 17. Next bounded experiment: environmental contact cost — 2026-10-17

After the scope discussion above, the author selected local energetic
consequences as the next minimal extension and requested the
[EXP-004 Codex handoff](CONTACT_COST_CODEX_HANDOFF.md). The environment owns the
contact property; the organism experiences its effect through existing reserve
and consequence updates, without object labels or a new sensory channel.

The task uses two mutually visible organisms, uniform moving food and the
EXP-003 two-octagon geometry. It compares zero cost with a fixed 1/64 reserve
cost per solver-detected contact episode, with release hysteresis to prevent
repeated charges during sustained blocking. The cohort is 32 fresh matched
bundles, 64 worlds and 128 lives at horizon 1,024. These are practical
exploratory choices, not an effect-optimized or precision-derived design.

The organism and its decision authority remain unchanged. An experiment-local
environment adapter must preserve zero-cost behavior and separate metabolism
from contact costs in the energy ledger. Restricted reserve measures the total
environmental effect; contact persistence, feeding and synchronized playback
provide descriptive behavioral evidence. This does not isolate learning or
guarantee disengagement.

The handoff authorizes implementation, a committed prospective execution snapshot,
the fixed comparison, analysis, animation and a normal push to main. It does not
authorize a parameter sweep or automatic controller modification. Historical
records remain intact; this planning addition runs no simulation and closes
neither EXP-003 analysis nor v0.4.

### EXP-004 prospective implementation — 2026-10-17

The [execution protocol](../../v0_4/experiments/exp_004_contact_cost/PROTOCOL.md)
fixes the two contact-cost arms, 32 fresh matched bundles, actual polygon-solver
episode definition, .10 L release hysteresis, separated energy accounting,
whole-bundle reserve interval, exposure-aware descriptive contact/feeding rates
and D-ranked playback selection before evaluation. An experiment-local adapter
retains the actual organism and inherited transition order; the zero-cost path
must pass exact trace/state/RNG checks. No controller change or sweep is included.

### EXP-004 completed comparison — 2026-10-17

The [completed results](../../v0_4/experiments/exp_004_contact_cost/RESULTS.md)
retain 32/32 bundles, 64/64 worlds and 128/128 lives at horizon 1,024 from snapshot
`ecd58a6df5cd2a3d992ce2a48eca20d2c6bb3e5b`. The principal K1-minus-K0 reserve
estimate is -.048185885, nominal paired-bundle 95% interval
[-.090309046,-.009852113]. K0 has one horizon survivor and K1 none. Fewer K1
captures and contact episodes do not alone demonstrate avoidance or learning;
active exposure and death/release/censoring remain explicit in the report.

A terminal-tail numeric-type validation defect in the first one-world attempt
was repaired and disclosed before the completed cohort. Its original record,
seal and identity are preserved separately, not relabeled or pooled. The actual
organism, previous experiment records and experimental settings remain unchanged.
The 137-test pre-execution full suite and 22-test post-repair focused suite passed.
The report includes individual histories, energy accounting, synchronized playback
and remaining decision-authority/embodiment limits. No sweep or controller variant
was added; neither EXP-003 analysis nor v0.4 is closed.

## 18. Unexpected observation: persistent mutual blocking — 2026-10-17

Patricio Vera identified an apparent attack while watching case 001 of EXP-004.
[V04-OBS-003](V04_OBS_003_PAIR_BLOCKING.md) verifies the underlying pattern from
the existing checkpoints: in K1, both organisms experience pair-blocking events
on 163 of their 188 active transitions, remain exactly stationary in translation
from 34 through 181, capture no food and exhaust at 188. Rotation remains
possible on some transitions. During that 148-transition stationary interval,
the recorded visual exposure to the other body is present for organism 2 and
absent for organism 1, while the physical interaction constrains both.

The operational finding is persistent mutual blocking with asymmetric visual
exposure, without an added aggression rule. The conservative simultaneous
collision resolver contributes to this impasse. Pair contact has no energetic
charge; earlier octagon debits and continued metabolism explain the exhausted
reserves exactly. The matched K0 case has only nine pair-blocked transitions
per organism, and organism 2 obtains 20 captures and survives the horizon.

This selected-case, post-hoc observation is linked from a dated unexpected-results
addendum to the [EXP-004 report](../../v0_4/experiments/exp_004_contact_cost/RESULTS.md).
Its extraction script checks source hashes, feeding and energy accounting without
resimulation. The completed comparison, original report text, sealed evidence
and organism remain intact. The finding records a concrete limitation and a
future disengagement question; it does not trigger a new experiment or close v0.4.

## 19. Next bounded experiment: color association with contact cost — 2026-10-17

The author selected a visual color cue while retaining EXP-004's K1 obstacle
cost. The [EXP-005 Codex handoff](COLOR_ASSOCIATION_CODEX_HANDOFF.md) specifies
the prospective implementation, fixed comparison, analysis and animation.
The environment owns numeric surface appearance; the organism receives only
locally visible chromatic measurements and acquires their value through the
existing net-energy consequence update.

Unlike EXP-004, this explicitly extends the visual representation and memory
key. It does not install a green-food/red-danger rule. Food and inert polygon
hues are reversed in half of the fresh bundles, while body and wall reflectance
remain neutral. All arms retain the same geometry, moving prey, resources and
1/64 added-octagon cost with the existing episode/release semantics.

The comparison uses 32 fresh bundles, 96 worlds and 192 lives at horizon 1,024:
color masked with associative learning, color available with associative
learning, and color available with associative learning disabled. The principal
contrast isolates color availability within the enabled selector; the disabled
control supports interpretation of acquired associations. Initial states and
mappings are matched across arms. These are fixed exploratory choices.

Color is a deliberately predictive sensory cue whose meaning is not supplied
to the controller. Detectability, acquired values, changed choices and effective
disengagement must be reported separately. Historical memory capacity, credit
and retention, instinct, motor repertoire and decision authority remain fixed;
no new veto or recovery rule is bundled into this comparison. The current
inability to reject all approach candidates remains an explicit limitation.
Pair-blocking diagnostics from OBS-003 are included alongside obstacle episodes.

The handoff directs implementation, prospective freezing, the bounded run,
auditable analysis and synchronized playback, followed by a normal push to main.
This planning addition performs no implementation or simulation and changes no
sealed evidence. Transparency, individual recognition, recovery repair and
resource tuning remain separate future questions; v0.4 is not closed.

### EXP-005 prospective implementation — 2026-10-17

The [execution protocol](../../v0_4/experiments/exp_005_color_association/PROTOCOL.md)
fixes 32 fresh counterbalanced bundles, G+/C+/C0, unchanged contact-cost world,
first-surface color provenance, the versioned seven-field local key, stratified
reserve uncertainty, acquisition/retrieval/action diagnostics and synchronized
representative selection before evaluation. This explicitly changes sensory and
associative representation, not instinct, consequence rules or decision authority.
Engineering checks require masked-color and disabled-learning parity; historical
records remain intact. No outcome-driven extension or blocking repair is included.

### EXP-005 completed comparison — 2026-10-17

The [completed results](../../v0_4/experiments/exp_005_color_association/RESULTS.md)
retain 32/32 fresh counterbalanced bundles, 96/96 worlds and 192/192 lives,
from execution snapshot `70aaabc47d3f7e21229765fd9da18f46941effab`.
Principal C+−G+ restricted reserve is -.004009902, nominal stratified 95%
interval [-.036141424,+.025667731]: a functional color benefit is unresolved,
not established equivalent. Supporting C+−C0 is -.088896990
[-.136041573,-.043109034]; this includes geometric associative learning, not
only color. Mapping-stratum results and every individual outcome remain visible.

G+/C+/C0 have zero/zero/seven horizon survivors among 64 lives per arm, with
140/139/322 captures. All 192 actually survive the early 128-transition window;
later exhaustion is retained with zero reserve tails. The comparison separates
detectable cue, acquired values/retrieval, changed proposals/issued commands,
realized movement and functional acquisition rather than calling fewer contacts
learned avoidance. The existing decision-authority and pair-blocking limits remain.

Historical files and unrelated local changes are preserved. The applicable
152-test full suite and 14-test final focused run passed; engineering checks
prove G+ inheritance and disabled chromatic-ablation parity. The extension changes
only the declared sensory/key representation, with net-energy learning and all
other mechanisms retained. The fixed cohort was not extended or tuned; no
automatic controller variant is run, and v0.4 remains open.

The completed records contain actual acquired conditional values and retrieval:
C+ has 7,606 retrieved candidates, 2,672 changed rankings and 2,015 changed issued
commands, with 74 changed proposals overridden. Larger/smaller food-bin fractions
among changed commands occur 464/493 times, not a consistently favorable pattern.
Positive inert-cue credit and the inability to veto a sole negative candidate
remain documented counterexamples to equating acquisition with food recognition.
OBS-003 pair-blocking diagnostics remain present in all arms. Full cohort energy
ledgers close exactly; synchronized three-arm playback and positive/negative
timelines passed browser QA for the declared representatives and both mappings.

## 20. Learning authority and larval conditioning — 2026-10-19

The [learning-authority and zebrafish literature note](LEARNING_AUTHORITY_AND_ZEBRAFISH_NOTE.md)
records the author's requirement that favorable experience strengthen useful
behavior while sufficiently supported unfavorable experience can inhibit an
approach and permit another action. Missing usable experience retains instinct
as the baseline. Negative net reserve alone does not identify an inedible object.

The current EXP-005 selector ranks approaches without an all-candidate veto.
The note separates this authority restriction from credit assignment and physical
blocking, and points to the existing v0.3 action-learning work for review before
a new implementation. Primary larval studies cover appetitive visual association,
aversive learning and experience-dependent hunting, including replication limits.

The next direction is a bounded functional check that preserves feeding while
testing meaningful behavioral change. This addition fixes no algorithm or
execution protocol, changes no runtime or sealed record, and does not close v0.4.

## 21. Preregistering feeding closure before migration — 2026-10-18 (America/Santiago)

The author requires functional feeding to be addressed within v0.4 before
feeding-dependent migration begins. The
[feeding and conditioning design registration](FEEDING_CONDITIONING_PREREGISTRATION.md)
records bidirectional learning, autonomous feeding and valid evidence as joint
requirements. A reduction in contacts due to inactivity or exhaustion cannot
satisfy them. Solitary success does not resolve the separate shared-world
blocking limitation.

This is a prospective design registration, not a frozen executable protocol.
Its finite pre-execution checklist requires exact intervention/control behavior,
assay, sample size, fresh seeds, metric algorithms, numerical acceptance criteria
and analysis/provenance before any evaluation. Null or inconclusive findings
leave the migration gate closed; criteria cannot be softened after inspection.

The first bounded test separates individual feeding from competition and pair
blocking. Biological conditioning studies provide a behavioral comparison, not
biological equivalence or a conversion from transitions to time or distance.
This addition changes no runtime, historical result or seal and starts no run.

## 22. Stochasticity and experience reading reference — 2026-11-06

The [Noble reading note](STOCHASTICITY_AND_EXPERIENCE_READING_NOTE.md) adds the
2018 paper *Harnessing stochasticity: How do organisms make choices?*, together
with a related 2025 essay and an IAI talk, for subsequent in-depth reading.
It connects variation, consequences and acquired action preferences to the
existing learning-authority question.

The note distinguishes this conceptual connection from biological validation and
from the stronger claims about physical substrate and consciousness. It selects
no new mechanism and leaves the prospective feeding requirements, runtime and
sealed evidence unchanged.

## 23. EXP-006 solitary feeding and conditioning - 2026-11-08

The [executable protocol](../../v0_4/experiments/exp_006_feeding_conditioning/PROTOCOL.md)
was committed at 2f4631c4e272e838bd6068b9b3c76355548b4479 and sealed before
local collection. All 32 fixed bundles, 96 arm records and 96 solitary
1,024-transition lives are retained, alongside favorable/unfavorable assays.

The [results and playback](../../v0_4/experiments/exp_006_feeding_conditioning/RESULTS.md)
separate mechanical validation from a [prospective integrity failure](../../v0_4/experiments/exp_006_feeding_conditioning/PROVENANCE_AUDIT.md):
engineering probes for case IDs 000/001 used evaluation probe RNG streams.
Autonomous life streams remain disjoint, but conditioning is exploratory.
No seeds were replaced, cases excluded, parameters tuned, cohort extended or
old seal rewritten after discovery. Feeding remains open and migration blocked.

Candidate reserve improves versus inherited reference (+.208766, nominal 95%
interval [+.125450,+.294364]), but its gain over the matched disabled control
is unresolved (+.037848, [-.055877,+.130810]). Only 4/32 survive and 4/32 feed
late, below both 16/32 floors. Live browser QA was unavailable; isolated playback
code/canvas checks and recorded-frame inspection are separately disclosed.

## 24. Closure candidate under review — 2026-11-21

The [closure candidate](V0_4_CLOSURE_CANDIDATE.md) indexes the completed
comparisons and their limits. EXP-006B was rejected and the original Part A
recovery remains the reference. EXP-007 and EXP-007B completed their fixed
collections. See the [local review](review_2026_11_21/REVIEW.md) for retained
artifact and playback verification. Functional feeding remains unresolved and
feeding-dependent migration remains blocked.

## 25. Author closes v0.4 and selects v0.5 — 2026-11-21

After acceptance of the reviewed package and clarification of the feeding terminology, Patricio Vera closes the development stage. The [canonical closure](V0_4_CLOSURE.md) leads with the demonstrated influence of acquired experience on realized action and observed autonomous hunting. The unmet combined feeding criterion, exploratory conditioning evidence and feeding-dependent migration restriction retain their specific scope; they do not mean that experience-based action or feeding has yet to be implemented.

The [v0.5 direction](../v0_5/README.md) selects counterfactual capacity, learned value of future options and recognition-related behavior among several organisms. Capabilities are to be examined separately before integration and population-level interpretation. Scientific records and the website draft are preserved.
