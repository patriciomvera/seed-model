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
``StatelessFusion``
    **capacity-matched instantaneous two-eye fusion.** Same 772-wide input, same 256-wide
    belief, same downstream predictor and value head — and no hidden state at all. It is what
    the recurrent condition would be if you deleted its memory and nothing else.

    *This replaced a zero-parameter control on 2026-08-17.* The original non-integrated arm
    passed the raw concatenation straight through, which meant the two-eye contrast bundled
    temporal persistence with roughly 791,000 parameters. An advantage over it would have
    been unattributable: capacity explains it just as well as memory does. The corrected
    control differs from the recurrent one in **one** variable, and the name says what it is
    rather than what it lacks — it does perform learned fusion; what it does not do is
    persist.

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


class StatelessFusion(BeliefModule):
    """Capacity-matched instantaneous two-eye fusion, with no memory.

    ``Linear(772, 768) -> GELU -> Linear(768, 256)``: 790,528 parameters against the GRU
    cell's 791,040, a difference of 512 (0.065%). GELU is the repository's established
    activation — the v0.1 predictor, the Stage B action encoder and trunk, the Phase 3-F
    forward model and the drive-value head all use it — so no activation is chosen here and
    none is compared.

    ``b_prev`` is accepted and **ignored**. That is the whole ablation, and it is structural:
    the parameter exists only so the call site is identical across conditions, and
    :meth:`step` never reads it. The output is therefore a pure function of the current
    transition's inputs, which :func:`assert_stateless` verifies by construction rather than
    by inspection.
    """

    condition = cfg.CONDITION_STATELESS_TWO_EYE
    recurrent = False

    def __init__(self, hidden: int = cfg.STATELESS_FUSION_HIDDEN,
                 belief_dim: int = cfg.STATELESS_BELIEF_DIM):
        super().__init__()
        self.belief_dim = int(belief_dim)
        self.fuse = nn.Sequential(
            nn.Linear(cfg.INTEGRATOR_INPUT_DIM, int(hidden)),
            nn.GELU(),
            nn.Linear(int(hidden), int(belief_dim)),
        )

    def step(self, z_lr: torch.Tensor, intero: torch.Tensor,
             b_prev: torch.Tensor) -> torch.Tensor:
        if z_lr.shape[-1] != cfg.BINOCULAR_LATENT_DIM:
            raise IntegratorError(
                f"expected an ordered [z_L; z_R] pair of width "
                f"{cfg.BINOCULAR_LATENT_DIM}, got {z_lr.shape[-1]}")
        # b_prev is deliberately unused: this control has no temporal persistence.
        return self.fuse(torch.cat([z_lr, intero], dim=-1))


#: A fixed offset from the predictor's stream, distinct from the value head's ``104729``, so
#: the three modules of one agent are born from three separate draws of the same registered
#: seed rather than from one shared stream.
INTEGRATOR_SEED_OFFSET: int = 224737

#: The seed used when no caller supplies one. A constant, deliberately: an unseeded
#: construction must still be *reproducible*, never a draw from whatever ambient state
#: happens to exist.
DEFAULT_INTEGRATOR_SEED: int = 0


def _construct(condition: str) -> BeliefModule:
    """The architecture of a condition. No architecture is selected at a call site."""
    if condition == cfg.CONDITION_HUNGER_TWO_EYE:
        return TwoEyeIntegrator()
    if condition == cfg.CONDITION_SINGLE_EYE:
        return SingleEyeIntegrator()
    if condition == cfg.CONDITION_STATELESS_TWO_EYE:
        return StatelessFusion()
    if condition in cfg.RETIRED_CONDITIONS:
        raise IntegratorError(
            f"{condition!r} was retired by the 2026-08-17 capacity amendment (it left "
            f"temporal integration confounded with ~791k parameters); it is superseded by "
            f"{cfg.RETIRED_CONDITIONS[condition]!r} and may not be rebuilt")
    raise IntegratorError(
        f"{condition!r} has no integrator; the random-walk baseline learns nothing")


def build_integrator(condition: str, *, seed: Optional[int] = None) -> BeliefModule:
    """The one integrator of a condition, born deterministically from ``seed``.

    **Why this is scoped rather than a bare ``manual_seed``.** The predictor and the value
    head seed the global stream and leave it seeded; the integrator was constructed *before*
    either of them and therefore drew from whatever ambient global state happened to exist.
    That made the agent's birth depend on how much RNG the process had already consumed —
    two identical calls in one process produced two different organisms, and a fresh process
    produced a third. ``torch.random.fork_rng`` confines the seeding to this construction:
    the draw is a pure function of ``seed``, and the caller's stream is byte-identical on the
    way out, so nothing downstream can be shifted by an agent having been built.

    The architecture, the initialization distribution and every ``reset_parameters`` call are
    the module's own and are untouched. Only *which* draw is taken changes, and only from
    "whatever was there" to "the registered seed".
    """
    base = DEFAULT_INTEGRATOR_SEED if seed is None else int(seed)
    with torch.random.fork_rng(devices=[]):
        torch.manual_seed((base + INTEGRATOR_SEED_OFFSET) % (2 ** 31 - 1))
        return _construct(condition)


