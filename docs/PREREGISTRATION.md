# Seed Model v0.1 — Pre-Registration

**Version:** 0.1-draft
**Status:** **FROZEN** (2026-07-14). This document is binding as of the freeze commit
(§12). Predictor **training and validation** are authorized; **final test-split evaluation**
remains gated behind the explicit locked command and human review of the five-seed
validation (§12). Nothing above the amendments section (§14) is edited after this point;
only append-only amendments may be added. The freeze changed **only** the status and the §12
freeze record — H1, H0, thresholds, sensor, encoder, split, action bins, regimes, gates, and
decision criteria are unchanged.
**Predecessor:** Lexical Consensus. v0.1 inherits the **frozen DINOv2-small encoder
weights** (the perceptual geometry), with no gradients ever flowing into it. v0.1 does
**not** inherit or retest the Lexical Consensus lexical/concept tiers: those require tiered
visual content that is **not present** in v0.1's distance-only input. Lexical-tier transfer
is **future v0.2-or-later** work (§1.1), not part of v0.1.

---

## 0. Standing commitment (read first)

This document exists to protect against one specific, well-documented failure: that once
data is seen, the mind — any mind — finds a way to read almost any result as compatible with
what it hoped for. The defense is to commit, in advance, to what each outcome will mean.

**What is falsifiable here is the *hypothesis*, not the *line of research*.** A falsified
hypothesis is a positive result that reorients the program. It is never a reason the work
"failed," and it is never grounds to abandon the inquiry. The decision table in §11 contains
no row that reads "abandon." A failed admissibility gate yields `inconclusive`, never support
for H0.

---

## 1. Background and lineage

Lexical Consensus established that, under a frozen perceptual geometry, what an agent can
acquire is bounded by the geometry of the perceptual substrate. **Seed Model v0.1 takes the
next minimal step on the time axis:** it studies whether a small agent can learn
**action-conditioned perceptual change** under a fixed, partial, morphology-specific sensor.
It does **not** retest lexical concept tiers.

> Lexical Consensus showed that frozen perceptual geometry constrains what an agent can
> acquire. Seed Model v0.1 takes the next minimal step: it studies whether a small agent can
> learn action-conditioned perceptual change under a fixed, partial sensor. It does not
> retest lexical concept tiers in v0.1.

### 1.1 Program structure (lexical tiers are future work)

Lexical Consensus is retained as **research lineage, not as the v0.1 experimental design.**
The lexical-acquisition tiers (`native` / `coherent-overextension` / `far-disjunctive`),
tier transfer, "one geometry, two boundaries," the perceptual-versus-semantic dissociation,
and concept-pair evaluation are **explicitly deferred to v0.2 or later**, because they
presuppose tiered visual content that v0.1's distance-only input does not carry. They are
**not** active v0.1 independent variables and appear in this document only as labeled future
work. (In the renumbered roadmap: lexical-tier transfer is v0.2, world dynamics v0.3, a
second agent v0.4.)

**"Same frozen geometry" means same encoder *weights*, not same input *manifold*.** Both
milestones read the world through the identical frozen encoder inherited from Lexical
Consensus (no gradients ever flow into it). What differs is what is fed to it: v0.1 feeds
distance-derived first-person views of an identity-free world.

---

## 2. Scope (v0.1)

v0.1 is:

- one agent;
- a static 2D world; only the agent moves;
- all ordinary perceptual change is self-caused;
- distance-only first-person strips (raycast horizon);
- frontal FOV of **100°**; **64** rays;
- frozen **DINOv2-small** encoder; **CLS** embedding; **384**-dimensional latent;
- one-step prediction: current latent **plus action** predicts next latent;
- random-walk experience generation;
- held-out split by **complete scene layout**;
- no memory; no learned policy; no reward or motivation; no planning;
- no moving objects; no second agent;
- no lexical tiers;
- no full self/world individuation claim.

> **v0.1 studies the self side of the equation:** whether an agent can learn the perceptual
> consequences of its own movement. Full self/world individuation begins only when later
> versions introduce changes **not** caused by the agent.

