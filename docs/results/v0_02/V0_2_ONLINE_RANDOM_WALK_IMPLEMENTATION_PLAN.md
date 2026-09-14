# V0.2 — Online random-walk bridge experiment: implementation and smoke-test **PLAN**

## 0. Status

**Status:** Implementation plan for a **frozen** protocol. Superseded in part by
§13 (*What was actually built*) and §14 (*Colab runner notebook*), which are authoritative
for the delivered state.

**Date:** 2026-08-01 (planned); §13-§14 record the delivered state.

**Governing protocol (frozen 2026-08-01):**
[`V0_2_ONLINE_RANDOM_WALK_PROTOCOL.md`](V0_2_ONLINE_RANDOM_WALK_PROTOCOL.md). All twelve
formerly open decisions (A–L) are **resolved and binding** in its §18; nothing in this plan may
re-open them.

**Experiment id:** `online_random_walk_bridge_v1`

Sections 1–12 are the pre-implementation plan, preserved as written. **Where they disagree with
the frozen protocol or with §13-§14, the protocol and §13-§14 win.** In particular the protocol has no
early-stopping rule of any kind (§10.3 of the protocol), so any reference below to a stopping
rule or to cadence-invariance is obsolete and has been struck.

---

## 1. Existing modules to reuse unchanged

Everything below is read-only input to the new work.

### 1.1 v0.2 tree (`v0_2/seed_world/`)

| Module | Reused for |
|---|---|
| `provenance.py` | `canonical_json` / `sha256_of` / `round_field` — the one hashing helper |
| `geometry.py` | `World`, `Polygon`, `segment_array()`, `point_segment_distances` |
| `morphology.py` | `MorphologyConfig` / `PRIMARY_MORPHOLOGY` — the single derivation path for Arm B |
| `pose.py` | `BodyPose`, body-frame → world eye placement |
| `collision.py` | `is_valid_center`, `swept_disc_move`, `swept_forward` (Arm B movement, and the joint-validity test for both arms) |
| `raycasting.py` | `ray_offsets`, `cast_eye` — the **reference** implementation any vectorized variant must reproduce |
| `binocular.py` | `sample_binocular` — synchronized ordered `(left, right)` |
| `render.py` | `HorizonRenderer` — the bit-exact v0.1 strip rasterizer, shared by **both** arms |
| `encoder.py`, `encoder_guard.py` | frozen DINOv2-small, `param_sha256` verification, `build_encoder_manifest` |
| `pipeline.py` | `BinocularLatent`, `encode_binocular`, `renderer_for_world`, `build_perception_pipeline_manifest`, `verify_processor` |
| `policy.py` | `random_walk_action`, `POLICY_MANIFEST`, `manifest_hash` — the frozen exogenous policy for **both** arms |
| `layouts.py` | `generate_layout`, `build_layout_manifest`, `discovery_layout_ids`, `held_out_layout_ids`, `BODY_RADIUS` |
| `manifest.py` | `build_morphology_manifest` |
| `stage_b_model.py` | `BinocularResidualActionForwardModel`, `normalize_action`, `binocular_loss`, `binocular_cosine_error`, `per_eye_cosine`, `per_eye_mse`, `pss`, `adi`, `state_dict_sha256`, `action_shuffle_permutation`, `parameter_count` |
| `stage_b_config.py` | every inherited executable-v0.1 constant (lr, weight decay, batch size, grad clip, loss weight, action support, torch threads, tolerance) |
| `render_debug.py` | researcher-only top-down view — the starting point for Figure B |

### 1.2 v0.1 tree (`experiment/seed_world/`) — read as the authority for Arm A

| Module | Authority for |
|---|---|
| `world.py` | point-agent `Agent`, `Sensor` (100°, 64 rays), `perceive`, `slide_move`, `raycast_entity_ids` (investigator-only) |
| `perception.py` | `HorizonRenderer` (already bit-exactly ported to `v0_2/seed_world/render.py`) |
| `predictor.py` | `ResidualActionForwardModel`, `normalize_action`, `cosine_distance`, `latent_mse`, `predictor_loss`, `copy_last_error`, `model_error`, `pss`, `adi`, `shuffle_actions`, `select_checkpoint`, `is_plateaued`, `build_model` |
| `predictor_config.py` | `LATENT_DIM`, `FOV_DEG`, `N_RAYS`, `ACTION_ENCODER_HIDDEN`, `TRUNK_HIDDEN`, `LOSS_MSE_WEIGHT`, `LEARNING_RATE`, `WEIGHT_DECAY`, `BATCH_SIZE`, `GRAD_CLIP_NORM` |
| `instinct.py` | the authoritative random-walk constants and `INSTINCT_MANIFEST` |
| `confirmatory.py` | the layout-generation scheme and `regime_of_pose` (the geometric-regime classifier used for the spatial analysis) |
| `train_predictor.py` | the selection/reporting split (cosine-only selection over a composite training loss) |

**None of these v0.1 files is modified.** They are read as authority, and their values are
re-asserted by a test (§6.1), following the pattern already established by
`v0_2/tests/test_stage_b_inheritance.py`.

---

## 2. Files likely to require later modification

Listed so the review can see the blast radius. **None is modified now.**

| Path | Expected change | Risk |
|---|---|---|
| `v0_2/seed_world/raycasting.py` | Add a batched cast alongside `cast_eye`; **do not change `cast_eye`** | Low if additive; a change to `cast_eye` would alter Stage A/B reproducibility |
| `v0_2/seed_world/render.py` | Add a batched `render_many`; **do not change `render`** | Low if additive; `render` is golden-tested (`tests/test_render.py`, `test_golden_fixture.py`) |
| `v0_2/seed_world/encoder.py` | Add `encode_batch`; **do not change `encode`** | **Medium** — batched inference may not be bit-identical to per-image inference (§8, risk R1) |
| `v0_2/seed_world/collision.py` | Optionally vectorize `_first_contact` across segments | **Medium** — must be proven bit-identical to the current loop, or the Stage A physical-validity tests lose meaning |
| `v0_2/seed_world/layouts.py` | Only if human decision A (new layout bank) is taken; then a **new** manifest version, never an in-place edit | **High** — changes a hashed manifest; requires its own authorization |
| `v0_2/README.md` | Add a section for the new experiment once it exists | Low |
| `docs/results/v0_02/V0_2_SCOPE.md` | Dated note on freeze and on results, appended | Low |

