# v0.3 seed model technical foundation

**Status: engineering foundation for bounded associative, orientation, recovery, and spatial
mechanisms used by completed S0 experiments. The package itself does not interpret scientific results.**

`seed_model` is an independently installable, version-owned package. It inherits the embodied
technical baseline required for later memory and decision work without importing `v0_2`, adding
`v0_2` to `sys.path`, or extracting a shared library.

## Installation and checks

From `v0_3/`:

```powershell
python -m pip install -e ".[test,preprocess]"
python -m pytest
```

The runtime package dependency is only NumPy. `preprocess` adds local `transformers` and Pillow
support for historical pixel preprocessing; it does not download weights. The tests use the
checked-out v0.2 source as a historical comparison reference; they do not run campaigns.

## Boundaries

| Boundary | Contents |
|---|---|
| Controller-accessible state and signals | Energy/hunger, raw ordered binocular ray profiles, bounded instinct working state, controller RNG, and bounded associations constructed only from permitted local fields. The reference ROM still receives exactly its original four inputs. |
| Physical simulation state | Global body pose, surfaces, food positions/radii, collision resolution, and contact detection. It is held by `SimulationState` to resolve the environment, not forwarded to the controller. |
| Observer-reserved information | Food identities, global coordinates, routes, world layouts, records, manifests, and any future experiment data. |

`relative_motion_memory.py` is the standalone EXP-006 Step 6A foundation. It constructs
`relative_motion_action_v1` keys only from one current compact observation, matching tracking and
optional prediction evidence, energy, and a typed exact legal motor command. Its bounded
action-value state reuses energy-delta delayed credit, expiry, and deterministic eviction, but it
does not construct alternatives, select actions, change the controller, or alter the default path.

`relative_motion_selector.py` is the standalone EXP-006 Step 6B selector for one eligible current
candidate. It uses the shared guidance validation, builds deduplicated exact approach,
reorientation, and wait commands, and retrieves action values with an explicit caller-owned
exploration draw. It neither invokes the ROM nor integrates movement, authority arbitration, or
memory completion.

The moving-prey engine can activate this selector only with explicit `relative_motion_enabled=True`
plus orientation, guidance/tracking, and an `AssociativeController`. It retains separate
relative-action state for the lifetime and credits it after physical resolution; recovery, return,
or another selected candidate leave the selector inactive. This integration is engineering support,
not an evaluation of learned hunting.

Feeding is a within-life physical event: it restores energy and leaves physical pose and instinct
working state intact. `birth()` starts a new simulator lifetime, restoring inherited energy and
empty instinct working state without mutating the preceding lifetime. The associative controller
adds independently reset bounded state only when selected for a lifetime.

The copied v0.2 ROM remains a reference instinct with bounded working state only. It receives
exactly RNG, energy, ray profiles, and working state; it cannot receive privileged world inputs.
Its historical motor authority is preserved as a reference behavior, but this foundation does
not choose a future memory-versus-instinct arbitration rule. A future organism-facing memory
interface also must not receive global pose unless a separate sensory design explicitly permits it.

`visual_orientation.py` is a standalone EXP-006 Step 1 geometry helper. It converts one current
ordered binocular observation, morphology, and internal orientation into compact-surface samples
with eye/ray provenance and body/internal locations. It has no world or physical-pose input and
is not connected to any organism path; tracking, prediction, calibration, and motor integration
remain pending.

`visual_tracking.py` is the standalone EXP-006 Step 2 external-orientation helper. It retains one
prior compact-surface observation and already-integrated internal orientation, then reports only
uniquely matched finite-interval external surface motion, self motion, body-axis relative
translation, range change, and visual bearing change. It has bounded gates, gaps, expiry, and
deadbands, but no object identity, prediction, calibration, motor authority, or organism-path
integration.

`visual_prediction.py` is the standalone EXP-006 Step 3 predictor. It accepts a complete current
matched tracking update and extrapolates its numeric sampled-surface velocity exactly one
transition in the internal frame. It also reports that point relative to the current body frame,
not a future body pose. Unmatched, stale, initialized, replaced, or ambiguous evidence returns an
explicit unavailable record. It has no motor, interception, calibration, learning, or organism
path integration.

`visual_guidance.py` is the EXP-006 Step 4 opt-in motor adapter. Supplying a
`VisualGuidanceInput` to `AssociativeController.decide()` validates the complete current tracking
update, expected transition, reconstruction provenance, and current ray evidence before deriving
the existing one-step forecast. It changes at most its exactly matched visible compact candidate:
it adds the forecast-versus-observed sampled-surface bearing difference to the observed segment
centre, then calls the inherited discrete `_directed_action` mapping. Missing or normally
unavailable evidence retains the legacy proposal; stale or malformed supplied evidence is rejected
before ROM/RNG use. Candidate keys describe their actual proposed actions before scoring, and
delayed credit remains limited to the selected issued approach key. This is installed predictive
behaviour, not acquired associative memory; it works with either memory setting. At that
standalone Step 4 stage, no simulation tracking lifecycle connection, calibration, or EXP-006
evaluation was implemented.

