"""Stage B — the one minimal binocular predictor, its loss, and its metric library.

ONE fixed model (:class:`BinocularResidualActionForwardModel`): the frozen v0.1
``ResidualActionForwardModel`` carried forward mechanically, adapted ONLY in latent width
(384 -> 768) so it consumes and predicts the ordered pair ``[z_L; z_R]`` (contract §6.2).
Everything else -- action encoder, trunk topology, activation, normalization, residual
output convention, initialization -- is inherited unchanged.

The **fusion mechanism is the first learned affine layer over the ordered concatenation**
and nothing else (contract §6.2/§6.3). No disparity, interocular distance, pose, layout id,
left-minus-right channel, attention, or recurrence is computed anywhere. By construction the
model receives only ``(z_L_t, z_R_t, action_t)``.

This module also holds the pure metric library -- per-eye/equal-eye cosine and MSE,
copy-last, PSS, ADI, the deterministic action shuffle, plateau, and checkpoint selection --
ported from executable v0.1 so Stage B numbers are defined identically (see
``stage_b_config.loss_definition``).
"""

from __future__ import annotations

import hashlib
import math
from typing import Dict, Sequence, Tuple

import numpy as np
import torch
import torch.nn as nn

from seed_world import stage_b_config as cfg

_EPS = 1.0e-12


# ---------------------------------------------------------------------------
# Action normalization (frozen support -> [-1, 1]); neutral = (0, 0).
# ---------------------------------------------------------------------------

def normalize_action(actions: torch.Tensor) -> torch.Tensor:
    """Normalize ``(turn_rad, forward)`` to [-1, 1] using the frozen action support.

    Ported verbatim from v0.1 ``predictor.normalize_action``: ``turn_rad / TURN_SUPPORT``
    (±support -> ±1) and a linear map of ``[FORWARD_MIN, FORWARD_MAX]`` to ``[-1, 1]``. The
    v0.2 policy declares the identical support, so no re-derivation is needed.
    """
    a = actions.to(torch.float32)
    turn = a[..., 0] / cfg.TURN_SUPPORT
    fwd = 2.0 * (a[..., 1] - cfg.FORWARD_MIN) / (cfg.FORWARD_MAX - cfg.FORWARD_MIN) - 1.0
    return torch.stack([turn, fwd], dim=-1)


# ---------------------------------------------------------------------------
# The one fixed model.
# ---------------------------------------------------------------------------

class BinocularResidualActionForwardModel(nn.Module):
    """ordered ``[z_L; z_R]`` + continuous action -> predicted next pair (residual).

    action encoder: Linear(2,32) GELU Linear(32,32) GELU
    trunk: concat(z_LR_t, enc_a) -> Linear(768+32,512) GELU LayerNorm Linear(512,512) GELU
           LayerNorm Linear(512,768)
    output: predicted_z_LR_next = z_LR_t + delta

    Identical to v0.1 ``ResidualActionForwardModel`` except ``latent_dim`` 384 -> 768. The
    input order ``[left; right]`` is structural and never inferred.
    """

    def __init__(self, latent_dim: int = cfg.BINOCULAR_LATENT_DIM):
        super().__init__()
        self.latent_dim = int(latent_dim)
        h = cfg.ACTION_ENCODER_HIDDEN
        t = cfg.TRUNK_HIDDEN
        self.action_encoder = nn.Sequential(
            nn.Linear(cfg.ACTION_DIM, h), nn.GELU(),
            nn.Linear(h, h), nn.GELU(),
        )
        self.trunk = nn.Sequential(
            nn.Linear(self.latent_dim + h, t), nn.GELU(), nn.LayerNorm(t),
            nn.Linear(t, t), nn.GELU(), nn.LayerNorm(t),
            nn.Linear(t, self.latent_dim),
        )

    def forward(self, z_lr_t: torch.Tensor, action: torch.Tensor) -> torch.Tensor:
        enc_a = self.action_encoder(normalize_action(action))
        delta = self.trunk(torch.cat([z_lr_t, enc_a], dim=-1))
        return z_lr_t + delta


def build_model(seed: int, latent_dim: int = cfg.BINOCULAR_LATENT_DIM
                ) -> BinocularResidualActionForwardModel:
    """Construct the model with deterministic, seed-controlled initialization.

    Ported from v0.1 ``build_model``. Because the two arms share the architecture and the
    seed, the same-seed primary and duplicated models start from bit-identical weights
    (contract §6.4) -- asserted in the Stage B tests.
    """
    torch.manual_seed(int(seed))
    return BinocularResidualActionForwardModel(latent_dim=latent_dim)


