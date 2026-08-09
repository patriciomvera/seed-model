# Seed World Model — v0.2, Stage A (geometric validation)

This directory is the v0.2 code tree. It is **self-contained** and does not import from the
frozen v0.1 `experiment/seed_world` reference; it reuses v0.1 *idioms* (helper names, the
manifest shape, the `param_sha256` procedure) so artifacts stay legible across versions.

**Authoritative design.** `docs/V0_2_SCOPE.md` and `docs/V0_2_BINOCULAR_CONTRACT.md`. If
code and contract disagree, the contract wins.

## Stage A scope

Pure engineering: validate the inherited binocular morphology (contract §2/§5/§6) against
its geometry. **No** learning, predictor, encoder *inference*, moving objects, metrics, or
training. The tests in `tests/` (grouped by contract §12) **are** the Stage A gate.

## Layout (responsibility → module, contract §11)

| Module | Responsibility |
|---|---|
| `provenance.py` | `canonical_json` / `sha256_of` — the one shared hashing helper |
| `geometry.py` | `Polygon`, `World`, ray/segment + point/segment math (shared surfaces) |
| `morphology.py` | **The one authoritative `MorphologyConfig`** — single derivation path |
| `pose.py` | `BodyPose`: body-fixed eye geometry → world coordinates |
| `collision.py` | Full-body disc spawn validation, swept-disc translation, sliding |
| `raycasting.py` | Per-eye cast from arbitrary origin/axis; bin-center; own body excluded |
| `binocular.py` | Synchronized, ordered `(left, right)` percepts |
| `encoder_guard.py` | Load frozen DINOv2-small weights, verify `param_sha256` (check only) |
| `manifest.py` | Morphology manifest (`{content, manifest_sha256, provenance}`) + replay header |
| `render_debug.py` | Researcher-only top-down view (never an agent input) |

`MorphologyConfig` is the single source of truth: no other module re-derives morphology.

## Finishing-detail decisions settled at implementation (contract §14)

None of these contradict the fixed morphology; they resolve the open §14 items:

- **§14.3 disc-collision algorithm.** Config-space equivalent (contract §4): the disc center
  is swept as a point against each surface's radius-`R` *capsule* (`R = r + CONTACT_EPS`);
  sliding removes only the into-surface (normal) component, so the disc slides along walls
  and around convex corners and never penetrates — including at concave world corners and
  when resting exactly on a standoff. `CONTACT_EPS` (1e-6) is kept distinct from the radius.
- **§14.4 machine-readable schema.** Manifest `morphology_manifest.json`, schema version
  `morphology-manifest-1.0`; canonical serialization = sorted-key compact JSON with floats
  rounded to 9 decimals; hash = SHA-256 over `content` (provenance excluded).
- **Ray count (contract §7).** Fixed at 77/eye (v0.1 angular parity, 120°/77 = 1.5584°/ray,
  ~0.26% from v0.1's 1.5625°/ray) and exposed as the `n_rays_per_eye` config parameter.

Strip rasterization and the learned fusion module (§14.1/§14.2) remain **out of Stage A**.

## Perception → latent pipeline (Stage A → B bridge)

Turns world state into encoded binocular transitions. Every stage is inherited from v0.1
exactly (the encoder `param_sha256` certifies only the weights, so the rasterization and
preprocessing are pinned and golden-tested too):

| Module | Role |
|---|---|
| `render.py` | Bit-exact v0.1 `HorizonRenderer` (distances → strip), pure NumPy |
| `encoder.py` | v0.1 DINOv2-small per eye, shared weights; hash guard at load, no inference before it |
| `pipeline.py` | `BinocularLatent(z_L, z_R)` — no fusion/disparity/depth; perception-pipeline manifest + live processor-drift check |
| `policy.py` | v0.1 `random_walk_action`, imports no world/perception |
| `layouts.py` | Layout gen + discovery/held-out split at generation time; hashed manifest; disc-valid spawns |
| `dataset.py` | Paired-arm rollout; payload (`.npz`) structurally separate from provenance (`.json`) |

**Golden fixture** (`tools/gen_golden_fixture.py`): a v0.1-config strip is reproduced
bit-identically everywhere; the latent bit-identically only within the recorded env.

## Discovery dataset

Two strictly-paired morphology arms from one authoritative config — **primary binocular**
(`b=0.5D`, α=±30°, 180° union panorama) and the **duplicated-channel capacity control**
(`b=0`, `s=0`, `f=r=0.5D`, `α=0`, 120° union panorama → bit-identical channels, `z_L==z_R`).
The identical channels come from **two coincident casts**, not a copied one: the pipeline
always casts once per eye, and at zero separation the two derived eye specs coincide in origin
and axis. The trajectory is built once per (layout, trajectory), morphology-free, then encoded
through both arms, so pairing holds by construction. Model-facing payload is
`(transition_id, z_L_t, z_R_t, action, z_L_t1, z_R_t1)`; god's-eye provenance (poses, ids,
seeds, five manifest hashes) is a separate sidecar. Held-out layouts are reserved and never
touched.

