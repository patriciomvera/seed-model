"""Phase 3-E (online accommodation) — the one configuration module.

Phase 3-D asked whether a **frozen** ``f_self`` notices autonomous world change. Phase 3-E
asks the next question, and only that one:

    when the world starts changing on its own, does the agent observe its own prediction
    error, rewrite its forward model immediately, and predict better on the transitions that
    follow — without forgetting the consequences of its own actions?

The target is **not** perfect prediction and not zero residual. It is *measurable recovery*
after a perceptually effective autonomous change.

**Exploratory, and labelled as such.** Every scientific value here carries
:data:`CONFIGURATION_STATUS` ``exploratory_candidate``: reversible, manifested and hashed,
but not frozen and not approved. Phase 3-E confirms nothing and never opens the sealed
confirmatory split.

**Three things are inherited, not re-decided.**

``optimizer family, weight decay, gradient clipping, prediction loss``
    Taken from the authoritative Stage B / online-bridge training convention
    (:mod:`seed_world.stage_b_config`). Phase 3-E introduces no new training recipe.
``the online learning rate``
    Exactly ``0.1 x`` the authoritative offline base learning rate — one fixed value, no
    scheduler, and **no sweep**. It is derived here (:data:`ONLINE_LEARNING_RATE`) rather
    than typed, so it cannot drift away from the base it is defined against.
``layouts, RNG domains, resets, morphology, encoder``
    The Phase 3-D infrastructure, unchanged. Phase 3-E opens **discovery and validation**
    layouts only.

**The one deliberate departure: the reset interval.** Phase 3-D's candidate interval is 32,
and motion onset in this design falls at transition 64 — an exact multiple of 32, so every
onset would coincide with a teleport and the measured "shock" would be a reset artifact
rather than a world-change artifact. That is precisely the "unless it prevents valid
exposure" case, so the interval moves to :data:`RESET_INTERVAL` (40), which divides neither
64 nor any window boundary. The reset *policy*, its randomness domain, its pose-validity rule
and its collision semantics are untouched.
"""

from __future__ import annotations

from typing import Any, Dict, Tuple

from seed_world import phase3d_config as p3d
from seed_world import stage_b_config as sbcfg

# ---------------------------------------------------------------------------
# Identity (structural).
# ---------------------------------------------------------------------------

EXPERIMENT_ID: str = "phase_3e_online_accommodation_v1"
PROTOCOL_VERSION: str = "swm-p3e-0.1-exploratory"
PHASE: str = "exploratory online accommodation (NOT confirmation)"

#: Every scientific value in this module is reversible, recorded, and explicitly not frozen.
CONFIGURATION_STATUS: str = "exploratory_candidate"

#: Phase 3-E evaluates the v0.2 primary binocular package only.
ARM: str = p3d.ARM

INTERPRETATION_LIMIT: str = (
    "exploratory engineering result on one bounded configuration and one fixed online "
    "learning rate; it establishes nothing about self/world individuation, preregisters no "
    "direction, and confirms nothing")

# ---------------------------------------------------------------------------
# Splits. The confirmatory split is named ONLY so it can be refused.
# ---------------------------------------------------------------------------

#: The only splits Phase 3-E may open. Calibration is deliberately excluded as well: this
#: phase was authorised for discovery/validation layouts, and a narrower door is the safe one.
OPENABLE_SPLITS: Tuple[str, str] = (p3d.SPLIT_DISCOVERY, p3d.SPLIT_VALIDATION)
SEALED_SPLITS: Tuple[str] = p3d.SEALED_SPLITS

# ---------------------------------------------------------------------------
# Exposure — one continuous stream per (checkpoint, layout, stream).
# ---------------------------------------------------------------------------

#: Transitions with the object present but static. The agent's own policy runs throughout.
STATIC_TRANSITIONS: int = 64
#: Transitions after the object begins autonomous motion. Motion onset is the ONLY
#: environmental intervention in the whole stream.
MOVING_TRANSITIONS: int = 256
TRANSITIONS_PER_STREAM: int = STATIC_TRANSITIONS + MOVING_TRANSITIONS
#: The simulation step at which the autonomous law switches on.
MOTION_ONSET_STEP: int = STATIC_TRANSITIONS

