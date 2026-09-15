"""Concrete EXP-003 engineering checks; constructed states are test fixtures.

These checks supplement the existing autonomous acquisition/return and corner
regressions. They are not scientific evaluation cases or survival evidence.
"""
from copy import deepcopy
from dataclasses import replace
import math

import numpy as np
import pytest

from seed_model.associative_memory import AssociativeMemoryConfig, CANDIDATE_LOCAL_V1
from seed_model.food import Food
from seed_model.geometry import World
from seed_model.memory_controller import AssociativeController
from seed_model.orientation import OrientationState
from seed_model.pose import BodyPose
from seed_model.recovery import RecoveryState
from seed_model.spatial_memory import FoodPlaceAnchor, ReturnState, RETURN_MAX_STEPS
from seed_model.static_foraging import StaticFood, StaticForagingConfig, new_lifetime, transition


def controller(enabled=True):
    return AssociativeController(enabled=enabled, memory_config=AssociativeMemoryConfig(
        representation=CANDIDATE_LOCAL_V1))


def feeding_config():
    food = StaticFood(Food(5, 5, .4, "fixture_food"), energy_yield=.25,
                      reappearance_delay=8)
    return StaticForagingConfig(World(12, 10), (food,), metabolic_cost=1 / 256)


def newborn(config, policy, pose=BodyPose(3, 5, 0), **kwargs):
    return new_lifetime(config, pose, controller=policy, orientation_enabled=True,
                        recovery_enabled=True, spatial_memory_enabled=True, **kwargs)


def capture_controller_calls(monkeypatch):
    decisions, completions = [], []
    original_decide = AssociativeController.decide
    original_complete = AssociativeController.complete

    def decide(self, **kwargs):
        result = original_decide(self, **kwargs)
        decisions.append(result)
        return result

    def complete(self, memory_state, **kwargs):
        completions.append((memory_state, kwargs.copy()))
        return original_complete(self, memory_state, **kwargs)

    monkeypatch.setattr(AssociativeController, "decide", decide)
    monkeypatch.setattr(AssociativeController, "complete", complete)
    return decisions, completions


@pytest.mark.parametrize("enabled", [False, True])
@pytest.mark.parametrize("mode", ["avoid", "approach"])
def test_visible_approach_and_avoidance_preempt_anchor_return(enabled, mode):
    policy = controller(enabled)
    config = feeding_config() if mode == "approach" else StaticForagingConfig(
        World(12, 10), (), metabolic_cost=1 / 256)
    pose = BodyPose(3, 5, 0) if mode == "approach" else BodyPose(.500001, 5, math.pi)
    base = newborn(config, policy, pose)
    anchored = replace(base, anchor=FoodPlaceAnchor(-4, -4, .25, 0),
                       return_state=ReturnState(remaining=9, active=True))
    rng_a, rng_b = np.random.default_rng(41), np.random.default_rng(41)
    reference = transition(base, config, controller=policy, controller_rng=rng_a)
    result = transition(anchored, config, controller=policy, controller_rng=rng_b)
    assert reference.decision.mode == result.decision.mode == mode
    assert result.observer.motor_authority == "proposal"
    assert result.observer.issued_action == reference.observer.issued_action
    assert result.state.organism == reference.state.organism
    assert result.state.memory_state == reference.state.memory_state
    assert result.state.return_state == ReturnState(remaining=8, active=True)
    assert rng_a.bit_generator.state == rng_b.bit_generator.state


@pytest.mark.parametrize("enabled", [False, True])
def test_recovery_overridden_approach_credit_and_single_completion(monkeypatch, enabled):
    policy, config = controller(enabled), feeding_config()
    rng = np.random.default_rng(123)
    first = transition(newborn(config, policy), config, controller=policy, controller_rng=rng)
    assert first.decision.mode == "approach" and not first.observer.consumed_identifiers
    prior = first.state.memory_state
    state = replace(first.state, recovery=RecoveryState(turn_sign=1, remaining=4),
                    anchor=FoodPlaceAnchor(-4, -4, .25, 0),
                    return_state=ReturnState(remaining=9, active=True))
    decisions, completions = capture_controller_calls(monkeypatch)
    result = transition(state, config, controller=policy, controller_rng=rng)
    assert len(decisions) == len(completions) == 1
    proposal = decisions[0]
    assert proposal.decision.mode == "approach" and proposal.selected_key is not None
    assert result.decision.mode == result.observer.motor_authority == "recovery"
    assert result.observer.issued_action == result.decision.action
    assert result.state.organism.instinct_state == result.decision.state
    assert result.state.organism.instinct_state.cue_offset_rad is None
    assert result.state.return_state == ReturnState(remaining=8, active=True)
    assert completions[0][1]["mode"] == "recovery"
    after = result.state.memory_state
    if enabled:
        assert len(prior.trace) == 1
        old_key = prior.trace[0].key
        assert proposal.selected_key != old_key
        assert [entry.key for entry in after.trace] == [old_key]
        assert after.trace[0].age == prior.trace[0].age + 1
        update = result.observer.memory_update
        assert update.credited_keys == (old_key,)
        assert update.credit_fractions == (1.0,)
        assert proposal.selected_key not in [entry.key for entry in after.entries]
        q_before = next(entry.value for entry in prior.entries if entry.key == old_key)
        q_after = next(entry.value for entry in after.entries if entry.key == old_key)
        assert update.reward == -1 / 256
        assert q_after == pytest.approx(q_before + .5 * (-1 / 256 - q_before), abs=1e-15)
        assert after.completed_transitions == prior.completed_transitions + 1
        assert after.update_count == prior.update_count + 1
    else:
        assert after == prior
        assert not after.entries and not after.trace
        assert result.observer.memory_update is None


