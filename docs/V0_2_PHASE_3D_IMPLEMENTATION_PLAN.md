# V0.2 — Phase 3-D (dynamic-world discovery): **implementation plan**

## 1. Status and scope

**Status:** implementation plan for a **draft** protocol. **Date:** 2026-08-09.

**Governing protocol:** [`V0_2_PHASE_3D_DISCOVERY_PROTOCOL_DRAFT.md`](V0_2_PHASE_3D_DISCOVERY_PROTOCOL_DRAFT.md)
— **DRAFT — NOT FROZEN — NOT A PREREGISTRATION.** Nothing in this plan freezes a scientific
value, and nothing in it authorizes a discovery run. All eleven scientific decisions are
**candidates awaiting Pato's approval** (`phase3d_config.DECISION_KEYS`).

**Experiment id:** `phase_3d_discovery_v1` · **Protocol version:** `swm-p3d-0.1-draft`

This plan covers engineering only: what is built, in what order, with what interfaces, tested
how, packaged how, reconstructed how, and blocked by what. It owns no scientific parameter. Any
value the protocol owns is read from a hashed manifest at runtime and never from a CLI argument
— the discipline `stage_b_v2.run` and `online_run` already enforce.

**Phase 3-D is discovery, not confirmation.** No artifact this plan describes emits a verdict.

---

## 2. Modules

Under `v0_2/seed_world/`, plus the CLI entry point.

| Module | Role |
|---|---|
| `phase3d_config.py` | the one configuration; structural constants and the eleven candidate decisions |
| `phase3d_seeds.py` | namespaced SHA-256 derivation for the four RNG domains |
| `phase3d_layouts.py` | the Phase 3-D layout bank and its four-way split manifest; confirmatory sealing |
| `phase3d_dynamics.py` | the minimal autonomous-dynamics interface + one candidate implementation + `WORLD_DYNAMICS_MANIFEST` |
| `phase3d_world.py` | branch worlds — a collision world that excludes the perceptual object, and a per-step perception world that includes it |
| `phase3d_resets.py` | the manifest-driven periodic reset policy, reset RNG, jointly valid reset poses, reset accounting |
| `phase3d_rollout.py` | paired static/moving trajectory generation, transition and pair identities, god's-eye sidecar |
| `phase3d_checkpoints.py` | manifest-ordered `f_self` loader, SHA-256 and provenance verification, frozen-predictor enforcement |
| `phase3d_factorial.py` | the four-cell evaluator, deterministic action shuffling with permutation hashing, the three contrasts |
| `phase3d_coverage.py` | the calibration-only spatial-coverage audit and reset-interval recommendation |
| `phase3d_artifacts.py` | campaign index, artifact registration, export packaging, reconstruction and one-command validation |
| `phase3d_run.py` | orchestration, the engineering smoke, and the discovery guard |
| `tools/run_phase_3d.py` | the CLI entry point |

### 2.1 Current state in this repository

Stated so the plan is not read as a description of finished code. **The repository is
authoritative; the table below is a snapshot taken on 2026-08-09, and it goes stale by
design.**

| Module | State at snapshot |
|---|---|
| every module in the §2 table | present and covered by tests |
| `tools/run_phase_3d.py` | present — `verify`, `coverage-audit`, `dry-run`, `smoke`, `package`, `validate`, `discovery` |
| `v0_2/tests/test_phase3d_*.py` | present — `config_and_seeds`, `dynamics`, `pairing`, `checkpoints`, `factorial`, `smoke`, `coverage`, `artifacts`, `cli` |

Test state at the snapshot: v0.2 `500 passed`, against a pre-Phase-3-D baseline of
`294 passed`; v0.1 `300 passed, 1 skipped`, unchanged. No existing test was weakened.

Presence in the tree is not the gate, and neither is a green suite. A module counts as
delivered only when the corresponding row of §6 passes, and **the blockers of §12 are
unaffected by how much code exists or how many tests pass.** Green infrastructure is not a
reason to run a discovery campaign.

---

## 3. Dependencies

### 3.1 Reused unchanged (read-only input)

| Module | Reused for |
|---|---|
| `provenance.py` | `canonical_json`, `sha256_of`, `round_field` — the one hashing helper |
| `geometry.py` | `World`, `Polygon`, `segment_array()`, ray/segment math |
| `morphology.py` | `PRIMARY_MORPHOLOGY` — the single derivation path for the disc body and its two eyes |
| `pose.py` | `BodyPose`, body-frame → world eye placement |
| `collision.py` | `is_valid_center`, `swept_disc_move`, `swept_forward` — the **collision world** physics, unchanged |
| `raycasting.py`, `binocular.py` | per-eye casts and synchronized ordered `(left, right)` percepts |
| `render.py` | `HorizonRenderer` — the bit-exact v0.1 strip rasterizer; golden-tested, not touched |
| `encoder.py`, `encoder_guard.py` | frozen DINOv2-small, `param_sha256` verification, `encode_batch` |
| `pipeline.py` | `BinocularLatent`, `encode_binocular`, `renderer_for_world`, `build_perception_pipeline_manifest` |
| `policy.py` | `random_walk_action`, `POLICY_MANIFEST` — the frozen exogenous policy, unchanged |
| `layouts.py` | `generate_layout`, `BODY_RADIUS` — the layout-generation family reused with a **new** seed base and id namespace |
| `stage_b_model.py` | `BinocularResidualActionForwardModel`, `normalize_action`, `per_eye_cosine`, `per_eye_mse`, `pss`, `adi`, `state_dict_sha256`, `parameter_count` |
| `online_arms.py` | the binocular arm's `cosine_error_np` / `mse_np` — the authoritative `E` path (protocol draft §5) |
| `online_records.py` | the `evaluate_arm` idiom that defines `E_model`; the artifact-record shape |
| `online_layouts.py` | the sealing idiom for confirmatory layouts (identifier, role, seed, geometry hash only) |

**Nothing above is modified.** In particular `render.render`, `collision.swept_disc_move`,
`encoder.encode`, and `raycasting.cast_eye` are frozen numeric paths: any Phase 3-D need for a
batched variant is **additive**, and must be proven bit-identical to the reference by a parity
test before use.

### 3.2 Internal dependency graph