#: The bounded factorial of experimental units. Streams, layouts and checkpoints are the
#: experimental units; individual transitions are never independent replicates.
STREAMS_PER_LAYOUT: int = 4
N_DISCOVERY_LAYOUTS: int = 2
N_VALIDATION_LAYOUTS: int = 2
N_LAYOUTS: int = N_DISCOVERY_LAYOUTS + N_VALIDATION_LAYOUTS
N_CHECKPOINTS: int = len(p3d.BRIDGE_REPLICATES)

#: The smoke shape — the same code and the same configuration, one unit of each.
SMOKE_N_CHECKPOINTS: int = 1
SMOKE_N_LAYOUTS: int = 1
SMOKE_STREAMS_PER_LAYOUT: int = 1

MODE_SMOKE: str = "smoke"
MODE_FORMAL: str = "formal"
MODES: Tuple[str, str] = (MODE_SMOKE, MODE_FORMAL)

# ---------------------------------------------------------------------------
# Resets (see the module docstring for why the interval moves).
# ---------------------------------------------------------------------------

RESET_INTERVAL: int = 40
RESET_INTERVAL_RATIONALE: str = (
    "Phase 3-D's candidate interval of 32 divides the motion-onset transition (64) exactly, "
    "so every onset would coincide with a reset teleport and the measured onset surprise "
    "would be a reset artifact. 40 divides neither the onset nor any reporting-window "
    "boundary, and spreads resets at the same density across the static, early-moving and "
    "late-moving windows. The reset policy, its RNG domain, its pose-validity rule and the "
    "collision semantics are unchanged.")

# ---------------------------------------------------------------------------
# The online predictor: inherited convention, one fixed learning rate.
# ---------------------------------------------------------------------------

#: The authoritative offline base learning rate (v0.1 ``predictor_config.LEARNING_RATE``,
#: carried into Stage B and into the online random-walk bridge).
OFFLINE_BASE_LEARNING_RATE: float = sbcfg.LEARNING_RATE
#: The task's fixed scale. There is exactly one online learning rate and no sweep.
ONLINE_LR_SCALE: float = 0.1
ONLINE_LEARNING_RATE: float = ONLINE_LR_SCALE * OFFLINE_BASE_LEARNING_RATE

OPTIMIZER: str = sbcfg.OPTIMIZER                     # AdamW
WEIGHT_DECAY: float = sbcfg.WEIGHT_DECAY
GRAD_CLIP_NORM: float = sbcfg.GRAD_CLIP_NORM
#: One transition per update. Anything larger would stop being online.
ONLINE_BATCH_SIZE: int = 1
LR_SCHEDULER: None = None
PLASTIC_FROM_FIRST_TRANSITION: bool = True

#: The prediction loss is the Stage B training loss, unchanged: the equal-eye mean of the
#: complete v0.1 composite ``cosine + 0.10 * MSE``. The *reported* residual is cosine only,
#: per the Stage B metric contract - the two are never conflated.
TRAINING_LOSS: str = "equal-eye mean of (cosine + 0.10 * MSE)  [stage_b_model.binocular_loss]"
REPORTED_RESIDUAL: str = ("per-transition equal-eye mean cosine distance "
                          "[phase3d_factorial.per_transition_error]")

# ---------------------------------------------------------------------------
# Reporting windows, in transitions, measured on the PRE-UPDATE residual series.
# ---------------------------------------------------------------------------

