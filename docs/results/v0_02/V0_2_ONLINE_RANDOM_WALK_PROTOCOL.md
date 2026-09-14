# V0.2 — Online random-walk bridge experiment: **registered protocol**

## 1. Status and date

**Status:** **REGISTERED / FROZEN.** Frozen on **2026-08-01**, before any training or
validation metric for this experiment existed.

**Experiment id:** `online_random_walk_bridge_v1`

**Protocol version:** `swm-orw-1.0`

**History.** This document was promoted from
`docs/V0_2_ONLINE_RANDOM_WALK_PROTOCOL_DRAFT.md` (commit `21492e0`) by `git mv`, so the draft
history is preserved. The twelve open decisions the draft carried under
*Human decisions required before freeze* were resolved by the human researcher and are
recorded as binding in §18. There is no competing active definition: the draft path no longer
exists.

**What is frozen.** The arms, the layout bank and roles, the stream design, the exposure
allocation and accounting, the validation bank and schedule, the selection rule, the metric and
claim boundaries, the visualization requirements, the logging boundary, and the artifact
retention requirements. After this freeze none of these may change during implementation. If
implementation exposes a material conflict, work stops and the conflict is reported; a
scientific change requires a newly versioned protocol.

**What has *not* happened.** No formal run has been executed. No Google Colab notebook has
been opened, modified, generated, or executed. No sealed confirmatory payload has been
inspected. Formal execution requires a separate authorization.

**Companion documents.**

| Document | Role |
|---|---|
| [`V0_2_ONLINE_RANDOM_WALK_IMPLEMENTATION_PLAN.md`](V0_2_ONLINE_RANDOM_WALK_IMPLEMENTATION_PLAN.md) | Implementation and smoke-test plan for this protocol |
| [`CLAUDE_CODE_V0_2_ONLINE_RANDOM_WALK_DESIGN_PROMPT.md`](CLAUDE_CODE_V0_2_ONLINE_RANDOM_WALK_DESIGN_PROMPT.md) | Authorization for the design task that produced the draft |
| [`CLAUDE_CODE_V0_2_ONLINE_RANDOM_WALK_FREEZE_PROMPT.md`](CLAUDE_CODE_V0_2_ONLINE_RANDOM_WALK_FREEZE_PROMPT.md) | Authorization for the freeze and implementation task |
| `../v0_2/experiments/online_random_walk_bridge_v1/online_protocol_registry.json` | Integrity record: the SHA-256 of **this file**, held outside it so there is no circular self-hash |

---

## 2. Provenance

### 2.1 Authoritative sources

| Item | Reference |
|---|---|
| v0.2 boundary and roadmap | [`V0_2_SCOPE.md`](V0_2_SCOPE.md) |
| Early-window record and budget decision | [`V0_2_ADAPTATION_EFFICIENCY_NOTE.md`](V0_2_ADAPTATION_EFFICIENCY_NOTE.md) |
| Stage B governing contract | [`V0_2_STAGE_B_CONTRACT.md`](V0_2_STAGE_B_CONTRACT.md) |
| Stage B v2 protocol (frozen pre-run) | [`V0_2_STAGE_B_V2_PROTOCOL.md`](V0_2_STAGE_B_V2_PROTOCOL.md) |
| Binocular morphology contract | [`V0_2_BINOCULAR_CONTRACT.md`](V0_2_BINOCULAR_CONTRACT.md) |
| v0.1 closing report | [`V0_1_CLOSING.md`](../../V0_1_CLOSING.md) |
| Stage B v1 / v2 artifacts | `../v0_2/experiments/stage_b_first_look_v1/`, `../v0_2/experiments/stage_b_first_look_v2/` |
| v0.1 executable predictor stack | `../experiment/seed_world/` (`predictor`, `predictor_config`, `predictor_data`, `train_predictor`, `instinct`, `world`, `perception`, `confirmatory`) |
| v0.1 committed manifests | `../experiment/manifests/layout_manifest.json`, `../experiment/manifests/evaluation_transition_manifest.json` |
| v0.2 executable stack | `../v0_2/seed_world/`, `../v0_2/tools/` |

The historical `README.md` (repository root) and `PREREGISTRATION.md` (`docs/`) were read **for
provenance only**. They are frozen historical documents, contain formulations superseded by
later work, are **not** current scientific authority, and are unchanged by this protocol.

### 2.2 Live v0.1 finding carried forward

The live v0.1 geometric-continuity finding concerns **absolute predictive difficulty**:

> `interior < near-surface < border/occlusion`

together with the central v0.1 dissociation ([`V0_1_CLOSING.md`](../../V0_1_CLOSING.md) §3): PSS
measures *action-information utility*, not absolute difficulty, and the two axes come apart.
The obsolete lexical-consensus tier-transfer hypothesis is **not** the live v0.1 claim and is
not reintroduced anywhere in this protocol.

### 2.3 Held-out firewall

No sealed confirmatory payload was opened during design, freeze, or implementation, and none
may be opened during execution under this protocol. Confirmatory layout identifiers, roles,
generation seeds, and geometry hashes may be registered and read **solely to enforce
exclusion**. There is no test score in this experiment.

---

## 3. Scientific question

> Under a common prospective online random-walk regime, how do the v0.1-derived and current
> v0.2 systems differ in **adaptation dynamics**, **absolute predictive difficulty**,
> **action-information use**, **generalization**, and the **spatial organization of
> prediction error**?

Five reporting axes, kept separate: adaptation dynamics; absolute predictive difficulty;
action-information use; generalization; spatial organization of error.

The decided programme ordering is unchanged: online random walk first, for continuity with
v0.1; a prospective comparison of the two packages under that regime; other movement policies
only in later, separately authorized protocols.

---

## 4. Observations motivating this phase

From the committed Stage B v2 artifacts
(`v0_2/experiments/stage_b_first_look_v2/stage_b_v2_metrics.json`). All six registered runs
completed the 20,000-step budget and selected their best observed validation checkpoint
between **steps 500 and 700**:

| Condition | Seed 0 | Seed 1 | Seed 2 |
|---|---:|---:|---:|
| primary binocular | 600 | 700 | 700 |
| duplicated-channel control | 600 | 600 | 500 |

Stated without inflation:

- This motivated reducing the maximum default budget for the next movement phase from
  **20,000** to **1,000** optimizer steps — a **95% reduction in the prospective maximum
  budget**, and **not** evidence that the agent "learned 95% faster."
- It does **not** establish binocular superiority.
- It does **not** establish that binocular separation, disparity, parallax, or perceptual
  diversity caused the early window. The **duplicated-channel control also reached an early
  validation minimum** — earlier in 2 of 3 paired seeds, equal in 1 of 3, never later within
  the observed grid.
- The observation came from **fixed replay-based** Stage B data over a small finite corpus
  (2,400 distinct training transitions per arm) traversed many times. It may **not** transfer
  unchanged to online-generated experience.
- Any v0.1/v0.2 comparison remains a **package-level** comparison. This design isolates no
  component (§6.4).

The wider working hypothesis — *perceptual systems that organize action-relevant structure
more effectively may reduce the experience required for adaptation* — remains **motivation**.
This bridge experiment does not test it as a confirmed result, because no common cross-version
competence coordinate is authorized (§10.5).

---

## 5. Historical v0.1 artifact gap

### 5.1 Recovered from committed artifacts