Anything under `v0_2/datasets/discovery_small_v1/`, `v0_2/experiments/stage_b_first_look_v1/`,
`v0_2/experiments/stage_b_first_look_v2/`, `experiment/manifests/`, the root `README.md`, and
`docs/PREREGISTRATION.md` is **strictly read-only, forever**.

---

## 3. New modules and entry points

Proposed layout, following the existing `stage_b_*` naming idiom.

```
v0_2/seed_world/
  online_policy_stream.py     # persistent per-stream RNG + attempted-command generation
  online_streams.py           # the vectorized bank of persistent trajectory streams
  online_arm_v01.py           # the v0.1-derived arm: point body, 100/64 sensor, 384-d predictor
  online_arm_v02.py           # the v0.2 primary binocular arm: thin wrapper over existing modules
  online_exposure.py          # exposure accounting (no stopping rule: runs always complete 1,000 updates)
  online_config.py            # the one frozen config for this experiment
  online_data.py              # integrity verification, layout roles, validation-stream build
  online_run.py               # freeze / run entry points (deliberately separate, as Stage B)
  online_report.py            # renders the human-readable report from the metrics artifact
  online_figures.py           # deterministic figure generation from raw logged results
v0_2/tools/
  run_online_bridge.py        # canonical command: freeze | smoke | run | figures | report
v0_2/tests/
  test_online_policy_stream.py
  test_online_streams.py
  test_online_arm_v01_inheritance.py
  test_online_exposure.py
  test_online_vectorization_parity.py
  test_online_artifacts.py
  test_online_leakage.py
```

### 3.1 `online_arm_v01.py` — the adapter that matters most

The v0.2 tree is deliberately self-contained and does not import `experiment/`
(`v0_2/README.md`). Two options were considered:

| Option | Assessment |
|---|---|
| Import `experiment/seed_world` directly from the v0.2 runner | Rejected. It couples two trees with different `World`/`Agent` classes and different module namespaces (`seed_world` in both), and it would require path surgery at runtime |
| **Port the v0.1 point-body + monocular sensor + 384-d predictor into the v0.2 tree, with a test that re-reads the v0.1 sources and asserts value-for-value agreement** | **Recommended.** This is exactly the pattern `v0_2/seed_world/stage_b_config.py` + `v0_2/tests/test_stage_b_inheritance.py` already use for the Stage B inheritance, and it keeps the v0.2 tree self-contained |

What `online_arm_v01.py` must contain, each item re-asserted against the v0.1 source by
`test_online_arm_v01_inheritance.py`:

- `PointBody` movement: `turned(turn)` then a point slide over `geometry.World.segment_array()`
  reproducing `world.slide_move` semantics — advance to `dist − eps`, project the residual onto
  the hit edge's **tangent**, bounded by `_MAX_SLIDE_ITERS = 8`, `clearance = _CONTACT_EPS =
  1e-6`. Note the difference from `collision.swept_disc_move`, which projects out the **normal**
  component against a radius-`R` capsule; the two are different response laws and must not be
  merged.
- `MonocularSensor`: FOV 100.0°, 64 rays, bin-center offsets
  `-fov/2 + (i+0.5)·fov/n`, `max_range = 1e3`, `no_hit_value = max_range` —
  identical to `world.Sensor` / `DEFAULT_SENSOR`.
- `ResidualActionForwardModel` at `latent_dim = 384` with the exact v0.1 topology and
  `torch.manual_seed(seed)` immediately before construction. Expected parameter count
  **676,352** — to be asserted, not assumed.
- `normalize_action` with the frozen support (`TURN_SUPPORT = radians(20)`,
  `FORWARD_MIN = 0.2`, `FORWARD_MAX = 0.6`).
- `predictor_loss = cosine + 0.10·MSE`; selection and reporting on **cosine only**.
- `pss`, `adi` (normalized by `E_shuffle`), `copy_last_error`, `shuffle_actions`,
  `neutral_normalized_action`.

**One shared renderer and one shared encoder.** Both arms use
`v0_2/seed_world/render.py:HorizonRenderer` with `render_range` = world diagonal and the same
frozen DINOv2-small instance. The renderer is a bit-exact port of v0.1's, so no per-arm
renderer is needed and none may be introduced.

### 3.2 `online_arm_v02.py`

A thin wrapper: `PRIMARY_MORPHOLOGY`, `collision.swept_forward`, `binocular.sample_binocular`,
`pipeline.encode_binocular`, `stage_b_model.BinocularResidualActionForwardModel`. It adds
nothing to the v0.2 package and changes nothing in it.

---

## 4. Persistent trajectory-stream design

### 4.1 Stream state

Each stream `i ∈ [0, 255]` holds:

```
stream_id            : int, stable across arms
layout_id            : str, stable across arms
rng                  : np.random.Generator, seeded default_rng([policy_seed_base, stream_id])
pose_A               : point pose (x, y, heading)      -- Arm A only
pose_B               : BodyPose (x, y, heading)        -- Arm B only
z_cache              : the latent(s) at the current pose
cum_attempted_dist   : float
cum_realized_dist    : float
collision_count      : int
sliding_count        : int
step_index           : int
```

Arms are run in **separate processes/runs**; the shared, body-independent state
(`stream_id`, `layout_id`, `rng` seeding, start pose) is derived identically in both, so the
attempted-command streams coincide by construction rather than by copying.

### 4.2 One optimizer update

```
for each stream i (vectorized where possible):
    turn_i, fwd_i   = policy.random_walk_action(rng_i)        # exogenous; RNG only
    heading_i      += turn_i                                   # never blocked
    attempted_i     = (cos(heading_i), sin(heading_i)) * fwd_i
    realized_pose_i = body.move(world_i, pose_i, attempted_i)  # point slide | swept disc
    percept_i       = cast(world_i, realized_pose_i)           # 1 eye | 2 eyes, batched
    strip_i         = renderer.render_many(percept_i)
    z_next_i        = encoder.encode_batch(strip_i)
