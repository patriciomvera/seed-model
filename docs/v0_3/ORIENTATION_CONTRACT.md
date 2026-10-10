# Expanded orientation contract for EXP-006

**Status: historical architecture contract; v0.3 development stage CLOSED — 2026-10-10.**

EXP-006 completed its declared evaluation, including relative-action selection.
See the [closure](V0_3_CLOSURE.md) for outcomes and attribution limits. The stage
updates below retain their historical implementation-time status; they do not
describe pending closure work or constitute a frozen experimental protocol.

This contract defines a narrow direction for expanding ideal self-orientation with bounded visual tracking and short-horizon motion estimation. It supplies an implementation and later memory integration boundary; it makes no claim that prediction, interception, tracking, or learning has occurred. It does not authorize an experiment, a runner, a manifest, or a change to the current organism.

**Implementation status (EXP-006 Step 1):** `seed_model.visual_orientation` now implements
current visual-surface geometry and per-ray provenance from permitted binocular inputs. It is not
used by any organism path. Temporal correspondence, velocity estimation, prediction, learned
calibration, motor integration, and EXP-006 evaluation remain pending.

The Step 1 status above is historical and is superseded by this Step 2 update.

**Implementation update (EXP-006 Step 2):** `seed_model.visual_tracking` now independently
implements one bounded temporal correspondence hypothesis and egocentric external-orientation
estimates over Step 1 records. No organism path uses either module. Prediction for interception,
motor integration, learned calibration, and EXP-006 evaluation remain pending.

**Implementation update (EXP-006 Step 3):** `seed_model.visual_prediction` now provides an
independent immutable one-transition constant-velocity surface forecast from a current matched
tracking update. No organism path uses the predictor. Motor integration, acquired calibration,
and EXP-006 evaluation remain pending.

**Historical standalone update (EXP-006 Step 4):** `seed_model.visual_guidance` and the optional
`AssociativeController.decide(..., guidance=...)` input now connect a complete current tracking
update to one visible compact-candidate proposal. The adapter validates the caller's expected
transition, retained reconstruction provenance, current ray sample distances, tracking evidence,
and finite geometry before any ROM/RNG use. Missing, initialized, ambiguous, replaced, zero-motion,
degenerate, or unavailable prediction evidence leaves the inherited proposal unchanged; stale or
inconsistent supplied evidence raises without mutating caller state or consuming controller RNG.

For a uniquely matched current candidate, the installed rule is motion-only:

```text
observed_surface_bearing = atan2(representative_body.y, representative_body.x)
lead_correction = wrap_angle(predicted_bearing - observed_surface_bearing)
guided_bearing = wrap_angle(segment.center_bearing_rad + lead_correction)
guided_action = inherited _directed_action(guided_bearing)
```

This deliberately retains the inherited segment-centre approach convention: the forecast adds
angular lead but never replaces measured segment geometry, adds distance braking, waits, new motor
primitives, an interception solution, or pursuit after visual loss. A zero vector and an angular
correction at or below `1e-12` radians retain the original action; discrete motor quantization may
also make an eligible guided proposal identical. Candidate keys are built from each actual proposal
before associative scoring, and only the selected issued approach key enters inherited delayed
credit. Guidance is installed behaviour, not acquired memory, and remains available whether the
associative learner is enabled or disabled. Avoid, persist, explore, recovery, and remembered-place
authority remain unchanged. When selected, pursuit state stores observed segment bearing minus the
issued turn, never a predicted bearing.

At that standalone stage, simulation tracking-lifecycle integration, acquired calibration, and
EXP-006 evaluation remained pending.

**Implementation update (EXP-006 Step 5):** The Step 4 adapter is now connected, opt-in, to the
`moving_prey` lifetime engine (for both `moving=True` and `moving=False`). Activate it only with
`new_lifetime(..., guidance_enabled=True, controller=AssociativeController(...))`; bodily
orientation and an explicit controller are required, and controller `enabled=False` keeps
associative learning disabled while allowing installed guidance. The default remains disabled.

