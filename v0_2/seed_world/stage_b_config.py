"""Stage B — the one frozen configuration for the first-look binocular predictor.

Single source of truth for every fixed value the Stage B pipeline consumes, mirroring the
v0.1 ``predictor_config`` idiom. Nothing here is tuned from any Stage B result; it is
imported, never edited to chase an outcome (`V0_2_STAGE_B_CONTRACT.md` §7.5).

Provenance of every inherited value
-----------------------------------
Stage B inherits predictor mechanics from the **final executable v0.1 code**, not from any
narrative document (contract §6.1). Each constant below records the exact v0.1 source symbol
it was read from. The v0.2 tree is self-contained (it never imports ``experiment/``), so the
values are *ported* here verbatim rather than imported, and
``tests/test_stage_b_inheritance.py`` re-reads the v0.1 sources and asserts they still agree.

Two inherited facts are load-bearing and easy to get wrong:

* the executable v0.1 **training loss is composite** --
  ``cosine + 0.10 * MSE`` (``experiment/seed_world/predictor.py:predictor_loss``); and
* the executable v0.1 **checkpoint/plateau metric is cosine only**
  (``experiment/seed_world/train_predictor.py:_val_cosine_error``).

Stage B preserves that distinction exactly. See ``V0_2_STAGE_B_CONTRACT.md`` §7.3/§7.4 and
its 2026-07-27 pre-freeze amendment.
"""

from __future__ import annotations

import math
from typing import Dict, Tuple

# ---------------------------------------------------------------------------
# Perceptual substrate (Stage A; READ, never changed).
# ---------------------------------------------------------------------------

#: Per-eye frozen DINOv2-small CLS width (Stage A ``pipeline.BinocularLatent``).
LATENT_DIM_PER_EYE: int = 384
#: Ordered ``[left; right]`` concatenation width -- the ONLY authorized adaptation (§6.2).
BINOCULAR_LATENT_DIM: int = 2 * LATENT_DIM_PER_EYE
#: ``(turn_rad, forward)`` -- unchanged from v0.1 (``predictor_config.ACTION_DIM``).
ACTION_DIM: int = 2

# ---------------------------------------------------------------------------
# Model architecture -- inherited unchanged from v0.1 predictor_config.
# ---------------------------------------------------------------------------

#: v0.1 ``predictor_config.ACTION_ENCODER_HIDDEN``.
ACTION_ENCODER_HIDDEN: int = 32
#: v0.1 ``predictor_config.TRUNK_HIDDEN``.
TRUNK_HIDDEN: int = 512

# ---------------------------------------------------------------------------
# Action support -- the frozen normalization support.
# ---------------------------------------------------------------------------
# v0.1 read these from ``instinct.py`` via ``confirmatory.TURN_SUPPORT_RAD`` /
# ``FORWARD_MIN_SUPPORT`` / ``FORWARD_MAX_SUPPORT``. The v0.2 policy that actually generated
# ``discovery_small_v1`` (``seed_world.policy``) declares the identical support, so the
# inherited normalization applies unchanged and is verified against the stored actions.

#: v0.2 ``policy.MAX_TURN_DEG`` == v0.1 ``instinct.MAX_TURN_DEG``.
MAX_TURN_DEG: float = 20.0
TURN_SUPPORT: float = math.radians(MAX_TURN_DEG)
#: v0.2 ``policy.MIN_FORWARD`` == v0.1 ``instinct.MIN_FORWARD``.
FORWARD_MIN: float = 0.2
#: v0.2 ``policy.MAX_FORWARD`` == v0.1 ``instinct.MAX_FORWARD``.
FORWARD_MAX: float = 0.6

# ---------------------------------------------------------------------------
# Loss -- the COMPLETE executable v0.1 composite (contract §7.3, amended 2026-07-27).
# ---------------------------------------------------------------------------

#: v0.1 ``predictor_config.LOSS_MSE_WEIGHT``; loss = cosine + 0.10 * MSE, per eye.
LOSS_MSE_WEIGHT: float = 0.10

# ---------------------------------------------------------------------------
# Optimizer / training budget -- inherited unchanged from v0.1 predictor_config.
# ---------------------------------------------------------------------------

LEARNING_RATE: float = 1.0e-3          # v0.1 predictor_config.LEARNING_RATE
WEIGHT_DECAY: float = 1.0e-4           # v0.1 predictor_config.WEIGHT_DECAY
BATCH_SIZE: int = 256                  # v0.1 predictor_config.BATCH_SIZE
GRAD_CLIP_NORM: float = 1.0            # v0.1 predictor_config.GRAD_CLIP_NORM
MAX_OPTIMIZER_STEPS: int = 100_000     # v0.1 predictor_config.MAX_OPTIMIZER_STEPS
VALIDATION_INTERVAL_STEPS: int = 1_000  # v0.1 predictor_config.VALIDATION_INTERVAL_STEPS
MIN_VALIDATION_EVALS: int = 20         # v0.1 predictor_config.MIN_VALIDATION_EVALS
PLATEAU_WINDOW: int = 10               # v0.1 predictor_config.PLATEAU_WINDOW
PLATEAU_REL_IMPROVEMENT: float = 0.01  # v0.1 predictor_config.PLATEAU_REL_IMPROVEMENT
#: v0.1 optimizer family (``train_predictor.train_one_seed``: ``torch.optim.AdamW``).
OPTIMIZER: str = "AdamW"

