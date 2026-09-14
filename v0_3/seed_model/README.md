# v0.3 seed model technical foundation

**Status: engineering foundation only. No memory architecture, scientific experiment, campaign, or result is implemented.**

`seed_model` is an independently installable, version-owned package. It inherits the embodied
technical baseline required for later memory and decision work without importing `v0_2`, adding
`v0_2` to `sys.path`, or extracting a shared library.

## Installation and checks

From `v0_3/`:

```powershell
python -m pip install -e ".[test]"
python -m pytest
```

The package dependency is only NumPy. The tests use the checked-out v0.2 source as a historical
comparison reference; they do not run campaigns or download encoder weights.

## Boundaries

| Boundary | Contents |
|---|---|
| Organism-accessible state and signals | Its pose, energy/hunger, raw ordered binocular ray profiles, bounded instinct working state, and its own RNG. |
| Environment state | Surfaces, food positions/radii, collision resolution, and contact detection. Food coordinates and identifiers remain here. |
| Observer-reserved information | Food identities, global coordinates, routes, world layouts, records, manifests, and any future experiment data. |

Feeding is a within-life physical event: it restores energy and leaves pose and instinct working
state intact. `birth()` starts a new organism lifetime, restoring inherited energy and empty
instinct working state. No acquired memory exists in this foundation.

The copied v0.2 ROM remains a reference instinct with bounded working state only. It receives
exactly RNG, energy, ray profiles, and working state; it cannot receive privileged world inputs.
Its historical motor authority is preserved as a reference behavior, but this foundation does
not choose a future memory-versus-instinct arbitration rule.

## Reuse inventory and provenance

Source baseline commit: `c69fa2aca1a5a74aa6441a2f5fb54d92f452fed9` (v0.2 source paths were
unchanged by that documentation-only commit). Inherited values are engineering references, not
parameters selected for future memory experiments.

| Component | Source | Destination / change | Verification |
|---|---|---|---|
| Morphology, pose, geometry | `v0_2/seed_world/{morphology,pose,geometry}.py` | Ported to `seed_model`; imports renamed only. | Representative geometry equality tests. |
| Disc movement and collision | `v0_2/seed_world/collision.py` | Ported unchanged except package imports. | Collision/sliding equality tests. |
| Binocular rays | `v0_2/seed_world/{raycasting,binocular}.py` | Ported unchanged except package imports. | Ray-profile equality tests. |
| Rendering | `v0_2/seed_world/render.py` | Ported unchanged. | Synthetic full-strip preservation check. |
| `full_strip_v1` boundary | `v0_2/seed_world/phase3f_perception.py` | Small dependency-free preservation contract in `perception.py`; no encoder is loaded. | Sentinel-column preprocessing test. |
| Energy and weakening | `v0_2/seed_world/phase3f_energy_{config,body}.py` | Minimal `energy.py` using inherited initial energy, decrement, restoration, and translation scaling. | Deterministic depletion, weakening, and restoration tests. |
| Food contact | `v0_2/seed_world/phase3f_energy_food.py` | Minimal physical `Food` and contact predicate; no schedules or campaigns. | Contact and within-life continuity tests. |
| Survival ROM | `v0_2/seed_world/{policy,phase3f_instinct}.py` | Ported as `policy.py` and `instinct.py`; imports renamed only. | Identical-decision and input-boundary tests. |
| Provenance and RNG | `v0_2/seed_world/provenance.py`, `phase3f_energy_seeds.py` | Canonical hash helpers ported; small v0.3 namespaced RNG utility added. | Reproducible-domain test. |

## Pending components and checks

The predictor and integrator remain candidates for later integration. No encoder, frozen weights,
latent representation, or latent compatibility claim is included. A real-encoder lineage check is
pending and must not be replaced by synthetic-image validation.

This foundation is not the complete v0.2 organism and is not yet the experimental no-memory
control. It contains no acquired memory, episodes, associations, maps, embeddings, replay,
memory cost model, experiment runner, campaign, checkpoint, or scientific result.

## Next work item

Define what experience the seed can acquire, which declared decision that experience may modify,
and how comparable memory candidates will be evaluated. That work must establish its own action
authority and cost rules before implementation.
