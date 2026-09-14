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
class OrganismState:
    """Only organism state: pose, energy, and bounded instinct working state."""

    pose: BodyPose
    energy: float
    instinct_state: InstinctState


def birth(pose: BodyPose) -> OrganismState:
    """Create a new lifetime with empty instinct working state and inherited energy."""
    return OrganismState(pose=pose, energy=INITIAL_ENERGY, instinct_state=new_state())


def decide_locally(state: OrganismState, rays: Sequence[np.ndarray], rng: np.random.Generator) -> InstinctDecision:
    """Call the reference instinct with only its declared local inputs."""
    return decide(rng=rng, energy=state.energy, ray_profiles=rays, state=state.instinct_state)


def resolve_feeding(state: OrganismState, morphology: MorphologyConfig, food: Food) -> tuple[OrganismState, EnergyTransition]:
    """Resolve physical contact inside the same life; feeding does not reset the organism."""
    transition = step(state.energy, contact=is_contacting(state.pose, morphology.radius, food))
    return OrganismState(pose=state.pose, energy=transition.after, instinct_state=state.instinct_state), transition
