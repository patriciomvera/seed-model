# V0.2 — Phase 3-D (dynamic-world discovery): **PROTOCOL DRAFT**

> # DRAFT — NOT FROZEN — NOT A PREREGISTRATION
>
> **This document cannot authorize a discovery run.** Every scientific parameter in it is a
> **candidate awaiting Pato's approval**. No value here is frozen, no hypothesis is registered,
> no threshold is set, and no direction is predicted. The `WORLD_DYNAMICS_MANIFEST` required by
> [`V0_2_SCOPE.md`](V0_2_SCOPE.md) before **any** first dynamic-world observation is **not**
> frozen. The discovery entry point refuses to start while any of this is true, and
> `phase3d_config.PROTOCOL_STATUS` is `DRAFT_NOT_FROZEN` in the repository itself.

## 1. Status, identity, and authority

**Status:** draft. **Date:** 2026-08-09.

| Item | Value |
|---|---|
| Experiment id | `phase_3d_discovery_v1` (`phase3d_config.EXPERIMENT_ID`) |
| Protocol version | `swm-p3d-0.1-draft` (`phase3d_config.PROTOCOL_VERSION`) |
| Protocol status | `DRAFT_NOT_FROZEN` (`phase3d_config.PROTOCOL_STATUS`) |
| Arm | `v02_binocular` only (`phase3d_config.ARM`) |
| Phase | Phase 3-D — **full dynamic-world discovery**, conditional on a non-null Phase 3-D0 screen |

### 1.1 Governing documents

| Document | Role |
|---|---|
| [`V0_2_SCOPE.md`](V0_2_SCOPE.md) | The prospective authority. The 2026-07-20 Phase-3 factorial section, the predictor contract ("detection before accommodation"), the temporal-observability limit, and the `WORLD_DYNAMICS_MANIFEST` requirement all bind this draft |
| [`V0_2_STAGE_B_CONTRACT.md`](V0_2_STAGE_B_CONTRACT.md) §14 | The authoritative metric contract: loss = `cos + 0.10·MSE`; selection and reporting = **cosine only**; `PSS = 1 − E_model/E_copy`; `ADI = 1 − E_model/E_shuffle` |
| [`V0_2_ONLINE_BRIDGE_CLOSING.md`](V0_2_ONLINE_BRIDGE_CLOSING.md) | Where `f_self` comes from, the observed right-censoring, and the spatial-sampling lesson that motivates §13 |
| [`V0_2_ONLINE_RANDOM_WALK_PROTOCOL.md`](V0_2_ONLINE_RANDOM_WALK_PROTOCOL.md) | The frozen bridge protocol; the source of the checkpoints, the layout-generation family, and the seed-derivation idiom |
| [`V0_2_BINOCULAR_CONTRACT.md`](V0_2_BINOCULAR_CONTRACT.md) | The frozen sensory morphology — unchanged by this phase |
| [`V0_2_PHASE_3D_IMPLEMENTATION_PLAN.md`](V0_2_PHASE_3D_IMPLEMENTATION_PLAN.md) | Modules, interfaces, schemas, tests, build order, packaging, and the blockers |
| `v0_2/seed_world/phase3d_config.py` | The single source of every name, schema version, structural constant, and candidate decision cited here |

`docs/PREREGISTRATION.md` and the repository-root `README.md` are **frozen historical v0.1
documents**, read for provenance only. They are **not** prospective authority for Phase 3-D.
The obsolete lexical tier-transfer hypothesis is not reintroduced, restored, or referenced as a
live claim anywhere in this phase.

### 1.2 What this draft does not do

- It does **not** preregister a hypothesis, a direction, an effect size, or a threshold.
- It does **not** preregister a **double dissociation**. The 2026-07-20 SCOPE entry explicitly
  rejected that framing as too strong, and this draft does not reintroduce it.
- It does **not** require exogenous residuals to be **perceptually invariant to action**
  (see §2.2).
- It does **not** open the sealed confirmatory split, and contains `SPLIT_CONFIRMATORY` only so
  that it can be **refused by name**.
- It does **not** train `f_dynamic` (§22).

### 1.3 The Phase 3-D0 screen comes first, and this draft does not skip it

`V0_2_SCOPE.md` (2026-07-20, phased workflow, and the 2026-07-20 minimal-critical-path entry)
puts a cheap screen **before** the full discovery phase:

> **Phase 3-D0 — Dynamic-world screening.** Before the first dynamic observation, the screening
> rule and the `WORLD_DYNAMICS_MANIFEST` are frozen. Frozen `f_self` is evaluated on
> discovery-only, matched dynamic-vs.-static pairs using an **unstratified `Δ_world`**. If the
> registered screen finds no detectable residual, v0.2 closes as
> `discovery_null_no_confirmation`.

That ordering binds this draft, and this draft does not quietly absorb it. Two consequences are
recorded here so neither can be lost:

1. **The first dynamic-world observation of any kind belongs to Phase 3-D0, not to Phase 3-D.**
   Its screening rule and the `WORLD_DYNAMICS_MANIFEST` must be frozen before it. Neither is
   frozen today.
2. **One instrument serves both phases.** Phase 3-D0's unstratified `Δ_world` is
   `E_MC − E_SC` computed by exactly the machinery described here (§3–§5), so the screen needs
   no separate apparatus and buys no separate assumptions. What differs is not the measurement
   but what may be concluded from it: 3-D0 decides only whether the elaborate dissection of
   Phase 3-D is worth building at all.

The infrastructure this draft describes is therefore the infrastructure for **both** the screen
and the full phase. It is deliberately built before either is authorized, because the
build-ordering rule of `V0_2_SCOPE.md` relaxes no control that gates confirmation — and because
building it is not the same as running it.

---

## 2. The scientific question

> **Given an `f_self` predictor trained exclusively in the static binocular world, what
> structure appears in its residual when part of the world changes autonomously, and how are
> self-caused and exogenous perceptual change related within this Umwelt?**

This is a question about **structure**, asked of data that does not yet exist. It has no
predicted answer in this document. "What structure appears" includes the answer *none that this
instrument can resolve*, and that answer is a finding.

