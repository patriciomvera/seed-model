"""Opt-in EXP-005 visual moving-prey world; legacy static foraging is unchanged."""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import Optional, Tuple

import numpy as np

from .associative_memory import AssociativeMemoryState, MemoryUpdate
from .collision import swept_forward
from .energy import ENERGY_MAX, ENERGY_MIN, INITIAL_ENERGY, effective_action, hunger_of
from .food import Food
from .geometry import World, point_segment_distances
from .lifecycle import SimulationState, birth, decide_locally
from .memory_controller import AssociativeController, CandidateProposal, CandidateScore
from .orientation import OrientationState, bodily_motion, integrate
from .pose import BodyPose
from .recovery import active as recovery_active, action as recovery_action, new_recovery_state, update as update_recovery
from .instinct import InstinctState, MODE_APPROACH, new_state
from .relative_motion_memory import (DEFAULT_RELATIVE_MOTION_ACTION_CONFIG,
    RelativeMotionActionConfig, RelativeMotionActionState, complete_relative_motion_action_transition,
    new_relative_motion_action_state, validate_relative_motion_action_state)
from .relative_motion_selector import (DEFAULT_RELATIVE_MOTION_SELECTOR_CONFIG,
    RelativeMotionSelection, RelativeMotionSelectorConfig, select_relative_motion_action)
from .spatial_memory import ReturnState, FoodPlaceAnchor, eligible as anchor_eligible, directed_action as return_action, update as update_anchor
from .static_foraging import (ControllerObservation, ObserverTransition, StaticFood,
    StaticForagingConfig, StaticForagingState, TransitionResult, _food_polygon)
from .binocular import sample_binocular
from .visual_guidance import VisualGuidanceInput
from .visual_orientation import CompactSurfaceObservation, observe_compact_surfaces
from .visual_prediction import VisualSurfacePrediction, predict_one_step
from .visual_tracking import (DEFAULT_VISUAL_TRACKING_CONFIG, ExternalOrientationEstimate,
                              VisualTrackingConfig, VisualTrackingState, VisualTrackingUpdate,
                              new_tracking_state, update_tracking)


@dataclass(frozen=True)
class MovingPrey:
    """Deterministic periodic prey geometry, independent of organism actions and RNG."""
    identifier: str
    center: tuple[float, float]
    radius: float
    phase: float
    sign: int
    speed: float
    energy_yield: float
    prey_radius: float = 0.05
    reappearance_delay: int = 8
    available: bool = True
    reappears_at_step: Optional[int] = None

    def __post_init__(self) -> None:
        if self.radius <= 0 or self.prey_radius <= 0 or self.speed < 0:
            raise ValueError("orbit radius and prey radius must be positive; speed cannot be negative")
        if self.sign not in (-1, 1):
            raise ValueError("direction must be -1 or +1")

    @property
    def angular_speed(self) -> float:
        """Angular speed in radians per completed transition."""
        return self.speed / self.radius

    def position(self, step: int, moving: bool = True) -> tuple[float, float]:
        """Return the scheduled position at completed-transition time ``step``."""
        angle = self.phase if not moving else self.phase + self.sign * self.speed / self.radius * step
        return (self.center[0] + self.radius * math.cos(angle), self.center[1] + self.radius * math.sin(angle))

    def reflected(self, height: float) -> "MovingPrey":
        """Reflect the complete trajectory across a horizontal world midline.

        Negating both phase and direction preserves the reflected position at every time,
        including path handedness, rather than merely reflecting an initial point.
        """
        return replace(self, center=(self.center[0], height - self.center[1]),
                       phase=-self.phase, sign=-self.sign)