```
phase3d_config          (imports nothing from the phase)
  ├─ phase3d_seeds
  ├─ phase3d_layouts     ← seeds
  ├─ phase3d_dynamics    ← seeds
  ├─ phase3d_world       ← dynamics, geometry, collision
  ├─ phase3d_resets      ← seeds, geometry, collision
  ├─ phase3d_rollout     ← world, resets, seeds, policy, binocular, pipeline
  ├─ phase3d_checkpoints ← stage_b_model, provenance
  ├─ phase3d_factorial   ← rollout, checkpoints, seeds, online_arms/stage_b_model
  ├─ phase3d_coverage    ← rollout, resets            (calibration split only)
  ├─ phase3d_artifacts   ← config, provenance
  └─ phase3d_run         ← everything above
tools/run_phase_3d.py    ← phase3d_run
```

Two acyclicity rules, both testable:

1. `phase3d_config` imports nothing else from the phase, so a candidate value can never be set
   by a module that consumes it.
2. `phase3d_dynamics` and `phase3d_world` import **no** module that carries agent state, policy
   state, or a predictor. The autonomous process cannot condition on the agent because it has no
   symbol through which to do so.

---

## 4. Interfaces

### 4.1 CLI — `python tools/run_phase_3d.py <command>`

| Command | Behaviour |
|---|---|
| `smoke` | **Default.** The non-scientific engineering smoke. **Calibration layouts only** (`phase3d_config.SMOKE_ALLOWED_SPLITS == (SPLIT_CALIBRATION,)`). Tiny shape, both branches, all four cells, all artifacts, all validators. Every record carries `kind = "non_scientific_smoke"` and `SMOKE_MARKER`; none may be aggregated or interpreted, and none may enter a discovery index |
| `coverage-audit` | Runs `phase3d_coverage` on **calibration layouts only**. Emits contact fraction, realized/intended distance, interior coverage, and a reset-interval **recommendation**. Never touches discovery, validation, or confirmatory material, and never reads a residual |
| `dry-run` | Manifests, seed mapping, layout split, reset schedule, checkpoint index and the resolved run shape — **no rollout, no encoding, no evaluation**. The cheapest way to see exactly what a run would do |
| `validate --campaign-dir <dir>` | The **one command** that validates a campaign, including one reconstructed from its export packages (§11.3). Verifies `CAMPAIGN_INDEX.json` against every file's byte size and SHA-256, `SHA256SUMS.txt`, manifest hashes, provenance completeness, split legality, cell/contrast arithmetic, exposure and reset accounting, and package assignment |
| `package --campaign-dir <dir>` | Builds the export packages under the configured ceiling (§9). Fails **before** writing an oversized package |
| `discovery` | **Refuses to start.** It exists so a discovery run has exactly one named entry point that can be audited, and so the refusal is explicit rather than accidental (§12) |

The argparse surface exposes **no scientific knob**: no flag can change the movement law, the
velocity distribution, the boundary response, the object geometry, the reset interval, the
exposure, the layout counts, the checkpoint set, the shuffle construction, the splits, the
metric, or the predictor. A test asserts the surface, following
`test_the_formal_cli_exposes_no_scientific_knob`.

### 4.2 Module interfaces

Existing, in the repository today:

```python
# phase3d_config.py
candidate(key: str) -> Any
unresolved_decisions(approvals: Dict | None = None) -> List[str]
bridge_right_censoring(arm: str = ARM) -> Dict[str, Any]
registered_settings() -> Dict[str, Any]

# phase3d_seeds.py
seed_key(domain, *, split=None, layout_id=None, stream_id=None, block=None, extra=None) -> str
derive_seed(domain, **kw) -> int
rng(domain, **kw) -> np.random.Generator
derivation_rule() -> Dict[str, Any]
resolve_mapping(*, split, layout_ids, streams_per_layout, blocks=()) -> Dict[str, Any]
assert_domains_disjoint(*, split, layout_ids, streams_per_layout, blocks=()) -> Dict[str, Any]

# phase3d_resets.py
ResetPolicy(policy=POLICY_PERIODIC, interval=CANDIDATE_RESET_INTERVAL, approved=False)
  .is_reset_step(timestep) -> bool
  .reset_steps(n_transitions) -> Tuple[int, ...]
  .episode_index(timestep) -> int
  .manifest() -> {"content": ..., "manifest_sha256": ...}
  .from_manifest(manifest) -> ResetPolicy
sample_reset_pose(collision_world, rng, *, radius) -> (x, y, heading, n_proposals)
ResetEvent / ResetAccountant.assert_accounting(*, n_streams, n_transitions)
assert_no_transition_crosses_reset(policy, transitions) -> None
assert_branch_reset_parity(static_events, moving_events) -> Dict[str, Any]
```

The rest, also in the repository today:

```python
# phase3d_layouts.py
build_bank(sizes=None, *, seed_base=LAYOUT_SEED_BASE) -> List[Phase3DLayout]
assign_splits(sizes=None, *, split_seed=LAYOUT_SPLIT_SEED) -> Dict[str, str]
split_layout_ids(bank, split) -> List[str]
open_layout(bank, lid, *, allowed_splits=OPENABLE_SPLITS) -> Phase3DLayout  # refuses sealed
assert_split_requested_is_openable(split, allowed=OPENABLE_SPLITS) -> None
assert_disjoint_from_prior_banks(bank, ...) -> Dict[str, Any]   # by geometry hash, both banks
build_split_manifest(bank=None, ...) -> Dict[str, Any]          # schema phase3d-layout-split-1.0

# phase3d_dynamics.py
class AutonomousDynamics(ABC):
    def initialize(self, world, rng) -> Tuple[ObjectState, ...]   # the ONLY randomness
    def advance(self, state: ObjectState) -> ObjectState           # NO agent argument, by design
    def polygon(self, state) -> Polygon
    def manifest(self, *, approved=False) -> Dict[str, Any]        # WORLD_DYNAMICS_MANIFEST
    def trajectory(self, state, n_steps) -> List[ObjectState]
class ConstantVelocityReflecting(AutonomousDynamics): ...          # the one candidate
class StaticDynamics(AutonomousDynamics): ...                      # the explicit null law
ObjectState.as_record() / .as_exact_record() / .from_record()
reconstruct_trajectory(manifest, world, initial, n_steps) -> List[ObjectState]
assert_action_independence(dyn, world, seed, action_sequences, n_steps) -> Dict[str, Any]

# phase3d_world.py
BranchWorlds.build(*, layout_id, split, stream_id, collision_world, dynamics,
                   world_rng, world_seed) -> BranchWorlds
  .collision_world                       # excludes the perceptual object; branch-independent
  .perception_world(branch, step)        # includes it — opaque, raycastable, occluding
  .object_states(branch, step)           # static: the frozen counterfactual, never omitted
  .assert_object_absent_from_collision_world() / .assert_object_present_in_perception(...)
assert_initial_geometry_equal(static, moving) -> Dict[str, Any]
object_visibility(bw, branch, step, pose, morphology) -> Dict[str, Any]   # god's-eye only

# phase3d_rollout.py
roll_stream(*, layout, split, stream_id, branch, n_transitions,
            reset_policy, dynamics_factory, arm=None) -> StreamRollout
pair_stream(...) -> PairedStream                       # rolls BOTH branches independently
assert_branch_parity(static, moving) -> Dict[str, Any] # exact equality, no tolerance
pair_id(...) -> str                                    # no branch component exists
transition_id(*, pair, branch) -> str                  # branch encoded explicitly on the pair
encode_rollout(rollout, encoder, ...) -> ModelBatch    # the five predictor-visible fields only
assert_payload_clean(batch) -> None
assert_unique_transition_ids(streams) -> Dict[str, Any]
exposure_report(streams, *, reset_policy) -> Dict[str, Any]   # unit: evaluated transitions

# phase3d_checkpoints.py
expected_formal_entries(arm=ARM) -> List[CheckpointEntry]     # the five, identities preserved
build_checkpoint_manifest(entries, *, unused_entries=(), ...) -> Dict[str, Any]
assert_provenance_complete(entries, *, allow_fixtures=False) -> Dict[str, Any]
load_checkpoint(entry, root, *, verify_hash=True) -> FrozenPredictor
load_manifest_ordered(manifest, root, ...) -> List[FrozenPredictor]   # a LIST, in order
FrozenPredictor.predict / .fingerprint() / .assert_frozen() / .assert_unchanged()
assert_no_state_change(predictors, before) -> Dict[str, Any]
write_fixture_checkpoint(path, *, seed, latent_dim) -> Dict[str, Any]  # signed test fixture

# phase3d_factorial.py
per_transition_error(pred_lr, target_lr) -> np.ndarray         # E, imported from Stage B
assert_matched(static, moving, pair_ids, *, atol=0.0) -> Dict[str, Any]
permutation_from_seed(n, *, split, layout_id, block=None, allow_identity=False)
permutation_from_transition_ids(pair_ids, *, split, layout_id, block=None, ...)
reconstruct_permutation(record, pair_ids=()) -> np.ndarray     # verifies the recorded hash
evaluate_cells(predictor, *, static, moving, pair_ids, split, layout_id, ...) -> FactorialCells
contrasts(cell_means) -> Dict[str, float]                      # delta_self, delta_world, I
build_metrics_record(cells) -> Dict[str, Any]
assert_all_units_matched(cells) -> Dict[str, Any]

# phase3d_coverage.py
audit_coverage(*, split=SPLIT_CALIBRATION, reset_policy, ...) -> Dict[str, Any]  # refuses others
recommend_reset_interval(*, candidate_intervals, ...) -> Dict[str, Any]  # advisory, never a decision

# phase3d_artifacts.py
create_campaign_tree(root, ...) -> Dict[str, str]
build_campaign_index(root, ...) / write_campaign_index / write_sha256sums
assert_no_secrets(root, index) -> Dict[str, Any]
build_packages(root, *, max_bytes=EXPORT_MAX_BYTES_DEFAULT, ...) -> Dict[str, Any]
reconstruct_campaign(export_dir, dest) -> Dict[str, Any]
validate_campaign(root, *, strict=True) / validate_reconstructed(export_dir, dest, ...)

# phase3d_run.py
guard_discovery(config, *, confirm, approvals=None, manifest_hashes=None,
                checkpoint_entries=(), out_dir=None, requested_splits=()) -> Dict[str, Any]
run_smoke(root, config, encoder, *, session_id=None, ...) -> Dict[str, Any]
write_provenance(...) / write_summaries(...) / update_campaign_status(...)
```

The `AutonomousDynamics.advance` signature is load-bearing: it takes the object state and
nothing else. Independence of the autonomous process **in world coordinates** is a property of the
interface, not of a convention. Perceptual invariance to action is neither required nor
implied — the object's perceptual effect depends on agent pose, distance, occlusion, disparity,
view direction, and the action-produced change in viewpoint, and that is expected.

---

## 5. Manifest schemas

All from `phase3d_config`, all canonical-JSON hashed by `provenance.sha256_of` over `content`
with provenance excluded, floats rounded to 9 decimals — the idiom already used by the
morphology manifest.