**Explicitly out of scope — not claimed, not tested in v0.1:** a *full* world model
(in a static world only the viewpoint moves, not the world); anything social; conceptualization
or "understanding"; planning or action-on-environment; memory, motivation, reward, or
self-preservation; and any lexical-tier claim (v0.2+, §1.1).

---

## 3. Hypotheses

**H1 — Geometric continuity.** On held-out scene layouts, action-conditioned one-step
predictive difficulty is stratified by geometric regime. Interior transitions are easiest,
near-surface transitions are harder, and border/occlusion transitions are hardest.

Registered error ordering:

```
E_interior < E_near_surface < E_border_occlusion
```

Equivalent PSS ordering (PSS defined in §8):

```
PSS_interior > PSS_near_surface > PSS_border_occlusion
```

**H0.** After adequate training and passage of all admissibility gates, held-out
action-conditioned predictive difficulty does **not** exhibit the registered geometric
ordering. The regime-conditioned differences are flat, practically negligible, or reversed.

A failed admissibility gate produces `inconclusive`, **not** support for H0 (§8, §11).

---

## 4. Variables

- **Independent variable:** geometric-continuity regime — **interior**, **near_surface**,
  **border_occlusion** — derived from the geometry of the first-person distance profile
  (§7), never from any embedding or predictor output.
- **Dependent variable:** one-step prediction error in the frozen latent space.
  - **Primary confirmatory metric:** latent **cosine distance** between predicted and actual
    next latent (§8.1).
  - **Secondary metric:** latent **MSE** (§8.1). Secondary metrics cannot rescue a failed
    primary result.
- **Primary skill metric:** the **Predictive Skill Score** `PSS = 1 − E_model / E_copy`
  (§8.3), against the copy-last baseline (§8.2).
- **Action-conditioning metric:** the **Action Dependence Index** (ADI, §8.4).
- **Stratification:** by geometric regime (interior / near_surface / border_occlusion),
  action-balanced (§9.10).

---

## 5. The self side of the equation

v0.1 measures **local latent continuity under ego-motion**: whether the frozen encoder's
one-step predictability is stratified by the local geometry the agent's own movement sweeps
through. Because the world is static and only the agent moves, every transition's difficulty
is a property of the **agent–sensor–geometry interaction**, not of the world evolving on its
own. This is the honest base case: the self side, before any non-self change exists to
individuate against.

---

## 6. Fixed sensor and encoder (frozen for v0.1)

```
FOV                = 100 degrees
n_rays             = 64
encoder            = DINOv2-small
embedding          = CLS
embedding_dim      = 384
encoder_gradients  = disabled
```

Rationale category: **fixed agent morphology and frozen perceptual substrate.** These are
the morphology and substrate under which all substrate diagnostics were run and are carried
into the confirmatory predictor unchanged. `DEMO_SCENE`, sensor morphology, and the encoder
are not modified by this document.

---

## 7. Geometric regime definitions (deterministic; adopted from the implementation)

The regime of a **pose** is computed from **world geometry only** (the god's-eye raycast
distance profile), never from any embedding or predictor output — the anti-circularity
guarantee inherited from the substrate diagnostics (`diagnostics.classify_pose_regime`).

**Assignment unit.** The regime is assigned to a **pose** (source state). A transition
inherits the regime of its **source pose**.

**Constants (exact current implemented values — `experiment/seed_world/diagnostics.py`):**

```
near_surface_frac  = 0.15
near_surface_band  = near_surface_frac * hypot(world.width, world.height)   # world units
border_depth_ratio = 0.5
occlusion_eps      = 1.0e-6
```

**Definitions and precedence** (evaluated in this order):

1. **border_occlusion** — a visible object silhouette occluding a farther surface: at least
   one ray lands on an interior object (`n_object_rays > 0`, occlusion tested with
   `occlusion_eps`) **and** the largest object-involved relative depth step between adjacent
   rays `(far − near) / near` is `>= border_depth_ratio`.
2. **near_surface** — otherwise, the nearest visible surface is within `near_surface_band`.
3. **interior** — otherwise (open view; nearest surface far).