# ---------------------------------------------------------------------------
# Stage B specific (contract §5, §7, §8) -- NOT inherited from v0.1.
# ---------------------------------------------------------------------------

EXPERIMENT_ID: str = "stage_b_first_look_v1"

#: Contract §7.1 -- exactly three paired seeds (v0.1 used five; Stage B governs here).
STAGE_B_SEEDS: Tuple[int, ...] = (0, 1, 2)

#: Contract §5.2 -- deterministic 6/2 discovery split.
SPLIT_ALGORITHM: str = "stage_b_discovery_split_v1"
SPLIT_N_TRAIN: int = 6
SPLIT_N_VALIDATION: int = 2

#: Contract §8.3 -- deterministic per-(condition, seed, layout) action permutation.
ACTION_SHUFFLE_ALGORITHM: str = "stage_b_action_shuffle_v1"

#: Condition id -> the immutable Stage A arm name it loads.
#: ``colocated`` is the preserved legacy identifier for the duplicated-channel capacity
#: control (BINOCULAR_CONTRACT §17.8); the condition id used in every Stage B artifact and
#: in the action-shuffle hash string is ``duplicated``.
CONDITIONS: Tuple[Tuple[str, str], ...] = (
    ("primary", "primary"),
    ("duplicated", "colocated"),
)

#: Frozen expected corpus shape (contract §3.1) -- asserted, never inferred.
EXPECTED_TRANSITIONS_PER_ARM: int = 3_200
EXPECTED_DISCOVERY_LAYOUTS: int = 8
EXPECTED_HELD_OUT_LAYOUTS: int = 4
EXPECTED_TOTAL_LAYOUTS: int = 12

#: Verified Stage A hashes (contract §3.1) -- asserted at load, never trusted from filenames.
LAYOUT_MANIFEST_SHA256: str = \
    "51cddac6d6a3f733776856d5b301350530b7782f5307560cd73aa8d699f17067"
PRIMARY_MORPHOLOGY_MANIFEST_SHA256: str = \
    "2746ea7a6f309124a12275f6633e74170973dc4854e6cd53335b09576278a366"
DUPLICATED_MORPHOLOGY_MANIFEST_SHA256: str = \
    "33dae11d3a40de5f2ce07ec61c6f3a12705dd37de5997ecad219f4345b4ccd47"

#: Deterministic execution: pinned so the §9.12 reproducibility check is meaningful.
TORCH_NUM_THREADS: int = 4
#: Float tolerance for the reproducibility check (bitwise equality is the expectation).
REPRODUCIBILITY_TOLERANCE: float = 1.0e-12


def loss_definition() -> Dict[str, object]:
    """Serializable record of the frozen Stage B loss / metric family split."""
    return {
        "training_loss": (
            "equal-eye mean of the complete executable v0.1 composite: "
            "0.5 * [ (cos(L) + 0.10*MSE(L)) + (cos(R) + 0.10*MSE(R)) ]"
        ),
        "training_loss_source": "experiment/seed_world/predictor.py:predictor_loss",
        "mse_weight": LOSS_MSE_WEIGHT,
        "checkpoint_and_plateau_metric": (
            "equal-eye mean validation COSINE distance only (no MSE term)"
        ),
        "checkpoint_metric_source": (
            "experiment/seed_world/train_predictor.py:_val_cosine_error"
        ),
        "reported_error_family": "cosine distance (1 - cosine similarity)",
        "secondary_error_family": "per-eye and equal-eye mean latent MSE",
        "pss": "PSS = 1 - E_model / E_copy  (experiment/seed_world/predictor.py:pss)",
        "adi": "ADI = 1 - E_model / E_shuffle  (experiment/seed_world/predictor.py:adi)",
        "note": (
            "Training loss and reported/selection error intentionally differ, exactly as in "
            "executable v0.1: the composite drives gradients; cosine alone drives checkpoint "
            "selection, the plateau rule, and every reported error."
        ),
    }