| Quantity | Value | Source |
|---|---:|---|
| v0.1 layouts | 40 (28 train / 6 validation / 6 test) | `experiment/seed_world/confirmatory.py`, `experiment/manifests/layout_manifest.json` |
| v0.1 distinct training transitions | **280,000** (`N_PER_LAYOUT = 10,000 × 28`) | settled by the prior repository-grounded task |
| v0.1 batch size | 256 | `predictor_config.BATCH_SIZE` |
| v0.1 maximum optimizer-step budget | 100,000 | `predictor_config.MAX_OPTIMIZER_STEPS` |
| v0.1 validation cadence | every 1,000 optimizer steps | `predictor_config.VALIDATION_INTERVAL_STEPS` |
| v0.1 model seeds | 5 (`0–4`) | `predictor_config.TRAINING_SEEDS` |
| v0.1 validation / test evaluation transitions | 5,400 each (900 × 6 layouts) | `experiment/manifests/evaluation_transition_manifest.json` |
| v0.1 training experience source | pre-generated random-walk rollouts | `predictor_data.generate_train_replay` |
| Stage B v2 distinct training transitions | 2,400 per arm (6 layouts × 400) | v2 metrics + split manifest |
| Stage B v2 validation transitions | 800 per arm (2 layouts × 400) | v2 metrics `cells[].n_transitions` |
| Stage B v2 batch size | 256 | `v0_2/seed_world/stage_b_config.py` |
| Stage B v2 maximum budget | 20,000 steps | `v0_2/seed_world/stage_b_v2.py` |
| Stage B v2 validation grid | 39 evaluations, 38 eligible | `stage_b_v2.validation_schedule()` |
| Stage B v2 model seeds | 3 per arm | `stage_b_config.STAGE_B_SEEDS` |
| Stage B v2 selected checkpoints | all between 500 and 700 | v2 metrics `runs[].selected_step` |

### 5.2 Not recoverable from committed v0.1 artifacts

- the **selected optimizer step** for each v0.1 seed;
- the **actual number of examples presented** before historical selection;
- the **effective number of passes** through the fixed historical corpus;
- the **complete committed per-seed validation-selection record**.

Reason: `experiment/logs/` is git-ignored (`.gitignore`), and no authoritative v0.1
`validation_results.json`, `predictor_experiment_manifest.json`, or
`predictor_checkpoints.json` was committed. The Colab notebook retains some per-seed
validation PSS values in stored outputs but does not preserve the missing selected-step
record.

**These values are not estimated, interpolated, reverse-engineered, or inferred anywhere in
this protocol or in any artifact produced under it.**

### 5.3 Consequence, stated precisely

> The missing v0.1 selection artifacts prevent a retrospective calculation of the adaptation
> timing of the historical v0.1 run.

They do **not** block prospective measurement. Both arms are trained afresh under this
protocol, with their full validation curves, exposure counts, selected checkpoints, and
completion or invalidation reasons recorded from the beginning (§13, §14).

Recovery of the archived historical v0.1 Drive directory is a **separate provenance-repair
opportunity** (§18-K); it is not a prerequisite and is not part of this work. Rerunning the
historical 100,000-step v0.1 experiment is **not** proposed: the v0.1-derived arm here is
itself a prospective run under this online protocol and the common 1,000-step allocation.

---

## 6. Comparison arms

Exactly two arms. No monocularized v0.2 arm. No duplicated-channel Stage B arm.

### 6.1 Arm A — v0.1-derived online arm

Preserves the authoritative **executable** v0.1 package:

| Element | Preserved value | Source |
|---|---|---|
| Morphology | **point agent**, no body radius | `experiment/seed_world/world.py:Agent` |
| Perception | one forward sensor, FOV 100°, 64 rays, bin-center, first-surface metric distance | `world.Sensor` / `world.DEFAULT_SENSOR` |
| Rasterization | `HorizonRenderer`, `render_range` = world diagonal | `experiment/seed_world/perception.py`; bit-exact port `v0_2/seed_world/render.py` |
| Encoder | frozen DINOv2-small, CLS, 384-d, `param_sha256`-verified | `v0_2/seed_world/encoder.py` |
| Latent target | single 384-d next latent | `predictor_data.EncodedTransitions` |
| Action representation | continuous `(turn_rad, forward)`, normalized to `[-1,1]` on the frozen support | `predictor.normalize_action` |
| Collision / movement | `turned` then point slide with contact epsilon `1e-6`, tangent projection, ≤ 8 slide iterations | `world.slide_move` |
| Predictor | `ResidualActionForwardModel`, `ẑ = z + Δ`; action encoder `Linear(2,32)→GELU→Linear(32,32)→GELU`; trunk `Linear(416,512)→GELU→LN→Linear(512,512)→GELU→LN→Linear(512,384)` | `predictor.py` |
| Training objective | `cosine + 0.10 · MSE` | `predictor.predictor_loss`, `predictor_config.LOSS_MSE_WEIGHT = 0.10` |
| Selection / reporting error family | **cosine only** | `train_predictor._val_cosine_error` |
| Baselines | copy-last `E_copy`; action-shuffle `E_shuffle`; no-action (neutral `(0,0)`) | `predictor.copy_last_error`, `predictor.shuffle_actions`, `predictor.neutral_normalized_action` |
| Action-information index | `ADI = 1 − E_model / E_shuffle` (the **executed** v0.1 definition) | `predictor.adi` |
| Skill index | `PSS = 1 − E_model / E_copy` | `predictor.pss` |
| Optimizer | AdamW, lr `1e-3`, weight decay `1e-4`, grad-clip `1.0`, no schedule | `train_predictor.train_one_seed` |
| Parameter count | **676,352** — asserted at construction, not assumed | derived from the topology above |

**Loss audit (required before freeze; performed).**
`experiment/seed_world/predictor.py:105-107` defines
`predictor_loss(pred, target) = cosine_distance(pred, target).mean() + cfg.LOSS_MSE_WEIGHT * latent_mse(pred, target).mean()`
with `predictor_config.LOSS_MSE_WEIGHT = 0.10` (line 40);
`experiment/seed_world/train_predictor.py:55-61` defines `_val_cosine_error` using
`cosine_distance` **only**, and `train_one_seed` feeds that cosine history to
`select_checkpoint`. The committed executable authority therefore **confirms** training on
`cosine + 0.10·MSE` with cosine-only selection. **No contradiction was found**, and the loss is
stated here in the open rather than concealed as an online-adapter detail.

**Authorized changes for Arm A, and only these:**

1. the **online experience-supply mechanism** of §7–§8 replaces `generate_train_replay`;
2. **exposure logging** (§13);
3. the **registered validation bank and schedule** of §10;
4. **artifact retention** (§14);
5. **deterministic visualization** (§15).

**Unavoidable deviations from authentic historical v0.1, named explicitly.** Arm A is
**"v0.1-derived"** everywhere — never "v0.1", never "a rerun of v0.1".

