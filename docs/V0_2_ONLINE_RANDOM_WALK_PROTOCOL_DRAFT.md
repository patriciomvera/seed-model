# V0.2 — Online random-walk bridge experiment: **DRAFT** protocol

## 1. Status and date

**Status:** **DRAFT — for human review only.** This protocol is **not frozen**, **not
implemented**, **not tested**, and **not authorized for execution**. No experiment, smoke
test, or Colab run has been performed under it. It changes no executable default, no
configuration, no manifest, no dataset, no checkpoint, and no completed result artifact.

**Date:** 2026-08-01

**Proposed experiment id:** `online_random_walk_bridge_v1` (proposed; not registered)

**What this document is.** A prospective experimental design for the first experiment after
`stage_b_first_look_v2`: a comparison of a **v0.1-derived arm** and the **current v0.2
primary binocular arm** under a common, explicitly defined **online-generated random-walk**
movement regime. It is the bridge between the completed replay-based work and later movement
regimes.

**What this document is not.** It is not a pre-registration, not a result, not a scientific
gate, not a claim about either version's superiority, and not a historical reproduction of
the completed v0.1 run. Every numeric threshold that could not be recovered from active
authority is left open in §18, `Human decisions required before freeze`.

**Companion documents.**

| Document | Role |
|---|---|
| [`V0_2_ONLINE_RANDOM_WALK_IMPLEMENTATION_PLAN.md`](V0_2_ONLINE_RANDOM_WALK_IMPLEMENTATION_PLAN.md) | Repository-grounded implementation and smoke-test plan for this draft |
| [`CLAUDE_CODE_V0_2_ONLINE_RANDOM_WALK_DESIGN_PROMPT.md`](CLAUDE_CODE_V0_2_ONLINE_RANDOM_WALK_DESIGN_PROMPT.md) | Verbatim authorization under which this draft was written (provenance) |

---

## 2. Provenance

### 2.1 Governing and authoritative sources read

| Item | Reference |
|---|---|
| v0.2 boundary and roadmap | [`V0_2_SCOPE.md`](V0_2_SCOPE.md) |
| Early-window record and budget decision | [`V0_2_ADAPTATION_EFFICIENCY_NOTE.md`](V0_2_ADAPTATION_EFFICIENCY_NOTE.md) |
| Stage B governing contract | [`V0_2_STAGE_B_CONTRACT.md`](V0_2_STAGE_B_CONTRACT.md) |
| Stage B v2 protocol (frozen pre-run) | [`V0_2_STAGE_B_V2_PROTOCOL.md`](V0_2_STAGE_B_V2_PROTOCOL.md) |
| Binocular morphology contract | [`V0_2_BINOCULAR_CONTRACT.md`](V0_2_BINOCULAR_CONTRACT.md) |
| v0.1 closing report | [`V0_1_CLOSING.md`](V0_1_CLOSING.md) |
| Stage B v1 report / metrics / manifests | `../v0_2/experiments/stage_b_first_look_v1/` |
| Stage B v2 report / metrics / manifests | `../v0_2/experiments/stage_b_first_look_v2/` |
| v0.1 executable predictor stack | `../experiment/seed_world/{predictor,predictor_config,predictor_data,train_predictor,instinct,world,perception,confirmatory}.py` |
| v0.1 committed manifests | `../experiment/manifests/{layout_manifest,evaluation_transition_manifest}.json` |
| v0.2 executable stack | `../v0_2/seed_world/*.py`, `../v0_2/tools/*.py` |
| v0.2 code-tree overview | `../v0_2/README.md` |

The historical root `README.md` and `docs/PREREGISTRATION.md` were read **for provenance
only**. They are frozen historical documents, they contain formulations superseded by later
work, they are **not** current scientific authority, and they are unchanged by this draft.

### 2.2 Live v0.1 finding carried forward

The live v0.1 geometric-continuity finding concerns **absolute predictive difficulty**:

> `interior < near-surface < border/occlusion`

together with the central v0.1 dissociation ([`V0_1_CLOSING.md`](V0_1_CLOSING.md) §3): PSS
measures *action-information utility*, not absolute difficulty, and the two axes come apart.
The obsolete lexical-consensus tier-transfer hypothesis is **not** the live v0.1 claim and is
not reintroduced anywhere in this protocol.

### 2.3 Held-out firewall

No sealed confirmatory held-out payload was opened during this design task, and none may be
opened during implementation or execution under this protocol. Held-out layout IDs may be
read from a verified layout manifest **solely to enforce exclusion**. There is no test score
in this experiment.

---

## 3. Scientific question

> Under a common prospective online random-walk regime, how do the v0.1-derived and current
> v0.2 systems differ in **adaptation dynamics**, **absolute predictive difficulty**,
> **action-information use**, **generalization**, and the **spatial organization of
> prediction error**?

The experiment measures five reporting axes and deliberately keeps them separate:

1. **Adaptation dynamics** — the shape and timing of each arm's validation curve in
   cadence-independent exposure coordinates.
2. **Absolute predictive difficulty** — raw error in each package's own units.
3. **Action-information use** — action-shuffle / no-action degradation and the authoritative
   normalized index.
4. **Generalization** — behaviour across validation layouts never used to fit weights.
5. **Spatial organization of error** — where in the world, and in which geometric regime,
   prediction error concentrates.

The decided ordering of the wider programme is unchanged and is not re-opened here:

1. begin with **online random walk**, for continuity with v0.1;
2. compare the v0.1-derived and v0.2 systems **prospectively** under that regime;
3. add other movement policies only in later, **separately authorized** protocols.

---

## 4. Observations motivating this phase

Recorded accurately, from the committed Stage B v2 artifacts
(`v0_2/experiments/stage_b_first_look_v2/stage_b_v2_metrics.json`).

All six registered `stage_b_first_look_v2` runs completed the 20,000-step budget and selected
their best observed validation checkpoint between **steps 500 and 700**:

| Condition | Seed 0 | Seed 1 | Seed 2 |
|---|---:|---:|---:|
| primary binocular | 600 | 700 | 700 |
| duplicated-channel control | 600 | 600 | 500 |

Consequences, stated without inflation:

- This motivated reducing the maximum default budget for the next movement phase from
  **20,000** to **1,000** optimizer steps.
- `20,000 → 1,000` is a **95% reduction in the prospective maximum budget**. It is **not**
  evidence that the agent "learned 95% faster."
- It does **not** establish binocular superiority.
- It does **not** establish that binocular separation, disparity, parallax, or perceptual
  diversity caused the early window. The **duplicated-channel control also reached an early
  validation minimum** — earlier in 2 of 3 paired seeds, equal in 1 of 3, never later within
  the observed grid.
- The observation came from **fixed replay-based** Stage B data over a small finite corpus
  (2,400 distinct training transitions per arm) traversed many times. It may **not** transfer
  unchanged to online-generated experience.
- Any v0.1/v0.2 comparison remains a **package-level** comparison unless the design genuinely
  isolates a component. This design does **not** isolate a component (§6.4).

The wider working hypothesis, stated as a hypothesis:

> Perceptual systems that organize action-relevant structure more effectively may reduce the
> experience required for adaptation.

A prospective version of this hypothesis may be tested **only** if competence, exposure,
censoring, and comparison rules are fixed before any new result is inspected. This draft
fixes the structure; §18 lists the numeric choices that still require a human decision.

---

## 5. Historical v0.1 artifact gap

### 5.1 Recovered from committed artifacts

