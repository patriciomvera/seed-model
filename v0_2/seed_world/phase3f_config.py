"""Phase 3-F (hunger-driven agent) — the one configuration module.

Phase 3-E asked whether a plastic predictor accommodates to autonomous world change. Phase
3-F asks the question the whole program has been walking toward:

    does the agent move because something is missing, and does it get better at resolving
    that lack from its own experience alone?

The governing constraint, and the reason most of this file exists, is one sentence from
``docs/V0_2_PHASE_3F_HUNGER_DRIVEN_CONTRACT.md``:

    **hunger is pressure, not direction.**

A bounded interoceptive scalar declares that a lack exists. Nothing anywhere may tell the
agent what resolves it, where it is, or whether an action makes progress toward it.

**Exploratory, and labelled as such.** Every scientific value here carries
:data:`CONFIGURATION_STATUS` ``exploratory_candidate``: reversible, manifested and hashed, but
not frozen and not approved. Phase 3-F confirms nothing and never opens the sealed
confirmatory split.

**What is inherited, not re-decided.** The morphology, the frozen encoder and its committed
``param_sha256``, the strip renderer, the unbiased random-walk policy and its action support,
the Stage B forward-model topology and loss discipline, the Phase 3-D layout bank and its
sealing, the four-domain seed-derivation idiom, and the Phase 3-E causal
``predict -> score -> update`` ordering.

**What is new, and bounded to exactly one choice each.** A full-strip perception pipeline (a
new manifested lineage, §8-§9 of the contract), a food primitive, an interoceptive hunger
state, one recurrent integrator, one drive-value head, one temporal-difference rule, one
candidate-action set, one exploration schedule, and one consolidation rule. There is no
sweep of any kind.
"""

from __future__ import annotations

import math
from typing import Any, Dict, Tuple

from seed_world import phase3d_config as p3d
from seed_world import policy as POL
from seed_world import stage_b_config as sbcfg

# ---------------------------------------------------------------------------
# Identity (structural).
# ---------------------------------------------------------------------------

EXPERIMENT_ID: str = "phase_3f_hunger_driven_v1"

#: The **scientific** revision. It advances whenever the registered content of a condition,
#: a metric, or a decision rule changes, so no result can be attributed to the wrong design.
#: ``0.2`` supersedes ``0.1``: the 2026-08-17 capacity-control amendment replaced the
#: zero-parameter non-integrated control with a capacity-matched stateless fusion control.
PROTOCOL_VERSION: str = "swm-p3f-0.2-exploratory"
#: Every revision this identity supersedes, newest last. Recorded so a stale artifact can be
#: recognised by name rather than by absence.
SUPERSEDED_PROTOCOL_VERSIONS: Tuple[str, ...] = ("swm-p3f-0.1-exploratory",)

#: The **data** namespace, deliberately frozen and deliberately NOT the protocol revision.
#:
#: It seeds every RNG domain and names the perceptual lineage. Those identify *the world the
#: agent faces and the pixels it sees*, which the capacity amendment did not touch: the same
#: layouts, the same food placements, the same start poses, the same command stream, the same
#: full-strip pipeline. Folding the scientific revision into this namespace would silently
#: move every food source and invalidate the committed exposure guard — a real integrity
#: conflict manufactured by a bookkeeping change. Keeping the two identities separate is what
#: lets a protocol revision be honest about what it changed and what it did not.
#:
#: It advances only when the world or the perception path itself changes.
DATA_NAMESPACE: str = "swm-p3f-0.1-exploratory"

PROTOCOL_PATH: str = "docs/V0_2_PHASE_3F_HUNGER_DRIVEN_PROTOCOL.md"
CONTRACT_PATH: str = "docs/V0_2_PHASE_3F_HUNGER_DRIVEN_CONTRACT.md"
PHASE: str = "exploratory hunger-driven agent (NOT confirmation)"

#: Every scientific value in this module is reversible, recorded, and explicitly not frozen.
CONFIGURATION_STATUS: str = "exploratory_candidate"

#: Phase 3-F runs the v0.2 primary binocular package only.
ARM: str = p3d.ARM

INTERPRETATION_LIMIT: str = (
    "exploratory engineering result on one bounded configuration, one perception pipeline, "
    "one integrator, one credit-assignment rule and one exploration schedule; it "
    "preregisters no direction, confirms nothing, and licenses no statement about "
    "self/world individuation")

# ---------------------------------------------------------------------------
# Roles — the §7.0 firewall. Consolidation may not read the evaluation set.
# ---------------------------------------------------------------------------

ROLE_TRAINING: str = "discovery_training"
ROLE_CONSOLIDATION: str = "discovery_consolidation"
ROLE_EVALUATION: str = "validation_evaluation"
ROLE_SEALED: str = "confirmatory"

ROLES: Tuple[str, str, str, str] = (ROLE_TRAINING, ROLE_CONSOLIDATION, ROLE_EVALUATION,
                                    ROLE_SEALED)

#: Roles Phase 3-F may open at all. ``confirmatory`` is named ONLY so it can be refused.
OPENABLE_ROLES: Tuple[str, str, str] = (ROLE_TRAINING, ROLE_CONSOLIDATION, ROLE_EVALUATION)
SEALED_ROLES: Tuple[str] = (ROLE_SEALED,)

#: Roles whose episodes may move a weight. Exactly one.
PLASTIC_ROLES: Tuple[str] = (ROLE_TRAINING,)
#: Roles whose episodes may decide whether a candidate change is retained. Exactly one.
CONSOLIDATION_ROLES: Tuple[str] = (ROLE_CONSOLIDATION,)
#: Roles that are read-only: they may be measured and may change nothing.
READ_ONLY_ROLES: Tuple[str, str] = (ROLE_EVALUATION, ROLE_SEALED)

#: The Phase 3-D splits each Phase 3-F role is carved from.
ROLE_SOURCE_SPLIT: Dict[str, str] = {
    ROLE_TRAINING: p3d.SPLIT_DISCOVERY,
    ROLE_CONSOLIDATION: p3d.SPLIT_DISCOVERY,
    ROLE_EVALUATION: p3d.SPLIT_VALIDATION,
    ROLE_SEALED: p3d.SPLIT_CONFIRMATORY,
}

#: The Phase 3-D discovery split (16 layouts) is halved by a fixed-seed permutation that
#: depends on nothing an agent ever observes — the ``phase3d_layouts.assign_splits`` idiom.
ROLE_SPLIT_SEED: int = 3160816
N_TRAINING_LAYOUTS: int = 8
N_CONSOLIDATION_LAYOUTS: int = 8
N_EVALUATION_LAYOUTS: int = 8

