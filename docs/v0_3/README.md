# Seed Model v0.3 — canonical design draft

**Status: v0.3 development stage CLOSED — 2026-10-10. Hypotheses remain provisional.**

Start with the [canonical closure record](V0_3_CLOSURE.md) for scoped findings,
the immutable EXP-005 reference organism, central EXP-005/006 evidence, and
supplementary EXP-007 provenance limits. The design draft below remains a
historical provisional record, not a retroactive confirmation of V03-H1–H4.

This is the canonical source for v0.3's provisional hypotheses, scientific foundations, open
questions, and references. It is a design record, not a frozen preregistration and not an
authorization for an experiment or campaign. The reserved directory layout is
[v0_3/](../../v0_3/README.md); its code-facing reuse inventory is
[v0_3/seed_model/](../../v0_3/seed_model/README.md).

## Central question

**How does the utility of different memory configurations change with the organism's innate
dispositions and the conditions of its environment, considering their costs?**

The staged orientation and future food-place-memory direction is recorded in
[Orientation and food-place memory](ORIENTATION_AND_FOOD_PLACE_MEMORY.md).

The EXP-006 boundary for opt-in bounded visual tracking, one-step guidance, and lifetime timing is
recorded in the [expanded orientation contract](ORIENTATION_CONTRACT.md). The
[experience-memory-decision contract](EXPERIENCE_MEMORY_DECISION_CONTRACT.md)
preserves the relative-motion action-learning design and historical stage notes.
EXP-006 has completed evaluation; neither contract is a frozen protocol or proof
of useful waiting, learned hunting, or learned-policy superiority.

The implemented architecture and observed S0 findings are synthesized in
[Architecture and observed behavior](ARCHITECTURE_AND_OBSERVED_BEHAVIOR.md). This is not a
retroactive preregistration or confirmation of V03-H1–H4.

**2026-09-21 forward-looking decision.** From EXP-005 planning onward, the
[biological benchmark direction](BIOLOGICAL_BENCHMARK_DIRECTION.md) selects larval zebrafish
behavior as a reference family and Malik's model as a separate computational comparator. It does
not define an operational benchmark, biological validation, or an EXP-005 protocol.

## Future presentation direction

