# V0.2 — Scope, Limits, and Exit Criterion (Guiding Document)

**Status:** **Pre-registration-facing scope document — NOT a pre-registration, NOT a
result, NOT a prediction.** It fixes what v0.2 *is and is not*, the phase ordering, and the
anti-confound method carried from v0.1. It does **not** state hypotheses about outcomes,
does **not** fix thresholds (those require data-independent reasoning or calibration data
that will never enter confirmation), and does **not** pre-decide the open
design contracts. This document is written **before** any v0.2 code so the boundary and the
controls are settled in advance; the numbers and the confirmatory hypothesis are settled
**by evidence**, later.

**Where this sits.** `PREREGISTRATION.md` (v0.1) is frozen and unchanged by this document.
`V0_1_CLOSING.md` records what v0.1 taught. **This document holds the v0.2 boundary and
plan**; a separate, later `PREREGISTRATION.md` for v0.2 will hold the frozen confirmatory
claim — and only once Phase 3-D has shown, on discovery-only data, which axis carries signal
(the central v0.1 lesson: do not operationalize a hypothesis on a guessed axis).
`PROTOCOL.md`/`FRAMING.md` hold
north-star and positioning; `INSTINCT.md`/`PROBES.md` hold the standing method law that
v0.2 inherits without amendment.

**Discipline (the one this document exists to enforce).** *Evidence guides; speculation is
fuel, not finding.* What is decided here without data is **scope** and **anti-confound
method** — these are design commitments, not predictions. Everything that is an empirical
question — where signal lives, whether binocularity helps, how the causes interact — is
left as a **measurement to run**, not a claim to defend. No entry in this document predicts
an outcome.

---

## 2026-07-20 — Canonical roadmap (post-v0.1), and the numbering fix

The moving-world milestone migrated from v0.3 to v0.2 *de facto* between the 07-14 freeze
and `V0_1_CLOSING.md` (07-19) without a recorded amendment, while `PROTOCOL.md`,
`INSTINCT.md`, and `PREREGISTRATION.md` §1.1 still carry the old numbering. This is a silent
change, and the program's discipline forbids silent changes. It is resolved here and
recorded as an append-only amendment to `PREREGISTRATION.md` §14 (see the paste-ready entry
delivered alongside this document). **This document is canonical for the post-v0.1 roadmap
from 2026-07-20.**

| Milestone | Content |
|---|---|
| **v0.1** | Monocular self-prediction, static world. **Closed** (`V0_1_CLOSING.md`). |
| **v0.2** | Binocular sensory morphology **+** autonomous world dynamics. |
| **v0.3** | Homeostatic need **+** mortality **+** learned policy. |
| **v0.4** | Second agent. |
| **Lexical-tier transfer** | Future, **unnumbered**, pending perceptual content able to carry identity/category (v0.2 stays distance-only, so the premise that enabled the original "v0.2 = lexical tiers" is not present). |

This alters **nothing** in v0.1's frozen design, verdict, or artifacts. §1.1's frozen text
is not edited (it cannot be); it is superseded prospectively for v0.2+ by the appended
amendment.

---

## 2026-07-20 — The scope cut: v0.2 changes the world and the sensory body, not the agent's interior

> **v0.2 = the world begins to move, and the seed faces it through a binocular Umwelt.**
> **v0.3 = the agent acquires need, mortality, and a learned policy.**

The agent in v0.2 has no interior motivation: it still explores by an unbiased policy
(random walk, or minimally momentum-correlated — see method note below), reads through the
same frozen DINOv2-small seed, and carries no goal, reward, need, or planner. What changes
is (a) the **world** (objects now move on their own) and (b) the **sensory body** (two
displaced eyes instead of one). Both are properties of *what the agent is and what it
faces* — not of what it wants. Interiority is v0.3.

### In scope

- **Autonomous world dynamics.** Objects that move independently of the agent's action —
  the first perceptual change the agent's own action cannot fully account for. This is the
  central novelty and the functional occasion for a self/world boundary.
- **Binocular morphology on distance profiles.** Two laterally-displaced raycast strips,
  each read through the shared frozen encoder. Retained as *constitutive of the v0.2 agent*,
  not as an optional optimization; monocular remains as historical/experimental control.
- **The extended forward model.** Same frozen encoder (hash-verified bit-identical); fusion
  of the two eyes lives in the **learned** model, never in the encoder.
- **Probes that v0.2 first makes admissible:** P03 (residual-cause) and P02 (surprise),
  per `PROBES.md` — now meaningful because non-self-caused change exists.

### Out of scope (with the reason, not just the label)