(The substrate diagnostics additionally split `near_surface` into `near_wall` / `near_object`
for analysis; the confirmatory regime is the 3-way set above, with `border` ≡
`border_occlusion`.)

**Provenance and adoption (per the pre-freeze discipline).** These numeric constants:

- **predate predictor development;**
- **were used throughout the substrate diagnostics** (stratified sampling, tail metrics,
  resolution control, FOV×resolution factorial);
- **are now adopted unchanged for the confirmatory predictor;**
- **were not selected from any predictor result** and must not be tuned using the
  `near_object × rotation` substrate finding (§10.C7) or any future predictor output.

Source commit for the regime definition and constants: to be recorded in the freeze commit
(§12). The current definition is frozen exactly as implemented before predictor training.

---

## 8. Metrics (aligned to the implemented / planned formulas)

**Implementation status (audit):** PSS, ADI, the copy-last baseline, and the action-shuffle
control **do not yet exist in code** — they are documented here and will be implemented with
the predictor (not in this task). No implemented formula conflicts with the definitions
below.

### 8.1 Primary error

Let `φ` be the frozen encoder, `z_t = φ(o_t)` the latent, `a_t` the action, and `f_θ` the
learned action-conditioned forward model producing `ẑ_{t+1} = f_θ(z_t, a_t)`.

```
E_model = mean cosine distance between predicted and actual next latent
        = mean_t  d_cos( f_θ(z_t, a_t),  z_{t+1} )
```

Primary confirmatory metric: **latent cosine distance**. Secondary metric: **latent MSE**.
A secondary metric cannot rescue a failed primary result.

### 8.2 Copy-last baseline

```
E_copy = mean cosine distance between current latent and actual next latent
       = mean_t  d_cos( z_t,  z_{t+1} )
```

The baseline predicts `ẑ_{t+1} = z_t` ("predict no change").

### 8.3 Predictive Skill Score

```
PSS = 1 − E_model / E_copy            # range (−∞, 1]
```

- `PSS = 0` — equal to copy-last;
- `PSS > 0` — better than copy-last;
- `PSS < 0` — worse than copy-last;
- `PSS = 1` — zero model error.

PSS normalizes for how much the world actually changes per step; a positive PSS is necessary
but not sufficient to claim learned structure (the controls in §10 rule out the alternatives).

### 8.4 Action Dependence Index

ADI is not yet implemented. Planned formula (documented, not implemented here):

```
ADI = 1 − E_true_action / E_action_shuffle
```

where `E_true_action` is model error with correct actions and `E_action_shuffle` is error
after action labels are permuted within the evaluation set. Positive ADI means correct action
conditioning improves prediction.

**Required semantic direction (binding regardless of the exact normalization):** correct
action labels must outperform shuffled action labels. If an implemented ADI later uses a
different normalization, its formula is preserved but this semantic requirement and the gate
in §9.7 still apply.

---

## 9. Confirmatory commitments

Every numerical threshold carries its **rationale category**. No threshold below is estimated
from any predictor result; all are selected a priori.

### 9.1 Replication and inference

```
training_seeds        = 5
alpha                 = 0.05
bootstrap_replicates  = 10_000
```

Report all five seeds individually **and** in aggregate. Use a **hierarchical bootstrap**
that respects (i) training seed and (ii) held-out scene layout. Transitions from one layout
are **not** independent experimental replicates.

Rationale: five seeds — *replication requirement*; alpha 0.05 — *statistical decision
threshold*; 10,000 replicates — *stable interval estimation*.

### 9.2 Layout split

Deterministic **layout-level** split:

```
70% train
15% validation
15% test
minimum 5 test layouts
```

Requirements: exact immutable layout IDs; exact generation seeds when procedural; a layout
**manifest committed before training**; no layout overlap; no scene-geometry overlap
masquerading under different episode IDs; no exact transition overlap; final test layouts
unavailable to training and model selection. Validation layouts may be used for architecture
selection, hyperparameters, checkpoint selection, and early stopping. Test layouts may be
opened only after the freeze commit and the predictor-development protocol are complete.
Serialize the manifest and its **SHA-256** hash.

Rationale: *generalization-quality design.*

