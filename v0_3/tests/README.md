# v0.3 engineering checks

The executable tests in this directory verify inheritance and package boundaries only. They
compare representative geometry, rays, collision, and local-ROM decisions with v0.2. ROM cases
cover explore, approach, avoid, persist, persistence expiry, and approach-to-persist transition,
including actions, modes, working state, and post-decision RNG state. They also verify energy,
contact, feeding continuity with non-empty working state, non-mutating lifetime reset behavior,
historical full-strip pixel preprocessing, RNG reproducibility, pose-independent local decisions,
and independent package imports.

They do not test survival, learning, memory utility, V03-H1 through V03-H4, real encoder
latents, or scientific outcomes. The pose check verifies the present wrapper behavior; it is not
a general proof against every future information leak. Real encoder validation remains pending.

Static-foraging checks additionally cover visible, occluded, depleted, and deterministically
reappearing food; movement, collision, contact, one-time consumption, next observation, additive
energy accounting, near-exhaustion ordering, terminal behavior, controller boundaries, and
reproducibility. They are engineering fixtures, not learning or survival outcomes.

Associative-memory checks cover local-key acquisition, exact delayed-credit arithmetic including
duplicate keys, distinct key ages, an empty trace, and an occurrence outside the credit window;
revision through immediately preceding controller-selected keys, bounded trace retention, age
expiry, deterministic eviction, representation rejection before every controller path or RNG
draw, neutral-controller equality with ROM modes and RNG state, approach-only learned action
influence from internally consistent controlled experience, avoidance/persist authority, and
integrated post-outcome update/reset for both key formats using reference settings. They do not
demonstrate preference, survival improvement, navigation, or any hypothesis result.

`test_exp003_verification_closure.py` adds controller-path regressions for recovery/return
precedence, associative-credit suppression, the exact return budget, lifecycle, and RNG
neutrality. `test_spatial_memory.py` retains the autonomous acquisition-and-return fixture.
These are mechanism checks, not EXP-003 evaluation results.

`test_visual_orientation.py` checks the standalone EXP-006 Step 1 visual geometry helper:
per-ray eye/ray provenance, bin-center reconstruction, newborn-relative transforms, inherited
compact-segment ordering, no-hit and invalid-input handling, and non-mutation. It does not test
tracking, prediction, calibration, motor use, or experiment outcomes.

`test_visual_tracking.py` checks EXP-006 Step 2's bounded external-orientation estimates for
first sight, controlled external and self motion, equal translation, elapsed-time/angular wrap,
reordering, ambiguity, misses, expiry, replacement, reset, timestamp rejection, and a Step 1
reconstruction input. These controlled surface records do not identify objects or validate an
interception mechanism.

`test_visual_prediction.py` checks EXP-006 Step 3's one-transition extrapolation, zero and
sub-deadband numeric velocity, current-body coordinates, unavailable tracking states, timestamps,
input consistency, immutability, and a forecast created before its later controlled observation.
These are installed-mechanism checks, not evidence of pursuit, interception, or learning.

`test_visual_guidance.py` checks EXP-006 Step 4's opt-in reconstruction/tracking/prediction input,
motion-only segment-bearing correction, zero and quantized fallbacks, one-candidate scope,
issued-action key/credit semantics, enabled and disabled associative settings, non-approach
neutrality, stale-evidence rejection before RNG use, and observed-cue working-state correction.
They do not integrate a tracking lifecycle into a simulator or evaluate predictive behaviour.

`test_moving_prey_visual_guidance.py` checks EXP-006 Step 5's disabled-path equivalence, activation
requirements, real lifetime reconstruction/tracking/guidance action influence, static and moving
engine variants, exactly-once tracking timing, oversized-patch fallback, and newborn reset. These
are controlled engineering integrations, not an EXP-006 runner or scientific evaluation.