At each actual pre-action transition `t`, the engine activates due prey, obtains the current ray
observation, reconstructs compact surfaces using the already-integrated orientation, updates the
bounded tracker once, passes its current input to the controller, and then runs existing
recovery/return arbitration and physical resolution. The returned `t + 1` state carries the
tracker processed at `t`; the result's next observation is never processed a second time. Feeding
and terminal body updates retain their inherited lifecycle semantics.

Missing or ambiguous updates can retain older tracker evidence as bounded history, but offer no
guidance; their current envelope is validated without requiring that older evidence to masquerade
as a current candidate. Stale updates and inconsistent current matched evidence still raise.
Reconstructed compact patches above the explicit tracking spread bound are excluded only from
tracking, with passive rejected-ordinal diagnostics; the same ray observation remains available to
ordinary ROM and associative candidate selection. Passive lifetime diagnostics retain tracking
timestamps and estimates, prediction availability, proposals, selection change, and whether the
proposal was actually issued after authority arbitration. Recovery or return never records a
displaced guided approach as newly executed. Acquired calibration and EXP-006 evaluation remain
pending.

**Proposed next boundary â€” relative-motion action learning:** The installed predictor can alter an
inherited visible-approach proposal, but it does not learn whether to approach, reorient, or wait.
That missing action-choice capability is specified in the
[experience-memory-decision contract](EXPERIENCE_MEMORY_DECISION_CONTRACT.md). It is not
implemented by EXP-006 Steps 1â€“5. In particular, learned calibration of a velocity multiplier
would revise an estimate but would not supply separate acquired action values, exploration, or
consequence-based selection among approach, reorientation, and wait.

**Implementation update (EXP-006 Step 6A):** `seed_model.relative_motion_memory` now provides
the standalone `relative_motion_action_v1` typed key boundary and immutable bounded acquired
action-value state. It validates that candidate, tracking, and optional prediction evidence refer
to the same current compact observation; unknown motion remains distinct from observed zero.
Its values use the existing completed energy-delta delayed-credit arithmetic, expiry, and
deterministic eviction. It performs no alternative construction, controller selection,
exploration, lifecycle integration, or default-path change. The established authority ordering
remains recovery > avoidance > visible-target interaction > remembered-place return/search >
persist/explore.

**Implementation update (EXP-006 Step 6B):** `seed_model.relative_motion_selector` now supplies
an opt-in standalone selector for exactly one already-considered visible candidate. It validates
the current guidance/reconstruction evidence, constructs and deduplicates approach,
reorientation, and wait commands, retrieves bounded action values, and can use caller-owned
exploration. It does not call the ROM, select between candidates, advance a lifetime, append a
trace, or bypass recovery, avoidance, or return. Integration remains pending at the visible-target
interaction boundary.

**Implementation update (EXP-006 Step 6C):** The moving-prey lifetime engine now exposes an
explicit disabled-by-default relative-action option. It preserves the existing tracking pass and
legacy candidate choice, then permits action selection only for the same currently matched
candidate after recovery and return authority checks. Relative values complete after resolved
energy consequences in separately owned state. Default lifetimes and controller behavior remain
unchanged; evaluation remains pending.

## Inspected baseline

This contract was prepared against commit `f3c545ac46b71500f303c12f6e0004c2c8480836`. Relevant implementation paths inspected were `v0_3/seed_model/orientation.py`, `morphology.py`, `binocular.py`, `instinct.py`, `memory_controller.py`, `associative_memory.py`, `spatial_memory.py`, and `moving_prey.py`, together with the v0.3 orientation, experience, architecture, and EXP-005 documents.

`orientation.py` currently adapts resolved bodily motion into pre-transition body axes and integrates each permitted completed displacement and signed rotation once into an `(x, y, heading_rad)` frame whose origin and heading are newborn-relative. This integration is ideal. Improving self-localization precision, adding drift, or adding a correction system is not the proposed intervention.

The installed ROM retains only a bounded angular cue offset and loss age. It corrects that cue by its issued turn while a compact cue is briefly absent; it neither establishes object identity nor estimates an independently moving candidate's velocity. Spatial memory stores one acquired positive-energy internal place, not a moving-object model. EXP-005 demonstrated capture and architectural utility in its evaluated `static_small` and `moving_slow` world, but did not establish predictive interception or learned tracking.