| Quantity | Value | Source |
|---|---:|---|
| v0.1 layouts | 40 (28 train / 6 validation / 6 test) | `experiment/seed_world/confirmatory.py` (`N_LAYOUTS`, `N_TRAIN`, `N_VAL`, `N_TEST`), `experiment/manifests/layout_manifest.json` |
| v0.1 distinct training transitions | **280,000** (`N_PER_LAYOUT = 10,000 × 28`) | settled by the prior repository-grounded task; §5.3 |
| v0.1 batch size | 256 | `predictor_config.BATCH_SIZE` |
| v0.1 maximum optimizer-step budget | 100,000 | `predictor_config.MAX_OPTIMIZER_STEPS` |
| v0.1 validation cadence | every 1,000 optimizer steps | `predictor_config.VALIDATION_INTERVAL_STEPS` |
| v0.1 model seeds | 5 (`0–4`) | `predictor_config.TRAINING_SEEDS` |
| v0.1 validation / test evaluation transitions | 5,400 each (900 × 6 layouts) | `experiment/manifests/evaluation_transition_manifest.json` |
| v0.1 training experience source | pre-generated random-walk rollouts | `predictor_data.generate_train_replay` |
| Stage B v2 distinct training transitions | 2,400 per arm (6 layouts × 400) | v2 metrics + split manifest |
| Stage B v2 validation transitions | 800 per arm (2 layouts × 400) | v2 metrics `cells[].n_transitions` |
| Stage B v2 batch size | 256 | `v0_2/seed_world/stage_b_config.py` |
| Stage B v2 maximum budget | 20,000 steps | `v0_2/seed_world/stage_b_v2.py:TOTAL_TRAINING_STEPS` |
| Stage B v2 validation grid | 39 evaluations, 38 eligible | `stage_b_v2.validation_schedule()` |
| Stage B v2 model seeds | 3 per arm | `stage_b_config.STAGE_B_SEEDS` |
| Stage B v2 selected checkpoints | all between 500 and 700 | v2 metrics `runs[].selected_step` |

### 5.2 Not recoverable from committed v0.1 artifacts

- the **selected optimizer step** for each v0.1 seed;
- the **actual number of examples presented** before selection;
- the **effective number of passes** through the fixed corpus;
- the **complete committed per-seed validation-selection record**.

Reason: `experiment/logs/` is git-ignored (`.gitignore`), and no authoritative v0.1
`validation_results.json`, `predictor_experiment_manifest.json`, or
`predictor_checkpoints.json` was committed. The Colab notebook retains some per-seed
validation PSS values in stored outputs but does not preserve the missing selected-step
record.

**These values are not estimated, interpolated, reverse-engineered, or inferred anywhere in
this protocol.**

### 5.3 Consequence, stated precisely

> The missing v0.1 selection artifacts prevent a retrospective calculation of the adaptation
> timing of the historical v0.1 run.

They do **not** block prospective measurement. Both arms are trained again under this
protocol, with their full validation curves, exposure counts, selected checkpoints, and
stopping reasons recorded from the beginning (§12, §13).

Recovery of the archived historical v0.1 Drive directory is listed as a **separate provenance
repair opportunity**; it is not a prerequisite for drafting, reviewing, freezing, or running
this experiment, and it is not undertaken here. Rerunning the historical 100,000-step v0.1
experiment is **not** proposed: the v0.1-derived arm here is itself a prospective run under
the new online protocol and the common 1,000-step ceiling.

---

## 6. Comparison arms

### 6.1 Arm A — v0.1-derived online arm

Preserves the authoritative **executable** v0.1 package:

| Element | Preserved value | Source |
|---|---|---|
| Morphology | **point agent**, no body radius | `experiment/seed_world/world.py:Agent` |
| Perception | one forward sensor, FOV 100°, 64 rays, bin-center, first-surface metric distance | `world.Sensor` / `world.DEFAULT_SENSOR` |
| Rasterization | `HorizonRenderer`, `render_range` = world diagonal | `experiment/seed_world/perception.py` |
| Encoder | frozen DINOv2-small, CLS, 384-d, hash-verified | `perception.py`; v0.2 port `v0_2/seed_world/encoder.py` |
| Latent target | single 384-d next latent | `predictor_data.EncodedTransitions` |
| Action representation | continuous `(turn_rad, forward)`, normalized to `[-1,1]` on the frozen support | `predictor.normalize_action` |
| Collision / movement | `Agent.turned` then `Agent.moved_forward_sliding` with the point contact epsilon (`clearance = 1e-6`) | `world.slide_move` |
| Predictor | `ResidualActionForwardModel`, `ẑ = z + Δ`, action encoder `Linear(2,32)→GELU→Linear(32,32)→GELU`, trunk `Linear(416,512)→GELU→LN→Linear(512,512)→GELU→LN→Linear(512,384)` | `predictor.py` |
| Objective | `cosine + 0.10 · MSE` | `predictor.predictor_loss`, `predictor_config.LOSS_MSE_WEIGHT` |
| Selection / reporting error family | **cosine only** | `train_predictor._val_cosine_error` |
| Baselines | copy-last `E_copy`; action-shuffle `E_shuffle`; no-action (neutral zero action) | `predictor.copy_last_error`, `predictor.shuffle_actions`, `train_predictor.evaluate_encoded` |
| Action-information index | `ADI = 1 − E_model / E_shuffle` (the **executed** v0.1 definition) | `predictor.adi` |
| Skill index | `PSS = 1 − E_model / E_copy` | `predictor.pss` |
| Optimizer | AdamW, lr `1e-3`, weight decay `1e-4`, grad-clip `1.0`, no schedule | `train_predictor.train_one_seed` |
| Parameter count (to be asserted at implementation) | **676,352** (derived from the above topology) | derived; assert in the manifest |

**Authorized changes for Arm A, and only these:**

1. the **online experience-supply mechanism** of §7 replaces `generate_train_replay`'s
   pre-generated corpus;
2. **exposure logging** (§12);
3. the **registered validation schedule** and the **cadence-independent stopping rule** of
   §10, replacing the inherited evaluation-count plateau rule;
4. **artifact retention** (§13);
5. **deterministic visualization** (§11).

**Unavoidable deviations from authentic historical v0.1, named explicitly** (this is *not* an
exact rerun of v0.1 and must never be described as one):

| # | Deviation | Why it is unavoidable | Consequence |
|---|---|---|---|
| A1 | Experience is online-generated, not a pre-generated 280,000-transition corpus | This is the intervention the experiment exists to make | Exposure accounting differs by construction; §7 |
| A2 | Layout bank is the bank chosen in §9, not v0.1's 40-layout bank (`LAYOUT_SEED_BASE = 20260714`) | Matched layouts across arms require **one** bank; v0.1's bank is not the v0.2 bank (`LAYOUT_SEED_BASE = 20260725`) | Arm A does not see historical v0.1 layouts. The **object-placement scheme is numerically identical** between `confirmatory.py` and `v0_2/seed_world/layouts.py` (20×20 world, 3 objects, centre band `[6,14]²`, min separation 4.0, square side `[2,3]`, triangle circumradius `[1.2,1.8]`, wall clearance 1.0), so the layout *family* is preserved; the *instances* are not |
| A3 | Starting poses are drawn from the **jointly valid** (disc-valid) set, not v0.1's point-valid set with a 0.5 wall inset | Required by the matched-start rule (§8.4) | Arm A's initial-state distribution is restricted relative to historical v0.1; the restriction is recorded |
| A4 | Validation uses the registered online-derived validation streams of §10, not v0.1's committed action-balanced `evaluation_transition_manifest.json` (50 per regime × bin) | A common validation design is required for a cross-version comparison, and the v0.1 evaluation manifest exists only for v0.1's own layout bank | Arm A's validation distribution is **random-walk-natural**, not action-balanced. v0.1's action-balanced regime estimator is therefore **not** reproduced; per-regime results here are natural-frequency estimates and must be labelled as such |
| A5 | Stopping is by the cadence-independent rule of §10, not `predictor.is_plateaued` (which counts evaluations) | Recorded method lesson, [`V0_2_ADAPTATION_EFFICIENCY_NOTE.md`](V0_2_ADAPTATION_EFFICIENCY_NOTE.md) §12 | The inherited plateau function may be computed and reported as a labelled diagnostic only |
| A6 | Budget ceiling is 1,000 optimizer steps, not 100,000 | The registered budget decision for this phase | Right-censoring is possible and is an interpretable outcome (§10.4) |
| A7 | Model seeds: **3** per arm, paired across arms (proposed), not v0.1's 5 | Paired-seed design across two arms; cost | Fewer replicates than historical v0.1; §18-D may revise |

Arm A is therefore named **"v0.1-derived"** everywhere, never "v0.1" and never "a rerun of
v0.1".

### 6.2 Arm B — current v0.2 primary binocular arm

Uses the current authoritative v0.2 primary binocular package unchanged:

| Element | Preserved value | Source |
|---|---|---|
| Morphology | **disc body**, `D = 1.0`, radius `r = 0.5D` | `v0_2/seed_world/morphology.py` |
| Eye geometry | two eyes on the anterior arc, `interocular_ratio = 0.5` (`b = 0.5D`, `s = 0.25D`, `f = √(r²−s²) = (√3/4)D`), radial visual axes at `±30°`, 120° FOV per eye, 77 rays per eye, 180° union panorama, 60° binocular overlap | `morphology.MorphologyConfig` |
| Perception pipeline | synchronized ordered `(left, right)` casts → v0.1 `HorizonRenderer` (bit-exact port) → frozen DINOv2-small per eye | `binocular.py`, `render.py`, `encoder.py`, `pipeline.py` |
| Latent targets | ordered `(z_L, z_R)`, each 384-d; concatenated `768` | `pipeline.BinocularLatent`, `stage_b_config` |
| Action representation | identical to Arm A | `stage_b_model.normalize_action` |
| Collision / movement | swept-disc collision with tangential sliding, `CONTACT_EPS = 1e-6` kept distinct from the radius | `collision.swept_disc_move` |
| Predictor | `BinocularResidualActionForwardModel`, input `[z_L; z_R; a]`, residual `ẑ = z + Δ`, **1,069,952 parameters** | `stage_b_model.py`; v2 manifest |
| Objective | equal-eye mean of `cosine + 0.10 · MSE` | `stage_b_config.loss_definition` |
| Selection / reporting error family | equal-eye mean validation **cosine** only | `stage_b_run._validation_cosine` |
| Baselines and indices | `E_copy`, `E_shuffle`, `PSS`, `ADI` — same formulas as Arm A, equal-eye averaged | `stage_b_model` |
| Optimizer | identical to Arm A | `stage_b_config` |

Arm B receives the **same class** of authorized changes as Arm A: online experience supply,
exposure logging, registered validation schedule, cadence-independent stopping, artifact
retention, deterministic visualization. Nothing else changes.

### 6.3 Arms explicitly **not** in this experiment

- **No new monocularized v0.2 arm.** The reserved monocular morphology control
  ([`V0_2_BINOCULAR_CONTRACT.md`](V0_2_BINOCULAR_CONTRACT.md) §9) remains future work and
  must not replace or delay this project-level bridge comparison.
- **No automatic duplicated-channel arm.** The repository audit found no active binding
  contract requiring the Stage B duplicated-channel control in this experiment: the Stage B
  contract governs Stage B only, and its §4.4 explicitly excludes new policies and new
  configurations. Adding it here would triple the movement-simulation cost and would not
  answer the bridge question. It is therefore **excluded** from this first bridge comparison.
  If human review decides it is required for interpretation, it enters as a registered third
  arm before freeze (§18-G), never afterwards.
- **No co-located divergent control**, alternative separations, convergent eyes, misaligned
  pairs, or ablations.

### 6.4 Inferential boundary of the comparison

Arm A and Arm B differ simultaneously in body (point vs disc), aperture (100° vs 180° union),
channel count (1 vs 2), latent dimensionality (384 vs 768), target space, collision semantics,
parameter count (676,352 vs 1,069,952), and prediction difficulty. This is a **package-level**
comparison and **isolates no single mechanism**. No result of this experiment may be
attributed to binocularity, separation, parallax, panorama, capacity, or morphology alone.

---

## 7. Online-generated movement — operational definition

### 7.1 The distinctions this protocol keeps separate

| Term | Definition | Status in this experiment |
|---|---|---|
| **Pre-generated movement-conditioned transitions** | Poses/actions produced once, before training, and stored | **Not used for training** |
| **Fixed replay corpus** | A stored, finite transition set sampled repeatedly during training | **Not used for training**; used only for validation (§10.1) |
| **Online random-walk trajectory generation** | Attempted actions are drawn **during** trajectory production, interleaved with training | **Used** |
| **Fresh transition generation** | Every training transition is produced newly during the run and has never been presented before | **Used** |
| **Training directly from fresh transitions** | Each optimizer update consumes only newly generated transitions | **Used** (preferred candidate, §8) |
| **Training through a replay buffer** | Fresh transitions are stored and re-sampled | **Not used** in the preferred candidate; a fallback is specified in §8.5 |
| **Closed temporal trajectory generation** | Each stream advances sequentially, its environment and policy state persisting across updates | **Used** |
| **Learned closed-loop action selection** | The predictor's outputs influence which action is taken | **Not used, and prohibited here** |
| **Independent world or object motion** | Objects move without agent action | **Not used, and prohibited here** |

### 7.2 What "online" means and does not mean

In this phase:

- actions are generated by a **frozen, auditable random-walk policy**;
- the policy is **not optimized** and has no learnable parameter;
- the predictor **learns from** the transitions the policy produces;
- the predictor's outputs **do not select or modify** the actions;
- the **environment remains static** — no independently moving objects, no other agents, no
  environmental dynamics;
- only the agent's **attempted and realized motion** changes its observations.

**The agent does not learn how to move.** No statement in any artifact produced under this
protocol may say or imply that it does.

### 7.3 Policy audit — the authoritative v0.1 random walk

Audited from committed code, not from narrative.

`experiment/seed_world/instinct.py:random_walk_action(rng)` and its verbatim v0.2 port
`v0_2/seed_world/policy.py:random_walk_action(rng)`:

```python
max_turn_rad = math.radians(MAX_TURN_DEG)      # 20.0 deg
turn_rad = float(rng.uniform(-max_turn_rad, max_turn_rad))
forward  = float(rng.uniform(MIN_FORWARD, MAX_FORWARD))   # [0.2, 0.6]
return turn_rad, forward
```

Findings:

1. **Exact reconstruction is possible.** The full distribution is committed in executable
   form. There is **no missing policy information**, so no prospective reconstruction is
   needed and none is invented. The v0.2 port is byte-equivalent in behaviour and is covered
   by `v0_2/tests/test_policy.py`.
2. **There is no momentum correlation.** The turn and forward draws are **independent
   uniforms**, redrawn every step. The "momentum-correlated random walk" mentioned in
   [`V0_2_SCOPE.md`](V0_2_SCOPE.md) is an *open, evidence-deferred option for a later phase*,
   **not** part of the authoritative v0.1 distribution, and it is **not** introduced here.
3. **There are no action probabilities to recover** beyond the two uniform supports; the
   v0.1 `ACTION_BINS` are an *evaluation-side* stratification (`confirmatory.py`), not a
   generative policy parameter.
4. **The only internal policy state is the RNG state.** Draw order (turn, then forward) is
   fixed and defines the stream.
5. **The command generator is exogenous.** It consumes only `rng`. It reads no realized pose,
   no collision result, no percept, no world geometry, no morphology. This is enforced
   structurally: `instinct.py` and `policy.py` import neither `world`/`geometry` nor any
   perception module, and `instinct._validate()` asserts the locality declaration at import.

**Consequence for the matched-command design:** the exogenous command stream **can** remain
identical across the two bodies. There is **no** conflict to resolve, and no item is placed in
§18 on this account.

### 7.4 A further audited property of the current implementations

In both `experiment/seed_world/world.py` and `v0_2/seed_world/collision.py`, **rotation is
never blocked**: `Agent.turned` / `BodyPose.turned` apply the full attempted turn, and only
*translation* is clipped by collision. Therefore, under an identical attempted-command stream
and an identical initial heading:

- **realized rotation ≡ attempted rotation**, exactly, in both arms;
- **heading sequences remain identical across arms**, for the whole run;
- the **attempted translation vector** `(cos θ, sin θ) · forward` is therefore also identical
  across arms;
- divergence between arms appears **only in realized position** (and, through position, in
  observations).

This is recorded as a property of the current code that the smoke test must assert, not as an
assumption. If a future body makes rotation collidable, this property fails and the protocol
must be re-versioned.

---

## 8. Exposure design

### 8.1 The budget ceiling

**Maximum default training budget: `1,000` optimizer steps per run.**

- It is a **ceiling, not a target**.
- It is **not** a success criterion and **not** a performance threshold.
- It is a **prospective resource boundary** motivated by Stage B v2 (§4).
- A preregistered **cadence-independent stopping rule** may stop a run earlier (§10.3).
- Early validation must be dense enough to observe a possible window near **500–700** steps
  (§10.2).