**What this pair does and does not license** (contract §17, SCOPE 2026-07-25 amendment). The
comparison bundles **five** differences — interocular separation/parallax, eye-axis
orientation, union panorama (180° vs 120°), inter-channel diversity (distinct vs identical),
and eye-origin longitudinal position (the duplicated origins sit ≈`0.0669873D` farther forward,
at `f=r=0.5D` rather than `f_primary=(√3/4)D≈0.4330127D`). Channel **capacity is not** among
them: channel count, left/right ordering, per-channel dimensionality (384-d), and total
model-facing input dimensionality are held constant. So this is a valid *capacity-matched*
control — any primary-over-duplicated advantage is evidence for the full binocular morphology
package versus capacity-matched duplicated input, **not** evidence for a causal effect of
interocular separation alone. The **co-located divergent control** (both origins at
`p + f_primary·h`, axes ±30°, 180° union, distinct channels), which *would* isolate lateral
separation, is **reserved and was not generated**; it cannot be produced by
`interocular_ratio=0`, which also forces `α=0` and `f=r`.

*Preserved legacy identifier:* the arm name, `eye_placement` value, and file names use
`colocated`. That string is hashed into the morphology manifest and into every
`transition_id`, so it is not renamed; it denotes the duplicated-channel capacity control.

`datasets/discovery_small_v1/` — the first-look set (Small config): 8 discovery / 4 held-out
layouts, 4 trajectories × 100 steps, **3200 transitions/arm**, latents float32. Generated on
this CPU stack (torch 2.12.0+cpu, transformers 5.9.0); determinism is within-stack only.

## Stage B — minimal binocular predictor (first look)

The smallest learned action-conditioned predictor that consumes the two ordered eye latents.
Authoritative design: `docs/V0_2_STAGE_B_CONTRACT.md`. It changes no body, perception,
encoder, policy, layout, or emitted datum — Stage A is read-only input.

| Module | Role |
|---|---|
| `stage_b_config.py` | The one frozen config; every value ported from **executable** v0.1 with its source symbol |
| `stage_b_model.py` | `BinocularResidualActionForwardModel` (v0.1 model, latent width 384→768) + loss/metric library |
| `stage_b_data.py` | Hash verification, deterministic 6/2 discovery split, cross-arm pairing, held-out rejection |
| `stage_b_run.py` | Freeze (manifests) and run (train, evaluate, emit) — deliberately separate |
| `stage_b_report.py` | Renders `STAGE_B_FIRST_LOOK.md` from the metrics artifact |

**Only authorized adaptation:** latent width `384 → 768` over the ordered `[z_L; z_R]`
concatenation, input order `[z_L; z_R; a]`. The **first learned affine layer is the entire
fusion mechanism** — no disparity, interocular distance, pose, or left-minus-right channel.