#: Seeds per layout. The experimental units are (layout, seed, episode) — never transitions.
SEEDS: Tuple[int, ...] = (0, 1, 2, 3)
N_SEEDS: int = len(SEEDS)

# ---------------------------------------------------------------------------
# Exposure (contract §7.2). Episode counts per (layout, seed) cell.
# ---------------------------------------------------------------------------

GUARD_EPISODES_PER_CELL: int = 64
TRAIN_EPISODES_PER_CELL: int = 32
CONSOLIDATION_EPISODES_PER_CELL: int = 8
EVALUATION_EPISODES_PER_CELL: int = 16

GUARD_EPISODES: int = N_TRAINING_LAYOUTS * N_SEEDS * GUARD_EPISODES_PER_CELL      # 2048
TRAIN_EPISODES: int = N_TRAINING_LAYOUTS * N_SEEDS * TRAIN_EPISODES_PER_CELL      # 1024
CONSOLIDATION_EPISODES: int = (N_CONSOLIDATION_LAYOUTS * N_SEEDS
                               * CONSOLIDATION_EPISODES_PER_CELL)                 # 256
EVALUATION_EPISODES: int = N_EVALUATION_LAYOUTS * N_SEEDS * EVALUATION_EPISODES_PER_CELL

# ---------------------------------------------------------------------------
# The exposure-sufficiency ladder (contract §7.2) and its criterion (§7.2.1).
# ---------------------------------------------------------------------------

#: rung k: horizon 64 + 32k, food radius 1.00 + 0.20k. Rung 0 is exactly the shape the
#: contract first fixed. One index, two quantities moving together, in the discipline of the
#: Phase 3-E ray-aligned ladder.
LADDER_HORIZON_BASE: int = 64
LADDER_HORIZON_STEP: int = 32
LADDER_RADIUS_BASE: float = 1.00
LADDER_RADIUS_STEP: float = 0.20
LADDER_MAX_RUNGS: int = 7

#: The registered criterion. No value here is ever lowered; a failing ladder fails.
MIN_CONTACT_RATE_LOWER: float = 0.20      # Wilson 95% lower bound on the per-episode rate
MAX_CONTACT_RATE_UPPER: float = 0.80      # Wilson 95% upper bound (non-triviality)
MIN_MEDIAN_STEPS_TO_CONTACT: float = 8.0  # transitions, over contacting episodes
MIN_CONTACTS_PER_LAYOUT: int = 8
MIN_CELL_COVERAGE: float = 0.90           # fraction of (layout, seed) cells with >= 1 contact
#: The declared design floor on accidental resolutions in the planned training exposure.
MIN_EXPECTED_RESOLUTIONS: int = 200
WILSON_Z: float = 1.959963984540054       # two-sided 95%

#: Everything the guard is allowed to look at. Predictor residuals are not on the list, and
#: :mod:`seed_world.phase3f_guard` imports no predictor, value or policy-learning module.
GUARD_ADMISSIBLE_EVIDENCE: Tuple[str, ...] = (
    "world geometry", "raycasting-free contact geometry", "the unchanged random-walk policy",
    "episode bookkeeping")
GUARD_FORBIDDEN_EVIDENCE: Tuple[str, ...] = (
    "predictor residuals", "prediction error", "drive value", "learned policy",
    "any model output", "any Phase 3-F learned-agent result")

# ---------------------------------------------------------------------------
# Food (contract §4). Geometry is resolved by the guard; these are the placement laws.
# ---------------------------------------------------------------------------

#: An opaque regular polygon standing in for a disc, so it enters the SAME static surface
#: geometry every other object uses and is sensed through the ordinary first-person path.
FOOD_N_VERTICES: int = 12
FOOD_KIND: str = "polygon"                # deliberately NOT a distinguishing label
#: Non-collidable, exactly as the Phase 3-D/3-E perceptual object: it occludes rays but does
#: not alter the collision world, so the guard measures the unchanged random walk in the
#: unchanged geometry and "reaching food" is never obstructed by the food itself.
FOOD_NON_COLLIDABLE: bool = True
FOOD_PARTICIPATES_IN_RAYCASTING: bool = True

#: Placement band: the source sits within ``radius + FOOD_WALL_BAND`` of a wall. This is a
#: property of the WORLD, not a cue: the agent receives no band, no wall distance and no
#: placement rule. It is where the bounded random walk actually spends its time (the online
#: bridge measured 81-83% contact transitions), which is what makes accidental discovery
#: possible at all.
FOOD_WALL_BAND: float = 2.0
FOOD_WALL_MARGIN: float = 0.5             # whole source stays inside the world
FOOD_SURFACE_CLEARANCE: float = 0.25      # keep the source off every static surface
FOOD_PLACEMENT_MAX_TRIES: int = 50_000

# ---------------------------------------------------------------------------
# Hunger (contract §5). Bounded, interoceptive, and the ONLY food-linked teaching signal.
# ---------------------------------------------------------------------------

HUNGER_MIN: float = 0.0
HUNGER_MAX: float = 1.0
#: Hunger at the start of every episode. Non-zero so an agent is always under some pressure
#: and so a resolution always pays a strictly positive signal.
HUNGER_INITIAL: float = 0.25
#: Per-transition monotone increase. Set so hunger traverses [0.25, 1.0] in 48 transitions —
#: derived from the contract's rung-0 horizon of 64, not typed independently.
HUNGER_INCREMENT: float = 1.0 / 64.0
#: Resolution sets hunger to exactly this. Full resolution keeps the signal unambiguous:
#: r_drive is then exactly the hunger the agent was carrying.
HUNGER_ON_RESOLUTION: float = 0.0
#: An episode ends on resolution. Phase 3-F has no mortality: an unresolved episode simply
#: ends at its horizon with hunger high (contract §4; mortality is v0.3).
EPISODE_ENDS_ON_RESOLUTION: bool = True
AGENT_PERISHES_ON_UNRESOLVED_HUNGER: bool = False

#: The exact teaching signal. Rectified at zero (contract §21.1): ordinary hunger persistence
#: or increase pays exactly nothing, and there is no negative branch at all.
R_DRIVE_DEFINITION: str = "r_drive_t = max(0, h_t - h_t+1)"
R_DRIVE_RANGE: Tuple[float, float] = (0.0, 1.0)

# ---------------------------------------------------------------------------
# The candidate action set (contract §11) — over the UNCHANGED action support.
# ---------------------------------------------------------------------------