def parameter_count(model: nn.Module) -> int:
    """Total number of parameters (capacity-match check, contract §9.9)."""
    return int(sum(p.numel() for p in model.parameters()))


def state_dict_sha256(state: Dict[str, torch.Tensor]) -> str:
    """Deterministic checksum of a checkpoint (v0.1 ``_checkpoint_sha256`` idiom)."""
    h = hashlib.sha256()
    for k in sorted(state):
        h.update(k.encode("utf-8"))
        h.update(state[k].detach().cpu().numpy().tobytes())
    return h.hexdigest()


# ---------------------------------------------------------------------------
# Eye splitting.
# ---------------------------------------------------------------------------

def split_eyes(z_lr):
    """Split an ordered ``[left; right]`` array/tensor into ``(left, right)`` halves."""
    d = cfg.LATENT_DIM_PER_EYE
    return z_lr[..., :d], z_lr[..., d:]


# ---------------------------------------------------------------------------
# Torch-side distances + the training loss.
# ---------------------------------------------------------------------------

def cosine_distance(pred: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
    """Per-row cosine distance ``1 - cos(pred, target)`` (v0.1 ``cosine_distance``)."""
    return 1.0 - torch.nn.functional.cosine_similarity(pred, target, dim=-1, eps=_EPS)


def latent_mse(pred: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
    """Per-row mean squared error (v0.1 ``latent_mse``)."""
    return ((pred - target) ** 2).mean(dim=-1)


def _eye_loss(pred_e: torch.Tensor, target_e: torch.Tensor) -> torch.Tensor:
    """The COMPLETE executable v0.1 composite for one eye: cosine + 0.10 * MSE."""
    return (cosine_distance(pred_e, target_e).mean()
            + cfg.LOSS_MSE_WEIGHT * latent_mse(pred_e, target_e).mean())


def binocular_loss(pred_lr: torch.Tensor, target_lr: torch.Tensor) -> torch.Tensor:
    """Stage B training loss: equal-eye mean of the complete v0.1 composite (§7.3).

    Left and right contribute equal weight regardless of morphology; the duplicated arm
    keeps both terms and is never collapsed to one eye.
    """
    pl, pr = split_eyes(pred_lr)
    tl, tr = split_eyes(target_lr)
    return 0.5 * (_eye_loss(pl, tl) + _eye_loss(pr, tr))


def binocular_cosine_error(pred_lr: torch.Tensor, target_lr: torch.Tensor) -> torch.Tensor:
    """Equal-eye mean COSINE distance -- the checkpoint/plateau metric (§7.4).

    Deliberately excludes the MSE term, preserving the executable v0.1 distinction between
    the training loss and the selection/reporting metric.
    """
    pl, pr = split_eyes(pred_lr)
    tl, tr = split_eyes(target_lr)
    return 0.5 * (cosine_distance(pl, tl).mean() + cosine_distance(pr, tr).mean())


# ---------------------------------------------------------------------------
# NumPy-side evaluation metrics (operate on cached latents).
# ---------------------------------------------------------------------------

def _cos_dist_np(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Per-row cosine distance in float64 (v0.1 ``_cos_dist_np``, verbatim)."""
    a = np.asarray(a, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    na = np.linalg.norm(a, axis=-1)
    nb = np.linalg.norm(b, axis=-1)
    denom = np.where((na * nb) > _EPS, na * nb, np.nan)
    cos = np.sum(a * b, axis=-1) / denom
    return 1.0 - cos


def _mse_np(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    a = np.asarray(a, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    return ((a - b) ** 2).mean(axis=-1)


def per_eye_cosine(pred_lr: np.ndarray, target_lr: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    pl, pr = split_eyes(np.asarray(pred_lr))
    tl, tr = split_eyes(np.asarray(target_lr))
    return _cos_dist_np(pl, tl), _cos_dist_np(pr, tr)


def per_eye_mse(pred_lr: np.ndarray, target_lr: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    pl, pr = split_eyes(np.asarray(pred_lr))
    tl, tr = split_eyes(np.asarray(target_lr))
    return _mse_np(pl, tl), _mse_np(pr, tr)


def nanmean(x) -> float:
    x = np.asarray(x, dtype=np.float64)
    x = x[np.isfinite(x)]
    return float(x.mean()) if x.size else float("nan")


def pss(e_model: float, e_copy: float) -> float:
    """``PSS = 1 - E_model / E_copy`` -- v0.1 ``predictor.pss``, verbatim.

    Returns NaN for a numerically degenerate denominator; the caller marks PSS undefined for
    that unit rather than stabilizing the ratio post hoc (contract §8.2).
    """
    if not (math.isfinite(e_copy) and e_copy > 0.0):
        return float("nan")
    return 1.0 - e_model / e_copy


def adi(e_model: float, e_shuffle: float) -> float:
    """``ADI = 1 - E_model / E_shuffle`` -- v0.1 ``predictor.adi``, verbatim.

    This is the **executed** v0.1 definition (normalized by ``E_shuffle``). It is preserved
    unchanged; no new ADI variant is introduced. See the contract's 2026-07-27 amendment.
    """
    if not (math.isfinite(e_shuffle) and e_shuffle > 0.0):
        return float("nan")
    return 1.0 - e_model / e_shuffle


# ---------------------------------------------------------------------------
# Deterministic action shuffle (contract §8.3).
# ---------------------------------------------------------------------------

def action_shuffle_digest(condition: str, seed: int, layout_id: str) -> str:
    """``SHA256("stage_b_action_shuffle_v1|" + condition + "|" + seed + "|" + layout_id)``."""
    key = f"{cfg.ACTION_SHUFFLE_ALGORITHM}|{condition}|{seed}|{layout_id}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def action_shuffle_permutation(condition: str, seed: int, layout_id: str, n: int
                               ) -> Tuple[np.ndarray, Dict[str, object]]:
    """Deterministic non-identity permutation of ``n`` action rows (contract §8.3).

    The first 16 hexadecimal characters of the digest are read as an unsigned 64-bit integer
    and used to initialize NumPy ``PCG64``. If the drawn permutation is accidentally the
    identity it is rotated left by one row and that deterministic correction is recorded.
    """
    digest = action_shuffle_digest(condition, seed, layout_id)
    state = int(digest[:16], 16)
    rng = np.random.Generator(np.random.PCG64(state))
    perm = rng.permutation(n)
    rotated = False
    if n > 1 and np.array_equal(perm, np.arange(n)):
        perm = np.roll(perm, -1)
        rotated = True
    record = {
        "algorithm": cfg.ACTION_SHUFFLE_ALGORITHM,
        "digest": digest,
        "pcg64_state_uint64": state,
        "identity_rotation_applied": rotated,
        "n": int(n),
        "permutation_sha256": hashlib.sha256(
            np.asarray(perm, dtype=np.int64).tobytes()).hexdigest(),
    }
    return perm, record


# ---------------------------------------------------------------------------
# Plateau + checkpoint selection (validation only) -- ported verbatim from v0.1.
# ---------------------------------------------------------------------------

def is_plateaued(val_errors: Sequence[float]) -> bool:
    """True once the v0.1 plateau criterion holds (``predictor.is_plateaued``, verbatim).

    After at least ``MIN_VALIDATION_EVALS`` validation evaluations, plateau = the relative
    improvement of each of the last ``PLATEAU_WINDOW`` consecutive evaluations is below
    ``PLATEAU_REL_IMPROVEMENT``, measured against the **best validation error observed
    before that evaluation**.
    """
    v = list(val_errors)
    if len(v) < cfg.MIN_VALIDATION_EVALS or len(v) < cfg.PLATEAU_WINDOW + 1:
        return False
    start = len(v) - cfg.PLATEAU_WINDOW
    for i in range(start, len(v)):
        best_prior = min(v[:i])
        rel = (best_prior - v[i]) / best_prior if best_prior > 0 else 0.0
        rel = max(rel, 0.0)
        if rel >= cfg.PLATEAU_REL_IMPROVEMENT:
            return False
    return True


def select_checkpoint(val_history: Sequence[Tuple[int, float]]) -> int:
    """Index of the checkpoint with the LOWEST validation error; ties -> earliest.

    Ported verbatim from v0.1 ``predictor.select_checkpoint``. Training metrics never enter.
    """
    best_i, best_err = 0, float("inf")
    for i, (_step, err) in enumerate(val_history):
        if err < best_err - 1e-15:
            best_err, best_i = err, i
    return best_i


__all__ = [
    "normalize_action", "BinocularResidualActionForwardModel", "build_model",
    "parameter_count", "state_dict_sha256", "split_eyes",
    "cosine_distance", "latent_mse", "binocular_loss", "binocular_cosine_error",
    "per_eye_cosine", "per_eye_mse", "nanmean", "pss", "adi",
    "action_shuffle_digest", "action_shuffle_permutation",
    "is_plateaued", "select_checkpoint",
]
