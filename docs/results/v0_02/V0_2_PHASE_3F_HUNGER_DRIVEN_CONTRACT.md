# V0.2 — Phase 3-F: Hunger-Driven Agent Contract

## 1. Status, date, and authority

**Status:** `DESIGN CONTRACT — implementation not yet started`

**Date:** 2026-08-16 · **Phase id:** `phase_3f_hunger_driven_v1` (reserved) ·
**Arm:** `v02_binocular`

This is a **construction contract**: it fixes what may be built, what may never enter the
agent, and what would count as a result. It is not a preregistration, not a protocol
authorizing a run, not a result, and not an extended argument. No Phase 3-F code, module,
configuration, manifest, dataset, or experiment exists at the time of writing, and this
document does not authorize one to be executed — it authorizes one to be *designed under
these constraints*.

Phase 3-F **extends** the recorded history. It amends no frozen, closing, or result
document, reopens no resolved decision, and creates no retroactive reinterpretation of
Phase 3-D or Phase 3-E. The single existing document it changes is
[`V0_2_SCOPE.md`](V0_2_SCOPE.md), by a dated append-only note (§17).

| Document | Role here |
|---|---|
| [`V0_2_SCOPE.md`](V0_2_SCOPE.md) | The v0.2 boundary and phase ordering; amended append-only by §17 |
| [`INSTINCT.md`](../../INSTINCT.md) | Gate 1, Gate 2/Gate A locality, and the Emergence Ledger (Gate C), which Phase 3-F activates |
| [`V0_2_BINOCULAR_CONTRACT.md`](V0_2_BINOCULAR_CONTRACT.md) | The frozen morphology and the fusion-after-encoding boundary, both inherited unchanged |
| [`V0_2_STAGE_B_CONTRACT.md`](V0_2_STAGE_B_CONTRACT.md) §6, §14 | The forward-model architecture, the action-conditioning contract, and the authoritative metric contract |
| [`V0_2_PHASE_3E_ONLINE_ACCOMMODATION.md`](V0_2_PHASE_3E_ONLINE_ACCOMMODATION.md) | The encoder-aperture finding and the causal online-update contract Phase 3-F reuses |
| [`V0_2_PHASE_3E_CLOSING.md`](V0_2_PHASE_3E_CLOSING.md) | What online plasticity did and did not buy; the "weight movement is not improvement" lesson |
| [`V0_2_PHASE_3D_DISCOVERY_PROTOCOL_DRAFT.md`](V0_2_PHASE_3D_DISCOVERY_PROTOCOL_DRAFT.md) | Layout bank, splits, RNG domains, reset policy, god's-eye sidecar discipline |
| [`V0_2_ONLINE_BRIDGE_CLOSING.md`](V0_2_ONLINE_BRIDGE_CLOSING.md) | The online random-walk regime, its boundary domination, and its right-censoring |
| [`PROTOCOL.md`](../../PROTOCOL.md) | North-star direction only: the world may be chaotic, arbitrary, indifferent — never claims |
| [`FRAMING.md`](../../FRAMING.md) | Umwelt positioning and the anti-over-attribution discipline |

`PREREGISTRATION.md` and the repository-root `README.md` are frozen historical v0.1
documents, read for provenance only.

**Splits.** Phase 3-F opens `discovery` and `validation` layouts. The `confirmatory_test`
split stays sealed and is named here only so it can be refused. **Corrected 2026-08-16
(§21.2):** the discovery split is further divided into `discovery-training` and
`discovery-consolidation`, and `validation` is read-only final evaluation — see §7.0.

---

## 2. Governing objective

> **Prediction stops being the terminal objective. The agent moves because something is
> missing.**

Every phase up to and including 3-E asked the agent to predict. Phase 3-F closes the loop:

```
two-eye perception
→ integrated internal state, including interoceptive hunger
→ action-conditioned anticipation
→ action under internal pressure
→ observed consequence
→ prediction error and/or need resolution
→ state or model correction
→ continued movement under the same pressure
```

The target is **not** optimal navigation, **not** zero residual, **not** perfect prediction,
and **not** a shortest path.

The target is the first Seed agent that **moves with increasing competence and for a
functional reason**.

"Functional reason" is exactly what it says. Hunger here is a bounded scalar internal state
and a valence signal, never a want, an urge, or a desire ([`INSTINCT.md`](../../INSTINCT.md),
naming discipline; [`PROTOCOL.md`](../../PROTOCOL.md), teleology entry).

---

## 3. Hunger is pressure, not direction

This is the load-bearing distinction of the whole phase. Everything else in this contract
exists to keep it true.

A hunger state is **preinstalled** and declared in `instinct.py`. It specifies the **WHAT**:

```
a lack exists and creates internal pressure
```

It must never specify the **HOW**:

```
what resolves the lack
what food looks like
where food is
which direction to move
which action is correct
```

The agent must discover, from its own Umwelt of first-person perceptual experience, which
perceptual histories and which actions correlate with resolving the lack.

> A human experiences hunger without being born knowing where the next meal is, what route
> reaches it, or which object in the current environment will provide it.

Record hunger honestly in the Emergence Ledger (§12) as **hard-coded instinct**. Searching
behavior, food recognition, and the behavior that reaches food may be claimed as **learned**
only if they are not preinstalled anywhere in the code path.

### 3.1 Forbidden agent inputs at inference time

Each of the following converts pressure into direction. Each is forbidden as an input to the
encoder, the integrator, the forward predictor, the learned value, the policy, or the
action-selection path:

* distance to the food source, or any monotone function of that distance;
* bearing, angle, heading hint, or vector to the source;
* any "getting warmer" or approach gradient;
* god's-eye position or coordinates;
* layout identity;
* food identity or `kind` labels;
* target pose;
* route, waypoint, or shortest-path information;
* a privileged flag saying that a candidate action makes progress toward food.