Seed Model is intended to become a public experimental laboratory with inspectable simulations,
reproducible comparisons, and eventual programmatic access through an API and/or MCP. It is
inspired by [Virtual Fly Brain](https://www.virtualflybrain.org/), while remaining distinct:
VFB is an anatomical and connectomic resource, whereas Seed studies simulated organisms. This is
a presentation and access direction only; no website, API, or MCP is implemented or deployed by
the current engineering work.

The question concerns a memory's role in the organism's life. It does not ask whether a
researcher can retain a complete record, whether a model's weights changed, or whether a trace
was merely stored. A memory configuration may benefit, fail to benefit, or harm performance
under the conditions and objectives actually specified later.

## Design principles

1. Memory must serve a function in the organism's life.
2. Its capacity and persistence must be limited and comparable.
3. “Optimal” means better among the configurations evaluated, under defined conditions,
   objectives, and costs. It never means universally best.
4. A short life alone does not determine how much the organism should remember.
5. A researcher's complete logs, manifests, replays, and observer sidecars are not memory
   accessible to the organism.
6. The available signals must permit the distinctions the organism is expected to learn.
7. Preinstalled behavior must be declared as instinct and kept distinct from acquired memory.
8. Interpretation must permit benefit, no benefit, or harm from a memory configuration.

These principles retain the [instinct design law](../INSTINCT.md): an instinct must be explicit,
local to the organism's own state and immediate perception, and cannot silently use world,
label, map, or observer information.

## Candidate hypotheses

The following are candidates for later operationalization. No tolerance, sample size, metric
composition, budget, protocol, or decision threshold is fixed here. Any future claim must
separate acquisition (experience alters an allowed organism state), retention (that state
persists across a declared interval), and behavioral use (retrieval changes an allowed action
decision in a way relevant to the stated objective).

### V03-H1 — behavioral utility of experience

**Candidate.** In conditions with perceptible and exploitable relations between experience and
bodily consequences, a limited acquired memory will permit better decisions than the same
organism without that learning.

| Required element | Draft record |
|---|---|
| Foundation | v0.2 showed that retention can improve while lived-action rank remains at chance. That separates a stored trace from useful behavior and makes the full acquisition–retention–use chain the relevant object. |
| Necessary conditions | The organism must receive signals that distinguish relevant situations; it must experience consequences related to its bodily objective; its memory must be limited; and a declared retrieval path must be able to modify a permitted action decision. A matched no-learning comparator is required. |
| Supporting observation | Relative to the same declared organism without acquired learning, the memory condition acquires relevant information, retains it over the defined interval, retrieves it at a decision point, and makes better objective-relevant decisions under the stated cost accounting. |
| Contradicting observation | The condition cannot acquire or retain relevant information, retrieval does not alter a permitted action, or a matched comparator performs as well or better after costs. Retention without behavioral use does not support this hypothesis. |
| Possible confounders | Instinct may already supply the effective behavior; privileged observer data may leak in; signals may be insufficiently discriminable; environment differences may alter experience; changes in update frequency, exploration, or action authority may be mistaken for memory effects. |
| Operational decisions pending | Specify memory content, comparator, bodily objective, accessible signals, retrieval/action interface, time scale, cost representation, and the outcome measure that means “better.” |

### V03-H2 — capacity and performance

**Candidate.** Within a comparable family of memories, conditions may exist in which increasing
capacity gives diminishing returns and a smaller configuration maintains comparable performance
at lower cost.

| Required element | Draft record |
|---|---|
| Foundation | Biological and computational memory systems face finite storage and retrieval constraints. A larger trace store is not automatically better if the organism cannot use it efficiently or if it imposes costs. |
| Necessary conditions | Compared configurations must belong to a declared comparable family, differ in capacity as intended, receive matched opportunities, and have separately represented storage, query, update, or other relevant costs. A tolerance for “comparable performance” must be defined before evaluation. |
| Supporting observation | Over the evaluated range, added capacity yields diminishing objective-relevant improvement while a smaller configuration satisfies the predeclared comparability criterion with lower defined cost. |
| Contradicting observation | Added capacity keeps producing meaningful improvement over the evaluated range, or the smaller configuration fails the predeclared comparability criterion or does not reduce the defined cost. |
| Possible confounders | Capacity may co-vary with retrieval quality, update frequency, training exposure, architecture, or compute; a non-significant difference may be misread as equivalence; the signal may not require the tested capacity. |
| Operational decisions pending | Define the memory family, capacity unit, cost accounting, performance tolerance, comparison method, tested range, and whether capacity concerns events, associations, consequences, places, routes, or another content type. |

A non-significant difference does not demonstrate equivalence. If saturation is absent, the
conclusion must be limited to the range studied.

### V03-H3 — persistence under stability and change

**Candidate.** Memory persistence will interact with environmental stability: retaining
associations may help when they remain valid, while updating or weakening them may help
readaptation after they change.

| Required element | Draft record |
|---|---|
| Foundation | A retained association can be useful when its experience–consequence relation still holds, yet can mislead when that relation changes. This is an interaction claim, not a claim that forgetting is intrinsically adaptive. |
| Necessary conditions | Stability and change must be operationally distinguishable; the organism must be able to encounter and use the relevant relation; persistence, update, and retrieval must be observable separately; and the action rule must allow altered information to affect decisions. |
| Supporting observation | The relative utility of persistence differs between declared stable and changed conditions in the predicted direction, with the chain from retained or updated information to behavior auditable. |
| Contradicting observation | Persistence has no conditional relation to the stated environment conditions, or the proposed retention/update behavior produces equal or worse decisions in the relevant matched conditions. |
| Possible confounders | A retrieval failure can resemble forgetting; an update failure can resemble a stable memory; changed perception can invalidate old input categories; altered exploration or exposure can replace a memory explanation; the change may be unobservable to the organism. |
| Operational decisions pending | Define environmental stability and change, persistence interval, update and weakening rules, evidence that distinguishes forgetting from non-retrieval, adaptation objective, and comparison conditions. |

Do not assume that any loss of memory is adaptive or that a particular forgetting mechanism
will be superior.

### V03-H4 — interaction among instinct, memory, and environment

**Candidate.** The effect of a memory configuration will depend on the instinct and environment
with which it is combined. Instinct shapes both the experience an organism acquires and the
decisions learning can modify.

| Required element | Draft record |
|---|---|
| Foundation | The historical food-memory probe used value learning and action selection. Its local comparison improved retention but did not demonstrate useful behavioral coupling, and it changed update frequency together with storage/replay. Separately, the innate-foraging closure reserved motor authority for the ROM and disabled food memory. These distinct conditions show why instinct, exposure, and action authority must be declared separately. |
| Necessary conditions | Each instinct family must be explicit, local, declared before comparison, and paired with stated environments. The action-authority rule must identify exactly how retrieved memory may, may not, or conditionally may affect action. |
| Supporting observation | The difference made by the same memory configuration changes across declared instinct–environment combinations, while comparisons isolate the memory effect rather than merely reporting raw differences between organisms. |
| Contradicting observation | The effect of memory is invariant across the studied combinations despite adequate opportunity for interaction, or observed differences are explained by an uncontrolled change in instinct, exposure, signals, or action authority. |
| Possible confounders | Different instincts can produce different experience distributions, encounter rates, bodily states, and baseline success; a stronger instinct can mask a memory effect; a memory mechanism may secretly duplicate an instinct rule; labels or observer data can leak into either path. |
| Operational decisions pending | Select candidate local instinct variants, environment variants, factorial comparison structure, matching strategy, behavioral decision rule, and the reference implementation to study first. |

Differences between organisms are not automatically effects of memory. The comparison must test
differences in the effect of memory.

## Open design questions

The following questions stay visible because the current record does not resolve them.

- What should be retained: recent events, associations, consequences, places, routes, or some
  other bounded content?
- How is information retrieved, and how can retrieval modify actions without bypassing the
  declared instinct and authority boundary?
- What is discarded, updated, weakened, or consolidated, and on what organism-accessible basis?
- What resets between lives, and what may persist within one life?
- How are capacity, queries, updates, and each relevant cost measured separately?
- How can utility from remembered information be separated from the organism's current bodily
  need?
- Which declared instinct variants and environmental conditions deserve comparison?
- Which reference implementation should be studied first?

Social interaction, reproduction, new senses, and 3D remain horizons. They do not broaden this
draft into an implementation task.

## v0.2 starting point and limits

The v0.2 [food-memory result](../results/v0_02/V0_2_PHASE_3F_ENERGY_FORAGING_FOOD_MEMORY_RESULT.md) is an
important antecedent, not a v0.3 architecture choice. Its one-slot condition retained naturally
acquired food value after starved episodes but did not show behavioral action coupling. It also
changed storage/replay and update frequency together, so its outcome cannot be attributed to a
single memory mechanism.

The [innate-foraging closure](../results/v0_02/V0_2_PHASE_3F_INNATE_FORAGING_COLAB_CLOSURE.md) provides an
explicit local survival baseline. It does not provide the v0.3 action rule: the ROM held motor
authority, so memory could not substitute actions. The v0.2 perception reference is
`full_strip_v1`; restoring the prior centre crop would be a lineage error. Frozen encoder
weights do not make latents compatible when preprocessing changes.

The detailed code-reuse inventory, including morphology, geometry, raycasting, energy,
predictor/integrator, and audit infrastructure, is maintained in
[v0_3/seed_model](../../v0_3/seed_model/README.md).

The implemented first experience, bounded-memory, and decision boundary is specified in the
[experience-memory-decision contract](EXPERIENCE_MEMORY_DECISION_CONTRACT.md). It is a design
draft only; V03-H1–H4 remain canonical in this document.

The planned S0–S3 world progression and future comparison disciplines are recorded in the
[scenario comparison plan](SCENARIO_COMPARISON_PLAN.md). The single completed exploratory S0
pilot, including its limitations and auditable artifacts, is [EXP-001](../../v0_3/experiments/exp_001_s0_memory_pilot/REPORT.md).

## Reference base

The references below guide interpretation. They do not prove a Seed hypothesis, prescribe an
architecture, or establish an experimental protocol. Biological evidence, computational models,
and Seed proposals are distinguished explicitly.

### Biological evidence

| Reference | Relevance | Limit |
|---|---|---|
| Handler et al. (2019), [Distinct dopamine receptor pathways underlie the temporal sensitivity of associative learning](https://doi.org/10.1016/j.cell.2019.05.040) | Relevant to separating timing, association, and behavioral consequences in learning. | Specific experimental system and mechanism; it does not transfer directly into an artificial organism design. |
| Aso et al. (2014), [Mushroom body output neurons encode valence and guide memory-based action selection in Drosophila](https://doi.org/10.7554/eLife.04580) | Supports the distinction between associative information and its influence on action selection. | Insect neuroanatomy and behavior are evidence and inspiration, not a Seed implementation specification. |
| Tsao et al. (2018), [Drosophila mushroom bodies integrate hunger and satiety signals to control innate food-seeking behavior](https://doi.org/10.7554/eLife.35264) | Relevant to separating current bodily state, innate food seeking, and learned behavioral control. | Addresses a particular biological system; it does not settle what v0.3 should store or retrieve. |
| McMillen et al. (2025), [Dopaminergic modulation of short-term associative memory in Caenorhabditis elegans](https://doi.org/10.1111/jnc.70200) | Relevant to association persistence, modulation, and the H3 distinction between retention and change. | Specific experimental system and mechanism; it does not imply that any forgetting process is adaptive or superior in Seed. |

### Computational models

| Reference | Relevance | Limit |
|---|---|---|
| Gkanias et al. (2022), [An incentive circuit for memory dynamics in the mushroom body of Drosophila melanogaster](https://doi.org/10.7554/eLife.75611) | A computational model of acquisition, consolidation, forgetting, and action-motivating memory dynamics. | It is a candidate conceptual reference, not a selected Seed dependency, integration, or memory architecture. |
| Ardin et al. (2016), [Using an insect mushroom body circuit to encode route memory in complex natural environments](https://doi.org/10.1371/journal.pcbi.1004683) | A computational example connecting sensory experience, associative mechanisms, and navigation-like behavior. | It is a model of a specific task and biological inspiration; it is not a chosen v0.3 memory architecture or evaluation protocol. |

### Seed proposals and boundaries

The **IncentiveCircuit** code is a candidate for study as a possible conceptual or engineering
reference. It is not a chosen dependency, a confirmed integration, or evidence that its
assumptions match Seed. Any evaluation must first inspect its accessible inputs, state,
decision interface, costs, provenance, and compatibility with the v0.3 organism boundary.

The Seed-specific proposal is deliberately narrow: study limited, comparable memory
configurations in organisms with explicit local instinct and declared environments, using the
candidate hypotheses above. No external reference removes the need to define the operational
choices still open here.