| # | Deviation | Why unavoidable | Consequence |
|---|---|---|---|
| A1 | Experience is online-generated, not a pre-generated 280,000-transition corpus | This is the intervention the experiment exists to make | Exposure accounting differs by construction (§8) |
| A2 | Layout bank is the new common 48-layout bank (§9), not v0.1's 40-layout bank (`LAYOUT_SEED_BASE = 20260714`) | Matched layouts across arms require **one** bank | Arm A does not see historical v0.1 layout instances. The **object-placement scheme is numerically identical** between `confirmatory.py` and `v0_2/seed_world/layouts.py` (20×20 world, 3 objects, centre band `[6,14]²`, min separation 4.0, square side `[2,3]`, triangle circumradius `[1.2,1.8]`, wall clearance 1.0), so the layout *family* is preserved; the *instances* are not |
| A3 | Starting poses are drawn from the **jointly valid** (disc-valid) set, not v0.1's point-valid set with a 0.5 wall inset | Required by the matched-start rule (§12.1) | Arm A's initial-state distribution is restricted relative to historical v0.1; the restriction is recorded per layout |
| A4 | Validation uses the registered online-derived validation bank (§10.1), not v0.1's committed action-balanced `evaluation_transition_manifest.json` | A common validation design is required, and v0.1's evaluation manifest exists only for v0.1's own layout bank | Arm A's validation distribution is **random-walk-natural**, not action-balanced. v0.1's action-balanced regime estimator is **not** reproduced; per-regime results are natural-frequency estimates and are labelled as such |
| A5 | No plateau or early-stopping rule; every valid run completes exactly 1,000 updates | §8.1, §10.3 | The inherited evaluation-counting `is_plateaued` is **not used at all** in this experiment |
| A6 | Exposure allocation is 1,000 optimizer steps, not 100,000 | The registered allocation for this phase | Selection-boundary censoring is possible and is an interpretable outcome (§10.4) |
| A7 | Five paired replicates, ids `[0,1,2,3,4]` | §18-D | Matches historical v0.1's replicate count; Stage B used three |

### 6.2 Arm B — current v0.2 primary binocular arm

The current authoritative v0.2 primary binocular package, unchanged:

| Element | Preserved value | Source |
|---|---|---|
| Morphology | **disc body**, `D = 1.0`, radius `r = 0.5D` | `v0_2/seed_world/morphology.py` |
| Eye geometry | two eyes on the anterior arc, `interocular_ratio = 0.5` (`b = 0.5D`, `s = 0.25D`, `f = √(r²−s²) = (√3/4)D`), radial axes at `±30°`, 120° FOV/eye, 77 rays/eye, 180° union panorama, 60° binocular overlap | `morphology.MorphologyConfig` |
| Perception pipeline | synchronized ordered `(left, right)` casts → `HorizonRenderer` → frozen DINOv2-small per eye | `binocular.py`, `render.py`, `encoder.py`, `pipeline.py` |
| Latent targets | ordered `(z_L, z_R)`, each 384-d; concatenated 768 | `pipeline.BinocularLatent` |
| Action representation | identical to Arm A | `stage_b_model.normalize_action` |
| Collision / movement | swept-disc collision with tangential sliding, `CONTACT_EPS = 1e-6` distinct from the radius | `collision.swept_disc_move` |
| Predictor | `BinocularResidualActionForwardModel`, input `[z_L; z_R; a]`, residual `ẑ = z + Δ`, **1,069,952 parameters** | `stage_b_model.py` |
| Training objective | equal-eye mean of `cosine + 0.10 · MSE` | `stage_b_config.loss_definition` |
| Selection / reporting error family | equal-eye mean validation **cosine** only | `stage_b_run._validation_cosine` |
| Baselines and indices | `E_copy`, `E_shuffle`, `PSS`, `ADI` — same formulas, equal-eye averaged | `stage_b_model` |
| Optimizer | identical to Arm A | `stage_b_config` |

Arm B receives the **same class** of authorized changes as Arm A and nothing else.

### 6.3 Arms explicitly excluded

- **No monocularized v0.2 arm.** The reserved monocular morphology control
  ([`V0_2_BINOCULAR_CONTRACT.md`](V0_2_BINOCULAR_CONTRACT.md) §9) remains future work.
- **No duplicated-channel Stage B arm** (§18-G, resolved: excluded).
- No co-located divergent control, alternative separations, convergent eyes, misaligned pairs,
  or ablations.

### 6.4 Inferential boundary

The arms differ simultaneously in body (point vs disc), aperture (100° vs 180° union), channel
count (1 vs 2), latent dimensionality (384 vs 768), target space, collision semantics,
parameter count (676,352 vs 1,069,952), realized trajectories, and prediction difficulty. This
is a **package-level** comparison and **isolates no single mechanism**. No result may be
attributed to binocularity, separation, parallax, panorama, capacity, or morphology alone.

---

## 7. Online-generated movement — operational definition

### 7.1 Distinctions kept separate

| Term | Definition | Status |
|---|---|---|
| **Pre-generated movement-conditioned transitions** | Poses/actions produced once before training and stored | **Not used for training** |
| **Fixed replay corpus** | A stored finite transition set sampled repeatedly during training | **Not used for training.** The frozen validation bank (§10.1) is a fixed, *evaluation-only* set and is never a training corpus |
| **Online random-walk trajectory generation** | Attempted actions drawn **during** trajectory production, interleaved with training | **Used** |
| **Fresh transition generation** | Every training transition is produced newly during the run and its identity has not appeared earlier in that run | **Used** |
| **Training directly from fresh transitions** | Each optimizer update consumes only newly generated transitions | **Used** |
| **Training through a replay buffer** | Fresh transitions stored and re-sampled | **Not used. Prohibited.** |
| **Closed temporal trajectory generation** | Each stream advances sequentially, its environment and policy state persisting across updates | **Used** |
| **Learned closed-loop action selection** | Predictor outputs influence the action taken | **Not used. Prohibited.** |
| **Independent world or object motion** | Objects move without agent action | **Not used. Prohibited.** |

### 7.2 What "online" means and does not mean

- Actions come from a **frozen, auditable random-walk policy**.
- The policy is **not optimized** and has no learnable parameter.
- The predictor **learns from** the transitions the policy produces.
- The predictor's outputs **do not select or modify** the actions.
- The **environment is static** — no independently moving objects, no other agents, no
  environmental dynamics.
- Only the agent's **attempted and realized motion** changes its observations.

**The agent does not learn how to move.** No artifact produced under this protocol may say or
imply that it does.

A transition is not "fresh" merely because it was recomputed. Freshness means its identity has
not appeared earlier in the same run (§8.5).

### 7.3 Policy audit — the authoritative v0.1 random walk

Audited from committed code. `experiment/seed_world/instinct.py:random_walk_action(rng)` and
its verbatim v0.2 port `v0_2/seed_world/policy.py:random_walk_action(rng)`:

```python
max_turn_rad = math.radians(MAX_TURN_DEG)                  # 20.0 deg
turn_rad = float(rng.uniform(-max_turn_rad, max_turn_rad))
forward  = float(rng.uniform(MIN_FORWARD, MAX_FORWARD))    # [0.2, 0.6]
return turn_rad, forward
```

1. **Exact reconstruction is possible.** The full distribution is committed in executable form.
   No prospective reconstruction is needed and none is invented.
2. **There is no momentum correlation.** Turn and forward are **independent uniforms**,
   redrawn each step. The momentum-correlated option mentioned in
   [`V0_2_SCOPE.md`](V0_2_SCOPE.md) is an evidence-deferred option for a later phase and is
   **not** introduced here.
3. **There are no action probabilities to recover** beyond the two uniform supports; v0.1's
   `ACTION_BINS` are an *evaluation-side* stratification, not a generative policy parameter.
4. **The only internal policy state is the RNG state.** Draw order (turn, then forward) is
   fixed and defines the stream.
5. **The command generator is exogenous.** It consumes only `rng` and reads no realized pose,
   collision, sliding, percept, world state, or morphology. This is structural: `instinct.py`
   and `policy.py` import neither world/geometry nor any perception module, and
   `instinct._validate()` asserts the locality declaration at import. A registered test
   enforces that the generator's signature and module dependency graph stay free of world,
   percept, and pose.

**Consequence:** the exogenous command stream **remains identical across the two bodies**.

### 7.4 Rotation is never blocked — audited property