**Realized confirmatory layout bank (committed).** A deterministic bank of **40** confirmatory
scene layouts (`layout_000` … `layout_039`) is generated from fixed committed seeds
(`seed_world.confirmatory`) and split **28 train / 6 validation / 6 test** — the exact integer
realization of 70/15/15, with 6 ≥ 5 test layouts. The split is a fixed-seed permutation over
pre-predictor layout indices (no embedding / substrate / predictor input). `DEMO_SCENE` is
**excluded** from every confirmatory split (it stays debug/demo/substrate-diagnostic only).
Each layout is a 20×20 closed world with 3 central non-overlapping square/triangle objects, a
valid spawn, and all three regimes reachable. The bank is persisted as
**`layout_manifest.json`** (each layout: immutable ID, generation seed, canonical geometry,
per-layout `geometry_sha256`, split, object inventory, validity + regime-reachability
assertions) with a content **`layout_manifest_sha256`** (provenance excluded so regeneration
reproduces the hash). This resolves the former `insufficient_layout_inventory` blocker.

### 9.3 Sensor and encoder

Frozen as in §6:

```
FOV = 100 degrees ; n_rays = 64 ; encoder = DINOv2-small ; embedding = CLS
embedding_dim = 384 ; encoder_gradients = disabled
```

Rationale: *fixed agent morphology and frozen perceptual substrate.*

### 9.4 Geometric regime bands

The exact current implemented constants (§7): `near_surface_frac = 0.15`,
`border_depth_ratio = 0.5`, `occlusion_eps = 1.0e-6`; band =
`near_surface_frac * hypot(width, height)`; category precedence border_occlusion >
near_surface > interior; assignment unit = pose (source state); source commit recorded at
freeze (§12). Adopted unchanged from substrate-diagnostic values; **not** selected from
predictor results.

Rationale: *pre-predictor geometric stratification fixed before confirmatory training.*

### 9.5 Copy-baseline dynamic-range gate

Defined from **train data only**:

```
E_copy_floor = max( 1e-4 , 0.10 * median_train_copy_error )
```

Before opening the test split: compute the numeric floor from train data, serialize it in the
frozen experimental manifest, and commit the value with the manifest hash. A confirmatory
test run is admissible only when:

```
E_copy_test >= E_copy_floor
```

Rationale: *implementation-safety threshold* (prevents unstable PSS from a near-zero
denominator).

### 9.6 Global predictor-skill gate

```
PSS_test >= 0.10
bootstrap_95_CI_lower(PSS_test) > 0
```

Rationale: *minimum practically useful effect.* Interpretation: the predictor must reduce
global held-out copy-last error by at least 10%. Selected a priori; not estimated from
predictor results.

### 9.7 Action-conditioning gate

Both must hold:

```
E_action_shuffle >= 1.05 * E_true_action
ADI >= 0.05
bootstrap_95_CI_lower(ADI) > 0
```

If an implemented ADI normalization differs, preserve its formula but enforce the same
semantic requirement: correct actions provide a material advantage and shuffling actions
degrades prediction.

Rationale: *minimum practically relevant action-conditioning contribution.*

### 9.8 Generalization gate

```
PSS_test >= PSS_validation − 0.10
```

together with the global held-out PSS gate (§9.6). Training performance alone is never
evidence.

Rationale: *generalization-quality gate.*

### 9.9 Adequate-training criterion (validation data only)

```
max_optimizer_steps                    = 100_000
validation_interval_steps              = 1_000
minimum_validation_evaluations         = 20
plateau_window                         = 10 consecutive validation evaluations
plateau_relative_improvement_threshold = 1%
```

Training is adequate when the relative validation cosine-error improvement is below 1% for
ten consecutive validation evaluations, after at least twenty validation evaluations. Select
the checkpoint with the best validation cosine error. If the 100,000-step budget is reached
without satisfying the plateau criterion:

```
run_status = inconclusive
reason     = inadequate_training
```

Do not interpret H1 in that case.

Rationale: *adequate-training and underfitting-protection gate.*

### 9.10 Action-balanced primary estimate