## Scope, responsibility, and ownership

The existing self-motion integrator remains the foundation. The proposed orientation subsystem has four separate conceptual responsibilities:

| Responsibility | Installed mechanism and input | Output and owner |
| --- | --- | --- |
| Self-orientation | Integrate completed `forward`, `lateral`, and `rotation_rad` body feedback exactly once. | Newborn-relative position `(x, y)` in world-length units and `heading_rad` in radians; orientation owns it for one life. |
| Perceptual tracking | Maintain at most one bounded hypothesis joining current and recent permitted ray evidence. | A candidate hypothesis with observation provenance, age, and matching status; temporary tracking state owns it. |
| Motion estimation | Transform reliably matched visual-surface estimates into the newborn-relative frame and compensate completed self-motion. | Estimated candidate displacement and velocity in internal world-length units per completed transition. |
| Prediction | Apply a bounded short-horizon estimate only while the track is valid. | Estimated future internal position, horizon, validity, and confidence; orientation owns the estimate, not action authority. |

An orientation estimate is not a command. A motor adapter may convert an eligible current visual candidate plus its estimate into a proposal using the existing legal turn/forward repertoire. Existing arbitration alone decides whether that proposal is issued. No generic plugin framework or package refactor is implied.

### Fields, frames, units, and timing

`OrientationState` remains the internal newborn-relative frame: +x is the birth heading, +y is birth-left, and angles are radians counter-clockwise. A proposed observation record contains: `transition_index`; one or more `(eye, ray_index, distance)` samples; each sample's known eye-origin offset and ray bearing in body axes; an estimated visible-surface location in internal coordinates; and a bounded uncertainty description. Distances and positions use inherited world length units; bearings and headings use radians; velocity uses world-length units per completed transition; ages and horizons use completed transitions.

The current observation is interpreted with the already integrated orientation from prior transitions. A record belongs to the current pre-action transition. Completed bodily feedback belongs to the just-resolved transition and is integrated once afterwards. Tracking owns only its temporary hypothesis and recent evidence; calibration, if later added, owns only its acquired parameters; the simulator owns physical truth and diagnostics.

### Implemented egocentric external orientation

Step 2 retains at most one prior compact-surface observation and its already-integrated internal
orientation. For a uniquely matched current observation separated by `dt` completed transitions,
it reports the current body-relative representative, range, bearing, and these distinct
finite-interval quantities:

```text
v_surface = (s_t - s_previous) / dt
v_self = (p_t - p_previous) / dt
relative_translation_body = rotate(-theta_t, v_surface - v_self)
range_rate = (range_t - range_previous) / dt
bearing_rate = wrap_angle(bearing_t - bearing_previous) / dt
```

`v_surface` is external sampled-surface motion in the newborn-relative frame. It determines the
stationary/moving classification. `relative_translation_body` is only translational relative
velocity expressed in current body axes; it is not a complete derivative in a rotating body
frame. Range and bearing are derived from the current body-relative representative. Positive
bearing rate is left/counter-clockwise and negative is right/clockwise. Bearing rate includes the
organism's own rotation: a stationary surface can shift right visually while the organism turns
left. A degenerate near-zero range has no bearing or bearing rate.

The reference engineering configuration is deliberately small and provisional: continuity base
distance 0.25 world units, maximum surface speed 2.0 world units/transition, ambiguity separation
0.05 world units, maximum velocity observation gap 4 transitions, expiry 8 transitions, maximum
accepted patch spread 2.0 world units, motion/range deadbands 0.05 world units/transition, and
bearing deadband 2 degrees/transition. Patch spread expands a continuity gate but is neither a
calibrated positional error nor an identity probability. Angular wrap uses `[-pi, pi)`; intervals
near the wrap boundary are finite-interval interpretations, not exact instantaneous motion.