batch = (z_cache, action, z_next)                              # 256 rows, all fresh
one AdamW step on batch
z_cache <- z_next                                              # valid: same world, same pose
```

**Latent caching is exact, not approximate.** `z_{t+1}` for stream *i* at update *k* is the
same world, the same pose, the same morphology, and the same deterministic pipeline as `z_t`
at update *k+1*. The smoke test asserts cache-vs-recompute identity (§7, S8).

**Batch composition is deterministic and trivial:** the batch *is* the 256 streams in stream
order. There is no `torch.randint` sampling and therefore no batch-order seed to match — a
named departure from Stage B's `randint`-with-replacement batching, and a consequence of the
zero-replay design.

### 4.3 Paired command streams

`test_online_streams.py` must assert, for identical `(policy_seed_base, stream_id)`:

- identical attempted `(turn, forward)` sequences across arms for all 1,000 steps;
- identical heading sequences across arms for all 1,000 steps (a consequence of §7.4 of the
  protocol §7.4: rotation is never blocked in either body);
- identical attempted translation **vectors**;
- **divergent realized positions** on at least some streams, with the divergence step recorded.

### 4.4 Vectorization work

| Target | Current state | Needed |
|---|---|---|
| Ray casting | `raycasting.cast_eye` loops `for i in range(n_rays)` in Python | Batched solve over `(streams × eyes × rays) × segments`. Arm B: 256 × 2 × 77 = **39,424 rays/update** against ~16 segments — trivial vectorized, prohibitive in a Python loop |
| Strip rendering | `render.HorizonRenderer.render` handles one distance vector | `render_many` over a `(B, n_rays)` array producing `(B, 64, 224)` |
| Encoder | `encoder.encode` handles one image | `encode_batch` with chunking (see risk R1) |
| Disc collision | `collision._first_contact` loops over segments in Python | 256 calls/update × ~16 segments is tolerable; vectorizing across segments is an optimization, and must be proven bit-identical |
| Point slide | To be written in `online_arm_v01.py` | Same structure; same bit-identity requirement against `world.slide_move` |

**Every vectorized path must be proven equivalent to the reference scalar path** by
`test_online_vectorization_parity.py`, on randomly sampled poses across every layout in the
bank, at a stated tolerance (exact equality expected for pure-NumPy paths).

---

## 5. Exposure accounting, selection artifacts, and paths

### 5.1 `online_exposure.py`

A single accounting object updated once per optimizer step, so no number is ever recomputed
from a narrative:

```
optimizer_step, batch_size, examples_presented,
generated_transitions, distinct_transition_identities,
n_active_streams, trajectory_length, reset_policy,
replay_buffer_size, replay_sampling_policy, expected_reuse, observed_reuse,
attempted_distance_total, realized_distance_total, collisions, slides,
wall_clock_seconds
```

In the preferred candidate: `examples_presented == generated_transitions ==
distinct_transition_identities == 256 × step`, `replay_buffer_size = None`,
`expected_reuse = observed_reuse = 1.0` presentations per transition. The accounting object
**asserts** these identities rather than assuming them, so a silent replay path would fail
loudly.

**There is no stopping rule.** The frozen protocol (§8.1, §10.3) allocates exactly 1,000
optimizer updates to every valid run: no early stopping, no plateau rule, no success-based
stopping, and nothing whose behaviour could depend on the validation cadence. The accounting
object therefore only accounts; it never terminates a run. The frozen manifest is binding on
the run — schedule, allocation, and stream design are read back from it and never from a
runtime argument — exactly as `stage_b_v2.run` already enforces.

### 5.2 Artifact paths

```
v0_2/experiments/online_random_walk_bridge_v1/
  ONLINE_RANDOM_WALK_BRIDGE_V1.md               # human-readable report
  online_experiment_manifest.json               # frozen BEFORE training
  online_layout_role_manifest.json              # layouts + roles + hashes
  online_validation_stream_manifest.json        # frozen validation set identity + hash
  online_metrics.json                           # every layout-level and run-level value
  online_selection_records.json                 # protocol §14: the durable selection record
  online_artifact_registry.json                 # SHA-256 of every emitted artifact
  logs/<arm>_seed<k>_training_log.json          # full validation curve + exposure per checkpoint
  checkpoints/<arm>_seed<k>.pt                   # ~2.7 MB (Arm A) / ~4.3 MB (Arm B)
  figures/learning_dynamics.png
  figures/spatial_error_<arm>_seed<k>_stream<s>.png
  figures/temporal_diagnostic_<arm>_stream<s>.png
  diagnostics/<arm>_seed<k>_transitions.npz     # god's-eye sidecar (size in §9)