#: ``[0, STATIC_TRANSITIONS)`` - the static baseline.
STATIC_WINDOW: Tuple[int, int] = (0, STATIC_TRANSITIONS)
#: The immediate post-onset shock. Short on purpose: it is the *immediate* increase.
SHOCK_WINDOW_LEN: int = 8
SHOCK_WINDOW: Tuple[int, int] = (MOTION_ONSET_STEP, MOTION_ONSET_STEP + SHOCK_WINDOW_LEN)
#: Early and late moving windows of equal length, taken from the two ends of the moving phase.
MOVING_WINDOW_LEN: int = 64
EARLY_WINDOW: Tuple[int, int] = (MOTION_ONSET_STEP, MOTION_ONSET_STEP + MOVING_WINDOW_LEN)
LATE_WINDOW: Tuple[int, int] = (TRANSITIONS_PER_STREAM - MOVING_WINDOW_LEN,
                                TRANSITIONS_PER_STREAM)
#: The whole moving phase.
MOVING_WINDOW: Tuple[int, int] = (MOTION_ONSET_STEP, TRANSITIONS_PER_STREAM)

# ---------------------------------------------------------------------------
# The sensory-existence guard (§2) — fixed targets, and the ray-aligned ladder.
# ---------------------------------------------------------------------------

#: Median rays the object must occupy across the whole visual system (both eyes summed),
#: over transitions in which it is visible before and after the world update. The Phase 3-D
#: exploratory configuration reached a median of FOUR; this is the value that must double.
MIN_MEDIAN_OCCUPANCY_RAYS: float = 8.0
#: Median world-caused retinal displacement of the object, in ray bins, per transition while
#: co-visible. Measured from a FIXED viewpoint so the agent's own motion cannot contribute.
MIN_MEDIAN_DISPLACEMENT_BINS: float = 2.0
#: Fraction of co-visible moving transitions whose rendered strip changes because of the
#: object's own motion alone.
MIN_RENDERED_CHANGE_RATE: float = 0.75
#: Fraction of those transitions whose ENCODED latent is non-identical for the same reason.
MIN_LATENT_CHANGE_RATE: float = 0.75

#: Ladder rung ``k``: occupancy target ``8 + 2k`` rays and displacement target ``2 + 0.5k``
#: ray bins, both expressed at the measured reference distance and both therefore
#: ray-aligned. Radius and speed move **together**; the rung index is the only knob.
LADDER_OCCUPANCY_BASE: float = 8.0
LADDER_OCCUPANCY_STEP: float = 2.0
LADDER_DISPLACEMENT_BASE: float = 2.0
LADDER_DISPLACEMENT_STEP: float = 0.5
#: Long enough for the radius to grow by more than an order of magnitude, because the binding
#: constraint turned out not to be the ray discretization at all — see the guard's
#: ``encoded_aperture`` record.
LADDER_MAX_RUNGS: int = 24

#: The recorded hard bound on autonomous speed, inherited verbatim from the Phase 3-D
#: velocity decision. It exists so the object can never move faster than the agent's own
#: maximum forward draw; widening it would be a Phase 3-D protocol decision, which this task
#: must not reopen. The ladder clamps against it and records when the clamp binds.
SPEED_MAX_HARD: float = float(
    p3d.CANDIDATE_DECISIONS[p3d.DECISION_VELOCITY]["bounds"]["speed_max_hard"])

#: Everything the guard is allowed to look at. Predictor residuals are not on the list, and
#: :mod:`seed_world.phase3e_sensory` imports no predictor module at all.
GUARD_ADMISSIBLE_EVIDENCE: Tuple[str, ...] = (
    "world geometry", "raycasting", "rendered horizon strips", "frozen encoder output")
GUARD_FORBIDDEN_EVIDENCE: Tuple[str, ...] = (
    "predictor residuals", "prediction error", "Delta_world", "any model output")

#: Guard sampling shape. Bounded on purpose: the guard is an existence check, not a study.
GUARD_STREAMS_PER_LAYOUT: int = 1
#: Co-visible transitions whose ORDERED latent pair is encoded per rung. The unit is the
#: transition, because the transition's observation is the pair the predictor consumes.
GUARD_LATENT_SAMPLE: int = 96