This list is the Phase 3-F specialization of `INSTINCT.md`'s derived-variable strengthening
(2026-07-07): the test is not "does the input name a global coordinate?" but "could the agent
have *produced this number* from what it senses and what it is?"

### 3.2 Permitted agent inputs

* ordered left-eye and right-eye perceptual representations (`z_L`, `z_R`);
* the agent's own previous and current actions;
* the agent's own interoceptive hunger state;
* the agent's own prediction errors;
* the agent's own temporally accumulated internal state.

### 3.3 The god's-eye sidecar

The environment **may** compute contact, hunger resolution, collision, and episode
termination using privileged state — that is world physics, and it is where true geometry
legitimately enters ([`INSTINCT.md`](../../INSTINCT.md), instinct-decision versus
world-enforcement).

Privileged state must live in a **structurally separate god's-eye sidecar**, following the
`PREDICTOR_VISIBLE_FIELDS` / `SIDECAR_ONLY_FIELDS` separation already implemented in
`phase3d_config`. Phase 3-F extends `SIDECAR_ONLY_FIELDS` with at least:
`food_position`, `food_radius`, `agent_food_distance`, `agent_food_bearing`,
`food_contact`, `episode_outcome`, `steps_to_first_contact`.

The separation must be structural, not conventional: the module that selects actions imports
no world module and receives no sidecar record, exactly as `policy.random_walk_action` and
`instinct.random_walk_action` do today (Gate A). The absence of the import is the guarantee.

---

## 4. Food in the world

The first Phase 3-F stage deliberately contains **one reachable food source per layout**.

This is recorded as a **bounded first-stage simplification, not the final position of the
program**. A world that always provides a reachable resolution is easier than the future
world [`PROTOCOL.md`](../../PROTOCOL.md) faces the program toward, where the environment may be
chaotic, arbitrary, indifferent — and may genuinely fail to provide. Worlds that may not
provide, mortality when hunger remains unresolved, and selection across agents belong to
**v0.3**.

Minimal food primitive:

* **one** source per layout;
* physically reachable from the valid start region — the source position is admitted only if
  the disc body (radius `D/2 = 0.5`) can legally occupy it, using the same disc-validity test
  as `layouts._valid_disc_spawn` and `phase3d_resets.sample_reset_pose`;
* perceptually present through the same first-person sensing path as the rest of the world —
  it occludes rays and is rendered into the same horizon strip, exactly as Phase 3-E's object
  participates in raycasting;
* **no** food identity, semantic label, `kind` field, colour channel, or privileged marker in
  the agent-facing payload;
* distinguishable only through the sensory consequences its geometry produces, and through
  the later fact that contact resolves hunger.

The agent **does not perish** in Phase 3-F if hunger is unresolved. An episode simply ends at
its horizon with `h_t` high. Mortality is explicitly deferred to v0.3.

Geometric reachability is necessary and not sufficient; the operative reachability test is
empirical and lives in the exposure-sufficiency guard (§6).

---

## 5. Endogenous drive reduction is the only food-linked teaching signal

Let the agent's hunger be a bounded scalar:

```
h_t ∈ [0, 1]
```

with larger values representing greater unresolved need. `h_t` rises monotonically with
elapsed transitions under a fixed manifested rule and falls only on need resolution.

The **only** food-linked scalar teaching signal permitted is endogenous drive reduction,
**rectified at zero**:

```
r_drive_t = max(0, h_t − h_t+1)
```

**Corrected 2026-08-16 (§21.1), before implementation.** The unrectified difference
`h_t − h_t+1` is negative on every ordinary transition, because hunger rises monotonically
between resolutions. That would pay out a *negative* food-linked signal for merely growing
hungry — an ambient penalty on existing, unrelated to food, and one that a value learner would
absorb as a constant offset while the resolution event competed against it. The rectified form
is the operative definition everywhere in this contract, in the protocol, in the code, and in
every test.

Requirements:

* **ordinary hunger persistence or monotone hunger increase produces exactly zero food-linked
  reinforcement.** `h_t+1 ≥ h_t` on every non-resolving transition, so `h_t − h_t+1 ≤ 0` and
  the rectifier returns exactly `0`. A saturated agent (`h_t = h_t+1 = 1`) likewise receives
  exactly `0`;
* **actual hunger reduction produces a positive bounded teaching signal.** Resolution is the
  only event that lowers `h`, so it is the only event with `r_drive_t > 0`, and `r_drive_t ∈
  [0, 1]` because `h ∈ [0, 1]`;
* **no negative payout is generated merely because hunger increased.** There is no negative
  branch at all: the signal's range is `[0, 1]`, never `[−1, 1]`;
* **proximity, bearing, visibility and food identity never enter `r_drive`.** Its two
  arguments are the agent's own hunger before and after the transition, and nothing else;
* **no** distance, bearing, food identity, visibility, occupancy, or source-progress term
  contributes to `r_drive_t`;
* **no** reward shaping may depend on closeness to food, in any units, at any timescale;
* the hunger transition is agent-accessible because it is a change in the agent's **own**
  interoceptive state;
* the god's-eye environment may determine that contact occurred, but **only the resulting
  hunger change** crosses into the agent's learning path.

Collision, entrapment, or energetic movement costs may exist **only** if separately declared
as intrinsic viability signals in `instinct.py` and in the Emergence Ledger, each with its own
Gate 1 defence and its own local-information declaration. They must not encode food direction
or proximity, and they are never summed into `r_drive_t` — they are reported and, if used,
combined in the action score as separately named terms (§10).

> **Hunger supplies valence, not a route. The agent learns from the accomplished fact that
> its own need changed.**

---

## 6. Credit assignment without privileged direction