The v0.1 action implemented in the repository is the **continuous 2-DOF random-walk action**
`(turn_rad, forward)` (`instinct.random_walk_action`; `turn_rad` uniform in ±20°, `forward`
uniform in `[0.2, 0.6]` world units). Because the confirmatory regime estimate must not be
dominated by random-walk action frequency, the primary estimate is **action-balanced**:

1. compute model and baseline error separately for each action (bin), per regime;
2. compute PSS for each action × regime cell;
3. macro-average across actions with equal action weight.

Serialize: action names; action encodings; the action-bin scheme; per-cell counts;
empty-cell checks; the macro-averaging method. Because the action is continuous, a
**preregistered discretization of `(turn_rad, forward)` into balanced bins** must be
committed with the evaluation generator (alongside the layout manifest, §9.2) **before test
opening**, and the evaluation generator must guarantee coverage of every action × regime
cell. A missing action × regime cell makes the confirmatory aggregate **inadmissible** unless
the preregistered evaluation generator guarantees coverage before test opening.

**Committed six-bin action discretization.** The continuous action is discretized into exactly
**six** fixed **semantic** action bins (`seed_world.confirmatory.classify_action_bin`; NOT
empirical quantiles). Turn is split at ±5° into `left` (turn < −5°) / `straight` (−5° ≤ turn ≤
+5°) / `right` (turn > +5°), with the outer limits the implemented ±20° support; forward is
split at 0.4 into `slow` (0.2 ≤ forward < 0.4) / `fast` (0.4 ≤ forward ≤ 0.6). The Cartesian
product gives the six bins: **`left_slow`, `left_fast`, `straight_slow`, `straight_fast`,
`right_slow`, `right_fast`**. Every valid action maps to exactly one bin; the boundaries are
fixed from the implemented support (`instinct.py`), not from action frequencies.

**Training vs confirmatory evaluation (kept separate).** Training experience remains generated
by the existing **random-walk** process (`instinct.random_walk_action`) and is **not** replaced
by stratified action sampling. A **separate deterministic confirmatory
evaluation-transition generator** (`seed_world.confirmatory`) — with no predictor / DINOv2 /
substrate-sensitivity dependency — produces, for every validation and test layout, **50** valid
transitions per (regime × action-bin) cell = 3 × 6 × 50 = **900** transitions per layout
(validation total 6 × 900 = 5,400; test total 6 × 900 = 5,400). Each transition records a
source pose (frozen-classifier regime), an in-bin action, and the resulting pose under the
existing world+collision semantics, with an immutable `transition_id`. These are persisted as
**`evaluation_transition_manifest.json`** with a content **`evaluation_transition_manifest_sha256`**.
The test manifest is committed but **must not** be evaluated by any predictor before the freeze
commit authorizes final held-out evaluation.

### 9.11 Primary H1 contrasts

For each seed and held-out layout, compute action-balanced (§9.10):

```
PSS_interior , PSS_near_surface , PSS_border_occlusion
```

Registered ordering:

```
PSS_interior > PSS_near_surface > PSS_border_occlusion
```

Minimum adjacent effects:

```
PSS_interior       − PSS_near_surface       >= 0.05
PSS_near_surface   − PSS_border_occlusion   >= 0.05
```

Each contrast must also satisfy `hierarchical_bootstrap_95_CI_lower > 0` (registered
direction). The complete ordering must hold in at least **4 of 5** training seeds.

Rationale for the `0.05 PSS` adjacent minimum: *pre-committed minimum effect of practical
interest.* The value `0.05` was selected for practical relevance and is **not** estimated
from predictor or substrate results.

---

## 10. Controls (confirmatory)

- **C1 — Frozen encoder.** Verify and log `encoder_requires_grad = false` and
  `encoder_parameter_change = zero`. Failure makes the run inadmissible.
- **C2 — Copy-last baseline.** The model must pass the global PSS gate (§9.6) and the E_copy
  dynamic-range gate (§9.5).
- **C3 — Action shuffle.** Permute action labels while preserving the transition sequence and
  the evaluation examples. The model must pass the action-conditioning gate (§9.7).