# ---------------------------------------------------------------------------
# Object geometry that is NOT a knob here.
# ---------------------------------------------------------------------------

OBJECT_SHAPE: str = "opaque_circle"
OBJECT_MOTION_LAW: str = "constant_velocity_reflecting_after_onset"
OBJECT_ARENA_INSET: float = 1.0
OBJECT_NON_COLLIDABLE: bool = True
OBJECT_PARTICIPATES_IN_RAYCASTING: bool = True

# ---------------------------------------------------------------------------
# Schema versions (structural).
# ---------------------------------------------------------------------------

SCHEMA_SENSORY_GUARD: str = "phase3e-sensory-guard-1.0"
SCHEMA_MANIFEST: str = "phase3e-manifest-1.0"
SCHEMA_STREAM_RESULT: str = "phase3e-stream-result-1.0"
SCHEMA_RUN_RESULT: str = "phase3e-run-result-1.0"

TORCH_NUM_THREADS: int = p3d.TORCH_NUM_THREADS

# ---------------------------------------------------------------------------
# The causal update contract, stated once, in one place.
# ---------------------------------------------------------------------------

UPDATE_ORDER: Tuple[str, ...] = (
    "1. observe z_t",
    "2. receive the actual action a_t",
    "3. predict z_hat_t+1 with the CURRENT parameters (both models)",
    "4. observe z_t+1",
    "5. score the PRE-UPDATE prediction error of both models",
    "6. update f_online exactly once from (z_t, a_t, z_t+1)",
    "7. the updated parameters are used only from the NEXT transition onward",
)

CAUSAL_CONTRACT: Dict[str, Any] = {
    "update_order": list(UPDATE_ORDER),
    "never_updates_before_scoring_the_current_transition": True,
    "never_evaluates_a_sample_after_training_on_it": True,
    "future_transition_access": False,
    "offline_batches": False,
    "replay_from_later_in_the_stream": False,
    "encoder_frozen": True,
    "f_anchor_frozen": True,
    "updates_forward_predictor_weights_not_an_auxiliary_score": True,
    "both_models_initialised_from_the_same_formal_checkpoint_per_stream": True,
    "optimizer_state_reset_between_streams": True,
    "plastic_from_the_first_transition": PLASTIC_FROM_FIRST_TRANSITION,
    "anchor_and_online_receive_identical_observations_actions_targets_and_world": True,
}


