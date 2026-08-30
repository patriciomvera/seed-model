"""Phase 3-F revised path — the energy-bounded foraging configuration.

This module is the executable form of
``docs/V0_2_PHASE_3F_ENERGY_FORAGING_AMENDMENT.md``. It stands **beside**
:mod:`seed_world.phase3f_config`, which is preserved unchanged as the historical
hunger-reward design; nothing here edits, reinterprets or invalidates that record.

What the revised design is, in one loop::

    ENERGY -> MOVE -> ENERGY DECREASES -> FED or STARVED
           -> ONE EPISODIC LEARNING PASS -> NEXT EPISODE WITH UPDATED WEIGHTS

**Exploratory and pre-formal.** Two of the amendment's open decisions — O7 (formal success
thresholds) and the acceptance-threshold half of O8 (the causal hunger probe) — are
deliberately *not* resolved. While they are open, :data:`OPEN_DECISIONS_BLOCKING_FORMAL` is
non-empty and no formal campaign can be authorized by any token. That is a mechanical gate,
not a convention (see :func:`seed_world.phase3f_energy_run.authorize_formal`).

**Two namespaces, deliberately separate.**

``DATA_NAMESPACE``
    New (``swm-p3f-0.3-energy-foraging-exploratory``). It seeds every RNG domain, including
    the episode-varying food schedule. It is new because the world the agent faces genuinely
    changed: food now moves between episodes, so the historical stream would describe a
    schedule that no longer exists.
``PERCEPTION_LINEAGE_NAMESPACE``
    **Frozen** at the historical ``swm-p3f-0.1-exploratory``. It names the *pixels*, not the
    world: the full-strip pipeline, its manifest and the frozen encoder checksum are
    untouched by this amendment, so ``lineage_id`` must not move and the committed Step Zero
    record stays valid without being re-run.

Conflating the two would have forced a Step Zero re-run to satisfy a bookkeeping change that
touched no pixel. Splitting them is what lets the revised design be honest about what it
changed (the world) and what it did not (the perception path).
"""

from __future__ import annotations

from typing import Any, Dict, Tuple

from seed_world import phase3f_config as p3f
from seed_world import policy as POL
from seed_world.provenance import sha256_of

# ---------------------------------------------------------------------------
# Identity.
# ---------------------------------------------------------------------------

EXPERIMENT_ID: str = "phase_3f_energy_foraging_v1"

#: The revised scientific revision. It supersedes both historical revisions for the purpose
#: of formal execution; neither is deleted and both remain readable under their own records.
PROTOCOL_VERSION: str = "swm-p3f-0.3-energy-foraging-exploratory"
SUPERSEDED_PROTOCOL_VERSIONS: Tuple[str, ...] = (
    "swm-p3f-0.1-exploratory", "swm-p3f-0.2-exploratory")

#: The RNG namespace of the revised world. New, because food placement now varies per
#: episode and the historical stream no longer describes the schedule any agent faces.
DATA_NAMESPACE: str = "swm-p3f-0.3-energy-foraging-exploratory"

#: The perceptual-lineage namespace, frozen at the historical value. It names the pixels and
#: the frozen weights, which this amendment did not touch, so ``phase3f_perception`` keeps
#: producing the identical ``lineage_id`` and the committed Step Zero record stays valid.
PERCEPTION_LINEAGE_NAMESPACE: str = p3f.DATA_NAMESPACE

PROTOCOL_PATH: str = "docs/V0_2_PHASE_3F_ENERGY_FORAGING_PROTOCOL.md"
AMENDMENT_PATH: str = "docs/V0_2_PHASE_3F_ENERGY_FORAGING_AMENDMENT.md"
HISTORICAL_PROTOCOL_PATH: str = p3f.PROTOCOL_PATH
CONTRACT_PATH: str = p3f.CONTRACT_PATH

PHASE: str = "exploratory energy-bounded foraging (NOT confirmation)"
CONFIGURATION_STATUS: str = "exploratory_candidate"
ARM: str = p3f.ARM

INTERPRETATION_LIMIT: str = (
    "exploratory pre-formal engineering result on one bounded configuration; it "
    "preregisters no direction, confirms nothing, authorizes no campaign, and licenses no "
    "statement about semantics, understanding or self/world individuation")

#: The historical identities this design supersedes for formal execution. Recorded so a
#: stale artifact is refused by name rather than silently reinterpreted.
HISTORICAL_PROTOCOL_SHA256: str = (
    "db712099911d115026c6c6771f21ae4f16f957a29d42002890f099114fc25307")
HISTORICAL_CAMPAIGN_SHA256: str = (
    "692bd5d08b3f282f88e03c4abbe03cf22c21ddd25a795bf693e99caac44eb17e")

# ---------------------------------------------------------------------------
# The energy contract (amendment F12-F16).
# ---------------------------------------------------------------------------

ENERGY_MIN: float = 0.0
ENERGY_MAX: float = 1.0

#: Energy at the start of every episode.
ENERGY_INITIAL: float = 0.75
#: Hunger is energy deficit, not an independent state: ``h_t = 1 - E_t``.
HUNGER_INITIAL: float = ENERGY_MAX - ENERGY_INITIAL          # 0.25
#: Constant, action-independent metabolic cost of one non-resolving transition.
#: Exactly representable in binary (2**-8), so the horizon endpoint is reached exactly.
METABOLIC_DECREMENT: float = 1.0 / 256.0
#: The episode horizon, inherited from the historical guard's selected rung 4.
MAX_TRANSITIONS: int = 192
#: Feeding restores energy to full in the terminal record.
ENERGY_ON_FEED: float = 1.0

