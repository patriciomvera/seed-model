"""Focused deterministic checks for standalone relative-motion action selection."""

from __future__ import annotations

import math

import pytest

from seed_model.orientation import OrientationState
from seed_model.instinct import Segment
from seed_model.relative_motion_memory import (
    RelativeMotionActionConfig, complete_relative_motion_action_transition,
    new_relative_motion_action_state,
)
from seed_model.relative_motion_selector import (
    RelativeMotionSelectorConfig, select_relative_motion_action,
)
from seed_model.visual_guidance import VisualGuidanceInput
from seed_model.visual_orientation import CompactSurfaceObservation
from seed_model.visual_tracking import new_tracking_state, update_tracking


def _observation(transition: int, ordinal: int = 0, *, x: float = 4.0, y: float = 0.0):
    bearing = math.atan2(y, x)
    segment = Segment(10, 14, bearing - .1, bearing + .1, math.hypot(x, y), False)
    return CompactSurfaceObservation(transition, ordinal, segment, (), (x, y), (x, y), .1)


class ScriptedRng:
    def __init__(self, random_values=(), integers_values=()):
        self.random_values = list(random_values)
        self.integers_values = list(integers_values)
        self.calls = []

    def random(self):
        self.calls.append("random")
        return self.random_values.pop(0)

    def integers(self, upper):
        self.calls.append(("integers", upper))
        return self.integers_values.pop(0)


def _envelope(*, old=(4.0, 0.0), new=(3.0, .5)):
    first = update_tracking(observations=(_observation(0, x=old[0], y=old[1]),),
                            orientation=OrientationState(), transition_index=0, state=new_tracking_state())
    update = update_tracking(observations=(_observation(1, x=new[0], y=new[1]),),
                             orientation=OrientationState(), transition_index=1, state=first.state)
    candidate = _observation(1, x=new[0], y=new[1])
    return candidate, VisualGuidanceInput(update, (candidate,), 1)


def _select(candidate, guidance, state, rng, *, selector=RelativeMotionSelectorConfig(exploration_probability=0.0),
            memory=RelativeMotionActionConfig(trace_horizon=1, learning_rate=1.0), energy=.5):
    return select_relative_motion_action(candidate=candidate, guidance=guidance,
                                         ray_profiles=([20.0] * 77, [20.0] * 77), energy=energy,
                                         memory_state=state, memory_config=memory, rng=rng,
                                         selector_config=selector)


def test_neutral_selection_prefers_approach_and_deduplicates_zero_turn_reorientation():
    candidate, guidance = _envelope(old=(4.0, 0.0), new=(3.0, 0.0))
    state = new_relative_motion_action_state(RelativeMotionActionConfig(trace_horizon=1, learning_rate=1.0))
    rng = ScriptedRng()
    result = _select(candidate, guidance, state, rng)
    assert result.eligible and result.selected_action.alternative == "approach"
    assert [item.action.alternative for item in result.alternatives] == ["approach", "wait"]
    assert rng.calls == []


def test_stationary_is_eligible_while_unavailable_tracking_falls_back_without_rng():
    candidate, guidance = _envelope(old=(4.0, 0.0), new=(4.0, 0.0))
    config = RelativeMotionActionConfig(trace_horizon=1, learning_rate=1.0)
    stationary = _select(candidate, guidance, new_relative_motion_action_state(config), ScriptedRng(), memory=config)
    assert stationary.eligible
    initial = update_tracking(observations=(_observation(0),), orientation=OrientationState(),
                              transition_index=0, state=new_tracking_state())
    unavailable_rng = ScriptedRng()
    unavailable = select_relative_motion_action(candidate=_observation(0),
        guidance=VisualGuidanceInput(initial, (_observation(0),), 0), ray_profiles=([20.0] * 77, [20.0] * 77),
        energy=.5, memory_state=new_relative_motion_action_state(config), memory_config=config,
        rng=unavailable_rng, selector_config=RelativeMotionSelectorConfig(exploration_probability=1.0))
    assert not unavailable.eligible and unavailable.fallback_reason == "tracking_initialized"
    assert unavailable_rng.calls == []


