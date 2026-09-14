"""Integrated static-foraging transition without acquired memory.

This module is a small engineering foundation. It owns physical food availability, contact,
reappearance, and observer accounting while keeping global pose, food identifiers, yields, and
records outside the controller observation. Food is visual-only geometry: rays can see it, but
collision is resolved only against the base world so a reachable food source is not an obstacle.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import Optional, Sequence, Tuple

import numpy as np

from .binocular import sample_binocular
from .collision import swept_forward
from .energy import ENERGY_MAX, ENERGY_MIN, INITIAL_ENERGY, METABOLIC_DECREMENT, effective_action, hunger_of
from .food import Food, is_contacting
from .geometry import Polygon, World
from .instinct import InstinctDecision
from .lifecycle import SimulationState, birth, decide_locally
from .morphology import PRIMARY_MORPHOLOGY, MorphologyConfig
from .pose import BodyPose

DEFAULT_FOOD_VERTICES = 12


@dataclass(frozen=True)
class StaticFood:
    """Simulator-owned stationary food definition and availability state.

    ``identifier``, energy yield, and reappearance timing are observer/simulator metadata.
    The controller sees only rays cast against the available food polygon and later its own
    energy state. A consumed item becomes available again only at the beginning of its declared
    future transition; it cannot feed twice in its consumption transition.
    """

    food: Food
    energy_yield: float
    reappearance_delay: Optional[int] = None
    available: bool = True
    reappears_at_step: Optional[int] = None

    def __post_init__(self) -> None:
        if self.energy_yield < 0:
            raise ValueError("food energy yield must be non-negative")
        if self.reappearance_delay is not None and self.reappearance_delay < 0:
            raise ValueError("food reappearance delay must be non-negative or None")


@dataclass(frozen=True)
class StaticForagingConfig:
    """Static S0 configuration; all values are engineering references, not experiment choices."""

    base_world: World
    foods: Tuple[StaticFood, ...]
    morphology: MorphologyConfig = PRIMARY_MORPHOLOGY
    metabolic_cost: float = METABOLIC_DECREMENT
    food_vertices: int = DEFAULT_FOOD_VERTICES

    def __post_init__(self) -> None:
        if self.metabolic_cost < 0:
            raise ValueError("metabolic cost must be non-negative")
        if self.food_vertices < 3:
            raise ValueError("food visual geometry needs at least three vertices")
        identifiers = [item.food.identifier for item in self.foods]
        if len(set(identifiers)) != len(identifiers):
            raise ValueError("static food identifiers must be unique in simulator state")


@dataclass(frozen=True)
class ControllerObservation:
    """The complete controller-facing observation; no world or food metadata is included."""

    ray_profiles: Tuple[np.ndarray, np.ndarray]
    energy: float
    hunger: float


@dataclass(frozen=True)
class StaticForagingState:
    """Simulator state for one lifetime, including unavailable/reappearing food instances."""

    organism: SimulationState
    foods: Tuple[StaticFood, ...]
    step_index: int = 0
    terminal: bool = False


@dataclass(frozen=True)
class ObserverTransition:
    """Simulator-only accounting for one completed transition, never passed to the controller."""

    step_index: int
    issued_action: Tuple[float, float]
    effective_action: Tuple[float, float]
    metabolic_cost: float
    offered_food_energy: float
    absorbed_food_energy: float
    final_energy: float
    consumed_identifiers: Tuple[str, ...]
    terminal: bool
    realized_displacement: Tuple[float, float]


@dataclass(frozen=True)
class TransitionResult:
    """Completed transition: next simulator state, local next observation, and observer record."""

    state: StaticForagingState
    observation: ControllerObservation
    observer: ObserverTransition
    decision: Optional[InstinctDecision]


def _food_polygon(item: StaticFood, vertices: int) -> Polygon:
    """Return visual-only regular polygon geometry for a food disc."""
    cx, cy = item.food.x, item.food.y
    points = tuple(
        (cx + item.food.radius * math.cos(2.0 * math.pi * index / vertices),
         cy + item.food.radius * math.sin(2.0 * math.pi * index / vertices))
        for index in range(vertices)
    )
    return Polygon(vertices=points, kind="food_visual")


def perception_world(config: StaticForagingConfig, foods: Sequence[StaticFood]) -> World:
    """Build the raycast scene with available food; food is intentionally not collision geometry."""
    visible = tuple(_food_polygon(item, config.food_vertices) for item in foods if item.available)
    return World(width=config.base_world.width, height=config.base_world.height,
                 objects=config.base_world.objects + visible)


def observe(state: StaticForagingState, config: StaticForagingConfig) -> ControllerObservation:
    """Construct permitted local rays and body signals without exposing simulator metadata."""
    percept = sample_binocular(perception_world(config, state.foods), state.organism.physical_pose,
                               config.morphology)
    left, right = percept.ordered_distances()
    return ControllerObservation(ray_profiles=(left, right), energy=state.organism.energy,
                                 hunger=hunger_of(state.organism.energy))


def new_lifetime(config: StaticForagingConfig, pose: BodyPose, *, energy: float = INITIAL_ENERGY) -> StaticForagingState:
    """Create an independent static-foraging lifetime with configured initial availability."""
    organism = birth(pose)
    organism = replace(organism, energy=min(ENERGY_MAX, max(ENERGY_MIN, float(energy))))
    return StaticForagingState(organism=organism, foods=config.foods)


def _activate_due_food(state: StaticForagingState) -> StaticForagingState:
    """Make sources due at this transition's start available before observation and action."""
    foods = tuple(
        replace(item, available=True, reappears_at_step=None)
        if not item.available and item.reappears_at_step is not None and item.reappears_at_step <= state.step_index
        else item
        for item in state.foods
    )
    return replace(state, foods=foods)