def orbit_clearance(prey: MovingPrey, world: World, *, samples: int = 4096) -> float:
    """Return a conservative sampled clearance of the swept prey disc from solid geometry.

    This deterministic engineering check samples a full orbit uniformly; it is not an
    organism-facing observation or a collision rule.
    """
    if samples < 4:
        raise ValueError("at least four orbit samples are required")
    clearance = math.inf
    segments = world.segment_array()
    for index in range(samples):
        angle = 2.0 * math.pi * index / samples
        x = prey.center[0] + prey.radius * math.cos(angle)
        y = prey.center[1] + prey.radius * math.sin(angle)
        wall = min(x, world.width - x, y, world.height - y)
        obstacle = math.inf if not world.objects else float(point_segment_distances(x, y, segments[4:]).min())
        clearance = min(clearance, wall, obstacle)
    return clearance - prey.prey_radius


@dataclass(frozen=True)
class MovingPreyConfig:
    base_world: World
    prey: Tuple[MovingPrey, ...]
    static_config: StaticForagingConfig
    moving: bool
    mouth_radius: float = 0.1
    mouth_forward: float = 0.5


@dataclass(frozen=True)
class VisualGuidanceDiagnostics:
    """Passive opt-in record of one pre-action tracking/guidance pass."""

    tracking_update: VisualTrackingUpdate
    tracking_observation_count: int
    rejected_tracking_ordinals: Tuple[int, ...]
    prediction: VisualSurfacePrediction
    candidate_proposals: Tuple[CandidateProposal, ...]
    selected_proposal_changed: bool
    issued_guidance_action: bool
    motor_authority: str
    issued_action: Tuple[float, float]
    relative_selection: Optional[RelativeMotionSelection] = None
    relative_memory_update: Optional[MemoryUpdate] = None
    relative_frozen_values: bool = False
    legacy_selected_candidate: Optional[object] = None


@dataclass(frozen=True)
class MovingPreyState:
    organism: SimulationState
    prey: Tuple[MovingPrey, ...]
    step_index: int = 0
    terminal: bool = False
    memory_state: Optional[AssociativeMemoryState] = None
    orientation: Optional[OrientationState] = None
    recovery: object | None = None
    anchor: Optional[FoodPlaceAnchor] = None
    return_state: Optional[ReturnState] = None
    tracking: Optional[VisualTrackingState] = None
    tracking_config: Optional[VisualTrackingConfig] = None
    guidance_diagnostics: Optional[VisualGuidanceDiagnostics] = None
    relative_memory_state: Optional[RelativeMotionActionState] = None
    relative_memory_config: Optional[RelativeMotionActionConfig] = None
    relative_selector_config: Optional[RelativeMotionSelectorConfig] = None


def _active(state: MovingPreyState) -> MovingPreyState:
    return replace(state, prey=tuple(replace(p, available=True, reappears_at_step=None)
        if not p.available and p.reappears_at_step is not None and p.reappears_at_step <= state.step_index else p
        for p in state.prey))


def _as_static(config: MovingPreyConfig, state: MovingPreyState) -> StaticForagingConfig:
    foods = tuple(StaticFood(Food(*p.position(state.step_index, config.moving), 0.05, p.identifier),
                             p.energy_yield, p.reappearance_delay, p.available, p.reappears_at_step)
                  for p in state.prey)
    return replace(config.static_config, base_world=config.base_world, foods=foods)


def observe(state: MovingPreyState, config: MovingPreyConfig) -> ControllerObservation:
    scene = _as_static(config, state)
    world = World(config.base_world.width, config.base_world.height,
                  config.base_world.objects + tuple(_food_polygon(f, scene.food_vertices) for f in scene.foods if f.available))
    percept = sample_binocular(world, state.organism.physical_pose, scene.morphology)
    return ControllerObservation(percept.ordered_distances(), state.organism.energy, hunger_of(state.organism.energy))