- **Need / mortality / learned policy → v0.3.** They change the *learning paradigm* (from
  self-supervised prediction to something with valence and selection), introduce an
  objective, and require new machinery (interoceptive state, terminal condition, policy).
  Bundling them with the experiment that must demonstrate individuation *cleanly* imports
  exactly the confound the program refuses elsewhere.
- **Curiosity / novelty-seeking policy → deferred.** Not for cost — because `PROTOCOL.md`
  (2026-07-03) already warns that a motivated policy changes the **sampling distribution**
  and moves the tail metrics "for reasons that have nothing to do with the geometry." A
  motivated policy would confound the individuation measurement. v0.2 keeps an unbiased
  policy so the measurement stays comparable to v0.1.
- **Planning / MPC, second agent, lexical tiers → later**, per the roadmap above.
- **Genuine emergence of binocular depth → not claimed in v0.2.** Each raycast already
  delivers metric distance, so v0.2 studies *binocular morphology over distance profiles*,
  named precisely. A depth-emergence claim would require a retina that withholds metric
  distance; recorded here so it cannot be back-dated into a v0.2 result.

---

## 2026-07-20 — Phased workflow: established before explained

v0.2 introduces two novelties (a new body, a moving world). They **never enter together
without a control between them.** The phase ordering is the direct application of v0.1's
establish-before-explain discipline — the same discipline whose absence would have built
the predictor on the `near_object × rotation` artifact.

**Phase 1 — Morphological establishment (static world, no autonomous objects).**
Characterize the binocular body *before* anything moves. This is **characterization, not
hypothesis**: measure how the body behaves; predict no outcome. Pre-committed conditions,
identical poses and actions across conditions, shared frozen encoder per eye:

| Condition | What it isolates |
|---|---|
| One eye | v0.1 reference |
| Two eyes, separation 0 | Doubling of dimensions / capacity, absent any parallax |
| Two eyes, separated | Information attributable to binocular morphology |
| Left/right ablation | Genuine dependence on both eyes |
| Misaligned eye pairs | Dependence on valid binocular correspondence |

The characterization sweeps **interocular separation × FOV × resolution**. The morphology is
**frozen before Phase 3-D** — the configuration is fixed on Phase-1 evidence, never
retrospectively selected to flatter a dynamic-world result. Phase 1 is where the *binocular
contract* (below) is settled by measurement.

**Phase 2 — Self re-establishment (morphology frozen, world still static).** A **gate**, not
a hypothesis, and not a re-run of H1. It asks only: does the new body preserve the self-half
established in v0.1? Ego-conditioned prediction generalizes; action remains load-bearing; the
second eye has not destroyed the v0.1 capacity; matched-eye and parameter-capacity controls
rule out that any change is merely from doubled dimensions. Pass/fail admissibility, checked
before the moving world is introduced.

**Phase 3-D — Dynamic-world discovery (morphology and self both established).** Only now do
autonomous objects appear. Using calibration and validation layouts only, matched dynamic
vs. static transitions under the same pose, action, and initial geometry are examined with
the **causal 2×2 factorial** below. Phase 3-D determines which axis and stratification, if
any, are fit to become a confirmatory claim. It cannot confirm that claim.

**Freeze — Discovery/confirmation firewall.** After Phase 3-D, the confirmatory axis,
direction (if directional), effect-size threshold, admissibility gates, regime definition,
and mechanical decision table are frozen in the v0.2 pre-registration. No transition,
layout, trajectory, seed, or paired counterfactual used to select any of them may enter the
confirmatory evaluation.

**Phase 3-C — Dynamic-world confirmation.** The locked test split is opened exactly once
after the freeze. Only the frozen analysis is evaluated; all three factorial quantities are
still reported, but the verdict is emitted solely by the frozen decision table. Exploratory
follow-ups after test opening are labelled as such and cannot alter the verdict.

```
v0.1: monocular + static
  └─> v0.2-M: binocular + static  ──(freeze morphology)──> Phase 3-D: discovery
                                                              └─> freeze preregistration
                                                                    └─> Phase 3-C: one test pass
```

---

## 2026-07-20 — The Phase-3 measurement instrument (a factorial, not a predicted dissociation)

An earlier proposal framed the test as a double dissociation requiring the exogenous
residual to be **action-invariant**. That is rejected as too strong, and rejecting it is
itself the v0.1 lesson applied: an object's trajectory is independent of the action in
**world coordinates**, but its *perceptual consequence is not* — the agent's motion changes
the object's range, retinal position, occlusion state, and binocular disparity. Requiring
perfect additive separability would smuggle a guessed-clean expectation back onto the wrong
axis, exactly as PSS did in v0.1.

