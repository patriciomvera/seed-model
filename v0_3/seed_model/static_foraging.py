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
from .associative_memory import AssociativeMemoryState, MemoryUpdate
from .instinct import InstinctDecision
from .lifecycle import SimulationState, birth, decide_locally
from .memory_controller import AssociativeController, CandidateScore
from .morphology import PRIMARY_MORPHOLOGY, MorphologyConfig
from .pose import BodyPose
from .orientation import BodilyMotion, OrientationState, bodily_motion, integrate
from .recovery import RecoveryState, active as recovery_active, action as recovery_action, new_recovery_state, update as update_recovery
from .instinct import new_state
from .spatial_memory import FoodPlaceAnchor, ReturnState, eligible as anchor_eligible, directed_action as return_action, update as update_anchor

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
    memory_state: Optional[AssociativeMemoryState] = None
    orientation: Optional[OrientationState] = None
    recovery: Optional[RecoveryState] = None
    anchor: Optional[FoodPlaceAnchor] = None
    return_state: Optional[ReturnState] = None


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
    rom_action: Optional[Tuple[float, float]] = None
    selection_source: Optional[str] = None
    candidate_scores: Tuple[CandidateScore, ...] = ()
    retrieval_hits: int = 0
    memory_update: Optional[MemoryUpdate] = None
    bodily_motion: Optional[BodilyMotion] = None
    motor_authority: str = "proposal"
    proposed_associative_key: Optional[tuple] = None
    ordinary_proposal_action: Optional[Tuple[float, float]] = None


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