### 2.1 Why the question is asked of a frozen predictor

The SCOPE predictor contract — **detection before accommodation** — makes this the primary
reading. `f_self` is trained only in the binocular **static** world, its weights are frozen
before any dynamic-world observation, and they are never updated on autonomous motion.
Evaluating that frozen predictor on matched static/dynamic pairs asks whether change outside
the learned reafferent model is **detectable**. Training a predictor on dynamic data asks a
different question, and asking both at once would let accommodation to world dynamics be
mistaken for detection of non-self change.

### 2.2 The independence that is required, and the one that is not

The required independence is independence of the **autonomous process in world coordinates**:
the object's trajectory must not consume, condition on, or respond to the agent's actions, its
pose, its percepts, or its collision state. This is enforced structurally (the `world` RNG
domain is disjoint from `policy`; the dynamics module receives no agent state) and asserted by
automated checks, exactly as the SCOPE `WORLD_DYNAMICS_MANIFEST` entry requires.

**Perceptual invariance to action is not required and is not expected.** An object's trajectory
can be entirely action-independent in world coordinates while its perceptual effect depends
strongly on the agent's pose, its distance to the object, occlusion by other geometry, binocular
disparity, view direction, and the action-produced change in viewpoint. Requiring additive
separability of the two causes' perceptual effects would smuggle a guessed-clean expectation
onto a guessed axis — precisely the v0.1 error this program exists to avoid.

The measured consequence of that non-separability has a name in this design: the interaction
term `I` (§4). A large `I` is **not** a refutation of a self/world boundary. It may be evidence
that this sensory body makes the two causes' local perceptual effects inseparable — a finding
about the Umwelt, not a failure of the agent or of the instrument.

### 2.3 Discovery, not confirmation

**Phase 3-D is discovery, not confirmation.** It exists to find out which axis, if any, carries
signal worth registering. It cannot confirm anything, it emits no verdict, and no quantity it
produces may be read as support for a hypothesis. This is restated at §22 and is not a
formality: it is the firewall the whole phase ordering is built around.

---

## 3. The four factorial cells

The instrument is the causal 2×2 factorial of [`V0_2_SCOPE.md`](V0_2_SCOPE.md) (2026-07-20):
**action condition** (correct vs shuffled) × **branch** (static object vs moving object).

| Cell | Branch | Action condition | Meaning |
|---|---|---|---|
| `E_SC` | `static` | `correct` | The object is held at its counterfactual static position; the predictor receives the action actually taken |
| `E_SS` | `static` | `shuffled` | Same static transitions; the action rows are deterministically permuted |
| `E_MC` | `moving` | `correct` | The object moves autonomously; the predictor receives the action actually taken |
| `E_MS` | `moving` | `shuffled` | Same moving transitions; the action rows are deterministically permuted |

Names, order, and the `cell -> (branch, action_condition)` mapping come from
`phase3d_config.CELLS` and `phase3d_config.CELL_DEFINITION`; the module asserts at import that
the four cells are distinct and that they exhaust `BRANCHES × ACTION_CONDITIONS`.

### 3.1 The persistence rule

> **All four raw cells are persisted and reported before any derived contrast is computed.**

`factorial_cells.json` (schema `phase3d-factorial-cells-1.0`) is written first and carries the
four raw `E` values with their transition counts, checkpoint identity, layout, split, and
branch. Only then is `factorial_metrics.json` (schema `phase3d-factorial-metrics-1.0`) derived
from it. A derived contrast whose raw cells are not on disk is not a reportable quantity.

The reason is not bookkeeping. A contrast is a difference of two numbers, and a difference can
be produced by many different pairs. Persisting the cells first means a reader can always see
whether `Δ_world` grew because `E_MC` rose or because `E_SC` fell.

---

## 4. The three derived contrasts

| Contrast | Formula | What it measures |
|---|---|---|
| `Δ_self` | `E_SS − E_SC` | Whether knowing one's own action still matters (v0.1's ADI axis, preserved) |
| `Δ_world` | `E_MC − E_SC` | Change the correct action does not account for |
| `I` | `(E_MS − E_MC) − (E_SS − E_SC)` | How much the two causes are **entangled** within this sensory body |

The formulas are held in `phase3d_config.CONTRAST_FORMULAS` and are the same strings the
implementation evaluates.

> **The three are reported separately and are never collapsed into a single score.**

No ratio of them is formed, no composite index is defined, no weighted sum is computed, and no
"individuation score" exists. There is no preregistered direction for any of them in this
document. Each is reported with its raw cells, its transition counts, and its checkpoint
identity beside it.

---

## 5. Metric definition and provenance

`E` is **not silently redefined** for this phase. It follows the authoritative Stage B /
online-bridge contract:

> `E` is the **per-transition equal-eye mean cosine distance** between the predicted next
> ordered binocular latent and the observed next ordered binocular latent — that is,
> `stage_b_model.per_eye_cosine` averaged over the two eyes — which is exactly the `E_model`
> computed by `online_records.evaluate_arm` for the `v02_binocular` arm.

Concretely, in committed executable terms: `online_arms`' binocular arm defines
`cosine_error_np(pred, target) = 0.5 * (cl + cr)` where `cl, cr = stage_b_model.per_eye_cosine(...)`,
and `evaluate_arm` sets `E_model = nanmean(arm.cosine_error_np(pred, z_next))`. Phase 3-D uses
that path unchanged for all four cells.

### 5.1 The three families stay separate

| Family | Definition | Role in Phase 3-D |
|---|---|---|
| Training loss | equal-eye mean of `cos + 0.10·MSE` | **Not used.** Phase 3-D trains nothing |
| Selection metric | equal-eye mean validation **cosine** | Already applied, in the closed bridge campaign, to pick the checkpoints Phase 3-D loads |
| Reporting metric | equal-eye mean **cosine** (`E`), with MSE secondary | The four cells and the three contrasts |

