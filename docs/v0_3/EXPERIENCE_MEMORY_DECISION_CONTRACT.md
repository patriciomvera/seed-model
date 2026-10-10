# Experience-memory-decision contract

**Status: historical design contract; v0.3 development stage CLOSED — 2026-10-10.**

The [canonical closure](V0_3_CLOSURE.md) records completed EXP-006 relative-action
evaluation and supplementary EXP-007 provenance limits. The proposed/stage
language below preserves decisions at their original stage; it is not pending
closure work or a frozen experimental protocol. Acquired values, updates, and
non-exploratory selection do not alone demonstrate learned-policy superiority.

The canonical provisional V03-H1–H4 record remains [the v0.3 design record](README.md). This document specifies an engineering mechanism, not a scientific conclusion about those hypotheses.

## Established S0 substrate

The proposed EXP-006 tracking, prediction, authority, and calibration boundary is defined in the
[expanded orientation contract](ORIENTATION_CONTRACT.md). EXP-006 Steps 1â€“5 now implement
opt-in reconstruction, tracking, one-step prediction, guidance, and lifetime timing. They can
change an inherited approach proposal, but they do not learn whether approaching, reorienting, or
waiting is useful. The action-learning extension below is proposed and does not alter this
implemented associative-memory contract.

S0 now has a complete environment-owned transition. Available static food is visible as local raycast geometry but remains outside the collision world. The transition activates due sources, constructs the local observation, selects an action, resolves movement/collision/contact, consumes each contacted source once, applies finite additive energy restoration after metabolic cost, and constructs the post-resolution observation. A consumed fixed-site source can deterministically reappear at a later transition start. Food identity, yield, availability, schedule, global pose, realized displacement, and observer accounting do not enter the controller.

The physical simulator holds global pose to resolve movement and contact; this does not make it an organism input. The controller receives only ordered binocular ray profiles, own energy and hunger, bounded ROM working state, its RNG, and retained acquired memory. The memory module itself accepts only rays, energy, a locally segmented candidate and issued action, then an energy change.

The opt-in navigation path additionally gives the organism completed body-frame motion, not simulator poses or observer records. It integrates ideal, collision-resolved translation and rotation into lifetime-owned orientation. Recovery uses only completed motion, bounded state, the issued command, and weakening; spatial return uses internal orientation plus one acquired anchor recorded only after a strictly positive lived energy consequence. Recovery preempts return, and ordinary avoidance/visible approach preempt return. Observer records retain proposal, executed authority, proposed associative key, and actual credited keys without becoming controller input.

## Causal order and reset semantics

```text
due activation → current local observation → ROM + prior retrieval → issue action
→ movement/contact/feeding/metabolism → energy consequence + next observation → one memory update
```

The consequence of a transition is unavailable to the action that produced it. The observation after resolution is distinct from the next transition's post-activation observation. Feeding preserves pose, ROM working state, acquired associations, trace, and counters. Birth creates empty ROM working state and empty acquired memory; lifetimes own independent immutable state snapshots. An exhausted final transition still receives its one completed update, but can issue no later action.

## First implemented candidate: bounded associative outcomes

`seed_model.associative_memory` is a small tabular candidate, not a model of biological memory. Its key contains fixed ordered pooling of both eyes plus candidate bearing, ray-measured distance, angular width, proposed directed approach command, and current energy. Each eye is split in order into four pools; each pool mean is clipped to 0–20 inherited ray-distance units and quantized into eight bins. Candidate bearing uses twelve bins over ±90°, distance eight bins over 0–20, width eight bins over 0–180°, directed turn twelve bins over ±90°, forward four bins over 0–1, and energy four bins over 0–1. Pooling includes the two angular edges. The representation uses no global normalization, world size, object ID, food yield, true target distance, pose, or simulator record.

The documented engineering configuration has capacity `K=16`, trace horizon `W=3`, trace decay `lambda=0.5`, learning rate `alpha=0.5`, and retention maximum age 12 completed transitions. These are fixed implementation values, not selected S0 parameters or an optimized memory budget.