| Schema constant | Version string | Content |
|---|---|---|
| `SCHEMA_WORLD_DYNAMICS` | `phase3d-world-dynamics-1.0` | Motion law, velocity distribution and bounds, update order, RNG stream and seed policy, collision and boundary response, object–object and object–agent rules, the matched static/dynamic counterfactual generator, and the approval status of each candidate it embodies |
| `SCHEMA_RESET_POLICY` | `phase3d-reset-policy-1.0` | Policy, interval, trigger rule, `transition_crosses_reset = false`, RNG domain, domains not consumed, branch/block/residual independence, pose-validity world, `is_a_sampling_intervention = true`, `is_not = [curiosity, planning, wall avoidance, a motivated agent policy]`, approval record. **Emitted today** by `ResetPolicy.manifest()` |
| `SCHEMA_LAYOUT_SPLIT` | `phase3d-layout-split-1.0` | Bank identity (`LAYOUT_ID_PREFIX`, `LAYOUT_SEED_BASE`, `LAYOUT_SPLIT_SEED`), per-layout id/role/seed/geometry hash, split sizes, disjointness proof against the Stage A and bridge banks. Confirmatory layouts appear by **identity only** |
| `SCHEMA_CHECKPOINTS` | `phase3d-f-self-checkpoints-1.0` | The **ordered** `f_self` list: arm, formal replicate, selected update, ceiling flag, artifact SHA-256, source campaign id and protocol version, provenance pointer — plus every **unused** checkpoint identity and the reason it was not evaluated |
| `SCHEMA_FACTORIAL_CELLS` | `phase3d-factorial-cells-1.0` | The four **raw** cells with `n_transitions`, branch, action condition, permutation hash, layout, split, checkpoint identity. Written **before** any contrast |
| `SCHEMA_FACTORIAL_METRICS` | `phase3d-factorial-metrics-1.0` | `delta_self`, `delta_world`, `I`, each with its formula string and its source cells. Never a single collapsed score |
| `SCHEMA_CAMPAIGN_INDEX` | `phase3d-campaign-index-1.0` | Every logical file: logical role, relative path, byte size, SHA-256, replicate, checkpoint identity where applicable, split, package assignment |
| `SCHEMA_CAMPAIGN_MANIFEST` | `phase3d-campaign-manifest-1.0` | `registered_settings()` plus code identity, environment, encoder identity, morphology hash, the four manifest hashes above, the resolved seed mapping, and the approvals record |
| `SCHEMA_CAMPAIGN_STATUS` | `phase3d-campaign-status-1.0` | Per-job status, attempt history, timings, validator outcomes. Atomic write-plus-replace |
| `SCHEMA_INTEGRITY_REPORT` | `phase3d-integrity-report-1.0` | Every check run and its outcome; the artifact `validate` reads first |
| `SCHEMA_COVERAGE_AUDIT` | `phase3d-coverage-audit-1.0` | Calibration-only coverage measurements and the reset-interval recommendation, with the split it ran on recorded so it can be refused if it is ever not `calibration` |

---

## 6. Test plan

All are engineering gates. **None produces a scientific metric**, and none may be run on
discovery, validation, or confirmatory material.

### 6.1 Configuration and approvals

| Test | Asserts |
|---|---|
| `test_phase3d_config` | The structural arithmetic `_validate()` already asserts, plus: no candidate is `APPROVED` in the repository; `unresolved_decisions()` returns all eleven keys with no approvals record; a bare `True` approval does **not** resolve a decision; `SPLIT_CONFIRMATORY not in OPENABLE_SPLITS`; `SMOKE_ALLOWED_SPLITS == (SPLIT_CALIBRATION,)`; `PREDICTOR_VISIBLE_FIELDS` and `SIDECAR_ONLY_FIELDS` are disjoint; `bridge_right_censoring()["n_at_ceiling"] == 3` |
| `test_phase3d_no_budget_inheritance` | No module references 1,000 as a training budget; the exposure unit is `evaluated_transitions`; no optimizer, scheduler, or loss is constructed anywhere in the evaluation path |

### 6.2 Seeds and independence

| Test | Asserts |
|---|---|
| `test_phase3d_seeds` | Stability across processes; AST-level prohibition on Python `hash()`; `derive_seed` **raises** on a forbidden key component; `seed_key` has no `branch` parameter; `policy`/`reset`/`world` are block-independent; `world` does not depend on the policy seed; `shuffle` depends on neither; `resolve_mapping` refuses the confirmatory split; `assert_domains_disjoint` passes on the candidate run shape |

### 6.3 World, dynamics, and branch pairing

| Test | Asserts |
|---|---|
| `test_phase3d_dynamics` | `step` takes no agent argument; the module imports nothing carrying agent state; an autonomous trajectory is bit-identical under two different policy seeds; reflection keeps the object inside the arena; the `WORLD_DYNAMICS_MANIFEST` hash is stable and covers every candidate |
| `test_phase3d_world` | The collision world **excludes** the perceptual object and is identical in both branches; the perception world **includes** it in both branches; the object is opaque, occludes, changes ranges, can enter/leave visibility, and is **never omitted** from the static branch's rendering; the object never appears in any collision query |
| `test_phase3d_rollout_pairing` | Agent trajectory **bit-identical** across branches (exact equality, no tolerance); identical initial pose, intended actions, action sequence, layout, reset schedule, reset triggers, sampled reset poses, and poses before and after every reset; transition identities share a core and encode the branch **explicitly**; percepts differ (otherwise the intervention did nothing) |
| `test_phase3d_resets` | Already-implementable today: timing reads the timestep only; the reset RNG is the `reset` domain; no transition crosses a reset; accounting is exact; `assert_branch_reset_parity` passes; the manifest hash round-trips; a reset recorded at an unscheduled timestep raises |

### 6.4 Checkpoints

| Test | Asserts |
|---|---|
| `test_phase3d_checkpoints` | Manifest **ordering** is honoured and no checkpoint is discovered by globbing; a SHA-256 mismatch is a hard failure, never a warning; incomplete provenance refuses the load; after load every parameter has `requires_grad = False` and the module is in `eval()`; weights are bit-identical before and after an evaluation pass; checkpoint identity appears in every emitted record; unused checkpoint identities survive in provenance |

### 6.5 Factorial and metric provenance

| Test | Asserts |
|---|---|
| `test_phase3d_factorial` | All four raw cells are persisted **before** any contrast is computed; `n_transitions` is equal across the four cells of a reporting unit; the three contrast formulas evaluate exactly as `CONTRAST_FORMULAS` states; no code path produces a single collapsed score |
| `test_phase3d_metric_provenance` | `E` equals `nanmean(0.5 * (per_eye_cosine_left + per_eye_cosine_right))` for the same inputs `online_records.evaluate_arm` would produce — a value-for-value cross-check against the committed executable path, in the idiom of `test_stage_b_inheritance.py` |
| `test_phase3d_shuffle` | Determinism; the **same** permutation on both branches of a matched pair; the permutation hash is recorded; identity permutations are rejected and the deterministic correction is recorded; the shuffle consumes no `policy`/`reset`/`world` draw (RNG states compared before and after); original and shuffled action identities are preserved in the sidecar |

### 6.6 Separation, splits, and leakage