def new_lifetime(config: StaticForagingConfig, pose: BodyPose, *, energy: float = INITIAL_ENERGY,
                 controller: Optional[AssociativeController] = None,
                 orientation_enabled: bool = False, recovery_enabled: bool = False,
                 spatial_memory_enabled: bool = False) -> StaticForagingState:
    """Create an independent static-foraging lifetime with configured initial availability."""
    if recovery_enabled and not orientation_enabled:
        raise ValueError("recovery requires opt-in bodily orientation feedback")
    if spatial_memory_enabled and not orientation_enabled:
        raise ValueError("spatial memory requires opt-in bodily orientation feedback")
    organism = birth(pose)
    organism = replace(organism, energy=min(ENERGY_MAX, max(ENERGY_MIN, float(energy))))
    return StaticForagingState(organism=organism, foods=config.foods,
                               memory_state=None if controller is None else controller.new_memory_state(),
                               orientation=OrientationState() if orientation_enabled else None,
                               recovery=new_recovery_state() if recovery_enabled else None,
                               return_state=ReturnState() if spatial_memory_enabled else None)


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
               controller_rng: Optional[np.random.Generator] = None,
               controller: Optional[AssociativeController] = None) -> TransitionResult:
    """Run observe, choose/issue, move, consume, charge, and observe-next in that order.

    Due food activation precedes the current observation and controller decision.  A supplied
    action remains a deterministic engineering path and leaves ROM state unchanged.  With an
    associative controller, its local decision advances the one canonical ROM state, then its
    memory receives only the issued approach key and completed energy delta after resolution.
    """
    if state.terminal:
        raise RuntimeError("an exhausted lifetime cannot act or feed without an explicit reset")
    current = _activate_due_food(state)
    current_observation = observe(current, config)
    decision: Optional[InstinctDecision] = None
    controller_decision = None
    motor_authority = "proposal"
    used_return = False
    ordinary_proposal_action: Optional[Tuple[float, float]] = None
    memory_state = current.memory_state
    if action is None:
        if controller_rng is None:
            raise ValueError("a controller RNG is required when no action is supplied")
        if controller is None:
            decision = decide_locally(current.organism, current_observation.ray_profiles, controller_rng)
            issued_action = decision.action
            instinct_state = decision.state
        else:
            controller_decision = controller.decide(ray_profiles=current_observation.ray_profiles,
                                                    energy=current_observation.energy,
                                                    instinct_state=current.organism.instinct_state,
                                                    rng=controller_rng, memory_state=memory_state)
            decision = controller_decision.decision
            issued_action = decision.action
            instinct_state = decision.state
            memory_state = controller_decision.memory_state
            ordinary_proposal_action = decision.action
    else:
        if controller is not None:
            raise ValueError("an associative controller cannot use the external-action path")
        issued_action = (float(action[0]), float(action[1]))
        instinct_state = current.organism.instinct_state
    if action is None and controller is None:
        ordinary_proposal_action = decision.action
    if action is None and current.recovery is not None and recovery_active(current.recovery):
        issued_action = recovery_action(current.recovery)
        instinct_state = new_state()
        decision = replace(decision, turn_rad=issued_action[0], forward=issued_action[1], mode="recovery",
                           policy_source="seed_model.bounded_recovery_v0_3", state=instinct_state)
        motor_authority = "recovery"
    elif (action is None and current.return_state is not None and current.orientation is not None
          and decision.mode in ("explore", "persist") and anchor_eligible(current.anchor, current.step_index)):
        issued_action, _arrived = return_action(current.anchor, current.orientation)
        instinct_state = new_state()
        decision = replace(decision, turn_rad=issued_action[0], forward=issued_action[1], mode="return",
                           policy_source="seed_model.food_place_return_v0_3", state=instinct_state)
        motor_authority = "return"; used_return = True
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
    memory_update = None
    if controller is not None and controller_decision is not None:
        memory_state, memory_update = controller.complete(
            memory_state if memory_state is not None else controller.new_memory_state(),
            selected_key=controller_decision.selected_key, mode=decision.mode,
            energy_before=current.organism.energy, energy_after=final_energy)
    motion = bodily_motion(current.organism.physical_pose, moved)
    orientation = None if current.orientation is None else integrate(current.orientation, motion)
    recovery = None if current.recovery is None else update_recovery(
        current.recovery, expected_forward=effective[1], issued_turn=issued_action[0], motion=motion)
    anchor, return_state = (None, None) if current.return_state is None else update_anchor(
        current.anchor, current.return_state, orientation=orientation, transition=current.step_index + 1,
        gain=final_energy-current.organism.energy, used_return=used_return)
    organism = SimulationState(physical_pose=moved, energy=final_energy, instinct_state=instinct_state)
    next_state = StaticForagingState(organism=organism, foods=foods,
                                     step_index=current.step_index + 1, terminal=terminal,
                                     memory_state=memory_state, orientation=orientation, recovery=recovery,
                                     anchor=anchor, return_state=return_state)
    next_observation = observe(next_state, config)
    observer = ObserverTransition(step_index=current.step_index, issued_action=issued_action,
                                  effective_action=effective, metabolic_cost=config.metabolic_cost,
                                  offered_food_energy=offered, absorbed_food_energy=absorbed,
                                  final_energy=final_energy, consumed_identifiers=consumed,
                                  terminal=terminal, realized_displacement=(dx, dy),
                                  rom_action=(None if controller_decision is None
                                              else controller_decision.rom_decision.action),
                                  selection_source=(None if controller_decision is None
                                                    else controller_decision.selection_source),
                                  candidate_scores=( () if controller_decision is None
                                                     else controller_decision.candidate_scores),
                                  retrieval_hits=(0 if controller_decision is None
                                                  else controller_decision.retrieval_hits),
                                  memory_update=memory_update, bodily_motion=motion, motor_authority=motor_authority,
                                  proposed_associative_key=(None if controller_decision is None
                                                            else controller_decision.selected_key),
                                  ordinary_proposal_action=ordinary_proposal_action)
    return TransitionResult(state=next_state, observation=next_observation, observer=observer,
                            decision=decision)


__all__ = ["StaticFood", "StaticForagingConfig", "ControllerObservation", "StaticForagingState",
           "ObserverTransition", "TransitionResult", "perception_world", "observe", "new_lifetime",
           "transition"]