Two explicit key formats are available. `scene_context_v1` remains the default, preserving configurations that omit the selector and the historical EXP-001 representation: ordered left/right pools followed by bearing, distance, width, turn, forward, and energy. With four pools per eye it has 14 integer fields, while its dimension remains configurable with pool count. `candidate_local_v1` contains exactly the same six candidate/action/energy fields, using the same ordering, units, clipping, and quantization, but omits pooled context. Both retain complete binocular observation and inherited segmentation for the ROM and candidate extraction. The format is selected for a lifetime through `AssociativeMemoryConfig.representation`; acquired state carries that identity and mismatched supplied state is rejected rather than reinterpreted.

Candidate-local reuse deliberately merges equal local bins from differing surroundings. This perceptual aliasing can aggregate consequences that should differ; no hidden identity or approximate matching repairs it here. The bounds are at most 16 logical entries (key, scalar value, update age) and three trace occurrences plus counters. They do not estimate Python overhead, computational work, or bodily energy.

For completed transition `t`, the observed bodily outcome is `r_t = energy_(t+1) - energy_t`. Every completed transition ages the trace; an issued approach appends its selected key at age zero. Occurrences older than `W-1` are discarded. Duplicate keys combine their `lambda^age` weights and normalize over all eligible occurrences to give `c_k`. Each distinct eligible key updates once:

```text
Q_k ← Q_k + alpha * c_k * (r_t - Q_k)
```

New entries start at zero. A trace-free transition makes no association update. An entry expires when its age since learning update exceeds the retention maximum; retrieval is neutral and never refreshes it. Before insertion, expired entries are removed. At capacity, the smallest `(last_update_transition, key)` is evicted; distinct credited keys update in sorted-key order. This defines deterministic ordering for expiry, duplicate credit, insertion, and eviction.

Logical retained state is entries (key, scalar value, update age), at most `W` trace occurrences, and scalar transition/query/update counters. There is no replay store, unbounded history, deduplication set, or index. Query/update counts are reported as engineering accounting, separate from logical storage and from computational work; no conversion to bodily energy is claimed.

## Authority boundary and matched control

The historical ROM is unchanged and remains a standalone reference. The new controller evaluates it first, retaining its mode hierarchy. Avoid executes unchanged. Persist and explore execute unchanged, including inherited random-walk draws. Only when the ROM selected approach does the controller enumerate visible compact segments using the inherited local segmentation. It scores each candidate association, chooses the greatest score, and breaks ties by inherited nearest compact selection followed by segment order. Unknown or expired associations score zero.

The selected candidate is converted to a command by the inherited directed-approach motor support. If it differs from the ROM target, the result is explicitly labeled an associative selection; its pursuit trace uses that selected cue and issued turn. Negative values cannot veto approach, create idling, disable feeding, alter body physics, or rewrite survival priorities. This opening neither learns places/routes nor chooses an out-of-sight target or abandonment of approach.

`AssociativeController(enabled=False)` is the matched memory-disabled condition. It uses the same ROM call, candidate enumeration, action generation, ties, body, sensing, and transition path, but returns neutral scores and retains neither associations nor a trace. With no effective evidence, the enabled controller returns the ROM action, mode, next working state, and RNG consumption exactly. Observer diagnostics may record ROM proposal, final action, source, scores, and applied update; they are never controller inputs.

## Proposed relative-motion action-learning extension

**Status: foundation implemented; controller integration remains proposed.** Step 6A installs the
typed `relative_motion_action_v1` representation and independent bounded acquired state. It does
not install a controller rule, a new motor combination, calibration, or an experiment. The current controller only
ranks visible candidates' approach proposals. This extension would instead compare alternative
actions for the same currently visible candidate, while preserving the current default path when
it is absent or disabled.

### Objective and component responsibilities

The objective is an organism that can acquire different action preferences in different perceived
relative-motion situations. It must not encode a rule such as “wait when a target approaches” or
otherwise hand-author the answer. Instinct supplies survival priorities and a functional initial
behavior; orientation supplies bounded self/world-relative estimates; acquired memory retains
consequences associated with perceptual situations and actually executed actions; action
selection retrieves those values; and motor control executes only physically permitted commands.

The relevant current perceptual situation may include a candidate's ray-measured range and
bearing, tracking correspondence/availability, body-frame estimated relative translation, range
rate, bearing rate, one-step prediction availability, and current energy. Each field is an
organism-accessible estimate with explicit unavailable categories, never true prey state or
observer metadata. Learned calibration of the estimate is a different capability: a velocity
gain can improve a forecast, but alone cannot represent separate preferences or select among
approach, reorientation, and wait.

