"""Inherited bodily energy dynamics, separate from future memory costs.

The constants are engineering references copied from the v0.2 energy-foraging amendment.
They are not selected parameters for a future v0.3 memory experiment.
"""

from __future__ import annotations

from dataclasses import dataclass

ENERGY_MIN = 0.0
ENERGY_MAX = 1.0
INITIAL_ENERGY = 0.75
METABOLIC_DECREMENT = 1.0 / 256.0
FEED_ENERGY = 1.0
TRANSLATION_SCALE_REFERENCE = INITIAL_ENERGY


def clamp(energy: float) -> float:
    """Return an energy value bounded to the inherited physical range."""
    return min(ENERGY_MAX, max(ENERGY_MIN, float(energy)))


def hunger_of(energy: float) -> float:
    """Return the organism-accessible interoceptive energy deficit."""
    return ENERGY_MAX - clamp(energy)


def translation_scale(energy: float) -> float:
    """Return the inherited monotonic locomotor weakening factor."""
    return min(1.0, clamp(energy) / TRANSLATION_SCALE_REFERENCE)


def effective_action(action: tuple[float, float], energy: float) -> tuple[float, float]:
    """Keep turning unchanged and scale only translation, as in the v0.2 reference."""
    turn, forward = action
    return float(turn), float(forward) * translation_scale(energy)


@dataclass(frozen=True)
class EnergyTransition:
    """One within-life energy update, including the contact event if present."""

    before: float
    after: float
    fed: bool
    exhausted: bool


def step(energy: float, *, contact: bool) -> EnergyTransition:
    """Apply one metabolic transition or restore energy after physical food contact."""
    before = clamp(energy)
    after = FEED_ENERGY if contact else clamp(before - METABOLIC_DECREMENT)
    return EnergyTransition(before=before, after=after, fed=bool(contact), exhausted=after <= ENERGY_MIN)
