"""The final Seed Model v0.1 action-conditioned predictor + its metrics and verdict.

ONE fixed model (`ResidualActionForwardModel`): predicts the next frozen latent from the
current latent plus the continuous action, as a residual. No architecture alternatives, no
attention/recurrence/memory, and — by construction — the model receives ONLY `z_t` and the
two normalized action scalars. Layout ID, pose, geometric regime, action-bin label, object
identity, `near_object` status, and any future-observation signal never enter the model.

This module also holds the pure metric/verdict library (copy-last, PSS, ADI, action shuffle,
per-regime/per-bin/action-balanced aggregation, plateau + checkpoint selection, and the
mechanical H1 verdict). Every threshold is read from `predictor_config` (which mirrors the
frozen PREREGISTRATION) — none is duplicated here.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
import torch
import torch.nn as nn

from seed_world import predictor_config as cfg

# ---------------------------------------------------------------------------
# Action normalization (frozen support -> [-1, 1]); neutral = (0, 0).
# ---------------------------------------------------------------------------

def normalize_action(actions: torch.Tensor) -> torch.Tensor:
    """Normalize ``(turn_rad, forward)`` to [-1, 1] using the frozen action support.

    ``turn_rad`` -> ``turn_rad / TURN_SUPPORT`` (±support -> ±1); ``forward`` -> linear map of
    ``[FORWARD_MIN, FORWARD_MAX]`` to ``[-1, 1]`` (mid 0.4 -> 0). Accepts ``(..., 2)``.
    """
    a = actions.to(torch.float32)
    turn = a[..., 0] / cfg.TURN_SUPPORT
    fwd = 2.0 * (a[..., 1] - cfg.FORWARD_MIN) / (cfg.FORWARD_MAX - cfg.FORWARD_MIN) - 1.0
    return torch.stack([turn, fwd], dim=-1)


def neutral_normalized_action(n: int) -> torch.Tensor:
    """The neutral normalized action (0, 0) repeated ``n`` times -- the no-action ablation."""
    return torch.zeros((n, cfg.ACTION_DIM), dtype=torch.float32)


# ---------------------------------------------------------------------------
# The one fixed model.
# ---------------------------------------------------------------------------

class ResidualActionForwardModel(nn.Module):
    """current latent + continuous action -> predicted next latent (residual).

    action encoder: Linear(2,32) GELU Linear(32,32) GELU
    trunk: concat(z_t, enc_a) -> Linear(D+32,512) GELU LayerNorm Linear(512,512) GELU
           LayerNorm Linear(512,D)
    output: predicted_z_next = z_t + delta_z
    """

    def __init__(self, latent_dim: int = cfg.LATENT_DIM):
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

    def forward(self, z_t: torch.Tensor, action: torch.Tensor) -> torch.Tensor:
        enc_a = self.action_encoder(normalize_action(action))
        delta_z = self.trunk(torch.cat([z_t, enc_a], dim=-1))
        return z_t + delta_z


def build_model(seed: int, latent_dim: int = cfg.LATENT_DIM) -> ResidualActionForwardModel:
    """Construct the model with deterministic, seed-controlled initialization."""
    torch.manual_seed(int(seed))
    return ResidualActionForwardModel(latent_dim=latent_dim)


# ---------------------------------------------------------------------------
# Latent distances + loss.
# ---------------------------------------------------------------------------

_EPS = 1.0e-12


def cosine_distance(pred: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
    """Per-row cosine distance 1 - cos(pred, target)."""
    return 1.0 - torch.nn.functional.cosine_similarity(pred, target, dim=-1, eps=_EPS)


def latent_mse(pred: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
    """Per-row mean squared error."""
    return ((pred - target) ** 2).mean(dim=-1)


def predictor_loss(pred: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
    """Training loss = mean cosine distance + 0.10 * mean latent MSE (PREREG §8.1)."""
    return cosine_distance(pred, target).mean() + cfg.LOSS_MSE_WEIGHT * latent_mse(pred, target).mean()


# ---------------------------------------------------------------------------
# Evaluation metrics (numpy-facing; operate on cached latents).
# ---------------------------------------------------------------------------

def _cos_dist_np(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    a = np.asarray(a, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    na = np.linalg.norm(a, axis=-1)
    nb = np.linalg.norm(b, axis=-1)
    denom = np.where((na * nb) > _EPS, na * nb, np.nan)
    cos = np.sum(a * b, axis=-1) / denom
    return 1.0 - cos


def copy_last_error(z_t: np.ndarray, z_next: np.ndarray) -> np.ndarray:
    """Per-example E_copy: cosine distance between current and actual next latent."""
    return _cos_dist_np(z_t, z_next)


def model_error(pred: np.ndarray, z_next: np.ndarray) -> np.ndarray:
    """Per-example E_model: cosine distance between predicted and actual next latent."""
    return _cos_dist_np(pred, z_next)


def pss(e_model: float, e_copy: float) -> float:
    """PSS = 1 - E_model / E_copy (PREREG §8.3)."""
    if not (math.isfinite(e_copy) and e_copy > 0.0):
        return float("nan")
    return 1.0 - e_model / e_copy


def adi(e_true_action: float, e_action_shuffle: float) -> float:
    """ADI = 1 - E_true_action / E_action_shuffle (PREREG §8.4)."""
    if not (math.isfinite(e_action_shuffle) and e_action_shuffle > 0.0):
        return float("nan")
    return 1.0 - e_true_action / e_action_shuffle


def shuffle_actions(actions: np.ndarray, seed: int) -> np.ndarray:
    """Deterministic permutation of action rows (observations/targets preserved)."""
    rng = np.random.default_rng(int(seed))
    perm = rng.permutation(len(actions))
    return np.asarray(actions)[perm]


# ---------------------------------------------------------------------------
# Stratified aggregation: per regime / per bin / action-balanced.
# ---------------------------------------------------------------------------

def _mean(x) -> float:
    x = np.asarray(x, dtype=np.float64)
    x = x[np.isfinite(x)]
    return float(x.mean()) if x.size else float("nan")


def cell_metrics(e_model: np.ndarray, e_copy: np.ndarray, regimes: Sequence[str],
                 bins: Sequence[str]) -> Dict:
    """PSS per (regime, action-bin) cell plus the action-balanced regime estimate.

    Returns a dict with per-cell E_model/E_copy/PSS/n, the **action-balanced** per-regime PSS
    (equal-weight macro-average across the six bins -- the registered H1 estimate), and the
    **natural-frequency** per-regime PSS (pooled; secondary, descriptive).
    """
    e_model = np.asarray(e_model, dtype=np.float64)
    e_copy = np.asarray(e_copy, dtype=np.float64)
    regimes = np.asarray(regimes)
    bins = np.asarray(bins)

    cells: Dict[str, Dict] = {}
    per_regime_bin_pss: Dict[str, List[float]] = {r: [] for r in cfg.REGIME_ORDER}
    for r in cfg.REGIME_ORDER:
        for b in cfg.ACTION_BIN_LABELS:
            mask = (regimes == r) & (bins == b)
            em = _mean(e_model[mask]); ec = _mean(e_copy[mask])
            p = pss(em, ec)
            cells[f"{r}:{b}"] = {"e_model": em, "e_copy": ec, "pss": p, "n": int(mask.sum())}
            per_regime_bin_pss[r].append(p)

    action_balanced = {r: _mean(per_regime_bin_pss[r]) for r in cfg.REGIME_ORDER}

    natural = {}
    for r in cfg.REGIME_ORDER:
        mask = regimes == r
        natural[r] = pss(_mean(e_model[mask]), _mean(e_copy[mask]))

    return {"cells": cells,
            "action_balanced_regime_pss": action_balanced,
            "natural_frequency_regime_pss": natural}


# ---------------------------------------------------------------------------
# Plateau + checkpoint selection (validation only).
# ---------------------------------------------------------------------------

def is_plateaued(val_errors: Sequence[float]) -> bool:
    """True once the plateau criterion holds (PREREG §9.9).

    After at least ``MIN_VALIDATION_EVALS`` validation evaluations, plateau = the relative
    improvement of each of the last ``PLATEAU_WINDOW`` consecutive evaluations is below
    ``PLATEAU_REL_IMPROVEMENT`` (1%). "Improvement" is measured against the **best validation
    error observed before that evaluation** (standard early-stopping semantics), not against
    the immediately previous evaluation; a value that fails to beat the prior best counts as
    no improvement (0). The best-so-far baseline is what §9.9 intends: the previous-eval
    baseline is pathologically sensitive to ordinary validation noise (a single noise-driven
    down-swing >= 1% between neighbors can keep a genuine plateau from ever being recognized).
    """
    v = list(val_errors)
    if len(v) < cfg.MIN_VALIDATION_EVALS or len(v) < cfg.PLATEAU_WINDOW + 1:
        return False
    start = len(v) - cfg.PLATEAU_WINDOW
    for i in range(start, len(v)):
        best_prior = min(v[:i])                 # best validation error seen before eval i
        rel = (best_prior - v[i]) / best_prior if best_prior > 0 else 0.0
        rel = max(rel, 0.0)
        if rel >= cfg.PLATEAU_REL_IMPROVEMENT:
            return False
    return True


def select_checkpoint(val_history: Sequence[Tuple[int, float]]) -> int:
    """Index of the checkpoint with the LOWEST validation cosine error (ties -> earliest)."""
    best_i, best_err = 0, float("inf")
    for i, (_step, err) in enumerate(val_history):
        if err < best_err - 1e-15:
            best_err, best_i = err, i
    return best_i


# ---------------------------------------------------------------------------
# Mechanical H1 verdict (consumes config thresholds only).
# ---------------------------------------------------------------------------

@dataclass
class RegimeContrast:
    name: str
    gap: float                 # PSS_higher - PSS_lower (registered direction if > 0)
    ci_lower: float            # hierarchical-bootstrap 95% CI lower bound of the gap


def _contrast_ok(c: RegimeContrast) -> bool:
    return (math.isfinite(c.gap) and c.gap >= cfg.ADJACENT_PSS_MIN
            and math.isfinite(c.ci_lower) and c.ci_lower > 0.0)


def h1_verdict(*, gates_all_pass: bool,
               interior_vs_near: RegimeContrast,
               near_vs_border: RegimeContrast,
               n_seeds_ordering_holds: int,
               n_seeds_total: int) -> Dict:
    """Emit the preregistered mechanical verdict (PREREG §11).

    * ``inconclusive`` if any admissibility gate fails.
    * ``h1_supported`` if BOTH adjacent contrasts meet min-effect + CI + direction AND the
      full ordering holds in >= SEED_CONSISTENCY_MIN of the seeds.
    * ``h1_partially_supported`` if EXACTLY ONE adjacent contrast qualifies.
    * ``h1_not_supported`` otherwise (neither qualifies / flat / reversed).
    """
    if not gates_all_pass:
        return {"verdict": "inconclusive",
                "reason": "an admissibility gate failed; H1 neither supported nor falsified"}

    a_ok = _contrast_ok(interior_vs_near)
    b_ok = _contrast_ok(near_vs_border)
    seed_ok = int(n_seeds_ordering_holds) >= cfg.SEED_CONSISTENCY_MIN

    if a_ok and b_ok and seed_ok:
        verdict = "h1_supported"
    elif a_ok ^ b_ok:
        verdict = "h1_partially_supported"
    else:
        verdict = "h1_not_supported"

    return {
        "verdict": verdict,
        "interior_vs_near_surface": {"gap": interior_vs_near.gap,
                                     "ci_lower": interior_vs_near.ci_lower, "qualifies": a_ok},
        "near_surface_vs_border": {"gap": near_vs_border.gap,
                                   "ci_lower": near_vs_border.ci_lower, "qualifies": b_ok},
        "n_seeds_ordering_holds": int(n_seeds_ordering_holds),
        "n_seeds_total": int(n_seeds_total),
        "seed_consistency_required": cfg.SEED_CONSISTENCY_MIN,
        "seed_consistency_met": seed_ok,
        "thresholds": {"adjacent_pss_min": cfg.ADJACENT_PSS_MIN,
                       "seed_consistency_min": cfg.SEED_CONSISTENCY_MIN},
    }


# ---------------------------------------------------------------------------
# Encoder-freeze verification.
# ---------------------------------------------------------------------------

def assert_encoder_frozen(encoder) -> Dict:
    """Verify the encoder exposes no trainable parameters and hash its parameters.

    The v0.1 encoders (StubEncoder / DINOv2 on Colab) are NOT torch modules that receive
    gradients in this pipeline: the predictor consumes cached latents, so the encoder is
    never in the optimizer's parameter set. This returns a provenance record and, if the
    encoder happens to expose torch parameters, asserts every one has requires_grad == False.
    """
    import hashlib
    record = {"class": type(encoder).__name__,
              "is_reference_geometry": bool(getattr(encoder, "is_reference_geometry", False))}
    params = getattr(encoder, "parameters", None)
    if callable(params):
        try:
            plist = list(encoder.parameters())
        except Exception:
            plist = []
        for p in plist:
            assert getattr(p, "requires_grad", False) is False, \
                "encoder parameter has requires_grad=True (gradients would leak)"
        if plist:
            h = hashlib.sha256()
            for p in plist:
                h.update(p.detach().cpu().numpy().tobytes())
            record["param_sha256"] = h.hexdigest()
    record["trainable_params"] = 0
    return record
