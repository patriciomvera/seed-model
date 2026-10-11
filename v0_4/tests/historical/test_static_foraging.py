"""Deterministic engineering checks for the integrated static-foraging transition."""

from __future__ import annotations

from dataclasses import fields

import numpy as np
import pytest

from v0_4.reference.food import Food
from v0_4.reference.geometry import World, square
from v0_4.reference.morphology import PRIMARY_MORPHOLOGY
from v0_4.reference.pose import BodyPose
from v0_4.reference.orientation import BodilyMotion, OrientationState, integrate, wrap_angle
from v0_4.reference.static_foraging import (
    ControllerObservation,
    StaticFood,
    StaticForagingConfig,
    new_lifetime,
    observe,
    transition,
)


def _config(*foods, world=None, metabolic_cost=0.1):
    return StaticForagingConfig(base_world=World(12.0, 10.0) if world is None else world,
                                foods=tuple(foods), metabolic_cost=metabolic_cost)


def _food(identifier="food", x=4.5, y=5.0, yield_=0.5, delay=None):
    return StaticFood(Food(x=x, y=y, radius=0.4, identifier=identifier), energy_yield=yield_,
                      reappearance_delay=delay)


def test_food_is_visible_occluded_and_removed_after_consumption():
    visible_config = _config(_food())
    empty_config = _config()
    state = new_lifetime(visible_config, BodyPose(2.0, 5.0, 0.0))
    visible = observe(state, visible_config)
    empty = observe(new_lifetime(empty_config, BodyPose(2.0, 5.0, 0.0)), empty_config)
    assert min(np.min(profile) for profile in visible.ray_profiles) < min(np.min(profile) for profile in empty.ray_profiles)

    blocker = World(12.0, 10.0, objects=(square((4.0, 5.0), 3.0),))
    occluded_config = _config(_food(x=6.0), world=blocker)
    blocked_only_config = _config(world=blocker)
    occluded = observe(new_lifetime(occluded_config, BodyPose(1.0, 5.0, 0.0)), occluded_config)
    blocked_only = observe(new_lifetime(blocked_only_config, BodyPose(1.0, 5.0, 0.0)), blocked_only_config)
    np.testing.assert_allclose(occluded.ray_profiles[0], blocked_only.ray_profiles[0], rtol=0.0, atol=1e-12)
    np.testing.assert_allclose(occluded.ray_profiles[1], blocked_only.ray_profiles[1], rtol=0.0, atol=1e-12)

    result = transition(state, visible_config, action=(0.0, 2.0))
    assert result.observer.consumed_identifiers == ("food",)
    after = result.observation
    empty_after = observe(new_lifetime(empty_config, result.state.organism.physical_pose), empty_config)
    np.testing.assert_allclose(after.ray_profiles[0], empty_after.ray_profiles[0], rtol=0.0, atol=1e-12)
    assert {field.name for field in fields(ControllerObservation)} == {"ray_profiles", "energy", "hunger"}


def test_transition_combines_movement_collision_contact_and_next_observation():
    food = _food(x=5.5)
    wall = World(12.0, 10.0, objects=(square((7.0, 5.0), 1.0),))
    config = _config(food, world=wall)
    state = new_lifetime(config, BodyPose(2.0, 5.0, 0.0), energy=0.8)
    result = transition(state, config, action=(0.0, 10.0))
    assert result.observer.consumed_identifiers == ("food",)
    assert result.state.organism.physical_pose.x < 6.5
    assert result.observer.realized_displacement[0] < 10.0
    assert not result.state.foods[0].available
    assert result.observer.final_energy == pytest.approx(1.0)


def test_energy_accounting_uniform_unequal_saturation_and_near_exhaustion():
    uniform = _config(_food("one", yield_=0.4), _food("two", yield_=0.4))
    state = new_lifetime(uniform, BodyPose(4.5, 5.0, 0.0), energy=0.5)
    result = transition(state, uniform, action=(0.0, 0.0))
    assert result.observer.metabolic_cost == pytest.approx(0.1)
    assert result.observer.offered_food_energy == pytest.approx(0.8)
    assert result.observer.absorbed_food_energy == pytest.approx(0.6)
    assert result.observer.final_energy == pytest.approx(1.0)
    assert result.observer.consumed_identifiers == ("one", "two")

    unequal = _config(_food("small", yield_=0.2), _food("large", yield_=1.0))
    state = new_lifetime(unequal, BodyPose(4.5, 5.0, 0.0), energy=0.9)
    result = transition(state, unequal, action=(0.0, 0.0))
    assert result.observer.offered_food_energy == pytest.approx(1.2)
    assert result.observer.absorbed_food_energy == pytest.approx(0.2)
    assert result.observer.final_energy == pytest.approx(1.0)

    rescue = _config(_food(yield_=0.5), metabolic_cost=0.1)
    state = new_lifetime(rescue, BodyPose(4.5, 5.0, 0.0), energy=0.02)
    result = transition(state, rescue, action=(0.0, 0.0))
    assert not result.state.terminal
    assert result.observer.final_energy == pytest.approx(0.5)


