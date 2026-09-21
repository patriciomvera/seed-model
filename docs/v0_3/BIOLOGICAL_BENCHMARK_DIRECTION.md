# Seed Model v0.3 — biological benchmark direction from EXP-005

**Decision date:** 2026-09-21

**Status:** Research direction recorded; operational benchmark and EXP-005 protocol pending.

**Effective scope:** Planning from EXP-005 onward, with a development horizon toward v1.0.

**Documentation baseline:** `b78b0424c638ee0c67934d7eb04d8b601ee5c7f8`.

## 1. Decision and rationale

Beginning with the planning of EXP-005, Seed Model will use documented biological
behavior and relevant computational models to guide its experimental questions
and component development. Larval zebrafish foraging and prey capture are the
first selected biological reference family.

The project retains its central architectural premise: a minimal embodied
organism can combine explicit innate rules, internal bodily state, perception,
orientation and acquired experience to produce useful behavior. The work through
EXP-004 provides scoped evidence that this composition is a viable foundation
for further research. Its biological explanatory validity remains a question
to test against external observations.

This direction adds external behavioral comparisons to the project's existing
engineering checks and within-simulation comparisons. It gives the team a
clearer basis for deciding which capabilities to add, which simplifications to
retain and which outcomes deserve explanation.

The central question becomes:

> What minimal architecture allows an organism to use its bodily state and
> experience to improve food acquisition under changing environmental
> conditions, and which documented biological patterns can that architecture
> explain under declared assumptions?

The benchmark family is identified. A common executable protocol, biological
parameter profile and criteria for agreement have not yet been established.
EXP-005 is the first planning milestone under this direction, not a claim that
the benchmark is already implemented or passed.

## 2. Why this decision follows EXP-001–EXP-004

The early experiments progressively made the relationship between memory and
action testable. They also showed that storing, retrieving or using more
information does not guarantee a useful behavioral consequence.

EXP-003 established a useful result for the implemented spatial package:
restricted reserve increased by **+0.0328677** relative to recovery plus local
association, with a bootstrap 95% interval **[+0.0299307, +0.0362185]**, and all
64 paired differences were positive in that S0 condition.

EXP-004 extended observation to 1,024 continuous transitions and varied fixed
source yields. In the adverse near-high condition, horizon survival was
**43/64** for recovery ROM, **59/64** with local association and **64/64** with
the spatial package. The spatial arm found both sources in every evaluated
life across the three conditions. Its primary second-half yield-swap response,
however, did not support a positive allocation shift toward higher-yield food.

These findings motivate continued architectural development and richer
behavioral questions. They do not establish learned routes, nutritional
preference, universal survival, or that extending lifetime alone improves
learning. Existing results retain their original interpretation and scope.