#: Turn candidates, degrees. The support is exactly ``policy.MAX_TURN_DEG``; only the
#: selection among candidates is new.
CANDIDATE_TURNS_DEG: Tuple[float, ...] = (-20.0, -10.0, 0.0, 10.0, 20.0)
#: Forward candidates, world units. The support is exactly ``policy.MIN_FORWARD/MAX_FORWARD``.
CANDIDATE_FORWARDS: Tuple[float, ...] = (0.2, 0.4, 0.6)
N_CANDIDATE_ACTIONS: int = len(CANDIDATE_TURNS_DEG) * len(CANDIDATE_FORWARDS)   # 15

# ---------------------------------------------------------------------------
# The integrated sensorimotor state (contract §10) — one bounded recurrent integrator.
# ---------------------------------------------------------------------------

LATENT_DIM_PER_EYE: int = sbcfg.LATENT_DIM_PER_EYE          # 384
BINOCULAR_LATENT_DIM: int = sbcfg.BINOCULAR_LATENT_DIM      # 768
#: hunger (1) + previous action (2) + previous prediction error (1)
INTEROCEPTIVE_DIM: int = 4
INTEGRATOR_INPUT_DIM: int = BINOCULAR_LATENT_DIM + INTEROCEPTIVE_DIM        # 772
#: One gated recurrent cell. One family, one width, one initialization rule, no sweep.
INTEGRATOR_KIND: str = "GRUCell"
INTEGRATOR_HIDDEN: int = 256
#: The single-eye control's hidden width, chosen so its learned parameter count matches the
#: two-eye integrator's as closely as an integer allows (see ``phase3f_integrator``).
SINGLE_EYE_INPUT_DIM: int = LATENT_DIM_PER_EYE + INTEROCEPTIVE_DIM          # 388
SINGLE_EYE_HIDDEN: int = 354

# The stateless control (2026-08-17 capacity amendment). It performs learned INSTANTANEOUS
# two-eye fusion over the same 772-wide input and emits the same 256-wide belief; the only
# thing it lacks is temporal persistence. Its predecessor was the raw ordered concatenation
# with zero parameters, which left temporal integration confounded with ~791k parameters.
#:
#: ``Linear(772, 768) -> GELU -> Linear(768, 256)``
#:   593,664 + 196,864 = 790,528 parameters, 512 fewer than the GRU cell (0.065%).
STATELESS_FUSION_HIDDEN: int = 768
STATELESS_BELIEF_DIM: int = INTEGRATOR_HIDDEN                               # 256
#: GELU is the repository's established activation, used by the v0.1 predictor, the Stage B
#: action encoder and trunk, the Phase 3-F forward model and the drive-value head. One fixed
#: parameter-free activation; no alternative is implemented and none is compared.
STATELESS_ACTIVATION: str = "GELU"
#: Registered capacity tolerance between the two TWO-EYE conditions. That pair is the
#: isolated contrast, so it is held to the tighter bound; a wider gap is a defect, not a
#: finding.
MAX_CAPACITY_MISMATCH: float = 0.001                                        # 0.1%
#: The single-eye control's tolerance, unchanged by the 2026-08-17 amendment. It is looser
#: because an integer hidden width cannot land closer against a 388-wide input, and because
#: that control already carries a declared, larger coverage difference that dominates it.
SINGLE_EYE_CAPACITY_TOLERANCE: float = 0.005                                # 0.5%

#: The recurrent state is zeroed at explicit episode boundaries and nowhere else.
BELIEF_RESET_RULE: str = "zeros at episode start; never mid-episode; never across episodes"

# ---------------------------------------------------------------------------
# The Phase 3-F forward predictor (contract §9, §11) — new lineage, inherited topology.
# ---------------------------------------------------------------------------

ACTION_DIM: int = sbcfg.ACTION_DIM
ACTION_ENCODER_HIDDEN: int = sbcfg.ACTION_ENCODER_HIDDEN    # 32
TRUNK_HIDDEN: int = sbcfg.TRUNK_HIDDEN                      # 512
#: The residual output convention is inherited verbatim: predicted = z_lr_t + delta.
PREDICTOR_OUTPUT_CONVENTION: str = "residual on the current ordered latent pair"
#: Loss and reported residual are the authoritative Stage B contract, unchanged.
TRAINING_LOSS: str = "equal-eye mean of (cosine + 0.10 * MSE)  [stage_b_model.binocular_loss]"
REPORTED_RESIDUAL: str = ("per-transition equal-eye mean cosine distance "
                          "[phase3d_factorial.per_transition_error]")
LOSS_MSE_WEIGHT: float = sbcfg.LOSS_MSE_WEIGHT
OPTIMIZER: str = sbcfg.OPTIMIZER
WEIGHT_DECAY: float = sbcfg.WEIGHT_DECAY
GRAD_CLIP_NORM: float = sbcfg.GRAD_CLIP_NORM
OFFLINE_BASE_LEARNING_RATE: float = sbcfg.LEARNING_RATE     # 1e-3

#: The one online learning rate, derived exactly as Phase 3-E derived it (0.1x the offline
#: base) rather than typed, so it cannot drift away from the base it is defined against.
ONLINE_LR_SCALE: float = 0.1
PREDICTOR_LEARNING_RATE: float = ONLINE_LR_SCALE * OFFLINE_BASE_LEARNING_RATE
INTEGRATOR_LEARNING_RATE: float = ONLINE_LR_SCALE * OFFLINE_BASE_LEARNING_RATE
VALUE_LEARNING_RATE: float = ONLINE_LR_SCALE * OFFLINE_BASE_LEARNING_RATE
ONLINE_BATCH_SIZE: int = 1
LR_SCHEDULER: None = None

# ---------------------------------------------------------------------------
# Drive value and temporal credit assignment (contract §6, §19 #5, #6).
# ---------------------------------------------------------------------------

VALUE_REPRESENTATION: str = "V_drive(b_t, h_t)"
VALUE_HIDDEN: int = 128
CREDIT_ASSIGNMENT_RULE: str = "TD(0)"
TD_DISCOUNT: float = 0.95
#: A resolved episode terminates, so its bootstrap target is exactly zero. A horizon-truncated
#: episode is NOT terminal and bootstraps from the final state, so the horizon does not teach
#: the agent that time itself is fatal.
TERMINAL_BOOTSTRAP: float = 0.0
TRUNCATION_BOOTSTRAPS: bool = True
#: No replay buffer at all in stage 1: every update consumes the agent's own current
#: transition, exactly once, in order. Nothing else is even available to it.
REPLAY: None = None

# ---------------------------------------------------------------------------
# Exploration schedule (contract §19 #7) — manifested, never tuned on performance.
# ---------------------------------------------------------------------------