The instrument is a causal factorial (correct action vs. shuffled action × static object vs.
moving object), from which **three quantities are measured and reported separately** — never
collapsed into one ratio:

- **Δ_self** = E(static, shuffled) − E(static, correct): whether knowing one's own action
  still matters (v0.1's ADI, preserved).
- **Δ_world** = E(moving, correct) − E(static, correct): change the correct action does not
  account for.
- **I** = [E(moving, shuffled) − E(moving, correct)] − [E(static, shuffled) − E(static,
  correct)]: how much the two causes are **entangled** within this sensory body.

These are **measurements with no pre-registered direction in this document.** A large **I**
is not, by itself, a refutation of the self/world boundary; it may be evidence that the
sensory body makes the two causes' local perceptual effects inseparable — which is a finding
about the Umwelt, not a failure. The registered confirmatory reading (if any) is fixed in the
v0.2 pre-registration **after Phase 3-D discovery data reveal which axis carries signal**,
and evaluated once on disjoint held-out data in Phase 3-C.

**One anti-confound control, method not prediction.** The v0.1 pose regimes are retained as
**agent-view regimes** only. They must not be silently reassigned to an object's destination.
Δ_world is additionally reported by a new **exogenous-transition regime**, computed by the
evaluator from each matched static/dynamic pair: no visible effect; same-ray range change;
lateral sweep; occlusion entry/exit; visible-surface change; and object–boundary interaction.
The exact mutually-exclusive classifier and precedence rules are frozen before Phase 3-C.
Neither regime label is provided to the agent. This prevents "the object entered an
intrinsically hard configuration" from masquerading as "exogenous motion per se is the
signal" without changing what the agent can perceive.

---

## 2026-07-20 — Method carried from v0.1 (controls, not predictions)

Each item below is a **decision made now without data**, because each is an anti-confound
method, not an empirical claim:

- **CIs, never point estimates**, as the unit of evidence (the `n=3` outlier that misled the
  substrate phase dies the moment an interval is required).
- **Identical-pose / matched-condition anti-confounds** across every comparison, so like is
  compared with like.
- **Angular-resolution matching across conditions** — the specific control that collapsed the
  `near_object × rotation` effect from ~3× to ~1×. Binocularity re-enters the near-field
  regime with **two** angular-sampling morphologies plus their interaction, so Phase 1 must
  carry this antidote or an aliasing artifact will wear the face of "depth information."
- **Fusion after the frozen encoder** — DINOv2 applied per eye (two 384-d CLS); fusion lives
  in the learned model. **No hand-computed disparity channel** may be injected — that would
  hard-code the very structure we want to observe (`INSTINCT.md` Gate 1). The claim is
  deliberately narrow: the learned weights may exploit relations between the two latents;
  binocularity itself is not emergent. Two eyes, their separation and orientation,
  synchronous sampling, left/right ordering, the shared encoder, and the fusion architecture
  are all inherited or hard-coded.
- **Locality (Gate 2, `INSTINCT.md`).** Two eyes remain first-person: each eye reads only its
  own strip; fusion uses the two local strips plus the interocular separation, which is a
  constant the agent is born with (the only scaling Gate 2 permits). Passes.
- **Held-out at the layout/trajectory unit**; no near-duplicate transitions straddling the
  split (`PREREGISTRATION.md` §7 discipline).
- **Report conditioned on the policy** (`PROTOCOL.md`): any result is a property of the
  agent–world interaction under the stated policy, not of the world alone.

### Predictor contract: detection before accommodation

Phase 2 produces **`f_self`**, trained only in the binocular static world. Its weights are
frozen before Phase 3-D and never updated on autonomous motion. Evaluating `f_self` on
matched static/dynamic pairs asks whether change outside the learned reafferent model is
detectable. This frozen-model reading is the primary source of the Phase-3 factorial errors.

An optional **`f_dynamic`** may subsequently be trained under a separately frozen protocol
on dynamic-world training data. It addresses a different question: whether regularities in
initially exogenous change can later be learned. Its results are secondary and cannot replace,
retroactively redefine, or tune the `f_self` confirmatory analysis. Reporting both prevents
adaptation to world dynamics from being mistaken for detection of non-self change, and
prevents forgetting of the self component from being mistaken for learning the world.

### Temporal observability limit

Binocularity supplies simultaneous multi-vantage geometry; it does not supply temporal
velocity. From one binocular observation plus the current action, an object's autonomous
velocity may be hidden and its next state may be irreducibly uncertain. Therefore a
world-motion residual can reflect genuine partial observability rather than predictor
failure. v0.2 does not claim trajectory prediction from unobservable state. Adding frame
history, recurrence, or memory is a separate registered design change and may not be
introduced after inspecting confirmatory results.

**Decomposing the world residual (connects `f_dynamic` and the observability limit).** The
two contracts above jointly partition the exogenous residual, and must be read together so
neither is over-claimed:

- **`f_self` error on matched dynamic pairs** = *detection* of non-self change (the primary
  reading).
- **`f_self` − `f_dynamic`** = the exogenous regularity that *is* learnable from dynamics
  training but was absent from the reafferent model.
- **`f_dynamic` residual floor** = what remains unpredictable even after training on the
  dynamics — the component irreducible from a single observation (the observability limit
  above), plus noise.

The load-bearing consequence: if `f_dynamic` does **not** improve over `f_self`, that is
consistent with **two distinct situations** — no learnable exogenous regularity, or a
regularity that is simply not recoverable from one observation. v0.2 cannot tell them apart
without the separately-registered memory/recurrence change, so a non-improving `f_dynamic`
may **not** be read as "the world's motion is unlearnable." It is reported as
"not learnable *from a single observation under this body*," and no further.

### Binocular provenance table (this is *not* the behavioral Emergence Ledger)

This table classifies binocular **structure**, and is a provenance check on the body — it is
**not** `INSTINCT.md`'s Emergence Ledger (Gate C), which classifies observed **behavior** and
remains *deferred law, operative only from v0.3+*. The word "ledger" is deliberately avoided
here so no reader concludes Gate C has been activated early. What this table guards is narrow:
that the *existence* of the binocular body is never mistaken for something the agent learned.

| Origin | Binocular structure |
|---|---|
| **Hard-coded morphology** | Two eyes, separation, orientation, FOV, synchronization |
| **Inherited perceptual prior** | Shared, frozen DINOv2 encoder |
| **Hard-coded architecture** | Left/right ordering and fusion mechanism |
| **Learned** | Weights that exploit relations between the two eye latents |
| **Supported binocular dependence** | An effect surviving one-eye, separation-0, ablation, misalignment, and capacity controls |

Only the last two rows may support a claim about learned use of binocular information; none
supports a claim that the existence of the binocular body itself emerged.

### World-dynamics manifest

Before Phase 3-D, a machine-readable **`WORLD_DYNAMICS_MANIFEST`** records the autonomous
motion law, velocity distributions, update order, RNG stream and seed policy, collision and
boundary response, object–object and object–agent interaction rules, and the generator for
matched static/dynamic counterfactuals. Its SHA-256 hash is written into every replay header.
Automated checks verify that the world-motion RNG is independent of the agent-policy RNG and
that autonomous trajectories do not consume or condition on agent actions. Independence in
world coordinates is required; perceptual action-invariance is not.

*Method note on trivial transitions.* v0.1 hit the `E_copy` floor (~0) on many steps. The
moving world lifts this partly for free: copy-last is systematically wrong about a moving
object, so views containing objects gain dynamic range without a motivated policy. If a floor
remains on the self-caused component, the minimal fix is a momentum-correlated random walk
(temporal autocorrelation, no bias toward borders/objects) — not a policy that seeks
anything. Whether this is needed is an empirical question for Phase 2/3, not decided here.

---

## 2026-07-20 — Minimal critical path (build rigor after signal, not before)

The resource lesson of v0.1 was not only *what* to measure but *in what order to spend
effort*: three weeks went into an apparatus around a signal that a cheaper check would have
flagged as fragile. v0.2 orders its build effort so the cheapest decisive look comes first.

This is a **build-ordering** rule for the discovery phase only. It **does not** relax any
control that gates confirmation: the full exogenous-transition classifier, the hashed
`WORLD_DYNAMICS_MANIFEST`, and the frozen decision table are all still required before the
Phase 3-C freeze. The rule only says: do not construct the full apparatus *before* a cheap
first look has shown there is something to dissect. Everything on this path is pre-firewall
discovery, so building the rest afterward costs no rigor.

**The minimal path to the first decisive bit:**

1. **Phase 1** — establish and freeze a binocular morphology (or record null binocular
   benefit).
2. **Phase 2** — the `f_self` self-gate passes.
3. **First look** — evaluate frozen `f_self` on matched moving-vs-static pairs (a plain
   `Δ_world`, un-stratified) on discovery data. Does *any* elevated residual appear at all?

If the first look shows **no** detectable residual, that is known cheaply, and the elaborate
machinery (six-way transition classifier with precedence, `f_dynamic`, momentum policy,
full stratification) is not built to dissect a signal that is not there — it is reported as a
discovery-phase null and feeds v0.3. If the first look **does** show a residual, *then* the
enrichments are justified, built, and only afterward frozen into the Phase 3-C analysis.

The order is the point: **let the cheap measurement decide whether the expensive one is worth
building** — the discipline whose absence cost v0.1 three weeks.

---

## 2026-07-20 — Exit criterion (independent of success or failure)

**v0.2 closes at the terminal branch reached by the registered flow, and that branch is
reported honestly — whatever the result.** The exit is never *"we demonstrated
individuation."*

Concretely, v0.2 exits when:

1. If **Phase 1 is invalid**, close as `inconclusive_morphology`; no self/world claim is
   evaluated.
2. If Phase 1 is valid, freeze a binocular morphology even if separation shows no detectable
   advantage over monocular. v0.2 does not silently revert to one eye; null binocular benefit
   is an admissible morphological result. **Interpretive consequence:** if Phase 1 shows no
   binocular advantage, any Phase-3 individuation result is *monocular-equivalent with two
   eyes attached* and must be read as such — a result about a body that happens to carry a
   second eye, not a binocular finding.
3. Evaluate **Phase 2**. If its gate fails, close as `self_gate_failed`; neither Phase 3-D
   nor Phase 3-C is run.
4. If Phase 2 passes, run **Phase 3-D** on discovery-only data, then freeze the v0.2
   pre-registration.
5. Run **Phase 3-C** once on the locked test split; report Δ_self / Δ_world / I and all frozen
   stratifications and admissibility controls, regardless of which quantity drives the
   verdict.
6. Write **`V0_2_CLOSING.md`**, including the reached branch and all deviations, mirroring
   `V0_1_CLOSING.md`.

A **null or entangled result is a finding**, not a failure: no exogenous residual separable
from matched static, or a large **I**, tells us something real about the limits of
action-conditioned individuation in this Umwelt, and it feeds the v0.3 metric design exactly
as v0.1's dissociation fed v0.2. As in `PREREGISTRATION.md` §11: a failed admissibility gate
yields `inconclusive`, never support for a null. There is no "abandon" outcome.

**Thresholds are `[SPECIFY BEFORE FREEZE]`.** Every numeric criterion (minimum effect sizes,
gate cutoffs, the E_copy floor formula's parameters for the moving world) is left unset in
this document and fixed in the v0.2 pre-registration from data-independent reasoning or
Phase 1/Phase 3-D calibration data that are permanently excluded from confirmation. All are
fixed before any test evaluation — the frozen-ambition discipline of v0.1.

---

## 2026-07-20 — Transition to v0.3

v0.3 unlocks when `V0_2_CLOSING.md` is written and the v0.2 result is emitted — success or
failure, the same gate v0.1→v0.2 used. v0.3 introduces need + mortality + learned policy;
its pre-registration's **first frozen decision is the drive mechanism** (the choice that
governs whether "the agent seeks to persist" is honestly emergent or hard-coded), and
`INSTINCT.md`'s Emergence Ledger (Gate C) becomes **operative** at v0.3, because that is when
behavior beyond the unbiased policy first appears. That decision is **out of scope for this
document** and is not pre-judged here.

---

## 2026-07-20 — Open decisions (evidence-deferred; do NOT settle by speculation)

Recorded as open on purpose. Settling any of these by argument now would be the error this
document exists to prevent.

- **The binocular contract** — interocular separation (**swept in Phase 1, frozen before
  Phase 3-D**, not chosen by argument); per-strip representation; fusion mechanism
  (concatenation is the minimum; the separation-0 control is what rules out "the gain is just
  doubled dimensions"; no hand-computed disparity channel). Settled by Phase-1 evidence.
- **The confirmatory axis for Phase 3-C** — which of Δ_self / Δ_world / I (and at which
  frozen regime stratification) carries the individuation signal worth registering. Settled
  by Phase 3-D discovery data, then confirmed on disjoint held-out data. Not guessed now.
- **Whether a momentum-correlated policy is needed** — settled by whether the `E_copy` floor
  actually binds in the moving world (Phase 2/3), not assumed.
- **All numeric thresholds** — `[SPECIFY BEFORE FREEZE]`.

---

*This document fixes scope and method in advance and leaves every empirical question to
measurement. Success is defined only in the eventual v0.2 `PREREGISTRATION.md`; nothing here
confirms anything. The moving world, faced through two eyes, is next — and we test it to see
what happens.*