- **C4 — Held-out layouts.** All confirmatory results come from complete layouts unseen
  during training (§9.2).
- **C5 — Regime-label permutation.** Permute geometric regime labels within held-out
  evaluation data while preserving regime counts. The registered ordinal contrast should
  **not** remain systematically recoverable under permuted labels. This is a control on the
  geometric interpretation, not a replacement for the primary test.
- **C6 — Action-balanced reporting.** Report both natural-frequency estimates and
  action-balanced primary estimates. Only the **action-balanced** estimate determines the
  registered H1 verdict.
- **C7 — Exploratory morphology interaction.** `near_object × rotation` (the substrate
  finding, §appendix) may be reported only **after** the registered analysis and must be
  labeled **exploratory**. It cannot alter the confirmatory verdict, determine predictor
  architecture or training, or replace the registered interior / near_surface /
  border_occlusion analysis.

---

## 11. Mechanical decision table

Exactly these categories (serialized with the predictor's evaluation output):

**`h1_supported`** — all admissibility gates pass, and: both adjacent PSS contrasts are at
least 0.05; both hierarchical bootstrap CIs exclude zero in the registered direction; the
complete ordering holds in at least 4 of 5 seeds.

**`h1_partially_supported`** — all admissibility gates pass, and exactly one adjacent
registered contrast meets the minimum-effect, CI, and directional requirements; the other
does not.

**`h1_not_supported`** — all admissibility gates pass, but neither adjacent contrast satisfies
the registered criteria, or the ordering is flat, or one/both contrasts reverse. Not softened
after inspecting results.

**`inconclusive`** — any admissibility gate fails, including: frozen encoder (C1); layout
integrity (§9.2); regime-definition integrity (§7); action × regime coverage (§9.10); E-copy
dynamic range (§9.5); global predictor skill (§9.6); action dependence (§9.7); adequate
training (§9.9); validation–test generalization (§9.8); or required provenance. An
inconclusive run neither supports nor falsifies H1.

---

## 12. Freeze record (this commit)

This document is **FROZEN** as of this commit. The freeze record:

- **Status:** `NOT YET FROZEN` → `FROZEN`.
- **Reviewed infrastructure commit:** `532136c` (deterministic layout + evaluation manifests).
- **Layout-manifest SHA-256** (`experiment/manifests/layout_manifest.json`, content):
  `a9774754e856961bc839c949403eda8f669690a62becb3febb73fd0355a7822a`.
- **Evaluation-transition-manifest SHA-256**
  (`experiment/manifests/evaluation_transition_manifest.json`, content):
  `e2b735379c1d8a59002f271b426d01f23d054aa63011a61373827c3de840afb5`.
- **Six immutable test-layout IDs (locked):** `layout_016`, `layout_021`, `layout_024`,
  `layout_028`, `layout_033`, `layout_039`.
- **Action-bin definition provenance:** `seed_world.confirmatory.action_bin_definitions` /
  `classify_action_bin` — six fixed semantic bins (`left/straight/right` at ±5° within the
  ±20° support × `slow/fast` at 0.4), boundaries from the implemented `instinct.py` support,
  not empirical quantiles (§9.10).
- **Geometric-regime definition provenance:** `seed_world.diagnostics.classify_pose_regime`
  with the frozen constants `near_surface_frac = 0.15`, `border_depth_ratio = 0.5`,
  `occlusion_eps = 1e-6`; regime assigned to the source pose; adopted unchanged (§7).
- **`E_copy_floor`:** the numeric value will be derived **mechanically from train data only**,
  using the already-frozen formula `max(1e-4, 0.10 × median_train_copy_error)` (§9.5), and
  serialized in `predictor_experiment_manifest.json` **before** any test evaluation. The
  freeze fixes the formula, not the number.

**Authorization.** Predictor **training and validation** (five seeds; validation layouts only
for model selection) are authorized. **Final test-split evaluation** is authorized **only**
via the explicit locked command (`python -m seed_world.evaluate_predictor … --split test
--confirm-frozen-preregistration`) and **only after human review** of the five-seed validation
outputs. The freeze changed only the status and this record; no H1/threshold/sensor/encoder/
split/action-bin/regime/gate/decision change was made.

---

## 13. What is NOT pre-registered / exploratory boundary

Any analysis not specified above is **exploratory** and labeled as such. Explicitly
exploratory: anything concerning a second agent, environment dynamics, lexical-tier transfer
(v0.2+), concept formation, and the `near_object × rotation` morphology interaction (§10.C7).
Exploratory findings may motivate the next pre-registration; they do not count as confirmation
of H1.

---

## Appendix — Completed substrate diagnostic (context only)

The substrate diagnostic phase is complete (`substrate_diagnostic_phase_complete = true`) and
is **not reopened**. Its finding, recorded accurately:

> The substrate diagnostic found a FOV-specific `near_object × rotation` sensitivity effect
> under the selected 100° sensor morphology. The effect survived angular refinement at 100°
> but did not generalize to wider FOVs. It is therefore treated as a **morphology-specific
> property of the sensor–render–encoder pipeline, not a universal DINOv2 discontinuity**.

**Confirmatory-separation warning.** This finding is **exploratory context only**. It is not
part of H1, will not determine predictor architecture or training, and will not replace the
registered interior / near_surface / border_occlusion analysis. Any predictor analysis of
`near_object × rotation` will be labeled exploratory (§10.C7). No further substrate analyses
are added.

---

## 14. Amendments (append-only)

Any change after the freeze commit — and any substantive pre-freeze revision — is recorded
here with date and rationale. Frozen text is never edited; amendments only add.

| Date | Change | Rationale |
|---|---|---|
| 2026-07-03 | Scoped v0.1 to a **distance-only** hypothesis; moved the Lexical Consensus **tier-transfer** hypothesis to a future **v0.2** milestone; renumbered the roadmap (world dynamics → v0.3, second agent → v0.4); clarified that "same frozen geometry" = same **encoder weights**, not same **input manifold**. | External review caught that v0.1's implemented input contains **no LC-tiered content** — the agent observes only distance profiles — so a lexical-tier transfer gradient is not measurable in v0.1. Pre-freeze scoping/framing correction. |
| 2026-07-08 | **Committed the v0.1 held-out axis to layout-level** (reserved whole scene layouts, unseen in training). Recorded held-out object shapes and concept pairs as deferred (objects: too few shapes in v0.1; concept pairs: v0.2 lexical vocabulary). | Removes the last v0.2 vocabulary residue from the v0.1 split spec; pre-freeze scoping fix. |
| 2026-07-07 | Integrated the **Predictive Skill Score** (`PSS = 1 − E_model/E_copy`) as the primary skill metric, with the copy-last baseline and an action-dependence reading. | Pre-freeze metric integration. |
| 2026-07-14 | **Alignment to geometric continuity (this revision; NOT a freeze).** Replaced the stale lexical-tier v0.1 formulation with the geometric-continuity H1/H0 (interior < near_surface < border_occlusion); resolved every pre-freeze threshold placeholder into explicit confirmatory commitments (5 seeds / α 0.05 / 10,000 hierarchical-bootstrap replicates; 70/15/15 layout split with ≥5 test layouts and a committed manifest+SHA-256; frozen 100°/64-ray DINOv2-small CLS 384-D sensor/encoder; the exact implemented regime constants adopted unchanged; E_copy dynamic-range floor; global PSS ≥ 0.10; action-conditioning ADI gate; validation–test generalization gate; adequate-training plateau rule; action-balanced primary estimate; adjacent-PSS minimum effects of 0.05 with 4/5-seed consistency; the four-category mechanical decision table); documented the completed FOV-specific `near_object × rotation` substrate finding as **exploratory context only** with a confirmatory-separation warning; preserved `substrate_diagnostic_phase_complete = true`. Status kept **NOT YET FROZEN**; the layout inventory is insufficient (one layout only), so the document is **not ready to freeze** pending a deterministic layout bank. Lexical tiers remain future v0.2+ work only. | Pre-freeze documentation-alignment revision preparing (but not performing) the confirmatory predictor freeze. No threshold estimated from any predictor or substrate result; no predictor implemented; no result inspected. |