| Test | Asserts |
|---|---|
| `test_phase3d_leakage` | The model-facing payload contains exactly `PREDICTOR_VISIBLE_FIELDS`; no sidecar field reaches a tensor, a batch, a predictor config, a normalization, the permutation (beyond immutable transition identity), or checkpoint selection; regime and branch labels never reach the agent |
| `test_phase3d_splits` | The smoke touches calibration layouts only; the coverage audit refuses any non-calibration split; confirmatory geometry is never materialized, rendered, encoded, or evaluated; the bank is geometry-hash-disjoint from the Stage A and bridge banks |

### 6.7 Artifacts, packaging, and the guard

| Test | Asserts |
|---|---|
| `test_phase3d_artifacts` | Index completeness (every logical file, with role/path/size/SHA-256/replicate/checkpoint/split/package); exactly one `audit_bundle.zip`; no logical artifact in two ZIPs; no `(1)`-style suffix; deterministic JSON; a campaign reconstructed from its packages validates with the one command |
| `test_phase3d_packaging_ceiling` | An oversized package fails **before** it is written; the ceiling is configurable within `[EXPORT_MAX_BYTES_MIN, EXPORT_MAX_BYTES_MAX]`; heavy artifacts are separated by replicate from the beginning |
| `test_phase3d_guard` | `discovery` refuses; the default mode is `smoke`; `DISCOVERY_CONFIRMATION_TOKEN` appears in no non-discovery code path; each blocker of §12 independently refuses; an unauthorized invocation creates **nothing at all** — the defect already found and fixed in `run_campaign` (online implementation plan §14.4) is not reintroduced |
| `test_phase3d_no_secrets` | No credential, token, machine secret, or private absolute path appears in any emitted artifact |

### 6.8 Regression

The existing v0.1 and v0.2 suites must continue to pass **unchanged** — in particular
`test_render.py`, `test_golden_fixture.py`, `test_physical_validity.py`, `test_policy.py`,
`test_stage_b_*`, `test_online_*`. Phase 3-D adds modules; it does not modify frozen numeric
paths.

---

## 7. Build order

Cheapest decisive check first, and nothing built to dissect a signal not yet known to exist.

| # | Step | Gate before moving on |
|---|---|---|
| 1 | `phase3d_config` | Structural arithmetic asserts at import; no candidate approved in the repository |
| 2 | `phase3d_seeds` | Independence and dependency-refusal tests |
| 3 | `phase3d_resets` | Timing, accounting, branch parity, manifest round-trip |
| 4 | `phase3d_layouts` | Bank generates deterministically; four-way split; confirmatory sealed; geometry-hash disjointness proven |
| 5 | `phase3d_dynamics` | `step` has no agent argument; manifest hashes; world/policy RNG independence asserted |
| 6 | `phase3d_world` | Collision world excludes the object; perception world includes it in **both** branches |
| 7 | `phase3d_rollout` | **Bit-identical agent trajectory across branches**, exact equality. This is the gate the whole design rests on |
| 8 | `phase3d_checkpoints` | Loader contract against **signed fixtures** only (§13.3) |
| 9 | `phase3d_factorial` | Raw cells before contrasts; metric provenance cross-check; shuffle properties |
| 10 | `phase3d_coverage` | Calibration-only; recommendation emitted; refuses every other split |
| 11 | `phase3d_artifacts` | Index, packaging, reconstruction, one-command validation |
| 12 | `phase3d_run` + `tools/run_phase_3d.py` | `smoke` runs end to end on calibration layouts; `discovery` refuses |

Step 7 is the pivot. If the paired trajectory is not bit-identical, `Δ_world` is not measuring
what it claims to measure, and no later module is worth building until it is.

---

## 8. Artifact tree

```
phase_3d_campaign/
├── CAMPAIGN_INDEX.json
├── campaign_manifest.json
├── campaign_status.json
├── SHA256SUMS.txt
├── provenance/{protocol,code_identity,environment,encoder,morphology,f_self_checkpoints,world_dynamics}/
├── engineering/smoke/
├── discovery/replicate-00/{checkpoint-index.json,static/,moving/,factorial_cells.json,factorial_metrics.json}
└── summaries/{integrity_report.json,metrics_long.csv,factorial_cells.csv,factorial_comparison.csv,checkpoint_by_condition.csv,exposure_and_coverage.csv,resets.csv,figures/}
└── export/{audit_bundle.zip,discovery_replicate-00.zip,...}
```

Notes on the shape:

- `discovery/replicate-NN/` is one **checkpoint block** — the phase's replicate unit — and
  carries its own `checkpoint-index.json`, its `static/` and `moving/` payloads, its four raw
  cells, and only then its derived metrics.
- `engineering/smoke/` is structurally separate and is excluded from every discovery index.
  A smoke record can never be mistaken for a discovery record: it carries `SMOKE_RECORD_KIND`
  and `SMOKE_MARKER`.
- `summaries/checkpoint_by_condition.csv` is a required artifact, not an optional appendix.
- `provenance/world_dynamics/` holds the frozen `WORLD_DYNAMICS_MANIFEST` and its hash. Its
  absence is a blocker (§12), not a warning.

---

## 9. Packaging plan

Rules, all enforced by `phase3d_artifacts` and asserted by tests.

1. **`CAMPAIGN_INDEX.json` enumerates every logical file**, with: logical role, relative path,
   byte size, SHA-256, replicate, checkpoint identity where applicable, split, and package
   assignment. A file absent from the index is a validation failure; so is an index entry with
   no file.
2. **Exactly one `audit_bundle.zip`.** It holds manifests, provenance, the index, `SHA256SUMS.txt`,
   the integrity report, the consolidated CSVs, and the figures — everything needed to audit the
   campaign without downloading a payload.
3. **No logical artifact is duplicated across ZIPs.** Every entry has exactly one package
   assignment. Duplication is how two "identical" packages silently drift apart.
4. **Heavy artifacts are separated by replicate from the beginning** — `discovery_replicate-00.zip`,
   `discovery_replicate-01.zip`, … Not consolidated first and split later when it hurts.
5. **A configurable ceiling in the 400–450 MB band.** `EXPORT_MAX_BYTES_DEFAULT = 430 MB`,
   bounded by `EXPORT_MAX_BYTES_MIN = 400 MB` and `EXPORT_MAX_BYTES_MAX = 450 MB`. Package size
   is **staged or estimated first**, so an oversized package **fails safely before it is
   written** rather than after a long upload.
