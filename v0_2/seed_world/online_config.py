"""Online random-walk bridge — the one registered configuration.

Single source of truth for every value the frozen protocol
(``docs/V0_2_ONLINE_RANDOM_WALK_PROTOCOL.md``, version ``swm-orw-1.0``, frozen 2026-08-01)
fixes for ``online_random_walk_bridge_v1``. Mirrors the ``stage_b_config`` idiom: nothing
here is tuned from a result; it is imported, never edited to chase an outcome.

Every optimization constant is inherited from the executable v0.1 stack via
``stage_b_config`` (which itself records the exact v0.1 source symbol for each value), so
this module never re-declares an inherited number in a second place.

Protocol facts encoded here, and where they come from:

* **§8.1** exactly ``FORMAL_TOTAL_STEPS = 1000`` optimizer updates per valid formal run —
  a fixed prospective resource allocation, **not** a success criterion. There is **no**
  early-stopping rule anywhere in this experiment.
* **§8.3** ``FORMAL_N_TRAIN_LAYOUTS = 32`` x ``FORMAL_STREAMS_PER_TRAIN_LAYOUT = 8`` =
  ``FORMAL_N_STREAMS = 256`` persistent streams, one fresh sequential transition each per
  update, batch 256, no replay, no resets.
* **§10.1** a frozen validation bank of ``8 x 4 x 100 = 3200`` transitions per arm.
* **§10.2** validation at step 0 (initialization diagnostic, never eligible) and every 25
  steps through 1,000 (40 eligible checkpoints; nine of them inside the 500-700 window).
* **§11.4** fixed-exposure reporting at 100/250/500/600/700/1000.
* **§18-D** five paired replicates ``[0, 1, 2, 3, 4]``.
"""

from __future__ import annotations

from typing import Any, Dict, Tuple

from seed_world import stage_b_config as sb

# ---------------------------------------------------------------------------
# Identity (protocol §1).
# ---------------------------------------------------------------------------

EXPERIMENT_ID: str = "online_random_walk_bridge_v1"
PROTOCOL_VERSION: str = "swm-orw-1.0"
PROTOCOL_PATH: str = "docs/V0_2_ONLINE_RANDOM_WALK_PROTOCOL.md"
PROTOCOL_REGISTERED_DATE: str = "2026-08-01"

#: Arm identifiers. ``v01_derived`` is NEVER called "v0.1": it is the v0.1-derived package
#: with the five authorized online changes and the seven named deviations (protocol §6.1).
ARM_V01_DERIVED: str = "v01_derived"
ARM_V02_BINOCULAR: str = "v02_binocular"
ARMS: Tuple[str, str] = (ARM_V01_DERIVED, ARM_V02_BINOCULAR)

# ---------------------------------------------------------------------------
# Layout bank and roles (protocol §9.1, §18-A).
# ---------------------------------------------------------------------------

LAYOUT_ID_PREFIX: str = "orw_layout"
#: Own seed base and own id namespace, disjoint from the Stage A bank (``20260725``).
ONLINE_LAYOUT_SEED_BASE: int = 20260801
ONLINE_LAYOUT_SPLIT_SEED: int = 811419

N_LAYOUTS: int = 48
N_TRAIN_LAYOUTS: int = 32
N_VALIDATION_LAYOUTS: int = 8
N_CONFIRMATORY_LAYOUTS: int = 8

ROLE_TRAIN: str = "train"
ROLE_VALIDATION: str = "validation"
ROLE_CONFIRMATORY: str = "confirmatory_test"
ROLES: Tuple[str, str, str] = (ROLE_TRAIN, ROLE_VALIDATION, ROLE_CONFIRMATORY)

# ---------------------------------------------------------------------------
# Formal training-stream design (protocol §8.3, §18-B).
# ---------------------------------------------------------------------------

FORMAL_N_STREAMS: int = 256
FORMAL_STREAMS_PER_TRAIN_LAYOUT: int = 8
FORMAL_N_TRAIN_LAYOUTS: int = N_TRAIN_LAYOUTS
FORMAL_TOTAL_STEPS: int = 1_000
BATCH_SIZE: int = sb.BATCH_SIZE                      # 256, inherited from executable v0.1

#: No replay, no buffer, no scheduled reset — the three registered "none"s.
REPLAY_BUFFER_SIZE = None
REPLAY_SAMPLING_POLICY: str = "none"
RESET_POLICY: str = "none"

