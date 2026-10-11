"""Within-life state and explicit lifetime resets without any acquired memory."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import numpy as np

from .energy import INITIAL_ENERGY, EnergyTransition, step
from .food import Food, is_contacting
from .instinct import InstinctDecision, InstinctState, decide, new_state
from .morphology import MorphologyConfig
from .pose import BodyPose


@dataclass(frozen=True)
class SimulationState:
    """Simulator-owned physical state, not a controller input object.

    ``physical_pose`` is required to resolve movement and food contact in the environment.
    The local controller wrapper deliberately forwards only energy, ray profiles, instinct
    working state, and RNG to the ROM. Global coordinates are never exposed to the controller
    or to a future memory interface without a separate sensory design.
    """

    physical_pose: BodyPose
    energy: float
    instinct_state: InstinctState


def birth(physical_pose: BodyPose) -> SimulationState:
    """Create a simulator lifetime with inherited energy and empty instinct working state."""
    return SimulationState(physical_pose=physical_pose, energy=INITIAL_ENERGY, instinct_state=new_state())


def decide_locally(state: SimulationState, rays: Sequence[np.ndarray], rng: np.random.Generator) -> InstinctDecision:
    """Call the ROM with permitted local signals; simulator pose is intentionally omitted."""
    return decide(rng=rng, energy=state.energy, ray_profiles=rays, state=state.instinct_state)


def resolve_feeding(state: SimulationState, morphology: MorphologyConfig, food: Food) -> tuple[SimulationState, EnergyTransition]:
    """Resolve physical contact inside the same life; feeding does not reset the organism."""
    transition = step(state.energy, contact=is_contacting(state.physical_pose, morphology.radius, food))
    return SimulationState(physical_pose=state.physical_pose, energy=transition.after, instinct_state=state.instinct_state), transition
