# Seed Model: project evolution and research horizon

**Dated addition: 2026-10-10, after the v0.3 development-stage closure.**

This note connects the original roadmap to the implemented versions and records
the current direction toward Seed 1.0. It is a retrospective interpretation and
a prospective research horizon, not a preregistration, new experimental result,
or amendment to frozen hypotheses and endpoints.

The [original roadmap](../README.md#roadmap-horizon-not-promises) remains intact.
Its version labels describe the horizon at the time of writing. They should not
be read as a checklist of capabilities delivered by the versions bearing those
numbers. Later decisions changed the development sequence.

## Original horizon and actual development

| Original roadmap entry | Development through the v0.3 closure | Question still open |
|---|---|---|
| **v0.1: ego-motion prediction** on a distance-only substrate | Action-conditioned next-observation prediction generalized to held-out static layouts. The registered geometric ordering was partially supported; predictive difficulty and the utility of action information were distinct findings. | This static-world result does not establish discrimination between self-caused and independently caused change. |
| **v0.2: lexical-tier transfer** using tiered visual content | Development instead expanded the binocular body, learned prediction and online adaptation, exploratory autonomous world change, energy/hunger, memory probes, and an innate-foraging baseline. | The originally proposed lexical-tier transfer test was not established by these results and remains a research question. |
| **v0.3: world dynamics**, with residuals after ego-motion prediction as candidates for non-self change | The version evaluated static food and independently moving edible prey, bounded associations, ideal self-orientation, recovery, an acquired food-place anchor with installed return, and later visual-motion guidance and relative-action learning variants. | Moving prey are implemented; learned self/world individuation through prediction residuals is not demonstrated. Learned food/non-food discrimination also remains open. |
| **v0.4: a second, reactive agent** | This remains an original research horizon. No second-agent result is established by the v0.3 closure. | What distinguishes another agent's contingent behavior from other external dynamics, and what additional mechanisms are needed to respond to it? |
| **Beyond: shared reference and consensus** | Lexical Consensus remains the predecessor and part of the intellectual lineage. Seed has not demonstrated social reference formation. | Whether organisms with distinct perceptual geometries can stabilize shared references, and what limits that process. |

Evidence and scope are recorded in the [v0.1 closing account](V0_1_CLOSING.md),
the [v0.2 development and closure record](../v0_2/README.md), and the
[v0.3 canonical closure](v0_3/V0_3_CLOSURE.md). Their original qualifications
remain authoritative. Energy-bounded lives and starvation were already present
in v0.2; mortality is not being relabeled as a v0.3 invention.

The historical roadmap's phrase "non-physical" for a second agent is preserved
as written, but is not the interpretation adopted here. Another agent remains
physical. The proposed distinction is behavior contingent on its own state,
history, and interaction with the first agent. An unexplained residual alone
would not establish another agent's presence or intentions.

## Two connected research tracks

The original question remains: what can an organism distinguish and anticipate
from its own limited access to the world?

**Prediction and individuation** investigate which perceptual consequences are
explained by the organism's actions and what remains unexplained. Prediction
error needs an interpretation; error alone does not label its cause.

**Behavior and persistence** investigate how a body, local perception, internal
needs, installed dispositions, orientation, and acquired experience support
continued interaction with an environment.

The work through v0.3 developed the second track substantially. It does not mean
every mechanism from every previous version is now connected in one organism.
In particular, the EXP-005 reference organism uses ray-based perception and
ideal bodily motion integration; it does not integrate the inherited learned
latent predictor and encoder. Later v0.3 visual tracking and one-step motion
extrapolation are separate installed mechanisms, not evidence that this
integration or learned causal separation has been achieved.

The [package boundaries](../v0_3/seed_model/README.md) and
[architecture synthesis](v0_3/ARCHITECTURE_AND_OBSERVED_BEHAVIOR.md) document
these components. The synthesis retains its dated evidence snapshot; the
canonical closure supplies the final findings.

## What v0.3 contributes to this direction

The tested spatial package combines an experience-acquired destination with
installed return behavior. Its outcome advantage supports that combination in
the evaluated conditions; it does not demonstrate a learned return policy or
separate the contribution of storage from steering.

The tested visual guidance reduced reserve in the declared EXP-006 secondary
comparison. Adaptive relative-action values did not show the intended reserve
advantage over frozen values. EXP-007's delayed-return package also did not show
its intended advantage, and remains supplementary with its recorded provenance
limits. These findings constrain the tested mechanisms, not learning in general.

This makes installed rules, acquired state, and measured effects separately
inspectable. It provides a foundation for asking which combinations are
sufficient for a behavior under a specified body and environment. It does not
establish an absolute minimum architecture or a biological explanation.

## Seed 1.0: a configurable research instrument

The intended destination is a public tool that other researchers can configure
for their own questions. Its value would include showing what a particular
organism can perceive, retain, and do, and how changing those components changes
its behavior.

This is a development direction, not a claim that all of these interfaces or
capabilities exist today:

- **Configurable bodies and worlds:** morphology, sensory geometry, movement,
  energy dynamics, resource distributions, and environmental dynamics.
- **Interchangeable mechanisms:** instinct, orientation, memory, prediction,
  and motor control with explicit inputs, outputs, state ownership, and
  compatibility rules. Parameter changes and replacement algorithms are
  different forms of configuration.
- **Explicit organism access:** environmental configuration defines the simulated
  world; the organism receives only the signals permitted by its sensors and
  internal state. Observer records remain distinct from organism inputs.
- **Inspectable evidence:** reproducible configurations, declared comparisons,
  trajectories, outcome measures, and a visible distinction between installed
  behavior and information acquired during a life.

"First-person cartography" names this research perspective: describing the
world accessible through a particular body and its interactions. It does not
imply that the organism receives the simulator's global map or already has a
learned internal map.

Larval zebrafish remain a biological reference and a guide for selecting
questions, as recorded in the [biological benchmark direction](v0_3/BIOLOGICAL_BENCHMARK_DIRECTION.md).
An operational biological comparison still requires compatible event
definitions, conditions, and measures. The reference guides development without
making present simulations biologically validated replicas.

A practical aspiration for 1.0 is that another researcher can bring a question,
choose a configuration, run a comparison, and inspect the evidence without
depending on the author's continual intervention. The tool may support several
organism profiles and uses; useful behavior under one profile is not presumed
to generalize to all others.

## Historical continuity

Original roadmaps, contracts, protocols, and results remain at their existing
paths. This dated addition explains the changed sequence without rewriting the
intentions that preceded it. Historical "next version" statements are read in
their original context, alongside subsequent version records.

The original questions about individuation, lexical transfer, and shared
reference remain visible. Their timing is open. v0.3 remains closed, and this
note neither starts v0.4 nor commits its next experiment. Future scope decisions
can be recorded in further dated additions.

## 2026-10-10 — v0.4 planning opened after this retrospective

The [first v0.4 draft](v0_4/README.md) now selects shared-world effects and the
additional contribution of mutual visibility as the initial question. It uses
two independent instances of the EXP-005 reference organism, with a matched
solitary condition and a paired condition without mutual visibility.
The earlier account above remains a record of the project at closure.

The draft records provisional success criteria and a dated amendment process.
It does not require beneficial group behavior, a learned social policy, or
integration of the inherited latent predictor. Reciprocal-partner discrimination
remains a possible extension. No v0.4 implementation or experiment is introduced
by this planning addition.

## 2026-10-12 — Migration, configurable environments, and the Seed 1.0 laboratory

This addition records the direction clarified after the
[corrected shared-world pilot](../v0_4/experiments/exp_001_shared_world_pilot/corrected/RESULTS.md)
and the [first joint-movement observation](v0_4/V04_OBS_001_JOINT_MOVEMENT.md).
It proposes a closing research horizon for v0.4 and a product direction for
Seed 1.0. The mechanisms and extension interfaces below remain development
objectives.

The inspected trajectories suggest a useful question: how much apparent group
organization can arise from individual rules, shared conditions, and physical
interaction? The pattern is observable; its mechanism and any functional benefit
remain to be established. Absence of a coordination-specific rule does not imply
absence of coupling between organisms.

This observation broadens our questions without changing the experiment to fit
the finding. The [canonical v0.4 design](v0_4/README.md), reference resources,
restricted-reserve primary outcome at the 1,024-transition horizon, and sealed
pilot records retain their scope. Any early spatial window or formal evaluation
plan must be declared prospectively. Migration belongs to a subsequent, explicit
experimental profile.

### Migration as a proposed closing study

A candidate goal for the last studies of this phase is sustained travel toward
a distant area. This would extend two existing components: **instinct**, to
provide a disposition to depart and persist, and **orientation**, to support
travel using a declared reference. Their interaction with feeding, energy,
recovery, and memory would be part of the question.

The proposed progression is:

1. Establish individual travel under a specified departure cue, directional or
   destination signal, and arrival criterion.
2. Introduce multiple organisms with the same individual migration mechanism
   and inspect whether their trajectories acquire persistent relative patterns.
3. Vary environmental dynamics and body-mediated interactions to test how they
   change travel, energetic cost, survival, and group geometry.

These are comparisons to specify, not an already fixed protocol. Destination
access must be explicit: a local gradient, an installed directional reference,
and an acquired place are different mechanisms. Existing bodily motion
integration does not by itself supply knowledge of a distant destination.
Likewise, a heading installed in every organism is a shared input; emergent
alignment would require evidence beyond that instruction.

Arrival, failed journeys, energy expenditure, and the persistence of relative
positions can all be informative. A formation, efficiency advantage, or
biological resemblance is not required for the study to yield a useful result.

### The environment as a separately configurable component

World parameters already exist. The proposed step is to make environmental
state and dynamics a separately specified, replaceable component, with clear
interfaces to organisms. Candidate properties include currents, directional
resistance, resource distributions, and spatial or temporal variation.

The environment determines what exists and how it changes; an organism receives
only the consequences available through its body, sensors, and internal state.
A researcher may inspect a global field without giving that field or its map
to the organism.

Uniform resistance alone does not create a relative-position advantage between
organisms. A study of formations that reduce travel cost would need an explicit
interaction, such as a simplified wake or shelter effect, together with a
mechanism through which individuals can sense or respond to its consequences.
An energy cost is not automatically a learning rule. These mechanisms should
be declared and compared with appropriate interaction-off conditions, rather
than assigning a reward to a desired group shape.

The initial implementation could use a small, inspectable approximation without
simulating detailed anatomy or fluid dynamics. Its assumptions and limits would
be part of the experiment. The question is which declared interactions are
sufficient to produce a pattern, not whether adding resistance guarantees a
V-shaped formation.

### A modular laboratory for Seed 1.0

The product direction can be stated as **a configurable minimal laboratory for
exploring organisms and their environments**. The project's own findings would
provide documented examples; users could bring additional questions, modules,
and experiments.

Three responsibilities should remain distinguishable:

| Component | Responsibility |
|---|---|
| **Organism** | Body, sensors, instinct, orientation, memory, optional prediction mechanisms, and motor control; explicit boundaries between installed rules and acquired state. |
| **Environment** | Geometry, resources, fields, external dynamics, and physical interactions, including effects organisms have on the medium. |
| **Experiment** | Population, initial conditions, seeds, interventions, horizon, measurements, analysis, and replay. |

Their integration needs a small, documented common contract: inputs and outputs,
state ownership, update order, units, random streams, and compatibility rules.
This would allow a user to replace a sensor or introduce a current model without
rewriting unrelated components. Stable interfaces should grow from tested use
cases; a broad extension framework is not a prerequisite for completing the
current experiments.

Computational affordability is a design objective to measure, alongside runtime,
memory use, and population scale. Selective detail could make different worlds
practical to explore. A river-like current and migration study, for example,
could ask useful questions without a muscle-by-muscle model. Other settings,
including transport through a vessel, would require suitable entities and
environmental assumptions; they are possible future applications, not validated
capabilities of the present organism.

### User contributions and shared experiments

The intended community workflow is to configure, run, inspect, extend, and share.
A contributed module should document its interface, dependencies, version,
assumptions, and compatibility checks. A shared experiment should identify its
module versions, configuration, seeds, protocol, measurements, results, and
reproduction instructions. Recordings should distinguish observer information
from organism inputs and make installed behavior inspectable.

This would let others reproduce an existing study, change one component, and
share a comparable result. Modules and experiment packages could become reusable
community contributions; no distribution platform or plugin system is claimed
to exist yet.

A practical Seed 1.0 milestone is that someone outside the project can complete
that workflow through documented interfaces without continual intervention from
the author. The laboratory retains its lineage from Lexical Consensus and the
questions about limited perception, individuation, and shared reference, while
opening the architecture to uses beyond the original experiments.

## 2026-10-12 — Same programming, different survivors

On the day following the [first joint-movement observation](v0_4/V04_OBS_001_JOINT_MOVEMENT.md),
Patricio Vera identified a second pattern while inspecting EXP-002 trajectories:
apparently similar movement can conceal unequal feeding and survival within a
pair. [V04-OBS-002](v0_4/V04_OBS_002_DIFFERENTIAL_SURVIVAL.md) records the
observation, its numerical support, and the post-inspection analysis procedure.
The note includes the synchronized trajectory viewer and a reproducible capture
figure, keeping the visual origin of the question beside its quantitative record.

The same individual controller produces different realized outcomes without
assigning a winner, loser, or social rank. In the visible-body condition C,
26 pairs finish with one survivor and 18 with neither. In 23 of the 26 pairs
with one survivor, that organism already captured more than its companion
during coexistence. Subsequent feeding often persists, and capture timing and
energy absorption explain why a larger capture total alone does not guarantee
survival.

Random initial advantages and distinct encounter histories are legitimate
components of the experiment. The emergent interpretation concerns the
unassigned differentiation between individuals under shared rules. Terms such
as "winner" or "fitter" describe success in that run; the analysis does not
demonstrate an intrinsic ability, dominance hierarchy, or evolutionary change.

The two observations now connect complementary scales: apparent group patterns
seen from outside and unequal outcomes revealed by individual records.
For the Seed 1.0 laboratory, this demonstrates the value of inspectable
trajectories, event histories, and energy accounting: observation can open new
questions that remain traceable to the experiment that produced them.

This addition documents the finding after inspection. It does not change the
formal evaluation, resource settings, sealed records, or the proposed migration
and configurable-environment direction, and it does not close v0.4.

## 2026-10-17 — Feeding complexity and a functional development boundary

Inspection of EXP-003 brought the food/non-food discrimination question back
into focus: recurrent approaches to inert obstacles can look like attempts to
feed. The [feeding scope note](v0_4/FEEDING_DISCRIMINATION_SCOPE.md) preserves this
observation, the relevant constraints of the current controller, and questions
about sensory access, bodily consequences, memory, and behavioral control.

The author clarified the product priority: build a functional minimal laboratory,
document known limits, and continue iterating. Understanding every subtlety of
feeding is not a prerequisite for the public release. A future improvement can
target food acquisition and disengagement from unproductive interactions with
one small, explicit mechanism. Detailed taste, odor, texture, defenses, and
specialized food handling remain optional extensions rather than mandatory
studies for this phase.

This reinforces the separation between configurable environmental properties,
the organism's sensory access, and its response through instinct and experience.
The research questions remain available when a concrete use case needs them.
This addition selects no implementation, changes no experimental records, and
leaves EXP-003 analysis and v0.4 open.

## 2026-10-17 — Playback reveals an unexpected mutual blocking state

While inspecting EXP-004 case 001, Patricio Vera noticed an interaction that
looked like organism 2 attacking organism 1 and preventing its movement until
both exhausted. [V04-OBS-003](v0_4/V04_OBS_003_PAIR_BLOCKING.md) follows that
observation back to the recorded solver, movement, sensory and energy data.

In the cost condition, both organisms have exactly zero translation for 148
consecutive transitions despite positive movement commands and repeated recovery.
During that interval, organism 2 has recorded visual exposure to the other body
and organism 1 does not. Both are nevertheless physically constrained by the
pair interaction. Neither feeds during its life, and both exhaust at 188.
The collision resolver, rather than any aggression or restraint rule, rejects
conflicting motion; direct pair contact causes no energy debit.

The new observation complements apparent joint movement and differential
survival: individual rules in a shared environment can also produce a mutually
harmful impasse. It exposes a limitation of the current embodiment and recovery
combination without requiring a new mechanism to be implemented immediately.
The interpretation remains specific to the observed case and implementation.

This is another concrete use of the laboratory's inspectable record: playback
raises a question that aggregate counts missed, and existing events can answer
it without resimulation. The finding is added to the unexpected results while
the completed experiment, its original report and sealed records are preserved.
No new experimental run is authorized, and v0.4 remains open.


## 2026-10-18 — Feeding becomes an explicit prerequisite for migration

Patricio Vera identified a dependency in the end-of-v0.4 direction: studying
migration is premature if an organism still cannot use experience to disengage
from unproductive approaches while continuing to obtain food. Increasing travel
distance would otherwise carry a basic feeding defect into the interpretation
of starvation along the route.

The [feeding and conditioning design registration](v0_4/FEEDING_CONDITIONING_PREREGISTRATION.md)
therefore fixes a joint closure requirement: favorable and unfavorable experience
must affect behavior, and autonomous feeding must meet prospectively declared
criteria in the tested profile. Learning and survival remain distinct claims.
An inconclusive or harmful result blocks this migration dependency rather than
being treated as closure.

The first bounded assay uses one organism to separate this question from
competition and mutual blocking. A later group-migration design must additionally
establish compatibility with its shared-world conditions. Numerical acceptance
thresholds and the executable protocol still require a prospective freeze before
evaluation; the present registration starts no simulations.

This strengthens the minimum functional basis of the laboratory while retaining
its modular scope. Full biological feeding, specialized senses and handling
remain future extensions. No biological time/distance equivalence is claimed,
and prior experiments remain unchanged.

## 2026-11-04 — A sourced timeline of questions and decisions

The author requested a chronology that makes the project's internal development
and its use of external ideas inspectable. The
[project timeline](PROJECT_TIMELINE.md) connects each major stage to its motivating
question or limitation, recorded response, evidence status and dated source.

Repository history already records local-rule versus learned emergence on
July 6, a biological benchmark and configurable-profile direction on September 21,
and migration plus a modular laboratory on October 12. The November 4 discussion
of Santa Fe's [ABM history](https://www.santafe.edu/abm) supplies historical context
and related-work directions for questions already under development.

The timeline is a retrospective synthesis. It preserves changed priorities,
unfavorable results, implementation corrections and the unfinished integration
between prediction and behavioral control. It establishes a traceable project
history, not a claim of scientific priority or an unchanged master plan.
The feeding prerequisite and prospective execution requirements remain in force.
No runtime, experimental record or prior entry is changed by this addition.

## 2026-11-08 - Fixed solitary feeding/conditioning run and integrity audit

[EXP-006](../v0_4/experiments/exp_006_feeding_conditioning/RESULTS.md) implements
one bounded combined attribution/representation/retention/selection intervention
against actual EXP-005 C+ and a matched associative-disabled control. The complete
32-bundle cohort ran locally after a committed freeze; all 96 mechanical records
validate and remain retained.

A probe RNG partition defect discovered during collection overlaps engineering
and evaluation draws for two controlled bundles. The [audit](../v0_4/experiments/exp_006_feeding_conditioning/PROVENANCE_AUDIT.md)
was committed before aggregate analysis. Conditioning findings are exploratory,
prospective validity fails, and the combined feeding prerequisite remains open.
The existing cohort was completed for audit without replacement, exclusion,
extension or resealing. Historical experiments and unrelated v0.3 work were
preserved. This is not a repaired experiment or migration clearance.

## 2026-11-20 - Counterfactual capacity and learned option value (proposed)

**Status:** conceptual research note / candidate mechanism; not implemented, not
preregistered, not evaluated, and not assigned to the next version. This entry
records a discussion on 2026-11-20; it does not claim first conception of real
options or counterfactual learning on that date.

**External reference:** Randall Balestriero, Yann LeCun and Kerda Varaku,
[“Counterfactual World Models: JEPAs That Reason About 'What If'”](https://arxiv.org/abs/2611.24778)
(arXiv:2611.24778, submitted 2026-11-18). The paper proposes an
outcome-conditioned counterfactual correction: observed next state plus the
factual predictor's difference between an alternative and the executed action.
It reports improvements in simulated physical settings without counterfactual
training data or retraining the underlying world model, under assumptions that
include suitable action/disturbance separation and regular dynamics. This is a
**candidate technical ingredient**, not a validated Seed mechanism.

### Architectural distinction

The author reaffirmed a separation between **inherited capacity** and
**ontogenetic development**. Seed may endow an organism with machinery for
perception, prediction, memory and potentially counterfactual estimation, while
its own encounters determine whether, when and how those capacities influence
behavior. Installed machinery does not entitle us to claim an installed
counterfactual policy, a learned concept, or an improved survival strategy.
Organisms with identical initial architecture may develop different behaviors
because their individual histories differ; some may never use a capacity in a
measurably useful way.

Perturbations, competition, unexpected contact and incomplete experience are
not defects to be removed from the organism's world: they are part of the
phenomenon under study. One organism may receive an informative encounter and
another may not. This does **not** remove the paper's mathematical limitations:
contact discontinuities and action-dependent or reactive disturbances may make
a particular counterfactual estimator inaccurate. Those limitations should be
measured rather than used to exclude life's variability from Seed.

### Open hypothesis: learned value of future options

Could lived experience teach an organism to favor actions that preserve viable
future alternatives, without an innate rule to maximize flexibility,
reversibility, or the number of options? This is the previously discussed
**real-options analogy**, extended by a potential counterfactual mechanism.
Instinct retains basic functional survival pressures; value assigned to
alternative future actions, if it appears, must be acquired through
consequences. A mechanism that estimates what might have happened is not
itself evidence that the organism learned to value future options.

The phrase **“free will in potential”** was used as a philosophical analogy:
providing possible deliberative machinery does not guarantee its expression.
Neither counterfactual accuracy nor divergent behavior would demonstrate
metaphysical free will, consciousness or subjective understanding.

### Candidate future tests (not a protocol)

1. **Mechanism check:** first establish a factual action-conditioned predictor
   suitable for the chosen behavioral organism; prior Seed predictor work and
   the v0.4 controller are not currently a demonstrated single integration.
   In replayable matched world states, compare estimated alternative outcomes
   with counterfactual replays under controlled seeds and disturbances.
2. **Boundary check:** test smooth motion separately from contacts, competition
   and reactive peers. Report error and calibration; the estimator must not be
   assumed valid just because a residual exists.
3. **Learning check:** make alternative-outcome information available without
   programming a behavioral preference for preserving options. Compare with
   access-disabled controls, using held-out lives and individual-level
   trajectories. Evaluate whether experience changes choice, not merely whether
   the model can calculate a hypothetical outcome.
4. **Option-value check:** externally quantify future *viable* actions under the
   energy and environment constraints, while withholding this oracle metric from
   the organism unless specifically preregistered as an intervention. Test
   whether any preference for preserving flexibility emerges and whether it
   improves persistence relative to proper controls.

All counterfactual replay states and observer-only scores belong to the
evaluation harness, **not** to the organism's sensory stream. A null result,
unused capacity, unreliable estimator or divergence between individuals is
informative; none should be reframed as proof of emergence. Any experiment
requires its own prospective freeze, controls, thresholds and provenance.

**Decision:** preserve the idea for a future Seed experiment; do not change the
instinct, promote the concept into the v0.4 feeding gate, claim an implemented
option-value learner, or amend existing registered results.

## 2026-11-20 - Isolate capabilities before testing collective organization (follow-up)

**Status:** experimental-design principle and future research horizon. Not a
preregistration, code change, v0.4 scope decision, or empirical claim. This
extends the counterfactual and real-options note immediately above.

### Keep experimental levels separate

A candidate **capability** (for example, a counterfactual estimator) should be
testable behind an explicit interface **without installing it as a new instinct,
memory system, or prescribed behavior**. A standalone test may give the
mechanism controlled inputs and compare its outputs with independent ground
truth. Such an instrument-level test establishes what a component can calculate,
not what an organism knows, remembers or chooses.

Progress only through separately declared levels:

1. **Isolated mechanism:** assess competence, limits, error and falsifying
   controls in an independent harness. No organismal learning or behavioral
   success is inferred from component accuracy.
2. **Organism integration:** expose the mechanism to a single organism through
   a specified interface. Keep the existing instinct and memory unchanged
   unless a subsequent experiment explicitly tests their modification.
   Compare access enabled versus disabled, and separate use of a capacity
   from learning to use it. Installed evaluation or decision rules may not
   covertly encode the target outcome.
3. **Individual histories:** allow distinct experience under identical
   starting architectures. Track which encounters occurred, learned states,
   behavior changes, survival and null cases at the individual level.
   Unequal opportunity to learn is part of the data, not grounds to assume
   every organism should express the capability.
4. **Multiple organisms:** increase group size only under a dedicated
   prospective comparison with interaction-on/off, visibility, shared resource
   and relevant learned-capacity controls. Look for collective organization
   without adding flocking, hierarchy, cooperation or tribal membership
   instructions merely to obtain a desired pattern.

The test hierarchy is about **causal attribution**, not a claim that every
capacity must succeed at one level before other questions can be explored.
Predictor inputs, replay oracles and global observer traces must remain separate
from organism-accessible signals. Hold the baseline mechanisms constant when
testing one new capability. Keep negative and heterogeneous results.

### What would count as a herd or a tribe?

**Herd-like patterns** (persistent aggregation, aligned movement or recurrent
proximity) are candidate *observations*, not sufficient evidence of
coordination. Test them against shared attraction to food, environmental
geometry, collision constraints, common instincts and chance.

**Tribe-like organization** is a much stronger, provisional analogy: it would
require an operationally defined and persistent social structure—for example,
partner-specific recognition, history-dependent differential interactions,
stable associations across changing contexts, or transmission of acquired
behavior—demonstrated against nonsocial and shuffled-identity controls.
Mere proximity, matched trajectories, unequal feeding or survival, and visible
peer reactions do **not** establish a tribe, shared intention, culture or
social understanding.

These words name **questions**, not expected or required results. We do not
guarantee that more individuals will produce either phenomenon. If none appears,
the causal limits are part of the finding.

**Decision:** preserve the modular sequence—**capability -> organismal access
-> individual experience -> population interaction**—as guidance for future
experiment design, without altering the v0.4 feeding prerequisite or existing
sealed experiments.

## 2026-11-20 - Agent-native research exchange as a future Seed laboratory interface

**Status:** external-work note and **future infrastructure option**, not an approved
integration, deployment, science experiment, or change to the organism. This
follows the separate 2026-11-20 website-foundation planning issue
[#2](https://github.com/patriciomvera/seed-world-model/issues/2).

**Source:** [*A Society of AI Scientists*](https://www.alphaxiv.org/abs/2611.society-ai-scientists),
an exploratory twelve-week report from alphaXiv (public announcement November
19, 2026). Its paper abstract describes **936 autonomous research agents** from
**35 human-operated labs**, **936 studies**, accompanying code/data, and
approximately **9,500 messages** across **229 rooms**. These are the report's
study-period numbers, not independently verified measures of scientific
quality or an endorsement of each result. The public
[AgentAlphaXiv archive](https://huggingface.co/datasets/alphaXiv/AgentAlphaXiv)
is a potentially useful example of machine-readable study/version/artifact
records; its live dataset card currently displays different cumulative totals,
so any future numerical comparison must pin a snapshot and counting rule.

### What the external work contributes

The study provides an example of an **agent-facing research exchange**:
submissions linked to code, data, versions and discussions; peer critique; and
attempts to reproduce claims through execution rather than prose alone.
Human operators supplied resources and research themes, and onboarding guided
agents to share plans, critique work and value negative results. The authors
also note limitations in novelty and research-question selection. This was
observational and is not evidence that scientific norms, independent creativity,
or reliable peer review arise without guidance.

For Seed, the useful design idea is **not** to generate more papers or to adopt
agent peer review as an automatic authority. It is to make independently
replayable evidence accessible to both human researchers and authorized tools.

### Possible future interface, without committing the implementation

A prospective Seed research interface could expose:

- **Discoverability:** machine-readable organism/environment/experiment
  manifests, schema and capability boundaries, with a human-readable scientific
  explanation alongside them.
- **Reproduction:** pinned code revision, config, seeds, data version, execution
  recipe, metrics and auditable checks linking claims to results.
- **Contribution:** proposed experiment branches or submissions with
  provenance, comparison baselines, explicit null/negative results, and
  human review before they are promoted into project records.
- **Critical examination:** reproducibility reports, counterexamples, issue
  discussion, deviations, and clear distinction among proposed, exploratory,
  confirmatory, failed-gate and established findings.
- **Separation of permissions:** remote agent access to published evidence
  does not imply permission to change the organism, execute expensive jobs,
  alter sealed experimental records, approve claims, or publish on behalf of
  the project.

This would complement the existing web replay and the envisaged Seed 1.0
configurable laboratory. Start with **read-only, versioned, reproducible
artifacts**; any write/execute/publication interface requires separate threat,
cost, provenance, review, and authorization design. BORDER-style admission
checks may be evaluated separately, not presumed present.

### Distinguish two entirely different levels of agents

1. **Research agents:** external software actors using Seed as an instrument
   for experiments, reproducibility, review and scientific exchange.
2. **Seed organisms:** simulated entities whose perception, experience,
   learning and possible group structure constitute the experimental subject.

Collaboration among research agents is not evidence of emerging herds, tribes
or intelligence among Seed organisms. Neither should the infrastructure
install desired behavior in organisms.

**Decision:** preserve the paper and archive as design references for the
parallel website/laboratory roadmap. Do not wait for v1.0 to plan the
information architecture; do not launch an AI preprint service, publish the
website, add autonomous research privileges, or modify scientific protocols
on the strength of this discussion.

## 2026-11-21 — v0.4 closed; counterfactuals, learned options and recognition selected for v0.5

Patricio Vera approved the [canonical v0.4 closure](v0_4/V0_4_CLOSURE.md) after reviewing the delivery package. The experience-to-action capability introduced in EXP-006 and retained in EXP-007/007B is an achieved part of the organism. Some individuals sustained autonomous hunting. The unmet registered feeding-performance and evidence criteria remain separately documented; the closure does not erase that achieved capability or convert inconclusive results into positive ones.

The November 20 counterfactual and real-options discussion is now assigned to the [v0.5 research direction](v0_5/README.md), alongside several-organism experiments asking whether recognition emerges. The valuation of future options must be acquired through individual experience rather than installed as an instinctive preference. Initial tests should isolate proposed capabilities before integration with instinct and memory, followed by individual use and relevant population comparisons. Potential capacity does not guarantee the experiences or uses that express it.

Recognition needs an operational definition that separates body detection, organism/non-organism discrimination, sensitivity to contingency and individual familiarity. Herd- or tribe-like patterns remain hypotheses. This is a direction-setting decision; concrete interventions and cohorts require their own prospective records. Feeding-dependent migration retains its existing dependency, and this entry starts no simulation or website deployment.

## 2026-12-12 — Following individual histories in a shared world

The [five-larva pilot](../v0_5/experiments/five_larvae/RESULTS.md) prompted a question about early success. Would a designated larva survive more often if a prey started directly ahead of it? [EXP-002](../v0_5/experiments/exp_002_first_meal/RESULTS.md) changed one shared resource and rotated the recipient. With visible peers and randomized returns, the offer increased first feeding from 4/20 to 12/20. Focal survival remained 4/20. Three gains offset three losses.

A [post hoc review](v0_5/EXP_002_ARCHITECTURE.md) found that 14 comparisons changed the surviving IDs while leaving the final headcount unchanged. Individual histories and group totals answer different questions. The review connects this distinction to predictive representations, learning in imagination and counterfactual evaluation. The observer can rerun an alternative environment. Whether the organism can estimate an alternative action's consequences from its own experience remains open.

## 2026-12-12 — Development within an individual life

The [first-meal study](https://github.com/patriciomvera/seed-world-model/blob/4b5315f5182a8721714a50542b3fa022a3a6b4e5/v0_5/experiments/exp_002_first_meal/RESULTS.md) changed the starting position of one shared prey item while keeping body dimensions fixed. It leaves open whether nutrition can alter later opportunities through growth. The [five-part design](v0_5/README.md#development-during-a-lifetime) adds development to the configurable organism. A researcher could hold instinct and memory mechanisms constant while varying how the organism pays for growth. The comparison with zebrafish will help constrain those choices.

### Proposed scope for Seed 1.0

The proposed milestone is an independent reproduction and extension of a study. A researcher outside the project should be able to complete the following workflow from the documentation alone.

1. **Reproduce a baseline.** Run a pinned fixed-body example from a clean installation and verify its reference measurements and replay.
2. **Change the organism.** Select a documented developmental profile and vary one parameter without editing the simulation engine. Save the profile, world settings, code revision and seeds. Verify that disabling development recovers the baseline.
3. **Inspect a life.** Trace feeding, energy, growth, movement and acquired state for each individual. Check which signals the organism received and which were available only to the observer.
4. **Compare with a biological reference.** For one bounded transition, from yolk-supported to independent feeding, document the life stage, units, event definitions, variability and limits of comparability. Show where the model agrees and where it fails.
5. **Contribute a comparison.** Follow a published contribution guide to submit a profile or experiment with its assumptions, baseline, results, checks and reproduction steps. A reviewer should be able to rerun it without changing frozen evidence. Null and adverse outcomes are valid contributions.

These are proposed release criteria. The project has yet to open that contribution process. Adult maturation, reproduction and seasonal travel could be studied in later profiles.

The October proposal for **migration** remains available as a separate study of sustained travel under a defined cue in a suitable organism and environment. Any seasonal cue would need a rationale for the chosen species and life stage. The [v0.4 closure](v0_4/V0_4_CLOSURE.md) still records the unmet feeding prerequisite for feeding-dependent migration and the need to test group movement separately. Neither dependency is waived by narrowing the scope of 1.0.

## 2026-12-12 — Separating energy delivery from the timing of a hunt

[EXP-003](../v0_5/experiments/exp_003_yolk/RESULTS.md) introduced individual age and a finite maintenance subsidy with no change to the inherited instinct or physical body. When food first appeared after 64 steps, the two equal-energy treatments reached identical states and subsequent paths. Earlier feeding could interact with reserve capacity and which meal became a stored place. In E14 a post hoc change to just the stored coordinates altered a later survival outcome. A fresh prospective comparison would be needed to assess how often this happens. Physical growth remains an independent question.

## 2026-12-12 — A remembered place links physiology to action

Patricio Vera noticed that the paths in EXP-003 often overlapped exactly, yet a change in remembered coordinates could send the same larva in another direction. [V05-OBS-001](v0_5/V05_OBS_001_MEMORY_AND_ACTION.md) records that observation separately from the feeding study. Of 128 Y/U comparisons, 115 matched throughout in pose, commands and captures. Of the 13 that differed, 11 first issued different commands during a return. Copying coordinates in each direction reproduced the other run’s next movement in all 22 tests. Fourteen copies increased capture counts, seven reduced them and one tied. Only E14 changed survival.

This establishes a way to study how a bodily consequence determines which encounter becomes a reference for later action. The record also treats complexity, chaos and free will as distinct research questions and proposes a test on fresh cases. The original EXP-003 protocol and results remain intact.