- If validation is still improving at step 1,000, the run is **right-censored at the
  registered boundary**.
- The budget is **not increased after inspecting that result**. Any extension requires a
  separately versioned protocol frozen before rerunning.
- **Right-censoring is an interpretable outcome, not an implementation failure.**

### 8.2 Audit of the candidate exposure arithmetic

The candidate design states: with batch size 256 and 1,000 optimizer updates, a no-replay
design presenting one newly generated transition per batch element per update would present
**256,000 fresh transitions per run**.

Verification of the inputs against committed artifacts:

- batch size 256 — `predictor_config.BATCH_SIZE` and `stage_b_config.BATCH_SIZE`: **verified**;
- 1,000-step ceiling — the registered decision in
  [`V0_2_ADAPTATION_EFFICIENCY_NOTE.md`](V0_2_ADAPTATION_EFFICIENCY_NOTE.md) §4: **verified**;
- `256 × 1,000 = 256,000`: **arithmetic, verified**;
- v0.1's 280,000 distinct training transitions: **settled** by the prior repository-grounded
  task (§5.1, §5.3); the underlying `N_PER_LAYOUT = 10,000` lives in the Colab notebook, which
  is **not opened** in this task.

**The two numbers are close but not identical, and are never described as identical:**

| Quantity | Value |
|---|---:|
| Candidate fresh transitions per run | 256,000 |
| Historical v0.1 distinct training transitions | 280,000 |
| Absolute difference | **24,000 fewer** |
| Candidate as a fraction of v0.1 | **91.43%** (`256,000 / 280,000 = 0.914285…`) |
| Relative shortfall | **8.57%** |

For contrast, the *examples-presented* accounting is not close at all: v0.1's budget-implied
maximum is `100,000 × 256 = 25,600,000` examples presented over 280,000 distinct transitions
(≈ 91.4 repeated passes), whereas the candidate presents **256,000 examples over 256,000
distinct transitions — exactly one pass, zero reuse**. The candidate matches v0.1 approximately
in *distinct experience* while presenting roughly **100× fewer examples**. Both accountings are
reported; neither alone settles a sample-efficiency question.

### 8.3 The preferred candidate: a vectorized bank of persistent streams

| Property | Value |
|---|---|
| Persistent trajectory streams | 256 |
| Transitions drawn per stream per optimizer update | 1 (the next sequential transition) |
| Batch size | 256 (one transition per stream) |
| Transition replay | none |
| Optimizer updates | ≤ 1,000 (ceiling) |
| Generated training transitions at the ceiling | 256,000 |
| Distinct transition identities | 256,000 (every transition unique) |
| Per-stream policy state | retained across updates (one RNG per stream) |
| Per-stream environment state | retained across updates (pose + layout) |
| Stream identity and policy seeds | paired across arms |
| Trajectory length | 1,000 transitions per stream (no reset within a run) |

This is a **candidate, not an authorized implementation**.

### 8.4 Feasibility audit of the candidate

| Question | Finding |
|---|---|
| Is one stream per batch element technically feasible? | **Yes, in principle.** The step function is a pure map from `(world, pose, rng)` to `(pose', action)`; 256 independent instances are trivially parallel. **Blocking risk:** the current `raycasting`/`world.perceive` implementations loop over rays in Python, so ~39,400 casts per update (Arm B) would dominate wall-clock. Vectorization across rays, eyes, and streams is required. See the implementation plan §4. |
| Does it change the intended temporal semantics? | **Partly, and the change is named.** Historical v0.1 used **28 streams of 10,000 sequential steps**; the candidate uses **256 streams of 1,000 sequential steps**. Within-stream temporal continuity is preserved in both; the candidate has **more starting-pose diversity and less within-stream mixing**. Because the predictor is memoryless and single-step (no recurrence, no history), this changes the **marginal state distribution**, not the form of the learning signal. It must be reported, not glossed. |
| Can the encoder process the required observations within memory? | **Yes with chunking.** Per update: Arm B needs 256 poses × 2 eyes = **512** DINOv2-small forwards; Arm A needs **256**. At 224×224×3 float32 the raw batch is ≈ 308 MB (Arm B), so encoding must be chunked (e.g. 4 × 128 images). Peak GPU memory is then well inside a 16 GB device. **To be measured in the smoke test, not assumed.** |
| Is current/next latent caching possible and valid? | **Yes, and it halves encoder cost.** Within a stream, `z_{t+1}` of update *k* is exactly `z_t` of update *k+1* — same world, same pose, same morphology, same deterministic pipeline. Caching one latent per stream is therefore **valid, not an approximation**. Only the *new* pose must be encoded each update (after the first). The smoke test must assert cache-vs-recompute bit-identity on a small case. |
| Can both arms use the same stream accounting? | **Yes.** Stream identity, stream count, transitions-per-stream, and update count are body-independent. Only the *realized* trajectories differ. |
| Does trajectory termination or reset change distinct-transition accounting? | **Not in the candidate**, because there is no reset: 256 streams × 1,000 steps = 256,000, each identity unique. If human review adopts resets, distinct-transition accounting must be recomputed and reported, and reset events must be logged per stream. |
| Can layouts be assigned without uncontrolled imbalance? | **Only if the number of training layouts divides 256.** The current v0.2 discovery split is 6 train / 2 validation — and `256 / 6 = 42.67`, i.e. four layouts would carry 43 streams and two would carry 42. This is a real design constraint and is raised as §18-B. |
| Do parallel streams remain deterministic? | **Yes, if each stream owns its own RNG.** Each stream must be seeded from `(policy_seed_base, stream_id)` — never from a single shared generator whose consumption order could depend on execution order. Concurrency must not touch the RNG. |
| Should the number of active streams equal the batch size? | **In the preferred candidate, yes** — that is what makes "one fresh transition per batch element per update" exact and zero-reuse. Decoupling them requires a replay buffer, i.e. the fallback of §8.5. |

**Verdict:** the fresh-transition design is **preferred**, conditional on the vectorization
work in the implementation plan and on the smoke-test measurements. It redirects compute from
repeated passes over a small fixed corpus toward varied experience — the stated purpose of the
budget decision.

### 8.5 If the candidate proves infeasible

No silent substitution. If the smoke test shows the candidate cannot meet its resource
envelope, the narrowest alternative is a **bounded FIFO replay buffer** that keeps the
generation rate below one fresh transition per batch element:

- generate `m < 256` fresh transitions per update, append to a FIFO buffer of capacity `C`;
- sample the 256-element batch uniformly from the buffer with the seeded generator.

If that path is taken, the protocol must be re-versioned **before** running and must record:
the blocker; the chosen `m` and `C`; the sampling policy; fresh transitions generated;
examples presented; **replay ratio** (`examples presented / distinct transitions`); expected
and observed reuse per transition; the temporal consequence (a buffer breaks the exact
one-step-per-stream-per-update correspondence); the cross-version interpretation consequence
(exposure is no longer one-pass, so "distinct experience" and "examples presented" diverge
again); and any new human decision. **This fallback is not authorized by this draft.**

### 8.6 Mandatory exposure reporting

For every arm, every seed, and every run, report:

optimizer steps; batch size; examples presented; generated transitions; distinct transition
identities; number of active trajectory streams; trajectory length and reset policy;
replay-buffer size and sampling policy (or `none`); expected reuse and observed reuse;
layouts and layout roles; policy seed, model seed, layout seed, and stream seeds; validation
cadence; checkpoint-selection rule; stopping reason; movement-generation method; cumulative
**attempted** distance; cumulative **realized** distance; collision count; sliding count; and
wall-clock time.

---

## 9. Layouts, roles, seeds, and pairing

### 9.1 Layout roles

Three disjoint roles, separated at the **layout** unit (never the transition):

| Role | Use |
|---|---|
| `train` | supplies the persistent training streams |
| `validation` | supplies the registered validation streams; never used to fit weights |
| `held_out` | **sealed**; IDs read only to enforce exclusion; never rolled out, encoded, or evaluated |

Both arms use **the same layout instances in the same roles**. This is only possible because
the object-placement scheme in `experiment/seed_world/confirmatory.py` and
`v0_2/seed_world/layouts.py` is numerically identical (§6.1, A2), so one bank is valid
geometry for both bodies. The bank choice itself is §18-A.