Larval zebrafish hunting supplies a behavioral reference for examining visually guided action
sequences and experience-dependent coordination. In particular, Lagogiannis et al. (2020),
recorded in [the biological benchmark direction](BIOLOGICAL_BENCHMARK_DIRECTION.md), reports
experience-dependent changes in components of larval hunting and capture success. It does not
validate Seed, prescribe its sensing, timing, units, state categories, or waiting behavior. A
useful learned pause in this organism remains a hypothesis, not a biological finding or required
outcome.

### Minimal bounded mechanism

The recommended first mechanism is a third, explicitly versioned associative representation:
`relative_motion_action_v1`. It should reuse the existing bounded tabular storage, delayed-credit
arithmetic, expiry, deterministic eviction, and energy-delta reinforcement semantics only after
the representation boundary is implemented and independently reviewed. State must carry this
representation identity and reject `scene_context_v1`, `candidate_local_v1`, or any other
incompatible supplied state rather than reinterpreting entries.

### Implemented Step 6A API and encoding

`seed_model.relative_motion_memory` provides `RelativeMotionActionConfig`, immutable
`RelativeMotionActionState`, `new_relative_motion_action_state()`,
`relative_motion_action_key()`, `relative_motion_action_score()`, and
`complete_relative_motion_action_transition()`. Completion reuses the existing energy-delta
reward and normalized delayed-credit arithmetic: it ages the trace every completed transition
and appends only an optional actually executed eligible key. Retrieval never refreshes retention;
newborn states and earlier snapshots remain independent.

The key fields, in order, are candidate bearing, ray range, angular width; tracking
correspondence; prediction availability; motion availability; body-relative translation x/y,
range rate, bearing rate; energy; physical action category; and exact inherited turn and forward
support indices. Unknown motion has its own availability category and cannot alias measured zero
motion. Timestamps and ordinals validate only that all evidence belongs to one current observation;
they are not persistent identity or key fields.

Reference settings are capacity 16, trace horizon 3, decay 0.5, learning rate 0.5, and retention
age 12. Geometry retains the inherited 0--20 ray-distance scale with 8 distance and width bins
and 12 bearing bins. Step 6B replaces the asymmetric uniform motion bins with seven ordered
signed-neutral-magnitude categories per motion field: three negative magnitudes, observed rest,
and three positive magnitudes. Translation and range rate clip to +/-2 body-lengths per completed
transition and have a +/-0.025 measurement-resolution neutral band; bearing rate clips to +/-pi/2
radians per completed transition and has a +/-1 degree neutral band. Values outside neutral are
binned by absolute magnitude over the open resolution boundary through the clipped maximum.
This is a measurement encoding, not an action rule. Its format marker, magnitude count, and
neutral resolutions are in the encoding signature, so Step 6A states are incompatible and reject
rather than silently changing interpretation.

An action is a typed alternative plus an exact legal inherited motor command. Positive-forward
approach, zero-forward nonzero-turn reorientation, and zero-turn/zero-forward wait are
representable without selection logic. Distinct legal commands stay distinct; a zero-turn,
zero-forward reorientation intentionally has the same physical encoding as wait, avoiding a
contradictory label-only association. Earlier exclusions of waiting apply to the historical
controller and are superseded only for this proposed extension's representation boundary.

Acquired action values are learning in the limited engineering sense of retained, revisable
energy-consequence associations even if tracking calibration is unchanged or imperfect. They do
not by themselves choose an action or claim successful hunting.

### Implemented Step 6B standalone selector

`seed_model.relative_motion_selector.select_relative_motion_action()` accepts one current compact
candidate, its `VisualGuidanceInput`, current ray profiles, energy, action-memory state and
configuration, selector configuration, and caller-owned RNG. It validates the same reconstruction
and tracking provenance used by guidance before any selector RNG draw. A current observed, valid,
uniquely matched estimate and available consistent one-step prediction are eligible; initialized,
missing, ambiguous, replaced, or unavailable evidence returns an explicit fallback. Stationary
matched evidence remains eligible.