A terminal hunger reduction must be able to change the value of **earlier** experienced
states and actions — otherwise the signal is real but useless, and the agent can never move
less accidentally.

Define **one** bounded, auditable learned drive-value mechanism, conceptually:

```
V_drive(b_t, h_t)          or          Q_drive(b_t, h_t, a_t)
```

estimating expected future endogenous hunger reduction from agent-accessible history and the
internally observed `r_drive` alone.

The contract requires:

* temporal-difference learning, return propagation, or one equivalently bounded
  credit-assignment rule — **exactly one**, fixed before the learned-agent evaluation;
* **no** demonstrations, successful routes, expert trajectories, or privileged state labels;
* any replay buffer contains **only** the agent's own experienced agent-facing transitions
  (`b`-inputs, own actions, own hunger, own errors) — never sidecar fields;
* the hunger-resolution event may propagate value backward through experienced history;
* **no** broad value-learning or reinforcement-learning sweep: one discount, one learning
  rate, one target rule, all manifested before the run, in the discipline that gave Phase 3-E
  exactly one online learning rate.

If the forward model is used for action selection, the intended relationship is:

```
predicted_next_state(a) = Forward(b_t, a)
score(a)                = learned expected future drive reduction from predicted_next_state(a)
```

Candidate actions may additionally account for locally predicted collision risk, movement
cost, or model uncertainty **only** when those quantities are derived from permitted
agent-accessible state (§3.2) and from separately manifested instinct signals (§5).

> The action score must never contain progress toward the source as measured by privileged
> geometry.

Before the agent has learned any drive-value structure, exploration uses the **existing
unchanged random-walk policy** (`policy.random_walk_action`, turn uniform in ±20°, forward
uniform in `[0.2, 0.6]`). Random exploration is the bootstrap mechanism, not the final
behavior, and the transition away from it is a manifested schedule (§18), never a knob tuned
on observed performance.

---

## 7. Exposure-sufficiency guard

The first successful contact must be discoverable by the agent's **own unguided
exploration**. "Reachable in principle" is not sufficient: a source may be geometrically
reachable and still have effectively zero probability of accidental discovery within the
bounded experimental horizon. The online bridge is the standing warning — without resets, the
bounded random walk spent 81–83% of its transitions in contact with the boundary and realized
about 48% of its intended distance ([`V0_2_ONLINE_BRIDGE_CLOSING.md`](V0_2_ONLINE_BRIDGE_CLOSING.md)).

### 7.0 The role split — consolidation may not read the evaluation set

**Corrected 2026-08-16 (§21.2), before implementation.** As first written, §12.2 evaluated
consolidation accept/reject on *validation* layouts while §15 read the same layouts as
"unseen". Those cannot both be true: a layout that gates which weight updates survive has
selected the model, and a selection set is not an evaluation set. The correction is a strict
four-role split, and it binds every later section of this contract.

```
discovery-training        plastic updates; the exposure guard; predictor training
discovery-consolidation   accept/reject decisions ONLY
validation-evaluation     read-only final exploratory evaluation
confirmatory              sealed
```

The division follows the repository's existing split authority — a deterministic, fixed-seed
role assignment over the Phase 3-D layout bank, depending on nothing an agent ever observes
(`phase3d_layouts.assign_splits` idiom). The unit may be the layout, the seed, or a manifested
episode bank; whichever is chosen is manifested and hashed before any run.

Binding requirements:

* **plastic updates use `discovery-training`** — predictor, integrator, drive-value, and
  policy gradients see nothing else;
* **accept/reject consolidation decisions use only `discovery-consolidation`** — a candidate
  is retained or discarded on evidence from that role and no other;
* **`validation` is read-only final exploratory evaluation.** It is opened once, at the end,
  after every parameter is fixed;
* **no validation observation, metric, or result may alter** weights, learning rates,
  architecture, preprocessing, the exploration schedule, the consolidation cadence, or the
  acceptance threshold. Reading validation and then changing any of them creates a new
  configuration, and the previous one is reported as abandoned;
* **confirmatory payloads remain sealed**, named only so they can be refused.

Everything in §12.2, §15, and §19 is read under this split.

### 7.1 What the guard must do

Before training any hunger-driven learned policy, run an exposure-sufficiency guard.

The guard must:

* use **`discovery-training` layouts** for the registered criterion, and report
  `discovery-consolidation` separately as a confirming measurement. It never opens validation
  or confirmatory layouts;
* use the **existing unchanged random-walk policy**, with no learned policy, no predictor, no
  residual, and no Phase 3-F result of any kind as evidence — built predictor-free by
  construction, in the idiom of `phase3e_sensory.assert_predictor_free()`;
* measure accidental food-contact frequency over independent episodes and seeds;
* treat food contact **only** as a god's-eye sidecar event;
* verify that the planned training exposure contains a nonzero and operationally sufficient
  number of accidental resolutions from which learning can begin;
* verify that the task is **not already trivially solved** by random walk;
* freeze food placement rules, episode horizon, and world scale before the learned
  hunger-driven agent is evaluated;
* record all calibration results and seeds in a hashed guard artifact;
* never provide encounter probability, contact counts, or source information to the agent.

### 7.2 The exposure shape, and the ladder that resolves it

Fixed **before** the guard runs, so the criterion below is a test and not a description:

| Quantity | Value | Where it comes from |
|---|---|---|
| world | 20 × 20, 3 central objects | `layouts.WORLD_W/H`, unchanged since v0.1 |
| body | disc, `D = 1.0`, radius 0.5 | [`V0_2_BINOCULAR_CONTRACT.md`](V0_2_BINOCULAR_CONTRACT.md) §2 |
| action support | turn ±20°, forward `[0.2, 0.6]` | `policy.py`, unchanged |
| episode end | food contact **or** the horizon, whichever first | — |
| guard sample | 8 `discovery-training` layouts × 4 seeds × 64 episodes = **2,048 episodes** | Phase 3-D layout bank; Phase 3-E unit discipline |
| planned stage-1 training exposure, per learned condition | 8 `discovery-training` layouts × 4 seeds × 32 episodes = **1,024 episodes** | the 200-resolution floor below |
| consolidation exposure, per condition | 8 `discovery-consolidation` layouts × 4 seeds × 8 episodes = **256 episodes** | accept/reject evidence only |
| evaluation exposure, per condition | 8 `validation` layouts × 4 seeds × 16 episodes = **512 episodes** | unseen layouts, read-only, opened once |

Each episode draws its own start pose from the existing disc-valid pose sampler; the food
position is drawn once per layout, from a dedicated RNG domain, and is fixed for the phase.

**The horizon and the food radius are resolved by a ladder, not typed.** §7.3 always permitted
adjusting the bounded first-stage geometry or horizon before any learned-agent result. That
adjustment is hereby **mechanized** rather than left to judgement, in the discipline of Phase
3-E's ray-aligned ladder: one index, two quantities moving together, every rung recorded, no
target ever lowered.

```
rung k:   horizon_k = 64 + 32k        radius_k = 1.00 + 0.20k        k = 0 … 6
```

Rung 0 is exactly the shape this contract first fixed (`H = 64`, `r = 1.0`). The guard climbs
the ladder in order and selects the **first** rung that satisfies **all four** criteria of
§7.2.1. If no rung does, the guard fails and §7.3 applies. The whole ladder table — every
rung's rate, interval, median, and coverage — is recorded in the hashed guard artifact whether
it passed or not.

### 7.2.1 The numerical exposure-sufficiency criterion

Let `p̂` be the observed per-episode accidental food-contact rate under the unchanged
random-walk policy over the guard episodes of the rung, and let `[p_lo, p_hi]` be its 95%
Wilson interval. **All four conditions must hold.**

1. **Sufficiency.** `p_lo ≥ 0.20`.
   At `p = 0.20` the planned 1,024-episode training exposure yields an expected
   `≥ 204` accidental resolutions, clearing the declared floor of **200 accidental
   resolutions**.
2. **Non-triviality.** `p_hi ≤ 0.80`, **and** the median transitions-to-first-contact over
   contacting episodes is `≥ 8`. A source found in the first few steps of most episodes is a
   source the agent is effectively standing on.
3. **Coverage.** Every `discovery-training` layout records `≥ 8` contacts across its guard
   episodes, **and** `≥ 90%` of the 32 `(layout, seed)` cells record `≥ 1`. This forbids a
   "sufficient" aggregate produced by two lucky layouts.
4. **Empirical reachability.** Condition 1 is the reachability test. A geometric reachability
   proof is not accepted as a substitute; a source the random walk never reaches is not
   reachable for the purposes of this experiment.

**Where the floor of 200 comes from, stated honestly.** No measurement in this repository
determines how many terminal events a bounded temporal-difference estimate over this state
space needs. 200 is a **declared design floor**, fixed in advance precisely so it cannot be
lowered after a disappointing guard, in the same discipline that made the Phase 3-E guard
report `PASS_AT_RECORDED_BOUND` with a numeric shortfall rather than move a target. If the
first stage shows it was wrong, that is a finding recorded for the next stage, not a licence
to retune this one.

### 7.3 On failure

If the ladder exhausts without a passing rung, adjust **only** the bounded first-stage
exposure geometry or horizon — food radius, arena inset, food placement band, episode horizon
`H`, number of episodes — **before any learned-agent result is observed**, and record every
adjustment with its guard re-run. Do **not** add a direction signal, an approach reward, a
proximity bonus, a
visibility bonus, or any privileged cue.

If the guard cannot be satisfied within the bounded first-stage geometry, Phase 3-F reports
`exposure_insufficient` and stops. That is a finding about the Umwelt and the policy, and it
is reported as one.

> This guard ensures that learning is **possible**. It does not ensure that learning
> **succeeds**.

---

## 8. Step Zero — uniform delivery from both eyes

This is a **prerequisite**, not the scientific objective of Phase 3-F.

Phase 3-E established that the inherited `BitImageProcessor` preprocessing
(`pipeline.DINOV2_PREPROCESSING`: resize shortest edge to 256, then centre-crop 224 × 224)
retains only the middle 25% of each `64 × 224` strip:

```
19 of 77 rays per eye
approximately 30° of each eye's 120°
left encoded window:  [+15°, +45°]
right encoded window: [−45°, −15°]
jointly encoded binocular overlap: none
```

A compact object centred directly ahead can disappear from the encoded input while sitting
squarely in both uncropped retinal strips. For a hunger task this is an uninterpretable
failure mode: the source can leave the encoded representation **exactly when the agent turns
toward it**, and every downstream null would be unattributable.

Before the hunger experiment, perform **one** bounded pipeline comparison:

```
legacy centre-crop preprocessing
versus
one predeclared full-strip-preserving preprocessing candidate
```

Held identical across the two arms: frozen DINOv2-small weights and their committed
`param_sha256`; the same rendered strips; the same worlds, seeds, poses, actions, and
morphology. **Exactly one** variable moves.

Requirements:

* do **not** sweep multiple resizing, crop, padding, or FOV alternatives;
* select and register **one** explicit full-strip-preserving transformation **before** running
  the comparison (§18 records the recommended candidate and its freeze point);
* process both eyes uniformly and symmetrically — the same transform, the same constants, no
  per-eye special case;
* preserve the legacy pipeline unchanged and reproducible, including `verify_processor`'s
  drift check against the legacy constants;
* register the new preprocessing as a **new** `perception_pipeline_manifest`
  (`pipeline.build_perception_pipeline_manifest`) with its own `manifest_sha256`;