In both `experiment/seed_world/world.py:Agent.turned` and
`v0_2/seed_world/pose.py:BodyPose.turned`, rotation is a pure, world-unaware
`replace(self, heading=self.heading + delta)`. Only *translation* is clipped by collision.
Therefore, under an identical attempted-command stream and an identical initial heading:

- **realized rotation ≡ attempted rotation**, exactly, in both arms;
- **heading sequences remain identical across arms** for the whole run;
- the **attempted translation vector** `(cos θ, sin θ) · forward` is therefore also identical
  across arms;
- divergence appears **only in realized position**, and through position in observations.

This is a property of the current executable code, asserted by a registered test (§16.3), not
an assumption. If a future body makes rotation collidable, this property fails and the protocol
must be re-versioned.

---

## 8. Exposure design

### 8.1 The training allocation

**Every valid formal run completes exactly `1,000` optimizer updates.**

- 1,000 steps is a **fixed prospective resource allocation**, motivated by Stage B v2 (§4).
- It is **not** a success criterion, **not** a performance threshold, and **not** a target the
  optimizer must reach.
- There is **no scientific early stopping**, **no plateau-based stopping**, and **no
  success-based stopping**.
- The allocation is **not extended after inspecting results**. Any extension requires a
  separately versioned protocol frozen before rerunning.
- A run that fails because of a software error, an invalid pose, a corrupted stream, a
  non-finite value, or a broken invariant is **invalid**. It is not silently resumed, reset,
  repaired, or counted as an early-stopped run (§16.4).

### 8.2 The registered arithmetic, verified

Inputs verified against committed artifacts: batch size 256 (`predictor_config.BATCH_SIZE`,
`stage_b_config.BATCH_SIZE`); the 1,000-step allocation
([`V0_2_ADAPTATION_EFFICIENCY_NOTE.md`](V0_2_ADAPTATION_EFFICIENCY_NOTE.md) §4); v0.1's
280,000 distinct training transitions (§5.1).

| Quantity | Value |
|---|---:|
| Generated training transitions per valid formal run | **256,000** (`256 × 1,000`) |
| Historical v0.1 distinct training transitions | 280,000 |
| Absolute difference | **24,000 fewer** |
| This experiment as a fraction of v0.1 | **91.43%** (`256,000 / 280,000 = 0.914285…`) |
| Relative shortfall | **8.57%** |

**The two quantities are similar in magnitude but are not identical, and are never described
as identical.**

On the other accounting axis: v0.1's budget-implied maximum is `100,000 × 256 = 25,600,000`
examples presented over 280,000 distinct transitions (≈ 91.4 repeated passes). This experiment
presents **256,000 examples over 256,000 distinct transitions — exactly one pass, zero reuse**:
roughly 100× fewer examples presented over roughly the same distinct experience. Both
accountings are reported; neither settles a sample-efficiency question, and §10.5 forbids
treating either as one.

### 8.3 The registered training-stream design

| Property | Value |
|---|---|
| Persistent training streams | **256** |
| Training layouts | **32** |
| Streams per training layout | **exactly 8** (`32 × 8 = 256`, perfectly balanced) |
| Transitions drawn per stream per optimizer update | 1 (the next sequential transition) |
| Batch size | 256 (one transition per stream) |
| Replay buffer | **none** |
| Sampling from past transitions | **none** |
| Scheduled resets | **none** |
| Optimizer updates | exactly 1,000 |
| Generated training transitions | 256,000 |
| Distinct transition identities | 256,000 |
| Examples presented | 256,000 |
| Presentations per generated transition | exactly 1 |
| Per-stream state retained across updates | world, layout, pose, heading, RNG, policy state, timestep, cumulative counters, cached latent |
| Stream identities, policy seeds, starting poses | **paired across arms** within a replicate |

**Batch composition is deterministic and trivial:** the batch *is* the 256 streams in stream
order. There is no `torch.randint` sampling and therefore no batch-order seed — a named
departure from Stage B's `randint`-with-replacement batching, and a direct consequence of the
zero-replay design.

### 8.4 Latent caching

Within a stream, `z_{t+1}` at update *k* is exactly `z_t` at update *k+1*: same world, same
pose, same morphology, same deterministic frozen pipeline. Caching one latent per stream is
therefore **exact, not an approximation**, and halves encoder work. A registered test compares
cached against uncached encoding for exact equality (§16.3).

### 8.5 Transition identity

Two identities are recorded for every transition:

- **paired-command identity** — a hash over `(protocol_version, replicate, layout_id,
  stream_id, stream_timestep, attempted_turn, attempted_forward)`. **Shared across arms**: both
  arms produce the same value, which is what makes the pairing machine-checkable.
- **arm-specific realized identity** — a hash over the paired-command identity plus
  `(arm, pose_t, pose_t1)`. **Differs across arms** wherever realized trajectories diverge.

Freshness is defined on **both**: neither identity may repeat within a run.

### 8.6 Registered exposure invariants

At optimizer step `s` of a formal run, the accounting object **asserts**:

```
examples_presented     == 256 * s
generated_transitions  == 256 * s
distinct_transitions   == 256 * s
replay_ratio           == 0
observed_reuse         == 0
```

A silent replay path therefore fails loudly rather than passing unnoticed.

### 8.7 Mandatory exposure reporting

For every arm, replicate, and run: optimizer steps; batch size; examples presented; generated
transitions; distinct transition identities; number of active trajectory streams; trajectory
length and reset policy (`none`); replay-buffer size and sampling policy (`none`); expected and
observed reuse; layouts and layout roles; policy, model, layout, and stream seeds; validation
schedule; checkpoint-selection rule; run completion or invalidation reason;
selection-boundary-censoring status; movement-generation method; cumulative **attempted**
distance; cumulative **realized** distance; collision count; sliding count; and wall-clock
time.

---

## 9. Layout bank, roles, seeds, and pairing

### 9.1 The registered common bank — 48 layouts

A **new** common bank, registered under this protocol and independent of the Stage A
`discovery_small_v1` bank:

| Role | Count | Use |
|---|---:|---|
| `train` | **32** | supplies the 256 persistent training streams (8 per layout) |
| `validation` | **8** | supplies the frozen validation bank (§10.1); never used to fit weights |
| `confirmatory_test` | **8** | **sealed**; never exposed or evaluated in this task |
| **Total** | **48** | |

Both arms use **the same layout definitions in the same roles**, which is geometrically valid
because the object-placement scheme is numerically identical between
`experiment/seed_world/confirmatory.py` and `v0_2/seed_world/layouts.py` (§6.1, A2). The bank
is generated with its **own** seed base and its **own** identifier namespace
(`orw_layout_000 … orw_layout_047`), and a registered test asserts that **no geometry hash in
this bank collides with any layout of the committed `discovery_small_v1` manifest** — so the
four Stage A sealed layouts can never re-enter as training or validation material here.

### 9.2 Sealing of the eight confirmatory layouts

The eight `confirmatory_test` layouts are registered by **identifier, role, generation seed,
geometry SHA-256, and spawn validity only**. Their object inventories and canonical geometry
are **not** written into the registered manifest, not printed, not rendered, not encoded, and
not evaluated in this task. They remain deterministically regenerable from the committed
generation specification by a later, separately authorized task.

This is deliberately **stricter** than the Stage A layout manifest, which records full geometry
for held-out layouts. The stricter treatment is registered here so it cannot be relaxed
silently.

### 9.3 Starting poses

Starting centres and headings are sampled from the **intersection of poses valid for both
bodies**. Because the point body is valid wherever it is inside the world and outside every
object, and the disc body additionally requires
`min_surface_clearance(world, x, y) ≥ r + CONTACT_EPS` with `r = 0.5`, the intersection is
exactly the **disc-valid** set (`v0_2/seed_world/collision.is_valid_center`).