`PSS = 1 − E_model/E_copy` and `ADI = 1 − E_model/E_shuffle` retain their executed definitions
(`stage_b_model.pss`, `stage_b_model.adi`). They may be reported as descriptive companions to
the raw cells; **they are not the factorial**, and no Phase 3-D contrast is defined in terms of
them. MSE is reported as a secondary difficulty measure and never as a selection or contrast
quantity.

### 5.2 What is never done to `E`

- It is not renormalized, rescaled, standardized, or z-scored across cells, checkpoints, or
  layouts.
- It is not compared across latent spaces or across arms; Phase 3-D evaluates one arm.
- It is not replaced by a per-eye maximum, a left-eye-only value, or any other variant.
- No new error family is introduced. If a new family ever becomes necessary, that is a protocol
  re-version, not an implementation detail.

---

## 6. Checkpoint provenance and right-censoring

Phase 3-D's `f_self` checkpoints come from the closed campaign
`online_random_walk_bridge_v1` (`swm-orw-1.0`), completed **2026-08-08**: 10/10 complete runs,
five paired replicates, exactly one valid attempt per job, 256,000 fresh transitions per run,
no replay, paired commands and paired initial poses, and physical divergence between the
point-agent and disc-agent arms recorded rather than removed.

The selected updates of the binocular arm, by replicate, are
`phase3d_config.BRIDGE_SELECTED_UPDATES["v02_binocular"]`:

| Replicate | 0 | 1 | 2 | 3 | 4 |
|---|---:|---:|---:|---:|---:|
| Selected update | 975 | **1000** | 975 | **1000** | **1000** |

> **Three of the five selected binocular checkpoints lie at the 1,000-update ceiling.** The
> module asserts this at import (`bridge_right_censoring()["n_at_ceiling"] == 3`).

Carried forward as binding facts, computed by `phase3d_config.bridge_right_censoring()` rather
than narrated:

1. **Convergence was not established within the observed budget.** The location of the eventual
   optimum is unknown (`convergence_established_within_budget = false`).
2. **The Stage B `500–700` window did not transfer** to the fresh online regime and must not be
   reused as an expected window (`stage_b_window_500_700_transferred = false`).
3. **The 1,000-update ceiling is not a justified future training budget** and no Phase 3-D
   module may inherit it as one.
4. **Checkpoint identity stays visible** in every derived metric, CSV row, figure, and report.
5. The selected checkpoints are **not** described as fully converged predictors.

### 6.1 Why right-censoring does not invalidate the paired contrasts

Each frozen `f_self` is evaluated on **matched static and moving transitions** and **its own
static error is subtracted**: `Δ_world = E_MC − E_SC` with both terms produced by the same
frozen weights on the same matched pairs. Residual error inherited from a censored stopping
point therefore appears in both terms and cancels in the contrast. What censoring *does* limit
is the interpretation of **absolute** cell magnitudes, of any contrast magnitude as an estimate
of what a converged predictor would show, and of comparability **across** checkpoints — which
is exactly why checkpoint identity is never dropped and why checkpoint-by-condition variation
is reported rather than averaged away first.

---

## 7. The `f_self` checkpoint list — manifest-ordered

The checkpoint list is **manifest-ordered**: the campaign manifest names the checkpoints, in
order, with their arm, replicate, selected update, ceiling flag, SHA-256, and provenance entry.
The loader (`phase3d_checkpoints`) consumes that ordering and never discovers checkpoints by
globbing a directory, sorting filenames, or inferring identity from a path.

**Preferred candidate:** all **five** formally selected binocular checkpoints, used as
**checkpoint-level blocks** — the replicate unit of the phase
(`phase3d_config.DECISION_CHECKPOINT_SET`, candidate
`all_five_formally_selected_binocular_checkpoints`;
`phase3d_config.DECISION_REPLICATE_ORGANISATION`, candidate `f_self checkpoint block`, five
blocks).

A **smaller subset** may be used only with **all four** of the following, per
`CANDIDATE_DECISIONS[DECISION_CHECKPOINT_SET]["alternative_requires"]`:

1. **Pato's explicit approval.**
2. An **outcome-independent selection rule** — fixed before any Phase 3-D residual is observed,
   and expressible without reference to any cell, contrast, or figure.
3. A **documented resource justification** — the actual constraint, with numbers.
4. **Preservation of the unused checkpoint identities in provenance** — every unused checkpoint
   still appears in `provenance/f_self_checkpoints/` with its identity, hash, selected update
   and ceiling flag, together with the reason it was not evaluated.

> **The choice remains pending.** Neither the five-checkpoint design nor any subset is frozen.
> Until it is approved, `phase3d_config.unresolved_decisions()` reports
> `use_all_five_selected_f_self_checkpoints` as open and the discovery entry point refuses to
> start.

Transitions, episodes, layouts and factorial cells are **not** model replicates and are never
treated as such. Whatever interval or spread is later reported, its unit is the checkpoint
block.

---

## 8. Split separation

Four splits, from `phase3d_config.SPLITS`:

| Split | Constant | May Phase 3-D open it? | Purpose |
|---|---|---|---|
| `calibration` | `SPLIT_CALIBRATION` | **Yes** | Engineering smokes, the coverage audit, reset-interval recommendation, any decision that must be made before looking at residuals |
| `discovery` | `SPLIT_DISCOVERY` | **Yes** | The factorial itself |
| `validation` | `SPLIT_VALIDATION` | **Yes** | Explicitly designated robustness checks of a discovery observation |
| `confirmatory_test` | `SPLIT_CONFIRMATORY` | **No — sealed** | Phase 3-C only, under a frozen `V0_2_PREREGISTRATION.md` that does not yet exist |

`OPENABLE_SPLITS` excludes the confirmatory split by construction and the module asserts it.
`SMOKE_ALLOWED_SPLITS` is exactly `(SPLIT_CALIBRATION,)` — the engineering smoke may touch
calibration layouts and nothing else, ever. `phase3d_seeds.resolve_mapping` refuses to derive a
seed for the confirmatory split at all, so no confirmatory stream can be generated even by
accident.

### 8.1 The firewall rule