def action_support_provenance() -> Dict[str, object]:
    """Serializable record of the frozen action support the normalization uses."""
    return {
        "turn_support_rad": TURN_SUPPORT,
        "turn_support_deg": MAX_TURN_DEG,
        "forward_min": FORWARD_MIN,
        "forward_max": FORWARD_MAX,
        "forward_mid_neutral": 0.5 * (FORWARD_MIN + FORWARD_MAX),
        "source": (
            "v0_2 seed_world/policy.py (MAX_TURN_DEG / MIN_FORWARD / MAX_FORWARD), which is "
            "the policy that generated discovery_small_v1 and is identical to v0.1 "
            "instinct.py -- so the inherited v0.1 normalization applies unchanged."
        ),
    }


def inherited_settings() -> Dict[str, object]:
    """Every inherited executable v0.1 value, with its source symbol (contract §6.1, §10)."""
    return {
        "architecture": {
            "model": "ResidualActionForwardModel (v0.1), latent width adapted 384 -> 768",
            "source": "experiment/seed_world/predictor.py:ResidualActionForwardModel",
            "action_encoder": "Linear(2,32) GELU Linear(32,32) GELU",
            "trunk": (
                "Linear(768+32,512) GELU LayerNorm Linear(512,512) GELU LayerNorm "
                "Linear(512,768)"
            ),
            "activation": "GELU",
            "normalization": "LayerNorm (2x, inside trunk)",
            "dropout": "none (v0.1 defines no dropout)",
            "residual_output_convention": "z_hat_next = z_t + delta",
            "action_preprocessing": (
                "normalize_action: turn/TURN_SUPPORT; forward linearly mapped "
                "[FORWARD_MIN, FORWARD_MAX] -> [-1, 1]"
            ),
            "action_encoder_hidden": ACTION_ENCODER_HIDDEN,
            "trunk_hidden": TRUNK_HIDDEN,
            "init": (
                "torch.manual_seed(seed) then default PyTorch Linear/LayerNorm init "
                "(v0.1 build_model)"
            ),
        },
        "optimization": {
            "optimizer": OPTIMIZER,
            "learning_rate": LEARNING_RATE,
            "weight_decay": WEIGHT_DECAY,
            "schedule": "none (constant learning rate; v0.1 defines no scheduler)",
            "batch_size": BATCH_SIZE,
            "batch_sampling": (
                "torch.randint(0, n, (batch_size,), generator=Generator().manual_seed(seed)) "
                "-- with replacement, exactly as v0.1 train_one_seed"
            ),
            "grad_clip_norm": GRAD_CLIP_NORM,
            "max_optimizer_steps": MAX_OPTIMIZER_STEPS,
            "validation_interval_steps": VALIDATION_INTERVAL_STEPS,
            "min_validation_evals": MIN_VALIDATION_EVALS,
            "plateau_window": PLATEAU_WINDOW,
            "plateau_rel_improvement": PLATEAU_REL_IMPROVEMENT,
            "checkpoint_rule": (
                "lowest equal-eye mean validation cosine error; ties -> earliest "
                "(v0.1 select_checkpoint)"
            ),
            "stopping_rule": (
                "v0.1 is_plateaued: after >= 20 validation evals, no eval in the last 10 "
                "improves >= 1% relative to the best validation error seen before it"
            ),
            "source": "experiment/seed_world/train_predictor.py, predictor_config.py",
        },
        "loss": loss_definition(),
        "action_support": action_support_provenance(),
    }


__all__ = [
    "LATENT_DIM_PER_EYE", "BINOCULAR_LATENT_DIM", "ACTION_DIM",
    "ACTION_ENCODER_HIDDEN", "TRUNK_HIDDEN",
    "MAX_TURN_DEG", "TURN_SUPPORT", "FORWARD_MIN", "FORWARD_MAX",
    "LOSS_MSE_WEIGHT", "LEARNING_RATE", "WEIGHT_DECAY", "BATCH_SIZE", "GRAD_CLIP_NORM",
    "MAX_OPTIMIZER_STEPS", "VALIDATION_INTERVAL_STEPS", "MIN_VALIDATION_EVALS",
    "PLATEAU_WINDOW", "PLATEAU_REL_IMPROVEMENT", "OPTIMIZER",
    "EXPERIMENT_ID", "STAGE_B_SEEDS", "SPLIT_ALGORITHM", "SPLIT_N_TRAIN",
    "SPLIT_N_VALIDATION", "ACTION_SHUFFLE_ALGORITHM", "CONDITIONS",
    "EXPECTED_TRANSITIONS_PER_ARM", "EXPECTED_DISCOVERY_LAYOUTS",
    "EXPECTED_HELD_OUT_LAYOUTS", "EXPECTED_TOTAL_LAYOUTS",
    "LAYOUT_MANIFEST_SHA256", "PRIMARY_MORPHOLOGY_MANIFEST_SHA256",
    "DUPLICATED_MORPHOLOGY_MANIFEST_SHA256",
    "TORCH_NUM_THREADS", "REPRODUCIBILITY_TOLERANCE",
    "loss_definition", "action_support_provenance", "inherited_settings",
]