Sampling is deterministic from the registered seed derivation. Both arms of a replicate receive
**identical** starting centres and headings for the same stream id.

The **restriction of the initial-state distribution** is recorded per layout: the accepted
fraction of uniform proposals, and the fact that Arm A is thereby denied the band within
`0.5 + 1e-6` of any surface that historical v0.1 could occupy. Both arms are restricted
identically.

### 9.4 Stable seed derivation

Python's process-dependent `hash()` is **prohibited**. Seeds are derived by an explicit stable
namespaced rule:

```
seed(role, replicate, layout_id, stream_id, extra)
    = int( SHA256( "swm-orw-1.0|" + role + "|" + str(replicate) + "|"
                   + layout_id + "|" + str(stream_id) + "|" + extra )[:16], 16 )
```

interpreted as an unsigned 64-bit integer and passed to `numpy.random.default_rng`. Absent
components are serialised as the empty string. The rule and the **fully resolved seed mapping**
are committed with the experiment manifest.

| Role | Depends on | Independent of |
|---|---|---|
| `layout_bank` | protocol version only | replicate, arm |
| `initial_pose` | replicate, layout, stream | **arm** |
| `training_policy` | replicate, layout, stream | **arm** |
| `validation_policy` | layout, stream | **replicate**, **arm** |
| `model_init` | replicate | layout, stream |
| `action_shuffle` | arm, replicate, layout | stream |

### 9.5 Replicates

Five paired replicates, ids `[0, 1, 2, 3, 4]`. Each replicate has a distinct model seed, a
distinct training-policy seed namespace, and therefore a **distinct deterministic training
experience** — a different replicate does not merely regenerate the same command and trajectory
streams. A registered test asserts that replicate 0 and replicate 1 produce different attempted
command sequences for the same stream id.

Within one replicate, both arms share: layout roles, stream identities, starting centres and
headings, the attempted-action sequence, and the policy seed namespace.

The **model seed is the replicate id for both arms**. Initial weights are nonetheless **not
identical across arms** because the parameter shapes differ (384 vs 768 latent width); this is
named, not hidden.

The **validation bank is fixed across all five replicates** and across both arms' model seeds.

---

## 10. Validation, selection, and censoring

### 10.1 The frozen validation bank

| Property | Value |
|---|---:|
| Validation layouts | 8 |
| Persistent validation streams per layout | 4 |
| Sequential transitions per validation stream | 100 |
| **Validation transitions per arm** | **3,200** |

The bank is:

- generated from **validation-only layouts and validation-only policy seeds**, isolated from
  every training layout and training seed;
- generated **deterministically** from the registered seed derivation;
- built from **paired attempted-command streams across arms** (identical commands; realized
  trajectories may diverge, exactly as in training);
- generated **once** and then **frozen** for the whole experiment;
- **reused unchanged at every checkpoint**, so checkpoint selection can never be confounded by
  a change in validation samples between steps;
- **identical across model replicates within an arm**;
- **excluded from every training exposure total**;
- eligible for **latent caching**, because the encoder is frozen — validation latents are
  encoded once per arm and reused at every checkpoint.

The formal runner **must never** substitute fresh validation samples at later checkpoints; a
registered test asserts the reuse.

The bank's identity hash (over layout ids, stream ids, timesteps, and attempted commands) is
recorded in the experiment manifest before training.

### 10.2 The registered validation schedule

| Segment | Steps | Count | Eligible for selection |
|---|---|---:|---|
| Initialization diagnostic | `0` | 1 | **No** |
| Uniform grid | `25, 50, 75, …, 1000` (every 25) | **40** | **Yes** |
| **Total evaluations** | | **41** | **40 eligible** |

- **Step 0 is a diagnostic initialization measurement.** It records where each untrained model
  actually starts relative to copy-last — necessary because the residual head is *not*
  initialized near zero ([`V0_2_STAGE_B_CONTRACT.md`](V0_2_STAGE_B_CONTRACT.md) §14.4). It is
  **never eligible for checkpoint selection**.
- The inclusive **500–700 reference window contains exactly nine eligible checkpoints**:
  `500, 525, 550, 575, 600, 625, 650, 675, 700`.
- The grid is an **observation schedule**. It does not stop a run, does not shorten a run, and
  does not define any adequacy or competence rule. Every valid run is validated at all 41
  points and trains through step 1,000 regardless of what the curve does.

### 10.3 Checkpoint selection

Selection happens **after the complete 1,000-update run**, from the retained validation
history, using the **authoritative selection metric for that arm**:

- Arm A — validation cosine error on the single 384-d latent
  (`train_predictor._val_cosine_error` semantics);
- Arm B — equal-eye mean validation cosine error (`stage_b_run._validation_cosine` semantics).

The selected checkpoint is the eligible step with the lowest value. **On an exact numerical
tie, the earliest eligible checkpoint is selected** (`err < best − 1e-15`, v0.1
`select_checkpoint` semantics).

There is **no early-stopping rule of any kind** in this protocol, and no rule whose behaviour
depends on the validation cadence.

### 10.4 Selection-boundary censoring

A run is flagged **`selection_boundary_censored = true`** when its selected checkpoint is
**step 1,000** — the best observed checkpoint lies at the registered boundary, so the curve
could not be bracketed on its right within this allocation.

Boundary-censored runs are reported, plotted (§15.1), and included in every fixed-exposure
comparison. They are **never** excluded, the allocation is **never** raised in response, and
the flag is **never** converted into a cross-package time-to-competence claim.

### 10.5 No common competence coordinate — registered prohibition

**No common cross-version competence or adequacy threshold is authorized. None may be
invented.**

PSS, ADI, raw loss, cosine error, MSE, copy-baseline improvement, and every other normalized
value must **not** be treated as automatically commensurable across versions when targets,
dimensionality, denominators, losses, baselines, or experienced trajectories differ — which
here they all do.

**Permitted claims**

- within-package learning dynamics;
- within-package action-information utility;
- within-package improvement relative to its own baselines;
- package-level results at equal registered exposure;
- the selected checkpoint within each package;
- descriptive comparison of aligned curves;
- paired differences where the measured quantity is genuinely comparable (attempted commands,
  headings, starting poses, exposure counts, stream identities);
- differences in realized movement, collision, and sliding exposure.

**Prohibited claims**

- "v0.2 learned faster than v0.1";
- "v0.2 is 95% faster";
- "binocular vision caused faster adaptation";
- "both packages reached the same competence sooner or later";
- any ranking based on incomparable raw or normalized errors.

The wider adaptation-efficiency idea remains **motivation**, not a confirmed result of this
bridge.

---

## 11. Metrics and reporting

### 11.1 Two axes, kept separate

Following the central v0.1 finding, **absolute predictive difficulty** and **utility of action
information** are reported on separate axes and never collapsed into one ratio.

### 11.2 Required measurements, per arm × replicate × validation layout

| Quantity | Definition | Axis |
|---|---|---|
| `E_model` | mean cosine distance between predicted and actual next latent (equal-eye for Arm B) | difficulty |
| `MSE` | per-eye and mean latent MSE | difficulty (secondary) |
| `E_copy` | copy-last baseline: cosine distance from `z_t` to `z_{t+1}` | difficulty (baseline) |
| `E_shuffle` | `E_model` recomputed with deterministically permuted action rows | action information |
| `E_no_action` | `E_model` recomputed with the neutral normalized action `(0, 0)` | action information |
| `PSS` | `1 − E_model / E_copy` | action-conditioned skill |
| `ADI` | `1 − E_model / E_shuffle` — **the executed v0.1 definition**, normalized by `E_shuffle` | action information |
| `action_shuffle_ratio` | `E_shuffle / E_model` | action information |

