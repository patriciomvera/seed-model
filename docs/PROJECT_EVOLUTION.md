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