#: Pure unchanged random walk for the first K episodes of every (layout, seed) cell.
BOOTSTRAP_EPISODES_PER_CELL: int = 8
#: After the bootstrap, a fixed exploration rate. No annealing, no schedule to tune.
EXPLORATION_EPSILON: float = 0.20
#: An exploring step draws from the unchanged continuous random-walk policy, not from the
#: candidate set, so random exploration remains exactly the registered baseline behaviour.
EXPLORATION_DRAW: str = "policy.random_walk_action (unchanged, continuous)"

# ---------------------------------------------------------------------------
# Two-timescale consolidation (contract §12) — stable reference, plastic candidate.
# ---------------------------------------------------------------------------

#: Candidate weights are proposed every this many training episodes per cell, then accepted
#: or rejected on discovery-consolidation evidence alone.
CONSOLIDATION_INTERVAL_EPISODES: int = 8
#: A candidate is retained only if it does not lose action sensitivity and does not
#: materially destroy self-prediction. The margin is a tolerance, not a target.
ACCEPT_MIN_ACTION_SENSITIVITY: float = 0.0      # shuffled - correct must stay > this
ACCEPT_MAX_SELF_PREDICTION_LOSS: float = 0.10   # relative residual increase tolerated
ACCEPT_REQUIRES_IMPROVEMENT: bool = True        # residual and/or resolution must improve

# ---------------------------------------------------------------------------
# Conditions (contract §14).
# ---------------------------------------------------------------------------

CONDITION_HUNGER_TWO_EYE: str = "hunger_two_eye_integrated"
CONDITION_RANDOM_WALK: str = "random_walk_baseline"
CONDITION_SINGLE_EYE: str = "hunger_single_eye_integrated"
#: The stateless control. The name says what it *is* — a capacity-matched two-eye fusion that
#: does not persist — rather than what it lacks. "Non-integrated" was wrong twice over: this
#: condition does perform learned instantaneous fusion, and the thing it is missing is
#: temporal persistence, not integration.
CONDITION_STATELESS_TWO_EYE: str = "hunger_two_eye_stateless_capacity_matched"
#: The retired identity, kept so a stale artifact is refused by name rather than silently
#: reinterpreted. It is never a member of :data:`CONDITIONS`.
RETIRED_CONDITIONS: Dict[str, str] = {
    "hunger_two_eye_non_integrated": CONDITION_STATELESS_TWO_EYE,
}

CONDITIONS: Tuple[str, str, str, str] = (
    CONDITION_HUNGER_TWO_EYE, CONDITION_RANDOM_WALK, CONDITION_SINGLE_EYE,
    CONDITION_STATELESS_TWO_EYE)
LEARNED_CONDITIONS: Tuple[str, str, str] = (
    CONDITION_HUNGER_TWO_EYE, CONDITION_SINGLE_EYE, CONDITION_STATELESS_TWO_EYE)

#: Which conditions carry a persistent hidden state across transitions. This is the single
#: variable the two two-eye conditions differ in.
STATEFUL_CONDITIONS: Tuple[str, str] = (CONDITION_HUNGER_TWO_EYE, CONDITION_SINGLE_EYE)
STATELESS_CONDITIONS: Tuple[str] = (CONDITION_STATELESS_TWO_EYE,)

#: The integrator family of each learned condition, so a checkpoint cannot be moved between
#: them even when the belief widths happen to agree.
INTEGRATOR_FAMILY: Dict[str, str] = {
    CONDITION_HUNGER_TWO_EYE: "recurrent_gru",
    CONDITION_SINGLE_EYE: "recurrent_gru",
    CONDITION_STATELESS_TWO_EYE: "stateless_mlp",
}

# ---------------------------------------------------------------------------
# Execution modes, guards and authorization (contract §20; task §12).
# ---------------------------------------------------------------------------

MODE_VERIFY: str = "verify"
MODE_STEP_ZERO: str = "step-zero"
MODE_EXPOSURE_GUARD: str = "exposure-guard"
MODE_SMOKE: str = "smoke"
MODE_FORMAL_JOB: str = "formal-job"
MODE_CAMPAIGN: str = "campaign"
MODE_WORKLOAD: str = "workload"
MODE_STATUS: str = "status"
MODES: Tuple[str, ...] = (MODE_VERIFY, MODE_STEP_ZERO, MODE_EXPOSURE_GUARD, MODE_SMOKE,
                          MODE_FORMAL_JOB, MODE_CAMPAIGN, MODE_WORKLOAD, MODE_STATUS)

#: A formal job additionally requires this exact token, a matching protocol hash, a passing
#: Step Zero record and a passing exposure guard. No default, test or ordinary tool path
#: supplies it.
FORMAL_CONFIRMATION_TOKEN: str = "I-HAVE-SEPARATE-AUTHORIZATION-FOR-A-PHASE-3F-FORMAL-RUN"

SMOKE_MARKER: str = ("NON-SCIENTIFIC ENGINEERING SMOKE TEST — BOUNDED SHAPE, FORCED "
                     "RESOLUTION FIXTURE — DO NOT AGGREGATE OR INTERPRET")
SMOKE_RECORD_KIND: str = "non_scientific_smoke"
FORMAL_RECORD_KIND: str = "formal"

#: The smoke shape: the same code and the same configuration, one unit of each.
SMOKE_N_LAYOUTS: int = 1
SMOKE_SEEDS: Tuple[int, ...] = (0,)
SMOKE_TRAIN_EPISODES_PER_CELL: int = 4
SMOKE_CONSOLIDATION_EPISODES_PER_CELL: int = 2
SMOKE_EVALUATION_EPISODES_PER_CELL: int = 2
SMOKE_HORIZON: int = 12
SMOKE_BOOTSTRAP_EPISODES_PER_CELL: int = 1
SMOKE_GUARD_EPISODES_PER_CELL: int = 2

RUN_STATUS_COMPLETE: str = "complete"
RUN_STATUS_INVALID: str = "invalid"
RUN_STATUS_FAILED: str = "failed"

# ---------------------------------------------------------------------------
# Schema versions (structural).
# ---------------------------------------------------------------------------

SCHEMA_PIPELINE: str = "phase3f-perception-pipeline-1.0"
SCHEMA_STEP_ZERO: str = "phase3f-step-zero-1.0"
SCHEMA_FOOD: str = "phase3f-food-manifest-1.0"
SCHEMA_HUNGER: str = "phase3f-hunger-manifest-1.0"
SCHEMA_ROLES: str = "phase3f-role-manifest-1.0"
SCHEMA_GUARD: str = "phase3f-exposure-guard-1.0"
SCHEMA_MANIFEST: str = "phase3f-manifest-1.0"
SCHEMA_JOB_RESULT: str = "phase3f-job-result-1.0"
SCHEMA_CAMPAIGN: str = "phase3f-campaign-1.0"
SCHEMA_LEDGER: str = "phase3f-emergence-ledger-1.0"
SCHEMA_CHECKPOINT: str = "phase3f-checkpoint-identity-1.0"