def test_exploration_is_reproducible_and_frozen_values_use_the_same_procedure():
    candidate, guidance = _envelope()
    config = RelativeMotionActionConfig(trace_horizon=1, learning_rate=1.0)
    state = new_relative_motion_action_state(config)
    selector = RelativeMotionSelectorConfig(exploration_probability=.5, frozen_values=True)
    left = _select(candidate, guidance, state, ScriptedRng([.1], [1]), selector=selector, memory=config)
    right = _select(candidate, guidance, state, ScriptedRng([.1], [1]), selector=selector, memory=config)
    assert left.selected_action == right.selected_action
    assert left.used_exploration and left.memory_state == state
    assert all(item.score == 0.0 for item in left.alternatives)


def test_malformed_stale_evidence_rejects_without_rng_or_state_mutation():
    candidate, guidance = _envelope()
    config = RelativeMotionActionConfig(trace_horizon=1, learning_rate=1.0)
    state = new_relative_motion_action_state(config)
    rng = ScriptedRng([.0], [0])
    with pytest.raises(ValueError, match="timestamps"):
        select_relative_motion_action(candidate=candidate,
            guidance=VisualGuidanceInput(guidance.update, guidance.observations, 2),
            ray_profiles=([20.0] * 77, [20.0] * 77), energy=.5, memory_state=state,
            memory_config=config, rng=rng, selector_config=RelativeMotionSelectorConfig(exploration_probability=1.0))
    assert rng.calls == [] and state == new_relative_motion_action_state(config)
    mismatched_rng = ScriptedRng([.0], [0])
    with pytest.raises(ValueError, match="does not match"):
        select_relative_motion_action(candidate=_observation(1, ordinal=1, x=3.0, y=.5),
            guidance=guidance, ray_profiles=([20.0] * 77, [20.0] * 77), energy=.5,
            memory_state=state, memory_config=config, rng=mismatched_rng,
            selector_config=RelativeMotionSelectorConfig(exploration_probability=1.0))
    assert mismatched_rng.calls == []


def test_acquired_consequences_change_and_revise_actual_selector_choices():
    candidate, guidance = _envelope()
    memory = RelativeMotionActionConfig(trace_horizon=1, learning_rate=1.0)
    selector = RelativeMotionSelectorConfig(exploration_probability=1.0)
    state = new_relative_motion_action_state(memory)
    # Controlled exploration obtains experience with reorientation and wait through actual calls.
    reorient = _select(candidate, guidance, state, ScriptedRng([0.0], [1]), selector=selector,
                        memory=memory, energy=.50)
    assert reorient.selected_action.alternative == "reorientation"
    state, _ = complete_relative_motion_action_transition(reorient.memory_state, executed_action_key=reorient.selected_key,
                                                           energy_before=.50, energy_after=.55, config=memory)
    wait = _select(candidate, guidance, state, ScriptedRng([0.0], [2]), selector=selector,
                   memory=memory, energy=.55)
    assert wait.selected_action.alternative == "wait"
    state, _ = complete_relative_motion_action_transition(wait.memory_state, executed_action_key=wait.selected_key,
                                                           energy_before=.55, energy_after=.58, config=memory)
    learned = _select(candidate, guidance, state, ScriptedRng(), memory=memory, energy=.58)
    assert learned.selected_action.alternative == "reorientation"
    # Contrary completed energy revises only the selected reorientation key, then wait leads.
    state, _ = complete_relative_motion_action_transition(learned.memory_state,
                                                           executed_action_key=learned.selected_key,
                                                           energy_before=.58, energy_after=.50, config=memory)
    revised = _select(candidate, guidance, state, ScriptedRng(), memory=memory, energy=.50)
    assert revised.selected_action.alternative == "wait"