> **No transition, trajectory, seed, object motion, counterfactual or layout used to select an
> axis, threshold, direction, regime, reset interval or reporting rule may later enter
> Phase 3-C.**

This covers selection of any kind, not only the obvious ones: choosing which contrast to
register, choosing a stratification, choosing a regime boundary, choosing a reset interval,
choosing which figure to show, and choosing a reporting cut. Anything that touched a decision
is discovery material forever.

Sealing is enforced at generation time by the layout module and recorded in the layout-split
manifest (schema `phase3d-layout-split-1.0`). Confirmatory layouts are registered by
identifier, role, generation seed and geometry hash only — following the stricter treatment
already registered for the bridge bank — and are never materialized, rendered, encoded, or
evaluated in this phase.

---

## 9. The frozen `f_self`

Requirements, all enforced by `phase3d_checkpoints` and asserted by tests:

| Requirement | Enforcement |
|---|---|
| Verified against **SHA-256** and the provenance manifest before load | The loader hashes the artifact and compares; a mismatch is a hard failure, never a warning |
| **All parameters frozen** | `requires_grad = False` on every parameter after load; asserted, not assumed |
| **Evaluation mode** | `model.eval()`; no dropout, no batch-norm update, no running statistic touched |
| **No optimizer exists** | No optimizer, scheduler, or loss is constructed anywhere in the Phase 3-D evaluation path |
| **No training or fine-tuning on autonomous motion** | Structural: the phase has no training loop. A parameter-hash check before and after evaluation asserts the weights are bit-identical |
| **Checkpoint identity preserved in every output** | Arm, replicate, selected update, ceiling flag and checkpoint SHA-256 accompany every cell, contrast, CSV row and figure |
| **Checkpoint-by-condition variation reported** | `checkpoint_by_condition.csv` is a required summary artifact, emitted before any aggregate |

The predictor architecture, latent width, action normalization, and fusion mechanism are
inherited unchanged from the bridge campaign. Phase 3-D introduces **no** architectural change,
no history, no recurrence, no memory, and no optical-flow channel — adding any of those is a
separate registered design change (SCOPE, temporal-observability limit).

---

## 10. Candidate autonomous dynamics

**Candidate, awaiting approval** (`phase3d_config.DECISION_MOVEMENT_LAW`, candidate
`constant_velocity_reflecting`):

- **One** autonomous object per layout.
- **Constant velocity** between boundary events: position advances by `v·Δt` each simulation
  step, with `v` drawn once per episode from the `world` RNG domain.
- **Specular reflection** at the boundary of an **inset object arena** — a rectangle inset from
  the world boundary by a candidate margin (`candidate_arena_inset = 1.0`), so the object stays
  within a region the agent can perceive from a range of vantage points.
- Candidate speed distribution: uniform on `[0.10, 0.30]` world units per simulation step,
  direction uniform on `[0, 2π)`, resampled per episode, with hard bounds `[0.0, 0.60]`
  (`DECISION_VELOCITY`). The candidate range sits below the agent's own forward draw
  (`[0.2, 0.6]` per step), which is *why* it is a scientific choice and not a detail: the speed
  relative to the agent's own motion sets how separable self-caused and exogenous perceptual
  change can be at all.
- Candidate object geometry: square, side `1.0`, fixed orientation, non-rotating, initialized
  uniformly over the object arena from the `world` RNG only (`DECISION_OBJECT_GEOMETRY`).

Everything above is a **candidate**. The movement law, the velocity distribution, the boundary
response, and the object geometry are four separate pending decisions, and the code runs on
these values only so that engineering smokes are possible.

### 10.1 The `WORLD_DYNAMICS_MANIFEST`

Before **any** first dynamic-world observation, a machine-readable `WORLD_DYNAMICS_MANIFEST`
(schema `phase3d-world-dynamics-1.0`) must be frozen, recording: the autonomous motion law,
the velocity distribution, the update order, the RNG stream and seed policy, the collision and
boundary response, the object–object and object–agent interaction rules, and the generator for
matched static/dynamic counterfactuals. Its SHA-256 is written into every replay header.
Automated checks verify that the world-motion RNG is independent of the agent-policy RNG and
that autonomous trajectories neither consume nor condition on agent actions.

**It is not frozen.** That is one of the conditions that blocks a real discovery run.

---

## 11. The non-collidable but perceptually opaque object

This is the design element that makes the paired counterfactual clean, and it is stated at
length because it is easy to get subtly wrong.

The autonomous object is **non-collidable and perceptually opaque, in both branches**.

**In both branches it:**

- is **opaque** — it is not transparent, not a marker, not an overlay;
- **participates in raycasting** as a first-surface occluder like any other polygon;
- **affects range measurements** on the rays that intersect it;
- **can occlude** other geometry, in either eye, independently;
- **can enter and leave visibility** as the agent moves, as the object moves, or both;
- is **never omitted from rendering** — the static branch renders it at its counterfactual
  static position, not as an absence.

**In neither branch does it:**

- push, block, or deflect the agent;
- appear in the collision world;
- change the agent's collision response, sliding behaviour, or realized trajectory;
- participate in reset-pose validity (§13.4);
- influence the policy, which is exogenous and reads only its own RNG.

**The static branch keeps the object at its counterfactual static position.** The static branch
is not "the world without the object" — that would confound `Δ_world` with the presence of an
occluder. It is "the world in which the object exists, is visible, and does not move."

The implementation expresses this as two worlds per step (`phase3d_world`): a **collision
world** that excludes the perceptual object and is identical in both branches, and a **per-step
perception world** that includes it at whichever position that branch's law dictates.

> **Non-collidability is what makes the paired agent trajectory bit-identical across branches.**
> `phase3d_config.DECISION_NON_COLLIDABLE` records it as a candidate that must be *confirmed,
> not assumed*, and records the consequence if it were false: the branches would no longer be a
> clean counterfactual and `Δ_world` would confound perception with physics.

---

## 12. Synchronized static and moving branches

The two branches of a matched pair share, exactly:

| Shared element | Sense of "shared" |
|---|---|
| Initial pose (centre and heading) | bit-identical |
| Intended action at every step | bit-identical |
| Full action sequence | bit-identical |
| Collision geometry | the same collision world object |
| Initial object geometry | same shape, size, orientation, initial position |
| Layout | same layout id and same generated geometry |
| Perception pipeline | same renderer, same frozen encoder, same morphology, same manifest hashes |
| Reset schedule | same reset steps |
| Reset triggers | same rule, evaluated on the timestep only |
| Sampled reset poses | bit-identical, drawn from the same `reset` RNG key |
| Poses **before and after** every reset | bit-identical |
| Transition identities | shared identity core; the branch distinction is encoded **explicitly** as a field, never left implicit |

> **The agent trajectory must be bit-identical across branches.** This is asserted, not
> assumed: the two branches are generated and then compared pose-for-pose with exact equality
> (no tolerance). Any difference is a defect in the branch separation, not a rounding artifact,
> because the collision world excludes the object and the reset domain has no branch key
> component.

The only difference between the branches is where the object is at each step, and therefore
what the agent sees. That is the entire intervention.

`phase3d_seeds.seed_key` has **no `branch` parameter at all** — the absence of a slot is the
guarantee. `BRANCH_INDEPENDENT = True` is recorded in the derivation rule, and
`phase3d_resets.assert_branch_reset_parity` re-checks the outcome by exact equality on reset
steps, pre-reset poses, sampled poses, and reset seeds.

---

## 13. Periodic resets — a preregistered sampling intervention

### 13.1 Why

The closed bridge campaign ran a bounded random walk with **no resets**, and the walk became
dominated by walls and sliding: approximately **81–83% of transitions had contact**, and
realized distance was about **48% of intended distance**
([`V0_2_ONLINE_BRIDGE_CLOSING.md`](V0_2_ONLINE_BRIDGE_CLOSING.md) §10). Interior sampling was
thin. Evaluating a residual almost entirely on wall-sliding transitions would measure the
boundary, not the world.

### 13.2 What a reset is — and is not

> **A reset is a preregistered sampling intervention.** It is the experimenter re-placing the
> agent on a fixed schedule.

> **It is not curiosity, not planning, not wall avoidance, and not a motivated agent policy.**
> The v0.2 agent has no interior motivation (SCOPE, 2026-07-20 scope cut) and nothing in this
> phase gives it one. Nothing the agent perceives, predicts, or fails to predict can influence
> when or where a reset happens.

### 13.3 Properties (all enforced in `phase3d_resets`)

1. **Manifest-configurable.** The policy comes from a hashed manifest (schema
   `phase3d-reset-policy-1.0`), never from a CLI default or a call-site argument.
2. **Independent of scientific residuals.** `is_reset_step(timestep)` reads the timestep and the
   interval and nothing else — not the branch, not the checkpoint block, not any error, latent,
   percept, or model output.
3. **Its own randomness.** Reset poses are drawn from the `reset` RNG domain, distinct from the
   `policy`, `world` and `shuffle` domains.
4. **No transition crosses a reset boundary.** The reset is applied *before* the transition at a
   reset step, so the transition that would have straddled the boundary is never emitted; every
   emitted transition lies wholly inside one episode. `assert_no_transition_crosses_reset`
   checks episode indices against the schedule and rejects both an unscheduled episode change
   and a scheduled reset that failed to start a new episode.
5. **Every reset is recorded.** `ResetEvent` carries layout, split, stream, timestep, episode
   index, pose before, pose after, proposal count, and the reset seed; `ResetAccountant`
   asserts that the number of recorded resets equals `n_streams × len(reset_steps)` exactly.
6. **Poses jointly valid for both branches.** Validity is evaluated against the **collision
   world**, which is branch-independent, so a pose valid in one branch is valid in the other by
   construction — which is exactly why the branches can share a reset pose bit-for-bit.
7. **Timing independent of which factorial branch is evaluated.** The schedule is a function of
   the timestep alone; evaluating the moving branch cannot shift a reset.

Candidate interval: **32 transitions per stream between resets**
(`phase3d_config.DECISION_RESET_INTERVAL`) — pending approval. The calibration-only coverage
audit (`phase3d_coverage`) informs it. **It may never be chosen by inspecting Phase 3-D residual
outcomes.**

### 13.4 The recorded limitation

Because reset-pose validity is evaluated against the collision world only, and the perceptual
object is not in the collision world, **a reset can place the agent where the object is**. This
is recorded as a limitation of the candidate design and listed for human review (§20, R5). It is
deliberately **not** patched with a branch-dependent rejection rule: such a rule would make the
reset pose depend on the object's position, which differs between branches, and would destroy
the bit-identical pairing that `Δ_world` depends on.

---

## 14. Exposure accounting

> **Phase 3-D counts its budget in evaluated transitions, not optimizer updates.**

The phase trains nothing. An optimizer-update budget would be a category error here, and it
would also silently import the 1,000-update ceiling that §6 forbids inheriting.
`phase3d_config.DECISION_EXPOSURE` records the unit explicitly (`"unit": "evaluated
transitions"`, `"not_optimizer_updates": true`), and `registered_settings()` emits
`exposure_unit = "evaluated_transitions"` and `optimizer_updates_are_not_the_budget = true`
into the campaign manifest.

Candidate exposure: **256 evaluated transitions per checkpoint per layout** — pending approval.

Reported per checkpoint block, per split, per layout, per branch, per cell: evaluated
transitions; episodes; resets performed and expected; contact-transition fraction; realized and
intended distance; object-visibility fraction; and the number of transitions entering each cell.
`exposure_and_coverage.csv` and `resets.csv` carry these as consolidated summaries readable
without opening a checkpoint or an NPZ file.

An accounting identity is asserted rather than assumed: the four cells of a matched pair set are
computed over **the same transitions**, so `n_transitions` must be equal across `E_SC`, `E_SS`,
`E_MC`, `E_MS` for every reporting unit. An inequality is a hard failure.

---

## 15. Shuffle construction and the permutation hash