TORCH_NUM_THREADS: int = p3d.TORCH_NUM_THREADS

# ---------------------------------------------------------------------------
# The information firewall (contract §3) — extends the Phase 3-D field separation.
# ---------------------------------------------------------------------------

#: The ONLY fields any learned Phase 3-F module may ever see. Everything the agent is allowed
#: to know is either its own perception, its own action, its own body state, or its own error.
AGENT_VISIBLE_FIELDS: Tuple[str, ...] = (
    "z_left_t", "z_right_t", "hunger_t", "action_prev", "prediction_error_prev",
    "belief_prev", "action_t", "z_left_t1", "z_right_t1", "hunger_t1", "r_drive_t")

#: God's-eye fields that must never reach an agent-facing payload, a learned module, a
#: normalization fitted on agent-visible data, or an action score. The Phase 3-D list is
#: carried forward verbatim and extended with the food-specific leaks.
FOOD_SIDECAR_FIELDS: Tuple[str, ...] = (
    "food_position", "food_radius", "food_polygon", "food_contact",
    "agent_food_distance", "agent_food_bearing", "agent_food_visible",
    "steps_to_first_contact", "episode_outcome", "food_placement_seed",
    "distance_to_food_at_start", "food_reachable")
SIDECAR_ONLY_FIELDS: Tuple[str, ...] = tuple(p3d.SIDECAR_ONLY_FIELDS) + FOOD_SIDECAR_FIELDS

#: Named so a reviewer can check the list rather than the prose (contract §3.1).
FORBIDDEN_AGENT_INPUTS: Tuple[str, ...] = (
    "distance to the food source or any monotone function of it",
    "bearing, angle, heading hint or vector to the source",
    "any getting-warmer or approach gradient",
    "god's-eye position or coordinates",
    "layout identity",
    "food identity or kind labels",
    "target pose",
    "route, waypoint or shortest-path information",
    "a privileged flag saying a candidate action makes progress toward food",
)

# ---------------------------------------------------------------------------
# Derived helpers.
# ---------------------------------------------------------------------------


def ladder_rung(k: int) -> Dict[str, Any]:
    """Rung ``k`` of the exposure ladder: horizon and food radius move together."""
    if not (0 <= int(k) < LADDER_MAX_RUNGS):
        raise ValueError(f"ladder rung must be in [0, {LADDER_MAX_RUNGS}); got {k!r}")
    return {"rung": int(k),
            "horizon": int(LADDER_HORIZON_BASE + LADDER_HORIZON_STEP * int(k)),
            "food_radius": round(LADDER_RADIUS_BASE + LADDER_RADIUS_STEP * int(k), 6)}


def ladder_table() -> Tuple[Dict[str, Any], ...]:
    """Every rung, in order — recorded whether the guard reaches it or not."""
    return tuple(ladder_rung(k) for k in range(LADDER_MAX_RUNGS))


def candidate_actions() -> Tuple[Tuple[float, float], ...]:
    """The finite registered candidate set as ``(turn_rad, forward)`` pairs, fixed order.

    Every candidate lies inside the unchanged action support: turns within
    ``+/- policy.MAX_TURN_DEG`` and forwards within ``[policy.MIN_FORWARD,
    policy.MAX_FORWARD]``. The set is a discretization of the existing support, never an
    extension of it.
    """
    out = []
    for turn_deg in CANDIDATE_TURNS_DEG:
        for fwd in CANDIDATE_FORWARDS:
            out.append((math.radians(float(turn_deg)), float(fwd)))
    return tuple(out)


def belief_dim(condition: str) -> int:
    """The belief width each condition presents to the predictor and the value head."""
    if condition == CONDITION_HUNGER_TWO_EYE:
        return INTEGRATOR_HIDDEN
    if condition == CONDITION_SINGLE_EYE:
        return SINGLE_EYE_HIDDEN
    if condition == CONDITION_STATELESS_TWO_EYE:
        return STATELESS_BELIEF_DIM
    if condition in RETIRED_CONDITIONS:
        raise ValueError(
            f"{condition!r} was retired by the 2026-08-17 capacity amendment; it is "
            f"superseded by {RETIRED_CONDITIONS[condition]!r} and may not be rebuilt")
    raise ValueError(f"{condition!r} has no belief (it learns nothing)")


def is_stateless(condition: str) -> bool:
    """True when the condition carries no hidden state across transitions."""
    return condition in STATELESS_CONDITIONS