**Definition audit (performed, binding).** `predictor.pss` is `1 − e_model/e_copy`;
`predictor.adi` is `1 − e_true_action/e_action_shuffle`. The alternative
`PSS_true − PSS_shuffle = (E_shuffle − E_model)/E_copy` is a **different quantity** and is not
what produced the v0.1 result. Both arms use the executed definitions unchanged; the two
definitions are never mixed and no new variant is created.

**Three families stay explicitly separate:** the model-facing **training loss**
(`cosine + 0.10·MSE`), the **selection metric** (cosine only), and the **reporting metrics**
(the table above).

### 11.3 Cross-version comparability rule

> `PSS` and `ADI` are numerically comparable across arms **at the metric-definition level
> only** — identical formulas, identical cosine error family. They are **not** a controlled
> scientific comparison: losses, prediction targets, target dimensionality, denominators,
> baselines, evaluation distributions, apertures, bodies, parameter counts, and realized
> trajectories all differ.

Every cross-arm table prints the **raw numerators and denominators** beside any ratio. A PSS or
ADI difference without its denominators is not interpreted. **No cross-version aggregate score
is created**, and incomparable losses are never placed on a shared y-axis.

### 11.4 Fixed-exposure reporting

Formal results are reported at:

`100, 250, 500, 600, 700, 1000` optimizer steps

equivalently `25,600 / 64,000 / 128,000 / 153,600 / 179,200 / 256,000` generated transitions
(and the same numbers of examples presented). These are **reporting checkpoints in addition
to** the full 25-step validation grid. Step 0 is initialization-only and is never an eligible
checkpoint.

### 11.5 Additional required reporting

- Selected checkpoint and its exposure coordinates, per arm and replicate.
- Paired differences **only** where the measured quantity is genuinely comparable.
- Generalization: per-validation-layout results and the spread across the eight validation
  layouts.
- Realized movement exposure: attempted vs realized distance, collision count, sliding count,
  and per-arm distributions.
- Spatial organization of prediction error: per-transition error aggregated by the v0.1
  geometric regimes (`interior`, `near_surface`, `border`), computed post hoc by the evaluator
  from god's-eye geometry, at **natural random-walk frequency** and explicitly **not** as
  v0.1's action-balanced estimator (§6.1, A4).

### 11.6 Aggregation discipline

Report each (arm, replicate, validation layout) unit; then each replicate with equal layout
weight; then the overall descriptive mean with equal weight across replicates and layouts; then
min, max, and range. Do **not** report transition-level p-values, treat transitions as
independent replicates, apply a confirmatory significance threshold, or issue a binary
"version X wins" verdict.

---

## 12. Matched movement and point-versus-disc divergence

### 12.1 The authorized matching rule

> **Match exogenous attempted motor commands, not realized trajectories.**

"Matched" means: matched layouts and layout roles; matched policy seeds; matched
trajectory-stream identities; matched exogenous attempted-action sequences; matched optimizer
step and exposure allocation; **identical starting centres and headings** drawn from the
intersection of poses valid for both bodies; paired replicate ids; a common frozen validation
bank; identical accounting definitions.

"Matched" does **not** mean: identical realized trajectories; identical observations; identical
collision exposure; identical sliding exposure; identical traveled distance; identical
perceptual dimensionality; identical losses or target spaces; identical internal prediction
difficulty.

### 12.2 The concrete cause of divergence

- Arm A uses a **point body** (`world.slide_move`, contact epsilon `1e-6`, no radius).
- Arm B uses a **disc** of radius `r = 0.5D` with **swept-disc collision and tangential
  sliding** (`collision.swept_disc_move`), stopping the centre at `r + CONTACT_EPS` from every
  surface.

Under an identical attempted action from an identical valid centre pose, the **disc can collide
and slide where the point passes freely**. After the first differential collision or movement
constraint the two bodies generally realize **different trajectories** — expected, and likely
typical rather than exceptional, because the disc's free space is the world eroded by 0.5 world
units at every surface.

This divergence is **not "fixed"** by giving Arm A the disc body, the disc collision geometry,
or v0.2 sensor placement. That would create a new morphology control and destroy the
v0.1-derived package.

### 12.3 Primary analysis uses the complete divergent trajectories

The **primary package-level comparison uses every generated transition**, divergence included.
It is **not** conditioned on collision-free transitions: such conditioning would select on a
consequence of morphology and, after divergence, would not restore trajectory equivalence in
any case.

### 12.4 Secondary diagnostic

A **secondary, clearly labelled diagnostic** may report, per stream, the paired prefix before
the first realized-position divergence, and the distribution of prefix lengths. It is never the
primary result and never replaces §12.3 in a summary.

### 12.5 What remains comparable after divergence

| Quantity | Status |
|---|---|
| Attempted command streams | **Identical by construction** — comparable exactly |
| Heading sequences | **Identical** under the audited implementations (§7.4) — comparable exactly |
| Starting centres and headings | **Identical** — comparable exactly |
| Optimizer steps, examples presented, generated/distinct transitions | **Identical accounting** — comparable exactly |
| Stream count, stream identities, layouts and roles | **Identical** — comparable exactly |
| Realized position, traveled distance, collision and sliding counts | **Divergent** — comparable as *measured outcomes of morphology*, never as matched conditions |
| Observations, `E_copy`, `E_model`, `E_shuffle`, MSE | **Package-internal** — interpreted within each arm; cross-arm only under §11.3 |
| `PSS`, `ADI` | Self-normalized within package; cross-arm only under §11.3, never as a competence coordinate (§10.5) |
| Per-regime error ordering (`interior < near_surface < border`) | **Comparable as an ordering**, being ordinal within each package |

---

## 13. Logging and reproducibility

### 13.1 Field classes

Three classes, structurally separated by file, following the Stage A `PayloadView` idiom.

**Model-facing** (the only fields a tensor entering the network may contain):
`z_t` (Arm A: 384-d; Arm B: ordered `z_L_t`, `z_R_t`), `action_t`, `z_{t+1}` (target).

**Training-control** (drives the run; never enters the network): run id, arm, replicate/model
seed, optimizer step, stream ids in the batch, validation checkpoint step, selected checkpoint
step, completion/invalidation reason, boundary-censoring indicator.

