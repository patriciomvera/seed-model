"""Focused deterministic checks for EXP-006 one-step surface prediction."""

import math
from dataclasses import replace

import pytest

from seed_model.instinct import Segment
from seed_model.orientation import OrientationState
from seed_model.visual_orientation import CompactSurfaceObservation, SurfaceSample
from seed_model.visual_prediction import VisualPredictionConfig, predict_one_step
from seed_model.visual_tracking import VisualTrackingConfig, new_tracking_state, update_tracking


TRACKING = VisualTrackingConfig(continuity_distance=0.1, max_surface_speed=4.0,
                                ambiguity_distance=0.05, max_observation_gap=3, track_expiry=5,
                                motion_deadband=0.05)


def candidate(point, orientation, transition, ordinal=0):
    dx, dy = point[0] - orientation.x, point[1] - orientation.y
    c, s = math.cos(orientation.heading_rad), math.sin(orientation.heading_rad)
    body = (c * dx + s * dy, -s * dx + c * dy)
    sample = SurfaceSample("left", 0, math.hypot(*body), (0.0, 0.0), math.atan2(body[1], body[0]),
                           body, point)
    return CompactSurfaceObservation(transition, ordinal, Segment(0, 3, -0.1, 0.1, sample.distance, False),
                                     (sample,), body, point, 0.0)


def tracking_update(first, second, first_orientation=OrientationState(), second_orientation=OrientationState(),
                    first_transition=0, second_transition=1):
    initial = update_tracking(observations=(candidate(first, first_orientation, first_transition),),
                              orientation=first_orientation, transition_index=first_transition,
                              state=new_tracking_state(), config=TRACKING)
    return update_tracking(observations=(candidate(second, second_orientation, second_transition),),
                           orientation=second_orientation, transition_index=second_transition,
                           state=initial.state, config=TRACKING)


def test_exact_one_step_extrapolation_timestamps_and_no_mutation():
    update = tracking_update((1.0, 0.0), (2.0, 0.0))
    before = update
    prediction = predict_one_step(update=update)
    assert prediction.available and prediction.predicted_surface_internal == pytest.approx((3.0, 0.0))
    assert prediction.source_previous_transition == 0
    assert prediction.issue_transition == 1 and prediction.target_transition == 2
    assert prediction.velocity_internal == pytest.approx((1.0, 0.0))
    assert update == before


def test_zero_and_sub_deadband_numeric_velocities_remain_predictive():
    zero = predict_one_step(update=tracking_update((2.0, 0.0), (2.0, 0.0)))
    assert zero.available and zero.predicted_surface_internal == pytest.approx((2.0, 0.0))
    small_update = tracking_update((2.0, 0.0), (2.01, 0.0))
    assert small_update.estimate.motion_state == "approximately_stationary"
    small = predict_one_step(update=small_update)
    assert small.available and small.predicted_surface_internal == pytest.approx((2.02, 0.0))


def test_current_body_coordinates_use_current_orientation_not_future_self_motion():
    orientation = OrientationState(1.0, 2.0, math.pi / 2.0)
    update = tracking_update((3.0, 5.0), (4.0, 5.0), OrientationState(1.0, 2.0, math.pi / 2.0), orientation)
    prediction = predict_one_step(update=update)
    assert prediction.predicted_surface_internal == pytest.approx((5.0, 5.0))
    assert prediction.future_surface_in_current_body == pytest.approx((3.0, -4.0))
    assert prediction.predicted_range == pytest.approx(5.0)


def test_initialized_replaced_missing_and_ambiguous_updates_are_unavailable():
    initial = update_tracking(observations=(candidate((1.0, 0.0), OrientationState(), 0),),
                              orientation=OrientationState(), transition_index=0,
                              state=new_tracking_state(), config=TRACKING)
    assert not predict_one_step(update=initial).available
    replaced = update_tracking(observations=(candidate((10.0, 0.0), OrientationState(), 1),),
                               orientation=OrientationState(), transition_index=1,
                               state=initial.state, config=TRACKING)
    assert predict_one_step(update=replaced).reason == "replacement"
    missing = update_tracking(observations=(), orientation=OrientationState(), transition_index=2,
                              state=replaced.state, config=TRACKING)
    assert predict_one_step(update=missing).reason == "missing"
    base = tracking_update((1.0, 0.0), (1.1, 0.0))
    ambiguous = update_tracking(observations=(candidate((1.2, 0.0), OrientationState(), 2, 0),
                                             candidate((1.21, 0.0), OrientationState(), 2, 1)),
                                orientation=OrientationState(), transition_index=2,
                                state=base.state, config=TRACKING)
    assert predict_one_step(update=ambiguous).reason == "ambiguous"


def test_invalid_lead_and_inconsistent_evidence_are_rejected():
    update = tracking_update((1.0, 0.0), (2.0, 0.0))
    with pytest.raises(ValueError):
        predict_one_step(update=update, lead_transitions=0)
    with pytest.raises(ValueError):
        predict_one_step(update=replace(update, estimate=replace(update.estimate, ordinal=99)))
    with pytest.raises(ValueError):
        VisualPredictionConfig(maximum_lead_transitions=2)


def test_forecast_is_created_before_later_controlled_observation_arrives():
    at_one = tracking_update((1.0, 0.0), (2.0, 0.0))
    forecast = predict_one_step(update=at_one)
    later = update_tracking(observations=(candidate((3.0, 0.0), OrientationState(), 2),),
                            orientation=OrientationState(), transition_index=2,
                            state=at_one.state, config=TRACKING)
    assert forecast.available
    assert forecast.predicted_surface_internal == pytest.approx(
        later.state.evidence.observation.representative_internal)