FORMAL_GENERATED_TRANSITIONS: int = FORMAL_N_STREAMS * FORMAL_TOTAL_STEPS   # 256_000

#: Historical v0.1 distinct training transitions, for the registered comparison (§8.2).
V0_1_DISTINCT_TRAINING_TRANSITIONS: int = 280_000

# ---------------------------------------------------------------------------
# Validation bank (protocol §10.1, §18-C).
# ---------------------------------------------------------------------------

VAL_STREAMS_PER_LAYOUT: int = 4
VAL_TRANSITIONS_PER_STREAM: int = 100
VAL_N_TRANSITIONS: int = (N_VALIDATION_LAYOUTS * VAL_STREAMS_PER_LAYOUT
                          * VAL_TRANSITIONS_PER_STREAM)                     # 3_200

# ---------------------------------------------------------------------------
# Validation schedule and reporting (protocol §10.2, §11.4, §18-I).
# ---------------------------------------------------------------------------

VALIDATION_INTERVAL: int = 25
#: The 500-700 reference window from Stage B v2, inclusive.
REFERENCE_WINDOW: Tuple[int, int] = (500, 700)
FIXED_EXPOSURE_STEPS: Tuple[int, ...] = (100, 250, 500, 600, 700, 1000)

# ---------------------------------------------------------------------------
# Replicates (protocol §9.5, §18-D).
# ---------------------------------------------------------------------------

REPLICATES: Tuple[int, ...] = (0, 1, 2, 3, 4)

# ---------------------------------------------------------------------------
# Selection (protocol §10.3, §10.4).
# ---------------------------------------------------------------------------

SELECTION_RULE: str = ("lowest arm-authoritative validation cosine error over the eligible "
                       "grid; exact ties -> earliest eligible step (err < best - 1e-15)")
SELECTION_TIE_EPS: float = 1e-15
STEP0_ROLE: str = "initialization_diagnostic_never_eligible"

RUN_STATUS_COMPLETE: str = "complete"
RUN_STATUS_INVALID: str = "invalid"

# ---------------------------------------------------------------------------
# Execution modes and the formal guard (authorization §7).
# ---------------------------------------------------------------------------

MODE_SMOKE: str = "smoke"
MODE_DRY_RUN: str = "dry-run"
MODE_FORMAL: str = "formal"
DEFAULT_MODE: str = MODE_SMOKE
#: A formal run additionally requires this exact token AND the frozen protocol SHA-256.
FORMAL_CONFIRMATION_TOKEN: str = "I-HAVE-SEPARATE-AUTHORIZATION-FOR-A-FORMAL-RUN"

SMOKE_MARKER: str = "NON-SCIENTIFIC ENGINEERING SMOKE TEST — DO NOT AGGREGATE"
SMOKE_RECORD_KIND: str = "non_scientific_smoke"

# ---------------------------------------------------------------------------
# Determinism (protocol §13.3).
# ---------------------------------------------------------------------------

TORCH_NUM_THREADS: int = sb.TORCH_NUM_THREADS
LATENT_CACHE_TOLERANCE: float = 0.0          # exact: same world, pose, pipeline


# ---------------------------------------------------------------------------
# Derived schedules (functions, so the registered rule lives in exactly one place).
# ---------------------------------------------------------------------------

def validation_schedule(total_steps: int = FORMAL_TOTAL_STEPS,
                        interval: int = VALIDATION_INTERVAL) -> Tuple[int, ...]:
    """Step 0 (diagnostic) then every ``interval`` steps through ``total_steps``."""
    return (0,) + tuple(range(interval, total_steps + 1, interval))


def eligible_steps(total_steps: int = FORMAL_TOTAL_STEPS,
                   interval: int = VALIDATION_INTERVAL) -> Tuple[int, ...]:
    """Steps eligible for checkpoint selection — everything except step 0 (§10.2)."""
    return tuple(s for s in validation_schedule(total_steps, interval) if s > 0)


def reference_window_steps(total_steps: int = FORMAL_TOTAL_STEPS,
                           interval: int = VALIDATION_INTERVAL) -> Tuple[int, ...]:
    """The eligible checkpoints inside the inclusive 500-700 reference window.

    On the registered formal grid this is exactly nine steps:
    ``500, 525, 550, 575, 600, 625, 650, 675, 700`` (§10.2).
    """
    lo, hi = REFERENCE_WINDOW
    return tuple(s for s in eligible_steps(total_steps, interval) if lo <= s <= hi)