For an eligible candidate it prepares the inherited guidance-adjusted approach command (or the
unchanged inherited command), its zero-forward reorientation command, and zero-turn/zero-forward
wait. Exact duplicate physical commands are removed; zero-turn reorientation is canonicalized as
wait. Keys are constructed before values are retrieved. Greatest value wins; ties retain approach.
The reference exploration probability is 0.10. On eligible calls only, positive exploration first
draws `rng.random()` and, if below the probability, draws `rng.integers(n_unique_alternatives)`.
Disabled exploration and fallback consume no selector RNG. `frozen_values=True` runs the same
alternatives, tie rule, and exploration procedure with neutral scores and no acquired-value query.

The immutable result records eligibility, candidate transition/ordinal provenance, alternatives,
exact commands, keys, scores, selected key, exploration use, and returned memory state. It does
not append a trace or reinforce a value. Selection, controller/lifetime integration, final
authority arbitration, and completion after physical resolution remain separate steps.

### Implemented Step 6C lifetime integration

`moving_prey.new_lifetime(..., relative_motion_enabled=True)` activates the action-memory path
only when orientation, visual guidance/tracking, and an explicit `AssociativeController` are also
supplied. It owns separate relative-memory state and retains its memory/selector configurations
for that lifetime; birth creates a fresh state and feeding preserves it. Frozen selector values
retain the same alternatives and exploration procedure but do not query, trace, or update action
values.

The legacy controller still selects the visible candidate. After recovery and return have
preempted ordinary proposals, the relative selector is eligible only when that selected candidate
is the same current observation as the uniquely matched tracker evidence. A different selected
candidate is an ordinary fallback with no selector RNG draw. Recovery, avoidance, return, and
persist/explore do not invoke it. The exact selected command becomes the issued command and
updates pursuit state using its actual turn.

After physical resolution, adaptive relative memory completes once on every transition. It
appends a selected key only when that exact selector command survived final authority; otherwise
it only ages and may credit older trace occurrences. Legacy associative completion still runs
separately, but an overridden wait or reorientation cannot append the displaced legacy approach
key. An executed eligible approach may legitimately update both independently owned stores.
Diagnostics retain candidate/proposal attribution, selector result, relative update, authority,
and issued command outside organism inputs. These engineering checks demonstrate executable
credit and arbitration timing, not learned hunting success or a scientific comparison.

One key represents a quantized current candidate/action situation:

```text
relative_motion_action_v1 key =
  current local candidate geometry
  + current tracking/prediction availability category
  + quantized relative translation, range rate, and bearing rate when available
  + current energy category
  + proposed action category and its exact discrete command
```

Unavailable or ambiguous estimates use explicit categories; they must not be filled with zero
motion. The implementation may reuse current geometry/action/energy quantizers where their units
fit, but must version and declare all additional category/bound/bin choices. It must not encode
preferences through thresholds such as a particular approaching-rate-to-wait mapping. Reference
settings are implementation choices to freeze before evaluation, not biological measurements
copied into simulation units without a mapping.

For an eligible visible matched candidate, construct and key all alternatives before scoring:

1. The existing guidance-adjusted approach action.
2. A reorientation action using an existing legal discrete turn and zero forward translation.
3. A one-transition wait command with zero turn and zero forward translation.

Reorientation and wait are extensions to the prior motor contract. The initial selection can use
neutral values with deterministic ties favoring the inherited guided approach, preserving a
functional initial policy. A declared bounded exploration probability may choose among eligible
alternatives using the controller RNG only at this action-choice point; its draw order, action set,
and disabled-control behavior must be tested. Exploration is an opportunity to learn, not a
privileged rule favoring waiting.

After physical resolution, append exactly the key for the action actually issued under the final
authority to a bounded action trace. Use the existing internal energetic consequence
`energy_(t+1) - energy_t` as the initial reinforcement signal and the existing normalized
delayed-credit update form for eligible preceding approaches, reorientations, and waits. Do not
reward proximity, an expectation of capture, waiting, or pursuit merely because any was expected
to help. Contrary energetic evidence revises the relevant value through the same update rule.
Recovery, avoidance, and return overrides append no displaced alternative; they may still age and
credit prior eligible trace entries under the inherited rule. Feeding preserves action values and
trace within the life. Capacity, trace horizon, decay, learning rate, retention age, exploration
probability, availability categories, quantization bounds, and tie rules are required explicit
configuration parameters. Birth creates empty action-value state; expiry/forgetting and bounded
capacity follow the declared representation-specific configuration.