def _consume_contacts(foods: Sequence[StaticFood], pose: BodyPose, morphology: MorphologyConfig,
                      step_index: int) -> tuple[Tuple[StaticFood, ...], Tuple[str, ...], float]:
    """Consume all simultaneous available contacts in tuple order exactly once."""
    updated = []
    consumed = []
    offered = 0.0
    for item in foods:
        if item.available and is_contacting(pose, morphology.radius, item.food):
            reappears_at = None if item.reappearance_delay is None else step_index + item.reappearance_delay + 1
            updated.append(replace(item, available=False, reappears_at_step=reappears_at))
            consumed.append(item.food.identifier)
            offered += item.energy_yield
        else:
            updated.append(item)
    return tuple(updated), tuple(consumed), offered


def transition(state: StaticForagingState, config: StaticForagingConfig, *,
               action: Optional[Tuple[float, float]] = None,
               controller_rng: Optional[np.random.Generator] = None) -> TransitionResult:
    """Run observe, choose/issue, move, consume, charge, and observe-next in that order.

    If ``action`` is absent, the unchanged ROM receives only the local observation and the
    caller-owned controller RNG. An externally supplied action is for deterministic engineering
    checks and leaves ROM working state unchanged. Exhaustion is evaluated after simultaneous
    contact and energy clamping, so a near-empty body can be rescued by food reached this step.
    """
    if state.terminal:
        raise RuntimeError("an exhausted lifetime cannot act or feed without an explicit reset")
    current = _activate_due_food(state)
    current_observation = observe(current, config)
    decision: Optional[InstinctDecision] = None
    if action is None:
        if controller_rng is None:
            raise ValueError("a controller RNG is required when no action is supplied")
        decision = decide_locally(current.organism, current_observation.ray_profiles, controller_rng)
        issued_action = decision.action
        instinct_state = decision.state
    else:
        issued_action = (float(action[0]), float(action[1]))
        instinct_state = current.organism.instinct_state
    effective = effective_action(issued_action, current.organism.energy)
    turned = current.organism.physical_pose.turned(effective[0])
    moved = swept_forward(config.base_world, turned, effective[1], config.morphology)
    dx = moved.x - current.organism.physical_pose.x
    dy = moved.y - current.organism.physical_pose.y
    foods, consumed, offered = _consume_contacts(current.foods, moved, config.morphology, current.step_index)
    after_cost = max(ENERGY_MIN, current.organism.energy - config.metabolic_cost)
    final_energy = min(ENERGY_MAX, after_cost + offered)
    absorbed = final_energy - after_cost
    terminal = final_energy <= ENERGY_MIN
    organism = SimulationState(physical_pose=moved, energy=final_energy, instinct_state=instinct_state)
    next_state = StaticForagingState(organism=organism, foods=foods,
                                     step_index=current.step_index + 1, terminal=terminal)
    next_observation = observe(next_state, config)
    observer = ObserverTransition(step_index=current.step_index, issued_action=issued_action,
                                  effective_action=effective, metabolic_cost=config.metabolic_cost,
                                  offered_food_energy=offered, absorbed_food_energy=absorbed,
                                  final_energy=final_energy, consumed_identifiers=consumed,
                                  terminal=terminal, realized_displacement=(dx, dy))
    return TransitionResult(state=next_state, observation=next_observation, observer=observer,
                            decision=decision)


__all__ = ["StaticFood", "StaticForagingConfig", "ControllerObservation", "StaticForagingState",
           "ObserverTransition", "TransitionResult", "perception_world", "observe", "new_lifetime",
           "transition"]