def exposure_at(step: int, batch_size: int = BATCH_SIZE) -> int:
    """Examples presented (= generated = distinct transitions) after ``step`` updates."""
    return int(batch_size) * int(step)


def registered_arithmetic() -> Dict[str, Any]:
    """The registered 256,000-vs-280,000 comparison (§8.2), computed, never narrated."""
    generated = FORMAL_GENERATED_TRANSITIONS
    historical = V0_1_DISTINCT_TRAINING_TRANSITIONS
    return {
        "generated_training_transitions": generated,
        "v0_1_distinct_training_transitions": historical,
        "absolute_difference_fewer": historical - generated,
        "fraction_of_v0_1": generated / historical,
        "fraction_of_v0_1_pct": round(100.0 * generated / historical, 2),
        "relative_shortfall_pct": round(100.0 * (historical - generated) / historical, 2),
        "note": ("similar in magnitude but NOT identical; never described as identical "
                 "(protocol §8.2)"),
    }


def registered_settings() -> Dict[str, Any]:
    """Serializable record of every registered value, for the experiment manifest."""
    return {
        "experiment_id": EXPERIMENT_ID,
        "protocol_version": PROTOCOL_VERSION,
        "protocol_path": PROTOCOL_PATH,
        "protocol_registered_date": PROTOCOL_REGISTERED_DATE,
        "arms": list(ARMS),
        "layout_bank": {
            "n_layouts": N_LAYOUTS,
            "n_train": N_TRAIN_LAYOUTS,
            "n_validation": N_VALIDATION_LAYOUTS,
            "n_confirmatory_test": N_CONFIRMATORY_LAYOUTS,
            "id_prefix": LAYOUT_ID_PREFIX,
            "layout_seed_base": ONLINE_LAYOUT_SEED_BASE,
            "split_seed": ONLINE_LAYOUT_SPLIT_SEED,
            "confirmatory_sealing": ("registered by id, role, generation seed, geometry "
                                     "hash and spawn validity ONLY; geometry not written, "
                                     "not rendered, not encoded, not evaluated (§9.2)"),
        },
        "training_streams": {
            "n_streams": FORMAL_N_STREAMS,
            "streams_per_train_layout": FORMAL_STREAMS_PER_TRAIN_LAYOUT,
            "batch_size": BATCH_SIZE,
            "total_steps": FORMAL_TOTAL_STEPS,
            "replay_buffer_size": REPLAY_BUFFER_SIZE,
            "replay_sampling_policy": REPLAY_SAMPLING_POLICY,
            "reset_policy": RESET_POLICY,
            "transitions_per_stream_per_update": 1,
            "presentations_per_generated_transition": 1,
        },
        "exposure_arithmetic": registered_arithmetic(),
        "validation_bank": {
            "n_validation_layouts": N_VALIDATION_LAYOUTS,
            "streams_per_layout": VAL_STREAMS_PER_LAYOUT,
            "transitions_per_stream": VAL_TRANSITIONS_PER_STREAM,
            "n_transitions_per_arm": VAL_N_TRANSITIONS,
            "frozen": True,
            "reused_unchanged_at_every_checkpoint": True,
            "identical_across_replicates": True,
            "excluded_from_training_exposure": True,
        },
        "validation_schedule": {
            "schedule": list(validation_schedule()),
            "n_evaluations": len(validation_schedule()),
            "eligible_steps": list(eligible_steps()),
            "n_eligible": len(eligible_steps()),
            "step_0": STEP0_ROLE,
            "interval": VALIDATION_INTERVAL,
            "reference_window": list(REFERENCE_WINDOW),
            "reference_window_steps": list(reference_window_steps()),
            "n_reference_window_steps": len(reference_window_steps()),
        },
        "fixed_exposure_steps": list(FIXED_EXPOSURE_STEPS),
        "replicates": list(REPLICATES),
        "selection": {
            "rule": SELECTION_RULE,
            "tie_break": "earliest eligible step",
            "tie_epsilon": SELECTION_TIE_EPS,
            "boundary_censoring": (f"selection_boundary_censored when the selected step is "
                                   f"{FORMAL_TOTAL_STEPS}"),
            "early_stopping": "none — no early, plateau, or success-based stopping (§8.1)",
        },
        "competence_coordinate": ("NONE AUTHORIZED — no common cross-version competence or "
                                  "adequacy threshold exists; cross-version 'learned faster' "
                                  "claims are prohibited (§10.5)"),
        "optimization_inherited_from_executable_v0_1": sb.inherited_settings()["optimization"],
        "loss_inherited_from_executable_v0_1": sb.loss_definition(),
        "action_support": sb.action_support_provenance(),
        "determinism": {
            "torch_num_threads": TORCH_NUM_THREADS,
            "latent_cache_tolerance": LATENT_CACHE_TOLERANCE,
            "note": ("bit-identical reproduction is guaranteed only within a pinned software "
                     "stack and device class; cross-device identity is not claimed"),
        },
    }


