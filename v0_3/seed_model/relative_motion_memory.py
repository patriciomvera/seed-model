"""Standalone bounded acquired values for current relative-motion action situations.

This module deliberately does not select or execute actions.  It accepts only a current compact
surface observation, its matched tracking/prediction evidence, energy, and an exact legal motor
command.  Completed energy differences supply the same normalized delayed credit arithmetic as
the first associative representation.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable, Optional, Tuple

from .associative_memory import AssociationEntry, AssociationKey, MemoryUpdate, TraceOccurrence
from .instinct import FORWARD_SUPPORT, TURN_SUPPORT_DEG
from .visual_orientation import CompactSurfaceObservation
from .visual_prediction import VisualSurfacePrediction
from .visual_tracking import VisualTrackingUpdate


RELATIVE_MOTION_ACTION_V1 = "relative_motion_action_v1"


@dataclass(frozen=True)
class RelativeMotionActionConfig:
    """Finite encoding and bounded-store settings for ``relative_motion_action_v1``.

    Geometry uses inherited ray-distance units: range is clipped to 0--20 and bearing to
    +/-pi/2.  Translation and range rate use body-lengths per completed transition and clip to
    +/-2; bearing rate uses radians per completed transition and clips to +/-pi/2. Motion fields
    use a symmetric signed-neutral-magnitude encoding: three magnitude bands on either side of a
    neutral measurement-resolution band. The upper saturation boundary belongs to the final band.
    These modest reference limits match the 0--20 ray horizon and tracking's 2 units/transition
    matching bound.  They are engineering defaults, not tuned evaluation parameters.
    """

    capacity: int = 16
    distance_max: float = 20.0
    distance_bins: int = 8
    bearing_bins: int = 12
    width_bins: int = 8
    energy_bins: int = 4
    translation_max: float = 2.0
    range_rate_max: float = 2.0
    bearing_rate_max: float = math.pi / 2.0
    motion_magnitude_bins: int = 3
    translation_neutral_resolution: float = 0.025
    range_rate_neutral_resolution: float = 0.025
    bearing_rate_neutral_resolution: float = math.radians(1.0)
    learning_rate: float = 0.5
    trace_horizon: int = 3
    trace_decay: float = 0.5
    retention_max_age: int = 12

    def __post_init__(self) -> None:
        numeric = (self.distance_max, self.translation_max, self.range_rate_max,
                   self.bearing_rate_max, self.translation_neutral_resolution,
                   self.range_rate_neutral_resolution, self.bearing_rate_neutral_resolution,
                   self.learning_rate, self.trace_decay)
        if not all(math.isfinite(float(value)) for value in numeric):
            raise ValueError("relative-motion configuration values must be finite")
        if min(self.capacity, self.distance_bins, self.bearing_bins, self.width_bins,
               self.energy_bins, self.motion_magnitude_bins, self.trace_horizon) < 1:
            raise ValueError("relative-motion capacity, bins, and trace horizon must be positive")
        if min(self.distance_max, self.translation_max, self.range_rate_max, self.bearing_rate_max) <= 0:
            raise ValueError("relative-motion quantization maxima must be positive")
        if (self.translation_neutral_resolution >= self.translation_max
                or self.range_rate_neutral_resolution >= self.range_rate_max
                or self.bearing_rate_neutral_resolution >= self.bearing_rate_max):
            raise ValueError("relative-motion neutral resolutions must be below their maxima")
        if not 0 < self.learning_rate <= 1 or not 0 < self.trace_decay <= 1:
            raise ValueError("relative-motion learning rate and trace decay must be in (0, 1]")
        if self.retention_max_age < 0:
            raise ValueError("relative-motion retention age must be non-negative")

    def encoding_signature(self) -> Tuple[object, ...]:
        """Stable interpretation identity stored with acquired values, excluding retention policy."""
        return (RELATIVE_MOTION_ACTION_V1, "signed_neutral_magnitude_v1", self.distance_max,
                self.distance_bins, self.bearing_bins, self.width_bins, self.energy_bins,
                self.translation_max, self.range_rate_max, self.bearing_rate_max,
                self.motion_magnitude_bins, self.translation_neutral_resolution,
                self.range_rate_neutral_resolution, self.bearing_rate_neutral_resolution,
                tuple(TURN_SUPPORT_DEG), tuple(FORWARD_SUPPORT))


DEFAULT_RELATIVE_MOTION_ACTION_CONFIG = RelativeMotionActionConfig()


@dataclass(frozen=True)
class RelativeMotionAction:
    """One alternative label and its exact command; zero/zero labels intentionally coalesce."""

    alternative: str
    command: Tuple[float, float]


@dataclass(frozen=True)
class RelativeMotionActionState:
    """Independent immutable acquired state; provenance counters are not key fields."""

    entries: Tuple[AssociationEntry, ...] = ()
    trace: Tuple[TraceOccurrence, ...] = ()
    completed_transitions: int = 0
    query_count: int = 0
    update_count: int = 0
    representation: str = RELATIVE_MOTION_ACTION_V1
    encoding_signature: Tuple[object, ...] = DEFAULT_RELATIVE_MOTION_ACTION_CONFIG.encoding_signature()


def new_relative_motion_action_state(
        config: RelativeMotionActionConfig = DEFAULT_RELATIVE_MOTION_ACTION_CONFIG
        ) -> RelativeMotionActionState:
    """Return an empty acquired state that shares no mutable storage with another lifetime."""
    _validate_config(config)
    return RelativeMotionActionState(encoding_signature=config.encoding_signature())


def _validate_config(config: RelativeMotionActionConfig) -> None:
    if not isinstance(config, RelativeMotionActionConfig):
        raise TypeError("config must be a RelativeMotionActionConfig")


def validate_relative_motion_action_state(state: RelativeMotionActionState,
                                          config: RelativeMotionActionConfig) -> None:
    """Reject an incompatible representation or encoder before any query/update work."""
    _validate_config(config)
    if not isinstance(state, RelativeMotionActionState):
        raise TypeError("state must be a RelativeMotionActionState")
    if state.representation != RELATIVE_MOTION_ACTION_V1:
        raise ValueError("relative-motion state representation is incompatible")
    if state.encoding_signature != config.encoding_signature():
        raise ValueError("relative-motion state encoding configuration is incompatible")


def _quantize(value: float, low: float, high: float, bins: int) -> int:
    if not math.isfinite(float(value)):
        raise ValueError("relative-motion numeric evidence must be finite")
    clipped = min(high, max(low, float(value)))
    return bins - 1 if clipped == high else int((clipped - low) * bins / (high - low))


def _motion_category(value: float, maximum: float, neutral_resolution: float,
                     magnitude_bins: int) -> int:
    """Encode signed motion in ascending order: negative, neutral, then positive.

    Values in ``[-resolution, resolution]`` are observed rest. Outside that interval, the
    absolute magnitude is binned over ``(resolution, maximum]`` and clipped at ``maximum``.
    With three magnitude bins this yields seven categories: far-negative through far-positive.
    """
    if not math.isfinite(float(value)):
        raise ValueError("relative-motion numeric evidence must be finite")
    magnitude = abs(float(value))
    if magnitude <= neutral_resolution:
        return magnitude_bins
    magnitude = min(maximum, magnitude)
    index = min(magnitude_bins - 1, int((magnitude - neutral_resolution) * magnitude_bins
                                        / (maximum - neutral_resolution)))
    return magnitude_bins - 1 - index if value < 0.0 else magnitude_bins + 1 + index


def _command_fields(action: RelativeMotionAction) -> Tuple[int, int, int]:
    if not isinstance(action, RelativeMotionAction):
        raise TypeError("action must be a RelativeMotionAction")
    if action.alternative not in ("approach", "reorientation", "wait"):
        raise ValueError("action alternative must be approach, reorientation, or wait")
    if not isinstance(action.command, tuple) or len(action.command) != 2:
        raise ValueError("action command must be an exact (turn_rad, forward) pair")
    turn, forward = (float(value) for value in action.command)
    supports = tuple(math.radians(value) for value in TURN_SUPPORT_DEG)
    try:
        turn_index = supports.index(turn)
    except ValueError as exc:
        raise ValueError("action turn must be an inherited legal discrete command") from exc
    allowed_forward = (0.0,) + tuple(float(value) for value in FORWARD_SUPPORT)
    try:
        forward_index = allowed_forward.index(forward)
    except ValueError as exc:
        raise ValueError("action forward must be an inherited legal discrete command or zero") from exc
    if action.alternative == "approach" and forward == 0.0:
        raise ValueError("approach must use positive inherited forward support")
    if action.alternative == "reorientation" and forward != 0.0:
        raise ValueError("reorientation must use zero forward")
    if action.alternative == "wait" and (turn != 0.0 or forward != 0.0):
        raise ValueError("wait must use the zero-turn, zero-forward command")
    # Physical command category; zero/zero reorientation and wait deliberately have one encoding.
    category = 0 if forward > 0.0 else 1 if turn != 0.0 else 2
    return category, turn_index, forward_index


def _validate_current(candidate: CompactSurfaceObservation, tracking: VisualTrackingUpdate,
                      prediction: Optional[VisualSurfacePrediction]
                      ) -> Tuple[int, int, int, Optional[Tuple[float, float]], Optional[float], Optional[float]]:
    if not isinstance(candidate, CompactSurfaceObservation):
        raise TypeError("candidate must be a CompactSurfaceObservation")
    if not isinstance(tracking, VisualTrackingUpdate):
        raise TypeError("tracking must be a VisualTrackingUpdate")
    estimate, state = tracking.estimate, tracking.state
    current = state.evidence.observation if state.evidence is not None else None
    correspondence_categories = {"initialized": 0, "matched": 1, "replacement": 2,
                                 "missing": 3, "ambiguous": 4, "expired": 5}
    if estimate.correspondence not in correspondence_categories:
        raise ValueError("tracking correspondence is not current eligible evidence")
    if estimate.observed:
        if (current is None or estimate.current_evidence_transition != candidate.transition_index
                or current.transition_index != candidate.transition_index or current.ordinal != candidate.ordinal
                or current != candidate or estimate.ordinal != candidate.ordinal
                or estimate.surface_body != candidate.representative_body):
            raise ValueError("candidate and tracking evidence must refer to the same current observation")
    elif state.last_processed_transition != candidate.transition_index:
        raise ValueError("unavailable tracking must be processed at the candidate current observation")
    prediction_category = 0
    if prediction is not None:
        if not isinstance(prediction, VisualSurfacePrediction):
            raise TypeError("prediction must be a VisualSurfacePrediction or None")
        if prediction.available and (prediction.ordinal != candidate.ordinal
                                     or prediction.issue_transition != candidate.transition_index):
            raise ValueError("prediction does not refer to the current candidate observation")
        prediction_category = 2 if prediction.available else 1
    if estimate.correspondence != "matched":
        return correspondence_categories[estimate.correspondence], prediction_category, 0, None, None, None
    values = (estimate.relative_translation_body, estimate.range_rate, estimate.bearing_rate)
    if any(value is None for value in values):
        raise ValueError("matched tracking must supply complete relative-motion estimates")
    translation = tuple(float(value) for value in estimate.relative_translation_body)  # type: ignore[arg-type]
    if len(translation) != 2 or not all(math.isfinite(value) for value in translation):
        raise ValueError("relative translation must be a finite body-frame pair")
    rates = (float(estimate.range_rate), float(estimate.bearing_rate))
    if not all(math.isfinite(value) for value in rates):
        raise ValueError("relative-motion rates must be finite")
    return correspondence_categories[estimate.correspondence], prediction_category, 1, translation, rates[0], rates[1]


def relative_motion_action_key(*, candidate: CompactSurfaceObservation, tracking: VisualTrackingUpdate,
                               prediction: Optional[VisualSurfacePrediction], energy: float,
                               action: RelativeMotionAction,
                               config: RelativeMotionActionConfig = DEFAULT_RELATIVE_MOTION_ACTION_CONFIG
                               ) -> AssociationKey:
    """Construct a versioned key from one validated current local candidate/action situation.

    Field order is geometry (bearing, range, width), tracking correspondence, prediction
    availability, motion availability, translation-x/y, range rate, bearing rate, energy, then
    physical action category and exact turn/forward support indices.  Motion numeric fields use
    zero placeholders only while the explicit motion-availability field is zero; thus unknown
    never aliases observed zero motion.
    """
    _validate_config(config)
    correspondence, prediction_availability, motion_available, translation, range_rate, bearing_rate = _validate_current(
        candidate, tracking, prediction)
    category, turn_index, forward_index = _command_fields(action)
    segment = candidate.segment
    geometry = (_quantize(segment.center_bearing_rad, -math.pi / 2, math.pi / 2, config.bearing_bins),
                _quantize(segment.min_distance, 0.0, config.distance_max, config.distance_bins),
                _quantize(segment.width_rad, 0.0, math.pi, config.width_bins))
    if motion_available:
        assert translation is not None and range_rate is not None and bearing_rate is not None
        motion = (_motion_category(translation[0], config.translation_max,
                                   config.translation_neutral_resolution, config.motion_magnitude_bins),
                  _motion_category(translation[1], config.translation_max,
                                   config.translation_neutral_resolution, config.motion_magnitude_bins),
                  _motion_category(range_rate, config.range_rate_max,
                                   config.range_rate_neutral_resolution, config.motion_magnitude_bins),
                  _motion_category(bearing_rate, config.bearing_rate_max,
                                   config.bearing_rate_neutral_resolution, config.motion_magnitude_bins))
    else:
        motion = (0, 0, 0, 0)
    return geometry + (correspondence, prediction_availability, motion_available) + motion + (
        _quantize(energy, 0.0, 1.0, config.energy_bins), category, turn_index, forward_index)


def relative_motion_action_score(state: RelativeMotionActionState, key: AssociationKey,
                                 config: RelativeMotionActionConfig = DEFAULT_RELATIVE_MOTION_ACTION_CONFIG
                                 ) -> Tuple[float, RelativeMotionActionState]:
    """Retrieve without refreshing retention; expired entries remain neutral until completion."""
    validate_relative_motion_action_state(state, config)
    entry = next((item for item in state.entries if item.key == key), None)
    expired = entry is None or state.completed_transitions - entry.last_update_transition > config.retention_max_age
    return (0.0 if expired else float(entry.value), RelativeMotionActionState(
        entries=state.entries, trace=state.trace, completed_transitions=state.completed_transitions,
        query_count=state.query_count + 1, update_count=state.update_count,
        representation=state.representation, encoding_signature=state.encoding_signature))


def _retained(entries: Iterable[AssociationEntry], transition: int, config: RelativeMotionActionConfig
              ) -> Tuple[AssociationEntry, ...]:
    return tuple(entry for entry in entries if transition - entry.last_update_transition <= config.retention_max_age)


def complete_relative_motion_action_transition(
        state: RelativeMotionActionState, *, executed_action_key: Optional[AssociationKey],
        energy_before: float, energy_after: float,
        config: RelativeMotionActionConfig = DEFAULT_RELATIVE_MOTION_ACTION_CONFIG
        ) -> Tuple[RelativeMotionActionState, MemoryUpdate]:
    """Age, forget, and credit only an optionally supplied actually executed eligible key."""
    validate_relative_motion_action_state(state, config)
    transition = state.completed_transitions + 1
    trace = [TraceOccurrence(item.key, item.age + 1) for item in state.trace
             if item.age + 1 < config.trace_horizon]
    if executed_action_key is not None:
        trace.append(TraceOccurrence(executed_action_key, 0))
    weights: dict[AssociationKey, float] = {}
    for item in trace:
        weights[item.key] = weights.get(item.key, 0.0) + config.trace_decay ** item.age
    total = sum(weights.values())
    fractions = {key: weight / total for key, weight in weights.items()} if total else {}
    by_key = {item.key: item for item in _retained(state.entries, transition, config)}
    evicted = None
    reward = float(energy_after) - float(energy_before)
    for key in sorted(fractions):
        prior = by_key.get(key)
        if prior is None and len(by_key) >= config.capacity:
            victim = min(by_key.values(), key=lambda entry: (entry.last_update_transition, entry.key))
            del by_key[victim.key]
            evicted = victim.key
        previous = 0.0 if prior is None else prior.value
        by_key[key] = AssociationEntry(key, previous + config.learning_rate * fractions[key] * (reward - previous), transition)
    next_state = RelativeMotionActionState(entries=tuple(sorted(by_key.values(), key=lambda entry: entry.key)),
        trace=tuple(trace), completed_transitions=transition, query_count=state.query_count,
        update_count=state.update_count + (1 if fractions else 0), representation=state.representation,
        encoding_signature=state.encoding_signature)
    return next_state, MemoryUpdate(reward, tuple(sorted(fractions)),
                                    tuple(fractions[key] for key in sorted(fractions)), evicted)


__all__ = ["RELATIVE_MOTION_ACTION_V1", "RelativeMotionActionConfig",
           "DEFAULT_RELATIVE_MOTION_ACTION_CONFIG", "RelativeMotionAction",
           "RelativeMotionActionState", "new_relative_motion_action_state",
           "validate_relative_motion_action_state", "relative_motion_action_key",
           "relative_motion_action_score", "complete_relative_motion_action_transition"]
