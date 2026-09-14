# Experience-memory-decision contract

**Status: DESIGN DRAFT — proposed interfaces and candidate mechanisms; not a frozen experimental protocol.**

This document defines a narrow implementation boundary for a later v0.3 task. The canonical V03-H1–H4 hypotheses remain in [the v0.3 design record](README.md); they are not duplicated or operationalized here.

## Status of the substrate

| Area | Existing implementation | Missing integration |
|---|---|---|
| Body and local sensing | Geometry, collision, rays, rendering, preprocessing, and the local ROM exist. Controller inputs are energy, ordered ray profiles, ROM working state, and RNG. | None for isolated decision tests. |
| Food perception | `Food` is a physical disc. | Food is not added to a v0.3 raycast world, so its geometry is not in local observations. |
| Movement and contact | Movement/collision and `is_contacting()` exist separately. | No v0.3 step composes movement followed by contact resolution. |
| Feeding and consumption | `resolve_feeding()` can restore energy for a supplied contact. | No consumed state or one-time-consumption rule exists. |
| Continuing life | Feeding preserves physical pose and ROM working state when manually resolved. | This behavior is not in a transition loop. |
| Transition loop | None. | Build and test the causal order below before memory integration. |

The historical v0.2 innate loop composed perception, movement, contact, consumption, successor activation, and continuing life. It is a reference, not a v0.3 dependency or an authorization to copy campaign behavior.

## Static-foraging implementation update

The S0 engineering foundation now implements one environment-owned transition: available food is visual-only polygon geometry in the raycast world; the same food remains absent from the collision world; the existing body moves and collides against the base world; all simultaneous eligible food contacts are consumed in declared tuple order; and the next local observation is formed after consumption. Food identifiers, yields, availability, reappearance timing, global pose, realized displacement, and observer accounting remain outside controller input.

Static feeding charges the configured metabolic cost, then applies the sum of offered contacted food energy and clamps to the inherited reserve bounds. Exhaustion is decided after that complete resolution, so a nearly depleted body may be rescued by food reached during the transition. This is intentionally distinct from the historical v0.2 restore-to-full feeding rule; no behavioral equivalence is claimed. Reappearance is optional, deterministic, and occurs only at the start of a later transition, never again in the consuming transition.

The current static foundation still has no acquired memory, selector arbitration, predictor or integrator, moving-world implementation, real encoder validation, or scientific comparison.

## Proposed causal order and information boundary

```text
local observation + bodily state + retrieval
    -> select and issue action
    -> simulator resolves motion, contact, consumption, and energy
    -> next local observation + bodily consequence
    -> bounded memory update from the completed transition
```

A consequence after an action cannot alter that same action retroactively. Memory update is last; retrieval at time *t* may use only memory written before selection at time *t*.

| Field | Meaning and producer | Organism access | Lifetime | Budget treatment |
|---|---|---|---|---|
| `observation_t` | Ordered raw binocular ray profiles from raycasting. | Yes, transient. | One transition unless explicitly retained. | Count only a declared stored representation. |
| `energy_t` / hunger | Own scalar bodily state. | Yes. | Persists within life. | Not memory unless a candidate stores a consequence scalar. |
| `instinct_state_t` | ROM mode, self-relative trace, and age. | ROM only. | Bounded; reset at birth. | Excluded from acquired-memory capacity. |
| retrieval | Candidate-specific result from earlier permitted transitions. | Proposed selector only. | Until replacement/forgetting or birth reset. | Include entries, learned parameters, indexes, and eligibility traces. |
| issued action | Copy of selected turn/forward command. | Yes. | One transition. | Count only if retained. |
| realized displacement | Pose difference from simulator coordinates, collision, and weakening. | No; this is not current proprioception. | Simulator/observer record. | Forbidden memory input absent a new sensory design. |
| contact consequence | Simulator's geometric verdict. | Energy change is visible next step; no contact label is proposed by default. | One transition. | Energy delta may be stored; food identity is forbidden. |
| `observation_t+1`, `energy_t+1` | Produced after resolution. | Yes at next decision. | Current state. | May complete the prior transition update. |

Global pose, food identity, schedules, target distance, world layout, future observations, realized displacement, and observer records remain outside memory input. An issued command is not evidence of realized movement.

## Worked opportunity, not a protocol

The current baseline has no identifiable food-learning opportunity: food is absent from local observations and every contact restores the same full energy. It cannot support an inference that an organism learned to choose one source over another.

The smallest proposed extension is two anonymous resource surface families that yield reliably distinct local ray-geometry patterns. Contact with one family produces a different bodily energy change from contact with the other; no source ID, coordinate, or contact label is forwarded. This is an environment change, not baseline behavior, and introduces a resource-quality manipulation that must later be justified and matched.

