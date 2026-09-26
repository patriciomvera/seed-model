"""Controlled finite-interval checks for standalone EXP-006 external orientation."""

import math

import pytest

from seed_model.instinct import Segment
from seed_model.morphology import PRIMARY_MORPHOLOGY
from seed_model.orientation import OrientationState
from seed_model.visual_orientation import CompactSurfaceObservation, SurfaceSample, reconstruct_surface_sample
from seed_model.visual_tracking import (APPROXIMATELY_STABLE, APPROXIMATELY_STATIONARY, CLOSING,
                                        LEFTWARD, MOVING, RECEDING, RIGHTWARD, VisualTrackingConfig,
                                        new_tracking_state, update_tracking)


CONFIG = VisualTrackingConfig(continuity_distance=0.2, max_surface_speed=3.0,
                              ambiguity_distance=0.1, max_observation_gap=3, track_expiry=5,
                              motion_deadband=0.01, radial_deadband=0.01,
                              bearing_deadband=0.01)


def candidate(point, orientation, transition, ordinal=0, spread=0.0):
    """Controlled surface evidence, not a claim about a sampled object's center."""
    dx, dy = point[0] - orientation.x, point[1] - orientation.y
    c, s = math.cos(orientation.heading_rad), math.sin(orientation.heading_rad)
    body = (c * dx + s * dy, -s * dx + c * dy)
    sample = SurfaceSample("left", 0, math.hypot(*body), (0.0, 0.0), math.atan2(body[1], body[0]),
                           body, point)
    segment = Segment(0, 3, -0.1, 0.1, sample.distance, False)
    return CompactSurfaceObservation(transition, ordinal, segment, (sample,), body, point, spread)


def step(state, observations, orientation, transition):
    return update_tracking(observations=observations, orientation=orientation, transition_index=transition,
                           state=state, config=CONFIG)


def test_first_sight_has_position_but_no_motion_or_rates():
    result = step(new_tracking_state(), (candidate((4.0, 0.0), OrientationState(), 0),), OrientationState(), 0)
    estimate = result.estimate
    assert estimate.observed and estimate.ordinal == 0
    assert estimate.surface_body == pytest.approx((4.0, 0.0))
    assert estimate.surface_velocity_internal is None
    assert estimate.relative_translation_body is None
    assert estimate.range_rate is None and estimate.bearing_rate is None
    assert estimate.motion_state == "unknown"


def test_moving_surface_classifies_left_right_and_toward_away():
    state = step(new_tracking_state(), (candidate((4.0, 0.0), OrientationState(), 0),), OrientationState(), 0).state
    left = step(state, (candidate((3.0, 1.0), OrientationState(), 1),), OrientationState(), 1).estimate
    assert left.motion_state == MOVING
    assert left.radial_relation == CLOSING
    assert left.visual_lateral_relation == LEFTWARD
    state = step(new_tracking_state(), (candidate((3.0, 0.0), OrientationState(), 0),), OrientationState(), 0).state
    right = step(state, (candidate((4.0, -1.0), OrientationState(), 1),), OrientationState(), 1).estimate
    assert right.radial_relation == RECEDING
    assert right.visual_lateral_relation == RIGHTWARD


def test_stationary_surface_with_advancing_or_turning_organism_is_self_compensated():
    state = step(new_tracking_state(), (candidate((5.0, 0.0), OrientationState(), 0),), OrientationState(), 0).state
    advanced = OrientationState(1.0, 0.0, 0.0)
    advance = step(state, (candidate((5.0, 0.0), advanced, 1),), advanced, 1).estimate
    assert advance.motion_state == APPROXIMATELY_STATIONARY
    assert advance.radial_relation == CLOSING
    assert advance.self_velocity_internal == pytest.approx((1.0, 0.0))
    assert advance.relative_translation_body == pytest.approx((-1.0, 0.0))
    state = step(new_tracking_state(), (candidate((5.0, 0.0), OrientationState(), 0),), OrientationState(), 0).state
    turned = OrientationState(0.0, 0.0, math.pi / 2.0)
    turn = step(state, (candidate((5.0, 0.0), turned, 1),), turned, 1).estimate
    assert turn.motion_state == APPROXIMATELY_STATIONARY
    assert turn.visual_lateral_relation == RIGHTWARD


