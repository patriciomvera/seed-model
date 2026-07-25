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

Two strictly-paired morphology arms from one authoritative config — **primary** (`b=0.5D`)
and the **co-located capacity control** (`b=0`, `s=0`, `f=r`, `α=0` → identical duplicated
strips, `z_L==z_R`). The trajectory is built once per (layout, trajectory), morphology-free,
then encoded through both arms, so pairing holds by construction. Model-facing payload is
`(transition_id, z_L_t, z_R_t, action, z_L_t1, z_R_t1)`; god's-eye provenance (poses, ids,
seeds, five manifest hashes) is a separate sidecar. Held-out layouts are reserved and never
touched.

`datasets/discovery_small_v1/` — the first-look set (Small config): 8 discovery / 4 held-out
layouts, 4 trajectories × 100 steps, **3200 transitions/arm**, latents float32. Generated on
this CPU stack (torch 2.12.0+cpu, transformers 5.9.0); determinism is within-stack only.

## Running

```bash
cd v0_2
pytest                          # gate + pipeline/dataset tests; '-m "not slow"' skips real-weights
python -m seed_world.manifest   # regenerate manifests/morphology_manifest.json
python tools/gen_golden_fixture.py     # regenerate the v0.1-config golden fixture
python tools/generate_discovery.py     # regenerate the Small discovery dataset (~30 min CPU)
```

The `slow` tests verify the real frozen DINOv2-small weights against the committed
`param_sha256` and reproduce the golden latent; they skip automatically when torch/
transformers or the weights are unavailable.