`phase3d_config.DECISION_SHUFFLE_CONSTRUCTION` is a pending decision with two admissible
constructions; **the protocol must name exactly one** before freezing.

| Candidate | Construction |
|---|---|
| `manifested_seed_permutation` (candidate) | A permutation drawn from a generator seeded by the `shuffle` domain key, whose seed is recorded in the manifest |
| `deterministic_mapping_from_immutable_transition_ids` (alternative) | A permutation derived deterministically from the immutable transition identities themselves |

Binding properties, whichever construction is chosen:

1. **Evaluation-only.** The shuffle exists solely to compute `E_SS` and `E_MS`. It never
   influences the trajectory, the object, a reset, or a stored transition.
2. **Deterministic.** The same run shape yields the same permutation, reproducibly.
3. **The same permutation is applied to the static and the moving branch of a matched pair.**
   Otherwise `I` would confound the interaction with two different permutations, and `E_MS − E_MC`
   and `E_SS − E_SC` would not be differences of like with like. The `shuffle` domain key
   therefore carries `split`, `layout_id`, and `block` — and **not** `branch`, which has no slot.
4. **The permutation hash is recorded** in `factorial_cells.json` and in the integrity report,
   so a reported `Δ_self` or `I` can always be tied to the exact permutation that produced it.
5. **The shuffle consumes none of the `policy`, `reset` or `world` RNG.** Its generator is
   constructed fresh from its own derived seed, so evaluating a shuffled cell cannot advance a
   stream that moves the agent or the object.
6. **Identity permutations are rejected** unless explicitly allowed and recorded.
   `phase3d_config.CANDIDATE_DECISIONS[DECISION_SHUFFLE_CONSTRUCTION]["allow_identity_permutation"]`
   is `False`. If a drawn permutation is the identity, the deterministic correction and the fact
   that it fired are recorded — the idiom `stage_b_model.action_shuffle_permutation` already
   uses.
7. **Original and shuffled action identities are preserved in the sidecar**, so the mapping is
   auditable after the fact and never has to be re-derived from a seed.

---

## 16. The four independent randomness domains

`phase3d_config.RNG_DOMAINS`, implemented in `phase3d_seeds`:

| Domain | Randomizes | May depend on | Never depends on |
|---|---|---|---|
| `policy` | the exogenous attempted `(turn, forward)` command stream | split, layout, stream, extra | branch, block, other domains |
| `reset` | when the agent is re-placed and to where | split, layout, stream, extra | branch, block, other domains |
| `world` | the autonomous object's initialization (position, direction, speed) | split, layout, stream, extra | branch, block, **the policy seed** |
| `shuffle` | the evaluation-time action permutation | split, layout, block, extra | branch, stream, other domains |

Derivation is explicit, stable, and auditable — Python's process-randomized `hash()` stays
prohibited:

```
seed(domain, split, layout_id, stream_id, block, extra)
    = int( SHA256("swm-p3d-0.1-draft|" + domain + "|" + split + "|" + layout_id + "|"
                  + stream_id + "|" + block + "|" + extra)[:16], 16 )
```

read as an unsigned 64-bit integer and passed to `numpy.random.default_rng`. Absent components
serialise as the empty string, so the key is total.

Two structural guarantees the design leans on:

- **Nothing that generates movement or resets depends on the branch or on the checkpoint
  block.** `seed_key` has no `branch` parameter at all, and `BLOCK_INDEPENDENT_DOMAINS` covers
  `policy`, `reset` and `world`. Every checkpoint block is therefore evaluated on the same
  matched transition set, and the two branches receive bit-identical commands, reset timings,
  and reset poses.
- **The `world` domain does not depend on the policy seed, and `shuffle` depends on neither.**
  Changing the agent's action sequence cannot move the object; evaluating the shuffled cell
  cannot move the agent.

`derive_seed` **raises** on a forbidden key component rather than silently producing a different
number, `resolve_mapping` emits the fully resolved key-and-integer table for the committed
record, and `assert_domains_disjoint` treats a cross-domain seed collision as an error — not
because two identically seeded generators would be dependent, but because a collision is a
strong signal that a key component was dropped.

---

## 17. Data separation

> The predictor-visible payload is **exactly** `(z_left_t, z_right_t, action_t, z_left_t1,
> z_right_t1)`.

`phase3d_config.PREDICTOR_VISIBLE_FIELDS` holds those five names and nothing else.

Everything else is **god's-eye sidecar** and never reaches a predictor input, a model batch, a
predictor configuration, a normalization fitted on model-visible data, the action permutation
(except immutable transition identity, where §15 explicitly permits it), or checkpoint
selection. `phase3d_config.SIDECAR_ONLY_FIELDS` enumerates them:

| Category | Fields |
|---|---|
| Agent state | `pose_t`, `pose_t1`, `heading_t`, `heading_t1`, `collision`, `sliding` |
| Object state | `object_id`, `object_position_t`, `object_position_t1`, `object_velocity`, `object_visible_t`, `object_visible_t1` |
| Design identity | `layout_id`, `split`, `branch`, `pair_id` |
| Reset and episode | `reset_step`, `reset_index`, `episode_index` |
| Labels | `regime_label` |
| Checkpoint | `checkpoint_block`, `formal_replicate`, `selected_update` |

The module asserts at import that the two sets are disjoint. A leakage test asserts that no
sidecar field reaches any tensor entering the network, following the pattern already established
by `test_online_leakage.py`.

Neither the exogenous-transition regime label nor the branch label is ever provided to the
agent, to the predictor, or to the command generator.

---

## 18. Exploratory exogenous-transition regimes

`phase3d_config.REGIMES`, six labels, computed post hoc by the evaluator from each matched
static/moving pair:

| Regime | Constant |
|---|---|
| No visible effect | `REGIME_NO_VISIBLE_EFFECT` |
| Range change on the same ray | `REGIME_SAME_RAY_RANGE_CHANGE` |
| Lateral sweep | `REGIME_LATERAL_SWEEP` |
| Occlusion entry / exit | `REGIME_OCCLUSION_TRANSITION` |
| Visible-surface change | `REGIME_VISIBLE_SURFACE_CHANGE` |
| Object–boundary interaction | `REGIME_OBJECT_BOUNDARY_INTERACTION` |