**Inherited from executable v0.1, not from narrative:** training loss is the *complete*
composite `cos + 0.10·MSE` (per eye, equal weight); checkpoint selection and the plateau rule
use **cosine only**; `PSS = 1 − E_model/E_copy`; `ADI = 1 − E_model/E_shuffle` (the executed
definition — normalized by `E_shuffle`, not `E_copy`). See contract §14.

Two conditions (primary binocular, duplicated-channel capacity control) × three paired seeds
`[0,1,2]`, 6 train / 2 validation discovery layouts, **0 held-out**. The four held-out layouts
stay sealed: their IDs are read from the verified manifest for exclusion only.

### Completed runs

| Experiment | Status | What it established |
|---|---|---|
| [`stage_b_first_look_v1`](experiments/stage_b_first_look_v1/STAGE_B_FIRST_LOOK.md) | complete | First predictor evidence on the fixed two-eye substrate. Validated every 1,000 steps, so step 1,000 was the first eligible checkpoint and was selected in 6/6 runs — the minimum was **left-censored**. |
| [`stage_b_first_look_v2`](experiments/stage_b_first_look_v2/STAGE_B_FIRST_LOOK_V2.md) | complete | Same protocol, **finer validation cadence only**. Selected checkpoints fall at **steps 500–700**, bracketed on both sides, resolving the v1 left-censoring. v1/v2 shared-step parity was exact (max abs Δ `0.0`; step-1,000 weight hashes matched), so the denser grid changed observation, not training. |

Both experiments are frozen and reproducible; neither is rewritten in place. The project-level
consequences — the early adaptation window, the **1,000-step maximum default budget** for the
next registered agent-generated movement phase, and the exposure accounting behind the
preliminary cross-version observation — are recorded in
[`docs/V0_2_ADAPTATION_EFFICIENCY_NOTE.md`](../docs/V0_2_ADAPTATION_EFFICIENCY_NOTE.md) and
summarized in the 2026-07-27 project note in
[`docs/V0_2_SCOPE.md`](../docs/V0_2_SCOPE.md).

## Online random-walk bridge (`online_random_walk_bridge_v1`)

The first experiment after Stage B: a prospective comparison of a **v0.1-derived arm** (point
body, 100°/64-ray monocular sensor, 384-d latent) and the **current v0.2 primary binocular
arm** (disc `r = 0.5D`, two 120°/77-ray eyes, 768-d ordered latent) under a common
**online-generated random-walk** regime in a **static** world.

Authoritative design: [`docs/V0_2_ONLINE_RANDOM_WALK_PROTOCOL.md`](../docs/V0_2_ONLINE_RANDOM_WALK_PROTOCOL.md)
— **frozen 2026-08-01**, protocol version `swm-orw-1.0`, integrity hash recorded outside the
protocol in `experiments/online_random_walk_bridge_v1/online_protocol_registry.json`.

| Module | Role |
|---|---|
| `online_config.py` | the one registered configuration; asserts the registered arithmetic at import |
| `online_seeds.py` | stable namespaced SHA-256 seed derivation (Python `hash()` prohibited) |
| `online_layouts.py` | the 48-layout bank — 32 train / 8 validation / 8 **sealed** confirmatory |
| `online_streams.py` | persistent trajectory streams, paired exogenous commands, jointly valid starts |
| `online_arms.py` | the two arm adapters — body, movement, perception, predictor, loss, metrics |
| `online_exposure.py` | exposure accounting and its registered invariants (**no stopping rule**) |
| `online_records.py` | evaluation, selection, the durable selection record, god's-eye sidecars |
| `online_figures.py` | the three required figure families, deterministic |
| `online_run.py` | run config, the formal-execution guard, freeze, and one (arm, replicate) run |

**Registered design.** 256 persistent training streams (exactly 8 per training layout), batch
256, **one fresh sequential transition per stream per optimizer update**, **no replay, no
resets**, exactly **1,000 updates** — 256,000 generated = distinct = presented transitions,
each presented once. That is 24,000 fewer than historical v0.1's 280,000 distinct training
transitions (91.43%, an 8.57% shortfall): similar in magnitude, **not identical**. Validation
is a frozen bank of 3,200 transitions per arm, reused unchanged at every checkpoint. Five
paired replicates. Validation at step 0 (initialization diagnostic, never eligible) and every
25 steps to 1,000 — 40 eligible checkpoints, nine of them inside the 500–700 window.