```

`online_selection_records.json` is the artifact that closes the v0.1 gap. It is **small, plain
JSON, and tracked in Git**, and contains for every (arm, seed): the complete validation curve
at all registered steps; the selected step; fixed-checkpoint metrics; the selection criterion
as executed; the stopping reason; the right-censoring flag; examples presented / generated /
distinct counts at every checkpoint; the checkpoint `state_dict` SHA-256; and all seeds and
pairing metadata. **It never lives only under a git-ignored path**, and the report links to it.

---

## 6. Tests required before any execution

All are engineering gates. None produces a scientific metric.

### 6.1 Inheritance and integrity

| Test | Asserts |
|---|---|
| `test_online_arm_v01_inheritance.py` | Re-reads `experiment/seed_world/{predictor,predictor_config,instinct,world}.py` and asserts every ported value agrees: sensor FOV/rays, latent dim, hidden sizes, loss weight, lr, weight decay, batch size, grad clip, action support, PSS/ADI formulas, `select_checkpoint` tie semantics. Asserts Arm A parameter count `676,352` |
| `test_online_artifacts.py` | Manifest hashes verify; the frozen manifest is binding on the run; the protocol file hash matches; the artifact registry covers every emitted file |
| Existing `v0_2/tests/*` | Must continue to pass unchanged — in particular `test_render.py`, `test_golden_fixture.py`, `test_physical_validity.py`, `test_policy.py`, `test_stage_b_*` |

### 6.2 Stream, pairing, and determinism

| Test | Asserts |
|---|---|
| `test_online_policy_stream.py` | Per-stream RNG is seeded from `(policy_seed_base, stream_id)` only; the command sequence is reproducible; the policy consumes no pose, percept, collision, or world argument |
| `test_online_streams.py` | Paired attempted commands and paired headings across arms; realized divergence occurs and is recorded; stream state persists across updates; no reset in the candidate design |
| `test_online_vectorization_parity.py` | Batched raycast ≡ `cast_eye`; `render_many` ≡ `render`; any vectorized collision ≡ the scalar reference; `encode_batch` vs `encode` within the stated tolerance (R1) |

### 6.3 Accounting, leakage, and figures

| Test | Asserts |
|---|---|
| `test_online_exposure.py` | The accounting identities of §5.1 hold at every step; the exact formal arithmetic holds at steps 1 and 1,000; replay ratio and observed reuse are zero |
| `test_online_leakage.py` | The model-facing payload contains only `(z…, action, z_next…)`; the diagnostic loader exposes no model-facing API; no pose, layout id, regime label, entity id, collision flag, or future observation reaches any tensor entering the network or the policy |
| Figure regeneration | Figures regenerate byte-identically from the same logged results, with no manual step |

---

## 7. The smoke test — designed here, **not executed**

A **minimal, non-scientific** engineering validation. Its metrics may **never** be interpreted
scientifically, included in formal aggregate results, or merged with formal experimental runs.
Its outputs are written to a clearly separated directory
(`v0_2/experiments/online_random_walk_bridge_v1/_smoke/`) that is excluded from the formal
artifact registry.

Proposed scale: **8 streams × 12 optimizer steps × 2 arms × 1 seed**, 2 train layouts,
1 validation layout, batch size 8, validation every 4 steps. Small enough to run on CPU in
minutes; large enough to exercise every path.

| # | Check | Pass condition |
|---|---|---|
| S1 | Online trajectory generation | Attempted commands are produced during the loop; no pre-generated corpus is read |
| S2 | Seed determinism | Two runs with identical seeds produce identical command streams, poses, latent hashes, and weights |
| S3 | Persistent stream continuity | `pose_t+1` of update *k* equals `pose_t` of update *k+1* for every stream; RNG state advances exactly one draw-pair per stream per update |
| S4 | Paired exogenous attempted-action streams | Arm A and Arm B command and heading sequences identical for all steps |
| S5 | Jointly valid initial poses | Every start pose satisfies `is_valid_center(world, x, y, 0.5)`; the acceptance fraction is recorded per layout |
| S6 | Expected point-versus-disc realized divergence | At least one stream diverges; the divergence step and cause (collision / slide) are logged; divergence is **never** treated as an error |
| S7 | Valid poses, collision handling, tangential sliding | Every realized pose is body-valid for its arm; collisions and slides are counted; the disc invariants in `swept_disc_move` hold |
| S8 | Fresh-transition accounting and latent caching | `examples == generated == distinct == batch × step`; cached `z_t` equals a recomputed `z_t` bit-for-bit |
| S9 | Distinct-transition identity | All transition identities unique; identity is a hash over `(arm, layout, stream, step, pose_t, pose_t1, action)` |
| S10 | Predictor forward and backward pass | Finite loss and gradients for both arms; grad-clip applied; optimizer step changes weights |
| S11 | Artifact schema | Every artifact of §5.2 is written and validates against its schema |
| S12 | Selection-record generation | `online_selection_records.json` is produced, complete, and contains the full curve and stopping reason |
| S13 | Deterministic figure regeneration | All three figure families regenerate identically from the logs |
| S14 | No god's-eye leakage | `test_online_leakage.py` passes against the smoke artifacts |
| S15 | Both entry points | `run_online_bridge.py` runs the v0.1-derived and v0.2 arms end to end |
| S16 | **Throughput measurement** | Wall-clock per update, broken down into policy / collision / raycast / render / preprocess / encode / optimizer, for both arms — the input to the resource decision in §9 |

**The smoke test is not run during the design task, and must not be run until a separate
authorization exists.**

---

## 8. Implementation risks

| # | Risk | Impact | Mitigation |
|---|---|---|---|
| **R1** | **Batched DINOv2 inference may not be bit-identical to per-image inference.** `encoder.encode` currently processes one image; batched kernels can differ in the last bits | The frozen latent space is the shared measurement instrument; a silent numerical shift would affect both arms but is still a provenance break | Measure the discrepancy in the smoke test; register an explicit tolerance in the manifest; pin the chunk size and record it; if the discrepancy exceeds tolerance, fall back to a fixed chunk size that reproduces `encode` and pay the cost |
| **R2** | **Preprocessing throughput is the likely dominant cost.** `BitImageProcessor` resizes each 64×224 strip so its shortest edge is 256 (→ 256×896, bicubic) then centre-crops 224×224. At 512 images per update × 1,000 updates that is 512,000 resizes per Arm B run | Could dominate wall-clock, plausibly by an order of magnitude over the GPU forward pass | Measure first (S16). Mitigations, in order of preference: batch the processor call; run preprocessing in a worker pool; only as a last resort replace the resize with a verified-equivalent tensor op — which requires a bit-identity proof against `verify_processor`'s constants |
| **R3** | **Python-loop raycasting** (`cast_eye` loops over 77 rays) is far too slow at 39,424 rays per update | Makes the candidate infeasible without work | Batched solve; parity test against `cast_eye` (§6.2) |
| **R4** | **Vectorizing collision changes physics silently** | Would invalidate the point-vs-disc comparison at its core | Bit-identity parity test against the current scalar implementations; if parity cannot be achieved, keep the scalar path |
| **R5** | **Layout imbalance** — `256 / 6 = 42.67` streams per training layout under the current split | An uncontrolled imbalance in the training distribution | **Resolved**: protocol §18-A/B — 32 training layouts x exactly 8 streams = 256, perfectly balanced. Per-layout stream counts are still reported |
| **R6** | **Cross-tree drift for Arm A** — the ported v0.1 semantics could diverge from `experiment/seed_world/` over time | Arm A would silently stop being "v0.1-derived" | `test_online_arm_v01_inheritance.py` re-reads the v0.1 sources on every test run |
| **R7** | **Diagnostic-log size** grows with `256,000 × fields × runs` | Repository bloat | Sidecars as compressed `float32` `.npz`; commit hashes and the small selection record, not the bulk logs (protocol §14) |
| **R8** | **Colab session limits** — a multi-hour run may exceed a free session | Lost runs | Per-arm, per-seed runs are independent; checkpoint the exposure state; run one (arm, seed) per session |
| **R9** | **Non-determinism from GPU nondeterministic kernels** | Reproducibility claim weakens | Claim determinism **within a pinned stack and device class only**, as `pipeline.build_perception_pipeline_manifest` already does; record the device in provenance; pin torch threads as Stage B does |
| **R10** | **Silent substitution of the replay fallback** if the candidate proves too slow | Would change the meaning of "online" without a record | Draft §8.5 forbids it without a protocol re-version; `online_exposure` asserts the zero-replay identities so a buffer cannot appear silently |

---

## 9. Estimated resource requirements

**All figures below are estimates for planning only.** Nothing was executed. The smoke test
(S16) exists precisely to replace these with measurements before any resource commitment.

### 9.1 Per-update work

| Quantity | Arm A (point, 1 eye, 64 rays) | Arm B (disc, 2 eyes, 77 rays) |
|---|---:|---:|
| Policy draws | 256 | 256 |
| Collision resolutions | 256 (point slide) | 256 (swept disc) |
| Ray casts | 16,384 | 39,424 |
| Strip renders | 256 | 512 |
| Encoder forwards | 256 | 512 |
| Optimizer step | 1 (batch 256 × 384) | 1 (batch 256 × 768) |

### 9.2 Per-run totals at the 1,000-step ceiling

| Quantity | Arm A | Arm B |
|---|---:|---:|
| Fresh transitions | 256,000 | 256,000 |
| Encoder forwards | 256,000 | 512,000 |
| Ray casts | 16.4 M | 39.4 M |
| Strip renders | 256,000 | 512,000 |

### 9.3 Time estimates

| Component | Basis | Arm A / run | Arm B / run |
|---|---|---:|---:|
| DINOv2-small forward | ~400 img/s (T4-class, fp32) — **estimate** | ~11 min | ~21 min |
| DINOv2-small forward | ~1,200 img/s (A100-class) — **estimate** | ~4 min | ~7 min |
| Preprocessing (R2) | 1–3 ms/image, single-threaded — **estimate** | 4–13 min | 9–26 min |
| Vectorized raycast + render | dominated by NumPy; **estimate** | 1–3 min | 2–6 min |
| Collision (scalar) | 256 calls/update; **estimate** | ~1 min | ~1–2 min |
| Optimizer | 1,000 tiny CPU/GPU steps | < 1 min | < 1 min |
| **Per-run total (T4-class, unoptimized preprocessing)** | | **~20–30 min** | **~35–55 min** |

With **3 seeds × 2 arms** and per-run stream regeneration (protocol §18-L: each replicate has its own deterministic experience, so streams are regenerated per replicate):
**≈ 3–4 GPU-hours** on a T4-class device, **≈ 1–1.5 hours** on an A100-class device. If human
decision L instead reuses one generated stream per arm across seeds, the generation cost falls
by roughly ⅔ (to ≈ 1–1.5 T4-hours) but the online claim must be reworded for seeds 2 and 3.

### 9.4 Memory

| Item | Estimate |
|---|---:|
| Encoder input batch, 512 × 3 × 224 × 224 float32 | ≈ 308 MB (chunk to 4 × 128 → ≈ 77 MB) |
| DINOv2-small weights + activations | < 2 GB |
| Training batch, 256 × 768 float32 (×3 tensors) | < 3 MB |
| Stream state (256 poses, RNGs, cached latents 256 × 768) | < 5 MB |
| **Peak GPU** | **well inside 16 GB with chunking** |
| CPU (world simulation, segment arrays, strips) | < 1 GB |

### 9.5 Storage

| Artifact | Estimate |
|---|---:|
| Checkpoints (6) | ≈ 21 MB (2.7 MB Arm A, 4.3 MB Arm B) — comparable to the 25 MB already committed for Stage B v2 |
| Diagnostic sidecars (6 × 256,000 × ~20 float32) | ≈ 120 MB uncompressed, ≈ 40–70 MB compressed — **candidate for out-of-Git storage with committed hashes** |
| Validation latent caches | ≈ 3,200 × 768 × 4 ≈ 10 MB per arm — regenerable; not committed |
| Selection records, manifests, logs, metrics | < 5 MB — **committed** |
| Figures | < 10 MB — committed |

### 9.6 Local smoke-test requirements

CPU only, no GPU: 8 streams × 12 steps × 2 arms ≈ **a few minutes**, < 1 GB RAM, < 50 MB
scratch. The frozen DINOv2-small weights must be available locally, or the smoke test runs
against the stub-encoder seam already used by `v0_2/tests` (in which case S8's latent-identity
check still holds and the throughput measurement S16 is skipped and reported as skipped).

---

## 10. Later Colab execution path

**Not executed, not opened, and not generated in this task.** For a subsequent, separately
authorized task:

1. Freeze the protocol and the experiment manifest in one commit (no metric exists yet).
2. Run the smoke test locally under its own authorization; record its result; keep it out of
   the formal artifacts.
3. Only then, on Colab: clone the repository at the freeze commit, verify `param_sha256` for
   the frozen encoder and the perception-pipeline manifest, and run one `(arm, seed)` per
   session via `python tools/run_online_bridge.py run --arm <A|B> --seed <k>
   --freeze-commit <sha>`.
4. Copy the emitted artifacts back into the repository, regenerate figures deterministically,
   render the report, build the artifact registry, and commit.

The existing notebooks under `experiment/colab/` are **historical artifacts**; they are not
opened, modified, or reused, and no new notebook was created *by this plan*.

**Superseded 2026-08-01 by §14.** A Colab runner now exists at
[`../notebooks/swm_online_random_walk_bridge_v1_colab.ipynb`](../notebooks/swm_online_random_walk_bridge_v1_colab.ipynb),
and the one-session-per-job workflow above is superseded by the **resumable ten-job
campaign**. Step 3 anticipated a `run --arm … --seed … --freeze-commit …` interface; the real
interface is `formal --arm … --replicate … --out-dir …` for a single job and `campaign
--campaign-dir …` for all ten. §14 is authoritative.

---

## 11. Unresolved technical questions

1. Can `encode_batch` be made bit-identical to `encode`, and at which chunk size? (R1)
2. What is the true preprocessing throughput, and does it force a preprocessing redesign? (R2)
3. Can the swept-disc contact solve be vectorized across segments with exact parity? (R4)
4. Is a scalar Python collision loop of 256 calls/update fast enough to leave R4 unaddressed?
5. **Resolved** by protocol §18-A/B: 32 training layouts × exactly 8 streams = 256, perfectly
   balanced. No imbalance remains to tolerate.
6. Should the diagnostic sidecars be committed, or stored externally with committed hashes?
   (protocol §18-J allows either; §13.6 records the delivered choice)
7. **Resolved** by protocol §18-L: each replicate has its own deterministic training
   experience, so streams are regenerated per replicate and every formal run is genuinely
   online.

## 12. Scientific decisions — all resolved

The twelve decisions this plan previously listed as open are **resolved and binding** in
[`V0_2_ONLINE_RANDOM_WALK_PROTOCOL.md`](V0_2_ONLINE_RANDOM_WALK_PROTOCOL.md) §18: layout bank
and roles (A); training layout distribution (B); validation bank (C); replicates and seed
derivation (D); training duration and selection, with **no early stopping** (E); **no common
competence coordinate** (F); exactly two arms (G); no stream resets (H); fixed-exposure
checkpoints (I); artifact storage (J); Drive recovery deferred (K); per-replicate experience
(L).

**No implementation hard-codes a value that the protocol owns.** Every registered quantity is
read from the frozen experiment manifest, so a runtime argument cannot silently execute a
different protocol — the discipline `stage_b_v2.run` already enforces for its registered
schedule and budget.

---

## 13. What was actually built (2026-08-01)

Authoritative for the delivered state. Sections 1–12 are the pre-implementation plan; where
they disagree with this section or with the frozen protocol, this section and the protocol
win.

### 13.1 Status

| Item | Status |
|---|---|
| Protocol | **Frozen / registered** 2026-08-01, `swm-orw-1.0`, SHA-256 `44f83b0f…f5f5f21`, recorded in `online_protocol_registry.json` |
| Test baseline | **Restored.** v0.1 suite green; v0.2 suite green (§13.5) |
| Infrastructure | **Implemented** (§13.2) |
| Non-scientific smoke test | **Executed locally with the real guarded encoder** (§13.6) |
| 256-stream feasibility check | **Executed** for both arms (§13.7) |
| Formal experiment | **NOT run.** Requires a separate authorization |
| Google Colab | **Not used.** No notebook opened, modified, generated, or executed |
| Sealed confirmatory data | **Not inspected.** Registered by id/role/seed/hash only |

### 13.2 Delivered modules

Common orchestration layer (`v0_2/seed_world/`):

| Module | Owns |
|---|---|
| `online_config.py` | every registered value; asserts the registered arithmetic at import |
| `online_seeds.py` | stable namespaced SHA-256 seed derivation and the resolved mapping |
| `online_layouts.py` | the 48-layout bank, three roles, Stage-A disjointness, confirmatory sealing |
| `online_streams.py` | persistent stream state, paired exogenous commands, jointly valid starts, the single advance |
| `online_exposure.py` | exposure accounting and the registered invariants (**no stopping rule**) |
| `online_records.py` | evaluation, selection, the durable selection record, sidecars, deterministic serialization |
| `online_figures.py` | the three required figure families, deterministic |
| `online_run.py` | run config, formal guard, layout context, validation bank, freeze, `run_one` |
| `tools/run_online_bridge.py` | `verify` / `dry-run` / `smoke` / `capacity` / `formal` (refused) |

Arm adapters (`online_arms.py`) own **only** the package-specific parts: body and pose
validity, movement realization, collision and sliding, perception, latent targets, action
representation, predictor, loss, and evaluation baselines. Nothing normalizes a scientific
difference away, and no geometry, perception, encoding, collision, predictor, loss, or metric
is re-implemented — `collision`, `binocular`, `render`, `encoder`, `pipeline`, `policy`, and
`stage_b_model` are reused as they stand.

The single genuinely new numeric path is `online_arms.point_slide_move`, which reproduces
`experiment/seed_world/world.py:slide_move` (advance to `dist − eps`, project onto the hit
edge's **tangent**, at most 8 iterations, `clearance = 1e-6`). It is deliberately *not* merged
with `collision.swept_disc_move`, which removes the into-surface **normal** component against a
radius-`R` capsule: that difference is the experiment.

Additive, non-breaking change to existing code: `encoder.DINOv2Encoder.encode_batch`
(`encode` untouched), used only when its equivalence to `encode` has been **measured** in the
same run (§13.6).

### 13.3 The one defect found, and its fix

The 256-stream feasibility check across the full 32-layout bank raised
`invalid realized pose for v02_binocular on orw_layout_022`. Diagnosis: the disc had come to
rest at clearance `0.5000009999999994`, i.e. `9.9999999936e-07` above its radius — a fraction
of a ULP below the `r + CONTACT_EPS` **spawn** threshold, but comfortably inside the
`r − CONTACT_EPS` invariant that `collision.swept_disc_move` actually asserts. The frozen
physics was correct; the new post-move check was using the wrong predicate.

Fixed at the real cause by splitting the two predicates rather than loosening either:
`is_valid_pose` remains the strict **spawn** predicate used for jointly valid starting poses,
and a new `is_valid_realized_pose` asserts exactly the invariant each arm's own authoritative
solver guarantees. No collision semantics changed, and a regression test
(`test_realized_pose_validity_uses_the_movers_own_invariant`) pins the resting-contact case.

### 13.4 Formal-execution guard

`RunConfig.mode` defaults to `smoke`. `guard_formal` refuses a formal run unless **all** of:
the exact confirmation token; a supplied protocol SHA-256 equal to the registered one; the
on-disk protocol still matching its integrity record; and a run configuration that is exactly
the registered formal shape. The `formal` subcommand refuses even when the guard passes. Tests
assert every refusal path, that the default mode is never formal, and that the token appears
in no non-formal code path.

### 13.5 Test results

| Command | Result |
|---|---|
| `python -m pytest experiment/tests -q` | **300 passed, 1 skipped** |
| `cd v0_2 && python -m pytest -q -m "not slow"` | **211 passed, 10 deselected** |
| `cd v0_2 && python -m pytest tests/test_online_bridge.py tests/test_online_artifacts.py -q` | **50 passed** |

The 50 new tests cover every item the authorization lists: seed stability and the AST-level
prohibition on `hash()`; different experience per replicate; identical paired commands and
identical headings across arms; command-generator exogeneity; stream continuity and balance;
jointly valid and deterministic initial poses; realized point-vs-disc divergence; pose validity
after every move; collision and tangential sliding; no resets; unique paired and arm-specific
identities; exact fresh-transition accounting with zero replay; the formal arithmetic at steps
1 and 1,000; validation reuse, pairing, and seed isolation; latent-cache exactness; predictor
forward/backward and finiteness; model-facing/diagnostic separation and leakage;
selection-record completeness; exact-tie and step-0 selection; the boundary-censoring flag;
deterministic JSON and byte-identical figure regeneration; the formal guard; and both arm
entry points.

### 13.6 Smoke test (non-scientific)

Configuration: 4 train / 2 validation layouts, 2 streams per training layout (8 streams,
batch 8), 8 optimizer updates, validation every 4 steps, 6 validation transitions per arm,
one replicate, both arms. Its own directory
(`v0_2/experiments/online_random_walk_bridge_v1/_smoke/`), its own sizes, and its own IDs.
Sealed confirmatory layouts were never touched.

The **real guarded `DINOv2Encoder`** was used; its committed `param_sha256`
(`00d67c46…52409a4`) was verified before any inference. `encode_batch` was measured against
per-image `encode` in the same run: `max_abs_delta = 0.0`, so batching was enabled **on
evidence**, not on faith.

Engineering outcomes: both arms completed the full registered step allocation with
`run_status = complete`; exposure was exact at every step with `replay_ratio = 0` and
`observed_reuse = 0`; attempted distance was **identical** across arms (pairing) while realized
distance and collision counts **differed** (the expected morphology consequence); all three
figure families were produced; and the selection records are complete and marked
`non_scientific_smoke`.

Determinism: two independent smoke runs produced **byte-identical figures** and identical
layout/validation manifests, validation curves, initial-state hashes, checkpoint hashes,
selected steps, and every exposure counter. The only differences were wall-clock timings and
the timestamped experiment-manifest hash, which are not reproducible by construction. Recorded
in `_smoke/smoke_determinism_check.json`.

**No smoke value is interpreted here or anywhere else, and no arm is described as performing
better than the other.**

### 13.7 256-stream feasibility (measured)

Full registered stream shape: **256 persistent streams over 32 training-role layouts, exactly
8 per layout, balanced**; one generated batch; one predictor forward and backward pass. Both
arms. Exposure after one update was exactly 256/256/256 with zero replay; losses and gradients
finite; parameter counts asserted (676,352 / 1,069,952).

| Measurement (this machine: CPU-only, torch 2.12.0+cpu, no CUDA) | Arm A (v0.1-derived) | Arm B (v0.2 binocular) |
|---|---:|---:|
| Stream build + first encode (256 / 512 strips) | 25.7 s | 51.0 s |
| One update: simulate + encode | 23.9 s | 52.6 s |
| One predictor forward + backward | 0.018 s | 0.033 s |
| Peak traced host memory (Python allocations only — a lower bound; excludes torch arenas) | 19.0 MB | 34.9 MB |
| Peak GPU memory | n/a (no CUDA) | n/a (no CUDA) |

The measurement confirms the plan's central resource finding and sharpens it: **the encoder
path dominates entirely** — Arm B's per-update cost is about 2.2 times Arm A's, tracking the
512-vs-256 strip ratio, while the optimizer step is roughly 0.1% of the budget. Extrapolated
naively, 1,000 updates would be about 6.6 CPU-hours (Arm A) and about 14.6 CPU-hours (Arm B)
**per run** on this stack. A formal run of 5 replicates × 2 arms is therefore **not viable on
CPU** and requires GPU execution under its own separate authorization. Risks R1 (batch
equivalence) and R2 (preprocessing throughput) are now measured rather than estimated: R1 is
exactly zero on this stack; R2 is confirmed as the dominant cost.

### 13.8 Artifact retention

Tracked in Git: the protocol, the protocol integrity record, all manifests, the resolved seed
mapping, the complete validation curves, exposure at every checkpoint, fixed-exposure metrics,
selection records, completion/invalidation reasons, boundary-censoring status, checkpoint
SHA-256 values, the determinism record, the deterministic figures, the figure hashes, and the
artifact registry.

Not tracked, by the established artifact-size policy: the smoke `checkpoints/` and raw
per-transition `diagnostics/` sidecars (about 6.7 MB of regenerable engineering byproduct).
They are `.gitignore`d and their identities remain auditable through the committed artifact
registry and the per-run checkpoint SHA-256 in each selection record.

### 13.9 Remaining blockers and open items

1. **GPU execution is required for the formal run** (§13.7). Not a defect; a resource fact.
2. **Real-encoder batch equivalence is verified only on this CPU stack.** The runner
   re-measures it at the start of every run and enables batching only when the measurement
   passes, so a GPU stack that differs will fall back automatically — but the GPU number is
   not yet known.
3. Vectorizing the raycast/render inner loops (plan §4.4) was **not** undertaken: the
   measurement shows the encoder, not the Python geometry loops, is the bottleneck, so
   vectorizing them would not change the resource picture. Left as an available optimization.
4. **Formal execution requires a separate authorization** and has not been requested here.

---

## 14. Formal execution and the Colab campaign (2026-08-01, revised)

Supersedes the first version of this section, which recorded a blocker that no longer exists.

### 14.1 The blocker is removed

`RUNNER_COMMIT = 08f47632b1129cbb864012d847f4da37881d3151` implements the real formal
execution path. The earlier `formal` subcommand refused unconditionally after the guard and
accepted no `--arm`/`--replicate`; it now runs exactly one arm and one replicate through the
canonical `run_one`.

The **operational decision changed**: the previous restriction against launching all ten
formal runs from one place is revoked. A single authorization now drives the whole campaign.
This changes operations only — every scientific invariant listed in §9 of the protocol is
untouched.

### 14.2 The single formal job — `seed_world/online_formal.py`

```
python tools/run_online_bridge.py formal \
  --arm {v01_derived|v02_binocular} --replicate {0..4} \
  --out-dir <new-empty-dir> \
  --confirm <token> --protocol-sha256 <frozen-sha>
```

Enforced order: validate arm / replicate / out-dir → `guard_formal` **before any material
effect** → protocol and registry → the real hash-verified encoder → layouts and this arm's
frozen validation bank → freeze the manifest → `run_one` **exactly once** → artifacts →
existing validators → and only then `RUN_COMPLETE.json`.

The replicate is an **index into the registered list**; `online_seeds` derives its model,
policy and pose seeds and the resolved mapping is recorded. No flag exists that can change
steps, batch size, streams, layouts, replay, validation, selection, geometry, loss, or the
predictor — `test_the_formal_cli_exposes_no_scientific_knob` asserts the argparse surface.

`assert_reference_encoder` refuses anything that is not the frozen encoder. It guards against
accidental substitution of a stub; it is not, and does not claim to be, a defence against
in-process code that deliberately impersonates the encoder's identity.

### 14.3 The campaign — `seed_world/online_campaign.py`

```
python tools/run_online_bridge.py campaign \
  --campaign-dir <stable-dir> \
  --confirm <token> --protocol-sha256 <frozen-sha>
```

Ten jobs, derived from the registered configuration: five replicates × two arms,
**replicate-major with the arms paired**. Each runs in its **own process** through the same
canonical formal path. No confirmation is requested between successful jobs.

The campaign directory is keyed by protocol version, protocol hash and runner commit:

```
{DRIVE_ROOT}/formal_campaign/swm-orw-1.0_{sha8}_{commit7}/
  campaign_manifest.json      campaign_status.json      campaign.lock
  environment/<runtime-id>/
  engineering_smoke/<runtime-id>/both-arms/
  formal/replicate-N/<arm>/attempt-00K_<timestamp>/
```

Recovery rules, all tested:

* the directory is **reopenable**; an incompatible protocol, commit, or encoder identity is
  refused rather than merged;
* an attempt directory is **never** overwritten or reused;
* a job is complete only when its marker parses **and** the validators pass again — a
  directory, or even a marker, is never sufficient;
* an interrupted or corrupted attempt is **preserved as evidence** and marked
  `invalid_or_incomplete`; a retry uses a **new** attempt directory and the **same registered
  seed**;
* nothing ever resumes from a partial checkpoint;
* complete jobs are skipped; a complete campaign runs nothing;
* a failure stops every subsequent job, and the experiment is never adapted to make it pass;
* manifests and status use atomic write-plus-replace;
* a lease lock with a heartbeat prevents two concurrent campaigns, and a stale lease (a
  disconnected runtime) is taken over **without deleting evidence**.

The campaign index carries status, arm, replicate, attempt, paths, hashes, duration, memory,
selected checkpoint, validation and provenance — and never a shared score, a shared loss, or a
v0.1-versus-v0.2 conclusion.

### 14.4 Two defects found and fixed at their real cause

1. `online_records.assert_formal_index_clean` read `kind`/`mode` at the outer level of each run
   entry, but `build_selection_record` nests them under `content`. It therefore rejected every
   real record for the wrong reason and would never have caught an actual smoke record inside a
   formal index. It now reads both shapes.
2. `run_campaign` created the campaign directory and spawned the first job **before** checking
   authorization. `guard_formal` now runs first, before any material effect; a parametrized
   test asserts that an unauthorized campaign creates nothing at all.

### 14.5 The notebook

[`../notebooks/swm_online_random_walk_bridge_v1_colab.ipynb`](../notebooks/swm_online_random_walk_bridge_v1_colab.ipynb)
— 19 cells (10 markdown, 9 code), pinned to `RUNNER_COMMIT`, GPU accelerator, no outputs, no
execution counts, no widget state, no credentials.

Visible configuration is three values:

```python
RUN_MODE = "smoke_only"            # smoke_only | formal_campaign
FORMAL_CAMPAIGN_AUTHORIZED = False
DRIVE_ROOT = "/content/drive/MyDrive/SeedModel/online_random_walk_bridge_v1"
```

**`ARM` and `REPLICATE_ID` are gone.** They never belonged to the smoke test and must not be
chosen by hand for the campaign; the orchestrator derives the matrix.

`Run all` performs, in order: configuration → Drive → clone and pin → dependencies, GPU hard
stop and environment record → pre-flight → **one** smoke test covering **both arms** →
smoke verification (`GPU_SMOKE_OK`) → the campaign, if authorized → summary. There is no cell
edit, pause, or confirmation between jobs. The notebook is a thin wrapper: recovery lives in
the repository module, and a test asserts the notebook does not re-implement it.

Commands the notebook actually issues (argv lists, `subprocess`, never `shell=True`):

```
smoke   : python tools/run_online_bridge.py smoke --out-dir <SMOKE_DIR>/both-arms --encoder real
campaign: python tools/run_online_bridge.py campaign --campaign-dir <CAMPAIGN_DIR> \
              --confirm <token> --protocol-sha256 <frozen-sha>
```

### 14.6 Tests

`tests/test_online_formal_campaign.py` (47) and `tests/test_online_notebook.py` (26) cover
every item the authorization lists for the formal runner, the campaign and the notebook.

```
cd v0_2 && pytest -q -m "not slow"    -> 284 passed, 10 deselected
python -m pytest experiment/tests -q  -> 300 passed, 1 skipped
```

No formal run, no GPU smoke test, no real-encoder execution and no Colab session took place
while building this.

---

*Sections 1-12 are the pre-implementation plan as written before the freeze. Sections 13-14 are
authoritative for what was actually delivered. No formal experiment has been run.*
