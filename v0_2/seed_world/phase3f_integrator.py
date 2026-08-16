"""The integrated sensorimotor state, and the two controls that isolate what it buys.

    b_t = Integrator(z_left_t, z_right_t, hunger_t, b_t-1, action_t-1, error_t-1)

**One bounded recurrent integrator, no sweep.** One gated recurrent cell over the ordered
concatenation, one width, one initialization rule. The contract's resolution rule for this
decision is capacity arithmetic against the controls, not a search over architectures, and
the width was chosen by solving that arithmetic (below) rather than by trying alternatives.

Three conditions share this interface, so the ablations differ in exactly one thing each:

``TwoEyeIntegrator``
    the condition under test: both eyes, ordered, recurrent.
``SingleEyeIntegrator``
    one eye. Its hidden width is 354 rather than 256 **because** a 388-wide input needs a
    wider state to reach the same parameter count — 790,128 against 791,040, a difference of
    912 parameters (0.115%). What it cannot match is *encoded angular coverage*: one eye sees
    120 degrees of the 180-degree panorama, so this control carries a real coverage
    disadvantage which is reported with every reading of it rather than argued away.
``NonIntegratedBelief``
    the simplest ordered representation, exactly as the contract asks: the concatenation
    itself, no recurrence, no temporal persistence, **zero** integrator parameters. That is a
    genuine capacity difference and it is reported as one.

What no integrator receives: a hand-authored correspondence, a disparity channel, an
interocular distance, an angle, or a geometric label. It receives two latents in a fixed
order and may learn whatever relation it can (``V0_2_BINOCULAR_CONTRACT.md`` §8).

**Per-eye recoverability is measured, not assumed.** :func:`eye_recovery_probe` fits a linear
decoder from the belief back to each eye's latent separately. "Fusion silently discarded one
eye" is then a number, not a worry. The probe is a diagnostic and is never an agent input.
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

import numpy as np
import torch
import torch.nn as nn

from seed_world import phase3f_config as cfg
from seed_world.provenance import round_field


class IntegratorError(RuntimeError):
    """An integrator invariant broke. Always a defect, never a result."""


def pack_interoceptive(hunger: float, action_prev: Tuple[float, float],
                       error_prev: float) -> torch.Tensor:
    """The agent's own body state as a 4-vector: hunger, previous action, previous error.

    Every component is something the agent produced or carries. There is no fifth slot, and
    nothing here is derived from a quantity the agent could not itself have computed.
    """
    return torch.tensor([float(hunger), float(action_prev[0]), float(action_prev[1]),
                         float(error_prev)], dtype=torch.float32).reshape(1, -1)


class BeliefModule(nn.Module):
    """The interface every condition shares, so an ablation changes exactly one thing."""

    belief_dim: int = 0
    condition: str = ""
    recurrent: bool = False

    def initial(self, batch: int = 1) -> torch.Tensor:
        """The belief at an episode boundary: zeros, always, and only here."""
        return torch.zeros((int(batch), self.belief_dim), dtype=torch.float32)

    def step(self, z_lr: torch.Tensor, intero: torch.Tensor,
             b_prev: torch.Tensor) -> torch.Tensor:
        raise NotImplementedError

    def parameter_count(self) -> int:
        return int(sum(p.numel() for p in self.parameters()))


class TwoEyeIntegrator(BeliefModule):
    """Both eyes, ordered, recurrent — the condition under test."""

    condition = cfg.CONDITION_HUNGER_TWO_EYE
    recurrent = True

    def __init__(self, hidden: int = cfg.INTEGRATOR_HIDDEN):
        super().__init__()
        self.belief_dim = int(hidden)
        self.cell = nn.GRUCell(cfg.INTEGRATOR_INPUT_DIM, int(hidden))

    def step(self, z_lr: torch.Tensor, intero: torch.Tensor,
             b_prev: torch.Tensor) -> torch.Tensor:
        if z_lr.shape[-1] != cfg.BINOCULAR_LATENT_DIM:
            raise IntegratorError(
                f"expected an ordered [z_L; z_R] pair of width "
                f"{cfg.BINOCULAR_LATENT_DIM}, got {z_lr.shape[-1]}")
        return self.cell(torch.cat([z_lr, intero], dim=-1), b_prev)


class SingleEyeIntegrator(BeliefModule):
    """One eye only — the ablation. Capacity-matched; coverage deliberately is not."""

    condition = cfg.CONDITION_SINGLE_EYE
    recurrent = True

    def __init__(self, hidden: int = cfg.SINGLE_EYE_HIDDEN, eye: str = "left"):
        super().__init__()
        if eye not in ("left", "right"):
            raise IntegratorError("eye must be 'left' or 'right'")
        self.eye = eye
        self.belief_dim = int(hidden)
        self.cell = nn.GRUCell(cfg.SINGLE_EYE_INPUT_DIM, int(hidden))

    def step(self, z_lr: torch.Tensor, intero: torch.Tensor,
             b_prev: torch.Tensor) -> torch.Tensor:
        d = cfg.LATENT_DIM_PER_EYE
        z = z_lr[..., :d] if self.eye == "left" else z_lr[..., d:]
        return self.cell(torch.cat([z, intero], dim=-1), b_prev)


class NonIntegratedBelief(BeliefModule):
    """The simplest ordered representation: the concatenation itself.

    No recurrence, no temporal persistence, no learned integration, zero parameters. ``b_prev``
    is accepted and ignored — deliberately, so the call site is identical across conditions
    and the ablation cannot accidentally differ in a second way.
    """

    condition = cfg.CONDITION_NON_INTEGRATED
    recurrent = False

    def __init__(self):
        super().__init__()
        self.belief_dim = cfg.NON_INTEGRATED_BELIEF_DIM

    def step(self, z_lr: torch.Tensor, intero: torch.Tensor,
             b_prev: torch.Tensor) -> torch.Tensor:
        return torch.cat([z_lr, intero], dim=-1)


def build_integrator(condition: str) -> BeliefModule:
    """The one integrator of a condition. No architecture is selected at a call site."""
    if condition == cfg.CONDITION_HUNGER_TWO_EYE:
        return TwoEyeIntegrator()
    if condition == cfg.CONDITION_SINGLE_EYE:
        return SingleEyeIntegrator()
    if condition == cfg.CONDITION_NON_INTEGRATED:
        return NonIntegratedBelief()
    raise IntegratorError(
        f"{condition!r} has no integrator; the random-walk baseline learns nothing")


# ---------------------------------------------------------------------------
# Capacity arithmetic (contract §14, §19 #9).
# ---------------------------------------------------------------------------

def capacity_report() -> Dict[str, Any]:
    """Parameter counts across the three learned conditions, and what remains unmatched.

    Reported rather than argued: two-eye superiority may not be attributed to integration
    when parameter count or encoded coverage explains it, so both numbers travel with every
    comparison.
    """
    rows = {}
    for condition in cfg.LEARNED_CONDITIONS:
        module = build_integrator(condition)
        rows[condition] = {
            "belief_dim": module.belief_dim,
            "recurrent": module.recurrent,
            "integrator_parameters": module.parameter_count(),
        }
    two = rows[cfg.CONDITION_HUNGER_TWO_EYE]["integrator_parameters"]
    one = rows[cfg.CONDITION_SINGLE_EYE]["integrator_parameters"]
    return {
        "conditions": rows,
        "single_eye_capacity_match": {
            "two_eye_parameters": two,
            "single_eye_parameters": one,
            "absolute_difference": abs(two - one),
            "relative_difference": round_field(abs(two - one) / max(1, two)),
            "matched": bool(abs(two - one) / max(1, two) < 0.005),
            "how": ("the single-eye hidden width is widened from 256 to 354 because a "
                    "388-wide input needs a wider state to reach the same parameter count"),
        },
        "unmatched_differences": [
            {"condition": cfg.CONDITION_SINGLE_EYE,
             "quantity": "encoded angular coverage",
             "two_eye": "180 degrees of panorama, 77 rays x 2 eyes",
             "this_condition": "120 degrees, 77 rays x 1 eye",
             "reported_with_every_reading": True},
            {"condition": cfg.CONDITION_NON_INTEGRATED,
             "quantity": "integrator parameters and temporal persistence",
             "two_eye": two, "this_condition": 0,
             "note": ("the contract asks for the simplest ordered representation, so this "
                      "capacity difference is intended and is reported, not hidden")},
        ],
    }


# ---------------------------------------------------------------------------
# Per-eye recoverability.
# ---------------------------------------------------------------------------

def eye_recovery_probe(beliefs: np.ndarray, z_left: np.ndarray, z_right: np.ndarray, *,
                       ridge: float = 1.0) -> Dict[str, Any]:
    """Linear decodability of each eye's latent from the belief, reported per eye.

    A closed-form ridge fit, evaluated on the same sample it was fitted on: this is a
    *capacity* probe — "is the information still present in the belief at all" — not a
    generalization claim, and it is labelled as such. If one eye's R^2 collapses while the
    other's does not, fusion has discarded an eye and the two-eye claim is void.

    The probe reads beliefs and latents. It never writes one, and nothing it computes is ever
    handed back to a learned module.
    """
    B = np.asarray(beliefs, dtype=np.float64)
    if B.ndim != 2 or B.shape[0] < 2:
        return {"defined": False, "reason": "fewer than two belief samples"}
    X = np.concatenate([B, np.ones((B.shape[0], 1))], axis=1)
    gram = X.T @ X + float(ridge) * np.eye(X.shape[1])

    def _r2(target: np.ndarray) -> float:
        Y = np.asarray(target, dtype=np.float64)
        W = np.linalg.solve(gram, X.T @ Y)
        resid = Y - X @ W
        ss_res = float((resid ** 2).sum())
        ss_tot = float(((Y - Y.mean(axis=0)) ** 2).sum())
        return float(1.0 - ss_res / ss_tot) if ss_tot > 0 else float("nan")

    r2_l = _r2(z_left)
    r2_r = _r2(z_right)
    both = [v for v in (r2_l, r2_r) if np.isfinite(v)]
    return {
        "defined": True,
        "n_samples": int(B.shape[0]),
        "belief_dim": int(B.shape[1]),
        "left_r2": round_field(r2_l),
        "right_r2": round_field(r2_r),
        "min_eye_r2": round_field(min(both)) if both else None,
        "asymmetry": round_field(abs(r2_l - r2_r)) if len(both) == 2 else None,
        "both_eyes_recoverable": bool(len(both) == 2 and min(both) > 0.0),
        "probe_kind": ("ridge fit evaluated in-sample; a capacity probe, not a "
                       "generalization claim"),
        "is_an_agent_input": False,
    }


def build_integrator_manifest() -> Dict[str, Any]:
    """The hashed declaration of the one integrator and the two controls."""
    from seed_world.provenance import sha256_of
    content = {
        "schema": "phase3f_integrator_manifest",
        "schema_version": cfg.SCHEMA_MANIFEST,
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "interface": ("b_t = Integrator(z_left_t, z_right_t, hunger_t, b_t-1, action_t-1, "
                      "error_t-1)"),
        "kind": cfg.INTEGRATOR_KIND,
        "sweep": False,
        "ordered_eye_identity": ["left", "right"],
        "order_is_structural_never_inferred": True,
        "receives": ["two latents in a fixed order", "the agent's own hunger",
                     "the agent's own previous action", "the agent's own previous error",
                     "its own previous state"],
        "never_receives": ["a hand-authored correspondence", "a disparity channel",
                           "an interocular distance", "an angle", "a geometric label",
                           "any god's-eye field"],
        "reset_rule": cfg.BELIEF_RESET_RULE,
        "capacity": capacity_report(),
        "per_eye_recoverability": "measured by a linear decoding probe, never assumed",
    }
    return {"content": content, "manifest_sha256": sha256_of(content)}


__all__ = [
    "IntegratorError", "pack_interoceptive", "BeliefModule", "TwoEyeIntegrator",
    "SingleEyeIntegrator", "NonIntegratedBelief", "build_integrator", "capacity_report",
    "eye_recovery_probe", "build_integrator_manifest",
]