EXP-006 Step 5 connects that adapter to `moving_prey.py` only. Pass
`guidance_enabled=True` and an explicit `AssociativeController` to `moving_prey.new_lifetime()`;
orientation is required and the default remains disabled. The lifetime reconstructs and updates
tracking exactly once from each post-activation pre-action observation, then carries that state to
the next transition without processing the returned next observation. Missing/ambiguous updates
may retain older evidence but provide ordinary fallback. Overspread compact patches are excluded
from tracking only, while remaining ordinary visible candidates. `MovingPreyState.guidance_diagnostics`
is passive opt-in attribution for tracking, prediction, candidate proposals, and final authority.
Recovery/return arbitration and issued-action-only associative credit remain unchanged. Calibration
and EXP-006 evaluation are still pending.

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
| `full_strip_v1` boundary | `v0_2/seed_world/phase3f_perception.py`, `encoder.py` | One local `BitImageProcessor` path for each eye: direct 224×224 bicubic resize, crop disabled, RGB conversion, 1/255 rescale, and inherited Bit normalization; no encoder is loaded. | Independent historical processor comparison of dimensions, values, and both input edges for two synthetic eye strips. |
| Energy and weakening | `v0_2/seed_world/phase3f_energy_{config,body}.py` | Minimal `energy.py` using inherited initial energy, decrement, restoration, and translation scaling. | Deterministic depletion, weakening, and restoration tests. |
| Food contact | `v0_2/seed_world/phase3f_energy_food.py` | Minimal physical `Food` and contact predicate; no schedules or campaigns. | Contact and within-life continuity tests. |
| Static foraging transition | v0.2 food/contact and innate-loop ordering as reference only | New `static_foraging.py` composes v0.3 rays, base-world collision, visual-only food, one-time consumption, capped additive energy, and deterministic fixed-site reappearance. | Static transition, visibility/occlusion, energy, terminal, boundary, and reproducibility tests. |
| Bounded associative outcomes | New v0.3 mechanism; no historical memory module is reused | `associative_memory.py` stores finite local observation/candidate/action/energy keys and scalar energy-delta estimates; `memory_controller.py` only ranks approach candidates after ROM mode selection. | Deterministic update, retention, forgetting, neutral equivalence, authority, and integrated S0 checks. |
| Survival ROM | `v0_2/seed_world/{policy,phase3f_instinct}.py` | Ported as `policy.py` and `instinct.py`; imports renamed only. | Explore, approach, avoid, persist, expiry, and approach→persist equivalence; action, mode, state, and post-decision RNG state all compared. |
| Provenance and RNG | `v0_2/seed_world/provenance.py`, `phase3f_energy_seeds.py` | Canonical hash helpers ported; small v0.3 namespaced RNG utility added. | Reproducible-domain test. |

## Pending components and checks

The predictor and integrator remain candidates for later integration. No encoder, frozen weights,
latent representation, or latent compatibility claim is included. A real-encoder lineage check is
pending and must not be replaced by synthetic-image validation. Pixel preprocessing equivalence
does not establish latent equivalence.

This foundation is not the complete v0.2 organism and is not yet the experimental no-memory
control. It contains one bounded associative implementation, but no episodic store, maps,
embeddings, replay, memory cost model, experiment runner, campaign, checkpoint, or scientific result.

The [experience-memory-decision contract](../../docs/v0_3/EXPERIENCE_MEMORY_DECISION_CONTRACT.md)
records its authority boundary, update rule, accounting, and remaining scientific gaps.

## Integrated static foraging

`static_foraging.py` now provides the S0 transition API. `StaticForagingConfig` owns a base collision world plus simulator-only food instances. Available food is rendered as a regular visual polygon in the raycast world but is excluded from collision geometry; contact uses the food and body discs. A transition observes, obtains a ROM action or supplied engineering action, turns/moves with collision, consumes simultaneous contacts once in configured order, charges metabolism, applies finite offered food energy with a reserve cap, and returns the next local observation plus observer-only accounting.

```python
from seed_model.food import Food
from seed_model.geometry import World
from seed_model.pose import BodyPose
from seed_model.static_foraging import StaticFood, StaticForagingConfig, new_lifetime, transition

config = StaticForagingConfig(World(12.0, 10.0), (StaticFood(Food(4.5, 5.0, 0.4, "site-0"), 0.5),))
state = new_lifetime(config, BodyPose(2.0, 5.0, 0.0))
result = transition(state, config, action=(0.0, 2.0))
```

The finite additive feeding rule is intentionally different from v0.2's historical restore-to-full rule. Values are simulated energy units and engineering fixtures, not calorie calibration or selected experimental parameters. Food yield, availability, identifiers, schedules, global pose, realized displacement, and observer accounting never enter controller observations.

Pass `controller=AssociativeController(enabled=True)` to `new_lifetime()` and `transition()` to
use the first candidate; the disabled variant uses the same decision path with neutral scores.
Its completed energy-delta update occurs only after S0 resolution. The historical default is
`scene_context_v1`; select candidate-local reuse explicitly:

```python
from seed_model.associative_memory import AssociativeMemoryConfig
from seed_model.memory_controller import AssociativeController

controller = AssociativeController(memory_config=AssociativeMemoryConfig(
    representation="candidate_local_v1"))
```

The formats share one learner and controller. Historical keys include ordered pooled context plus
six candidate/action/energy fields (14 fields with four pools per eye); candidate-local keys
contain only those six fields. State records its format and cannot be supplied to the other.
Candidate-local reuse can alias differing scenes; logical bounds do not estimate Python overhead,
computation, or energy.

## Next work item

Specify, before running, a controlled S0 comparison of both representations and matched disabled
control with fresh evaluation cases, disjoint smoke cases, provenance, outcomes, and analysis.
Account for the survival ceiling and preserve EXP-001's original primary endpoint. This task has
not run that comparison.