On first sight, ambiguity, a missing observation, or an expired/replaced track, unavailable
motion fields remain explicit. Timestamp order is strict and uses actual transition indices;
skipped transitions count toward matching gaps and expiry. A replacement starts a fresh track and
does not carry prior velocity. Candidate ordinal, eye, ray index, and segment order are current
observation structure only, never persistent identity.

### Implemented one-step visual prediction

The Step 3 predictor accepts a complete `VisualTrackingUpdate`, preventing independently supplied
positions and velocities from referring to different observations. Eligibility requires a current
observed `matched` correspondence, retained evidence consistent with that estimate, a finite
numeric surface velocity, and the corresponding current internal orientation. Initialization,
replacement, missing evidence, ambiguity, and unavailable velocity return immutable unavailable
records with their reason. No stale extrapolation across visual loss is exposed.

The only supported engineering lead is one transition. For evidence at pre-action transition `t`:

```text
predicted_surface_internal = current_surface_internal + surface_velocity_internal
future_surface_in_current_body = rotate(-current_heading,
                                        predicted_surface_internal - current_internal_position)
```

The target timestamp is `t + 1`. The second point is expressed relative to the organism's
**current** position and heading, not its unknown future pose after an action. It is therefore not
an interception solution and does not subtract self motion. Predicted range and bearing use that
current-body frame; a near-zero range has no meaningful bearing.

Prediction uses the numeric velocity, including nonzero values inside the tracking motion
deadband. The approximately-stationary classification does not zero a measured velocity, while a
measured zero vector remains valid. The predicted point continues a sampled surface
representative; it is not a prey center, object identity, guaranteed meeting point, real
observation, or learning signal. Prediction history, error learning, calibration, energy, food,
capture, and observer labels remain outside the operation.

## Permitted observation and geometry boundary

Permitted inputs are the existing ordered `(left, right)` binocular distance profiles; known body-fixed sensor geometry and bin-center sampling conventions; current internal orientation; completed bodily feedback; elapsed transitions; bounded organism-owned tracking state; and a future separately owned calibration state. Permitted derived values include internal coordinates computed from those inputs.

The tracker must not receive simulator object IDs, true prey centers, velocities, trajectories, orbit parameters, availability schedules, capture IDs, global poses, or observer diagnostics.

For an actual finite ray sample, let `o_e` be that eye's body-frame origin, `beta_ei` the known body-frame ray bearing, and `d_ei` its reported first-surface distance. Its estimated surface location in body axes is:

```text
s_body = o_e + d_ei * (cos(beta_ei), sin(beta_ei))
```

Rotating `s_body` by the current internal heading and adding current internal position yields an estimated visible surface location in the newborn-relative frame. This uses eye origins, not an invented body-center distance. It is an estimate of a sampled surface, not a true prey center or an object identity.

The inherited merged segments are useful local geometry, but combine samples from both eyes. A segment minimum distance and center bearing must never silently become an exact body-centered observation of one point. An implementation must either retain explicit per-sample provenance (eye, ray index, origin, bearing, distance) for the samples used to form a surface estimate, or state and expose a documented approximation with its uncertainty. Sensor geometry does not confer identity: a compact candidate can be food, an obstacle, or another visible surface.

## Minimal bounded tracking contract

The initial direction is exactly one active candidate hypothesis. It may retain a configurable, bounded recent-evidence ring sufficient for displacement estimation, never an unbounded history. All following configuration values are explicit and bounded: maximum evidence records `N` (records); maximum track age and missing age (completed transitions); spatial, bearing, range, and surface-consistency gates (world-length units or radians as applicable); minimum evidence count; maximum velocity magnitude (world-length units/transition); prediction horizon `H` (completed transitions); and confidence thresholds (unitless engineering scores). Their values must be chosen in a later focused design, not tuned to EXP-005 trajectories or outcomes.