* report **encoded coverage per eye** (retained columns, retained ray indices, retained
  degrees);
* report **whether bearing 0° is encoded**;
* report **whether any jointly encoded binocular overlap survives**;
* validate the derived aperture directly against the frozen encoder by bearing sweep, in the
  idiom of `test_encoded_aperture_predicts_the_real_encoder`, rather than asserting it from
  the constants alone;
* choose, for the Phase 3-F hunger experiment, the pipeline that processes both eyes
  uniformly and includes the frontal field.

This is a **bounded pipeline-transition audit**, not a new morphology, FOV, resolution, or
preprocessing research campaign.

---

## 9. Consequence of changing preprocessing

> **Frozen encoder weights do not make latents comparable when preprocessing changes.**

The full-strip pipeline changes the effective latent geometry even though the DINOv2
`param_sha256` remains bit-identical. This is the exact drift `pipeline.verify_processor`
exists to catch, applied deliberately rather than accidentally.

Therefore:

* legacy v0.1, Lexical Consensus, Stage B, online-bridge, and Phase 3-E latents remain valid
  **only** under their recorded legacy pipeline;
* **no** old `f_self` checkpoint may be fed new full-strip latents and treated as a valid
  predictor;
* raw prediction residuals must **not** be compared directly across incompatible latent
  geometries — no Phase 3-F residual is placed beside a Phase 3-D/3-E number as if the two
  measured the same thing;
* Phase 3-F reuses the established forward-model **architecture**, action-conditioning
  contract, loss discipline, and audit structure ([`V0_2_STAGE_B_CONTRACT.md`](V0_2_STAGE_B_CONTRACT.md)
  §6, §7.3, §14) — but **not** the old trained checkpoint weights;
* new latents are generated under the selected Phase 3-F pipeline;
* new predictor instances are trained on those latents **before** they are used for
  candidate-action anticipation;
* if a predictive comparison between preprocessing arms is ever made, **each arm requires its
  own matched predictor training** — an arm evaluated with the other arm's predictor measures
  the mismatch, not the pipeline.

The old pipeline is **not** retroactively repaired or invalidated, and no earlier result is
restated. Phase 3-F creates a **new manifested perceptual lineage**, recorded as such.

---

## 10. Integrated sensorimotor state

Define a minimal temporally persistent internal state:

```
b_t = Integrator(
    z_left_t,
    z_right_t,
    hunger_t,
    b_t-1,
    action_t-1,
    error_t-1
)
```

Require **one** bounded, auditable recurrent integrator. **No architecture sweep**: one
family, one width, one initialization rule, manifested before the run.

Required properties:

* left/right eye identity remains **ordered and auditable** — the ordered `[z_L; z_R]`
  convention of [`V0_2_BINOCULAR_CONTRACT.md`](V0_2_BINOCULAR_CONTRACT.md) §8 is structural
  and never inferred;
* both eyes use the **same** frozen encoder and the **same** preprocessing;
* neither eye is privileged by construction;
* the integrator **may** learn agreement, complementarity, and conflict between the eyes;
* it receives **no** hand-authored correspondence, disparity channel, interocular distance,
  angle, or geometric label;
* it retains temporal context, so one ambiguous observation need not determine behavior;
* **per-eye information remains separately recoverable**: a linear decoding probe from `b_t`
  back to `z_L` and to `z_R` is reported per eye, so "fusion silently discarded one eye" is
  measured rather than assumed. The probe is a diagnostic and is **never** an agent input;
* movement may serve **both** hunger resolution and active perception, and the contract does
  not require the two to be separable.

Do **not** claim that the integrated state constitutes semantics, understanding, meaning, or
consciousness ([`FRAMING.md`](../../FRAMING.md), anti-over-attribution).

---

## 11. Anticipation and action

From the integrated state the agent estimates the likely perceptual consequence of each
available action using **newly trained Phase 3-F forward predictors**:

```
predicted_next_state(a) = Forward_phase3f(b_t, a)
```

Candidate actions are drawn from a fixed, manifested finite candidate set over the **same**
`(turn_rad, forward)` support the random walk uses. The support does not change; only the
selection among candidates does.

Action selection is conditioned on:

* the integrated first-person state `b_t`;
* the agent's own hunger `h_t`;
* learned expected future drive reduction (§6);
* permitted local viability signals (§5), each named separately in the score;
* uncertainty derived from the agent's own model.

Do **not**:

* hard-code action outcomes;
* implement rules such as `if wall ahead, turn`;
* score actions using true source distance;
* feed food identity or source position into the value mechanism;
* provide a route, a waypoint, or an action demonstration.

Log in an **audit sidecar**, per transition:

* candidate actions considered;
* predicted consequences;
* selected action;
* hunger state `h_t`;
* learned drive-value estimates per candidate;
* any intrinsic collision or movement-cost components, separately;
* prediction error after acting;
* the subsequent internal-state correction;
* whether later hunger resolution occurred, and when.

> The logs are **evidence** and are never agent input. Nothing written to the audit sidecar
> may be read back by any module on the perception → integration → prediction → selection
> path.

---

## 12. Two timescales of adaptation

### 12.1 Fast accommodation

The internal state updates every transition:

```
new evidence → updated b_t → different next anticipation or decision
```

This is the **primary** mechanism for immediate correction, and it requires no weight change
at all. It is the mechanism most likely to produce the "recovers from a wrong anticipation"
behavior in §14.

### 12.2 Slow plastic consolidation

Predictor, integrator, drive-value, or policy weights may change only through a bounded
plastic process, after evidence accumulates. Phase 3-E is the reason this is bounded:

> **Weight movement is not evidence of improvement.**