def new_lifetime(config: MovingPreyConfig, pose: BodyPose, *, energy: float = INITIAL_ENERGY,
                 controller: Optional[AssociativeController] = None, orientation_enabled: bool = True,
                 recovery_enabled: bool = True, spatial_memory_enabled: bool = False,
                 guidance_enabled: bool = False,
                 tracking_config: VisualTrackingConfig = DEFAULT_VISUAL_TRACKING_CONFIG,
                 relative_motion_enabled: bool = False,
                 relative_memory_config: RelativeMotionActionConfig = DEFAULT_RELATIVE_MOTION_ACTION_CONFIG,
                 relative_selector_config: RelativeMotionSelectorConfig = DEFAULT_RELATIVE_MOTION_SELECTOR_CONFIG) -> MovingPreyState:
    if (recovery_enabled or spatial_memory_enabled) and not orientation_enabled: raise ValueError('orientation required')
    if guidance_enabled and not orientation_enabled:
        raise ValueError('visual guidance requires orientation')
    if guidance_enabled and controller is None:
        raise ValueError('visual guidance requires an explicit AssociativeController')
    if relative_motion_enabled and not guidance_enabled:
        raise ValueError('relative-motion action learning requires visual guidance')
    if relative_motion_enabled and (controller is None or not orientation_enabled):
        raise ValueError('relative-motion action learning requires orientation and an AssociativeController')
    if not isinstance(tracking_config, VisualTrackingConfig):
        raise TypeError('tracking_config must be a VisualTrackingConfig')
    if relative_motion_enabled:
        validate_relative_motion_action_state(new_relative_motion_action_state(relative_memory_config), relative_memory_config)
        if not isinstance(relative_selector_config, RelativeMotionSelectorConfig):
            raise TypeError('relative_selector_config must be a RelativeMotionSelectorConfig')
    return MovingPreyState(replace(birth(pose), energy=min(ENERGY_MAX, max(ENERGY_MIN, energy))), config.prey,
        memory_state=None if controller is None else controller.new_memory_state(), orientation=OrientationState() if orientation_enabled else None,
        recovery=new_recovery_state() if recovery_enabled else None, return_state=ReturnState() if spatial_memory_enabled else None,
        tracking=new_tracking_state() if guidance_enabled else None,
        tracking_config=tracking_config if guidance_enabled else None,
        relative_memory_state=new_relative_motion_action_state(relative_memory_config) if relative_motion_enabled else None,
        relative_memory_config=relative_memory_config if relative_motion_enabled else None,
        relative_selector_config=relative_selector_config if relative_motion_enabled else None)


MOUTH_CONTACT_SUBSTEPS = 32


def mouth_center(pose: BodyPose, forward: float = 0.5) -> tuple[float, float]:
    """Return the body-fixed centre of the frontal circular mouth region."""
    return (pose.x + forward * math.cos(pose.heading), pose.y + forward * math.sin(pose.heading))


def _segment_distance(a: tuple[float,float], b: tuple[float,float], c: tuple[float,float], d: tuple[float,float]) -> float:
    """Deterministic 32-slice swept approximation; no additional decision or update occurs."""
    return min(math.hypot((a[0]+(b[0]-a[0])*q/32)-(c[0]+(d[0]-c[0])*q/32),
                          (a[1]+(b[1]-a[1])*q/32)-(c[1]+(d[1]-c[1])*q/32)) for q in range(33))


def swept_mouth_contact(start_pose: BodyPose, end_pose: BodyPose,
                        prey_start: tuple[float, float], prey_end: tuple[float, float],
                        prey_radius: float, *, mouth_radius: float = 0.1,
                        mouth_forward: float = 0.5) -> bool:
    """Test synchronous swept mouth/prey contact with 32 deterministic substeps.

    The body path is supplied by collision resolution, not reconstructed from an action.
    Substeps are observation-free: they add no decisions, energy charges, or memory updates.
    """
    if prey_radius <= 0 or mouth_radius <= 0:
        raise ValueError("prey and mouth radii must be positive")
    return _segment_distance(mouth_center(start_pose, mouth_forward),
                             mouth_center(end_pose, mouth_forward), prey_start, prey_end) <= mouth_radius + prey_radius


