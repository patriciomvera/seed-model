# Experience-memory-decision contract

**Status: DESIGN DRAFT — implemented first associative candidate; not a frozen experimental protocol.**

The canonical provisional V03-H1–H4 record remains [the v0.3 design record](README.md). This document specifies an engineering mechanism, not a scientific conclusion about those hypotheses.

## Established S0 substrate

The proposed EXP-006 tracking, prediction, authority, and calibration boundary is defined in the
[expanded orientation contract](ORIENTATION_CONTRACT.md); it does not alter this implemented
associative-memory contract.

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

## Engineering verification and future boundary

Focused deterministic checks cover historical key outputs and default selection, neutral action/mode/state/RNG equivalence for both formats, acquisition, retained positive retrieval, permitted action influence, cross-context candidate-local reuse, historical exact-key miss, aliasing, contrary revision, later favorable revision, delay credit, bounded storage, expiry, eviction, reset, terminal update, and a normal S0 energy path. The executed-history revision fixture supplies every completion with the immediately preceding controller-selected key and its returned state; fixed-input probes only inspect those acquired histories. A controller validates supplied state representation before the ROM call or any branch, including disabled and non-approach paths. These controlled probes establish mechanism behavior only. A negative estimate is experienced net energy change under the credit rule, not a food label; unknown zero is not learned positive evidence; expiration is not evidence that a relation became false.

The next scientific step is a prospective comparison of both representations and their matched disabled controls in one declared S0 condition, with fresh evaluation cases, genuinely disjoint smoke cases, configuration provenance, outcomes, and analysis. It must address the survival ceiling while preserving EXP-001's original endpoint and report. Changes in scarcity, retention, capacity, authority, or food quality remain separately declared interventions.

## What remains open

Uniform-food S0 does not establish a useful learned food preference: fixed regular food surfaces can alias perceptually, and equal yields remove the proposed quality distinction. Finite delayed credit is an engineering rule, not causal attribution to a food item. The first implementation does not establish survival improvement, navigation, food recognition, latent equivalence, or any V03-H1–H4 result.

Pending work includes a controlled S0 comparison with a perceptible decision opportunity, independent lifetimes, declared outcome measures and scope limits; scientific protocol and held-out comparison; calibrated memory costs; predictor/integrator and real encoder validation; other memory families; broader search authority; and S1–S3 execution.