25,600 real online updates moved the weights by a mean L2 of 1.366 and bought a late-window
difference from the frozen anchor of −0.0004 — a coin flip — while costing static-world
prediction in 80 of 80 units ([`V0_2_PHASE_3E_CLOSING.md`](V0_2_PHASE_3E_CLOSING.md) §7, §9).

Required, conceptually:

```
stable model  = consolidated reference
plastic model = candidate adaptation
```

built on the `f_anchor` / `f_online` pattern already implemented in `phase3e_online`, with
the causal update ordering of `OnlineAccommodator` preserved: score the pre-update
prediction, then update, and use updated parameters only from the next transition onward.

A candidate change may be **consolidated** only when evidence **drawn from
`discovery-consolidation` and from nowhere else** (§7.0) shows that it:

* improves future prediction and/or hunger-resolution behavior;
* preserves positive action sensitivity;
* does not materially destroy previously learned self-prediction;
* holds across **more than one transition and more than one accidental trajectory**;
* does not depend on privileged source information.

Require:

* a **stable reference** whose parameter hash is verified unchanged;
* **bounded** plasticity — one learning rate, one cadence, no scheduler, no sweep;
* an **auditable accept/reject** (retain/discard) record per consolidation decision, with the
  evidence that produced it;
* a **recovery path**: when plastic adaptation degrades behavior, the stable reference is
  restored and the event recorded.

**Self-modification** here means internal-state and parameter updates. It never means
arbitrary source-code rewriting. The hunger need, the body definition, the action space, the
manifested viability boundaries, and the stable recovery reference are **not rewritable**
during Phase 3-F.

---

## 13. Emergence Ledger

[`INSTINCT.md`](../../INSTINCT.md) defines the Emergence Ledger (Gate C) as **deferred law,
operative once behavior beyond the random walk exists**. Phase 3-F is that point. Gate C
becomes **operative** here.

Every reported behavior must be classified into **exactly one** origin:

```
hard-coded world physics
hard-coded instinct
learned predictor / integrator / value / policy
artifact or debugging intervention
```

(`INSTINCT.md`'s fifth origin, *inter-agent interaction*, is structurally empty in Phase 3-F:
there is one agent. It is listed as empty rather than dropped.)

Recorded **in advance**:

| Origin | Entry |
|---|---|
| **Hard-coded instinct** | Hunger exists and creates internal pressure; its bounded scalar dynamics; any separately declared viability signal |
| **Hard-coded world physics** | Actual food contact resolves hunger; collision, impenetrability, episode termination |
| **Learned** | Which perceptual histories correlate with resolution; which behavior reaches it; the integrator's use of the two eyes; the drive-value estimate |
| **Not permitted as an emergence claim** | Anything supplied through hard-coded direction, route, source identity, or privileged progress |

> **If a behavior cannot be classified into exactly one origin, it cannot be claimed.**

The statement "**the agent searches**" may be made **only** if searching emerges from learned
behavior rather than from a preinstalled search routine. There is no exploration heuristic in
`instinct.py` beyond the declared unbiased random walk, and adding one would move "searching"
into the hard-coded row permanently.

**Gate 1 defence for hunger, stated explicitly.** Hunger is something we pre-install that
could not be bootstrapped from prediction error alone: a self-supervised predictor has no
lack. Admitting it therefore costs us the right to call *having a need* emergent — and we
accept that cost knowingly, in exchange for the right to ask whether *resolving* it is
learned. That is the whole trade, written down before the result.

**Gate 2 still binds.** Every instinct input must be expressible from the agent's own state
or first-person perception. Hunger qualifies because it is **interoceptive**: it is a property
of the agent's own body, not a reading of the world.

---

## 14. Controls

Run with the same worlds, seeds, action space, hunger dynamics, episode horizon, and exposure
budget:

1. **hunger-driven integrated two-eye agent** (the condition under test);
2. **existing unchanged random-walk baseline**;
3. **single-eye ablation**, with encoded angular coverage matched where feasible, or with the
   remaining coverage difference reported explicitly and carried into every reading of the
   comparison;
4. **two-eye agent without learned temporal integration**, using the simplest ordered
   representation (the ordered pair, no recurrence, no persistent state).

Requirements:

* **no** broad architecture or hyperparameter sweep;
* two-eye superiority may **not** be attributed to integration when parameter count or
  encoded coverage explains it;
* use a capacity-aware implementation, or report the remaining capacity difference with
  parameter counts, in the discipline of [`V0_2_STAGE_B_CONTRACT.md`](V0_2_STAGE_B_CONTRACT.md) §6.4
  and the 2026-07-25 duplicated-channel amendment;
* preserve **identical agent-facing information** across conditions except for the intended
  ablation;
* **never** provide privileged food information to any learned condition.

Any advantage is a **package-level** result about this body, this pipeline, this exposure and
this policy — never an isolated claim about binocularity, disparity, or separation.

---

## 15. Completion criteria

Phase 3-F succeeds if, **on unseen layouts** — the `validation` role of §7.0, which trained
nothing and gated no consolidation decision, opened once after every parameter is fixed; the
confirmatory split stays sealed — the hunger-driven integrated agent demonstrates:

* a higher hunger-resolution rate than random walk;
* encounters that become **less accidental** across experience;
* fewer collisions and entrapments than random walk;
* more efficient successful trajectories;
* behavioral correction after a wrong anticipation or a blocked route;
* continued movement under the same hunger pressure after correction;
* evidence that **both eyes** contribute;
* an advantage over the single-eye and non-integrated controls **not explained only** by
  parameter count or encoded coverage;
* preserved positive action sensitivity;
* no material destruction of previously learned self-prediction;
* drive-value estimates based **only** on endogenous hunger reduction and agent-accessible
  experience.

**Experimental units are episodes, layouts, and independent seeds — never individual
transitions.** Every aggregate is reported with an interval, never a point estimate
([`V0_2_SCOPE.md`](V0_2_SCOPE.md), method carried from v0.1), and per-layout and per-seed
breakdowns accompany every headline number, as in Phase 3-E §8.