def registered_settings() -> Dict[str, Any]:
    """Serializable record of the whole configuration, for the Phase 3-F manifest."""
    return {
        "experiment_id": EXPERIMENT_ID,
        "protocol_version": PROTOCOL_VERSION,
        "superseded_protocol_versions": list(SUPERSEDED_PROTOCOL_VERSIONS),
        "data_namespace": DATA_NAMESPACE,
        "data_namespace_note": (
            "the RNG and perceptual-lineage namespace, frozen independently of the protocol "
            "revision: the capacity amendment changed a condition, not the world the agent "
            "faces or the pixels it sees"),
        "protocol_path": PROTOCOL_PATH,
        "contract_path": CONTRACT_PATH,
        "phase": PHASE,
        "configuration_status": CONFIGURATION_STATUS,
        "frozen": False,
        "approved": False,
        "arm": ARM,
        "interpretation_limit": INTERPRETATION_LIMIT,
        "roles": {
            "all": list(ROLES),
            "openable": list(OPENABLE_ROLES),
            "sealed": list(SEALED_ROLES),
            "plastic": list(PLASTIC_ROLES),
            "consolidation": list(CONSOLIDATION_ROLES),
            "read_only": list(READ_ONLY_ROLES),
            "source_split": dict(ROLE_SOURCE_SPLIT),
            "split_seed": ROLE_SPLIT_SEED,
            "firewall": ("plastic updates read discovery_training only; accept/reject reads "
                         "discovery_consolidation only; validation_evaluation is read-only "
                         "and opened once after every parameter is fixed"),
        },
        "exposure": {
            "seeds": list(SEEDS),
            "n_training_layouts": N_TRAINING_LAYOUTS,
            "n_consolidation_layouts": N_CONSOLIDATION_LAYOUTS,
            "n_evaluation_layouts": N_EVALUATION_LAYOUTS,
            "guard_episodes": GUARD_EPISODES,
            "train_episodes": TRAIN_EPISODES,
            "consolidation_episodes": CONSOLIDATION_EPISODES,
            "evaluation_episodes": EVALUATION_EPISODES,
            "experimental_units": ["layout", "seed", "episode"],
            "transitions_are_not_replicates": True,
        },
        "ladder": {"table": list(ladder_table()),
                   "rule": "the first rung satisfying all four criteria wins",
                   "horizon_base": LADDER_HORIZON_BASE, "horizon_step": LADDER_HORIZON_STEP,
                   "radius_base": LADDER_RADIUS_BASE, "radius_step": LADDER_RADIUS_STEP},
        "exposure_criterion": {
            "contact_rate_wilson_lower_min": MIN_CONTACT_RATE_LOWER,
            "contact_rate_wilson_upper_max": MAX_CONTACT_RATE_UPPER,
            "median_steps_to_contact_min": MIN_MEDIAN_STEPS_TO_CONTACT,
            "contacts_per_layout_min": MIN_CONTACTS_PER_LAYOUT,
            "cell_coverage_min": MIN_CELL_COVERAGE,
            "expected_resolutions_floor": MIN_EXPECTED_RESOLUTIONS,
            "wilson_z": WILSON_Z,
            "never_lowered": True,
        },
        "guard": {"admissible_evidence": list(GUARD_ADMISSIBLE_EVIDENCE),
                  "forbidden_evidence": list(GUARD_FORBIDDEN_EVIDENCE),
                  "predictor_free": True, "learned_policy_free": True},
        "food": {"n_vertices": FOOD_N_VERTICES, "kind": FOOD_KIND,
                 "non_collidable": FOOD_NON_COLLIDABLE,
                 "participates_in_raycasting": FOOD_PARTICIPATES_IN_RAYCASTING,
                 "wall_band": FOOD_WALL_BAND, "wall_margin": FOOD_WALL_MARGIN,
                 "surface_clearance": FOOD_SURFACE_CLEARANCE,
                 "one_source_per_layout": True,
                 "identity_in_agent_payload": False},
        "hunger": {"range": [HUNGER_MIN, HUNGER_MAX], "initial": HUNGER_INITIAL,
                   "increment_per_transition": HUNGER_INCREMENT,
                   "on_resolution": HUNGER_ON_RESOLUTION,
                   "episode_ends_on_resolution": EPISODE_ENDS_ON_RESOLUTION,
                   "agent_perishes": AGENT_PERISHES_ON_UNRESOLVED_HUNGER,
                   "r_drive": R_DRIVE_DEFINITION, "r_drive_range": list(R_DRIVE_RANGE),
                   "negative_payout_exists": False},
        "candidate_actions": {"turns_deg": list(CANDIDATE_TURNS_DEG),
                              "forwards": list(CANDIDATE_FORWARDS),
                              "n": N_CANDIDATE_ACTIONS,
                              "support": {"max_turn_deg": POL.MAX_TURN_DEG,
                                          "min_forward": POL.MIN_FORWARD,
                                          "max_forward": POL.MAX_FORWARD},
                              "support_unchanged": True},
        "integrator": {"kind": INTEGRATOR_KIND, "input_dim": INTEGRATOR_INPUT_DIM,
                       "hidden": INTEGRATOR_HIDDEN,
                       "single_eye_input_dim": SINGLE_EYE_INPUT_DIM,
                       "single_eye_hidden": SINGLE_EYE_HIDDEN,
                       "stateless_fusion_hidden": STATELESS_FUSION_HIDDEN,
                       "stateless_belief_dim": STATELESS_BELIEF_DIM,
                       "stateless_activation": STATELESS_ACTIVATION,
                       "family": dict(INTEGRATOR_FAMILY),
                       "stateful_conditions": list(STATEFUL_CONDITIONS),
                       "stateless_conditions": list(STATELESS_CONDITIONS),
                       "max_capacity_mismatch": MAX_CAPACITY_MISMATCH,
                       "single_eye_capacity_tolerance": SINGLE_EYE_CAPACITY_TOLERANCE,
                       "reset_rule": BELIEF_RESET_RULE,
                       "hand_authored_disparity_or_angles": False,
                       "sweep": False},
        "isolated_variable": (
            "capacity-matched instantaneous two-eye fusion versus capacity-matched "
            "recurrent two-eye integration; both receive the same current transition "
            "inputs and emit the same belief width, so the contrast is temporal "
            "persistence and nothing else"),
        "does_not_isolate": ["stereo disparity", "encoded angular coverage",
                             "parameter count"],
        "predictor": {"topology": "Stage B BinocularResidualActionForwardModel, belief-conditioned",
                      "output_convention": PREDICTOR_OUTPUT_CONVENTION,
                      "training_loss": TRAINING_LOSS,
                      "reported_residual": REPORTED_RESIDUAL,
                      "optimizer": OPTIMIZER, "weight_decay": WEIGHT_DECAY,
                      "grad_clip_norm": GRAD_CLIP_NORM,
                      "offline_base_learning_rate": OFFLINE_BASE_LEARNING_RATE,
                      "online_lr_scale": ONLINE_LR_SCALE,
                      "learning_rate": PREDICTOR_LEARNING_RATE,
                      "batch_size": ONLINE_BATCH_SIZE, "lr_scheduler": LR_SCHEDULER,
                      "sweep": False,
                      "legacy_checkpoint_reuse": False},
        "value": {"representation": VALUE_REPRESENTATION, "hidden": VALUE_HIDDEN,
                  "rule": CREDIT_ASSIGNMENT_RULE, "discount": TD_DISCOUNT,
                  "terminal_bootstrap": TERMINAL_BOOTSTRAP,
                  "truncation_bootstraps": TRUNCATION_BOOTSTRAPS,
                  "learning_rate": VALUE_LEARNING_RATE, "replay": REPLAY,
                  "only_food_linked_signal": R_DRIVE_DEFINITION, "sweep": False},
        "exploration": {"bootstrap_episodes_per_cell": BOOTSTRAP_EPISODES_PER_CELL,
                        "epsilon": EXPLORATION_EPSILON, "annealed": False,
                        "draw": EXPLORATION_DRAW},
        "consolidation": {"interval_episodes": CONSOLIDATION_INTERVAL_EPISODES,
                          "evidence_role": ROLE_CONSOLIDATION,
                          "min_action_sensitivity": ACCEPT_MIN_ACTION_SENSITIVITY,
                          "max_self_prediction_loss": ACCEPT_MAX_SELF_PREDICTION_LOSS,
                          "requires_improvement": ACCEPT_REQUIRES_IMPROVEMENT,
                          "recovery_path": "restore the stable reference on reject"},
        "conditions": {"all": list(CONDITIONS), "learned": list(LEARNED_CONDITIONS)},
        "firewall": {"agent_visible_fields": list(AGENT_VISIBLE_FIELDS),
                     "sidecar_only_fields": list(SIDECAR_ONLY_FIELDS),
                     "forbidden_agent_inputs": list(FORBIDDEN_AGENT_INPUTS)},
        "authorization": {"formal_token_required": True,
                          "step_zero_required": True,
                          "exposure_guard_required": True},
        "determinism": {"torch_num_threads": TORCH_NUM_THREADS,
                        "note": ("bit-identical reproduction is guaranteed only within a "
                                 "pinned software stack and device class")},
    }


