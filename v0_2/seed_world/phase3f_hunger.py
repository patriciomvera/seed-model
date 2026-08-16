"""Interoceptive hunger, and the one food-linked teaching signal.

This module is deliberately tiny and deliberately blind. It imports no world, no geometry, no
food module and no perception: a hunger transition is a function of the agent's own scalar
state and one boolean the environment hands it. That absence is the structural form of
contract §3 — **hunger is pressure, not direction** — and of Gate 2's locality law: the number
this module produces could have been produced by the agent from its own body alone.

The dynamics (contract §5):

    h_0        = HUNGER_INITIAL
    h_t+1      = min(1, h_t + HUNGER_INCREMENT)      ordinary transition
    h_t+1      = HUNGER_ON_RESOLUTION                on need resolution
    r_drive_t  = max(0, h_t - h_t+1)

The rectifier is the §21.1 correction and it is the whole point of this file:

* hunger rises monotonically between resolutions, so ``h_t - h_t+1 <= 0`` on every ordinary
  transition and the rectifier returns **exactly zero**;
* a saturated agent (``h_t = h_t+1 = 1``) likewise receives **exactly zero**;
* only an actual reduction in ``h`` produces a positive signal, and because resolution is the
  only event that lowers ``h``, resolution is the only event with ``r_drive > 0``;
* there is **no negative branch at all**. The range is ``[0, 1]``, never ``[-1, 1]``. Nothing
  pays the agent a penalty for merely growing hungry.

``resolved`` is a boolean the environment computes from privileged state. That is legitimate —
it is world physics, the same place impenetrability lives — and it is the ONLY thing about the
food that ever crosses into the agent's path. The agent never learns *why* it was resolved,
only *that* its own need changed.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Tuple

from seed_world import phase3f_config as cfg
from seed_world.provenance import round_field, sha256_of


class HungerError(ValueError):
    """A hunger value left its declared bounds. Always a defect, never a result."""


def clamp(h: float) -> float:
    """Clamp a hunger value into ``[HUNGER_MIN, HUNGER_MAX]``."""
    return float(min(max(float(h), cfg.HUNGER_MIN), cfg.HUNGER_MAX))


def check(h: float) -> float:
    """Assert a hunger value is in bounds and return it."""
    v = float(h)
    if not (cfg.HUNGER_MIN - 1e-12 <= v <= cfg.HUNGER_MAX + 1e-12):
        raise HungerError(f"hunger {v!r} left [{cfg.HUNGER_MIN}, {cfg.HUNGER_MAX}]")
    return v


def initial_hunger() -> float:
    """Hunger at the start of every episode."""
    return float(cfg.HUNGER_INITIAL)


def next_hunger(h_t: float, *, resolved: bool) -> float:
    """The hunger the agent will carry after this transition.

    ``resolved`` is the environment's privileged contact verdict. It is a boolean, and it is
    the entire channel through which the food may influence the agent.
    """
    check(h_t)
    if resolved:
        return clamp(cfg.HUNGER_ON_RESOLUTION)
    return clamp(float(h_t) + cfg.HUNGER_INCREMENT)


def r_drive(h_t: float, h_t1: float) -> float:
    """``r_drive_t = max(0, h_t - h_t+1)`` — the ONLY food-linked teaching signal.

    Its two arguments are the agent's own hunger before and after the transition. There is no
    third argument, and there is nowhere for a distance, a bearing, a visibility flag or a
    food identity to enter. That is not a promise about how it is called; it is the whole
    signature.
    """
    return max(0.0, check(h_t) - check(h_t1))


@dataclass(frozen=True)
class HungerTransition:
    """One transition of the interoceptive state, with its rectified teaching signal."""

    h_t: float
    h_t1: float
    resolved: bool
    r_drive: float

    def as_record(self) -> Dict[str, Any]:
        return {"hunger_t": round_field(self.h_t), "hunger_t1": round_field(self.h_t1),
                "resolved": bool(self.resolved), "r_drive": round_field(self.r_drive)}


def step(h_t: float, *, resolved: bool) -> HungerTransition:
    """Advance the interoceptive state once and compute its rectified signal."""
    h_t1 = next_hunger(h_t, resolved=resolved)
    return HungerTransition(h_t=check(h_t), h_t1=h_t1, resolved=bool(resolved),
                            r_drive=r_drive(h_t, h_t1))


def saturating_step_count() -> int:
    """How many ordinary transitions take a fresh agent from ``h_0`` to saturation."""
    span = cfg.HUNGER_MAX - cfg.HUNGER_INITIAL
    return int(round(span / cfg.HUNGER_INCREMENT))


def build_hunger_manifest() -> Dict[str, Any]:
    """The hashed declaration of the preinstalled need and its arithmetic.

    This is the Emergence Ledger's ``hard-coded instinct`` row in machine-readable form: it
    states exactly what was preinstalled (that a lack exists and creates pressure), what it
    consumes (the agent's own scalar state and one environment verdict), and what it is
    forbidden to consume.
    """
    content = {
        "schema": "phase3f_hunger_manifest",
        "schema_version": cfg.SCHEMA_HUNGER,
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "declares": "a lack exists and creates internal pressure",
        "never_declares": ["what resolves the lack", "what food looks like", "where food is",
                           "which direction to move", "which action is correct"],
        "state": {"symbol": "h_t", "range": [cfg.HUNGER_MIN, cfg.HUNGER_MAX],
                  "interoceptive": True,
                  "initial": round_field(cfg.HUNGER_INITIAL),
                  "increment_per_transition": round_field(cfg.HUNGER_INCREMENT),
                  "on_resolution": round_field(cfg.HUNGER_ON_RESOLUTION),
                  "transitions_to_saturation": saturating_step_count()},
        "teaching_signal": {
            "definition": cfg.R_DRIVE_DEFINITION,
            "range": list(cfg.R_DRIVE_RANGE),
            "rectified_at_zero": True,
            "negative_payout_exists": False,
            "zero_on_ordinary_transition": True,
            "zero_on_saturation": True,
            "positive_only_on_actual_reduction": True,
            "arguments": ["the agent's own hunger before the transition",
                          "the agent's own hunger after the transition"],
            "excluded_arguments": ["distance", "bearing", "visibility", "food identity",
                                   "occupancy", "source progress", "coordinates"],
        },
        "mortality": {"agent_perishes_on_unresolved_hunger":
                      cfg.AGENT_PERISHES_ON_UNRESOLVED_HUNGER,
                      "deferred_to": "v0.3"},
        "episode_ends_on_resolution": cfg.EPISODE_ENDS_ON_RESOLUTION,
        "gate_1_defence": ("a self-supervised predictor has no lack, so a need cannot be "
                           "bootstrapped from prediction error alone; admitting it forfeits "
                           "the right to call HAVING a need emergent, and buys the right to "
                           "ask whether RESOLVING it is learned"),
        "gate_2_defence": ("interoceptive: the value is a property of the agent's own body, "
                           "not a reading of the world; this module imports no world, no "
                           "geometry, no food and no perception"),
        "emergence_ledger_origin": "hard-coded instinct",
    }
    return {"content": content, "manifest_sha256": sha256_of(content)}


def _validate() -> None:
    """Assert the rectified arithmetic at import, so a regression cannot load silently."""
    h0 = initial_hunger()
    ordinary = step(h0, resolved=False)
    assert ordinary.r_drive == 0.0, "an ordinary transition must pay exactly zero"
    assert ordinary.h_t1 > ordinary.h_t, "hunger must rise between resolutions"
    saturated = step(cfg.HUNGER_MAX, resolved=False)
    assert saturated.r_drive == 0.0, "a saturated agent must pay exactly zero"
    assert saturated.h_t1 == cfg.HUNGER_MAX
    resolved = step(h0, resolved=True)
    assert resolved.r_drive > 0.0, "an actual resolution must pay a positive signal"
    assert resolved.r_drive == h0 - cfg.HUNGER_ON_RESOLUTION
    assert cfg.R_DRIVE_RANGE[0] <= resolved.r_drive <= cfg.R_DRIVE_RANGE[1]


_validate()


__all__ = [
    "HungerError", "clamp", "check", "initial_hunger", "next_hunger", "r_drive",
    "HungerTransition", "step", "saturating_step_count", "build_hunger_manifest",
]