Perfection, optimal paths, and zero residual are **not** required.

If the agent does not outperform the controls, the report names the **first broken link**:

```
accidental resolution exposure
→ endogenous drive signal
→ temporal credit assignment
→ two-eye evidence
→ integrated state
→ useful anticipation
→ action under pressure
→ environmental consequence
→ correction
→ continued movement
```

A **null result with a named broken link remains valid**, and nothing — not the learning
rate, not the exposure, not the food geometry, not the architecture — is tuned in response
to it inside the same stage.

---

## 16. Plain-language completion criterion

> Put the agent in a 2D world it has not seen. It is hungry. Nobody tells it what food is,
> where it is, or whether any action is getting closer. At first it can only explore. If it
> encounters food, its own hunger disappears. Across experience, it should learn which parts
> of its perception and behavior preceded that resolution, move less accidentally, avoid
> walls, recover from mistakes, and keep going under the same pressure. Remove one eye, or
> stop integrating the two streams, and it should do worse.

---

## 17. Explicit non-goals

* mortality, selection, and worlds that may fail to provide food — **v0.3**;
* a learned policy trained to optimality;
* goal-conditioned navigation;
* route planning;
* distance or bearing rewards;
* user-supplied maps;
* natural-language instructions;
* simulated traffic systems;
* multiple agents;
* flocking or collective emergence;
* proving stereo disparity;
* a general world model;
* production navigation;
* unrestricted self-modifying code;
* broad preprocessing comparisons beyond the single Step Zero pipeline audit;
* any claim of semantics, understanding, wanting, or consciousness.

---

## 18. Numbering and scope amendment

[`V0_2_SCOPE.md`](V0_2_SCOPE.md) (2026-07-20) assigns **need, mortality, and learned policy**
to v0.3.

Phase 3-F brings **need** and the **first learned hunger-driven action selection** into v0.2,
while leaving **mortality and selection** in v0.3. This is a real scope change and is recorded
as a dated append-only note in `docs/results/v0_02/V0_2_SCOPE.md` (2026-08-16). It is not absorbed silently.

> **v0.2 ends with an agent that moves because something is missing and can learn from
> resolving that lack. v0.3 adds the possibility that the world does not provide, that
> unresolved need has terminal consequences, and that selection acts on the resulting
> differences.**

No other existing document is changed by Phase 3-F.

---

## 19. Open decisions

Few, concrete, and each with a resolution rule, a freeze point, and a list of what may **not**
be tuned using learned-agent performance. There are no bare `TBD` markers.

**Standing rule for all ten.** None may be resolved by inspecting any learned-agent outcome
metric — hunger-resolution rate, trajectory efficiency, collision rate, drive-value magnitude,
or any comparison against a control. A decision resolved that way creates a new
configuration, and the previous one is reported as abandoned.

| # | Decision | Resolved by | Frozen before |
|---|---|---|---|
| 1 | **The single bounded recurrent integrator** | Capacity-matching arithmetic against controls 3 and 4, plus the existing Stage B trunk width (512) and latent width (768). Recommended: one gated recurrent cell over the ordered concatenation `[z_L; z_R; h; a_t−1; e_t−1]`, hidden width chosen so total learned parameters are comparable across conditions | any learned-agent training |
| 2 | **Exact food geometry** (shape, radius, placement band, contact radius) | The exposure-sufficiency guard (§7) and the disc-validity test; radius chosen so the source occupies a measurable number of rays under the selected pipeline, following the Phase 3-E occupancy method — never by inspecting learned behavior | the guard's final run |
| 3 | **Hunger initialization and scaling** (`h_0`, per-transition increment, resolution amount) | The episode horizon `H = 64`: the increment is set so `h_t` traverses a useful part of `[0, 1]` within one horizon; `h_0` and the resolution amount fixed by arithmetic, not by tuning | the guard's final run |
| 4 | **The numerical exposure-sufficiency threshold** | **Already fixed** in §7.2: `p_lo ≥ 0.20`, `p_hi ≤ 0.80`, median steps-to-contact `≥ 8`, per-layout `≥ 8` contacts, `≥ 90%` of cells `≥ 1`, floor of 200 expected resolutions | recorded as frozen by this document |
| 5 | **The single temporal credit-assignment mechanism** | One choice among TD(0), n-step return, or Monte-Carlo return propagation, selected on implementation simplicity and auditability alone. Recommended: **TD(0)** with one manifested discount and one learning rate | any learned-agent training |
| 6 | **The drive-value representation** | `V_drive(b_t, h_t)` versus `Q_drive(b_t, h_t, a_t)`. Recommended: `V_drive`, scored through `Forward_phase3f(b_t, a)`, because it needs no discrete action head and keeps the action support unchanged | any learned-agent training |
| 7 | **The exploration-to-learned-action transition** | A manifested schedule on episode index: pure random walk for the first `K` episodes, then a fixed exploration rate over the scored candidates. `K` is set from the guard's contact rate so the learned phase begins with a stated expected number of resolutions in the buffer — never from learned-agent performance | any learned-agent training |
| 8 | **The slow consolidation rule** | The accept/reject criteria of §12.2, evaluated on **`discovery-consolidation`** layouts (never validation — §7.0) at a manifested episode cadence; cadence set by arithmetic on the exposure, not by observed gains | any learned-agent training |
| 9 | **Capacity and coverage matching for controls** | Parameter counts computed by `stage_b_model.parameter_count`; encoded angular coverage computed from the selected pipeline manifest. Where exact matching is impossible, the residual difference is reported and carried into interpretation | the control runs |
| 10 | **The exact full-strip preprocessing candidate** | One transformation, registered before Step Zero runs. Recommended: replace `resize(shortest_edge=256) + center_crop(224)` with a direct resize of the whole `64 × 224` strip to `224 × 224` and `do_center_crop = False`, leaving rescale, normalization, and RGB conversion bit-identical. Under it each eye's full 120° is encoded, bearing 0° falls inside both eyes, and the morphology's 60° binocular overlap survives into the latent — all three to be **verified by bearing sweep against the frozen encoder**, not assumed | Step Zero's comparison run |

