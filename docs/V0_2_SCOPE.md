# V0.2 — Scope, Limits, and Exit Criterion (Guiding Document)

**Status:** **Pre-registration-facing scope document — NOT a pre-registration, NOT a
result, NOT a prediction.** It fixes what v0.2 *is and is not*, the phase ordering, and the
anti-confound method carried from v0.1. It does **not** state hypotheses about outcomes,
does **not** fix thresholds (those require data-independent reasoning or calibration data
that will never enter confirmation), and does **not** pre-decide the open
design contracts. This document is written **before** any v0.2 code so the boundary and the
controls are settled in advance; the numbers and the confirmatory hypothesis are settled
**by evidence**, later.

**Date:** 2026-07-20

**Last amended:** 2026-08-16 (amendment: **need enters v0.2** as Phase 3-F, while mortality
and selection stay in v0.3 — see the 2026-08-16 note below; the 2026-08-09 bridge-closing /
Phase-3-D-infrastructure note, the 2026-08-01 bridge-registration note, the 2026-07-27
movement-refocus note, and the 2026-07-25 control-naming amendment precede it)

**Where this sits.** `PREREGISTRATION.md` (v0.1) is frozen and unchanged by this document.
`V0_1_CLOSING.md` records what v0.1 taught. **This document holds the v0.2 boundary and
plan**. A separate `V0_2_PREREGISTRATION.md` will freeze screening and gate rules before
their relevant data are observed; its confirmatory claim is frozen only after Phase 3-D has
shown, on discovery-only data, which axis carries signal (the central v0.1 lesson: do not
operationalize a hypothesis on a guessed axis).
`PROTOCOL.md`/`FRAMING.md` hold
north-star and positioning; `INSTINCT.md`/`PROBES.md` hold the standing method law that
v0.2 inherits without amendment. `V0_2_BINOCULAR_CONTRACT.md` (2026-07-21) fixes the
inherited sensory morphology that Phase 1 characterizes.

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

Condition names and the inferential boundary of the duplicated arm were amended on
**2026-07-25** (see the amendment below and `V0_2_BINOCULAR_CONTRACT.md` §17); this table is
the current normative version.