#: Metabolism does not depend on the action. Standing still is never cheaper than moving,
#: because an agent that learns immobility conserves energy perfectly and never eats.
ACTION_DEPENDENT_METABOLISM: bool = False

OUTCOME_FED: str = "FED"
OUTCOME_STARVED: str = "STARVED"
#: There is no third terminal outcome and no neutral timeout.
OUTCOMES: Tuple[str, str] = (OUTCOME_FED, OUTCOME_STARVED)

#: The one constant hedonic/teaching pulse, emitted once at contact and never again.
R_FOOD: float = 1.0
#: The terminal target of a starved episode.
R_STARVED: float = 0.0
#: Ordinary non-contact transitions carry no food reward of any kind.
R_ORDINARY: float = 0.0
GAMMA: float = 0.95

# ---------------------------------------------------------------------------
# Embodiment: the one bodily weakness rule (amendment O1).
# ---------------------------------------------------------------------------

#: ``translation_scale(E) = clip(E / TRANSLATION_SCALE_REFERENCE, 0, 1)``. At the start of an
#: episode ``E == E_0``, so the body translates at full registered magnitude; as energy falls
#: the translational component weakens monotonically.
TRANSLATION_SCALE_REFERENCE: float = ENERGY_INITIAL
#: Rotation is NOT scaled in v0.2. The agent can keep turning and observing until it starves.
ROTATION_IS_SCALED: bool = False
#: The agent attempts a locomotor action on every non-terminal transition. There is no idle,
#: wait or energy-saving no-op action in the registered set, and none may be added.
IDLE_ACTION_EXISTS: bool = False

# ---------------------------------------------------------------------------
# Candidate actions and exploration.
# ---------------------------------------------------------------------------

#: The unchanged 15-candidate discretization of the unchanged action support.
CANDIDATE_TURNS_DEG: Tuple[float, ...] = p3f.CANDIDATE_TURNS_DEG
CANDIDATE_FORWARDS: Tuple[float, ...] = p3f.CANDIDATE_FORWARDS
N_CANDIDATE_ACTIONS: int = p3f.N_CANDIDATE_ACTIONS

#: Fixed external exploration during the learned phase. No annealing, no schedule to tune.
EXPLORATION_EPSILON: float = 0.20
#: No external exploration during final evaluation (amendment O10).
EVALUATION_EPSILON: float = 0.0

#: A genuine numerical-degeneracy guard, not a policy knob: when the best and second-best
#: candidate values differ by no more than this, or any value is non-finite, the agent falls
#: back to the registered non-directional patrol rather than to an arbitrary argmax.
VALUE_TIE_EPSILON: float = 1e-9
#: The fallback is the existing unchanged random walk. Never immobility.
FALLBACK_POLICY: str = "policy.random_walk_action (unchanged, continuous, non-directional)"

# ---------------------------------------------------------------------------
# Credit assignment (amendment O2): full-episode Monte Carlo.
# ---------------------------------------------------------------------------

CREDIT_ASSIGNMENT_RULE: str = "full_episode_monte_carlo"
#: Exactly one bounded backward pass over the lived episode, after the terminal event.
BACKWARD_PASSES_PER_EPISODE: int = 1
#: No multi-pass replay, no external consolidation dataset, no shuffled buffer.
REPLAY_PASSES: int = 1
MULTI_PASS_REPLAY: bool = False
CREDIT_TARGET_DEFINITION: str = (
    "zero-based transition index t in [0, T-1]; on FED  G_t = gamma**(T-1-t) * R_FOOD, so "
    "the contacting transition T-1 receives exactly R_FOOD; on STARVED  G_t = R_STARVED = 0")

#: The value optimizer lineage is inherited unchanged from the registered configuration.
VALUE_LEARNING_RATE: float = p3f.VALUE_LEARNING_RATE
OPTIMIZER: str = p3f.OPTIMIZER
WEIGHT_DECAY: float = p3f.WEIGHT_DECAY
GRAD_CLIP_NORM: float = p3f.GRAD_CLIP_NORM
PREDICTOR_LEARNING_RATE: float = p3f.PREDICTOR_LEARNING_RATE
VALUE_HIDDEN: int = p3f.VALUE_HIDDEN
VALUE_REPRESENTATION: str = "V_food(b_t, h_t)"

# ---------------------------------------------------------------------------
# Bootstrap (amendment O3, O4).
# ---------------------------------------------------------------------------

#: The preregistered minimum number of NATURAL feeding events a job must observe before its
#: learned phase begins. Never lowered to make a job pass.
BOOTSTRAP_MIN_NATURAL_FED: int = 16
#: The hard cap. Reaching it without the minimum makes the job INVALID — not "failed
#: learning". Never raised to rescue a job.
BOOTSTRAP_HARD_CAP_EPISODES: int = 128
#: Bootstrap actions come from the registered non-directional patrol and carry no learned or
#: privileged target direction.
BOOTSTRAP_POLICY: str = FALLBACK_POLICY
#: A bootstrap episode may learn from the perceptual trajectory it lived, but its ACTIONS may
#: never depend on a learned food direction.
BOOTSTRAP_LEARNS_FROM_LIVED_TRAJECTORY: bool = True
#: Forced outcomes are an engineering fixture and are refused everywhere else.
FORCED_OUTCOME_MARKER: str = "ENGINEERING_ONLY_FORCED_OUTCOME"

