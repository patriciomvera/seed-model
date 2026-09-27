"""One-step constant-velocity surface prediction for proposed EXP-006 work.

This installed, read-only operation consumes one complete tracking update. It does not choose an
action, predict an organism's future pose, learn from error, or retain prediction history.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional, Tuple

from .visual_tracking import VisualTrackingUpdate


@dataclass(frozen=True)
class VisualPredictionConfig:
    """The reference lead is exactly one completed transition; no longer horizon is supported."""

    maximum_lead_transitions: int = 1
    minimum_range: float = 1.0e-9

    def __post_init__(self) -> None:
        if self.maximum_lead_transitions != 1:
            raise ValueError("this predictor supports exactly a one-transition maximum lead")
        if self.minimum_range < 0.0 or not math.isfinite(self.minimum_range):
            raise ValueError("minimum_range must be finite and non-negative")


DEFAULT_VISUAL_PREDICTION_CONFIG = VisualPredictionConfig()


@dataclass(frozen=True)
class VisualSurfacePrediction:
    """An immutable one-step sampled-surface forecast or an explicit unavailable result.

    ``future_surface_in_current_body`` is relative to the current body pose only. It is not a
    future-relative location after an action or an interception solution.
    """

    available: bool
    reason: Optional[str]
    predicted_surface_internal: Optional[Tuple[float, float]]
    future_surface_in_current_body: Optional[Tuple[float, float]]
    predicted_range: Optional[float]
    predicted_bearing: Optional[float]
    source_previous_transition: Optional[int]
    issue_transition: Optional[int]
    target_transition: Optional[int]
    ordinal: Optional[int]
    track_started_transition: Optional[int]
    velocity_internal: Optional[Tuple[float, float]]


def _unavailable(update: VisualTrackingUpdate, reason: str) -> VisualSurfacePrediction:
    estimate = update.estimate
    return VisualSurfacePrediction(False, reason, None, None, None, None,
                                   estimate.previous_evidence_transition,
                                   estimate.current_evidence_transition, None,
                                   estimate.ordinal, update.state.track_started_transition, None)


def predict_one_step(*, update: VisualTrackingUpdate, lead_transitions: int = 1,
                     config: VisualPredictionConfig = DEFAULT_VISUAL_PREDICTION_CONFIG
                     ) -> VisualSurfacePrediction:
    """Predict one observation time ahead from a current, uniquely matched surface estimate."""
    if not isinstance(update, VisualTrackingUpdate):
        raise TypeError("update must be a VisualTrackingUpdate")
    if not isinstance(config, VisualPredictionConfig):
        raise TypeError("config must be a VisualPredictionConfig")
    if isinstance(lead_transitions, bool) or not isinstance(lead_transitions, int):
        raise TypeError("lead_transitions must be an integer")
    if lead_transitions != 1 or lead_transitions > config.maximum_lead_transitions:
        raise ValueError("only a one-transition lead is supported")
    estimate, state = update.estimate, update.state
    if not estimate.observed:
        return _unavailable(update, estimate.correspondence)
    if estimate.correspondence != "matched":
        return _unavailable(update, estimate.correspondence)
    if estimate.surface_velocity_internal is None:
        return _unavailable(update, "unavailable_velocity")
    evidence = state.evidence
    if evidence is None:
        raise ValueError("matched prediction requires retained current evidence")
    observation = evidence.observation
    if (estimate.current_evidence_transition != observation.transition_index
            or state.last_processed_transition != observation.transition_index
            or estimate.ordinal != observation.ordinal
            or estimate.surface_body != observation.representative_body):
        raise ValueError("tracking update has inconsistent current evidence")
    velocity = tuple(float(value) for value in estimate.surface_velocity_internal)
    if not all(math.isfinite(value) for value in velocity):
        raise ValueError("surface velocity must be finite")
    current = tuple(float(value) for value in observation.representative_internal)
    if not all(math.isfinite(value) for value in current):
        raise ValueError("current surface representative must be finite")
    predicted = (current[0] + velocity[0] * lead_transitions,
                 current[1] + velocity[1] * lead_transitions)
    orientation = evidence.orientation
    dx, dy = predicted[0] - orientation.x, predicted[1] - orientation.y
    c, s = math.cos(orientation.heading_rad), math.sin(orientation.heading_rad)
    current_body = (c * dx + s * dy, -s * dx + c * dy)
    predicted_range = math.hypot(*current_body)
    predicted_bearing = (None if predicted_range <= config.minimum_range
                         else math.atan2(current_body[1], current_body[0]))
    return VisualSurfacePrediction(True, None, predicted, current_body, predicted_range,
                                   predicted_bearing, estimate.previous_evidence_transition,
                                   observation.transition_index, observation.transition_index + 1,
                                   observation.ordinal, state.track_started_transition, velocity)


__all__ = ["VisualPredictionConfig", "DEFAULT_VISUAL_PREDICTION_CONFIG",
           "VisualSurfacePrediction", "predict_one_step"]