def assert_stateless(module: BeliefModule, *, trials: int = 8) -> Dict[str, Any]:
    """Prove a module's output cannot depend on history, by feeding it every history.

    Same current inputs, wildly different ``b_prev`` — including states produced by long,
    divergent episode prefixes. If a single output bit moves, the control is not stateless
    and the two-eye contrast is not about temporal persistence.
    """
    torch.manual_seed(0)
    z = torch.randn((1, cfg.BINOCULAR_LATENT_DIM))
    intero = pack_interoceptive(0.37, (0.05, 0.45), 0.013)
    reference = module.step(z, intero, module.initial(1))

    histories = [module.initial(1), torch.zeros((1, module.belief_dim))]
    for k in range(int(trials)):
        histories.append(torch.randn((1, module.belief_dim)) * float(10 ** (k % 4)))
    # A state produced by actually walking a divergent prefix, not just a random tensor.
    walked = module.initial(1)
    for _ in range(5):
        walked = module.step(torch.randn((1, cfg.BINOCULAR_LATENT_DIM)),
                             pack_interoceptive(0.9, (-0.3, 0.2), 0.5), walked)
    histories.append(walked)

    max_dev = 0.0
    for h in histories:
        out = module.step(z, intero, h)
        max_dev = max(max_dev, float((out - reference).abs().max().item()))

    stateless = max_dev == 0.0
    return {"condition": module.condition, "stateless": stateless,
            "max_output_deviation_over_histories": round_field(max_dev),
            "n_histories_tried": len(histories),
            "includes_a_walked_divergent_prefix": True,
            "has_recurrent_hidden_state": bool(module.recurrent)}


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
            "family": cfg.INTEGRATOR_FAMILY[condition],
            "belief_dim": module.belief_dim,
            "recurrent": module.recurrent,
            "stateless": cfg.is_stateless(condition),
            "integrator_parameters": module.parameter_count(),
        }
    two = rows[cfg.CONDITION_HUNGER_TWO_EYE]["integrator_parameters"]
    one = rows[cfg.CONDITION_SINGLE_EYE]["integrator_parameters"]
    flat = rows[cfg.CONDITION_STATELESS_TWO_EYE]["integrator_parameters"]

    def _match(other: int, tolerance: float, how: str) -> Dict[str, Any]:
        rel = abs(two - other) / max(1, two)
        return {"two_eye_parameters": two, "this_condition_parameters": other,
                "absolute_difference": abs(two - other),
                "relative_difference": round_field(rel),
                "tolerance": tolerance,
                "matched": bool(rel <= tolerance),
                "how": how}

    return {
        "conditions": rows,
        "single_eye_capacity_match": _match(
            one, cfg.SINGLE_EYE_CAPACITY_TOLERANCE, "the single-eye hidden width is widened from 256 to 354 because a 388-wide "
                 "input needs a wider state to reach the same parameter count"),
        "stateless_capacity_match": _match(
            flat, cfg.MAX_CAPACITY_MISMATCH, "Linear(772, 768) -> GELU -> Linear(768, 256) reaches 790,528 against the "
                  "GRU cell's 791,040; the hidden width 768 is set by that arithmetic, not "
                  "chosen from alternatives"),
        "isolated_variable": (
            "temporal persistence: the two two-eye conditions share input width, belief "
            "width, encoded coverage, downstream predictor and value head, and agree on "
            "parameter count to within the registered tolerance"),
        "does_not_isolate": ["stereo disparity", "encoded angular coverage",
                             "parameter count"],
        "unmatched_differences": [
            {"condition": cfg.CONDITION_SINGLE_EYE,
             "quantity": "encoded angular coverage",
             "two_eye": "180 degrees of panorama, 77 rays x 2 eyes",
             "this_condition": "120 degrees, 77 rays x 1 eye",
             "reported_with_every_reading": True},
        ],
        "previously_unmatched_now_corrected": [
            {"condition": cfg.CONDITION_STATELESS_TWO_EYE,
             "retired_identity": "hunger_two_eye_non_integrated",
             "quantity": "integrator parameters",
             "was": 0, "now": flat, "recurrent_reference": two,
             "why": ("a zero-parameter control left temporal integration confounded with "
                     "~791k parameters, so an advantage over it would have been explained "
                     "equally well by capacity"),
             "amended": "2026-08-17"},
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
        "families": dict(cfg.INTEGRATOR_FAMILY),
        "stateful_conditions": list(cfg.STATEFUL_CONDITIONS),
        "stateless_conditions": list(cfg.STATELESS_CONDITIONS),
        "stateless_architecture": (
            f"Linear({cfg.INTEGRATOR_INPUT_DIM}, {cfg.STATELESS_FUSION_HIDDEN}) -> "
            f"{cfg.STATELESS_ACTIVATION} -> "
            f"Linear({cfg.STATELESS_FUSION_HIDDEN}, {cfg.STATELESS_BELIEF_DIM})"),
        "stateless_activation": cfg.STATELESS_ACTIVATION,
        "activation_convention": (
            "GELU, inherited from the v0.1 predictor, the Stage B action encoder and trunk, "
            "the Phase 3-F forward model and the drive-value head; no alternative is "
            "implemented and none is compared"),
        "statelessness_is_verified_not_asserted": True,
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
    "SingleEyeIntegrator", "StatelessFusion", "build_integrator", "assert_stateless",
    "INTEGRATOR_SEED_OFFSET", "DEFAULT_INTEGRATOR_SEED",
    "capacity_report",
    "eye_recovery_probe", "build_integrator_manifest",
]