**Diagnostic sidecar (god's-eye; never available to the predictor or the command generator):**
pose and heading, layout id and role, stream id, stream timestep, paired-command transition id,
arm-specific transition id, attempted translation and rotation, realized translation and
rotation, collision indicator, sliding indicator, cumulative attempted and realized distance,
geometric regime label, occlusion/entity labels, per-transition prediction error, copy-baseline
error, action-shuffle and no-action results.

### 13.2 Minimum record

Per run: run id; arm; protocol path and SHA-256; git commit; experiment-manifest hash; encoder
hash and `param_sha256`; perception-pipeline manifest hash; morphology manifest hash (Arm B) or
sensor record (Arm A); model and configuration hashes; policy version and
`policy_manifest_hash`; model seed; policy seed; layout seed and role; deterministic settings;
environment record; wall-clock timings.

Per transition (diagnostic sidecar): every field of the sidecar class above, plus the optimizer
step at which it was presented and the running exposure counters.

Per checkpoint: validation checkpoint step; every validation metric; examples presented;
generated and distinct transition counts; the best-so-far record.

### 13.3 Determinism

Each stream owns its own `numpy.random.Generator` seeded by the §9.4 rule. Parameter
initialization uses `torch.manual_seed(replicate)` immediately before model construction, as in
v0.1 and Stage B. Torch threads are pinned as in Stage B. Determinism is claimed **within a
pinned software stack and device class only**, following
`pipeline.build_perception_pipeline_manifest`'s determinism note; cross-device bit-identity is
not claimed.

---

## 14. Mandatory selection-artifact retention

The lesson of the v0.1 artifact gap (§5) is a hard requirement.

> For every formal arm and every replicate, the artifacts that establish model selection are
> committed to the repository and never exist only inside git-ignored logs.

**Tracked in Git:** protocols; configurations; manifests; hashes; the resolved seed mapping;
complete validation curves at all 41 registered points; fixed-exposure metrics; selected
checkpoint records; completion or invalidation reasons; boundary-censoring status; checkpoint
identity and integrity SHA-256; compact tables; deterministic figures; result indexes; and
retrieval metadata for large external artifacts.

**Not required in Git:** large model checkpoints and raw per-transition sidecars, where that
conflicts with established artifact-size policy. Such artifacts are stored through the
repository's existing durable provenance mechanism, and their **immutable identifiers, sizes,
SHA-256 hashes, and retrieval metadata are committed**.

**No formal run is complete until its small authoritative model-selection record is durable,
tracked, and linked from the result index and the report.** This applies equally to Arm A and
Arm B.

Smoke-test selection records are marked `non_scientific_smoke` and **never** enter a formal
result index.

---

## 15. Mandatory visual observability

Every figure is generated **deterministically from the raw logged records**, requires no manual
editing, is saved with the run artifacts, and is referenced by the report.

### 15.1 Figure A — learning dynamics

Shows, for both arms: every replicate when formal results exist; aggregate tendency and
variability; the **step-0 initialization diagnostic**, marked as ineligible; all 40 registered
eligible checkpoints; the selected checkpoint of each run; the highlighted **500–700 reference
window** (nine grid points); the **step-1,000 boundary**; and **boundary-censored runs**, marked
distinctly.

Arm A's and Arm B's errors are **not commensurable** (different target spaces), so they are
**never** placed on a shared axis that implies equivalence. The figure uses **aligned panels
with explicit units**.

### 15.2 Figure B — spatial trajectory and error map

For each arm: world geometry; agent-centre trajectory; start and end markers; readable
heading/direction; prediction error encoded by colour; collision events; sliding events;
geometric regimes; occlusion transitions where available. **Identical spatial scales** across
paired panels; **error-colour scales shared only when the quantity is commensurable** — across
arms it is not, so each arm carries its own scale with the range printed.

Paired panels must make it visually obvious that **matched commands do not imply matched
realized paths**: the same stream id is drawn for both arms with the divergence point marked.

### 15.3 Figure C — compact temporal diagnostic

A stacked time-series over one diagnostic stream relating: attempted actions (turn, forward);
realized translation and rotation; collisions; sliding; a scalar measure of perceptual change;
and per-transition prediction error.

### 15.4 Leakage rule

Every figure uses **post-hoc god's-eye information only**. No figure pipeline may expose global
position, layout identity, regime labels, future observations, collision maps, or error maps
**to the model or to the command generator**. Figure code reads the diagnostic sidecar; the
training path never does.

### 15.5 The interpretation firewall

> Visualizations may reveal implementation failures and generate new hypotheses, but they may
> not retroactively change preregistered criteria or interpretation rules for the run that
> produced them.

If a visualization reveals a **software defect**: preserve the original run as diagnostic
evidence; document the defect; fix it under a **new version**; rerun under an explicitly
versioned authorization. If it reveals a **scientific pattern**: label the observation
**exploratory**; preserve the registered interpretation; carry the hypothesis prospectively
into a later protocol.

---

## 16. Controls, decision table, invariants, failure handling, confounds

### 16.1 Controls

| Control | Purpose |
|---|---|
| Copy-last baseline, per arm | Is the model better than "nothing changed"? |
| Action-shuffle, per arm, deterministic permutation | Does the model use the *registered* action? |
| No-action ablation (neutral `(0,0)`), per arm | Descriptive |
| Step-0 initialization diagnostic | Where each model actually starts relative to copy-last |
| Paired attempted-command streams and identical starts | Removes command-sequence and start-pose variation as explanations of any arm difference |
| Identical layouts and roles | Removes layout variation |
| Confirmatory firewall | Prevents test contamination |
| Encoder hash verification | Prevents perceptual drift between arms or across runs |

### 16.2 Decision table

Evaluated mechanically after the run, from the emitted artifacts. There is **no competence
criterion** in this protocol, so every row is stated in terms of what is actually measured.

| # | Observed outcome | Registered reading |
|---|---|---|
| 1 | Both arms' selected checkpoints fall inside the grid, away from the boundary | Report each package's selected checkpoint and its exposure coordinates. **No cross-package timing claim** (§10.5) |
| 2 | One or both arms are `selection_boundary_censored` at step 1,000 | Report the flag; include the run in all fixed-exposure comparisons; make no statement about where the minimum would have been; do not raise the allocation |
| 3 | Action information is useful in both arms (ADI and shuffle ratio above zero by a descriptive margin) | The self-half established in v0.1 is preserved under online movement in both packages |
| 4 | Action information is useful in only one arm | Report as a package-level dissociation with raw `E_model`, `E_shuffle`, and `E_copy` printed. **No mechanism attribution** |
| 5 | Neither arm uses action information | Treat first as a possible **implementation defect** (§16.4): audit the action path, the pairing asserts, and the shuffle permutation before any scientific reading |
| 6 | One package has lower absolute error | **Not** interpretable as an advantage: the units are not commensurable (§10.5, §11.3). Report both with denominators and state the incomparability |
| 7 | Curves have visibly different shapes | Describe the shapes within each package and compare descriptively on aligned panels. No "faster" claim |
| 8 | Results reverse across validation layouts or replicates | Report the reversal as emitted, with per-unit tables. Do not aggregate it away; do not select a subset |
| 9 | A protocol–implementation conflict is found before execution | Stop, report, and re-version the protocol. Do not silently adjust the experiment |
| 10 | A software defect invalidates a run (error, invalid pose, corrupted stream, non-finite value, broken invariant) | `run_status = invalid` with the exact failed check; preserve the run as diagnostic evidence; do not resume, reset, repair, or count it as early-stopped; fix under a new version and rerun under explicit authorization |
| 11 | Realized movement/collision exposure differs markedly between arms | Report it as a **measured consequence of morphology** (§12.5) — an expected finding, not a defect |

### 16.3 Registered engineering invariants

Asserted by tests before any formal run: stable seed derivation with no use of Python `hash()`;
different training experience across replicates; exogenous command generator; identical paired
attempted commands across arms; identical heading sequences across arms; jointly valid initial
poses, identical across arms; deterministic initial-pose sampling; realized point-vs-disc
divergence occurs; pose validity after every movement; collision handling; tangential sliding;
no scheduled resets; unique paired and arm-specific transition identities; exact
fresh-transition accounting with zero replay; exact formal arithmetic at steps 1 and 1,000;
fixed validation reuse; training/validation seed isolation; latent-cache equivalence; predictor
forward and backward passes; finite losses and gradients; model-facing/diagnostic separation
with no god's-eye leakage; selection-record completeness; exact-tie earliest selection; step-0
exclusion; boundary-censoring flag; deterministic artifact serialization; deterministic figure
regeneration; the formal-run guard; and both arm entry points.

### 16.4 Failure handling

- **Integrity or invariant check fails** → `run_status = invalid` with the exact failed check;
  no scientific reading; no silent resume, reset, or repair.
- **Determinism or pairing assert fails** → implementation defect; diagnose and correct; never
  reinterpret as a result.
- **Replicates are never discarded because of their result.** A technically invalid run is
  reported with its reason and may be repeated only with the **same** seeds after a documented,
  outcome-independent correction.
- **No tuning loop.** After this freeze, results may not change architecture, loss, optimizer,
  learning rate, batch size, replicate list, stream count, layout bank or roles, validation
  bank or schedule, selection rule, allocation, inputs, or targets. Any such change creates a
  new, explicitly versioned experiment.

### 16.5 Known confounds, recorded before execution

1. **Package-level bundling** — body, aperture, channel count, latent width, target space,
   collision semantics, and parameter count all differ (§6.4).
2. **Parameter count** — 676,352 (Arm A) vs 1,069,952 (Arm B). Capacity is **not** matched and
   cannot be without abandoning one authoritative package.
3. **Denominator asymmetry** — `E_copy` and `E_shuffle` differ between arms, so every ratio is
   normalized by a different quantity (§11.3).
4. **Realized-experience asymmetry** — the disc collides and slides where the point does not
   (§12).
5. **Initial-state restriction** — jointly valid starts exclude the near-surface band that
   historical v0.1 could occupy (§9.3), plausibly reducing near-surface and border exposure for
   both arms relative to historical v0.1.
6. **Validation distribution change for Arm A** — random-walk-natural rather than
   action-balanced (§6.1, A4).
7. **Trivial-transition floor** — [`V0_1_CLOSING.md`](../../V0_1_CLOSING.md) §5.2 records that
   random-walk transitions are often perceptually near-trivial and drive `E_copy` toward its
   floor. The regime is inherited deliberately for continuity with v0.1 and is a known
   limitation of the instrument.
8. **Optimizer dynamics** — no schedule, no regularization beyond weight decay, AdamW at
   `1e-3`.
9. **Single regime** — results are conditioned on the unbiased random-walk policy and hold only
   for it.

---

## 17. Explicit non-claims

No artifact produced under this protocol may state that:

- two eyes are better than one, or that binocular separation, disparity, parallax, or panorama
  caused any observed difference;
- v0.2 is universally superior to v0.1, or vice versa;
- either system "learned faster", "adapted sooner", or "is 95% faster";
- both packages reached the same competence at any point — **no competence coordinate exists**;
- the agent learned **how to move**, or that any action policy was optimized;
- an observed timing difference is a sample-efficiency result;
- results generalize to any movement policy other than the unbiased random walk;
- results generalize to a moving world — the world here is **static**;
- performance generalizes to the eight sealed confirmatory layouts;
- a Phase 2 self-gate or a Phase 3 screen has passed. Engineering milestones are not scientific
  Phases ([`V0_2_STAGE_B_CONTRACT.md`](V0_2_STAGE_B_CONTRACT.md) §0.1);
- the adaptation-efficiency hypothesis has been tested or confirmed.

---

## 18. Resolved decisions (formerly "Human decisions required before freeze")

All **twelve** decisions the draft carried as open (A–L) were resolved by the human researcher
on 2026-08-01 and are binding. **None remains open.**

| # | Decision | Resolution |
|---|---|---|
| **A** | Layout bank | **New common bank of 48 layouts: 32 train / 8 validation / 8 sealed confirmatory test** (§9.1). Same definitions and roles for both packages. Confirmatory layouts registered by identifier, role, seed, and geometry hash only; not materialized or evaluated in this task (§9.2) |
| **B** | Training layout distribution | **256 persistent streams, exactly 8 per training layout**, batch 256, one fresh sequential transition per stream per update, no replay, no scheduled resets, 1,000 updates, 256,000 generated = distinct = presented, exactly one presentation each (§8.3). 256,000 is 24,000 fewer than 280,000 — 91.43%, an 8.57% shortfall; similar in magnitude, not identical |
| **C** | Validation bank | **3,200 fixed validation transitions per arm** = 8 validation layouts × 4 streams × 100 transitions; deterministic, paired commands, generated once and frozen, reused unchanged at every checkpoint, isolated from training, latent-cached, identical across replicates (§10.1) |
| **D** | Replicates | **Five paired replicates `[0,1,2,3,4]`**, each with a distinct model seed, distinct training-policy namespace, and distinct deterministic training experience; paired policy, layout, stream, action, and initial-pose identities across arms. Stable namespaced seed derivation — **Python `hash()` prohibited** (§9.4, §9.5). Validation bank fixed across replicates |
| **E** | Training duration and selection | **Exactly 1,000 optimizer updates per valid run. No early stopping of any kind.** Selection after the complete run, ties → earliest eligible. `selection_boundary_censored` when step 1,000 is selected. Software failures invalidate a run rather than ending it early (§8.1, §10.3, §10.4) |
| **F** | Common competence coordinate | **None authorized. None may be invented.** Permitted and prohibited claims enumerated in §10.5 |
| **G** | Third arm | **Excluded.** Exactly two arms: the v0.1-derived package and the v0.2 primary binocular package (§6.3) |
| **H** | Stream resets | **None** during the 1,000-transition lifetime of a formal stream. Collisions do not terminate a stream. Every initial pose valid for both bodies; any later invalid pose, unexpected reset, corrupted state, or non-finite value **invalidates the run** (§8.3, §16.4) |
| **I** | Fixed-exposure reporting | **`100, 250, 500, 600, 700, 1000`**, in addition to the full 25-step grid. Step 0 is initialization-only and never eligible (§11.4) |
| **J** | Artifact storage | Small authoritative records tracked in Git; large artifacts through the repository's durable provenance mechanism with committed identifiers, sizes, hashes, and retrieval metadata (§14) |
| **K** | Historical Drive recovery | Recorded as a **separate provenance-repair opportunity**. It does not block this experiment and is not part of this work |
| **L** | Experience across replicates | Each replicate receives a **different deterministic training experience**; within a replicate both arms share layout roles, stream identities, starting centres and headings, attempted-action sequence, and policy seed namespace. Exactly reproducible from committed seeds; a different replicate does not regenerate the same streams (§9.5) |

---

## 19. Boundary against later phases

This experiment **does not** introduce, and no artifact under it may introduce:

- curiosity, novelty seeking, obstacle avoidance, motivated behaviour, reward, need, mortality,
  planning, MPC, active sensing, or any **learned, reactive, or goal-directed action policy**;
- closed-loop action selection of any kind;
- momentum correlation or any other change to the frozen random-walk distribution;
- temporal history, recurrence, memory, or optical flow in the predictor;
- **independently moving objects, other agents, or environmental dynamics** — the world stays
  **static**;
- a second agent, lexical tiers, or any Phase 3 screen or confirmation.

**The immediate phase is online self-movement in a static world.** Independent world or object
motion remains a **later** phase, gated by the frozen `WORLD_DYNAMICS_MANIFEST` requirement of
[`V0_2_SCOPE.md`](V0_2_SCOPE.md) before any first dynamic observation. Nothing here advances
that boundary.

---

## 20. Change discipline

This protocol is **frozen as of 2026-08-01**. Its SHA-256 is recorded in
`v0_2/experiments/online_random_walk_bridge_v1/online_protocol_registry.json` — outside this
file, so there is no circular self-hash — and is re-verified by the runner before any formal
execution.

After this freeze, any change to the arms, data, layout bank or roles, split, model, loss,
optimizer, seeds, stream design, exposure allocation, validation bank or schedule, selection
rule, or metric creates a new, explicitly versioned experiment. This version remains
reproducible and is never overwritten.

*This protocol fixes a prospective bridge measurement and claims nothing about either system.*