1. Initialize a track only from a current eligible compact local observation with retained sample provenance. Store its estimated surface location, transition, uncertainty, and no velocity.
2. On a later observation, compare each eligible compact observation with the previous predicted surface region using only permitted continuity: gated internal location, range/bearing change, compatible sample provenance, elapsed age, and declared uncertainty. A segment index is not a correspondence key.
3. Choose the smallest declared deterministic match key, for example normalized innovation, then range difference, then bearing difference, then stable current observation order. Equal keys take that stable order. If no unique eligible result remains under the declared tie rule, treat the result as ambiguous rather than inventing correspondence.
4. A reliable match appends bounded evidence, updates the estimated displacement after self-motion compensation, and may produce velocity. Missing, inconsistent, or ambiguous evidence reduces validity/confidence and increments bounded missing age.
5. On expiry, excessive missing age, or failed consistency, clear velocity history. A later eligible observation can start a new track; replacement is explicit and never carries the old velocity. Reacquisition is a new correspondence unless the declared gates establish the old hypothesis before expiry.

A stationary candidate should estimate approximately zero displacement after self-motion compensation; that is an estimate subject to uncertainty, not a special label. During a self-turning transition, previous evidence must be transformed through the completed internal motion before comparison, so changing body bearings are not treated as target motion. Missing evidence is a valid outcome: it must not create indefinite pursuit or an invented stationary target.

## Timing and prediction semantics

For each transition, the proposed causal order is:

```text
activate scheduled prey in simulator
→ obtain current controller observation
→ interpret it with already-integrated internal orientation
→ compare it with earlier predictions
→ update bounded tracking and construct current proposals
→ select candidates and arbitrate motor authority
→ resolve one physical transition and consequences
→ integrate completed bodily movement exactly once
→ update declared memory and lifecycle state
```

A future observation cannot influence an earlier action. The initial engineering proposal is short-horizon constant velocity in the newborn-relative frame:

```text
predicted_position = estimated_position + estimated_velocity * horizon
```

`horizon` is a configured positive number of completed transitions and must not exceed `H`. The result is an estimated visible-surface destination, with explicit valid/invalid status and unitless confidence; it is not a calibrated probability, true target center, or guaranteed interception point. Sampling gaps, changing visible surfaces, occlusion, and ambiguous matching must remain represented as uncertainty or invalidity.

## Motor authority and associative credit

Recovery, avoidance, energy/weakness rules, collision handling, and the existing legal motor repertoire remain unchanged. In the first integration, anticipation may refine approach to a currently visible eligible candidate only. It introduces no higher-priority pursuit mode. With missing or unreliable visual evidence, normal arbitration and fallback apply; authority to pursue an unseen moving candidate requires a separate documented extension.

The ordering remains:

```text
recovery > avoidance > visible approach > remembered-place return/search > persist/explore
```

For visible approach, candidate-specific orientation-refined motor proposals are prepared before associative scoring, so each association key describes the action actually being evaluated. The final issued action is then determined by existing selection and authority. A new associative trace entry is committed only for the eligible approach action actually issued; an overridden orientation or ROM proposal is not recorded as executed. Keep four distinct records where relevant: ROM proposal, orientation-refined proposal, final issued action, and effective physical movement after weakness/collision resolution.

Any pursuit working state must be corrected by the issued turn, not a displaced proposal. Predicted evidence is never written as a new visual observation. With the extension disabled, tracking state is absent/empty, estimates are invalid, confidence is neutral, no orientation proposal is offered, no calibration is read or updated, and the legacy action, state, and RNG path must be equivalent. Distance-dependent braking, new primitives, and longer unseen-target pursuit are separate interventions outside this contract.

## Proposed relative-motion action-choice extension

This section is a design boundary, not installed controller behavior. Its behavioral objective is
to let an organism acquire different preferences for different **perceived** relative-motion
situations. Available information is limited to current visible compact-surface geometry, tracking
availability/correspondence, estimated body-frame relative translation, range and bearing change,
one-step prediction availability, and current internal energy. These remain finite-interval visual
estimates; they are not prey identity, true prey velocity, a trajectory, availability, capture
metadata, or simulator pose.

Larval zebrafish hunting is a behavioral reference, not an implementation template. Lagogiannis
et al. (2020), cited in the [biological benchmark direction](BIOLOGICAL_BENCHMARK_DIRECTION.md),
documents experience-dependent changes in components of larval hunting sequences and capture
success. That finding motivates inspecting visually guided action sequences and coordination. It
does **not** demonstrate that this organism should wait, identify a matching state
representation, validate this simulator, or prescribe a situation-to-action rule. The hypothesis
that a Seed organism may acquire useful brief waits is therefore empirical and may fail.