The evidence and component boundaries are recorded in the
[architecture synthesis](https://github.com/patriciomvera/seed-world-model/blob/b78b0424c638ee0c67934d7eb04d8b601ee5c7f8/docs/v0_3/ARCHITECTURE_AND_OBSERVED_BEHAVIOR.md),
with the original [EXP-003 report](https://github.com/patriciomvera/seed-world-model/blob/46299ea6969978ce781c1bb5964f8d57c5733d9f/v0_3/experiments/exp_003_s0_navigation/REPORT.md)
and [EXP-004 report](https://github.com/patriciomvera/seed-world-model/blob/b6f5e45a49dbfc1a6c1c78eb3e1d64fd3f5a0f3e/v0_3/experiments/exp_004_s0_food_value_response/REPORT.md).

## 3. What the external references contribute

| Reference | Contribution to Seed's benchmark direction | Interpretation boundary |
|---|---|---|
| Filosa et al. (2016), *Feeding State Modulates Behavioral Choice and Processing of Prey Stimuli in the Zebrafish Tectum* | Evidence connecting feeding state, visual processing and behavioral choice. | State-dependent behavior alone does not establish acquired learning. |
| Lagogiannis et al. (2020), *Learning steers the ontogeny of an efficient hunting sequence in zebrafish larvae* | Experience with live prey modifies components of hunting and improves capture success. | The study used rotifers; it does not identify a Seed-equivalent memory representation. |
| Malik et al., arXiv:2510.03699v1 (2025; linked CCN 2026 proceedings) | A computational comparator using recurrent policies, binocular sensing, movement constraints and energetic costs. | Its observations, training procedure and installed capture mechanics differ from Seed's. |

The biological studies provide behavioral targets and experimental distinctions.
The computational model supplies a comparable modeling approach. These are
different sources of evidence, and agreement with a computational comparator
does not by itself establish agreement with an animal.

Malik's model uses prey with stochastic movement rather than an adversarial
policy. It supplies object-type information and trains through reinforcement
learning. Its simplified geometry also uses 2 mm eye separation where the
authors cite 0.5 mm as the biological reference, to accommodate its binocular
blind-zone and strike model. This is a useful example of a documented modeling
approximation, not an anatomical constant to copy into Seed.

The article and appendix were reviewed. The linked code repository returned
404 during the 2026-09-21 review; no reusable implementation or compatible
dataset has been established by this decision record.

Virtual Fly Brain remains a complementary anatomical and conceptual reference
within the project's existing direction. Larval zebrafish add a concrete
behavioral reference for the current pursuit-and-feeding objective.

## 4. Architectural continuity

The following principles remain in force:

- **Embodiment:** actions encounter a physical world and have bodily
  consequences, including finite energy and exhaustion.
- **Explicit instinct:** innate priorities, recovery and installed steering
  are declared mechanisms with identifiable authority.
- **Acquired experience:** association scores and food-place content are
  distinguished from their installed update and retrieval rules.
- **Internal orientation:** the current ideal newborn-relative reference is
  a declared approximation; precision and sensing mechanisms can later become
  comparison variables.
- **Bounded resources:** memory capacity, retention and computational work
  remain explicit. A memory-energy cost must be implemented before claiming
  that an experiment accounts for it.
- **Causal timing:** actions resolve before completed consequences update
  acquired state. Feeding continues the current life; birth resets it.
- **Information boundaries:** simulator geometry, source identities and
  observer records are not silently exposed to the organism. Any future
  sensor or information-boundary change is declared as part of the model.
- **Traceable comparisons:** component additions and interventions are
  evaluated against appropriate contemporary controls.

The canonical V03-H1–H4 hypotheses remain in `docs/v0_3/README.md`. This decision
provides a direction for operationalizing them; it does not retroactively
change their wording or confirm all of them.

The current package's one-anchor return is acquired-destination use with
installed steering. It remains the inherited mechanism until an experiment
explicitly changes it. The neural predictor/integrator and real encoder
validation remain separate pending work; the implemented motion integrator
must not be confused with those components.

## 5. Configurable organisms and environments

The development goal is a reusable architecture with explicit organism and
environment profiles. Parameters describe implemented mechanisms. New
physical or sensory processes may require a new module before they can be
meaningfully configured.

| Profile area | Candidate configuration dimensions | Required connection to behavior |
|---|---|---|
| Body | Length, width, collision shape, eye and mouth positions | Geometry affects contact, visibility and capture opportunity. |
| Perception | Field of view, range, resolution, noise and available senses | Only implemented signals reach the organism. |
| Movement | Allowed actions, speed/turn coupling, timing and bodily limits | Issued action and realized motion remain distinguishable. |
| Internal state and instinct | Energy dynamics, innate priorities and bounded working state | Need, action selection and physical execution can be examined separately. |
| Memory and learning | Content, capacity, persistence, update and behavioral influence | Experience can change future action through a declared path. |
| Environment and food | Geometry, source size, yield, availability and movement | Exposure and consequences arise from explicit world dynamics. |

Each adopted biological parameter should identify its units, source,
developmental stage, relevant experimental conditions and available range or
uncertainty. Classify values as **measured**, **modeling approximations** or
**experimental interventions**. A computational paper's parameter table is not
automatically a table of measured anatomy.

Temperature, viscosity, olfaction and other extensions require specified
mechanisms connecting them to observations or dynamics. Their existence as
configuration fields alone would not make the simulation biologically richer.
Initial work should prioritize the body–vision–movement–capture–energy
relationships needed for the selected task. Additional detail is introduced
when it helps resolve a declared question or an observed mismatch.

Changing a profile produces another artificial-organism configuration. A claim
that it represents another species requires its own external evidence.

## 6. How evaluation will expand

The project will retain survival and reserve measures while adding behavioral
measurements appropriate to each task: approach, avoidance, tracking,
capture attempts, capture success, abandonment, timing and energetic outcome.
Proximity, ingestion and net energetic benefit must remain distinguishable.

Three comparison levels guide future protocols:

1. **Mechanism checks:** does the installed component implement its declared
   function and respect the information and lifecycle boundaries?
2. **Within-model interventions:** what changes when instinct, orientation,
   memory or experience is altered under a declared comparison?
3. **External behavioral comparison:** which biological distributions,
   conditional responses or experience effects are reproduced, and where
   does the model disagree?

Interventions can identify effects inside the specified simulator. Biological
causal claims require evidence beyond that simulator. Behavioral similarity
can be a useful result without proving identical underlying mechanisms.

For external comparisons, declare differences in body, accessible information,
action timing, capture mechanics, training history and resource budgets.
Separate parameter selection from evaluation on conditions or records not used
to choose those parameters. Use distributions and variability when available;
a single successful trajectory or visual resemblance is insufficient.

The biological reference does not prescribe a universal 100% success target.
An appropriate benchmark can include failures and their dependence on
conditions. Longer observation and greater experience are also distinct:
experience effects require a comparison that separates them from elapsed time,
current bodily state and installed behavior.

## 7. Consequences for EXP-005 and the route to v1.0

**For EXP-005 planning:** select a narrow question linked to this direction,
identify the relevant reference and choose the smallest implementation change
needed to test it. The scenario, organism profile, comparisons, horizon,
sample size, metrics and success criteria remain to be defined prospectively.
This record does not select moving food as EXP-005's mandatory scenario.

The agreed v0.3 horizon still includes food following a researcher-controlled
trajectory that is hidden from the seed, initially without another autonomous
prey policy. Local execution remains the current working choice; Colab can be
considered for the final moving-food stage according to actual requirements.
S0–S3 remain useful scenario descriptions; their exact experimental sequence
is determined by the question under study.

**Toward v1.0:** the proposed milestone is an inspectable, configurable
architecture evaluated on a declared family of externally grounded behavioral
tasks. It should support component interventions, report failures as well as
successes and expose the relationship between installed rules and acquired
experience. Generalization across worlds and organism profiles is a research
goal to demonstrate.

Full biological replication, detailed fluid simulation, social coordination,
pharmacological prediction and public API/MCP infrastructure are not implied by
adopting this first reference family. They remain separate development and
validation questions. Numerical v1.0 acceptance thresholds are not fixed here.

## 8. Historical integrity and documentation placement

This decision records why the research direction changes after EXP-004.
EXP-001–EXP-004 remain completed records of their original questions,
implementations and conditions. Their protocols, manifests, payloads, results
and interpretations are not relabeled as prospective zebrafish benchmarks.

Recommended repository location:
`docs/v0_3/BIOLOGICAL_BENCHMARK_DIRECTION.md`.

Link this record from the canonical v0.3 README, the architecture synthesis
and the scenario comparison plan. The architecture synthesis remains the
reference for what is implemented and observed; this record explains the
new external evaluation direction. A later EXP-005 protocol will contain the
actual experiment definition.

## References

1. Filosa, A., Barker, A. J., Dal Maschio, M., and Baier, H. (2016).
   *Feeding State Modulates Behavioral Choice and Processing of Prey Stimuli
   in the Zebrafish Tectum.* Neuron 90, 596–608.
   [DOI: 10.1016/j.neuron.2016.03.014](https://doi.org/10.1016/j.neuron.2016.03.014).
2. Lagogiannis, K., Diana, G., and Meyer, M. P. (2020).
   *Learning steers the ontogeny of an efficient hunting sequence in zebrafish
   larvae.* eLife 9:e55119.
   [Article](https://elifesciences.org/articles/55119),
   [full-text PDF](https://elifesciences.org/articles/55119.pdf).
3. Malik, R., et al. (2025).
   *Dissecting Larval Zebrafish Hunting using Deep Reinforcement Learning
   Trained RNN Agents.* arXiv:2510.03699v1; the record links CCN 2026 proceedings.
   [Versioned paper](https://arxiv.org/html/2510.03699v1).