6. **No `(1)`-style suffixes**, ever. A name collision is an error to resolve, not a filename to
   decorate.
7. **No mixing of smoke sessions** without explicit session identities and their own index
   entries. Two smokes are two sessions or they are not both recorded.
8. **Consolidated CSVs and figures are readable without opening checkpoints or large NPZ
   files.** `metrics_long.csv`, `factorial_cells.csv`, `factorial_comparison.csv`,
   `checkpoint_by_condition.csv`, `exposure_and_coverage.csv` and `resets.csv` are the reading
   surface; the payloads are the evidence behind them.
9. **Large diagnostics are compressed or partitioned** — compressed `float32` NPZ, partitioned
   by replicate and branch.
10. **One command validates a campaign reconstructed from its export packages** (§11.3).
11. **Durable resumption, locks and retries preserve attempt history without duplicating the
    single valid result.** An attempt directory is never overwritten or reused; an interrupted
    or corrupted attempt is preserved as evidence and marked invalid; a retry uses a **new**
    attempt directory and the **same** registered seed; a job counts as complete only when its
    marker parses **and** the validators pass again; a lease lock with a heartbeat prevents two
    concurrent campaigns and a stale lease is taken over **without deleting evidence**. This is
    the recovery contract already proven in `online_campaign`.
12. **Never any credentials, tokens, machine secrets, or private absolute paths** in any
    artifact, manifest, index, log, figure, or notebook output.

---

## 10. Resource estimates

**Estimates for planning only.** The `coverage-audit` and `smoke` commands exist to replace them
with measurements before any resource commitment.

### 10.1 The shape that drives cost

Under the candidate decisions (48 layouts: 8 calibration / 16 discovery / 8 validation / 16
sealed; 256 evaluated transitions per checkpoint per layout; 5 checkpoint blocks):

| Quantity | Value | Note |
|---|---:|---|
| Layouts Phase 3-D may open | 32 | calibration + discovery + validation |
| Branches | 2 | static, moving |
| Evaluated transitions per layout per branch | 256 | candidate |
| **Encoder forwards for rollout generation** | **≈ 32,768** | `32 × 2 × 256 × 2 eyes`, with exact per-stream latent caching (`z_{t+1}` at step *k* is `z_t` at step *k+1*) |
| Predictor forwards | ≈ 163,840 rows | `5 checkpoints × 4 cells × 32 layouts × 256` — on **cached** latents, negligible cost |

The decisive economy: `policy`, `reset` and `world` are **block-independent** (§4.2,
`phase3d_seeds.BLOCK_INDEPENDENT_DOMAINS`), so **the same matched transition set serves all five
checkpoint blocks**. Rollout and encoding are paid **once**, not five times. The candidate key
name `transitions_per_checkpoint_per_layout` describes a *labelling* of a shared set, not a
per-checkpoint multiplier, and the freeze should say so explicitly (§14).

### 10.2 Time

Anchored on the bridge campaign's **measured** CPU throughput for the binocular arm (512 strips
per ≈ 52.6 s on `torch 2.12.0+cpu` — implementation plan §13.7 of the online bridge), i.e.
≈ 9.7 strips/s:

| Component | Estimate |
|---|---:|
| Rollout + encoding, 32,768 strips, CPU | **≈ 55–60 minutes** |
| Rollout + encoding, GPU (T4-class, ~400 img/s) | **≈ 1.5 minutes** |
| Predictor evaluation, all cells, all checkpoints | **< 1 minute** |
| Coverage audit (calibration only, 8 layouts) | **≈ 15 minutes CPU** |
| Smoke (tiny shape, calibration only) | **a few minutes CPU** |

**Phase 3-D is cheap because it trains nothing.** The dominant cost is the encoder, and it is
paid once. Unlike the bridge, this phase does not require GPU execution to be viable — a full
candidate-shape run is plausibly a single-hour CPU job. That is stated as an estimate, not a
commitment.

### 10.3 Storage

| Artifact | Estimate |
|---|---:|
| Cached ordered binocular latents, all splits and branches | ≈ 100 MB float32 uncompressed, ≈ 50–70 MB compressed |
| God's-eye sidecars | ≈ 20–40 MB compressed |
| Manifests, index, seed mapping, cells, metrics, CSVs | < 10 MB — tracked in Git |
| Figures | < 10 MB — tracked in Git |
| `f_self` checkpoints (5 × ≈ 4.3 MB) | ≈ 21 MB — **not present in this repository** (§13) |
| **Whole campaign** | **comfortably inside one 400–450 MB package** |

The ceiling is therefore expected to be **headroom, not a constraint** — which is exactly when a
size check gets skipped, and exactly why the check is unconditional.

---

## 11. Execution and validation paths

### 11.1 The lightweight local validation path

Runs on a laptop, CPU only, and is the path every change goes through before anything larger:

```bash
cd v0_2
pytest -q -m "not slow"                          # the full engineering gate
python tools/run_phase_3d.py dry-run             # manifests, seeds, splits, shapes — no rollout
python tools/run_phase_3d.py smoke               # NON-SCIENTIFIC; calibration layouts only
python tools/run_phase_3d.py coverage-audit      # calibration only; reset-interval recommendation
python tools/run_phase_3d.py validate --campaign-dir <smoke-dir>
python tools/run_phase_3d.py package  --campaign-dir <smoke-dir>
```

Properties:

- The frozen DINOv2-small weights are used when available and **verified by `param_sha256`
  before any inference**; otherwise the smoke runs against the stub-encoder seam already used by
  `v0_2/tests`, and says so in its record. A stub run never claims encoder identity it does not
  have.
- The smoke exercises **every path** — both branches, all four cells, resets, shuffling,
  packaging, reconstruction, validation — at a shape small enough to finish in minutes.
- **No smoke value is interpreted.** Records carry `SMOKE_RECORD_KIND` and `SMOKE_MARKER`, live
  under `engineering/smoke/`, and are refused by the discovery index.

### 11.2 The later Colab / GPU execution path

For a subsequent, **separately authorized** task, following the pattern the bridge campaign
proved:

1. Freeze the protocol, the `WORLD_DYNAMICS_MANIFEST`, the reset-policy manifest, the layout
   split manifest, and the approvals record in **one commit**, before any dynamic-world
   observation exists.