def test_return_preserves_exact_delayed_credit_to_two_executed_keys(monkeypatch):
    policy, config = controller(), feeding_config()
    rng = np.random.default_rng(123)
    state = newborn(config, policy)
    for _ in range(2):
        state = transition(state, config, controller=policy, controller_rng=rng).state
    assert state.anchor is not None
    prior = state.memory_state
    assert len(prior.trace) == 2
    old_key, recent_key = (entry.key for entry in prior.trace)
    assert old_key != recent_key
    assert [entry.age for entry in prior.trace] == [1, 0]
    decisions, completions = capture_controller_calls(monkeypatch)
    result = transition(state, config, controller=policy, controller_rng=rng)
    assert result.decision.mode == result.observer.motor_authority == "return"
    assert len(decisions) == len(completions) == 1
    assert decisions[0].selected_key is None
    update = result.observer.memory_update
    fractions = dict(zip(update.credited_keys, update.credit_fractions))
    assert set(fractions) == {old_key, recent_key}
    assert fractions[old_key] == pytest.approx(1 / 3, abs=1e-15)
    assert fractions[recent_key] == pytest.approx(2 / 3, abs=1e-15)
    after = result.state.memory_state
    assert [(entry.key, entry.age) for entry in after.trace] == [(old_key, 2), (recent_key, 1)]
    before_values = {entry.key: entry.value for entry in prior.entries}
    after_values = {entry.key: entry.value for entry in after.entries}
    assert update.reward == -1 / 256
    assert after_values[old_key] == pytest.approx(
        before_values[old_key] + (-1 / 256 - before_values[old_key]) / 6, abs=1e-15)
    assert after_values[recent_key] == pytest.approx(
        before_values[recent_key] + (-1 / 256 - before_values[recent_key]) / 3, abs=1e-15)
    assert after.completed_transitions == prior.completed_transitions + 1
    assert after.update_count == prior.update_count + 1


def test_full_return_budget_counts_a_recovery_interruption():
    policy = controller()
    config = StaticForagingConfig(World(12, 10), (), metabolic_cost=0)
    state = newborn(config, policy, BodyPose(2, 2, 0))
    anchor = FoodPlaceAnchor(4, 2, .2, 0)
    state = replace(state, anchor=anchor)
    rng = np.random.default_rng(4)
    first = transition(state, config, controller=policy, controller_rng=rng)
    assert first.observer.motor_authority == "return"
    assert first.state.return_state == ReturnState(RETURN_MAX_STEPS - 1, True)
    # Construct one interruption; the return timer itself is never injected or reset.
    state = replace(first.state, recovery=RecoveryState(turn_sign=1, remaining=4))
    authorities = []
    for completed in range(2, RETURN_MAX_STEPS + 1):
        result = transition(state, config, controller=policy, controller_rng=rng)
        state = result.state
        authorities.append(result.observer.motor_authority)
        if completed < RETURN_MAX_STEPS:
            assert state.anchor == anchor
            assert state.return_state == ReturnState(RETURN_MAX_STEPS - completed, True)
        else:
            assert state.anchor is None and state.return_state == ReturnState()
    assert authorities[0] == "recovery"
    assert "return" in authorities


@pytest.mark.parametrize("enabled", [False, True])
def test_empty_spatial_path_preserves_common_state_and_final_rng(enabled):
    policy = controller(enabled)
    config = StaticForagingConfig(World(12, 10), (), metabolic_cost=1 / 256)
    pose = BodyPose(6, 5, 0)
    a = newborn(config, policy, pose)
    b = new_lifetime(config, pose, controller=policy, orientation_enabled=True, recovery_enabled=True)
    rng_a, rng_b = np.random.default_rng(712), np.random.default_rng(712)
    initial_rng = deepcopy(rng_a.bit_generator.state)
    modes = []
    for _ in range(12):
        ra = transition(a, config, controller=policy, controller_rng=rng_a)
        rb = transition(b, config, controller=policy, controller_rng=rng_b)
        a, b = ra.state, rb.state
        modes.append(ra.decision.mode)
        assert ra.observer.issued_action == rb.observer.issued_action
        assert ra.decision == rb.decision
        assert a.organism == b.organism and a.foods == b.foods
        assert a.memory_state == b.memory_state
        assert a.orientation == b.orientation and a.recovery == b.recovery
        assert a.step_index == b.step_index and a.terminal == b.terminal
        assert a.anchor is None and b.anchor is None
        assert a.return_state == ReturnState() and b.return_state is None
        for eye_a, eye_b in zip(ra.observation.ray_profiles, rb.observation.ray_profiles):
            np.testing.assert_array_equal(eye_a, eye_b)
        assert rng_a.bit_generator.state == rng_b.bit_generator.state
    assert "explore" in modes
    assert rng_a.bit_generator.state != initial_rng