def test_equal_external_translation_preserves_relative_position_but_is_moving():
    first_orientation = OrientationState(0.0, 0.0, 0.0)
    state = step(new_tracking_state(), (candidate((4.0, 0.0), first_orientation, 0),), first_orientation, 0).state
    next_orientation = OrientationState(1.0, 0.0, 0.0)
    estimate = step(state, (candidate((5.0, 0.0), next_orientation, 1),), next_orientation, 1).estimate
    assert estimate.motion_state == MOVING
    assert estimate.relative_translation_body == pytest.approx((0.0, 0.0))
    assert estimate.radial_relation == APPROXIMATELY_STABLE


def test_elapsed_time_and_angular_wrap_use_actual_timestamps():
    state = step(new_tracking_state(), (candidate((-1.0, 0.04), OrientationState(), 2),), OrientationState(), 2).state
    estimate = step(state, (candidate((-1.0, -0.04), OrientationState(), 4),), OrientationState(), 4).estimate
    assert estimate.surface_velocity_internal == pytest.approx((0.0, -0.04))
    assert estimate.bearing_rate == pytest.approx(0.04, abs=2.0e-4)
    assert estimate.visual_lateral_relation == LEFTWARD


def test_reordering_ambiguity_missing_expiry_and_replacement_clear_velocity():
    state = step(new_tracking_state(), (candidate((2.0, 0.0), OrientationState(), 0, ordinal=4),), OrientationState(), 0).state
    matched = step(state, (candidate((2.2, 0.0), OrientationState(), 1, ordinal=9),), OrientationState(), 1)
    assert matched.estimate.correspondence == "matched" and matched.estimate.ordinal == 9
    ambiguous = step(matched.state, (candidate((2.3, 0.0), OrientationState(), 2, 1),
                                  candidate((2.31, 0.0), OrientationState(), 2, 2)), OrientationState(), 2)
    assert ambiguous.estimate.correspondence == "ambiguous" and not ambiguous.estimate.observed
    missing = step(ambiguous.state, (), OrientationState(), 3)
    assert missing.estimate.correspondence == "missing" and missing.estimate.surface_velocity_internal is None
    expired = step(missing.state, (), OrientationState(), 7)
    assert expired.estimate.correspondence == "expired"
    replacement = step(expired.state, (candidate((8.0, 0.0), OrientationState(), 8),), OrientationState(), 8)
    assert replacement.estimate.correspondence == "initialized"
    assert replacement.estimate.surface_velocity_internal is None


def test_unacceptable_current_candidate_replaces_track_without_old_velocity():
    state = step(new_tracking_state(), (candidate((1.0, 0.0), OrientationState(), 0),), OrientationState(), 0).state
    moving = step(state, (candidate((1.5, 0.0), OrientationState(), 1),), OrientationState(), 1).state
    replacement = step(moving, (candidate((10.0, 0.0), OrientationState(), 2),), OrientationState(), 2)
    assert replacement.estimate.correspondence == "replacement"
    assert replacement.estimate.surface_velocity_internal is None
    assert replacement.state.evidence.observation.representative_internal == pytest.approx((10.0, 0.0))


def test_bounded_newborn_reset_and_rejected_timestamps_preserve_state():
    state = new_tracking_state()
    update = step(state, (candidate((2.0, 0.0), OrientationState(), 1),), OrientationState(), 1)
    assert new_tracking_state().evidence is None
    assert new_tracking_state().last_processed_transition is None
    assert update.state.evidence is not None and update.state.last_processed_transition == 1
    before = update.state
    with pytest.raises(ValueError):
        step(before, (candidate((2.0, 0.0), OrientationState(), 1),), OrientationState(), 1)
    assert before == update.state


def test_step1_reconstruction_can_supply_tracking_evidence_without_world_input():
    sample = reconstruct_surface_sample(morphology=PRIMARY_MORPHOLOGY, orientation=OrientationState(),
                                        eye="right", ray_index=37, distance=4.0)
    observation = CompactSurfaceObservation(0, 0, Segment(0, 3, -0.1, 0.1, 4.0, False),
                                             (sample,), sample.surface_body, sample.surface_internal, 0.0)
    result = step(new_tracking_state(), (observation,), OrientationState(), 0)
    assert result.estimate.surface_body == pytest.approx(sample.surface_body)