def registered_settings() -> Dict[str, Any]:
    """Serializable record of the whole configuration, for the Phase 3-E manifest."""
    return {
        "experiment_id": EXPERIMENT_ID,
        "protocol_version": PROTOCOL_VERSION,
        "phase": PHASE,
        "configuration_status": CONFIGURATION_STATUS,
        "frozen": False,
        "approved": False,
        "arm": ARM,
        "interpretation_limit": INTERPRETATION_LIMIT,
        "splits": {"openable": list(OPENABLE_SPLITS), "sealed": list(SEALED_SPLITS),
                   "calibration_opened": False},
        "exposure": {
            "static_transitions": STATIC_TRANSITIONS,
            "moving_transitions": MOVING_TRANSITIONS,
            "transitions_per_stream": TRANSITIONS_PER_STREAM,
            "motion_onset_step": MOTION_ONSET_STEP,
            "streams_per_layout": STREAMS_PER_LAYOUT,
            "n_discovery_layouts": N_DISCOVERY_LAYOUTS,
            "n_validation_layouts": N_VALIDATION_LAYOUTS,
            "n_checkpoints": N_CHECKPOINTS,
            "one_continuous_stream": True,
            "only_environmental_intervention": "motion onset",
            "experimental_units": ["checkpoint", "layout", "stream"],
            "transitions_are_not_replicates": True,
        },
        "resets": {"policy": "periodic", "interval": RESET_INTERVAL,
                   "rationale": RESET_INTERVAL_RATIONALE,
                   "phase_3d_candidate_interval": p3d.CANDIDATE_RESET_INTERVAL,
                   "collision_semantics_changed": False},
        "online_predictor": {
            "optimizer": OPTIMIZER,
            "offline_base_learning_rate": OFFLINE_BASE_LEARNING_RATE,
            "online_lr_scale": ONLINE_LR_SCALE,
            "online_learning_rate": ONLINE_LEARNING_RATE,
            "lr_scheduler": LR_SCHEDULER,
            "learning_rate_sweep": False,
            "weight_decay": WEIGHT_DECAY,
            "grad_clip_norm": GRAD_CLIP_NORM,
            "batch_size": ONLINE_BATCH_SIZE,
            "training_loss": TRAINING_LOSS,
            "reported_residual": REPORTED_RESIDUAL,
        },
        "windows": {"static": list(STATIC_WINDOW), "shock": list(SHOCK_WINDOW),
                    "early_moving": list(EARLY_WINDOW), "late_moving": list(LATE_WINDOW),
                    "moving": list(MOVING_WINDOW),
                    "measured_on": "pre-update residuals only"},
        "sensory_guard": {
            "targets": {"median_occupancy_rays": MIN_MEDIAN_OCCUPANCY_RAYS,
                        "median_displacement_ray_bins": MIN_MEDIAN_DISPLACEMENT_BINS,
                        "rendered_change_rate": MIN_RENDERED_CHANGE_RATE,
                        "latent_change_rate": MIN_LATENT_CHANGE_RATE},
            "admissible_evidence": list(GUARD_ADMISSIBLE_EVIDENCE),
            "forbidden_evidence": list(GUARD_FORBIDDEN_EVIDENCE),
            "speed_max_hard": SPEED_MAX_HARD,
            "ladder": {"occupancy_base": LADDER_OCCUPANCY_BASE,
                       "occupancy_step": LADDER_OCCUPANCY_STEP,
                       "displacement_base": LADDER_DISPLACEMENT_BASE,
                       "displacement_step": LADDER_DISPLACEMENT_STEP,
                       "max_rungs": LADDER_MAX_RUNGS,
                       "radius_and_speed_move_together": True},
        },
        "object": {"shape": OBJECT_SHAPE, "motion_law": OBJECT_MOTION_LAW,
                   "arena_inset": OBJECT_ARENA_INSET,
                   "non_collidable": OBJECT_NON_COLLIDABLE,
                   "participates_in_raycasting": OBJECT_PARTICIPATES_IN_RAYCASTING},
        "causal_contract": CAUSAL_CONTRACT,
        "inherited_unchanged": [
            "frozen DINOv2-small encoder and its committed param_sha256",
            "the a-priori primary binocular morphology",
            "the Phase 3-D layout bank, its split assignment and its sealing",
            "the four independent RNG domains and their derivation rule",
            "the Stage B predictor architecture and its parameter count",
            "the Stage B optimizer family, weight decay and gradient clipping",
            "the five formally selected f_self checkpoints and their provenance",
        ],
        "determinism": {"torch_num_threads": TORCH_NUM_THREADS,
                        "note": ("bit-identical reproduction is guaranteed only within a "
                                 "pinned software stack and device class")},
    }