def test_disabled_new_capabilities_match_plain_rom_with_final_rng():
    policy = controller(enabled=False)
    config = StaticForagingConfig(World(12, 10), (), metabolic_cost=1 / 256)
    pose = BodyPose(6, 5, 0)
    a = new_lifetime(config, pose, controller=policy)
    b = new_lifetime(config, pose)
    rng_a, rng_b = np.random.default_rng(712), np.random.default_rng(712)
    initial_rng = deepcopy(rng_a.bit_generator.state)
    for _ in range(12):
        ra = transition(a, config, controller=policy, controller_rng=rng_a)
        rb = transition(b, config, controller_rng=rng_b)
        a, b = ra.state, rb.state
        assert ra.observer.issued_action == rb.observer.issued_action
        assert a.organism == b.organism and a.foods == b.foods
        assert a.orientation is b.orientation is None
        assert a.recovery is b.recovery is None
        assert a.anchor is b.anchor is None
        assert a.return_state is b.return_state is None
        assert not a.memory_state.entries and not a.memory_state.trace
        assert a.memory_state.query_count == a.memory_state.update_count == 0
        assert b.memory_state is None
        assert rng_a.bit_generator.state == rng_b.bit_generator.state
    assert rng_a.bit_generator.state != initial_rng


@pytest.mark.parametrize("feeding", [False, True])
def test_nonempty_feeding_or_terminal_lifecycle_updates_once(monkeypatch, feeding):
    policy = controller()
    foods = (StaticFood(Food(.5, .5, .4, "fixture_food"), energy_yield=.5),) if feeding else ()
    config = StaticForagingConfig(World(12, 10), foods, metabolic_cost=.1)
    # Both walls block the commanded translation; a single wall permits sliding.
    state = newborn(config, policy, BodyPose(.500001, .500001, math.radians(225)),
                    energy=.5 if feeding else .05)
    state = replace(state, orientation=OrientationState(1, 2, .5),
                    recovery=RecoveryState(turn_sign=1, remaining=3),
                    anchor=FoodPlaceAnchor(3, 4, .2, 0),
                    return_state=ReturnState(remaining=6, active=True))
    snapshot = deepcopy(state)
    rng = np.random.default_rng(123)
    decisions, completions = capture_controller_calls(monkeypatch)
    result = transition(state, config, controller=policy, controller_rng=rng)
    after = result.state
    assert len(decisions) == len(completions) == 1
    assert after.step_index == state.step_index + 1
    assert after.orientation.x == pytest.approx(1, abs=1e-9)
    assert after.orientation.y == pytest.approx(2, abs=1e-9)
    assert after.orientation.heading_rad == pytest.approx(.5 + math.radians(20), abs=1e-12)
    assert after.recovery == RecoveryState(turn_sign=1, remaining=2)
    assert after.memory_state.completed_transitions == state.memory_state.completed_transitions + 1
    assert state == snapshot
    if feeding:
        assert result.observer.consumed_identifiers == ("fixture_food",)
        assert not after.terminal
        assert after.anchor.x == after.orientation.x and after.anchor.y == after.orientation.y
        assert after.anchor.updated_transition == 1
        assert after.anchor.gain == pytest.approx(.4)
        assert after.return_state == ReturnState()  # Positive evidence ends the attempt.
        fresh = newborn(config, policy, BodyPose(3, 3, 0))
        assert fresh.orientation == OrientationState()
        assert fresh.recovery == RecoveryState()
        assert fresh.anchor is None and fresh.return_state == ReturnState()
        assert fresh.memory_state.completed_transitions == 0
        assert fresh.memory_state is not after.memory_state
    else:
        assert after.terminal and after.organism.energy == 0
        assert after.anchor == state.anchor
        assert after.return_state == ReturnState(remaining=5, active=True)
        final_rng = deepcopy(rng.bit_generator.state)
        with pytest.raises(RuntimeError, match="exhausted lifetime"):
            transition(after, config, controller=policy, controller_rng=rng)
        assert rng.bit_generator.state == final_rng
        assert len(decisions) == len(completions) == 1