### 9.2 Starting poses

Starting centres and headings are sampled from the **intersection of poses valid for both
bodies**. Because the point body is valid wherever it is inside the world and outside every
object, and the disc body additionally requires
`min_surface_clearance(world, x, y) ≥ r + CONTACT_EPS` with `r = 0.5`, the intersection is
exactly the **disc-valid** set (`v0_2/seed_world/collision.is_valid_center`).

The resulting **restriction of the initial-state distribution** must be recorded per layout:
the accepted fraction of uniform proposals, and the fact that Arm A is thereby denied the
band within `0.5 + 1e-6` of any surface that historical v0.1 could occupy. Both arms are
restricted identically, so the restriction is a property of the comparison, not of one arm.

### 9.3 Seeds and pairing

| Seed | Scope | Pairing |
|---|---|---|
| `layout_seed` | layout generation | identical across arms |
| `policy_seed_base` | attempted-command streams | identical across arms |
| `stream_id` | one persistent stream | identical set across arms; same stream id ⇒ same layout, same start pose, same command stream |
| `model_seed` | parameter initialization and batch ordering | paired across arms (same integer); **initial weights are not identical across arms** because the parameter shapes differ (384 vs 768 latent width) — this is named, not hidden |
| `validation_policy_seed_base` | validation streams | identical across arms, **disjoint** from training policy seeds |
| `action_shuffle_seed` | deterministic action permutation | derived per (arm, seed, layout) by SHA-256, following `stage_b_config.ACTION_SHUFFLE_ALGORITHM` |

Proposed model seeds: `[0, 1, 2]` per arm (3 paired seeds), matching Stage B. §18-D may revise.

---

## 10. Validation design, competence, and censoring

### 10.1 Validation experience is defined separately from training experience

**Proposed design: fixed, preregistered, deterministically generated validation streams,
reused unchanged at every checkpoint.**

- Validation streams are generated **once**, at run start, from **validation-only layouts**
  and **validation-only policy seeds**, by the same online random-walk generator.
- Once generated, the validation transition set is **frozen for the whole run** and its
  latents are encoded once and cached.
- The **same** transitions are evaluated at every checkpoint, so checkpoint selection cannot
  be confounded by a change in validation samples between steps.
- Validation layouts and policy seeds are **isolated** from training layouts and training
  policy seeds.
- The validation set's SHA-256 (over transition identities and actions) is recorded in the
  experiment manifest before training.

Rationale for choosing this over freshly generated per-checkpoint validation: with ~40
checkpoints under a 1,000-step ceiling, per-checkpoint regeneration would multiply the
world-simulation and encoder cost by ~40 **and** would inject sampling noise directly into the
selection rule. Both are unacceptable. The cost is that validation is a *fixed sample of the
online distribution*; it is described as such, never as "fresh online validation".

Proposed size: **32 validation streams × 100 transitions = 3,200 validation transitions per
arm**, spread evenly over the validation layouts (4× the Stage B v2 validation set). Exact
size is §18-C.

**No sealed confirmatory test payload is inspected at design, implementation, or execution
time.**

### 10.2 Validation cadence

Proposed registered schedule under the 1,000-step ceiling:

| Segment | Steps | Count | Eligible |
|---|---|---:|---|
| Untrained diagnostic | `0` | 1 | **No** |
| Uniform fine grid | `25, 50, 75, …, 1000` (every 25) | 40 | Yes |
| **Total** | | **41** | **40 eligible** |

This places **8 eligible checkpoints inside the 500–700 reference window** and brackets it on
both sides, so the Stage B v2 window can be observed or excluded rather than assumed. Cadence
is an **observation schedule only**; it never defines a stopping or adequacy rule (§10.3).

If a run's selected checkpoint is step 25 (the earliest eligible point), the minimum is
**left-censored at the new boundary**; that fact is reported plainly and no new experiment is
launched by this protocol.

### 10.3 Checkpoint selection and the cadence-independent stopping rule

**Selection (inherited, unchanged):** lowest validation cosine error — single-latent for
Arm A, equal-eye mean for Arm B — ties resolved to the **earliest** step
(`err < best − 1e-15`, v0.1 `select_checkpoint` semantics).

**Stopping rule (new, cadence-independent — expressed in optimizer steps):**

> Let `B(s)` be the best validation error observed at or before optimizer step `s`. After a
> minimum of `S_min` optimizer steps, stop at the first checkpoint step `s` such that
> `B(s) ≥ (1 − δ_rel) · B(s − W)`, i.e. the best-so-far error has improved by less than
> `δ_rel` in relative terms over the preceding window of `W` **optimizer steps**.

`S_min`, `W`, and `δ_rel` are **not** set by this draft (§18-E). Their units are optimizer
steps and a dimensionless relative improvement, so changing the validation cadence changes
only the *resolution* at which the rule is evaluated, never *when it can fire*. The inherited
evaluation-counting `is_plateaued` may be computed and reported as a **labelled diagnostic
only**; it never sets `run_status` and never stops a run.

### 10.4 Right-censoring

A run is `right_censored = true` when either:

- it reaches step 1,000 without the stopping rule firing; or
- its selected checkpoint lies within `W` steps of the 1,000 ceiling (so the observed minimum
  cannot be bracketed on its right).

Right-censored runs are reported, plotted (§11-A), and included in every fixed-exposure
comparison. They are **never** excluded, and the budget is **never** raised in response.

### 10.5 Competence, adequacy, and the cross-version coordinate

Two levels are kept apart.

**Within-version adequacy (always available).** Each arm has a registered adequacy criterion
expressed against **its own** baselines: a minimum `PSS` (skill over its own copy-last
baseline) and a minimum `ADI` (action dependence over its own shuffled-action baseline),
sustained at a checkpoint. The threshold values are §18-F. Time-to-adequacy is reported in
optimizer steps, examples presented, and generated transitions.

**Cross-version common competence coordinate (conditional, and not assumed).** Candidates
were evaluated, not adopted:

| Candidate | Assessment |
|---|---|
| Raw cosine error, MSE | **Rejected.** Arm A's target is one 384-d latent; Arm B's is an equal-eye mean over two. Different target spaces, different dimensionality, different difficulty. Never compared as if equivalent. |
| `PSS = 1 − E_model/E_copy` | **Candidate.** Dimensionless; identical formula; each arm normalized by **its own** copy-last baseline, so the unit is "fraction of that package's own copy-last error removed". **Caveat, and it is load-bearing:** the denominators differ substantially (Stage B v2: `E_copy` ≈ 0.0767 primary vs 0.0628 duplicated), and `V0_1_CLOSING.md` §3 establishes that PSS measures *action-utility*, not difficulty. A PSS-matched threshold is a defensible **relative-improvement** coordinate; it is **not** a difficulty-matched one. |
| `ADI = 1 − E_model/E_shuffle` | **Candidate**, with the same self-normalization property and the same denominator caveat. Measures action dependence, not competence. |
| Fraction of a preregistered within-package asymptotic improvement | **Rejected for this experiment.** Under a 1,000-step ceiling with possible right-censoring, no asymptote is observable, and estimating one from the same run that is being judged is circular. |
| Fixed-exposure comparison at registered steps | **Adopted, unconditionally.** Reporting both arms at the same registered optimizer-step and examples-presented coordinates is always valid, because the *exposure* coordinate is genuinely common even when the *error* coordinates are not. |

**Registered rule.** If, at the pre-freeze review, human decision fixes a PSS-based adequacy
threshold that is judged package-neutral (§18-F), then **time-to-adequacy in exposure
coordinates** is the registered common competence coordinate, and cross-version timing
statements are permitted **with the denominators reported alongside**. If no such threshold is
fixed, the experiment is limited to:

- within-version learning dynamics;
- within-version time to its own registered adequacy criterion;
- fixed-exposure package-level comparisons;
- descriptive cross-version curve comparison;

and **no claim that one system learned faster in a shared scientific sense** may be made.

---

## 11. Metrics and reporting

### 11.1 The two axes are kept separate

Following the central v0.1 finding, **absolute predictive difficulty** and **utility of action
information** are reported on separate axes and never collapsed into one ratio.

### 11.2 Required measurements, per arm × seed × validation layout