def _validate() -> None:
    """Assert the structural arithmetic at import, so a typo can never load silently."""
    assert TRANSITIONS_PER_STREAM == STATIC_TRANSITIONS + MOVING_TRANSITIONS
    assert MOTION_ONSET_STEP == STATIC_TRANSITIONS
    assert p3d.SPLIT_CONFIRMATORY not in OPENABLE_SPLITS
    assert p3d.SPLIT_CALIBRATION not in OPENABLE_SPLITS
    assert N_LAYOUTS == N_DISCOVERY_LAYOUTS + N_VALIDATION_LAYOUTS
    assert ONLINE_LEARNING_RATE == ONLINE_LR_SCALE * OFFLINE_BASE_LEARNING_RATE
    assert ONLINE_LEARNING_RATE < OFFLINE_BASE_LEARNING_RATE
    assert ONLINE_BATCH_SIZE == 1, "an online update consumes exactly one transition"
    assert LR_SCHEDULER is None
    assert MOTION_ONSET_STEP % RESET_INTERVAL != 0, (
        "motion onset must not coincide with a reset, or the onset surprise would be a "
        "teleport artifact")
    for lo, hi in (STATIC_WINDOW, SHOCK_WINDOW, EARLY_WINDOW, LATE_WINDOW, MOVING_WINDOW):
        assert 0 <= lo < hi <= TRANSITIONS_PER_STREAM
    assert SHOCK_WINDOW[0] == MOTION_ONSET_STEP and EARLY_WINDOW[0] == MOTION_ONSET_STEP
    assert LATE_WINDOW[0] >= EARLY_WINDOW[1], "the early and late windows must not overlap"
    assert set(GUARD_ADMISSIBLE_EVIDENCE).isdisjoint(GUARD_FORBIDDEN_EVIDENCE)
    assert 0.0 < SPEED_MAX_HARD <= 1.0


_validate()


__all__ = [
    "EXPERIMENT_ID", "PROTOCOL_VERSION", "PHASE", "CONFIGURATION_STATUS", "ARM",
    "INTERPRETATION_LIMIT", "OPENABLE_SPLITS", "SEALED_SPLITS",
    "STATIC_TRANSITIONS", "MOVING_TRANSITIONS", "TRANSITIONS_PER_STREAM",
    "MOTION_ONSET_STEP", "STREAMS_PER_LAYOUT", "N_DISCOVERY_LAYOUTS", "N_VALIDATION_LAYOUTS",
    "N_LAYOUTS", "N_CHECKPOINTS", "SMOKE_N_CHECKPOINTS", "SMOKE_N_LAYOUTS",
    "SMOKE_STREAMS_PER_LAYOUT", "MODE_SMOKE", "MODE_FORMAL", "MODES",
    "RESET_INTERVAL", "RESET_INTERVAL_RATIONALE",
    "OFFLINE_BASE_LEARNING_RATE", "ONLINE_LR_SCALE", "ONLINE_LEARNING_RATE", "OPTIMIZER",
    "WEIGHT_DECAY", "GRAD_CLIP_NORM", "ONLINE_BATCH_SIZE", "LR_SCHEDULER",
    "PLASTIC_FROM_FIRST_TRANSITION", "TRAINING_LOSS", "REPORTED_RESIDUAL",
    "STATIC_WINDOW", "SHOCK_WINDOW_LEN", "SHOCK_WINDOW", "MOVING_WINDOW_LEN",
    "EARLY_WINDOW", "LATE_WINDOW", "MOVING_WINDOW",
    "MIN_MEDIAN_OCCUPANCY_RAYS", "MIN_MEDIAN_DISPLACEMENT_BINS", "MIN_RENDERED_CHANGE_RATE",
    "MIN_LATENT_CHANGE_RATE", "LADDER_OCCUPANCY_BASE", "LADDER_OCCUPANCY_STEP",
    "LADDER_DISPLACEMENT_BASE", "LADDER_DISPLACEMENT_STEP", "LADDER_MAX_RUNGS",
    "SPEED_MAX_HARD", "GUARD_ADMISSIBLE_EVIDENCE", "GUARD_FORBIDDEN_EVIDENCE",
    "GUARD_STREAMS_PER_LAYOUT", "GUARD_LATENT_SAMPLE",
    "OBJECT_SHAPE", "OBJECT_MOTION_LAW", "OBJECT_ARENA_INSET", "OBJECT_NON_COLLIDABLE",
    "OBJECT_PARTICIPATES_IN_RAYCASTING",
    "SCHEMA_SENSORY_GUARD", "SCHEMA_MANIFEST", "SCHEMA_STREAM_RESULT", "SCHEMA_RUN_RESULT",
    "TORCH_NUM_THREADS", "UPDATE_ORDER", "CAUSAL_CONTRACT", "registered_settings",
]