def transition(state: MovingPreyState, config: MovingPreyConfig, *, controller_rng: np.random.Generator,
               controller: Optional[AssociativeController] = None) -> TransitionResult:
    if state.terminal: raise RuntimeError('terminal lifetime')
    current=_active(state); obs=observe(current,config); cd=None; decision=None; memory=current.memory_state; authority='proposal'; used_return=False
    relative_memory = current.relative_memory_state
    relative_selection = None
    relative_update = None
    tracking = current.tracking
    tracking_update = None
    guidance = None
    rejected_ordinals: Tuple[int, ...] = ()
    prediction = None
    if tracking is not None:
        if controller is None or current.orientation is None:
            raise ValueError('active visual guidance requires orientation and an AssociativeController')
        observations = observe_compact_surfaces(ray_profiles=obs.ray_profiles,
                                                morphology=config.static_config.morphology,
                                                orientation=current.orientation,
                                                transition_index=current.step_index)
        tracking_config = current.tracking_config
        if tracking_config is None:
            raise ValueError('active visual guidance requires a tracking configuration')
        for item in observations:
            if not math.isfinite(float(item.spread)):
                raise ValueError('reconstructed tracking candidate spread must be finite')
        eligible = tuple(item for item in observations if item.spread <= tracking_config.max_patch_spread)
        rejected_ordinals = tuple(item.ordinal for item in observations if item not in eligible)
        tracking_update = update_tracking(observations=eligible, orientation=current.orientation,
                                          transition_index=current.step_index, state=tracking,
                                          config=tracking_config)
        tracking = tracking_update.state
        guidance = VisualGuidanceInput(tracking_update, eligible, current.step_index)
        prediction = predict_one_step(update=tracking_update)
    if controller is None:
        decision=decide_locally(current.organism,obs.ray_profiles,controller_rng); issued=decision.action; instinct=decision.state
    else:
        cd=controller.decide(ray_profiles=obs.ray_profiles,energy=obs.energy,instinct_state=current.organism.instinct_state,rng=controller_rng,memory_state=memory,guidance=guidance)
        decision=cd.decision; issued=decision.action; instinct=decision.state; memory=cd.memory_state
    ordinary=issued
    if current.recovery is not None and recovery_active(current.recovery):
        issued=recovery_action(current.recovery); instinct=new_state(); decision=replace(decision,turn_rad=issued[0],forward=issued[1],mode='recovery',state=instinct); authority='recovery'
    elif current.return_state is not None and current.orientation is not None and decision.mode in ('explore','persist') and anchor_eligible(current.anchor,current.step_index):
        issued,_=return_action(current.anchor,current.orientation); instinct=new_state(); decision=replace(decision,turn_rad=issued[0],forward=issued[1],mode='return',state=instinct); authority='return'; used_return=True
    elif (relative_memory is not None and current.relative_memory_config is not None
          and current.relative_selector_config is not None and cd is not None and guidance is not None
          and cd.selected_candidate is not None and decision.mode == MODE_APPROACH):
        tracked = tracking_update.state.evidence.observation if tracking_update is not None and tracking_update.state.evidence is not None else None
        if tracked is not None and tracked.segment == cd.selected_candidate:
            relative_selection = select_relative_motion_action(candidate=tracked, guidance=guidance,
                ray_profiles=obs.ray_profiles, energy=obs.energy, memory_state=relative_memory,
                memory_config=current.relative_memory_config, selector_config=current.relative_selector_config,
                rng=controller_rng)
            relative_memory = relative_selection.memory_state
            if relative_selection.eligible and relative_selection.selected_action is not None:
                issued = relative_selection.selected_action.command
                alternative = relative_selection.selected_action.alternative
                mode = MODE_APPROACH if alternative == 'approach' else 'relative_motion_' + alternative
                instinct = InstinctState(mode=MODE_APPROACH,
                    cue_offset_rad=float(tracked.segment.center_bearing_rad - issued[0]), lost_age=0)
                decision = replace(decision, turn_rad=issued[0], forward=issued[1], mode=mode, state=instinct)
    effective=effective_action(issued,current.organism.energy); turned=current.organism.physical_pose.turned(effective[0]); moved=swept_forward(config.base_world,turned,effective[1],config.static_config.morphology)
    prey=[]; consumed=[]; offered=0.0
    for p in current.prey:
        if p.available and swept_mouth_contact(turned, moved, p.position(current.step_index,config.moving), p.position(current.step_index+1,config.moving), p.prey_radius, mouth_radius=config.mouth_radius, mouth_forward=config.mouth_forward):
            prey.append(replace(p,available=False,reappears_at_step=current.step_index+p.reappearance_delay+1)); consumed.append(p.identifier); offered+=p.energy_yield
        else: prey.append(p)
    after_cost=max(ENERGY_MIN,current.organism.energy-config.static_config.metabolic_cost); final=min(ENERGY_MAX,after_cost+offered); absorbed=final-after_cost; terminal=final<=ENERGY_MIN
    update=None
    if controller is not None and cd is not None:
        legacy_mode = MODE_APPROACH if authority == 'proposal' and issued == ordinary else decision.mode
        memory,update=controller.complete(memory if memory is not None else controller.new_memory_state(),selected_key=cd.selected_key,mode=legacy_mode,energy_before=current.organism.energy,energy_after=final)
    if relative_memory is not None and current.relative_memory_config is not None:
        selector_config = current.relative_selector_config
        if selector_config is None:
            raise ValueError('relative-motion memory requires a selector configuration')
        if not selector_config.frozen_values:
            executed_key = (None if relative_selection is None or not relative_selection.eligible
                            or authority != 'proposal' or relative_selection.selected_key is None
                            or issued != relative_selection.selected_action.command
                            else relative_selection.selected_key)
            relative_memory, relative_update = complete_relative_motion_action_transition(relative_memory,
                executed_action_key=executed_key, energy_before=current.organism.energy, energy_after=final,
                config=current.relative_memory_config)
    motion=bodily_motion(current.organism.physical_pose,moved); orientation=None if current.orientation is None else integrate(current.orientation,motion); recovery=None if current.recovery is None else update_recovery(current.recovery,expected_forward=effective[1],issued_turn=issued[0],motion=motion)
    anchor,ret=(None,None) if current.return_state is None else update_anchor(current.anchor,current.return_state,orientation=orientation,transition=current.step_index+1,gain=final-current.organism.energy,used_return=used_return)
    diagnostics = None
    if tracking_update is not None and prediction is not None:
        selected_proposal = (next((item for item in cd.candidate_proposals
                             if item.segment == cd.selected_candidate), None) if cd is not None else None)
        proposed_changed = bool(selected_proposal is not None and selected_proposal.guidance_eligible
                                and selected_proposal.original_action != selected_proposal.proposed_action)
        issued_guidance = authority == 'proposal' and proposed_changed and issued == ordinary
        diagnostics = VisualGuidanceDiagnostics(tracking_update, len(guidance.observations), rejected_ordinals,
                                                prediction, () if cd is None else cd.candidate_proposals,
                                                proposed_changed, issued_guidance, authority, issued,
                                                relative_selection, relative_update,
                                                False if current.relative_selector_config is None else current.relative_selector_config.frozen_values,
                                                None if cd is None else cd.selected_candidate)
    next_state=MovingPreyState(SimulationState(moved,final,instinct),tuple(prey),current.step_index+1,terminal,memory,orientation,recovery,anchor,ret,tracking,current.tracking_config,diagnostics,relative_memory,current.relative_memory_config,current.relative_selector_config)
    o=ObserverTransition(current.step_index,issued,effective,config.static_config.metabolic_cost,offered,absorbed,final,tuple(consumed),terminal,(moved.x-current.organism.physical_pose.x,moved.y-current.organism.physical_pose.y),rom_action=None if cd is None else cd.rom_decision.action,selection_source=None if cd is None else cd.selection_source,candidate_scores=() if cd is None else cd.candidate_scores,retrieval_hits=0 if cd is None else cd.retrieval_hits,memory_update=update,bodily_motion=motion,motor_authority=authority,proposed_associative_key=None if cd is None else cd.selected_key,ordinary_proposal_action=ordinary)
    return TransitionResult(next_state,observe(next_state,config),o,decision)