def _validate() -> None:
    """Assert the structural arithmetic at import, so a typo can never load silently."""
    assert set(ROLES) == set(OPENABLE_ROLES) | set(SEALED_ROLES)
    assert ROLE_SEALED not in OPENABLE_ROLES
    assert set(PLASTIC_ROLES).isdisjoint(READ_ONLY_ROLES)
    assert set(CONSOLIDATION_ROLES).isdisjoint(PLASTIC_ROLES), \
        "the role that moves weights may not also be the role that accepts them"
    assert set(CONSOLIDATION_ROLES).isdisjoint(READ_ONLY_ROLES)
    assert ROLE_EVALUATION in READ_ONLY_ROLES
    assert N_TRAINING_LAYOUTS + N_CONSOLIDATION_LAYOUTS == \
        p3d.CANDIDATE_SPLIT_SIZES[p3d.SPLIT_DISCOVERY], \
        "the two discovery roles must exactly partition the Phase 3-D discovery split"
    assert N_EVALUATION_LAYOUTS == p3d.CANDIDATE_SPLIT_SIZES[p3d.SPLIT_VALIDATION]
    assert GUARD_EPISODES == 2048 and TRAIN_EPISODES == 1024
    assert HUNGER_MIN <= HUNGER_ON_RESOLUTION < HUNGER_INITIAL <= HUNGER_MAX
    assert 0.0 < HUNGER_INCREMENT < 1.0
    assert R_DRIVE_RANGE == (0.0, 1.0), "the rectified signal has no negative branch"
    assert len(candidate_actions()) == N_CANDIDATE_ACTIONS
    for turn, fwd in candidate_actions():
        assert abs(turn) <= math.radians(POL.MAX_TURN_DEG) + 1e-12, \
            "a candidate action left the unchanged turn support"
        assert POL.MIN_FORWARD - 1e-12 <= fwd <= POL.MAX_FORWARD + 1e-12, \
            "a candidate action left the unchanged forward support"
    assert INTEGRATOR_INPUT_DIM == BINOCULAR_LATENT_DIM + INTEROCEPTIVE_DIM
    assert SINGLE_EYE_INPUT_DIM == LATENT_DIM_PER_EYE + INTEROCEPTIVE_DIM
    assert 0.0 < TD_DISCOUNT < 1.0
    assert PREDICTOR_LEARNING_RATE < OFFLINE_BASE_LEARNING_RATE
    assert ONLINE_BATCH_SIZE == 1 and LR_SCHEDULER is None and REPLAY is None
    assert 0.0 <= EXPLORATION_EPSILON <= 1.0
    assert BOOTSTRAP_EPISODES_PER_CELL < TRAIN_EPISODES_PER_CELL
    assert LADDER_MAX_RUNGS >= 1 and ladder_rung(0)["horizon"] == 64
    assert abs(ladder_rung(0)["food_radius"] - 1.0) < 1e-12
    assert MIN_CONTACT_RATE_LOWER < MAX_CONTACT_RATE_UPPER
    assert set(AGENT_VISIBLE_FIELDS).isdisjoint(SIDECAR_ONLY_FIELDS), \
        "a field cannot be both agent-visible and god's-eye"
    assert set(FOOD_SIDECAR_FIELDS).issubset(SIDECAR_ONLY_FIELDS)
    assert MIN_EXPECTED_RESOLUTIONS <= TRAIN_EPISODES * MIN_CONTACT_RATE_LOWER, \
        ("the sufficiency threshold must actually deliver the declared resolution floor "
         "over the planned training exposure")
    assert set(LEARNED_CONDITIONS).issubset(CONDITIONS)
    assert CONDITION_RANDOM_WALK not in LEARNED_CONDITIONS
    assert len(CONDITIONS) == 4 and len(set(CONDITIONS)) == 4
    assert set(STATEFUL_CONDITIONS).isdisjoint(STATELESS_CONDITIONS)
    assert set(STATEFUL_CONDITIONS) | set(STATELESS_CONDITIONS) == set(LEARNED_CONDITIONS)
    assert set(INTEGRATOR_FAMILY) == set(LEARNED_CONDITIONS)
    assert set(RETIRED_CONDITIONS).isdisjoint(CONDITIONS),         "a retired condition identity may never re-enter the registry"
    assert all(v in CONDITIONS for v in RETIRED_CONDITIONS.values())
    assert PROTOCOL_VERSION not in SUPERSEDED_PROTOCOL_VERSIONS
    assert DATA_NAMESPACE in SUPERSEDED_PROTOCOL_VERSIONS or DATA_NAMESPACE == PROTOCOL_VERSION,         ("the data namespace must be a real, recorded revision — either the current one or a "
         "superseded one it was frozen at")
    # The two two-eye conditions must emit the same belief width, or the contrast would
    # change the downstream predictor and value head as well as the temporal variable.
    assert belief_dim(CONDITION_HUNGER_TWO_EYE) == belief_dim(CONDITION_STATELESS_TWO_EYE)         == INTEGRATOR_HIDDEN
    # The registered stateless parameter count, computed here rather than trusted.
    _stateless = (INTEGRATOR_INPUT_DIM * STATELESS_FUSION_HIDDEN + STATELESS_FUSION_HIDDEN
                  + STATELESS_FUSION_HIDDEN * STATELESS_BELIEF_DIM + STATELESS_BELIEF_DIM)
    _recurrent = 3 * INTEGRATOR_HIDDEN * (INTEGRATOR_INPUT_DIM + INTEGRATOR_HIDDEN + 2)
    assert _stateless == 790_528, _stateless
    assert _recurrent == 791_040, _recurrent
    assert abs(_recurrent - _stateless) / _recurrent <= MAX_CAPACITY_MISMATCH


_validate()