Worked situation: two organisms face the same two distinguishable compact profiles at the same energy. One previously approached profile A and later observed an energy increase; the other approached A and observed no or a smaller increase. Their current perception and body state match, but permitted histories differ. Remembering the relation could alter which legal approach action is selected. This cannot identify visually indistinguishable individual sources, and the present code does not establish discriminability. It is a design example, not an experiment.

## Candidate mechanisms

### A. Bounded associative memory

| Aspect | Proposed design |
|---|---|
| Stored content | Compact relation between a declared local observation representation, optionally issued action, and later energy delta. Never pose, labels, schedules, or realized displacement. |
| Acquisition and credit | Write after a completed transition. For delay, retain a bounded eligibility trace of recent permitted observation/action pairs and assign energy change only within that finite trace. |
| Retrieval and influence | Current observation and energy query the relation; the result may score or bias existing legal actions. |
| Update and forgetting | Declared bounded replacement, merge, or decay rule; exact rule remains open. |
| Capacity | Account separately for parameters, entries, traces, and lookup indexes. No capacity value is selected. |
| Strengths and failures | Fits current ray/energy signals; fails with ambiguous cues, excessive delay, or a disposition that already fixes action. |
| Precedent | The v0.2 food-memory probe retained episode-level value-learning material, changed update frequency, and did not demonstrate useful behavioral coupling. |

### B. Bounded episodic memory

| Aspect | Proposed design |
|---|---|
| Stored content | Limited completed transitions or declared short sequences: observation representation, issued action, energy before/after, and temporal order. |
| Acquisition and credit | Append completed bounded events. Associate delay only within the finite stored sequence, never an unlimited history. |
| Retrieval and influence | Query from current observation and energy; a bounded similar episode may inform scores over existing actions. |
| Update and forgetting | Fixed collection with declared replacement; temporal indexes are retained state. |
| Capacity | Account for event fields, sequence length, retrieval index, temporary query representation, and learned similarity parameters. |
| Strengths and failures | Preserves context and delay; needs a defensible representation and can retrieve irrelevant episodes or hide an unbounded index. |
| Precedent | The historical one-slot food-memory condition retained feeding episodes for learning replay, not controller-facing retrieval. |

**Provisional recommendation: candidate A.** The substrate supplies local rays, issued actions, and energy deltas but no episode abstraction, predictor, or proprioception. A bounded association therefore has the smaller first implementation surface. This is not a claim of biological equivalence, general superiority, or expected utility.

## Proposed action authority

The inherited ROM remains an unchanged reference variant whose action owns execution. A distinct future memory condition could use this path:

1. Innate survival priority remains energy maintenance.
2. The ROM supplies local behavioral dispositions and an action proposal.
3. Retrieval supplies information from permitted history.
4. A newly declared selector chooses among the same legal discrete actions using both inputs.
5. Energy weakening and collision resolution constrain the issued action physically.

Memory may alter selection among legal turn/forward actions. It may not alter morphology, collision, energy accounting, food geometry, source succession, or inject a global target. No unconditional ROM veto is proposed yet: avoidance could block learned approach to a compact cue, and approach could block learned caution. Whether a safety disposition must veto selection is a scientific decision, not inherited behavior. An action difference demonstrates influence, not improvement.

## Comparison, accounting, and resets

The no-acquired-memory reference retains declared ROM working state; it is not stateless. Comparators must hold body, perception, action support, environment resolver, and unrelated learning components constant. A changed selector or update schedule is itself a condition, not a memory effect. Matched external conditions do not imply identical experience because decisions alter trajectories and encounters.

Account separately for retained content and learned parameters; temporary traces and retrieval indexes; queries and updates; computational work; and simulated bodily energy if a memory cost is later designed. Bytes, elapsed time, and operation counts are not biological energy. No conversion coefficient or combined score is proposed.

Acquired memory is proposed to persist only within one organism lifetime and reset at birth. It does not cross independent organisms without a separate inheritance design.

## Next boundary

Before a memory algorithm, implement the smallest environment-owned transition resolver: render an active anonymous food surface into local rays, issue one existing action, resolve movement, resolve one contact exactly once, mark consumption, update energy, and obtain the next observation. Engineering checks must cover causal ordering, one-time consumption, continuing life, bounded storage, retrieval-caused action change, identical no-memory decision machinery, and absence of privileged inputs. Resource quality, representation, credit window, replacement, selector authority, costs, and scientific comparisons remain unresolved.
