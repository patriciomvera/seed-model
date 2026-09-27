"""Focused checks for the standalone relative-motion action-value foundation."""

from __future__ import annotations

import math
from dataclasses import replace

import pytest

from seed_model.instinct import Segment, new_state
from seed_model.associative_memory import AssociativeMemoryConfig, RELATIVE_MOTION_ACTION_V1
from seed_model.memory_controller import AssociativeController
from seed_model.orientation import OrientationState
from seed_model.relative_motion_memory import (
    RelativeMotionAction, RelativeMotionActionConfig, complete_relative_motion_action_transition,
    new_relative_motion_action_state, relative_motion_action_key, relative_motion_action_score,
    validate_relative_motion_action_state,
)
from seed_model.visual_orientation import CompactSurfaceObservation
from seed_model.visual_prediction import predict_one_step
from seed_model.visual_tracking import new_tracking_state, update_tracking


def _observation(transition: int, ordinal: int = 0, *, x: float = 4.0, y: float = 0.0):
    bearing = math.atan2(y, x)
    segment = Segment(10, 14, bearing - .1, bearing + .1, math.hypot(x, y), False)
    return CompactSurfaceObservation(transition, ordinal, segment, (), (x, y), (x, y), .1)


def _matched(*, old=(4.0, 0.0), new=(3.0, .5)):
    first = update_tracking(observations=(_observation(0, x=old[0], y=old[1]),),
                            orientation=OrientationState(), transition_index=0, state=new_tracking_state())
    second = update_tracking(observations=(_observation(1, x=new[0], y=new[1]),),
                             orientation=OrientationState(), transition_index=1, state=first.state)
    return second, _observation(1, x=new[0], y=new[1])


def _approach():
    return RelativeMotionAction("approach", (0.0, .6))


def _key(number: int):
    return (number,) * 15


def test_equivalent_current_evidence_has_stable_key_and_motion_scale_distinguishes_direction():
    update, candidate = _matched()
    prediction = predict_one_step(update=update)
    key = relative_motion_action_key(candidate=candidate, tracking=update, prediction=prediction,
                                     energy=.75, action=_approach())
    repeated = relative_motion_action_key(candidate=candidate, tracking=update, prediction=prediction,
                                          energy=.75, action=_approach())
    receding, receding_candidate = _matched(old=(3.0, .5), new=(4.0, 0.0))
    right, right_candidate = _matched(old=(4.0, -.5), new=(4.0, .5))
    assert key == repeated
    assert key != relative_motion_action_key(candidate=receding_candidate, tracking=receding,
                                             prediction=predict_one_step(update=receding), energy=.75,
                                             action=_approach())
    assert key != relative_motion_action_key(candidate=right_candidate, tracking=right,
                                             prediction=predict_one_step(update=right), energy=.75,
                                             action=_approach())


def test_unknown_motion_never_aliases_observed_zero_and_commands_stay_exact():
    zero, candidate = _matched(old=(4.0, 0.0), new=(4.0, 0.0))
    unknown = update_tracking(observations=(_observation(0),), orientation=OrientationState(),
                              transition_index=0, state=new_tracking_state())
    unknown_candidate = _observation(0)
    zero_key = relative_motion_action_key(candidate=candidate, tracking=zero,
                                          prediction=predict_one_step(update=zero), energy=.5, action=_approach())
    unknown_key = relative_motion_action_key(candidate=unknown_candidate, tracking=unknown,
                                             prediction=None, energy=.5, action=_approach())
    assert zero_key != unknown_key
    prior = update_tracking(observations=(_observation(0),), orientation=OrientationState(),
                            transition_index=0, state=new_tracking_state())
    ambiguous = update_tracking(observations=(_observation(1, ordinal=0), _observation(1, ordinal=1)),
                                orientation=OrientationState(), transition_index=1, state=prior.state)
    ambiguous_key = relative_motion_action_key(candidate=_observation(1), tracking=ambiguous,
                                               prediction=None, energy=.5, action=_approach())
    assert ambiguous_key != unknown_key and ambiguous_key != zero_key
    approach_left = RelativeMotionAction("approach", (math.radians(-10), .6))
    approach_right = RelativeMotionAction("approach", (math.radians(10), .6))
    reorient = RelativeMotionAction("reorientation", (math.radians(10), 0.0))
    wait = RelativeMotionAction("wait", (0.0, 0.0))
    zero_reorient = RelativeMotionAction("reorientation", (0.0, 0.0))
    key_for = lambda action: relative_motion_action_key(candidate=candidate, tracking=zero,
        prediction=predict_one_step(update=zero), energy=.5, action=action)
    assert len({key_for(approach_left), key_for(approach_right), key_for(reorient), key_for(wait)}) == 4
    assert key_for(wait) == key_for(zero_reorient)