__all__ = [
    "EXPERIMENT_ID", "PROTOCOL_VERSION", "SUPERSEDED_PROTOCOL_VERSIONS",
    "DATA_NAMESPACE", "PROTOCOL_PATH", "CONTRACT_PATH", "PHASE",
    "CONFIGURATION_STATUS", "ARM", "INTERPRETATION_LIMIT",
    "ROLE_TRAINING", "ROLE_CONSOLIDATION", "ROLE_EVALUATION", "ROLE_SEALED", "ROLES",
    "OPENABLE_ROLES", "SEALED_ROLES", "PLASTIC_ROLES", "CONSOLIDATION_ROLES",
    "READ_ONLY_ROLES", "ROLE_SOURCE_SPLIT", "ROLE_SPLIT_SEED",
    "N_TRAINING_LAYOUTS", "N_CONSOLIDATION_LAYOUTS", "N_EVALUATION_LAYOUTS",
    "SEEDS", "N_SEEDS",
    "GUARD_EPISODES_PER_CELL", "TRAIN_EPISODES_PER_CELL",
    "CONSOLIDATION_EPISODES_PER_CELL", "EVALUATION_EPISODES_PER_CELL",
    "GUARD_EPISODES", "TRAIN_EPISODES", "CONSOLIDATION_EPISODES", "EVALUATION_EPISODES",
    "LADDER_HORIZON_BASE", "LADDER_HORIZON_STEP", "LADDER_RADIUS_BASE",
    "LADDER_RADIUS_STEP", "LADDER_MAX_RUNGS", "ladder_rung", "ladder_table",
    "MIN_CONTACT_RATE_LOWER", "MAX_CONTACT_RATE_UPPER", "MIN_MEDIAN_STEPS_TO_CONTACT",
    "MIN_CONTACTS_PER_LAYOUT", "MIN_CELL_COVERAGE", "MIN_EXPECTED_RESOLUTIONS", "WILSON_Z",
    "GUARD_ADMISSIBLE_EVIDENCE", "GUARD_FORBIDDEN_EVIDENCE",
    "FOOD_N_VERTICES", "FOOD_KIND", "FOOD_NON_COLLIDABLE",
    "FOOD_PARTICIPATES_IN_RAYCASTING", "FOOD_WALL_BAND", "FOOD_WALL_MARGIN",
    "FOOD_SURFACE_CLEARANCE", "FOOD_PLACEMENT_MAX_TRIES",
    "HUNGER_MIN", "HUNGER_MAX", "HUNGER_INITIAL", "HUNGER_INCREMENT",
    "HUNGER_ON_RESOLUTION", "EPISODE_ENDS_ON_RESOLUTION",
    "AGENT_PERISHES_ON_UNRESOLVED_HUNGER", "R_DRIVE_DEFINITION", "R_DRIVE_RANGE",
    "CANDIDATE_TURNS_DEG", "CANDIDATE_FORWARDS", "N_CANDIDATE_ACTIONS", "candidate_actions",
    "LATENT_DIM_PER_EYE", "BINOCULAR_LATENT_DIM", "INTEROCEPTIVE_DIM",
    "INTEGRATOR_INPUT_DIM", "INTEGRATOR_KIND", "INTEGRATOR_HIDDEN",
    "SINGLE_EYE_INPUT_DIM", "SINGLE_EYE_HIDDEN", "STATELESS_FUSION_HIDDEN",
    "STATELESS_BELIEF_DIM", "STATELESS_ACTIVATION", "MAX_CAPACITY_MISMATCH",
    "SINGLE_EYE_CAPACITY_TOLERANCE",
    "BELIEF_RESET_RULE", "belief_dim",
    "ACTION_DIM", "ACTION_ENCODER_HIDDEN", "TRUNK_HIDDEN", "PREDICTOR_OUTPUT_CONVENTION",
    "TRAINING_LOSS", "REPORTED_RESIDUAL", "LOSS_MSE_WEIGHT", "OPTIMIZER", "WEIGHT_DECAY",
    "GRAD_CLIP_NORM", "OFFLINE_BASE_LEARNING_RATE", "ONLINE_LR_SCALE",
    "PREDICTOR_LEARNING_RATE", "INTEGRATOR_LEARNING_RATE", "VALUE_LEARNING_RATE",
    "ONLINE_BATCH_SIZE", "LR_SCHEDULER",
    "VALUE_REPRESENTATION", "VALUE_HIDDEN", "CREDIT_ASSIGNMENT_RULE", "TD_DISCOUNT",
    "TERMINAL_BOOTSTRAP", "TRUNCATION_BOOTSTRAPS", "REPLAY",
    "BOOTSTRAP_EPISODES_PER_CELL", "EXPLORATION_EPSILON", "EXPLORATION_DRAW",
    "CONSOLIDATION_INTERVAL_EPISODES", "ACCEPT_MIN_ACTION_SENSITIVITY",
    "ACCEPT_MAX_SELF_PREDICTION_LOSS", "ACCEPT_REQUIRES_IMPROVEMENT",
    "CONDITION_HUNGER_TWO_EYE", "CONDITION_RANDOM_WALK", "CONDITION_SINGLE_EYE",
    "CONDITION_STATELESS_TWO_EYE", "RETIRED_CONDITIONS", "CONDITIONS",
    "LEARNED_CONDITIONS", "STATEFUL_CONDITIONS", "STATELESS_CONDITIONS",
    "INTEGRATOR_FAMILY", "is_stateless",
    "MODE_VERIFY", "MODE_STEP_ZERO", "MODE_EXPOSURE_GUARD", "MODE_SMOKE", "MODE_FORMAL_JOB",
    "MODE_CAMPAIGN", "MODE_WORKLOAD", "MODE_STATUS", "MODES", "FORMAL_CONFIRMATION_TOKEN", "SMOKE_MARKER",
    "SMOKE_RECORD_KIND", "FORMAL_RECORD_KIND", "SMOKE_N_LAYOUTS", "SMOKE_SEEDS",
    "SMOKE_TRAIN_EPISODES_PER_CELL", "SMOKE_CONSOLIDATION_EPISODES_PER_CELL",
    "SMOKE_EVALUATION_EPISODES_PER_CELL", "SMOKE_HORIZON",
    "SMOKE_BOOTSTRAP_EPISODES_PER_CELL", "SMOKE_GUARD_EPISODES_PER_CELL",
    "RUN_STATUS_COMPLETE", "RUN_STATUS_INVALID", "RUN_STATUS_FAILED",
    "SCHEMA_PIPELINE", "SCHEMA_STEP_ZERO", "SCHEMA_FOOD", "SCHEMA_HUNGER", "SCHEMA_ROLES",
    "SCHEMA_GUARD", "SCHEMA_MANIFEST", "SCHEMA_JOB_RESULT", "SCHEMA_CAMPAIGN",
    "SCHEMA_LEDGER", "SCHEMA_CHECKPOINT", "TORCH_NUM_THREADS",
    "AGENT_VISIBLE_FIELDS", "FOOD_SIDECAR_FIELDS", "SIDECAR_ONLY_FIELDS",
    "FORBIDDEN_AGENT_INPUTS", "registered_settings",
]
