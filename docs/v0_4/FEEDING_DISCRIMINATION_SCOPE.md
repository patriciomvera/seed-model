# Feeding discrimination: observed limitation and development scope

**Date:** 2026-10-17 (America/Santiago)  
**Status:** Discussion and scope decision following inspection of EXP-003.
The analysis remains open. This note selects no new implementation or experiment
and does not close EXP-003 analysis or v0.4.

## The limitation we are recording

While inspecting the two-added-obstacle animation on 2026-10-12, Patricio Vera
noticed recurrent approaches that looked like attempts to eat the inert objects.
On 2026-10-17, he connected this observation to the food/non-food discrimination
question left open at the end of v0.3.

The working description is **recurrent approach to inert objects, compatible
with functional confusion between food and obstacles**. The obstacles cannot
be consumed and supply no energy. The description concerns behavior visible
to an observer; it does not establish an ingestion attempt, an internal food
classification, or a learned habit.

The [EXP-003 results](../../v0_4/experiments/exp_003_food_value_obstacles/RESULTS.md)
already report obstacle-directed displacement during visual exposure. Those
measurements do not identify intended targets, and nearby blocked motion is not
verified contact with a particular obstacle. Repetition alone also does not
show that learning caused the repetition. The mechanism remains unresolved.

## Why perception, consequences, and behavioral authority are separate questions

The organism used in this comparison receives geometric binocular signals.
It has no taste, odor, or texture channel. Adding a texture to the observer's
rendering alone would therefore supply no new information to the organism.
Food and obstacles differ in several physical respects, but useful discrimination
depends on what the body can sense and the controller can retain and use.

Code inspection identifies a second constraint. The
[associative selector](https://github.com/patriciomvera/seed-world-model/blob/162f4e40a280063b76afd839c2660364877dc25e/v0_4/reference/memory_controller.py)
ranks compact candidates only after the instinct selects approach mode.
It cannot independently reject every candidate. With one candidate, a negative
learned score alone does not remove that candidate from selection.

The [executed configuration](https://github.com/patriciomvera/seed-world-model/blob/162f4e40a280063b76afd839c2660364877dc25e/v0_4/experiments/exp_003_food_value_obstacles/config.json)
uses a three-transition credit trace and a maximum association age of 12
transitions since the last update. These limits concern the bounded associative
memory, not every stateful mechanism: recovery and the food-place anchor are
separate components. They should not be described as durable knowledge of an
object's edibility.

These are verified architectural constraints, not a demonstrated causal
explanation of every observed return. A future change might concern sensory
information, memory, or the authority to disengage; adding another sense alone
does not guarantee a changed behavior.

## Agreed development boundary

**The priority is a functional minimal laboratory that can be released and
iterated. Exhaustively testing every feeding hypothesis is not a prerequisite
for progress.**

A practical direction for a future feeding improvement is to support food
acquisition and disengagement from unproductive interactions in a declared
world profile. Choose the smallest coherent mechanism needed for that function,
verify the claimed behavior, document its limitations, and continue development.
This is a development direction, not a new success criterion retroactively
applied to EXP-003 or a guarantee that every organism survives.

Complete food recognition, detailed oral mechanics, and a general account of
feeding are outside the immediate scope. Learning how to open a clam is an
example of a specialized future experiment, not a requirement for this phase.
The current analysis can report its limits without resolving them all. The
questions below are optional research directions, not a release checklist.

No particular sensory addition, aversion rule, memory extension, or arbitration
change has been selected. Local contact feedback was discussed as one possible
small extension; that discussion is not an implementation handoff.

## Questions preserved for later work

| Area | Question or capability to revisit |
|---|---|
| Sensory access | Which visual, chemical, or tactile properties are available at a distance or only during contact? Can they distinguish otherwise ambiguous objects? |
| Immediate response and bodily consequence | How should attraction, rejection, energetic benefit, and damage differ? An attractive object need not be nutritious; an unpleasant one may still provide energy. |
| Mechanical accessibility | Can an encountered object be ingested or manipulated? Hardness, shells, spines, and other defenses introduce distinct capabilities and costs. |
| Experience and behavioral control | What is retained across encounters, how are consequences associated with earlier actions, and can experience suppress an otherwise installed approach? |
| Needs and context | How might hunger and encounter history change acceptance, exploration, or persistence under a specified organism profile? |

A transition without energy gain is not by itself evidence of harmful or
inedible material: an organism pursuing edible prey may not yet have reached
it. Likewise, an installed rejection from the first encounter and a response
that changes with experience are different mechanisms. Future work can make
that distinction without requiring an exhaustive study of every alternative.

## Biological motivation, not a replication claim

Feeding can combine initial dispositions, multiple sensory signals, and
experience. Boyer, Ernest, and Rosa (2013) observed early aversion to bitter and
acidic substances in zebrafish and increased acceptance when bitterness was
repeatedly paired with food. De Araujo et al. (2008) showed that mice lacking
sweet-taste transduction could develop sucrose preferences through caloric
consequences. These studies motivate separating sensory appeal, nutritional
consequence, and acquired response; they do not validate Seed's present behavior
as the same biological mechanism.

- Boyer et al. (2013), *Egr-1 induction provides a genetic response to food
  aversion in zebrafish*. [Article](https://doi.org/10.3389/fnbeh.2013.00051).
- De Araujo et al. (2008), *Food Reward in the Absence of Taste Receptor
  Signaling*. [Article](https://doi.org/10.1016/j.neuron.2008.01.032).

## How to return to this topic

Revisit an item when a concrete experiment or product capability needs it.
Record the chosen simplification and expected function before implementing it;
keep verification proportionate to that claim. Remaining questions can stay
documented across releases.

This fits the [Seed 1.0 direction](../PROJECT_EVOLUTION.md): the environment
defines properties, sensors determine organism access, and the controller uses
internal state and experience to act. Specialized modules may later add detail.
This documentation changes no organism, resources, geometry, sealed execution
record, results, or historical protocol and starts no new simulations.

## Subsequent decision — 2026-10-17

Following the discussion recorded above, the author selected a bounded
environment-only experiment and requested the
[EXP-004 implementation/execution handoff](CONTACT_COST_CODEX_HANDOFF.md).
This later decision selects a local contact energy cost, delivered through the
existing bodily energy update, with a matched zero-cost condition. The organism,
sensory channels, memory and decision authority remain unchanged.

The new handoff supplies the prospective choices and fixed workload. It does
not turn the deferred questions into a checklist, establish learned rejection,
or resolve the current analysis by assumption. Further controller or sensory
changes remain separate future decisions. The earlier scope discussion above
is preserved as the record that preceded this selection.

## Functional closure required before migration — 2026-10-18 (America/Santiago)

The author subsequently made functional feeding a dependency that must be
resolved within v0.4 before feeding-dependent migration experiments. The
[prospective design registration](FEEDING_CONDITIONING_PREREGISTRATION.md)
requires evidence of favorable and unfavorable learning together with autonomous
feeding adequacy. Failure or inconclusive evidence keeps that dependency open
and migration blocked; it does not permit changing the criteria after results.

This tightens the development priority recorded above without requiring complete
food recognition, extra senses or specialized handling. The individual assay,
controls, numerical closure thresholds and analysis must be frozen before new
evaluation. The initial single-organism test does not clear the separate pair
blocking limitation for group migration. Earlier notes and sealed records retain
their historical scope.
