"""Frozen configuration for the Seed Model v0.1 action-conditioned predictor.

Single source of truth for every fixed numeric value the predictor pipeline consumes. These
MIRROR the frozen `PREREGISTRATION.md` (§6-§11): the architecture, the training config, the
loss, the gates, and the H1 decision thresholds. The verdict and training code read from here
so no constant is duplicated in a hidden place.

Nothing in this module is tuned from any predictor result. It is imported, never edited to
chase an outcome.
"""

from __future__ import annotations

import math

from seed_world.confirmatory import (
    ACTION_BINS,
    FORWARD_MAX_SUPPORT,
    FORWARD_MIN_SUPPORT,
    TURN_SUPPORT_RAD,
)

# --- perceptual substrate (frozen; READ, never changed) --------------------
LATENT_DIM: int = 384              # DINOv2-small CLS embedding dim (PREREG §6)
ACTION_DIM: int = 2               # (turn_rad, forward)
FOV_DEG: float = 100.0
N_RAYS: int = 64

# --- model architecture (one fixed model; PREREG §3 / task §3) -------------
ACTION_ENCODER_HIDDEN: int = 32
TRUNK_HIDDEN: int = 512

# --- action support (frozen; from instinct.py via confirmatory) ------------
TURN_SUPPORT: float = TURN_SUPPORT_RAD          # +/- this (radians)
FORWARD_MIN: float = FORWARD_MIN_SUPPORT        # 0.2
FORWARD_MAX: float = FORWARD_MAX_SUPPORT        # 0.6
FORWARD_MID: float = 0.5 * (FORWARD_MIN + FORWARD_MAX)   # 0.4 -> neutral forward

# --- loss (PREREG §8.1 / task §4) ------------------------------------------
LOSS_MSE_WEIGHT: float = 0.10     # loss = cosine + 0.10 * MSE

# --- optimizer / training budget (task §4; PREREG §9.9) --------------------
LEARNING_RATE: float = 1.0e-3
WEIGHT_DECAY: float = 1.0e-4
BATCH_SIZE: int = 256
GRAD_CLIP_NORM: float = 1.0
MAX_OPTIMIZER_STEPS: int = 100_000
VALIDATION_INTERVAL_STEPS: int = 1_000
MIN_VALIDATION_EVALS: int = 20
PLATEAU_WINDOW: int = 10
PLATEAU_REL_IMPROVEMENT: float = 0.01           # < 1% rel. improvement => plateau

TRAINING_SEEDS = (0, 1, 2, 3, 4)                # five independent seeds (PREREG §9.1)

# --- E_copy dynamic-range floor (PREREG §9.5) ------------------------------
ECOPY_FLOOR_ABS: float = 1.0e-4
ECOPY_FLOOR_FRAC: float = 0.10                  # 0.10 * median_train_copy_error

# --- confirmatory gates + H1 decision thresholds (PREREG §9.6-§9.11) --------
PSS_GLOBAL_MIN: float = 0.10                    # global held-out PSS gate
ADI_MIN: float = 0.05                           # action-dependence gate
ACTION_SHUFFLE_MIN_RATIO: float = 1.05          # E_action_shuffle >= 1.05 * E_true_action
GENERALIZATION_MAX_DROP: float = 0.10           # PSS_test >= PSS_validation - 0.10
ADJACENT_PSS_MIN: float = 0.05                  # each adjacent regime PSS gap
SEED_CONSISTENCY_MIN: int = 4                   # ordering holds in >= 4 / 5 seeds
CI_LEVEL: float = 0.95
N_BOOTSTRAP: int = 10_000

# --- geometric regimes (frozen; border == border_occlusion) ----------------
# ordered easiest -> hardest (PREREG §3): PSS should fall along this order.
REGIME_ORDER = ("interior", "near_surface", "border")
REGIME_ALIAS = {"border": "border_occlusion"}   # H1 label for the hardest stratum

# --- action bins (frozen; from confirmatory) -------------------------------
ACTION_BIN_LABELS = tuple(ACTION_BINS)


def ecopy_floor(median_train_copy_error: float) -> float:
    """The frozen E_copy floor from the TRAIN median copy-last error (PREREG §9.5)."""
    return max(ECOPY_FLOOR_ABS, ECOPY_FLOOR_FRAC * float(median_train_copy_error))


def action_support_provenance() -> dict:
    """Serializable record of the frozen action support the normalization uses."""
    return {
        "turn_support_rad": TURN_SUPPORT,
        "turn_support_deg": math.degrees(TURN_SUPPORT),
        "forward_min": FORWARD_MIN,
        "forward_max": FORWARD_MAX,
        "forward_mid_neutral": FORWARD_MID,
        "source": "instinct.py (MAX_TURN_DEG / MIN_FORWARD / MAX_FORWARD), read unchanged",
    }