> **In Phase 3-D these labels are EXPLORATORY.** `phase3d_config.REGIME_STATUS` says so in the
> code. They are descriptive strata used to look at where residual structure sits; they are not
> a registered stratification, they carry no threshold, and no verdict may rest on them.

Before Phase 3-C the classifier must become **mechanically defined, mutually exclusive,
exhaustive, precedence-governed, and frozen**. Until it is, a transition may be describable by
more than one label and the precedence between them is undefined — which is precisely why an
exploratory reading is all that is permitted.

The v0.1 pose regimes (`interior`, `near_surface`, `border`) are retained as **agent-view
regimes** only and must not be silently reassigned to an object's destination. The two
stratifications are reported separately and are never merged.

---

## 19. Artifact structure

Mirrors the tree specified in
[`V0_2_PHASE_3D_IMPLEMENTATION_PLAN.md`](V0_2_PHASE_3D_IMPLEMENTATION_PLAN.md) §8:

```
phase_3d_campaign/
├── CAMPAIGN_INDEX.json
├── campaign_manifest.json
├── campaign_status.json
├── SHA256SUMS.txt
├── provenance/{protocol,code_identity,environment,encoder,morphology,f_self_checkpoints,world_dynamics}/
├── engineering/smoke/
├── discovery/replicate-00/{checkpoint-index.json,static/,moving/,factorial_cells.json,factorial_metrics.json}
├── summaries/{integrity_report.json,metrics_long.csv,factorial_cells.csv,factorial_comparison.csv,checkpoint_by_condition.csv,exposure_and_coverage.csv,resets.csv,figures/}
└── export/{audit_bundle.zip,discovery_replicate-00.zip,...}
```

Note the ordering the tree encodes: `factorial_cells.json` (the four raw cells) sits beside the
`static/` and `moving/` payloads, and `factorial_metrics.json` (the three contrasts) is derived
from it. `checkpoint_by_condition.csv` is a first-class summary, not an appendix.

---

## 20. Risks

| # | Risk | Why it matters | Handling |
|---|---|---|---|
| **R1** | **The encoder's sensitivity to a small moving object may be low.** A frozen DINOv2-small CLS token summarizing a 64×224 horizon strip may barely register a distant square of side 1.0 | `Δ_world` could be near zero for reasons that have nothing to do with the self/world boundary | Object angular subtense is a candidate decision (`DECISION_OBJECT_GEOMETRY`); the calibration split measures perceptual sensitivity *before* any discovery residual is examined; a small `Δ_world` is reported as such and is never converted into a claim that exogenous change is undetectable in principle |
| **R2** | **Partial observability.** Per the SCOPE temporal-observability limit, an autonomous velocity may be **unobservable** from one binocular observation plus the action | A world-motion residual can reflect genuine partial observability rather than predictor failure | Recorded as a first-class interpretation constraint, not a caveat. v0.2 does not claim trajectory prediction from unobservable state, and adding frame history, recurrence or memory is a separate registered design change that may not be introduced after inspecting results |
| **R3** | **Perceptual effects are not action-invariant** | An interaction term is expected on geometric grounds alone; a large `I` is not evidence against a self/world boundary | `I` is measured and reported, never collapsed with the others, and no additive separability is preregistered (§2.2) |
| **R4** | **Wall-dominated sampling could recur** despite resets | The bridge's 81–83% contact fraction shows how quickly a bounded walk concentrates on the boundary | The calibration-only coverage audit measures contact fraction and interior coverage under candidate intervals and recommends one, before any residual is seen |
| **R5** | **The reset pose is validated against the collision world only**, so the agent can be co-located with the non-collidable perceptual object | A percept from inside an object is a strange observation to include in an average | **A recorded limitation, not a defect to hide.** Co-location events are counted and reported; the alternative (a branch-dependent rejection rule) would break bit-identical branch pairing and is rejected for that reason. Whether to accept the limitation is a decision for human review |
| **R6** | **Checkpoint heterogeneity.** Five checkpoints stopped at 975 or 1,000 updates are not interchangeable | Averaging first would hide a disagreement that is itself the finding | Checkpoint identity in every output; `checkpoint_by_condition.csv` emitted before any aggregate |
| **R7** | **Right-censored absolute magnitudes** | Absolute cell values are not estimates of converged behaviour | Contrast reporting is paired within checkpoint; absolute magnitudes carry the censoring qualification wherever they appear |
| **R8** | **Determinism across device classes** | Bit-identity is claimed within a pinned software stack and device class only | Stated in the manifest (`registered_settings()["determinism"]`); torch threads pinned; the device recorded in provenance |
| **R9** | **Exploratory regimes hardening into a claim** | The classifier is not yet mutually exclusive or precedence-governed | `REGIME_STATUS` marks them exploratory in code; they cannot be used to found a verdict, and must be frozen before Phase 3-C |
| **R10** | **Silent parameter promotion.** A candidate value could drift into looking frozen | The whole draft would become a de-facto preregistration nobody approved | `_validate()` asserts at import that **no** candidate decision is marked approved in the repository, and that with no approvals record every decision is open |

---

## 21. Unresolved scientific decisions

All **eleven** keys of `phase3d_config.DECISION_KEYS`, with their candidate values and why each
is open. Every one carries `status = "PENDING_APPROVAL"`. **None is frozen. None may be
promoted silently.**