### Proposed action set and authority

For one currently visible candidate with a current reliable matched track, action selection would
compare these physically permitted alternatives before associative scoring:

| Alternative | Proposed command | Status |
| --- | --- | --- |
| Guided approach | Existing one-step bearing-corrected `_directed_action` result. | Installed proposal generator; learned selection among alternatives is proposed. |
| Reorientation | The selected existing discrete turn with `forward=0.0`. | New motor combination and proposed action alternative. |
| Brief wait | `(turn=0.0, forward=0.0)` for exactly one normal transition. | New motor combination and proposed action alternative. |

Neither new alternative introduces a continuous turn support, new forward magnitude, distance
braking, unseen pursuit, or an interception solver. A wait expires after its one normal transition:
the next transition senses and decides again. World time, prey motion, sensing, metabolic
accounting, collision/contact processing, and possible physical capture continue. Requesting zero
translation is intentional and is not evidence of blocked locomotion for recovery. Under the
current engine, metabolic cost is charged on every completed transition; there is no separate
movement-energy charge and no assumption that waiting saves energy.

Recovery and avoidance retain their existing priority. A return/search decision retains its
existing priority over persist/explore. The proposed alternative set is available only after those
authorities and only for a currently visible candidate with reliable current tracking. Missing,
ambiguous, replaced, overspread, degenerate, or unavailable prediction evidence falls back to the
installed visible approach proposal; target disappearance falls back to existing persist/explore.
No inferred target is pursued through loss.

## Memory boundary and future calibration

Existing associative memory remains bounded energy-value memory over local candidate/action keys and completed energy change. Existing spatial memory remains one positive-energy place anchor. Neither is a tracker, velocity store, or motion-calibration container. Temporary tracking state is born empty, bounded, and may be reset on loss without erasing acquired calibration.

A later calibration interface should be narrow and separately owned: a bounded scalar velocity-estimate gain, with declared default and allowed range, is the recommended first candidate. On a later reliably matched observation, it may compare the prediction made before the intervening transition with the later estimated surface location and use that observable prediction error to revise the gain. The exact learning rule, eligibility settings, bounds, and experimental conditions remain a separate focused design decision.

Calibration must exclude ambiguous matches, target replacement, expired tracks, and predictions without reliable later correspondence. It corrects a previously issued prediction only after evidence arrives; it does not use energy outcome as prediction error. A meal therefore does not credit an arbitrary visual track. Feeding preserves organism state. Independent newborns start with declared calibration defaults and no inherited experience.

## Hypotheses and verification needs

The testable expectations are deliberately non-directional where appropriate:

- Self-motion compensation should reduce false apparent target motion in controlled geometry checks.
- Short-horizon prediction may improve, fail to improve, or worsen feeding.
- A learning claim requires acquired calibration to change from experience; installing a predictor alone is insufficient.
- Candidate aliasing, sparse rays, and near-mouth visual gaps remain limitations.

Future focused engineering checks should cover geometry and frame consistency; stationary and moving candidates; self-turning; ambiguity, loss, expiry, replacement, and reset; state bounds; prediction timing; unchanged authority; issued-action-only associative credit; and disabled-path action/state/RNG equivalence. These checks are requirements for later work, not implemented or run by this documentation task.

## Planned EXP-006 comparison direction

The planned comparison basis retains EXP-005's `static_small` and `moving_slow` world definitions, morphology, sensing, prey motion, capture rules, energy rules, and 1,024-transition horizon. A later matched comparison should distinguish the legacy organism, installed anticipation, and any subsequent acquired calibration. It does not freeze arm counts, seeds, manifests, analysis, or a scientific protocol here. EXP-005 cases have already been examined; any reuse must be called a known-case comparison, not unseen validation. Historical experiments and artifacts remain intact. Olfaction remains a future v0.4 direction.