### Timing, fallback, and accounting

The proposed decision point is the installed pre-action boundary: due activation, current local
observation, reconstruction/tracking/prediction, alternative construction and scoring, then
existing authority arbitration. A chosen wait consumes one ordinary transition; the next
post-activation current observation supplies the next decision. Prey movement, contact, and
capture continue while waiting. The current metabolic cost is charged regardless of zero requested
translation, so the design makes no energy-saving claim. No extra observation, action, or update
is manufactured on terminal exhaustion.

When tracking is unavailable, ambiguous, or no longer refers to a current visible candidate, the
extension offers no new relative-motion alternatives and the installed approach fallback applies.
When the candidate disappears, existing persist/explore behavior applies. These fallbacks avoid
turning retained evidence into unseen-target pursuit.

### Later matched evaluation

A future evaluation must compare an adaptive `relative_motion_action_v1` organism with a matched
frozen-learning control using identical perceptual inputs, action set (including wait and
reorientation), initial policy, body/world physics, energy accounting, and opportunity to explore
alternatives. The frozen control may execute the same declared exploration schedule if needed to
separate altered experience from value updates; it must retain no adaptive action values. EXP-005
is a historical reference, not an evaluation case or source of selected trajectories.

Report capture outcomes, energy maintenance and survival; action choices conditioned on perceived
relative-motion categories; acquired values and their demonstrated influence on selections;
timing of pauses and later outcomes; and counterexamples, failures, and unsuccessful strategies.
Additional pauses or captures alone do not establish learning. Waiting need not emerge, and
adaptive values need not improve performance. Claims require the auditable chain from permitted
perception through acquired state and executed action to matched outcomes.

### Small implementation sequence

1. **Implemented in Step 6A:** define and unit-test `relative_motion_action_v1` key validation,
   state-version rejection, and bounded trace/update behavior independently of the controller.
2. **Partly implemented in Step 6B:** standalone alternative construction, value selection, and
   exploration are available; issued-action-only credit behind a disabled-by-default controller
   option remains pending.
3. Integrate passive diagnostics and lifecycle checks for wait, reorientation, authority override,
   feeding, reset, and terminal handling.
4. Freeze declared settings and create a separate prospective matched evaluation protocol.

## Engineering verification and future boundary

Focused deterministic checks cover historical key outputs and default selection, neutral action/mode/state/RNG equivalence for both formats, acquisition, retained positive retrieval, permitted action influence, cross-context candidate-local reuse, historical exact-key miss, aliasing, contrary revision, later favorable revision, delay credit, bounded storage, expiry, eviction, reset, terminal update, and a normal S0 energy path. The executed-history revision fixture supplies every completion with the immediately preceding controller-selected key and its returned state; fixed-input probes only inspect those acquired histories. A controller validates supplied state representation before the ROM call or any branch, including disabled and non-approach paths. These controlled probes establish mechanism behavior only. A negative estimate is experienced net energy change under the credit rule, not a food label; unknown zero is not learned positive evidence; expiration is not evidence that a relation became false.

The next scientific step is a prospective comparison of both representations and their matched disabled controls in one declared S0 condition, with fresh evaluation cases, genuinely disjoint smoke cases, configuration provenance, outcomes, and analysis. It must address the survival ceiling while preserving EXP-001's original endpoint and report. Changes in scarcity, retention, capacity, authority, or food quality remain separately declared interventions.

## What remains open

Uniform-food S0 does not establish a useful learned food preference: fixed regular food surfaces can alias perceptually, and equal yields remove the proposed quality distinction. Finite delayed credit is an engineering rule, not causal attribution to a food item. The first implementation does not establish survival improvement, navigation, food recognition, latent equivalence, or any V03-H1–H4 result.

Pending work includes a controlled S0 comparison with a perceptible decision opportunity, independent lifetimes, declared outcome measures and scope limits; scientific protocol and held-out comparison; calibrated memory costs; predictor/integrator and real encoder validation; other memory families; broader search authority; and S1–S3 execution.