| Quantity | Definition | Axis |
|---|---|---|
| `E_model` | mean cosine distance between predicted and actual next latent (equal-eye for Arm B) | difficulty |
| `MSE` | per-eye and mean latent MSE | difficulty (secondary) |
| `E_copy` | copy-last baseline: cosine distance from `z_t` to `z_{t+1}` | difficulty (baseline) |
| `E_shuffle` | `E_model` recomputed with deterministically permuted action rows | action information |
| `E_no_action` | `E_model` recomputed with the neutral normalized action `(0, 0)` | action information |
| `PSS` | `1 − E_model / E_copy` | action-conditioned skill |
| `ADI` | `1 − E_model / E_shuffle` — **the executed v0.1 definition**, normalized by `E_shuffle`, not `E_copy` | action information |
| `action_shuffle_ratio` | `E_shuffle / E_model` | action information |

**Definition audit (performed, and binding).** `predictor.pss` is `1 − e_model/e_copy`;
`predictor.adi` is `1 − e_true_action/e_action_shuffle`, invoked as `P.adi(E_model, E_shuf)`.
The alternative `PSS_true − PSS_shuffle = (E_shuffle − E_model)/E_copy` is a **different
quantity** and is not what produced the v0.1 result. Both arms use the executed definitions
unchanged; the two definitions are never mixed, and no new variant is created.

### 11.3 Cross-version comparability rule

> `PSS` and `ADI` are numerically comparable across arms **at the metric-definition level
> only** — identical formulas, identical cosine error family. They are **not** a controlled
> scientific comparison: the losses, prediction targets, target dimensionality, denominators,
> baselines, evaluation distributions, apertures, bodies, and parameter counts all differ.

Every cross-arm table must print the **raw numerators and denominators** beside any ratio. A
PSS or ADI difference without its denominators is not interpreted.

### 11.4 Additional required reporting

- **Fixed-exposure results** at preregistered checkpoints (proposed: 100, 250, 500, 700, 1,000
  optimizer steps; equivalently 25,600 / 64,000 / 128,000 / 179,200 / 256,000 generated
  transitions), for both arms, whether or not either has stopped.
- **Selected validation checkpoint** and its exposure coordinates.
- **Paired seed differences** where valid — paired *within* an arm across seeds, and *across*
  arms only at matched (seed, layout, stream) identity, always with denominators.
- **Generalization**: per-validation-layout results and the spread across layouts; also the
  train-stream running error versus validation error at the same step.
- **Exposure required to reach the registered adequacy criterion** (§10.5), per arm and seed.
- **Right-censoring status** for every run.
- **Realized movement and collision exposure**: attempted vs realized distance, collision
  count, sliding count, and per-arm distributions.
- **Spatial organization of prediction error**: per-transition error aggregated by the v0.1
  geometric regimes (`interior`, `near_surface`, `border`) computed post hoc by the evaluator
  from god's-eye geometry, reported at **natural random-walk frequency** and explicitly
  **not** as v0.1's action-balanced estimator (§6.1, A4).

### 11.5 Aggregation discipline

Report each (arm, seed, validation layout) unit; then each seed with equal layout weight; then
the overall descriptive mean with equal weight across seeds and layouts; then min, max, and
range. Do **not** report transition-level p-values, treat transitions as independent
replicates, apply a confirmatory significance threshold, or issue a binary "version X wins"
verdict.

---

## 12. Point-versus-disc trajectory divergence

### 12.1 The authorized matching rule

> **Match exogenous attempted motor commands, not realized trajectories.**

"Matched" means: matched layouts and layout roles; matched policy seeds; matched
trajectory-stream identities; matched exogenous attempted-action sequences; matched
optimizer-step and exposure ceilings; jointly valid starting centre positions and headings;
paired model seeds where meaningful; common registered validation coordinates; identical
accounting definitions.

"Matched" does **not** mean: identical realized trajectories; identical observations;
identical collision exposure; identical sliding exposure; identical traveled distance;
identical perceptual dimensionality; identical losses or target spaces; identical internal
prediction difficulty.

### 12.2 The concrete cause of divergence

- Arm A uses a **point agent** (`world.slide_move`, contact epsilon `1e-6`, no body radius).
- Arm B uses a **disc** of radius `r = 0.5D`.
- Arm B uses **swept-disc collision** with **tangential sliding**
  (`collision.swept_disc_move`), stopping the centre at `r + CONTACT_EPS` from every surface.

Under an identical attempted action from an identical valid centre pose, the **disc can
collide and slide where the point passes freely**. Therefore, after the first differential
collision or movement constraint, the two bodies generally realize **different trajectories**.
This is **expected and can be typical rather than exceptional**: the disc's effective free
space is the world eroded by 0.5 world units at every surface.

This divergence is **not "fixed"** by giving Arm A the disc body, the disc collision geometry,
or v0.2 sensor placement. That would create a new morphology control and would destroy the
v0.1-derived package the experiment exists to carry forward.

### 12.3 Primary analysis uses the complete divergent trajectories

The **primary package-level comparison uses every generated transition**, divergence included.

The analysis is **not** restricted to transitions where neither arm reports a collision. Such
conditioning would select on a **consequence of morphology**, and — because trajectories have
already diverged — it would not restore trajectory equivalence in any case.

### 12.4 Secondary diagnostic: the geometrically paired prefix

A **secondary, clearly labelled diagnostic** may examine, per stream, the prefix before the
first realized-pose divergence or first differential collision — the interval during which
both bodies occupy the same centre pose and the same heading. Report the distribution of
prefix lengths across streams. This is a **diagnostic**, never the primary result, and it may
not be substituted for §12.3 in any summary.

### 12.5 What remains comparable after divergence

| Quantity | Status after divergence |
|---|---|
| Attempted command streams | **Identical by construction** — comparable exactly |
| Heading sequences | **Identical** under the audited implementations (§7.4) — comparable exactly |
| Optimizer steps, examples presented, generated/distinct transitions | **Identical accounting** — comparable exactly |
| Number of streams, stream identities, layouts and roles | **Identical** — comparable exactly |
| Realized position, traveled distance, collision and sliding counts | **Divergent** — comparable as *measured outcomes of morphology*, never as matched conditions |
| Observations, `E_copy`, `E_model`, `E_shuffle`, MSE | **Package-internal** — interpreted within each arm; cross-arm only with denominators and the §11.3 caveat |
| `PSS`, `ADI` | Self-normalized within package; cross-arm only under §11.3 and, for timing claims, §10.5 |
| Per-regime error ordering (`interior < near_surface < border`) | **Comparable as an ordering**, since it is an ordinal statement inside each package |

---

## 13. Logging and reproducibility requirements

### 13.1 Field classes

Three classes, structurally separated by file, following the Stage A `PayloadView` idiom
(`v0_2/seed_world/dataset.py`).

**Model-facing** (the only fields any tensor entering the network may contain):

`z_t` (Arm A: 384-d; Arm B: ordered `z_L_t`, `z_R_t`), `action_t`, `z_{t+1}` (target).

**Training-control** (drives the run; never enters the network):

run id, arm, model seed, optimizer step, batch indices, stream ids in the batch, validation
checkpoint step, selected checkpoint step, stopping reason, right-censoring indicator.