def _validate() -> None:
    """Assert the registered arithmetic at import, so a typo can never load silently."""
    assert N_TRAIN_LAYOUTS + N_VALIDATION_LAYOUTS + N_CONFIRMATORY_LAYOUTS == N_LAYOUTS
    assert FORMAL_N_TRAIN_LAYOUTS * FORMAL_STREAMS_PER_TRAIN_LAYOUT == FORMAL_N_STREAMS
    assert FORMAL_N_STREAMS == BATCH_SIZE, "one fresh transition per batch element per update"
    assert FORMAL_GENERATED_TRANSITIONS == FORMAL_N_STREAMS * FORMAL_TOTAL_STEPS
    assert VAL_N_TRANSITIONS == 3_200
    assert len(eligible_steps()) == 40, "protocol §10.2: 40 eligible checkpoints"
    assert len(validation_schedule()) == 41, "40 eligible + the step-0 diagnostic"
    assert reference_window_steps() == (500, 525, 550, 575, 600, 625, 650, 675, 700), \
        "protocol §10.2: the inclusive 500-700 window contains exactly nine checkpoints"
    assert 0 not in eligible_steps(), "step 0 is never eligible for selection"
    assert all(s in eligible_steps() for s in FIXED_EXPOSURE_STEPS), \
        "every fixed-exposure step must be on the eligible grid"
    assert REPLAY_BUFFER_SIZE is None and REPLAY_SAMPLING_POLICY == "none"
    assert RESET_POLICY == "none"
    assert len(REPLICATES) == 5


_validate()


__all__ = [
    "EXPERIMENT_ID", "PROTOCOL_VERSION", "PROTOCOL_PATH", "PROTOCOL_REGISTERED_DATE",
    "ARM_V01_DERIVED", "ARM_V02_BINOCULAR", "ARMS",
    "LAYOUT_ID_PREFIX", "ONLINE_LAYOUT_SEED_BASE", "ONLINE_LAYOUT_SPLIT_SEED",
    "N_LAYOUTS", "N_TRAIN_LAYOUTS", "N_VALIDATION_LAYOUTS", "N_CONFIRMATORY_LAYOUTS",
    "ROLE_TRAIN", "ROLE_VALIDATION", "ROLE_CONFIRMATORY", "ROLES",
    "FORMAL_N_STREAMS", "FORMAL_STREAMS_PER_TRAIN_LAYOUT", "FORMAL_N_TRAIN_LAYOUTS",
    "FORMAL_TOTAL_STEPS", "BATCH_SIZE", "REPLAY_BUFFER_SIZE", "REPLAY_SAMPLING_POLICY",
    "RESET_POLICY", "FORMAL_GENERATED_TRANSITIONS", "V0_1_DISTINCT_TRAINING_TRANSITIONS",
    "VAL_STREAMS_PER_LAYOUT", "VAL_TRANSITIONS_PER_STREAM", "VAL_N_TRANSITIONS",
    "VALIDATION_INTERVAL", "REFERENCE_WINDOW", "FIXED_EXPOSURE_STEPS", "REPLICATES",
    "SELECTION_RULE", "SELECTION_TIE_EPS", "STEP0_ROLE",
    "RUN_STATUS_COMPLETE", "RUN_STATUS_INVALID",
    "MODE_SMOKE", "MODE_DRY_RUN", "MODE_FORMAL", "DEFAULT_MODE",
    "FORMAL_CONFIRMATION_TOKEN", "SMOKE_MARKER", "SMOKE_RECORD_KIND",
    "TORCH_NUM_THREADS", "LATENT_CACHE_TOLERANCE",
    "validation_schedule", "eligible_steps", "reference_window_steps", "exposure_at",
    "registered_arithmetic", "registered_settings",
]
