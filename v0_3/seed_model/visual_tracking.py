"""Bounded egocentric external-orientation estimates for proposed EXP-006 work.

The module matches only current compact-surface observations against one retained prior
observation. It has no world, physical pose, object identity, prediction, calibration, or motor
authority. Its finite-interval outputs describe sampled surfaces, not object centers or labels.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional, Sequence, Tuple

from .orientation import OrientationState, wrap_angle
from .visual_orientation import CompactSurfaceObservation


UNKNOWN = "unknown"
APPROXIMATELY_STATIONARY = "approximately_stationary"
MOVING = "moving"
CLOSING = "closing"
APPROXIMATELY_STABLE = "approximately_stable"
RECEDING = "receding"
LEFTWARD = "leftward"
RIGHTWARD = "rightward"


@dataclass(frozen=True)
class VisualTrackingConfig:
    """Finite provisional engineering settings; units are inherited world units/transitions.

    ``continuity_distance`` and ``max_surface_speed`` bound matching in the internal frame.
    ``ambiguity_distance`` declares when two acceptable spatial scores are too close to claim
    correspondence. ``max_observation_gap`` limits a velocity interval; ``track_expiry`` limits
    retained evidence after a miss. Patch spread only expands the consistency gate; it is not a
    calibrated error bound or identity probability. Deadbands classify finite-interval rates.
    """

    continuity_distance: float = 0.25
    max_surface_speed: float = 2.0
    ambiguity_distance: float = 0.05
    max_observation_gap: int = 4
    track_expiry: int = 8
    max_patch_spread: float = 2.0
    motion_deadband: float = 0.05
    radial_deadband: float = 0.05
    bearing_deadband: float = math.radians(2.0)
    minimum_range: float = 1.0e-9

    def __post_init__(self) -> None:
        if (self.continuity_distance < 0.0 or self.max_surface_speed <= 0.0
                or self.ambiguity_distance < 0.0 or self.max_patch_spread < 0.0):
            raise ValueError("tracking distance and speed bounds must be non-negative, with positive speed")
        if self.max_observation_gap < 1 or self.track_expiry < self.max_observation_gap:
            raise ValueError("observation gap must be positive and no greater than track expiry")
        if min(self.motion_deadband, self.radial_deadband, self.bearing_deadband, self.minimum_range) < 0.0:
            raise ValueError("tracking deadbands and minimum range must be non-negative")


DEFAULT_VISUAL_TRACKING_CONFIG = VisualTrackingConfig()


@dataclass(frozen=True)
class TrackEvidence:
    """One retained current-observation summary and its already-integrated self state."""

    observation: CompactSurfaceObservation
    orientation: OrientationState
    range: float
    bearing: Optional[float]


@dataclass(frozen=True)
class VisualTrackingState:
    """Bounded, newborn-empty state: one prior observation and one processed timestamp."""

    evidence: Optional[TrackEvidence] = None
    track_started_transition: Optional[int] = None
    last_processed_transition: Optional[int] = None


@dataclass(frozen=True)
class ExternalOrientationEstimate:
    """A current finite-interval estimate; unavailable fields are explicitly ``None``.

    ``surface_velocity_internal`` is external sampled-surface movement in the newborn-relative
    frame. ``relative_translation_body`` is ``rotate(-heading, v_surface - v_self)`` and is not
    a full derivative in the rotating body frame. ``bearing_rate`` includes own rotation.
    """

    observed: bool
    ordinal: Optional[int]
    surface_body: Optional[Tuple[float, float]]
    range: Optional[float]
    bearing: Optional[float]
    surface_velocity_internal: Optional[Tuple[float, float]]
    self_velocity_internal: Optional[Tuple[float, float]]
    relative_translation_body: Optional[Tuple[float, float]]
    range_rate: Optional[float]
    bearing_rate: Optional[float]
    motion_state: str
    radial_relation: str
    visual_lateral_relation: str
    previous_evidence_transition: Optional[int]
    current_evidence_transition: Optional[int]
    track_age: Optional[int]
    missing_age: Optional[int]
    correspondence: str
    valid: bool


@dataclass(frozen=True)
class VisualTrackingUpdate:
    state: VisualTrackingState
    estimate: ExternalOrientationEstimate


def new_tracking_state() -> VisualTrackingState:
    """Return empty independent newborn tracking state."""
    return VisualTrackingState()


def _validate_orientation(orientation: OrientationState) -> None:
    if not isinstance(orientation, OrientationState):
        raise TypeError("orientation must be an OrientationState")
    if not all(math.isfinite(float(value)) for value in (orientation.x, orientation.y, orientation.heading_rad)):
        raise ValueError("orientation coordinates and heading must be finite")


def _geometry(observation: CompactSurfaceObservation, config: VisualTrackingConfig) -> tuple[float, Optional[float]]:
    x, y = observation.representative_body
    ix, iy = observation.representative_internal
    if not (math.isfinite(float(x)) and math.isfinite(float(y)) and math.isfinite(float(ix))
            and math.isfinite(float(iy)) and math.isfinite(float(observation.spread))):
        raise ValueError("observation geometry must be finite")
    if observation.spread < 0.0 or observation.spread > config.max_patch_spread:
        raise ValueError("observation patch spread is outside the configured tracking bound")
    distance = math.hypot(x, y)
    return distance, (None if distance <= config.minimum_range else math.atan2(y, x))


def _validate_observations(observations: Sequence[CompactSurfaceObservation], transition_index: int,
                           config: VisualTrackingConfig) -> tuple[CompactSurfaceObservation, ...]:
    result = tuple(observations)
    seen = set()
    for observation in result:
        if not isinstance(observation, CompactSurfaceObservation):
            raise TypeError("observations must contain CompactSurfaceObservation records")
        if observation.transition_index != transition_index:
            raise ValueError("every observation timestamp must equal transition_index")
        if isinstance(observation.ordinal, bool) or not isinstance(observation.ordinal, int) or observation.ordinal < 0:
            raise ValueError("current observation ordinals must be non-negative integers")
        if observation.ordinal in seen:
            raise ValueError("current observation ordinals must be unique")
        seen.add(observation.ordinal)
        _geometry(observation, config)
    return result


def _empty(*, correspondence: str, transition: int, state: VisualTrackingState,
           missing_age: Optional[int] = None) -> ExternalOrientationEstimate:
    age = None if state.track_started_transition is None else transition - state.track_started_transition
    previous = None if state.evidence is None else state.evidence.observation.transition_index
    return ExternalOrientationEstimate(False, None, None, None, None, None, None, None, None, None,
                                       UNKNOWN, UNKNOWN, UNKNOWN, previous, None, age, missing_age,
                                       correspondence, False)


def _classify(value: float, deadband: float, negative: str, positive: str) -> str:
    if value < -deadband:
        return negative
    if value > deadband:
        return positive
    return APPROXIMATELY_STABLE


def _evidence(observation: CompactSurfaceObservation, orientation: OrientationState,
              config: VisualTrackingConfig) -> TrackEvidence:
    distance, bearing = _geometry(observation, config)
    return TrackEvidence(observation, orientation, distance, bearing)


def _match(previous: TrackEvidence, current: tuple[CompactSurfaceObservation, ...], dt: int,
           config: VisualTrackingConfig) -> tuple[Optional[CompactSurfaceObservation], str]:
    previous_point = previous.observation.representative_internal
    accepted = []
    for observation in current:
        dx = observation.representative_internal[0] - previous_point[0]
        dy = observation.representative_internal[1] - previous_point[1]
        distance = math.hypot(dx, dy)
        gate = (config.continuity_distance + config.max_surface_speed * dt
                + previous.observation.spread + observation.spread)
        if distance <= gate:
            accepted.append((distance, observation.ordinal, observation))
    if not accepted:
        return None, "replacement"
    accepted.sort(key=lambda item: (item[0], item[1]))
    if len(accepted) > 1 and accepted[1][0] - accepted[0][0] <= config.ambiguity_distance:
        return None, "ambiguous"
    return accepted[0][2], "matched"


def update_tracking(*, observations: Sequence[CompactSurfaceObservation], orientation: OrientationState,
                    transition_index: int, state: VisualTrackingState,
                    config: VisualTrackingConfig = DEFAULT_VISUAL_TRACKING_CONFIG) -> VisualTrackingUpdate:
    """Process one strictly later current observation without integrating motion or predicting.

    On a unique match the function compares two actual evidence timestamps. Missing and ambiguous
    updates retain bounded evidence only until expiry and return no fabricated motion measurement.
    A replacement starts a new track and therefore has no inherited velocity.
    """
    if not isinstance(state, VisualTrackingState):
        raise TypeError("state must be a VisualTrackingState")
    if not isinstance(config, VisualTrackingConfig):
        raise TypeError("config must be a VisualTrackingConfig")
    _validate_orientation(orientation)
    if isinstance(transition_index, bool) or not isinstance(transition_index, int) or transition_index < 0:
        raise ValueError("transition_index must be a non-negative integer")
    if state.last_processed_transition is not None and transition_index <= state.last_processed_transition:
        raise ValueError("transition timestamps must be strictly increasing")
    current = _validate_observations(observations, transition_index, config)
    previous = state.evidence
    if previous is None:
        if not current:
            return VisualTrackingUpdate(VisualTrackingState(None, None, transition_index),
                                        _empty(correspondence="missing", transition=transition_index,
                                               state=state, missing_age=None))
        chosen = min(current, key=lambda item: item.ordinal)
        evidence = _evidence(chosen, orientation, config)
        next_state = VisualTrackingState(evidence, transition_index, transition_index)
        estimate = ExternalOrientationEstimate(True, chosen.ordinal, chosen.representative_body,
            evidence.range, evidence.bearing, None, None, None, None, None, UNKNOWN, UNKNOWN, UNKNOWN,
            None, transition_index, 0, 0, "initialized", True)
        return VisualTrackingUpdate(next_state, estimate)

    previous_time = previous.observation.transition_index
    elapsed = transition_index - previous_time
    if elapsed <= 0:
        raise ValueError("retained evidence must precede the current transition")
    if not current:
        if elapsed > config.track_expiry:
            next_state = VisualTrackingState(None, None, transition_index)
            return VisualTrackingUpdate(next_state, _empty(correspondence="expired", transition=transition_index,
                                                            state=state, missing_age=elapsed))
        next_state = VisualTrackingState(previous, state.track_started_transition, transition_index)
        return VisualTrackingUpdate(next_state, _empty(correspondence="missing", transition=transition_index,
                                                        state=state, missing_age=elapsed))

    if elapsed > config.max_observation_gap:
        chosen = min(current, key=lambda item: item.ordinal)
        evidence = _evidence(chosen, orientation, config)
        next_state = VisualTrackingState(evidence, transition_index, transition_index)
        estimate = ExternalOrientationEstimate(True, chosen.ordinal, chosen.representative_body,
            evidence.range, evidence.bearing, None, None, None, None, None, UNKNOWN, UNKNOWN, UNKNOWN,
            previous_time, transition_index, 0, 0, "replacement", True)
        return VisualTrackingUpdate(next_state, estimate)

    chosen, correspondence = _match(previous, current, elapsed, config)
    if correspondence == "ambiguous":
        next_state = VisualTrackingState(previous, state.track_started_transition, transition_index)
        return VisualTrackingUpdate(next_state, _empty(correspondence="ambiguous", transition=transition_index,
                                                        state=state, missing_age=elapsed))
    if correspondence == "replacement":
        chosen = min(current, key=lambda item: item.ordinal)
        evidence = _evidence(chosen, orientation, config)
        next_state = VisualTrackingState(evidence, transition_index, transition_index)
        estimate = ExternalOrientationEstimate(True, chosen.ordinal, chosen.representative_body,
            evidence.range, evidence.bearing, None, None, None, None, None, UNKNOWN, UNKNOWN, UNKNOWN,
            previous_time, transition_index, 0, 0, "replacement", True)
        return VisualTrackingUpdate(next_state, estimate)

    assert chosen is not None
    evidence = _evidence(chosen, orientation, config)
    sx = (chosen.representative_internal[0] - previous.observation.representative_internal[0]) / elapsed
    sy = (chosen.representative_internal[1] - previous.observation.representative_internal[1]) / elapsed
    px = (orientation.x - previous.orientation.x) / elapsed
    py = (orientation.y - previous.orientation.y) / elapsed
    dx, dy = sx - px, sy - py
    c, s = math.cos(orientation.heading_rad), math.sin(orientation.heading_rad)
    relative_body = (c * dx + s * dy, -s * dx + c * dy)
    range_rate = (evidence.range - previous.range) / elapsed
    bearing_rate = (None if evidence.bearing is None or previous.bearing is None
                    else wrap_angle(evidence.bearing - previous.bearing) / elapsed)
    motion = APPROXIMATELY_STATIONARY if math.hypot(sx, sy) <= config.motion_deadband else MOVING
    radial = _classify(range_rate, config.radial_deadband, CLOSING, RECEDING)
    lateral = UNKNOWN if bearing_rate is None else _classify(
        bearing_rate, config.bearing_deadband, RIGHTWARD, LEFTWARD)
    next_state = VisualTrackingState(evidence, state.track_started_transition, transition_index)
    estimate = ExternalOrientationEstimate(True, chosen.ordinal, chosen.representative_body,
        evidence.range, evidence.bearing, (sx, sy), (px, py), relative_body, range_rate, bearing_rate,
        motion, radial, lateral, previous_time, transition_index,
        transition_index - state.track_started_transition, 0, "matched", True)
    return VisualTrackingUpdate(next_state, estimate)


__all__ = ["UNKNOWN", "APPROXIMATELY_STATIONARY", "MOVING", "CLOSING", "APPROXIMATELY_STABLE",
           "RECEDING", "LEFTWARD", "RIGHTWARD", "VisualTrackingConfig",
           "DEFAULT_VISUAL_TRACKING_CONFIG", "TrackEvidence", "VisualTrackingState",
           "ExternalOrientationEstimate", "VisualTrackingUpdate", "new_tracking_state", "update_tracking"]