# ---------------------------------------------------------------------------
# Phase counts (amendment O9).
# ---------------------------------------------------------------------------

#: Layout roles are inherited unchanged, except that consolidation is no longer opened.
ROLE_TRAINING: str = p3f.ROLE_TRAINING
ROLE_EVALUATION: str = p3f.ROLE_EVALUATION
ROLE_CONSOLIDATION: str = p3f.ROLE_CONSOLIDATION
ROLE_SEALED: str = p3f.ROLE_SEALED
#: The revised path opens exactly two roles. Consolidation layouts are named only so they can
#: be refused, and the confirmatory reserve stays sealed.
OPENED_ROLES: Tuple[str, str] = (ROLE_TRAINING, ROLE_EVALUATION)
REFUSED_ROLES: Tuple[str, str] = (ROLE_CONSOLIDATION, ROLE_SEALED)

N_TRAINING_LAYOUTS: int = p3f.N_TRAINING_LAYOUTS          # 8
N_EVALUATION_LAYOUTS: int = p3f.N_EVALUATION_LAYOUTS      # 8

#: Bootstrap runs BEFORE the learned phase and does not consume any of the 256.
LEARNED_EPISODES_PER_JOB: int = 256
EVALUATION_EPISODES_PER_JOB: int = 128
LEARNED_EPISODES_PER_TRAINING_LAYOUT: int = LEARNED_EPISODES_PER_JOB // N_TRAINING_LAYOUTS
EVALUATION_EPISODES_PER_EVAL_LAYOUT: int = (EVALUATION_EPISODES_PER_JOB
                                            // N_EVALUATION_LAYOUTS)

#: Passive, append-only checkpoints. They record development; they never accept, reject,
#: restore, compare or select weights.
CHECKPOINT_LEARNED_EPISODES: Tuple[int, int, int, int] = (64, 128, 192, 256)
CHECKPOINTS_ARE_PASSIVE: bool = True
CHECKPOINTS_MAY_SELECT_WEIGHTS: bool = False

#: Consolidation is out of the revised formal path entirely.
CONSOLIDATION_ENABLED: bool = False
CONSOLIDATION_EPISODES_PER_JOB: int = 0

# ---------------------------------------------------------------------------
# Conditions and seeds (unchanged by this amendment).
# ---------------------------------------------------------------------------

CONDITION_TWO_EYE: str = p3f.CONDITION_HUNGER_TWO_EYE
CONDITION_RANDOM_WALK: str = p3f.CONDITION_RANDOM_WALK
CONDITION_SINGLE_EYE: str = p3f.CONDITION_SINGLE_EYE
CONDITION_STATELESS_TWO_EYE: str = p3f.CONDITION_STATELESS_TWO_EYE

CONDITIONS: Tuple[str, ...] = p3f.CONDITIONS
LEARNED_CONDITIONS: Tuple[str, ...] = p3f.LEARNED_CONDITIONS
RETIRED_CONDITIONS: Dict[str, str] = dict(p3f.RETIRED_CONDITIONS)
INTEGRATOR_FAMILY: Dict[str, str] = dict(p3f.INTEGRATOR_FAMILY)
SEEDS: Tuple[int, ...] = p3f.SEEDS
N_SEEDS: int = p3f.N_SEEDS

# ---------------------------------------------------------------------------
# Food (amendment O5, O6).
# ---------------------------------------------------------------------------

#: The existing registered food radius, resolved by the historical exposure guard at rung 4.
#: The geometry is preserved exactly; only the placement SCHEDULE changes.
FOOD_RADIUS: float = 1.8
FOOD_N_VERTICES: int = p3f.FOOD_N_VERTICES
FOOD_KIND: str = p3f.FOOD_KIND
FOOD_NON_COLLIDABLE: bool = p3f.FOOD_NON_COLLIDABLE
FOOD_WALL_BAND: float = p3f.FOOD_WALL_BAND
FOOD_WALL_MARGIN: float = p3f.FOOD_WALL_MARGIN
FOOD_SURFACE_CLEARANCE: float = p3f.FOOD_SURFACE_CLEARANCE
FOOD_PLACEMENT_MAX_TRIES: int = p3f.FOOD_PLACEMENT_MAX_TRIES
#: The source may not already be touching the body at t = 0, or the episode would begin
#: solved. Margin above the bare contact radius, in world units.
FOOD_START_SEPARATION_MARGIN: float = 0.5
#: Placement may never depend on whether the source happens to be visible from the start
#: pose. A visibility criterion would be a directional cue delivered through the world.
PLACEMENT_USES_VISIBILITY: bool = False

# ---------------------------------------------------------------------------
# Run shapes.
# ---------------------------------------------------------------------------

MODE_VERIFY: str = "verify"
MODE_WORKLOAD: str = "workload"
MODE_SMOKE: str = "smoke"
MODE_PROBE: str = "local-probe"
MODE_RETENTION_PROBE: str = "retention-probe"
#: The bounded food-memory condition derived from the retention-probe organism. It is a mode,
#: not a configuration change: no value below moves, so ``settings_sha256`` is untouched and
#: the retention probe's preflight still recognises the configuration it observed.
MODE_FOOD_MEMORY_PROBE: str = "food-memory-probe"
#: The v0.2 innate-foraging condition: the survival ROM drives the body and feeding does not
#: end the bout. Like the two above it this is a mode, not a configuration change — no value
#: in ``registered_settings`` moves, so ``settings_sha256`` is untouched and every historical
#: preflight still recognises the configuration it observed. Its own identity, shape and
#: constants live in :mod:`seed_world.phase3f_innate`.
MODE_INNATE_PROBE: str = "innate-foraging-probe"
MODE_STATUS: str = "status"
MODE_FORMAL_JOB: str = "formal-job"
MODE_CAMPAIGN: str = "campaign"
MODES: Tuple[str, ...] = (MODE_VERIFY, MODE_WORKLOAD, MODE_SMOKE, MODE_PROBE,
                          MODE_RETENTION_PROBE, MODE_FOOD_MEMORY_PROBE, MODE_INNATE_PROBE,
                          MODE_STATUS, MODE_FORMAL_JOB, MODE_CAMPAIGN)

SMOKE_MARKER: str = ("NON-SCIENTIFIC ENGINEERING SMOKE — FORCED OUTCOME FIXTURES — PLUMBING "
                     "ONLY — NEVER EVIDENCE OF LEARNED FOOD SEEKING")
SMOKE_RECORD_KIND: str = "non_scientific_smoke"
PROBE_MARKER: str = "NON_SCIENTIFIC_LOCAL_PROBE"
PROBE_RECORD_KIND: str = "non_scientific_local_probe"
FORMAL_RECORD_KIND: str = "formal"
DIAGNOSTIC_MARKER: str = "EXPLORATORY_DIAGNOSTIC_ONLY"

#: The engineering smoke: one layout, one seed, forced FED and forced STARVED per condition.
SMOKE_N_LAYOUTS: int = 1
SMOKE_SEED: int = 0
SMOKE_HORIZON: int = 12
SMOKE_FORCED_FED_STEP: int = 4

#: The bounded, non-scientific local probe. Its reduced counts are a SEPARATE identity and
#: never overwrite or modify the proposed formal 16 / 128 / 256 / 128 configuration.
PROBE_PROTOCOL_VERSION: str = "swm-p3f-0.3-energy-foraging-local-probe-v1"
PROBE_MIN_NATURAL_FED: int = 4
PROBE_BOOTSTRAP_CAP_EPISODES: int = 32
PROBE_LEARNED_EPISODES: int = 32
PROBE_EVALUATION_EPISODES: int = 16
PROBE_CONDITIONS: Tuple[str, str] = (CONDITION_TWO_EYE, CONDITION_RANDOM_WALK)
PROBE_SEED: int = 0
PROBE_N_TRAINING_LAYOUTS: int = 2
PROBE_N_EVALUATION_LAYOUTS: int = 2

# ---------------------------------------------------------------------------
# The causal hunger diagnostic (amendment O8, construction half only).
# ---------------------------------------------------------------------------

#: Both values lie inside the trained support: the episode traverses h in [0.25, 1.0].
DIAGNOSTIC_HUNGER_LOW: float = 0.25
DIAGNOSTIC_HUNGER_HIGH: float = 0.75
#: The diagnostic reports; it does not decide. Its acceptance threshold is open (O8).
DIAGNOSTIC_HAS_ACCEPTANCE_THRESHOLD: bool = False

# ---------------------------------------------------------------------------
# Open decisions, and the formal gate they hold shut.
# ---------------------------------------------------------------------------

#: Open decisions this implementation resolved, with the amendment register id.
RESOLVED_OPEN_DECISIONS: Dict[str, str] = {
    "O1": "minimal hunger-conditioned search: always attempt a locomotor action; "
          "non-directional patrol fallback; translation_scale(E) = clip(E/E_0, 0, 1); "
          "rotation unscaled",
    "O2": "full-episode Monte Carlo credit over the lived trajectory, one backward pass",
    "O3": f"bootstrap minimum natural FED events = {BOOTSTRAP_MIN_NATURAL_FED}",
    "O4": f"bootstrap hard cap = {BOOTSTRAP_HARD_CAP_EPISODES} episodes",
    "O5": f"new data namespace {DATA_NAMESPACE!r}; placement key = "
          "(data_namespace, role, world_seed, layout_id, episode)",
    "O6": "existing geometry and legality rules reused; no initial overlap or contact; "
          "deterministic bounded resampling; resample count recorded; no visibility rule",
    "O9": f"{LEARNED_EPISODES_PER_JOB} learned episodes AFTER bootstrap; checkpoints at "
          f"{CHECKPOINT_LEARNED_EPISODES}; evaluation {EVALUATION_EPISODES_PER_JOB}",
    "O10": f"evaluation epsilon_external = {EVALUATION_EPSILON}; weights frozen; fallback "
           "invocation rate reported",
    "O11": "workload regenerated from executable configuration; consolidation episodes = 0",
}

#: Open decisions that remain UNRESOLVED. While this tuple is non-empty, no formal campaign
#: may be authorized by any token, and there is no override.
OPEN_DECISIONS_BLOCKING_FORMAL: Tuple[str, ...] = ("O7", "O8")
OPEN_DECISION_DETAIL: Dict[str, str] = {
    "O7": "formal success thresholds for every test of amendment §3.3 are not preregistered",
    "O8": "the causal hunger probe is implemented as a diagnostic; its acceptance threshold "
          "is deliberately undefined",
}

#: There is deliberately no formal confirmation token in this module. Minting one would make
#: the unresolved-decision gate look negotiable.
FORMAL_CONFIRMATION_TOKEN = None

# ---------------------------------------------------------------------------
# Schemas.
# ---------------------------------------------------------------------------

SCHEMA_SETTINGS: str = "phase3f-energy-settings-1.0"
SCHEMA_FOOD_SCHEDULE: str = "phase3f-energy-food-schedule-1.0"
SCHEMA_ENERGY: str = "phase3f-energy-manifest-1.0"
SCHEMA_CHECKPOINT: str = "phase3f-energy-checkpoint-identity-1.0"
SCHEMA_WORKLOAD: str = "phase3f-energy-workload-1.0"
SCHEMA_CAMPAIGN: str = "phase3f-energy-campaign-draft-1.0"
SCHEMA_JOB: str = "phase3f-energy-job-result-1.0"
SCHEMA_DIAGNOSTIC: str = "phase3f-energy-hunger-diagnostic-1.0"

TORCH_NUM_THREADS: int = p3f.TORCH_NUM_THREADS

# ---------------------------------------------------------------------------
# The information firewall, inherited verbatim and extended.
# ---------------------------------------------------------------------------

AGENT_VISIBLE_FIELDS: Tuple[str, ...] = (
    "z_left_t", "z_right_t", "energy_t", "hunger_t", "action_prev",
    "prediction_error_prev", "belief_prev", "action_t", "z_left_t1", "z_right_t1",
    "energy_t1", "hunger_t1", "r_food_t", "terminal")

FOOD_SIDECAR_FIELDS: Tuple[str, ...] = tuple(p3f.FOOD_SIDECAR_FIELDS) + (
    "food_episode_index", "food_resample_count", "food_schedule_key")
SIDECAR_ONLY_FIELDS: Tuple[str, ...] = tuple(p3f.SIDECAR_ONLY_FIELDS) + (
    "food_episode_index", "food_resample_count", "food_schedule_key")

FORBIDDEN_AGENT_INPUTS: Tuple[str, ...] = tuple(p3f.FORBIDDEN_AGENT_INPUTS) + (
    "a chemical field, scent gradient or scent sensor",
    "a label identifying which pixels belong to food",
    "closest-point geometry to the source",
    "god's-eye agent state",
)

# ---------------------------------------------------------------------------
# Derived helpers.
# ---------------------------------------------------------------------------


def candidate_actions() -> Tuple[Tuple[float, float], ...]:
    """The unchanged registered candidate set as ``(turn_rad, forward)`` pairs."""
    return p3f.candidate_actions()


def belief_dim(condition: str) -> int:
    """The belief width of a condition — inherited unchanged."""
    return p3f.belief_dim(condition)


def is_stateless(condition: str) -> bool:
    return p3f.is_stateless(condition)


def formal_is_blocked() -> Tuple[bool, Tuple[str, ...]]:
    """Whether a formal campaign is mechanically impossible, and why."""
    return bool(OPEN_DECISIONS_BLOCKING_FORMAL), OPEN_DECISIONS_BLOCKING_FORMAL


def registered_settings() -> Dict[str, Any]:
    """Serializable record of the whole revised configuration."""
    return {
        "schema": "phase3f_energy_settings",
        "schema_version": SCHEMA_SETTINGS,
        "experiment_id": EXPERIMENT_ID,
        "protocol_version": PROTOCOL_VERSION,
        "superseded_protocol_versions": list(SUPERSEDED_PROTOCOL_VERSIONS),
        "data_namespace": DATA_NAMESPACE,
        "perception_lineage_namespace": PERCEPTION_LINEAGE_NAMESPACE,
        "namespace_note": (
            "the RNG namespace advanced because food placement now varies per episode; the "
            "perceptual-lineage namespace is frozen because the pipeline, its manifest and "
            "the frozen encoder checksum are untouched"),
        "historical": {
            "protocol_path": HISTORICAL_PROTOCOL_PATH,
            "protocol_sha256": HISTORICAL_PROTOCOL_SHA256,
            "campaign_sha256": HISTORICAL_CAMPAIGN_SHA256,
            "status": "historically valid; unauthorized for formal execution",
        },
        "configuration_status": CONFIGURATION_STATUS,
        "frozen": False,
        "approved": False,
        "arm": ARM,
        "interpretation_limit": INTERPRETATION_LIMIT,
        "energy": {
            "E_0": ENERGY_INITIAL,
            "h_0": HUNGER_INITIAL,
            "hunger_is_energy_deficit": "h_t = 1 - E_t",
            "metabolic_decrement": METABOLIC_DECREMENT,
            "action_dependent_metabolism": ACTION_DEPENDENT_METABOLISM,
            "max_transitions": MAX_TRANSITIONS,
            "energy_at_horizon": round(ENERGY_INITIAL - MAX_TRANSITIONS
                                       * METABOLIC_DECREMENT, 12),
            "energy_on_feed": ENERGY_ON_FEED,
            "saturates_before_horizon": False,
        },
        "terminal": {
            "outcomes": list(OUTCOMES),
            "neutral_timeout_exists": False,
            "r_food": R_FOOD,
            "r_starved": R_STARVED,
            "r_ordinary": R_ORDINARY,
            "pulse_lasts_n_transitions": 1,
            "gamma": GAMMA,
        },
        "embodiment": {
            "translation_scale": "clip(E_t / E_0, 0, 1)",
            "translation_scale_reference": TRANSLATION_SCALE_REFERENCE,
            "rotation_is_scaled": ROTATION_IS_SCALED,
            "idle_action_exists": IDLE_ACTION_EXISTS,
            "candidate_prediction_uses_effective_action": True,
            "nominal_and_effective_recorded_separately": True,
            "collision_consumes_transition_and_energy": True,
        },
        "credit": {
            "rule": CREDIT_ASSIGNMENT_RULE,
            "target": CREDIT_TARGET_DEFINITION,
            "backward_passes_per_episode": BACKWARD_PASSES_PER_EPISODE,
            "multi_pass_replay": MULTI_PASS_REPLAY,
            "external_consolidation_dataset": None,
            "optimizer": OPTIMIZER,
            "value_learning_rate": VALUE_LEARNING_RATE,
            "weight_decay": WEIGHT_DECAY,
            "grad_clip_norm": GRAD_CLIP_NORM,
            "optimizer_lineage_unchanged": True,
        },
        "bootstrap": {
            "min_natural_fed": BOOTSTRAP_MIN_NATURAL_FED,
            "hard_cap_episodes": BOOTSTRAP_HARD_CAP_EPISODES,
            "policy": BOOTSTRAP_POLICY,
            "learns_from_lived_trajectory": BOOTSTRAP_LEARNS_FROM_LIVED_TRAJECTORY,
            "forced_resolution_permitted": False,
            "cap_without_minimum": "job INVALID, never reinterpreted as failed learning",
        },
        "phases": {
            "learned_episodes_per_job": LEARNED_EPISODES_PER_JOB,
            "learned_episodes_per_training_layout": LEARNED_EPISODES_PER_TRAINING_LAYOUT,
            "evaluation_episodes_per_job": EVALUATION_EPISODES_PER_JOB,
            "bootstrap_consumes_learned_episodes": False,
            "checkpoint_learned_episodes": list(CHECKPOINT_LEARNED_EPISODES),
            "checkpoints_are_passive": CHECKPOINTS_ARE_PASSIVE,
            "checkpoints_may_select_weights": CHECKPOINTS_MAY_SELECT_WEIGHTS,
            "consolidation_enabled": CONSOLIDATION_ENABLED,
            "consolidation_episodes_per_job": CONSOLIDATION_EPISODES_PER_JOB,
        },
        "exploration": {
            "learned_epsilon": EXPLORATION_EPSILON,
            "evaluation_epsilon": EVALUATION_EPSILON,
            "annealed": False,
            "fallback_policy": FALLBACK_POLICY,
            "value_tie_epsilon": VALUE_TIE_EPSILON,
            "fallback_on_tie_or_non_finite": True,
            "fallback_is_immobility": False,
        },
        "food": {
            "radius": FOOD_RADIUS,
            "n_vertices": FOOD_N_VERTICES,
            "non_collidable": FOOD_NON_COLLIDABLE,
            "varies_per_episode": True,
            "placement_uses_visibility": PLACEMENT_USES_VISIBILITY,
            "start_separation_margin": FOOD_START_SEPARATION_MARGIN,
        },
        "roles": {"opened": list(OPENED_ROLES), "refused": list(REFUSED_ROLES)},
        "conditions": {"all": list(CONDITIONS), "learned": list(LEARNED_CONDITIONS)},
        "seeds": list(SEEDS),
        "firewall": {
            "agent_visible_fields": list(AGENT_VISIBLE_FIELDS),
            "sidecar_only_fields": list(SIDECAR_ONLY_FIELDS),
            "forbidden_agent_inputs": list(FORBIDDEN_AGENT_INPUTS),
        },
        "open_decisions": {
            "resolved": dict(RESOLVED_OPEN_DECISIONS),
            "blocking_formal": list(OPEN_DECISIONS_BLOCKING_FORMAL),
            "detail": dict(OPEN_DECISION_DETAIL),
        },
        "authorization": {
            "formal_campaign_authorizable": False,
            "formal_token_exists": FORMAL_CONFIRMATION_TOKEN is not None,
            "reason": ("open decisions O7 and O8 hold the formal gate shut; no token can "
                       "bypass the unresolved-decision gate"),
        },
    }


def settings_sha256() -> str:
    """Content hash of the whole revised configuration."""
    return sha256_of(registered_settings())


def _validate() -> None:
    """Assert the revised arithmetic at import, so a typo can never load silently."""
    assert PROTOCOL_VERSION not in SUPERSEDED_PROTOCOL_VERSIONS
    assert DATA_NAMESPACE == PROTOCOL_VERSION, \
        "the revised RNG namespace is the revised protocol revision"
    assert DATA_NAMESPACE not in SUPERSEDED_PROTOCOL_VERSIONS, \
        "the revised world must not reuse a superseded RNG namespace"
    assert PERCEPTION_LINEAGE_NAMESPACE == p3f.DATA_NAMESPACE, \
        ("the perceptual lineage namespace must stay frozen at the historical value, or "
         "lineage_id would move and the committed Step Zero record would go stale")
    assert PERCEPTION_LINEAGE_NAMESPACE != DATA_NAMESPACE

    # The energy contract reaches its endpoint EXACTLY, not approximately.
    assert HUNGER_INITIAL == 0.25 and ENERGY_INITIAL == 0.75
    assert METABOLIC_DECREMENT * MAX_TRANSITIONS == ENERGY_INITIAL, \
        "E_0 must be spent exactly at the horizon"
    e = ENERGY_INITIAL
    for _ in range(MAX_TRANSITIONS):
        e = max(ENERGY_MIN, e - METABOLIC_DECREMENT)
    assert e == 0.0, f"repeated depletion must reach exactly zero, got {e!r}"
    # No saturation before the end: hunger is strictly below 1 until the final transition.
    assert ENERGY_INITIAL - (MAX_TRANSITIONS - 1) * METABOLIC_DECREMENT > 0.0

    assert R_FOOD == 1.0 and R_STARVED == 0.0 and R_ORDINARY == 0.0
    assert 0.0 < GAMMA < 1.0
    assert len(OUTCOMES) == 2 and len(set(OUTCOMES)) == 2
    assert not ACTION_DEPENDENT_METABOLISM
    assert not ROTATION_IS_SCALED and not IDLE_ACTION_EXISTS
    assert TRANSLATION_SCALE_REFERENCE == ENERGY_INITIAL

    assert BACKWARD_PASSES_PER_EPISODE == 1 and REPLAY_PASSES == 1
    assert not MULTI_PASS_REPLAY
    assert CONSOLIDATION_EPISODES_PER_JOB == 0 and not CONSOLIDATION_ENABLED
    assert not CHECKPOINTS_MAY_SELECT_WEIGHTS and CHECKPOINTS_ARE_PASSIVE
    assert CHECKPOINT_LEARNED_EPISODES == (64, 128, 192, 256)
    assert CHECKPOINT_LEARNED_EPISODES[-1] == LEARNED_EPISODES_PER_JOB
    assert all(0 < c <= LEARNED_EPISODES_PER_JOB for c in CHECKPOINT_LEARNED_EPISODES)

    assert LEARNED_EPISODES_PER_TRAINING_LAYOUT * N_TRAINING_LAYOUTS \
        == LEARNED_EPISODES_PER_JOB
    assert EVALUATION_EPISODES_PER_EVAL_LAYOUT * N_EVALUATION_LAYOUTS \
        == EVALUATION_EPISODES_PER_JOB
    assert 0 < BOOTSTRAP_MIN_NATURAL_FED < BOOTSTRAP_HARD_CAP_EPISODES

    assert EVALUATION_EPSILON == 0.0
    assert 0.0 <= EXPLORATION_EPSILON <= 1.0
    assert VALUE_TIE_EPSILON > 0.0

    assert ROLE_CONSOLIDATION in REFUSED_ROLES and ROLE_SEALED in REFUSED_ROLES
    assert set(OPENED_ROLES).isdisjoint(REFUSED_ROLES)

    assert len(candidate_actions()) == N_CANDIDATE_ACTIONS == 15
    for turn, fwd in candidate_actions():
        assert abs(turn) <= abs(POL.MAX_TURN_DEG) * 3.141592653589793 / 180.0 + 1e-12
        assert POL.MIN_FORWARD - 1e-12 <= fwd <= POL.MAX_FORWARD + 1e-12
        assert fwd > 0.0, "no candidate may be an idle or no-op action"

    assert set(AGENT_VISIBLE_FIELDS).isdisjoint(SIDECAR_ONLY_FIELDS)
    assert set(FOOD_SIDECAR_FIELDS).issubset(SIDECAR_ONLY_FIELDS)

    assert OPEN_DECISIONS_BLOCKING_FORMAL, \
        "O7 and O8 are open; the formal gate must stay shut"
    assert set(OPEN_DECISIONS_BLOCKING_FORMAL).isdisjoint(RESOLVED_OPEN_DECISIONS)
    assert FORMAL_CONFIRMATION_TOKEN is None, "no formal token may be minted here"

    # The probe is a separate, reduced identity and may never masquerade as the formal one.
    assert PROBE_PROTOCOL_VERSION != PROTOCOL_VERSION
    assert PROBE_MIN_NATURAL_FED < BOOTSTRAP_MIN_NATURAL_FED
    assert PROBE_BOOTSTRAP_CAP_EPISODES < BOOTSTRAP_HARD_CAP_EPISODES
    assert PROBE_LEARNED_EPISODES < LEARNED_EPISODES_PER_JOB
    assert PROBE_EVALUATION_EPISODES < EVALUATION_EPISODES_PER_JOB


_validate()


__all__ = [
    "EXPERIMENT_ID", "PROTOCOL_VERSION", "SUPERSEDED_PROTOCOL_VERSIONS", "DATA_NAMESPACE",
    "PERCEPTION_LINEAGE_NAMESPACE", "PROTOCOL_PATH", "AMENDMENT_PATH",
    "HISTORICAL_PROTOCOL_PATH", "CONTRACT_PATH", "PHASE", "CONFIGURATION_STATUS", "ARM",
    "INTERPRETATION_LIMIT", "HISTORICAL_PROTOCOL_SHA256", "HISTORICAL_CAMPAIGN_SHA256",
    "ENERGY_MIN", "ENERGY_MAX", "ENERGY_INITIAL", "HUNGER_INITIAL", "METABOLIC_DECREMENT",
    "MAX_TRANSITIONS", "ENERGY_ON_FEED", "ACTION_DEPENDENT_METABOLISM",
    "OUTCOME_FED", "OUTCOME_STARVED", "OUTCOMES", "R_FOOD", "R_STARVED", "R_ORDINARY",
    "GAMMA", "TRANSLATION_SCALE_REFERENCE", "ROTATION_IS_SCALED", "IDLE_ACTION_EXISTS",
    "CANDIDATE_TURNS_DEG", "CANDIDATE_FORWARDS", "N_CANDIDATE_ACTIONS",
    "EXPLORATION_EPSILON", "EVALUATION_EPSILON", "VALUE_TIE_EPSILON", "FALLBACK_POLICY",
    "CREDIT_ASSIGNMENT_RULE", "BACKWARD_PASSES_PER_EPISODE", "REPLAY_PASSES",
    "MULTI_PASS_REPLAY", "CREDIT_TARGET_DEFINITION", "VALUE_LEARNING_RATE", "OPTIMIZER",
    "WEIGHT_DECAY", "GRAD_CLIP_NORM", "PREDICTOR_LEARNING_RATE", "VALUE_HIDDEN",
    "VALUE_REPRESENTATION",
    "BOOTSTRAP_MIN_NATURAL_FED", "BOOTSTRAP_HARD_CAP_EPISODES", "BOOTSTRAP_POLICY",
    "BOOTSTRAP_LEARNS_FROM_LIVED_TRAJECTORY", "FORCED_OUTCOME_MARKER",
    "ROLE_TRAINING", "ROLE_EVALUATION", "ROLE_CONSOLIDATION", "ROLE_SEALED",
    "OPENED_ROLES", "REFUSED_ROLES", "N_TRAINING_LAYOUTS", "N_EVALUATION_LAYOUTS",
    "LEARNED_EPISODES_PER_JOB", "EVALUATION_EPISODES_PER_JOB",
    "LEARNED_EPISODES_PER_TRAINING_LAYOUT", "EVALUATION_EPISODES_PER_EVAL_LAYOUT",
    "CHECKPOINT_LEARNED_EPISODES", "CHECKPOINTS_ARE_PASSIVE",
    "CHECKPOINTS_MAY_SELECT_WEIGHTS", "CONSOLIDATION_ENABLED",
    "CONSOLIDATION_EPISODES_PER_JOB",
    "CONDITION_TWO_EYE", "CONDITION_RANDOM_WALK", "CONDITION_SINGLE_EYE",
    "CONDITION_STATELESS_TWO_EYE", "CONDITIONS", "LEARNED_CONDITIONS",
    "RETIRED_CONDITIONS", "INTEGRATOR_FAMILY", "SEEDS", "N_SEEDS",
    "FOOD_RADIUS", "FOOD_N_VERTICES", "FOOD_KIND", "FOOD_NON_COLLIDABLE", "FOOD_WALL_BAND",
    "FOOD_WALL_MARGIN", "FOOD_SURFACE_CLEARANCE", "FOOD_PLACEMENT_MAX_TRIES",
    "FOOD_START_SEPARATION_MARGIN", "PLACEMENT_USES_VISIBILITY",
    "MODE_VERIFY", "MODE_WORKLOAD", "MODE_SMOKE", "MODE_PROBE", "MODE_STATUS",
    "MODE_FORMAL_JOB", "MODE_CAMPAIGN", "MODES",
    "MODE_RETENTION_PROBE", "MODE_FOOD_MEMORY_PROBE", "MODE_INNATE_PROBE",
    "SMOKE_MARKER", "SMOKE_RECORD_KIND", "PROBE_MARKER", "PROBE_RECORD_KIND",
    "FORMAL_RECORD_KIND", "DIAGNOSTIC_MARKER", "SMOKE_N_LAYOUTS", "SMOKE_SEED",
    "SMOKE_HORIZON", "SMOKE_FORCED_FED_STEP",
    "PROBE_PROTOCOL_VERSION", "PROBE_MIN_NATURAL_FED", "PROBE_BOOTSTRAP_CAP_EPISODES",
    "PROBE_LEARNED_EPISODES", "PROBE_EVALUATION_EPISODES", "PROBE_CONDITIONS", "PROBE_SEED",
    "PROBE_N_TRAINING_LAYOUTS", "PROBE_N_EVALUATION_LAYOUTS",
    "DIAGNOSTIC_HUNGER_LOW", "DIAGNOSTIC_HUNGER_HIGH",
    "DIAGNOSTIC_HAS_ACCEPTANCE_THRESHOLD",
    "RESOLVED_OPEN_DECISIONS", "OPEN_DECISIONS_BLOCKING_FORMAL", "OPEN_DECISION_DETAIL",
    "FORMAL_CONFIRMATION_TOKEN", "SCHEMA_SETTINGS", "SCHEMA_FOOD_SCHEDULE", "SCHEMA_ENERGY",
    "SCHEMA_CHECKPOINT", "SCHEMA_WORKLOAD", "SCHEMA_CAMPAIGN", "SCHEMA_JOB",
    "SCHEMA_DIAGNOSTIC", "TORCH_NUM_THREADS",
    "AGENT_VISIBLE_FIELDS", "FOOD_SIDECAR_FIELDS", "SIDECAR_ONLY_FIELDS",
    "FORBIDDEN_AGENT_INPUTS",
    "candidate_actions", "belief_dim", "is_stateless", "formal_is_blocked",
    "registered_settings", "settings_sha256",
]