def test_consumption_reappearance_terminal_and_independent_lifetimes():
    config = _config(_food(delay=0), metabolic_cost=0.1)
    state = new_lifetime(config, BodyPose(4.5, 5.0, 0.0), energy=0.5)
    first = transition(state, config, action=(0.0, 0.0))
    assert first.observer.consumed_identifiers == ("food",)
    assert not first.state.foods[0].available
    assert first.state.foods[0].reappears_at_step == 1
    second = transition(first.state, config, action=(0.0, 0.0))
    assert second.observer.consumed_identifiers == ("food",)
    assert first.state.foods[0].available is False

    empty = _config(metabolic_cost=0.1)
    exhausted = transition(new_lifetime(empty, BodyPose(2.0, 2.0, 0.0), energy=0.05), empty, action=(0.0, 0.0))
    assert exhausted.state.terminal
    with pytest.raises(RuntimeError, match="cannot act or feed"):
        transition(exhausted.state, empty, action=(0.0, 0.0))
    fresh = new_lifetime(config, BodyPose(2.0, 2.0, 0.0))
    assert fresh.organism.energy == pytest.approx(0.75)
    assert first.state.organism.energy != fresh.organism.energy


def test_controller_boundary_rom_path_and_reproducibility():
    config = _config(_food())
    initial_a = new_lifetime(config, BodyPose(2.0, 5.0, 0.0))
    initial_b = new_lifetime(config, BodyPose(2.0, 5.0, 0.0))
    rng_a, rng_b = np.random.default_rng(123), np.random.default_rng(123)
    result_a = transition(initial_a, config, controller_rng=rng_a)
    result_b = transition(initial_b, config, controller_rng=rng_b)
    assert result_a.decision is not None and result_b.decision is not None
    assert result_a.decision.action == result_b.decision.action
    assert result_a.decision.state == result_b.decision.state
    assert result_a.observer == result_b.observer
    assert rng_a.bit_generator.state == rng_b.bit_generator.state
    assert "identifier" not in result_a.observation.__dict__
    assert "energy_yield" not in result_a.observation.__dict__
    assert PRIMARY_MORPHOLOGY.radius == pytest.approx(0.5)


def test_opt_in_orientation_integrates_resolved_motion_and_preserves_legacy_path():
    config = _config(metabolic_cost=0.0)
    spatial = new_lifetime(config, BodyPose(2.0, 2.0, 0.0), orientation_enabled=True)
    legacy = new_lifetime(config, BodyPose(2.0, 2.0, 0.0))
    assert spatial.orientation == OrientationState() and legacy.orientation is None
    straight = transition(spatial, config, action=(0.0, 1.0))
    assert straight.observer.bodily_motion == BodilyMotion(1.0, 0.0, 0.0)
    assert straight.state.orientation.x == pytest.approx(1.0, abs=1e-12)
    turned = transition(straight.state, config, action=(np.pi / 2.0, 1.0))
    # The sensor reports pre-transition body axes; integration rotates it once by internal heading.
    assert turned.observer.bodily_motion.lateral == pytest.approx(1.0, abs=1e-12)
    assert turned.state.orientation.x == pytest.approx(1.0, abs=1e-12)
    assert turned.state.orientation.y == pytest.approx(1.0, abs=1e-12)
    assert turned.state.orientation.heading_rad == pytest.approx(np.pi / 2.0, abs=1e-12)
    assert transition(legacy, config, action=(0.0, 1.0)).state.orientation is None


def test_orientation_handles_weakened_and_blocked_motion_rotation_feeding_and_reset():
    empty = _config(metabolic_cost=0.0)
    weak = new_lifetime(empty, BodyPose(2.0, 2.0, 0.0), energy=0.375, orientation_enabled=True)
    weakened = transition(weak, empty, action=(0.0, 1.0))
    assert weakened.observer.bodily_motion.forward == pytest.approx(0.5, abs=1e-12)
    blocked = new_lifetime(empty, BodyPose(0.500001, 2.0, np.pi), orientation_enabled=True)
    turn_only = transition(blocked, empty, action=(0.4, 1.0))
    assert turn_only.observer.bodily_motion.forward == pytest.approx(0.0, abs=1e-9)
    assert turn_only.state.orientation.x == pytest.approx(0.0, abs=1e-9)
    assert turn_only.state.orientation.heading_rad == pytest.approx(0.4, abs=1e-12)
    food_config = _config(_food(x=2.0, y=2.0, yield_=0.5), metabolic_cost=0.1)
    fed = transition(new_lifetime(food_config, BodyPose(2.0, 2.0, 0.0), orientation_enabled=True),
                     food_config, action=(0.0, 0.0))
    assert fed.state.orientation == OrientationState()
    assert new_lifetime(food_config, BodyPose(3.0, 2.0, 1.0), orientation_enabled=True).orientation == OrientationState()
    assert wrap_angle(3.0 * np.pi) == pytest.approx(-np.pi, abs=1e-12)
    rotated = integrate(OrientationState(heading_rad=np.pi / 2.0), BodilyMotion(1.0, 0.0, 0.0))
    assert rotated.x == pytest.approx(0.0, abs=1e-12) and rotated.y == pytest.approx(1.0, abs=1e-12)