**Matched movement** means matched *exogenous attempted commands*, not matched realized
trajectories. The point and the disc receive identical commands, identical starting poses, and
identical heading sequences, and they generally realize **different positions** — an expected,
measured consequence of morphology, never conditioned away.

**No common cross-version competence coordinate is authorized.** Claims such as "v0.2 learned
faster than v0.1" are prohibited by the protocol (§10.5).

```bash
cd v0_2
python tools/run_online_bridge.py verify     # protocol vs its frozen integrity record
python tools/run_online_bridge.py dry-run    # manifests only, no training
python tools/run_online_bridge.py smoke      # the NON-SCIENTIFIC engineering smoke test
python tools/run_online_bridge.py capacity   # 256-stream feasibility check
```

The default mode is **smoke**, never formal. Formal execution requires an explicit
confirmation token, the frozen protocol hash, and the exact registered run shape — and
**requires a separate authorization**, which this repository state does not carry. Smoke
artifacts live under `experiments/online_random_walk_bridge_v1/_smoke/`, are marked
`non_scientific_smoke`, and never enter a formal result index.

**Formal execution and the campaign.** One job is
`formal --arm <arm> --replicate <0-4> --out-dir <new-dir> --confirm <token>
--protocol-sha256 <frozen>`; all ten are
`campaign --campaign-dir <stable-dir> --confirm <token> --protocol-sha256 <frozen>`. The
campaign derives the matrix (5 replicates × 2 arms, replicate-major, arms paired), runs each
job in its own process, skips completed-and-revalidated jobs, preserves failed attempts as
evidence, and stops at the first failure. It is resumable: the campaign directory on Drive is
the durable state.

**Colab runner:** [`notebooks/swm_online_random_walk_bridge_v1_colab.ipynb`](../notebooks/swm_online_random_walk_bridge_v1_colab.ipynb)
— pick a GPU runtime and `Run all`. It runs one smoke test covering **both arms**, verifies
it, and then drives every pending formal job with no pause. There is no arm or replicate to
choose. See implementation plan §14.

The monocular arm remains a reserved future morphology control, not the current route.

**The bridge is closed.** The formal campaign completed on 2026-08-08 — 10/10 runs, five
paired replicates, one valid attempt per job, 256,000 fresh transitions per run, no replay.
The closing record, including the limits on what may be said and the two lessons that alter
the next design, is [`docs/V0_2_ONLINE_BRIDGE_CLOSING.md`](../docs/V0_2_ONLINE_BRIDGE_CLOSING.md).
The one permitted reading is that the v0.2 binocular package makes the perceptual consequences
of ego-motion legible to the predictor **much earlier** under paired fresh online experience —
a statement about adaptive efficiency within the observed budget, **not** about eventual
quality, and never attributable to binocular vision alone.

## Phase 3-D — dynamic-world discovery (`phase_3d_discovery_v1`)

The first phase in which **objects move on their own**. A frozen `f_self`, trained only in the
static binocular world, is evaluated on matched static/moving counterfactuals to ask what
structure appears in its residual when part of the world changes autonomously.

Authoritative design: [`docs/V0_2_PHASE_3D_DISCOVERY_PROTOCOL_DRAFT.md`](../docs/V0_2_PHASE_3D_DISCOVERY_PROTOCOL_DRAFT.md)
— a **DRAFT, not frozen, not a preregistration**, which cannot authorize a run. Build details:
[`docs/V0_2_PHASE_3D_IMPLEMENTATION_PLAN.md`](../docs/V0_2_PHASE_3D_IMPLEMENTATION_PLAN.md).