2. Record the protocol SHA-256 **outside** the protocol, in a registry file, so there is no
   circular self-hash.
3. Bring the real `f_self` checkpoints under verified provenance (§13) and register their
   hashes.
4. Run the local path of §11.1 under its own authorization; keep its output out of every
   discovery artifact.
5. Only then, on GPU: clone at the freeze commit, verify `param_sha256` and the
   perception-pipeline manifest, and drive the campaign from a single resumable entry point with
   the campaign directory as durable state. No arm or replicate is chosen by hand; the
   orchestrator derives the matrix from the registered configuration.
6. Copy artifacts back, regenerate figures deterministically, build the index, package, and
   validate the reconstruction.

Determinism is claimed **within a pinned software stack and device class only**
(`registered_settings()["determinism"]`); cross-device bit-identity is not claimed. Encoder
batch equivalence is **re-measured at the start of every run** and batching is enabled only when
the measurement passes — on evidence, not on faith.

Given §10.2, the GPU path may well be unnecessary. It is documented so that scale is a choice
rather than an improvisation.

### 11.3 Reconstruction and one-command validation

The procedure, which is also the test:

1. Take only `export/` — `audit_bundle.zip` and the per-replicate ZIPs.
2. Extract them into an empty directory, in any order.
3. Run:

   ```bash
   python tools/run_phase_3d.py validate --campaign-dir <reconstructed-dir>
   ```

`validate` then checks, in order, refusing on the first failure:

| # | Check |
|---|---|
| 1 | `CAMPAIGN_INDEX.json` parses and its schema version is `phase3d-campaign-index-1.0` |
| 2 | Every indexed file is present, with the recorded byte size and SHA-256 |
| 3 | No unindexed file is present; no logical artifact appears in two packages |
| 4 | `SHA256SUMS.txt` agrees with the index |
| 5 | Every manifest's `manifest_sha256` recomputes; the campaign manifest references them all |
| 6 | Provenance is complete: protocol, code identity, environment, encoder, morphology, `f_self` checkpoints, world dynamics |
| 7 | Split legality: no confirmatory material anywhere; the smoke touched calibration only |
| 8 | The four raw cells exist for every reporting unit, with equal `n_transitions`, **before** any contrast |
| 9 | Each contrast recomputes exactly from its raw cells under `CONTRAST_FORMULAS` |
| 10 | Checkpoint identity is present on every cell, contrast, CSV row and figure record |
| 11 | Exposure and reset accounting reconcile; no transition crosses a reset; branch reset parity holds |
| 12 | Permutation hashes are present; no identity permutation was used unrecorded |
| 13 | No credential, token, secret, or private absolute path appears anywhere |

It emits `summaries/integrity_report.json` (schema `phase3d-integrity-report-1.0`) and a
non-zero exit code on any failure. **One command, no arguments beyond the directory.**

---

## 12. Conditions that block a real discovery run

A checklist. **Any** unchecked line blocks the run; `phase3d_run.guard_discovery` refuses, and
`tools/run_phase_3d.py discovery` refuses in addition.

- [ ] **Any unresolved approval field.** `phase3d_config.unresolved_decisions(approvals)` must
      return an empty list. Today it returns **all eleven** keys.
- [ ] **Any absent required manifest hash** — world dynamics, reset policy, layout split,
      checkpoints, campaign manifest. Today the `WORLD_DYNAMICS_MANIFEST` is **not frozen**.
- [ ] **Incomplete checkpoint provenance.** Every checkpoint in the manifest-ordered list must
      verify against its SHA-256 and carry complete provenance. Today the artifacts are **not
      present in this repository** (§13).
- [ ] **An ambiguous split.** Every layout must have exactly one role, and the reconstruction
      must agree with the split manifest.
- [ ] **A requested confirmatory resource.** Any request touching `SPLIT_CONFIRMATORY` — a
      layout, a seed, a geometry, a transition — refuses immediately.
- [ ] **A package or output identity conflicting with an existing valid attempt.** Never
      overwrite; never suffix; resolve the conflict.
- [ ] **The protocol still being a draft.** `PROTOCOL_STATUS == "DRAFT_NOT_FROZEN"` today, and
      that alone is sufficient to refuse.

Even with every line checked, a discovery run additionally requires the exact
`phase3d_config.DISCOVERY_CONFIRMATION_TOKEN`, which no default, test, or ordinary tool path
supplies — and a separate human authorization, which this repository state does not carry.

---

## 13. Blocker: the real `f_self` checkpoint artifacts are not in this repository

### 13.1 What was verified

Checked directly against the repository, on 2026-08-09:

```
git ls-files | grep -i checkpoint
  v0_2/experiments/stage_b_first_look_v1/checkpoints/{primary,duplicated}_seed{0,1,2}.pt
  v0_2/experiments/stage_b_first_look_v2/checkpoints/{primary,duplicated}_seed{0,1,2}.pt
```

```
v0_2/experiments/
  online_random_walk_bridge_v1/
    _smoke/                        (figures, manifests, selection records, determinism check)
    online_protocol_registry.json
  stage_b_first_look_v1/
  stage_b_first_look_v2/
```

`git status --porcelain --ignored v0_2/experiments` lists only
`online_random_walk_bridge_v1/_smoke/checkpoints/` and `.../_smoke/diagnostics/` as ignored —
both **smoke** byproducts.

### 13.2 What is and is not present

| Artifact | Present in this repository |
|---|---|
| The frozen bridge protocol and its external integrity record | **Yes** |
| The bridge implementation (`online_*.py`, `tools/run_online_bridge.py`, the Colab notebook) | **Yes** |
| Bridge **smoke** artifacts (manifests, selection records, figures, determinism check) | **Yes** — marked `non_scientific_smoke` |
| Bridge smoke checkpoints and diagnostics | Present on disk but **git-ignored**: `_smoke/checkpoints/v01_derived_replicate0.pt` and `_smoke/checkpoints/v02_binocular_replicate0.pt`. **These names look like formal artifacts and are not.** They are the 8-update non-scientific smoke, one replicate, and must never be loaded as `f_self` |
| **Stage B v1/v2 checkpoints** (`primary_seed{0,1,2}.pt`, `duplicated_seed{0,1,2}.pt`) | **Yes** — but these are **Stage B** models from the replay-corpus experiment, **not** the 2026-08-08 online-bridge `f_self` |
| **The 2026-08-08 formal campaign's `f_self` checkpoints** | **NO — absent** |
| The formal campaign's selection records, validation curves, metrics, and sidecars | **NO — absent** |