def test_symmetric_slow_motion_encoding_changes_only_preceding_evidence():
    current = (4.0, 0.0)
    stationary, stationary_candidate = _matched(old=current, new=current)
    positive, positive_candidate = _matched(old=(3.95, 0.0), new=current)
    negative, negative_candidate = _matched(old=(4.05, 0.0), new=current)
    key_for = lambda update, candidate: relative_motion_action_key(
        candidate=candidate, tracking=update, prediction=predict_one_step(update=update),
        energy=.5, action=_approach())
    zero_key = key_for(stationary, stationary_candidate)
    positive_key = key_for(positive, positive_candidate)
    negative_key = key_for(negative, negative_candidate)
    assert stationary_candidate == positive_candidate == negative_candidate
    assert zero_key != positive_key != negative_key


def test_stale_mismatched_and_incompatible_evidence_is_rejected_without_state_change():
    update, candidate = _matched()
    with pytest.raises(ValueError, match="same current observation"):
        relative_motion_action_key(candidate=_observation(1, ordinal=1), tracking=update,
                                   prediction=None, energy=.5, action=_approach())
    stale_prediction = replace(predict_one_step(update=update), issue_transition=0)
    with pytest.raises(ValueError, match="prediction does not refer"):
        relative_motion_action_key(candidate=candidate, tracking=update, prediction=stale_prediction,
                                   energy=.5, action=_approach())
    state = new_relative_motion_action_state()
    incompatible = RelativeMotionActionConfig(motion_magnitude_bins=4)
    with pytest.raises(ValueError, match="encoding configuration"):
        complete_relative_motion_action_transition(state, executed_action_key=_key(1), energy_before=0,
                                                   energy_after=1, config=incompatible)
    assert state == new_relative_motion_action_state()
    with pytest.raises(ValueError, match="legal discrete"):
        relative_motion_action_key(candidate=candidate, tracking=update, prediction=None, energy=.5,
                                   action=RelativeMotionAction("approach", (.123, .6)))


def test_acquisition_revision_delayed_credit_and_bounded_lifetime_state():
    config = RelativeMotionActionConfig(capacity=2, learning_rate=1.0, trace_horizon=3,
                                        trace_decay=.5, retention_max_age=10)
    first, second = _key(1), _key(2)
    state = new_relative_motion_action_state(config)
    state, acquired = complete_relative_motion_action_transition(state, executed_action_key=first,
                                                                   energy_before=.4, energy_after=.9, config=config)
    assert acquired.reward == pytest.approx(.5)
    assert relative_motion_action_score(state, first, config)[0] == pytest.approx(.5)
    state, contrary = complete_relative_motion_action_transition(state, executed_action_key=first,
                                                                   energy_before=.9, energy_after=.2, config=config)
    assert contrary.credited_keys == (first,)
    assert relative_motion_action_score(state, first, config)[0] == pytest.approx(-.7)
    state, _ = complete_relative_motion_action_transition(state, executed_action_key=second,
                                                           energy_before=.2, energy_after=.2, config=config)
    state, delayed = complete_relative_motion_action_transition(state, executed_action_key=None,
                                                                 energy_before=.2, energy_after=1.0, config=config)
    assert delayed.credited_keys == (first, second)
    values = {entry.key: entry.value for entry in state.entries}
    assert values[second] > values[first], "different supplied consequences favor different actions"
    snapshot = state
    fresh = new_relative_motion_action_state(config)
    assert fresh.entries == () and snapshot.entries


def test_expiry_read_only_retention_and_deterministic_eviction():
    config = RelativeMotionActionConfig(capacity=2, learning_rate=1.0, trace_horizon=1,
                                        retention_max_age=10)
    state = new_relative_motion_action_state(config)
    state, _ = complete_relative_motion_action_transition(state, executed_action_key=_key(1),
                                                           energy_before=0, energy_after=0, config=config)
    read_value, read_state = relative_motion_action_score(state, _key(1), config)
    assert read_value == 0 and read_state.entries == state.entries
    state, _ = complete_relative_motion_action_transition(state, executed_action_key=_key(2),
                                                           energy_before=0, energy_after=0, config=config)
    state, evicted = complete_relative_motion_action_transition(state, executed_action_key=_key(3),
                                                                 energy_before=0, energy_after=0, config=config)
    assert evicted.evicted_key == _key(1)
    expiry = RelativeMotionActionConfig(capacity=2, learning_rate=1.0, trace_horizon=1,
                                        retention_max_age=0)
    state = new_relative_motion_action_state(expiry)
    state, _ = complete_relative_motion_action_transition(state, executed_action_key=_key(2),
                                                           energy_before=0, energy_after=0, config=expiry)
    state, _ = complete_relative_motion_action_transition(state, executed_action_key=None,
                                                           energy_before=0, energy_after=0, config=expiry)
    assert all(entry.key != _key(2) for entry in state.entries)
    validate_relative_motion_action_state(state, expiry)


def test_legacy_controller_rejects_relative_representation_before_rng_use():
    controller = AssociativeController(memory_config=AssociativeMemoryConfig(
        representation=RELATIVE_MOTION_ACTION_V1))

    class CountingRng:
        def uniform(self, *args, **kwargs):
            raise AssertionError("ROM RNG must not be used for an unsupported representation")

    with pytest.raises(ValueError, match="does not support relative_motion_action_v1"):
        controller.decide(ray_profiles=([20.0] * 77, [20.0] * 77), energy=.5,
                          instinct_state=new_state(),
                          rng=CountingRng())
