"""Opt-in predictive bearing guidance for currently visible compact candidates.

This adapter has no tracking lifecycle or motor authority. It validates one complete current
tracking update against current reconstructed observations, then refines one inherited approach
proposal. Segment ordinals are deliberately never used as controller candidate indexes.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional, Sequence, Tuple

import numpy as np

from .instinct import Segment, _directed_action
from .orientation import wrap_angle
from .visual_orientation import CompactSurfaceObservation
from .visual_prediction import predict_one_step
from .visual_tracking import VisualTrackingUpdate


# Floating-point no-op threshold only; motor support quantization remains inherited.
ANGULAR_CORRECTION_TOLERANCE_RAD = 1.0e-12


@dataclass(frozen=True)
class VisualGuidanceInput:
    """Current reconstruction plus the tracking update made from it at this transition."""

    update: VisualTrackingUpdate
    observations: Tuple[CompactSurfaceObservation, ...]
    expected_transition_index: int


@dataclass(frozen=True)
class GuidanceProposal:
    """A validated candidate-specific proposal; it carries no persistent identity."""

    segment: Segment
    original_action: Tuple[float, float]
    guided_action: Tuple[float, float]
    observed_surface_bearing: float
    predicted_bearing: float
    lead_correction: float


def _finite_pair(value: object, name: str) -> None:
    if not isinstance(value, tuple) or len(value) != 2 or not all(math.isfinite(float(x)) for x in value):
        raise ValueError(f"{name} must be a finite coordinate pair")


def _validate_current(guidance: VisualGuidanceInput, candidates: Sequence[Segment],
                      ray_profiles: Sequence[np.ndarray]) -> Optional[CompactSurfaceObservation]:
    if not isinstance(guidance, VisualGuidanceInput):
        raise TypeError("guidance must be a VisualGuidanceInput")
    transition = guidance.expected_transition_index
    if isinstance(transition, bool) or not isinstance(transition, int) or transition < 0:
        raise ValueError("guidance expected_transition_index must be a non-negative integer")
    if not isinstance(guidance.update, VisualTrackingUpdate):
        raise TypeError("guidance update must be a VisualTrackingUpdate")
    estimate, state = guidance.update.estimate, guidance.update.state
    evidence = state.evidence
    if state.last_processed_transition != transition:
        raise ValueError("guidance processing timestamps do not match the expected current transition")
    observations = tuple(guidance.observations)
    for observation in observations:
        if not isinstance(observation, CompactSurfaceObservation):
            raise TypeError("guidance observations must be CompactSurfaceObservation records")
        if observation.transition_index != transition:
            raise ValueError("guidance observations must belong to the expected current transition")
    if evidence is None:
        return None  # Missing or initialized tracking is a normal fallback.
    # These current envelopes intentionally retain older bounded evidence. They have no current
    # correspondence and must fall back normally rather than treating that retained record as stale.
    if not estimate.observed and estimate.correspondence in ("missing", "ambiguous"):
        return None
    if (estimate.current_evidence_transition != transition
            or evidence.observation.transition_index != transition):
        raise ValueError("guidance tracking timestamps do not match the expected current transition")
    current = evidence.observation
    if current not in observations:
        raise ValueError("guidance retained evidence is not present in the current reconstruction")
    if estimate.observed and (estimate.ordinal != current.ordinal
                              or estimate.surface_body != current.representative_body):
        raise ValueError("guidance estimate and retained current evidence disagree")
    _finite_pair(current.representative_body, "guidance observed representative")
    _finite_pair(current.representative_internal, "guidance observed internal representative")
    if not math.isfinite(float(current.spread)):
        raise ValueError("guidance observation spread must be finite")
    # Structural segment equality establishes current inherited segmentation; ordinal is not used.
    if current.segment not in candidates:
        raise ValueError("guidance retained segment does not correspond to a current compact candidate")
    if len(ray_profiles) != 2:
        raise ValueError("guidance requires the current ordered binocular ray profiles")
    profiles = tuple(np.asarray(profile, dtype=float).reshape(-1) for profile in ray_profiles)
    for sample in current.samples:
        eye_index = 0 if sample.eye == "left" else 1 if sample.eye == "right" else None
        if eye_index is None or not 0 <= sample.ray_index < profiles[eye_index].size:
            raise ValueError("guidance sample provenance is outside the current ray observation")
        if not math.isfinite(float(sample.distance)) or sample.distance != float(profiles[eye_index][sample.ray_index]):
            raise ValueError("guidance sample provenance does not match the current ray observation")
    return current


def validate_current_candidate(*, guidance: VisualGuidanceInput, candidate: CompactSurfaceObservation,
                               ray_profiles: Sequence[np.ndarray]) -> Optional[CompactSurfaceObservation]:
    """Validate one caller-selected current candidate using the shared guidance boundary.

    ``None`` is an ordinary unavailable correspondence fallback. A different or stale candidate
    is malformed evidence and raises before any caller can consume RNG.
    """
    if not isinstance(candidate, CompactSurfaceObservation):
        raise TypeError("guidance candidate must be a CompactSurfaceObservation")
    current = _validate_current(guidance, (candidate.segment,), ray_profiles)
    if current is not None and current != candidate:
        raise ValueError("guidance candidate does not match retained current evidence")
    return current


def proposal_for_current_candidate(*, guidance: VisualGuidanceInput,
                                   candidates: Sequence[Segment], ray_profiles: Sequence[np.ndarray]
                                   ) -> Optional[GuidanceProposal]:
    """Return one motion-only bearing correction or ``None`` for ordinary fallback.

    The observed sampled-surface bearing supplies only angular lead. That lead is added to the
    segment centre, retaining the ROM's segment-based approach convention and discrete mapping.
    """
    current = _validate_current(guidance, candidates, ray_profiles)
    if current is None:
        return None
    estimate = guidance.update.estimate
    if (not estimate.observed or estimate.correspondence != "matched"
            or estimate.surface_velocity_internal is None):
        return None
    _finite_pair(estimate.surface_velocity_internal, "guidance surface velocity")
    if tuple(float(v) for v in estimate.surface_velocity_internal) == (0.0, 0.0):
        return None
    prediction = predict_one_step(update=guidance.update)
    if not prediction.available:
        return None
    if (prediction.issue_transition != guidance.expected_transition_index
            or prediction.ordinal != current.ordinal):
        raise ValueError("guidance prediction does not refer to the current retained evidence")
    if prediction.predicted_bearing is None:
        return None
    if not math.isfinite(float(prediction.predicted_bearing)):
        raise ValueError("guidance predicted bearing must be finite")
    observed = math.atan2(float(current.representative_body[1]), float(current.representative_body[0]))
    correction = wrap_angle(float(prediction.predicted_bearing) - observed)
    original = _directed_action(current.segment.center_bearing_rad)
    guided = (original if abs(correction) <= ANGULAR_CORRECTION_TOLERANCE_RAD else
              _directed_action(wrap_angle(current.segment.center_bearing_rad + correction)))
    return GuidanceProposal(current.segment, original, guided, observed,
                            float(prediction.predicted_bearing), float(correction))


__all__ = ["ANGULAR_CORRECTION_TOLERANCE_RAD", "VisualGuidanceInput", "GuidanceProposal",
           "validate_current_candidate", "proposal_for_current_candidate"]