| Condition | What it isolates |
|---|---|
| Primary binocular (b = 0.5D, 30° divergent, 120°/eye) | The a-priori constitutive morphology |
| One eye | Near-resolution-matched monocular reference (120° vs v0.1's 100° aperture; see contract §9) |
| Duplicated-channel capacity control (`b = 0`, α = 0°, f = r, 120° union) | Two *coincident* casts from `p + r·h` yielding bit-identical channels; isolates model-facing dimensionality and downstream capacity, **not** interocular separation. Emitted in `discovery_small_v1` |
| Co-located divergent control (both origins at `p + f_primary·h`, axes ±30°, 180° union) | Removes lateral separation alone while holding axes, forward anchor, panorama, and channel structure fixed. **Reserved; not generated** |
| Alternative separations / convergent-eye variant | Post-primary controls, not a selection sweep |
| Left/right ablation | Genuine dependence on both eyes |
| Misaligned eye pairs | Dependence on valid binocular correspondence |

Phase 1 **characterizes** the a-priori primary morphology fixed by
`V0_2_BINOCULAR_CONTRACT.md` (a disc body with two anterior eyes at interocular separation
b = 0.5D, 30° divergent, 120° per eye); it does **not select** the separation by sweeping and
choosing the value that flatters a dynamic-world result. Alternative separations, FOVs,
resolutions, and a convergent-eye variant are **preregistered post-primary controls or
sensitivity analyses** — they cannot replace the constitutive morphology retrospectively. The
morphology is **validated and frozen before Phase 3-D0**.

**Phase 2 — Self re-establishment (morphology frozen, world still static).** A **gate**, not
a hypothesis, and not a re-run of H1. It asks only: does the new body preserve the self-half
established in v0.1? Ego-conditioned prediction generalizes; action remains load-bearing; the
second eye has not destroyed the v0.1 capacity; matched-eye and parameter-capacity controls
rule out that any change is merely from doubled dimensions. Pass/fail admissibility, checked
before the moving world is introduced.

**Phase 3-D0 — Dynamic-world screening (morphology and self both established).** Only now do
autonomous objects appear. Before the first dynamic observation, the screening rule and the
`WORLD_DYNAMICS_MANIFEST` are frozen. Frozen `f_self` is evaluated on discovery-only,
matched dynamic-vs.-static pairs using an unstratified `Δ_world`. If the registered screen
finds no detectable residual, v0.2 closes as `discovery_null_no_confirmation`; no
confirmatory claim is manufactured from a signal-free discovery set.

**Phase 3-D — Full dynamic-world discovery (conditional on a non-null screen).** Using
calibration and validation layouts only, matched dynamic-vs.-static transitions under the
same pose, action, and initial geometry are examined with the **causal 2×2 factorial** below.
Phase 3-D determines which axis and stratification, if any, are fit to become a confirmatory
claim. It cannot confirm that claim.

**Freeze — Discovery/confirmation firewall.** If Phase 3-D0 admits continuation, then after
Phase 3-D the confirmatory axis,
direction (if directional), effect-size threshold, admissibility gates, regime definition,
and mechanical decision table are frozen in `V0_2_PREREGISTRATION.md`. No transition,
layout, trajectory, seed, or paired counterfactual used to select any of them may enter the
confirmatory evaluation.

**Phase 3-C — Dynamic-world confirmation (conditional).** The locked test split is opened
exactly once after the freeze. Only the frozen analysis is evaluated; all three factorial
quantities are still reported, but the verdict is emitted solely by the frozen decision
table. Exploratory follow-ups after test opening are labelled as such and cannot alter the
verdict. This phase is not run on the `discovery_null_no_confirmation` branch.

```
v0.1: monocular + static
  └─> v0.2-M: binocular + static ──> Phase 2 self-gate ──> Phase 3-D0 screen
                                                           ├─> null: close without confirmation
                                                           └─> signal: Phase 3-D discovery
                                                                       └─> freeze V0_2_PREREGISTRATION.md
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
about the Umwelt, not a failure. The registered confirmatory reading (if any) is fixed in
`V0_2_PREREGISTRATION.md` **after Phase 3-D discovery data reveal which axis carries signal**,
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
- **Precommitted near-matching of angular resolution across conditions** — the specific
  antidote motivated by the control that collapsed the
  `near_object × rotation` effect from ~3× to ~1×. Binocularity re-enters the near-field
  regime with **two** angular-sampling morphologies plus their interaction. Each v0.2 eye
  uses 77 rays over exactly 120° (1.55844°/ray), within approximately 0.26% of v0.1's
  1.5625°/ray, and the exact values are reported in every comparison so an aliasing artifact
  cannot wear the face of "depth information."
- **Fusion after the frozen encoder** — DINOv2 applied per eye (two 384-d CLS); fusion lives
  in the learned model. **No hand-computed disparity channel** may be injected — that would
  hard-code the very structure we want to observe (`INSTINCT.md` Gate 1). The claim is
  deliberately narrow: the learned weights may exploit relations between the two latents;
  binocularity itself is not emergent. Two eyes, their separation and orientation,
  synchronous sampling, left/right ordering, the shared encoder, and the fusion architecture
  are all inherited or hard-coded.
- **Locality (Gate 2, `INSTINCT.md`).** Two eyes remain first-person: each eye reads only its
  own strip. Fusion receives the ordered eye latents, not a numerical interocular-distance
  input. Separation is fixed in the morphology and recorded in the manifest, so it remains
  implicit in the observations generated by that body. Passes.
- **Held-out at the layout/trajectory unit**; no near-duplicate transitions straddling the
  split (`PREREGISTRATION.md` §7 discipline).
- **Report conditioned on the policy** (`PROTOCOL.md`): any result is a property of the
  agent–world interaction under the stated policy, not of the world alone.

### Predictor contract: detection before accommodation

Phase 2 produces **`f_self`**, trained only in the binocular static world. Its weights are
frozen before Phase 3-D0 and never updated on autonomous motion. Evaluating `f_self` on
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

**Interpreting the world residual (connects `f_dynamic` and the observability limit).** The
two models provide empirical contrasts, not a pure causal partition of prediction error:

- **`f_self` error on matched dynamic pairs** = *detection* of non-self change (the primary
  reading).
- **`f_self` − `f_dynamic`** = the observed reduction associated with training on dynamic
  data under the matched protocol. It is evidence of accommodated regularity, not a pure
  estimate of one causal component.
- **`f_dynamic` residual floor** = an empirical **upper bound** on irreducible uncertainty
  from the available observation. It also contains encoder loss, finite model capacity,
  approximation and optimization error, finite-data effects, and measurement or simulation
  noise.

The load-bearing consequence: if `f_dynamic` does **not** improve over `f_self`, that is
consistent with several situations — no exploitable exogenous regularity, a regularity not
recoverable from one observation, insufficient model capacity, optimization failure, or
insufficient data. v0.2 cannot identify which explanation is responsible. A non-improving
`f_dynamic` may therefore **not** be read as "the world's motion is unlearnable." It is
reported only as "no improvement under this observation, model, data, and training
protocol."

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
| **Supported binocular dependence** | An effect surviving one-eye, duplicated-channel capacity, co-located divergent, ablation, misalignment, and capacity controls |

Only the last two rows may support a claim about learned use of binocular information; none
supports a claim that the existence of the binocular body itself emerged.

### World-dynamics manifest

Before **any first dynamic-world observation in Phase 3-D0**, a machine-readable
**`WORLD_DYNAMICS_MANIFEST`** is frozen. It records the autonomous motion law, velocity
distributions, update order, RNG stream and seed policy, collision and boundary response,
object–object and object–agent interaction rules, and the generator for matched
static/dynamic counterfactuals. Its SHA-256 hash is written into every replay header.
Automated checks verify that the world-motion RNG is independent of the agent-policy RNG and
that autonomous trajectories do not consume or condition on agent actions. Independence in
world coordinates is required; perceptual action-invariance is not.

The full exogenous-transition classifier and its precedence rules may be constructed only
after a non-null Phase 3-D0 screen, but they must be frozen before Phase 3-C. This staged
construction does not permit the world dynamics themselves to change after the first look.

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
control that gates confirmation. The hashed `WORLD_DYNAMICS_MANIFEST` and the Phase 3-D0
screening rule are frozen before the first dynamic observation. If the screen admits
continuation, the full exogenous-transition classifier and the confirmatory decision table
are frozen before Phase 3-C. The rule only says: do not construct the full apparatus
*before* a cheap first look has shown there is something to dissect. Everything on this
path is pre-firewall discovery, so building the rest afterward costs no rigor.

**The minimal path to the first decisive bit:**

1. **Phase 1** — validate and characterize the fixed binocular morphology (or record null
   binocular benefit).
2. **Phase 2** — the `f_self` self-gate passes.
3. **Phase 3-D0 first look** — evaluate frozen `f_self` on matched moving-vs-static pairs
   (a plain `Δ_world`, unstratified) on discovery data under the pre-frozen screening rule.

If the first look shows **no** detectable residual, that is known cheaply, and the elaborate
machinery (six-way transition classifier with precedence, `f_dynamic`, momentum policy,
full stratification) is not built to dissect a signal that is not there. v0.2 closes as
`discovery_null_no_confirmation`, and the result feeds v0.3. If the first look **does** show
a residual, *then* the enrichments are justified, built, and only afterward frozen into the
Phase 3-C analysis.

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
3. Evaluate **Phase 2**. If its gate fails, close as `self_gate_failed`; neither Phase 3-D0,
   Phase 3-D, nor Phase 3-C is run.
4. If Phase 2 passes, run **Phase 3-D0** on discovery-only data under the pre-frozen screening
   rule. If the screen finds no detectable residual, close as
   `discovery_null_no_confirmation`; Phase 3-C is not run.
5. If Phase 3-D0 admits continuation, complete **Phase 3-D**, then freeze the confirmatory
   section of `V0_2_PREREGISTRATION.md`.
6. Run **Phase 3-C** once on the locked test split; report Δ_self / Δ_world / I and all frozen
   stratifications and admissibility controls, regardless of which quantity drives the
   verdict.
7. Write **`V0_2_CLOSING.md`**, including the reached branch and all deviations, mirroring
   `V0_1_CLOSING.md`.

A **null or entangled result is a finding**, not a failure: no exogenous residual separable
from matched static, or a large **I**, tells us something real about the limits of
action-conditioned individuation in this Umwelt, and it feeds the v0.3 metric design exactly
as v0.1's dissociation fed v0.2. As in `PREREGISTRATION.md` §11: a failed admissibility gate
yields `inconclusive`, never support for a null. There is no "abandon" outcome.

**Thresholds are `[SPECIFY BEFORE FREEZE]`.** Every numeric criterion (minimum effect sizes,
gate cutoffs, the E_copy floor formula's parameters for the moving world) is left unset in
this document. The Phase 3-D0 screening rule is fixed in `V0_2_PREREGISTRATION.md` before
any dynamic observation. Confirmatory thresholds are fixed after discovery using
data-independent reasoning or Phase 1/Phase 3-D calibration data that are permanently
excluded from confirmation. All are fixed before their relevant evaluation — the
frozen-ambition discipline of v0.1.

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

- **The binocular contract** — **RESOLVED** by `V0_2_BINOCULAR_CONTRACT.md` (2026-07-21):
  primary morphology fixed *a priori* at b = 0.5D, 30° divergent, 120°/eye, disc body, fusion
  after the frozen encoder, no hand-computed disparity channel; alternative separations
  (including a convergent-eye variant) are preregistered post-primary controls, **not** a
  selection sweep. The ray count is fixed at 77 per eye over exactly 120°. What remains open
  there is finishing detail only — strip rasterization and the learned fusion module —
  settled at implementation, not by argument.
- **The confirmatory axis for Phase 3-C** — which of Δ_self / Δ_world / I (and at which
  frozen regime stratification) carries the individuation signal worth registering. Settled
  by Phase 3-D discovery data, then confirmed on disjoint held-out data. Not guessed now.
- **Whether a momentum-correlated policy is needed** — settled by whether the `E_copy` floor
  actually binds in the moving world (Phase 2/3), not assumed.
- **All numeric thresholds** — `[SPECIFY BEFORE FREEZE]`.

---

## 2026-07-25 — Amendment: control naming and inferential scope

**Scope of this amendment.** It changes *terminology* and the *claims licensed* by an
already-emitted comparison. It changes no geometry, no parameter, and no artifact.
`discovery_small_v1` is unchanged; the primary morphology is unchanged; its manifest hash
remains `2746ea7a6f309124a12275f6633e74170973dc4854e6cd53335b09576278a366`. The full
geometric record lives in `V0_2_BINOCULAR_CONTRACT.md` §17; this entry records the
program-level consequence. The Phase 1 condition table above has been updated to the amended
names and is the current normative version; the pre-amendment row labels *Duplicated channel*
and *Co-located divergent eyes* are superseded by it.

**The emitted zero-separation arm is the duplicated-channel capacity control.** The arm tagged
`interocular_ratio = 0`, α = 0° emitted in `discovery_small_v1` is the **duplicated-channel
capacity control**. It is *not* the co-located divergent control and must not be described as
one. Its identical channels arise from **two coincident casts** — the pipeline always casts
once per eye, and at zero separation the two derived eye specs coincide in origin and axis, so
the two independent casts are deterministically bit-identical. No cast is copied.

**The comparison bundles five differences.** Because the radial derivation ties lateral offset,
eye axis, and forward anchor together, primary-versus-duplicated differs in: (1) interocular
separation and the resulting parallax; (2) eye-axis orientation (±30° vs 0°); (3) effective
union panorama (180° vs 120°); (4) inter-channel diversity (distinct vs identical
observations); and (5) eye-origin longitudinal position — the duplicated origins sit at
`f = r = 0.5D` rather than `f_primary = (√3/4)D ≈ 0.4330127D`, i.e. approximately `0.0669873D`
farther forward.

**Channel capacity is not a sixth difference — it is held constant.** The number of channels,
the left/right ordering, the per-channel dimensionality (384-d), and the total model-facing
input dimensionality are identical across the two arms. If Stage B applies the same downstream
architecture and training protocol to both, downstream parameter count is constant too. The
duplicated arm is therefore a **valid capacity-matched control**: it can reject the explanation
that an advantage appears merely because the model receives two channels or a larger
model-facing input. It does **not** isolate interocular separation.

**Inferential scope (recorded explicitly).**

> Any primary-over-duplicated advantage is evidence for a benefit of the tested full binocular
> morphology package relative to the duplicated-channel capacity control. It is not evidence
> for a causal effect of interocular separation alone.

The result cannot initially be attributed specifically to parallax, eye-axis divergence, wider
panorama, inter-channel diversity, or forward sensor placement. This constrains what Phase 1
may conclude and what `V0_2_PREREGISTRATION.md` may later freeze as a morphological claim. The
Phase-1 exit criterion above is read accordingly: "no binocular advantage" and "no advantage
over the duplicated-channel capacity control" are the same measurement, and neither licenses a
statement about separation *per se*.

**Reserved control.** The **co-located divergent control** — both origins at
`p + f_primary·h`, axes fixed at ±30°, 120° per eye, 180° union panorama, matched channel
structure, distinct left/right observations — remains **reserved and was not emitted**. It
cannot be obtained by setting `interocular_ratio = 0`, which also forces α = 0° and `f = r`;
it requires a separately tagged control intervention. Only *primary vs co-located divergent*
isolates lateral sensor-origin separation and its parallax under otherwise matched geometry.
*Co-located divergent vs duplicated* is a compound contrast (axes, panorama, inter-channel
diversity, forward anchor) and must not be labelled a pure panorama effect.

**Vocabulary.** Active documentation uses exactly `primary binocular`,
`duplicated-channel capacity control`, and `co-located divergent control`. `co-located control`
without *divergent* is not used, because both non-primary conditions are spatially co-located
in different ways.

**Preserved legacy identifiers.** The string `colocated` is embedded in executable identifiers,
schema fields, and hashed artifacts (it is part of the hashed morphology manifest and of the
canonical core hashed into every `transition_id`). It is not renamed. Wherever it appears its
canonical interpretation is now exactly one thing: the duplicated-channel capacity control. See
contract §17.8.

**Dataset status of record.** `discovery_small_v1` contains only the primary and duplicated
arms (3,200 transitions each); the co-located divergent arm was not generated; the primary
morphology did not change; its manifest hash remains
`2746ea7a6f309124a12275f6633e74170973dc4854e6cd53335b09576278a366`.

---

## 2026-07-27 — Project note: the Stage B v2 early adaptation window and the movement refocus

**Prospective and append-only.** This note records an observation made *after* Stage B v2 ran,
an operational budget decision for the *next* registered phase, and an *exploratory*
hypothesis. Nothing here was pre-registered, and no earlier decision in this document is
rewritten as if it had been. Detailed record:
[`V0_2_ADAPTATION_EFFICIENCY_NOTE.md`](V0_2_ADAPTATION_EFFICIENCY_NOTE.md).

**`stage_b_first_look_v2` is complete.** Six of six registered runs finished the 20,000-step
budget. All six selected their best observed validation checkpoint **before step 1,000**, in
the range **steps 500–700** (primary binocular: 600, 700, 700; duplicated-channel control:
600, 600, 500). No run selected step 100, so the minimum is **bracketed on both sides** within
the registered grid, resolving the left-censoring of the Stage B v1 observation. Shared-step
parity with v1 was exact — maximum absolute validation difference `0.0`, and the step-1,000
weight hashes matched the committed v1 checkpoints — so the denser schedule changed checkpoint
*observation and localization*, not the training trajectory. Validation degraded after the
early observed minimum under continued exposure to the same finite corpus.

**Operational decision.** The next registered v0.2 **agent-generated movement phase** will use
**1,000 training steps as its maximum default budget**, unless a separately versioned protocol
frozen before execution authorizes otherwise. This is a prudent margin beyond the latest Stage
B v2 minimum (step 700). It is **not** a performance target, success criterion, mandatory
stopping point, or universal constant, and it changes no executable default here. Its purpose
is to stop spending compute on repeated optimization over the same small corpus and redirect
it toward **more varied experience** — live trajectories, actions, layouts, perturbations, and
environmental variation. If validation is still improving at step 1,000, the result is
reported as right-censored at the registered boundary and the budget is **not** raised
afterwards.

**Preliminary cross-version observation.** Under the executed v2 protocol, v0.2 reached its
best validation checkpoints substantially earlier *in optimizer-step coordinates* than the
useful training regime previously observed in v0.1. This is **not** proven sample-efficient
adaptation: corpus size, batch size, repeated exposure, morphology, aperture, target
complexity, and validation schedules all differ between versions. The exposure accounting in
the detailed note reports both optimizer steps and examples/transitions/epochs, and marks what
is not recoverable from committed artifacts.

**Exploratory hypothesis (not a claim).** *Perceptual systems that organize action-relevant
structure more effectively may reduce the experience required for adaptation.* The
duplicated-channel control reached its minimum earlier in 2 of 3 paired seeds and at the same
step in 1 of 3 — never later within the observed grid — which cautions against attributing the
early window to binocular separation or perceptual diversity, without refuting the broader
hypothesis, since the two arms also differ in panorama, inter-channel diversity, target
dynamics, and predictive difficulty. Nothing here establishes binocular superiority, a causal
effect of disparity or separation, or that data quantity is the only limitation. Metrics
remain diagnostic instruments — the project is not optimizing them for their own sake.

**The next step is unchanged: agent-generated movement, plus the comparison with v0.1** under
a matched movement protocol wherever technically meaningful, reporting both optimizer-step
timing and exposure accounting. Work so far used *replayed, pre-generated* movement-conditioned
transitions; the next phase introduces *agent-generated / live* movement. Closed-loop
trajectory generation and autonomous world motion remain separate, later introductions.

**The monocular arm remains a reserved future morphology control** (contract §9) that may help
isolate perceptual factors *after* the planned project-level movement comparison. It is not
the primary route and must not replace, delay, or redefine that comparison.

**Method lesson.** A plateau or adequacy rule expressed as *a number of evaluations* is coupled
to validation cadence, so changing observation frequency can change when it fires even when
the training trajectory is identical. Future stopping rules should use cadence-independent
exposure units (training steps, optimizer updates, transitions presented). Stage B v1 and v2
calculations are not retroactively altered.

---

## 2026-08-01 — Project note: the online random-walk bridge protocol is **registered**

**Append-only.** The first experiment after `stage_b_first_look_v2` is a prospective comparison
of a **v0.1-derived arm** and the **current v0.2 primary binocular arm** under a common
**online-generated random-walk** movement regime. It is the bridge between the completed
replay-based work and later movement regimes.

The protocol is **frozen and registered** as of 2026-08-01:

- [`V0_2_ONLINE_RANDOM_WALK_PROTOCOL.md`](V0_2_ONLINE_RANDOM_WALK_PROTOCOL.md) — the registered
  protocol, experiment id `online_random_walk_bridge_v1`, protocol version `swm-orw-1.0`
  (promoted by `git mv` from the 2026-08-01 draft, so draft history is preserved);
- [`V0_2_ONLINE_RANDOM_WALK_IMPLEMENTATION_PLAN.md`](V0_2_ONLINE_RANDOM_WALK_IMPLEMENTATION_PLAN.md) —
  the implementation and smoke-test plan;
- `../v0_2/experiments/online_random_walk_bridge_v1/online_protocol_registry.json` — the
  protocol integrity record (the protocol's SHA-256, held outside the protocol so there is no
  circular self-hash).

Authorizations preserved verbatim:
[design](CLAUDE_CODE_V0_2_ONLINE_RANDOM_WALK_DESIGN_PROMPT.md) and
[freeze + implementation](CLAUDE_CODE_V0_2_ONLINE_RANDOM_WALK_FREEZE_PROMPT.md).

**All twelve human decisions (A–L) are resolved and binding** (protocol §18). Headline
resolutions: a new common bank of **48 layouts — 32 train / 8 validation / 8 sealed
confirmatory test**; **256 persistent training streams, exactly 8 per training layout**, batch
256, one fresh sequential transition per stream per update, **no replay and no resets**,
**1,000 updates**, 256,000 generated = distinct = presented transitions; a frozen bank of
**3,200 validation transitions per arm** reused unchanged at every checkpoint; **five paired
replicates** with stable namespaced seed derivation; **no early stopping of any kind**; and —
importantly — **no common cross-version competence coordinate is authorized**, so claims such
as "v0.2 learned faster than v0.1" are prohibited.

**Status, stated plainly.**

| Item | Status |
|---|---|
| Protocol | **frozen / registered** (2026-08-01) |
| Infrastructure | **implemented** — orchestration layer plus two arm adapters under `v0_2/seed_world/online_*.py`, entry point `v0_2/tools/run_online_bridge.py` |
| Test baseline | **restored and green** — v0.1 `300 passed, 1 skipped`; v0.2 `211 passed, 10 deselected` |
| Non-scientific smoke test | **executed locally** with the real hash-verified DINOv2-small encoder; both arms completed; figures regenerate byte-identically |
| 256-stream feasibility | **measured** for both arms (32 layouts × 8 streams, balanced; exposure exact; finite loss and gradients) |
| Formal experiment | **NOT run** |
| Google Colab | **not used** — no notebook opened, modified, generated, or executed |
| Sealed confirmatory data | **not inspected** |

**Remaining blocker.** The measured per-update cost is dominated by encoder inference, so a
formal run of 5 replicates × 2 arms is **not viable on CPU** and requires GPU execution.
**Formal execution requires a separate authorization.**

No smoke-test value is interpreted scientifically, no smoke record enters any formal result
index, and nothing here claims the adaptation-efficiency hypothesis has been tested. The
delivered state is recorded in
[`V0_2_ONLINE_RANDOM_WALK_IMPLEMENTATION_PLAN.md`](V0_2_ONLINE_RANDOM_WALK_IMPLEMENTATION_PLAN.md)
§13.

**Visualization rule, recorded in active documentation:**

> Visualizations may reveal implementation failures and generate new hypotheses, but they may
> not retroactively change preregistered criteria or interpretation rules for the run that
> produced them.

**What the protocol carries forward unchanged from this document:** the unbiased random-walk
policy; the **static** world (no independently moving objects, no other agents, no
environmental dynamics); the **1,000-step allocation** recorded in the 2026-07-27 note; the
reserved monocular arm as future work that must not replace or delay this project-level
comparison; and the discipline that any v0.1/v0.2 result is a **package-level** comparison
isolating no single mechanism.

**One design consequence worth recording here.** Matching is by **exogenous attempted motor
commands, not realized trajectories**: the v0.1 point agent and the v0.2 disc (radius `0.5D`,
swept-disc collision with tangential sliding) will generally realize **different trajectories**
under identical commands, and that divergence is treated as an expected measured outcome of
morphology, never as an error to be conditioned away.

**Immediate phase.** Online **self-movement in a static world**. Independent world or object
motion remains a **later** phase, still gated by the frozen `WORLD_DYNAMICS_MANIFEST`
requirement above.

---

## 2026-08-09 — Project note: the online bridge is **closed**; Phase 3-D infrastructure is built, and **not** authorized to run

**Append-only.** This note records a completed experiment, an engineering delivery, and a set
of decisions that remain open. It rewrites no earlier entry, and it authorizes nothing.

**The online random-walk bridge is closed.** The formal campaign completed on 2026-08-08:
10/10 runs, five paired replicates, one valid attempt per job, 256,000 fresh transitions per
run, no replay, paired commands and initial poses, and physical divergence between the arms
recorded rather than removed. The full closing record — including the limits on what may be
said — is [`V0_2_ONLINE_BRIDGE_CLOSING.md`](V0_2_ONLINE_BRIDGE_CLOSING.md). The one permitted
reading:

> Under paired, fresh online experience, the v0.2 binocular package makes the perceptual
> consequences of ego-motion legible to the predictor much earlier.

That is a statement about **adaptive efficiency within the observed budget**, not about
eventual quality. It may not be attributed to binocular vision alone (the package bundles the
five differences of the 2026-07-25 amendment), and it establishes no convergence rate.

**Two lessons alter the next design, and both are recorded here because they contradict
expectations formed earlier in this document.**

1. **The Stage B `500–700` window did not transfer.** Every selected checkpoint of the online
   campaign fell at or above 950. Three of the five selected binocular checkpoints sit on the
   1,000-update ceiling, so convergence was **not** established within the budget and the
   location of the eventual optimum is unknown. The result is **right-censored**, and it is
   reported as such. Consequently `500–700` is not an expected window for any future phase,
   the 1,000-update ceiling is **not** inherited as a justified training budget, and the
   selected checkpoints are not described as fully converged predictors. This supersedes
   nothing in the 2026-07-27 note — that note recorded what was observed then, and it stands
   as written.
2. **Without resets, the bounded random walk was dominated by the boundary** — roughly 81–83%
   of transitions carried contact and realized distance was about 48% of intended distance.
   Phase 3-D therefore adds a **periodic reset policy**: a preregistered sampling
   intervention, driven entirely by a hashed manifest, independent of every scientific
   residual, and explicitly *not* curiosity, planning, wall avoidance, or a motivated agent
   policy. That distinction is the same one the 2026-07-20 out-of-scope entry draws, and it
   is preserved.

**Phase 3-D infrastructure is implemented and green; Phase 3-D is not running.**

- [`V0_2_PHASE_3D_DISCOVERY_PROTOCOL_DRAFT.md`](V0_2_PHASE_3D_DISCOVERY_PROTOCOL_DRAFT.md) —
  a **draft**, not a preregistration, and unable to authorize a run;
- [`V0_2_PHASE_3D_IMPLEMENTATION_PLAN.md`](V0_2_PHASE_3D_IMPLEMENTATION_PLAN.md) — modules,
  interfaces, manifest schemas, test plan, packaging, and the blockers.

The 2×2 factorial fixed by the 2026-07-20 measurement-instrument entry is implemented exactly
as written: the four raw cells `E_SC`, `E_SS`, `E_MC`, `E_MS` are persisted **before** any
derived quantity, and `Δ_self`, `Δ_world` and `I` are reported separately and never collapsed.
`E` is the authoritative Stage B / online-bridge metric and is not redefined. `f_self` is
loaded from a **manifest-ordered list** of checkpoints, hash-verified, frozen, and evaluated
in eval mode; `f_dynamic` is not trained. Phase 3-D's exposure budget is measured in
**evaluated transitions**, not optimizer updates, because it trains nothing.

**Status, stated plainly.**

| Item | Status |
|---|---|
| Online bridge campaign | **closed** (2026-08-08), integrity verified |
| Phase 3-D protocol | **draft — NOT frozen**, cannot authorize a run |
| Phase 3-D infrastructure | **implemented** under `v0_2/seed_world/phase3d_*.py`, entry point `v0_2/tools/run_phase_3d.py` |
| Test baseline | **green** — v0.1 `300 passed, 1 skipped`; v0.2 `500 passed` (pre-Phase-3-D baseline `294 passed`) |
| Non-scientific smoke | **executed locally**, calibration layouts only |
| Phase 3-D discovery campaign | **NOT run** |
| Sealed confirmatory data | **not inspected** |
| `f_dynamic` | **not trained** |

**Two blockers, both real.** The formally selected `f_self` checkpoint artifacts from the
2026-08-08 campaign are **not present in this repository**; the loading contract is exercised
against signed fixtures, no unverified weights are substituted, and the production hash
requirements are left intact. And every scientific parameter is still a **candidate awaiting
Pato's approval**: the movement law, the velocity distribution and its bounds, the boundary
response, the object geometry and initialization, the confirmation that the object stays
non-collidable in both branches, the reset interval, the transition exposure, the number of
layouts, the number and organization of replicates, whether all five selected checkpoints are
used, and the action-shuffle construction. The discovery entry point refuses to start while
any of them is unresolved.

**Recorded so it cannot be forgotten:** green infrastructure is not a reason to run a
campaign. Phase 3-D remains **discovery, not confirmation**; the confirmatory split stays
sealed; and no transition, trajectory, seed, object motion, counterfactual, or layout used to
select an axis, threshold, direction, regime, reset interval, or reporting rule may later
enter Phase 3-C.

**One requirement this note re-states because it is easy to weaken.** The autonomous process
must be independent of the agent's action **in world coordinates**. Perceptual invariance is
*not* required and is not tested for — an object's perceptual effect legitimately depends on
agent pose, distance, occlusion, disparity, view direction, and the action-produced change in
viewpoint. This is the 2026-07-20 rejection of the double-dissociation framing, unchanged.

---

## 2026-08-16 — Amendment: **need enters v0.2** (Phase 3-F); mortality and selection stay in v0.3

**Append-only, and a real scope change — recorded rather than absorbed.** The 2026-07-20
scope cut above assigns **need, mortality, and learned policy** to v0.3, on the reasoning that
they change the learning paradigm and would confound the individuation measurement. That
reasoning is not withdrawn, and nothing above is rewritten. What changes is the **split**:
need and the first learned hunger-driven action selection move into v0.2 as **Phase 3-F**,
while mortality and selection remain in v0.3.

> **v0.2 ends with an agent that moves because something is missing and can learn from
> resolving that lack. v0.3 adds the possibility that the world does not provide, that
> unresolved need has terminal consequences, and that selection acts on the resulting
> differences.**

**Why the confound argument does not block this.** The 2026-07-20 entry's concern was that a
motivated policy changes the sampling distribution and would move the individuation metrics
"for reasons that have nothing to do with the geometry." Phase 3-F does not touch that
measurement: it introduces no new confirmatory claim, opens no sealed split, and reuses none
of the Phase 3-D/3-E residual machinery as an outcome. Its unbiased-policy comparison is
*preserved by design* — the existing unchanged random walk is one of its four registered
conditions and its exploration bootstrap. Phase 3-D's confirmatory firewall is untouched: no
Phase 3-F transition, layout, seed, or trajectory may ever enter Phase 3-C.

**What Phase 3-F is.** The contract is
[`V0_2_PHASE_3F_HUNGER_DRIVEN_CONTRACT.md`](V0_2_PHASE_3F_HUNGER_DRIVEN_CONTRACT.md), status
`DESIGN CONTRACT — implementation not yet started`. Its load-bearing constraint is that
**hunger is pressure, not direction**: a bounded interoceptive scalar is preinstalled in
`instinct.py` and declares only that a lack exists; distance, bearing, approach gradients,
source position, food identity, layout identity, routes, and progress flags are forbidden as
agent inputs, and the only food-linked teaching signal is endogenous drive reduction
`r_drive_t = h_t − h_t+1`. Privileged state stays in a structurally separate god's-eye
sidecar, exactly as `phase3d_config`'s `PREDICTOR_VISIBLE_FIELDS` / `SIDECAR_ONLY_FIELDS`
separation already enforces.

**Two consequences this note records because they are easy to lose.**

1. **`INSTINCT.md`'s Emergence Ledger (Gate C) becomes operative at Phase 3-F, not at v0.3.**
   The 2026-07-20 transition-to-v0.3 entry above expected Gate C to activate at v0.3 because
   that is when behavior beyond the unbiased policy first appears. Phase 3-F is now that
   point, so the ledger binds from here: hunger is recorded as hard-coded instinct, food
   contact resolving hunger as hard-coded world physics, and only what is left may be claimed
   as learned. `INSTINCT.md` itself is unchanged — its deferred law simply becomes operative
   earlier than this document anticipated.
2. **Phase 3-F opens a new perceptual lineage.** Its Step Zero replaces the inherited
   centre-crop preprocessing, which Phase 3-E showed retains only 19 of 77 rays per eye and
   leaves no encoded binocular overlap. Frozen encoder weights do **not** make latents
   comparable when preprocessing changes: no legacy `f_self` checkpoint may be fed the new
   latents, and no Phase 3-F residual may be placed beside a Phase 3-D/3-E number as though
   the two measured the same thing. The legacy pipeline stays valid, reproducible, and
   unrepaired for every result already recorded under it.

**Unchanged by this amendment.** The v0.1 → v0.2 roadmap table; the Phase 1 / 2 / 3-D0 / 3-D /
3-C ordering and its firewall; the binocular morphology and its manifest hash; the
`WORLD_DYNAMICS_MANIFEST` requirement; the exit criterion and its branches; every closing and
result record. Phase 3-F is an addition to v0.2's content, not a re-ordering of its registered
flow, and it does not by itself satisfy or replace the v0.2 exit criterion.

---

*This document fixes scope and method in advance and leaves every empirical question to
measurement. Success is defined only in the eventual `V0_2_PREREGISTRATION.md`; nothing here
confirms anything. The immediate phase is **online self-movement in a static world**, faced
through two eyes; **independent world or object motion remains a later phase** — and we test
each in turn to see what happens.*