| Module | Role |
|---|---|
| `phase3d_config.py` | the one configuration; structural constants and the **eleven candidate decisions**, none approved |
| `phase3d_seeds.py` | namespaced SHA-256 derivation for the four RNG domains (`policy`, `reset`, `world`, `shuffle`) |
| `phase3d_layouts.py` | the four-way split bank — calibration / discovery / validation / **sealed** confirmatory |
| `phase3d_dynamics.py` | the autonomous-dynamics interface, one candidate law, and the `WORLD_DYNAMICS_MANIFEST` |
| `phase3d_world.py` | branch worlds: a collision world **without** the object, a perception world **with** it |
| `phase3d_resets.py` | the manifest-driven periodic reset policy and its accounting |
| `phase3d_rollout.py` | paired static/moving trajectories, pair and transition identity, the god's-eye sidecar |
| `phase3d_checkpoints.py` | manifest-ordered `f_self` loading, hash and provenance verification, frozen-predictor enforcement |
| `phase3d_factorial.py` | the four raw cells, the deterministic action shuffle, the three contrasts |
| `phase3d_coverage.py` | the calibration-only spatial-coverage audit and reset-interval recommendation |
| `phase3d_artifacts.py` | campaign index, export packaging, reconstruction, one-command validation |
| `phase3d_run.py` | orchestration, the engineering smoke, and the discovery guard |

**The instrument** (SCOPE 2026-07-20). All four raw cells are persisted **before** any derived
quantity — `E_SC`, `E_SS`, `E_MC`, `E_MS` — and then `Δ_self = E_SS − E_SC`,
`Δ_world = E_MC − E_SC`, and `I = (E_MS − E_MC) − (E_SS − E_SC)` are reported **separately and
never collapsed into one score**. `E` is the authoritative Stage B metric (equal-eye mean
cosine distance) and is not redefined.

**The pairing.** The agent's trajectory is **bit-identical** across the static and moving
branches, because the agent collides against a world the autonomous object is not in. In both
branches the object is opaque, casts into range measurements, and can occlude — it simply
cannot push, block, or deflect the agent. The static branch holds it at its counterfactual
position and never omits it from rendering.

**Exposure is counted in evaluated transitions**, not optimizer updates: Phase 3-D trains
nothing, and the bridge's 1,000-update ceiling is not inherited.

```bash
cd v0_2
python tools/run_phase_3d.py verify                    # config integrity + discovery blockers
python tools/run_phase_3d.py coverage-audit            # calibration-only; no encoder, no predictor
python tools/run_phase_3d.py smoke                     # the NON-SCIENTIFIC smoke (calibration only)
python tools/run_phase_3d.py validate --campaign-dir <dir>
python tools/run_phase_3d.py discovery                 # REFUSES, and says exactly why
```

**Not runnable, by design.** `discovery` refuses because the protocol is a draft, all eleven
scientific decisions await Pato's approval, and the formally selected `f_self` checkpoint
artifacts from the 2026-08-08 campaign are **not present in this repository**. The loading
contract is exercised against signed fixtures; no unverified weights are substituted and the
production hash requirements are intact. Green infrastructure is not a reason to run a
campaign.

## Running

```bash
cd v0_2
pytest                          # gate + pipeline/dataset/stage-b tests; '-m "not slow"' skips real-weights
python -m seed_world.manifest   # regenerate manifests/morphology_manifest.json
python tools/gen_golden_fixture.py     # regenerate the v0.1-config golden fixture
python tools/generate_discovery.py     # regenerate the Small discovery dataset (~30 min CPU)

# Stage B first look (freeze, then the one canonical run command)
python tools/run_stage_b.py freeze --source-commit <implementation commit>
python tools/run_stage_b.py run    --freeze-commit <freeze commit>
```

Stage B outputs land in `experiments/stage_b_first_look_v1/` — never inside
`datasets/discovery_small_v1/`.

The `slow` tests verify the real frozen DINOv2-small weights against the committed
`param_sha256` and reproduce the golden latent; they skip automatically when torch/
transformers or the weights are unavailable.