| # | Key | Candidate | Why it is open |
|---|---|---|---|
| 1 | `movement_law` | `constant_velocity_reflecting` (world units per simulation step) | The law fixes what "exogenous change" *means* perceptually; it is a scientific choice, not an implementation detail |
| 2 | `velocity_distribution_and_bounds` | uniform speed on `[0.10, 0.30]`, direction uniform on `[0, 2π)`, resampled per episode; hard bounds `[0.0, 0.60]` | Speed relative to the agent's own `0.2–0.6` forward draw sets how separable self-caused and exogenous perceptual change can be |
| 3 | `boundary_response` | `specular_reflection_in_object_arena`, arena inset `1.0` | Boundary behaviour changes the stationary spatial distribution of the object |
| 4 | `object_geometry_and_initialization` | square, side `1.0`, orientation `0.0`, non-rotating, initialized uniformly over the object arena from the `world` RNG only | Size sets angular subtense, hence how much of the eye an object can occupy |
| 5 | `object_non_collidable_in_both_branches` | `True` | Non-collidability is what makes the paired agent trajectory bit-identical across branches; it must be **confirmed, not assumed**. If false, the branches stop being a clean counterfactual and `Δ_world` confounds perception with physics |
| 6 | `reset_interval` | `32` transitions per stream between resets | The bridge produced ~81–83% contact transitions and ~48% realized/intended distance; the interval that restores interior sampling is an empirical question the calibration-only coverage audit informs — and it may **never** be chosen by inspecting Phase 3-D residual outcomes |
| 7 | `transition_exposure_per_checkpoint_layout_replicate` | `256` **evaluated transitions** per checkpoint per layout; explicitly not optimizer updates | Phase 3-D evaluates frozen predictors; its budget is evaluated transitions |
| 8 | `number_of_layouts` | total `48` — calibration `8`, discovery `16`, validation `8`, confirmatory `16` | Layout count trades coverage against cost and fixes the size of the sealed reserve |
| 9 | `number_and_organisation_of_replicates` | unit = `f_self` checkpoint block, `5` blocks; transitions, episodes, layouts and factorial cells are **not** model replicates | The replicate unit determines what any later interval could mean |
| 10 | `use_all_five_selected_f_self_checkpoints` | `all_five_formally_selected_binocular_checkpoints`; any subset requires Pato's explicit approval, an outcome-independent selection rule, a documented resource justification, and preservation of the unused checkpoint identities in provenance | The preferred five-checkpoint design must not be silently frozen |
| 11 | `action_shuffle_construction` | `manifested_seed_permutation`; alternative `deterministic_mapping_from_immutable_transition_ids`; identity permutations not allowed | Both constructions are admissible; the protocol must name exactly one |

`phase3d_config.unresolved_decisions(approvals)` counts a decision as resolved **only** when the
approvals record carries `status == "APPROVED"`, a non-empty `approved_by`, a non-empty
`approved_on`, and an explicit `value`. Anything less — including a bare `True` — leaves it open.
With no approvals record at all, the function returns every key, and `_validate()` asserts
exactly that at import.

---

## 22. Discovery is not confirmation

Stated once more, at length, because this is the boundary the whole phase ordering exists to
protect.

| Phase 3-D **is** | Phase 3-D **is not** |
|---|---|
| An examination of a frozen predictor's residual structure under autonomous world motion | A test of any hypothesis |
| A measurement of `Δ_self`, `Δ_world` and `I`, each reported separately with its raw cells | A verdict, a score, or a ranking |
| The place where it is determined **which axis and stratification, if any**, are fit to become a confirmatory claim | The place where such a claim is confirmed |
| Run on calibration, discovery and explicitly designated validation layouts | Run on the sealed confirmatory split, ever |
| Free to produce a null | Permitted to manufacture a confirmatory reading from a signal-free discovery set |

After Phase 3-D — and only if it is run under an approved, frozen protocol — the confirmatory
axis, direction (if directional), effect-size threshold, admissibility gates, regime definition,
and mechanical decision table are frozen in `V0_2_PREREGISTRATION.md`. No transition, layout,
trajectory, seed, or paired counterfactual used to select any of them may enter the confirmatory
evaluation. Phase 3-C then opens the locked test split **exactly once**.

### 22.1 `f_dynamic` is **not** trained in Phase 3-D

`phase3d_config.registered_settings()` records it in the manifest:

> `f_dynamic`: *NOT trained in Phase 3-D; a clearly separated future extension under a
> separately frozen protocol (SCOPE 2026-07-20 predictor contract).*

`f_dynamic` addresses a different question — whether regularities in initially exogenous change
can later be **learned**. Its results would be secondary and could never replace, retroactively
redefine, or tune the `f_self` analysis. Reporting them together, in one phase, is exactly what
would let adaptation to world dynamics be mistaken for detection of non-self change, and let
forgetting of the self component be mistaken for learning the world.

And per the SCOPE interpretation rule: if a future `f_dynamic` does **not** improve over
`f_self`, that is consistent with no exploitable exogenous regularity, a regularity not
recoverable from one observation, insufficient capacity, optimization failure, or insufficient
data. v0.2 cannot identify which. A non-improving `f_dynamic` may therefore **not** be read as
"the world's motion is unlearnable"; it is reported only as "no improvement under this
observation, model, data, and training protocol."

---

## 23. What this draft cannot authorize

A real discovery run is blocked while **any** of the following holds. The checklist is
maintained in [`V0_2_PHASE_3D_IMPLEMENTATION_PLAN.md`](V0_2_PHASE_3D_IMPLEMENTATION_PLAN.md)
§12 and enforced by the discovery guard.

- [ ] Any unresolved approval field (currently: **all eleven**).
- [ ] Any absent required manifest hash (currently: the `WORLD_DYNAMICS_MANIFEST` is not frozen).
- [ ] Incomplete `f_self` checkpoint provenance (currently: the real checkpoint artifacts are
      **not present in this repository** — implementation plan §13).
- [ ] An ambiguous split.
- [ ] A requested confirmatory resource.
- [ ] A package or output identity conflicting with an existing valid attempt.
- [ ] The protocol still being a draft (currently: **it is**).

Beyond the checklist, a discovery run additionally requires the exact
`phase3d_config.DISCOVERY_CONFIRMATION_TOKEN`, which no default, test, or ordinary tool path
supplies.

*This draft fixes a measurement design and claims nothing. Every scientific parameter in it
awaits Pato's approval, the world dynamics manifest is unfrozen, and Phase 3-D remains
discovery — never confirmation.*