---

## 20. What this document does not do

* It starts **no** implementation. No Phase 3-F module, configuration, manifest, dataset,
  test, notebook, or experiment directory exists.
* It authorizes **no** run — not Step Zero, not the guard, not training, not evaluation.
* It opens **no** sealed split, and it reopens **no** closed phase.
* It changes **no** frozen, closing, or result document.
* It creates **no** metric, threshold, or decision rule for any earlier phase, and no number
  in this document is a decision rule for Phase 3-D or Phase 3-E.

The next step after this contract is a separate, explicitly authorized implementation plan.

---

## 21. Corrections

### 2026-08-16 — Two ambiguities closed before implementation

Applied **before** any Phase 3-F code, configuration, manifest, or measurement existed, so no
result, threshold, or decision rule is rewritten by them. Both are corrections of internal
inconsistency, not changes of scientific intent. The 2026-08-16 contract commit is not amended
or rewritten; these entries are appended to it.

#### 21.1 Endogenous drive arithmetic is rectified at zero

**Was:** `r_drive_t = h_t − h_t+1` (§5).

**Is:** `r_drive_t = max(0, h_t − h_t+1)`.

**Why.** Hunger rises monotonically between resolutions, so the unrectified difference is
**negative on every ordinary transition**. That is a food-linked negative payout for merely
existing — an ambient penalty unrelated to food, which a value learner absorbs as an offset
and which the resolution event then has to overcome. It also contradicted §5's own first
requirement, which already stated that ordinary transitions provide exactly zero.

**Consequences, applied throughout.** The signal's range is `[0, 1]`, never `[−1, 1]`.
Ordinary hunger persistence or increase produces exactly zero food-linked reinforcement; only
an actual reduction in `h` produces a positive bounded signal; no negative payout exists at
all; and proximity, bearing, visibility, and food identity remain absent from both arguments.
§5, §6, §15, and §19 read under the rectified definition, and the implementation and its tests
assert the rectified arithmetic directly.

#### 21.2 The consolidation/evaluation firewall

**Was:** §12.2 evaluated consolidation accept/reject on validation layouts, while §15
described the same layouts as unseen.

**Is:** the four-role split of §7.0 — `discovery-training`, `discovery-consolidation`,
`validation-evaluation`, `confirmatory` (sealed).

**Why.** A layout that decides which weight updates survive has selected the model. Reporting
the same layouts afterwards as an unseen evaluation would be exactly the discovery/confirmation
leak the program forbids everywhere else, one firewall lower down. The two sentences could not
both be honoured, so the stricter one wins.

**Consequences, applied throughout.** Plastic updates and the exposure guard's registered
criterion use `discovery-training`; accept/reject decisions use `discovery-consolidation` and
nothing else; `validation` is read-only and opened once, after every parameter is fixed; no
validation observation may alter weights, learning rates, architecture, preprocessing, the
exploration schedule, the consolidation cadence, or the acceptance threshold; confirmatory
payloads stay sealed. §1, §7.0, §7.1, §7.2, §12.2, §15, and §19 #8 read under this split.

### 2026-08-17 — §21.3 The fourth condition is capacity-matched

Applied **before** any formal Phase 3-F job existed, so no formal scientific artifact is
rewritten. The engineering smoke produced under the previous definition is retained beside
the corrected one rather than relabelled.

**Was** (§14, fourth control): *"two-eye agent without learned temporal integration, using
the simplest ordered representation"* — implemented as the raw ordered concatenation, with
**zero** integrator parameters.

**Is:** `hunger_two_eye_stateless_capacity_matched` — learned instantaneous two-eye fusion,
`Linear(772, 768) → GELU → Linear(768, 256)`, **790,528** parameters against the recurrent
cell's **791,040**.

**Why.** "The simplest ordered representation" made the fourth condition differ from the
condition under test in **two** variables at once: temporal persistence *and* roughly 791,000
parameters. Any advantage of the recurrent integrator over it would have been explained
equally well by capacity, which is precisely the confound §14 already forbids one paragraph
earlier — *"two-eye superiority may not be attributed to integration when parameter count or
encoded coverage explains it."* The contract contradicted itself, and the stricter half wins.

**What the comparison now isolates:**

```
capacity-matched instantaneous two-eye fusion
versus
capacity-matched recurrent two-eye integration
```

Both conditions receive the same current-transition inputs, emit the same 256-wide belief,
feed the same forward model, value head and action-selection machinery, and agree on
parameter count to **0.065%**. The single remaining difference is temporal persistence, and
the stateless control satisfies *same current inputs → same output* mechanically, verified
against divergent walked histories rather than asserted.

**What it does not isolate.** Not stereo disparity, not encoded angular coverage, not
parameter count. It isolates temporal persistence under the registered two-eye pipeline, and
no stronger reading is licensed.

**Consequences.** §14's fourth row and §19 #9 read under this definition; the protocol
revision advances to `swm-p3f-0.2-exploratory` and the campaign identity is recomputed; the
retired identity `hunger_two_eye_non_integrated` is refused by name wherever it appears, so a
stale artifact is rejected rather than silently reinterpreted. Nothing else in this contract
changes — the drive signal, hunger dynamics, food geometry, Step Zero, the perception
lineage, the exposure guard and its selected rung, the credit-assignment rule, the split
roles and the sealed reserve are all untouched.