The formal campaign ran through the Colab/Drive campaign directory
(`{DRIVE_ROOT}/formal_campaign/swm-orw-1.0_{sha8}_{commit7}/`) and its artifacts were not
brought back into this repository. The closing record notes the same fact
([`V0_2_ONLINE_BRIDGE_CLOSING.md`](V0_2_ONLINE_BRIDGE_CLOSING.md) §3.1).

### 13.3 What stands in for them, and what does not

- **The loading contract is specified in full and is exercised only against signed fixtures.**
  A fixture is a small, locally generated `state_dict` of the correct architecture, hashed at
  creation, registered in a fixture manifest with that hash, and loaded through **exactly the
  same** verification path a production checkpoint uses.
- **No unverified weights are substituted for a real checkpoint.** There is no fallback path, no
  "if the hash is missing, load anyway", and no environment variable that relaxes verification.
- **The production hash requirements are left intact.** The fixture path does not weaken,
  bypass, or parameterize them; a fixture passes because its hash is real, not because the check
  was loosened. A SHA-256 mismatch or absent provenance is a hard failure in both cases.
- **A fixture is never a scientific artifact.** Fixture-backed runs are engineering smokes,
  carry `SMOKE_RECORD_KIND`, and are refused by the discovery index.

Build status: `phase3d_checkpoints.py` is step 8 of the build order (§7); its dedicated test
module was not yet present at the §2.1 snapshot. The contract above is what the loader and its
tests must satisfy, and the blocker below stands regardless of when they are finished — no
amount of implemented loading contract substitutes for a checkpoint that is not here.

### 13.4 What clears the blocker

1. The five formally selected `v02_binocular` checkpoints — selected updates 975, **1000**, 975,
   **1000**, **1000** — are retrieved from the durable campaign directory.
2. Each is registered with its SHA-256, arm, formal replicate, selected update, ceiling flag,
   source campaign id (`online_random_walk_bridge_v1`) and protocol version (`swm-orw-1.0`) in a
   `phase3d-f-self-checkpoints-1.0` manifest.
3. The campaign's selection records, validation curves and exposure counters are brought under
   committed provenance, per the bridge protocol's §14 retention requirement.
4. Storage follows the established artifact-size policy: the small authoritative records are
   tracked in Git; the ~21 MB of weights are stored through the durable provenance mechanism
   with committed identifiers, sizes, hashes and retrieval metadata.

Until then, **no Phase 3-D discovery run can load a real `f_self`**, and this is recorded as a
blocker rather than worked around.

---

## 14. Open engineering questions

Recorded rather than settled, because settling them silently is how a candidate becomes frozen.

Items 1–3 were found while writing this plan and have since been given explicit candidate
answers in `phase3d_config.py`. They are **not** thereby settled: a candidate is a proposal, and
each still awaits Pato's approval. They are kept here with their resolution recorded, because
the reasoning is the part that would otherwise be lost.

1. **The stream factorization of the exposure candidate.** `DECISION_EXPOSURE` fixes 256
   evaluated transitions per layout, but one stream of 256 (8 episodes at interval 32) and
   eight streams of 32 (1 episode each) are very different samplings, and nothing originally
   stated which was meant. The candidate now names it — `streams_per_layout = 8`,
   `transitions_per_stream = 32`, asserted at import to multiply out to 256 — and
   `phase3d_seeds.resolve_mapping` still takes `streams_per_layout` from the caller so a run
   cannot inherit it implicitly. **The freeze must confirm the factorization, not just the
   total.**
2. **The per-layout total is *shared* across checkpoint blocks, not multiplied by them.**
   Because `policy`/`reset`/`world` are block-independent, one matched set serves every block —
   which is exactly what makes checkpoint-by-condition variation attributable to the checkpoint
   (§10.1). The candidate now records `shared_across_checkpoint_blocks: true` and a cost note,
   so rollout and encoding are paid once and only the frozen forward pass repeats per block. The
   consequence for planning: the phase is far cheaper than a per-block reading would suggest.
3. **Block dependence of the `shuffle` domain.** `phase3d_seeds.DOMAIN_DEPENDENCIES` *permits*
   `block` in the shuffle key. Within a block that is harmless — both branches of a matched pair
   share their permutation, which is what `I` requires — but a block-dependent permutation
   confounds checkpoint with permutation in any cross-block comparison of `Δ_self` or `I`. The
   candidate is therefore **block-independent** (`permutation_from_seed` defaults
   `block=None`), and every permutation record states `block_dependent` either way so a reader
   never has to infer it. **A decision for the freeze, not for a call site.**
4. **Batched encoder equivalence on a GPU stack** is not yet measured for this phase; the bridge
   measured `max_abs_delta = 0.0` on CPU only. The re-measure-at-start-of-run discipline carries
   over.
5. **Whether the reset/co-location limitation (protocol draft §13.4, R5) is acceptable** is a
   human decision, not an engineering one. The engineering position is that a branch-dependent
   rejection rule is not available, because it would break bit-identical branch pairing.

---

## 15. Change discipline

This plan describes engineering for a **draft** protocol. It freezes nothing, and it may be
revised freely while the protocol remains a draft. Once the protocol is frozen, this plan
becomes subordinate to it: where they disagree, the protocol wins, and any change to arms, data,
layout bank or roles, splits, dynamics, resets, exposure, metric, shuffle construction, or
checkpoint set creates a new, explicitly versioned experiment rather than an edit here.

*The non-scientific engineering smoke and the calibration-only coverage audit have been
executed locally, on **calibration layouts only**, with signed fixture checkpoints. No Phase 3-D
**discovery** run has been executed and no scientific dynamic-world observation exists. The
`WORLD_DYNAMICS_MANIFEST` is not frozen, all eleven scientific decisions await approval, and the
real `f_self` checkpoints are not in this repository. Green infrastructure is not a reason to
run a campaign.*