**Diagnostic sidecar (god's-eye; never available to the predictor or the action policy):**

pose and heading, layout id, stream id, transition identity, attempted translation, attempted
rotation, realized translation, realized rotation, collision indicator, sliding indicator,
cumulative realized distance, cumulative attempted distance, geometric regime label,
occlusion/entity labels, per-transition prediction error, copy-baseline error, shuffled-action
and no-action results.

The researcher–agent boundary is preserved structurally: diagnostic fields live in a separate
file whose loader exposes no model-facing API, exactly as `PayloadView` / `load_provenance`
already enforce for `discovery_small_v1`.

### 13.2 Minimum record

Per run: run id; arm; git commit; protocol path and SHA-256; experiment-manifest SHA-256;
encoder manifest hash and `param_sha256`; perception-pipeline manifest hash; morphology
manifest hash (Arm B) / sensor record (Arm A); model and configuration hashes; policy version
and `policy_manifest_hash`; policy seed; model seed; layout seed; validation policy seed;
deterministic settings; environment record; wall-clock timing.

Per transition (diagnostic sidecar): trajectory-stream id; transition identity; optimizer step
at which it was presented; examples presented; generated-transition count;
distinct-transition count; pose and heading (t and t+1); attempted action; realized
translation and rotation; collision indicator; sliding indicator; cumulative realized
distance; current and next percept references; and — for validation transitions —
per-transition prediction error, copy-baseline error, and action-shuffle / no-action results.

Per checkpoint: validation checkpoint step; every validation metric; examples presented;
generated and distinct transition counts; the best-so-far record; and the stopping-rule state.

### 13.3 Determinism

Each stream owns its own `numpy.random.Generator` seeded from `(policy_seed_base, stream_id)`.
Batch construction, parameter initialization, and action shuffling use the seeded torch/NumPy
generators already used by Stage B. Determinism is claimed **within a pinned software stack
and device class only**, following `pipeline.build_perception_pipeline_manifest`'s determinism
note; cross-device bit-identity is not claimed.

---

## 14. Mandatory selection-artifact retention

The lesson of the v0.1 artifact gap (§5) is applied as a hard requirement.

> For every formal arm and every seed, the artifacts that establish model selection are
> committed to the repository and never exist only inside git-ignored logs.

Committed, at minimum:

- the **complete validation curve** at all registered validation steps;
- the **selected checkpoint step**;
- **fixed-checkpoint metrics** at every registered fixed-exposure coordinate;
- the **selection criterion** as executed;
- the **per-seed stopping reason**;
- the **right-censoring status**;
- **examples presented** at every registered checkpoint;
- **generated** and **distinct** transition counts;
- the **experiment manifest**;
- relevant **configuration and protocol hashes**;
- the selected checkpoint's **identity and integrity hash** (`state_dict` SHA-256);
- **deterministic seeds and pairing metadata**.

Large binaries (model checkpoints, full per-transition logs, cached latents) need not be
tracked in Git where that conflicts with the established artifact-size policy — but if they
are stored elsewhere under the repository's provenance system, their **immutable identifiers,
hashes, and retrieval metadata are committed**.

**No formal run is complete until its selection record is durable, tracked in the repository,
and internally linked from the report or the active result index.** This applies equally to
Arm A and Arm B.

---

## 15. Mandatory visual observability

Visual analysis is a **required** part of this experiment, not an optional extra. Every figure
below is generated **deterministically from the raw logged results**, requires no manual
editing, and is saved with the run artifacts and referenced by the report.

### 15.1 Figure A — learning dynamics

One comparable training/validation figure showing, for both arms:

- every seed's validation curve;
- the aggregate tendency and its variability;
- the fixed registered validation steps;
- the selected checkpoint of each run;
- the **500–700 reference window** from Stage B v2;
- the **1,000-step ceiling**;
- **right-censored runs**, marked distinctly;
- identical axes and scales across comparison panels **wherever the underlying units are
  meaningfully comparable**.

Because Arm A's and Arm B's cosine errors are **not commensurable** (different target spaces),
they are **not** placed on one shared axis that implies equivalence. The figure uses **aligned
panels with explicit units**. A **common normalized panel** (PSS versus exposure) may be added
**only** with a caption stating that each arm is normalized by its own `E_copy` and printing
both denominators.

### 15.2 Figure B — spatial trajectory and error map

For each arm and each selected diagnostic seed, a top-down map showing:

world geometry; the agent-centre trajectory; start and end markers; heading (arrows or a
readable direction encoding); prediction error encoded by colour; collision events; sliding
events; the relevant geometric regimes; occlusion transitions where available.

Rules: **identical spatial scales** across paired panels; **identical colour scales only when
the error quantity is commensurable** — across arms it is not, so each arm carries its own
colour scale with the range printed. Paired panels must make it visually obvious that
**matched commands do not imply matched realized paths**: the same stream id is drawn for both
arms side by side, with the divergence point marked.

### 15.3 Figure C — compact temporal diagnostic

A stacked time-series over a window of one diagnostic stream, relating: attempted action
(turn, forward); realized translation and rotation; collision indicator; sliding indicator; a
scalar measure of perceptual change (e.g. `E_copy` per step); and per-transition prediction
error.

An **animation may be proposed as an additional exploratory artifact**; it does **not** replace
any required static figure.

### 15.4 Leakage rule

Every figure uses **post-hoc god's-eye information only**. No figure pipeline may expose global
position, layout identity, regime labels, future observations, collision maps, or error maps
**to the model** or to the action policy. The figure code reads the diagnostic sidecar; the
training path never does.

### 15.5 The interpretation firewall

> Visualizations may reveal implementation failures and generate new hypotheses, but they may
> not retroactively change preregistered criteria or interpretation rules for the run that
> produced them.

If a visualization reveals a **software defect**: preserve the original run as diagnostic
evidence; document the defect; fix it under a **new version**; rerun under an explicitly
versioned authorization.

If a visualization reveals a **scientific pattern**: label the observation **exploratory**;
preserve the original registered interpretation; carry the hypothesis prospectively into a
later protocol.

---

## 16. Controls, decision table, and known confounds

### 16.1 Controls carried in this experiment

| Control | Purpose |
|---|---|
| Copy-last baseline, per arm | Is the model better than "nothing changed"? |
| Action-shuffle, per arm, deterministic permutation | Does the model use the *registered* action? |
| No-action ablation (neutral `(0,0)`), per arm | Descriptive; not the action-dependence gate |
| Untrained-model diagnostic at step 0 | Where each model actually starts relative to copy-last (the residual head is **not** initialized near zero — `V0_2_STAGE_B_CONTRACT.md` §14.4) |
| Paired attempted-command streams | Removes command-sequence variation as an explanation of any arm difference |
| Identical layouts and roles | Removes layout variation |
| Held-out firewall | Prevents test contamination |
| Encoder hash verification | Prevents perceptual drift between arms or across runs |

### 16.2 Decision table

Evaluated mechanically after the run, from the emitted artifacts. "Competence" means the
registered within-version adequacy criterion of §10.5 / §18-F.

| # | Observed outcome | Registered reading |
|---|---|---|
| 1 | Both arms reach competence before step 1,000 | Report both time-to-competence values in exposure coordinates. A cross-version *timing* statement is permitted **only** if a package-neutral common coordinate was fixed before execution (§10.5); otherwise report within-version timings side by side without a "faster" claim |
| 2 | Only the v0.2 arm reaches competence | Report as a package-level difference under this regime and budget. **Not** evidence for binocularity, separation, or parallax (§6.4). Arm A is reported as not reaching its own criterion within 1,000 steps |
| 3 | Only the v0.1-derived arm reaches competence | Symmetric to #2, with the same prohibition on mechanism attribution |
| 4 | Neither arm reaches competence | A valid outcome about the **budget and regime**, not about either system's capacity. Do not raise the budget in response; a larger budget requires a new versioned protocol |
| 5 | One or both arms right-censored at 1,000 | Report `right_censored = true`; include the run in all fixed-exposure comparisons; make no statement about where its minimum would have been |
| 6 | Action information useful in both (ADI and shuffle ratio above the registered floor) | The self-half established in v0.1 is preserved under online movement in both packages |
| 7 | Action information useful in only one arm | Report as a package-level dissociation with the raw `E_model`, `E_shuffle`, and `E_copy` printed. No mechanism attribution |
| 8 | Neither arm uses action information | Treat first as a possible **implementation defect** (§16.4): audit the action path, the pairing asserts, and the shuffle permutation before any scientific reading |
| 9 | One package has lower absolute error but no defensible timing advantage | Report both axes separately and state explicitly that lower absolute error in non-commensurable units is **not** evidence of faster adaptation |
| 10 | Results reverse across layouts or seeds | Report the reversal as emitted, with per-unit tables. Do not aggregate a reversal away; do not select a subset |
| 11 | The common metric proves invalid after implementation audit but before execution | Fall back to the §10.5 restricted reporting set (within-version only) and record the invalidation in the protocol version note **before** running |
| 12 | A software defect invalidates a run | `run_status = invalid` with the exact failed check; preserve the run as diagnostic evidence; fix under a new version; rerun under explicit authorization. An invalid run says nothing about either system |

### 16.3 Known confounds, recorded before execution

1. **Package-level bundling** — body, aperture, channel count, latent width, target space,
   collision semantics, and parameter count all differ between arms (§6.4).
2. **Parameter count** — 676,352 (Arm A) vs 1,069,952 (Arm B). Capacity is **not** matched
   across arms and cannot be, without abandoning one authoritative package.
3. **Denominator asymmetry** — `E_copy` and `E_shuffle` differ between arms, so every ratio
   metric is normalized by a different quantity (§11.3).
4. **Realized-experience asymmetry** — the disc collides and slides where the point does not,
   so the two arms see different pose distributions even under identical commands (§12).
5. **Initial-state restriction** — jointly valid starts exclude the near-surface band that
   historical v0.1 could occupy (§9.2), which plausibly reduces near-surface and border
   exposure for both arms relative to historical v0.1.
6. **Validation distribution change for Arm A** — random-walk-natural rather than
   action-balanced (§6.1, A4), so v0.1's action-balanced regime estimator is not reproduced.
7. **Trivial-transition floor** — `V0_1_CLOSING.md` §5.2 records that random-walk transitions
   are often perceptually near-trivial and drive `E_copy` toward its floor. This regime is
   inherited deliberately (continuity with v0.1) and is a known limitation of the instrument,
   not a defect.
8. **Optimizer dynamics** — no learning-rate schedule, no regularization beyond weight decay,
   AdamW at `1e-3`; early-window behaviour is compatible with ordinary optimization dynamics.
9. **Single regime** — results are conditioned on the unbiased random-walk policy and hold
   only for it.

### 16.4 Failure handling

- **Integrity check fails** → `status = invalid` with the exact failed check; no scientific
  reading.
- **Determinism / pairing assert fails** → implementation defect; diagnose and correct; never
  reinterpret as a result.
- **A run ends without the stopping rule firing** → `right_censored = true`, not a failure.
- **Seeds are never discarded because of their result.** A technically invalid run is reported
  with its reason and may be repeated only with the **same** seed after a documented,
  outcome-independent correction.
- **No tuning loop.** After freeze, validation results may not change architecture, loss,
  optimizer, learning rate, batch size, seed list, stream count, layout split, stopping rule,
  ceiling, inputs, or targets. Any such change creates a new, explicitly versioned experiment.

---

## 17. Explicit non-claims

This experiment cannot establish, and no artifact produced under it may state, that:

- two eyes are better than one, or that binocular separation, disparity, parallax, or panorama
  caused any observed difference;
- v0.2 is universally superior to v0.1, or vice versa;
- either system "learned 95% faster", or any other claim derived from the budget reduction;
- the agent learned **how to move**, or that any action policy was optimized;
- an observed timing difference is a *sample-efficiency* result, unless the §10.5 common
  coordinate was fixed before execution and its conditions were met;
- results generalize to any movement policy other than the unbiased random walk;
- results generalize to a moving world — the world here is **static**;
- discovery performance generalizes to the sealed held-out layouts;
- a Phase 2 self-gate or a Phase 3 screen has passed. Engineering milestones are not
  scientific Phases (`V0_2_STAGE_B_CONTRACT.md` §0.1).

---

## 18. Human decisions required before freeze

None of the following is set by this draft. None may be chosen after inspecting a result, and
none may be presented as previously authorized.

| # | Decision | Why it is open |
|---|---|---|
| **A** | **Layout bank and split.** Reuse the existing 12-layout v0.2 bank (8 discovery / 4 sealed held-out) with its 6/2 discovery split, or generate a new, larger bank under a new hashed layout manifest | The existing bank was sized for a stored 3,200-transition corpus. Online generation makes layouts cheap, and §18-B interacts with this choice. Generating a new bank creates a new manifest — a scientific and provenance decision, not an implementation detail |
| **B** | **Number of training layouts, so that it divides 256 evenly.** `256 / 6 = 42.67` under the current split, producing a 43/42 stream imbalance across layouts | Uneven layout representation is an uncontrolled imbalance in the training distribution. Resolving it requires either a new bank (A), a different stream count, or an explicit decision to accept and report the imbalance |
| **C** | **Validation set size and shape** — proposed 32 streams × 100 transitions = 3,200 per arm | Trades selection-noise against per-checkpoint cost. No committed authority fixes it |
| **D** | **Model seeds per arm** — proposed `[0, 1, 2]` (Stage B parity); v0.1 used 5 | Replication strength versus compute |
| **E** | **Stopping-rule constants** `S_min`, `W` (optimizer steps), and `δ_rel` | No cadence-independent rule exists in active authority; the inherited `is_plateaued` constants (`MIN_VALIDATION_EVALS = 20`, `PLATEAU_WINDOW = 10`, `PLATEAU_REL_IMPROVEMENT = 0.01`) are **evaluation-counted** and cannot be transferred without redefinition |
| **F** | **Adequacy thresholds** — the minimum `PSS` and `ADI` defining within-version competence, and whether a package-neutral common threshold may be fixed at all | v0.1's `PSS_GLOBAL_MIN = 0.10` and `ADI_MIN = 0.05` are **v0.1 confirmatory gate values** that the Stage B contract §1 forbids importing as v0.2 thresholds. Whether they may be reused *prospectively* as descriptive adequacy floors is a human decision, and it directly determines whether §10.5's cross-version coordinate exists |
| **G** | **Whether a third arm (Stage B duplicated-channel control) is required** for interpretation | This draft excludes it (§6.3). Adding it must happen before freeze or not at all |
| **H** | **Whether stream resets are permitted**, and if so with what policy | The candidate has none; adding resets changes distinct-transition accounting (§8.4) |
| **I** | **Fixed-exposure checkpoint list** — proposed 100 / 250 / 500 / 700 / 1,000 optimizer steps | Registered before execution so fixed-exposure comparisons are not chosen post hoc |
| **J** | **Where large artifacts live** (checkpoints, per-transition logs, cached latents) and which immutable identifiers are committed under §14 | Interacts with the repository's artifact-size policy |
| **K** | **Whether the archived historical v0.1 Drive directory recovery is scheduled** as a separate provenance-repair task | Independent of this experiment; listed so it is not forgotten |
| **L** | **Whether each (arm, model seed) run regenerates its online stream, or whether one deterministic stream per arm is generated once and reused across model seeds** | Because the policy is exogenous, the stream is a function of the policy seeds alone and is bit-identical across model seeds. Regenerating it per run keeps **every** formal run genuinely online but costs ~3× the world-simulation and encoder time. Reusing one generated stream is the *same experience*, but for the second and third seeds it is operationally a **pre-generated corpus**, which the §7.1 vocabulary would then have to state plainly. This draft **recommends regeneration per run**; the alternative is costed in the implementation plan and would require the online-vocabulary wording to change before freeze |

---

## 19. Boundary against later phases

This experiment **does not** introduce, and no artifact under it may introduce:

- curiosity, novelty seeking, obstacle avoidance, motivated behaviour, reward, need,
  mortality, planning, MPC, or any **learned action policy**;
- closed-loop action selection of any kind;
- momentum correlation or any other change to the frozen random-walk distribution;
- temporal history, recurrence, memory, or optical flow in the predictor;
- **independently moving objects, other agents, or environmental dynamics** — the world stays
  **static**;
- a second agent, lexical tiers, or any Phase 3 screen or confirmation.

Later movement policies and autonomous world dynamics remain **separately authorized, later
protocols**. Autonomous world dynamics in particular remain the Phase 3 novelty of
[`V0_2_SCOPE.md`](V0_2_SCOPE.md) and require the frozen `WORLD_DYNAMICS_MANIFEST` before any
first dynamic observation. Nothing in this draft advances that boundary.

---

## 20. Change discipline

This document is a **draft**. It acquires no force until a human review resolves §18 and a
subsequent, explicitly authorized task freezes it together with an experiment manifest, in one
commit, **before** the first training or validation metric exists. After such a freeze, any
change to the arms, data, layouts, split, model, loss, optimizer, seeds, stream design,
exposure ceiling, validation schedule, stopping rule, or metric creates a new, explicitly
versioned experiment; the frozen version remains reproducible and is never overwritten.

*This draft fixes the structure of a prospective bridge measurement and leaves every open
numeric choice to human decision. It claims nothing about either system.*
