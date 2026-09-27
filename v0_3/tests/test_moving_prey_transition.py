"""Focused engineering checks for the EXP-005 integrated moving-prey transition."""
from dataclasses import replace

import numpy as np
import pytest

from seed_model.associative_memory import AssociativeMemoryConfig, CANDIDATE_LOCAL_V1
from seed_model.energy import ENERGY_MAX, METABOLIC_DECREMENT
from seed_model.geometry import World
from seed_model.memory_controller import AssociativeController
from seed_model.moving_prey import MovingPrey, MovingPreyConfig, new_lifetime, observe, transition
from seed_model.pose import BodyPose
from seed_model.relative_motion_memory import RelativeMotionActionConfig
from seed_model.relative_motion_selector import RelativeMotionSelectorConfig
from seed_model.static_foraging import StaticForagingConfig


def prey(identifier, position, *, phase=0.0, available=True, reappears_at_step=None):
    """Place a radius-0.75 orbit at its declared position at completed time zero."""
    return MovingPrey(identifier, (position[0] - 0.75, position[1]), 0.75, phase, 1, 0.05,
                      0.25, available=available, reappears_at_step=reappears_at_step)


def config(prey_items, moving=True):
    world = World(12.0, 10.0)
    return MovingPreyConfig(world, tuple(prey_items), StaticForagingConfig(world, ()), moving)


def controller_for(arm):
    if arm == "recovery_rom":
        return None, False
    return AssociativeController(enabled=True, memory_config=AssociativeMemoryConfig(
        capacity=16, pooling_bins_per_eye=4, distance_max=20.0, distance_bins=8,
        bearing_bins=12, width_bins=8, energy_bins=4, learning_rate=0.5,
        trace_horizon=3, trace_decay=0.5, retention_max_age=12,
        representation=CANDIDATE_LOCAL_V1)), arm == "recovery_local_spatial"


@pytest.mark.parametrize("arm", ["recovery_rom", "recovery_local", "recovery_local_spatial"])
def test_real_controller_detects_approaches_and_captures_small_slow_prey(arm):
    scenario = config([prey("prey-0", (3.2, 5.0))])
    controller, spatial = controller_for(arm)
    state = new_lifetime(scenario, BodyPose(2.0, 5.0, 0.0), controller=controller,
                         spatial_memory_enabled=spatial)
    generator = np.random.default_rng(17)
    observed = []
    for _ in range(4):
        result = transition(state, scenario, controller_rng=generator, controller=controller)
        observed.append(result)
        state = result.state
        if result.observer.consumed_identifiers:
            break
    assert any(item.decision.mode == "approach" for item in observed)
    assert observed[-1].observer.consumed_identifiers == ("prey-0",)
    assert state.step_index == len(observed)


def test_capping_and_simultaneous_consumption_are_ordered_once():
    scenario = config([prey("prey-0", (2.6, 5.0)), prey("prey-1", (2.6, 5.0))], moving=False)
    state = new_lifetime(scenario, BodyPose(2.0, 5.0, 0.0), energy=0.9)
    result = transition(state, scenario, controller_rng=np.random.default_rng(3))
    assert result.observer.consumed_identifiers == ("prey-0", "prey-1")
    assert result.observer.offered_food_energy == pytest.approx(0.5)
    assert result.observer.final_energy == ENERGY_MAX
    assert result.observer.absorbed_food_energy == pytest.approx(ENERGY_MAX - (0.9 - METABOLIC_DECREMENT))
    assert all(not item.available for item in result.state.prey)


def test_reappearance_is_visible_at_step_nine_at_current_scheduled_position():
    item = prey("prey-0", (2.6, 5.0))
    scenario = config([item])
    state = new_lifetime(scenario, BodyPose(2.0, 5.0, 0.0))
    generator = np.random.default_rng(4)
    first = transition(state, scenario, controller_rng=generator)
    assert first.state.prey[0].reappears_at_step == 9
    state = first.state
    for _ in range(8):
        state = transition(state, scenario, controller_rng=generator).state
    assert state.step_index == 9
    before = observe(state, scenario)
    assert state.prey[0].available is False
    activated = transition(state, scenario, controller_rng=generator)
    assert activated.observer.step_index == 9
    assert activated.state.prey[0].available is True
    assert not np.array_equal(before.ray_profiles[0], activated.observation.ray_profiles[0])


def test_completed_reward_updates_association_and_post_motion_anchor_without_reset():
    scenario = config([prey("prey-0", (2.6, 5.0))], moving=False)
    controller, spatial = controller_for("recovery_local_spatial")
    state = new_lifetime(scenario, BodyPose(2.0, 5.0, 0.0), controller=controller,
                         spatial_memory_enabled=spatial)
    result = transition(state, scenario, controller_rng=np.random.default_rng(5), controller=controller)
    assert result.observer.memory_update is not None
    assert result.observer.memory_update.reward > 0
    assert result.state.anchor is not None
    assert result.state.anchor.updated_transition == 1
    assert result.state.organism.energy == result.observer.final_energy
    reset = new_lifetime(scenario, BodyPose(2.0, 5.0, 0.0), controller=controller,
                         spatial_memory_enabled=spatial)
    assert reset.anchor is None and reset.memory_state.entries == ()


def test_terminal_lifetime_cannot_transition_again():
    scenario = config([])
    state = new_lifetime(scenario, BodyPose(2.0, 5.0, 0.0), energy=METABOLIC_DECREMENT)
    terminal = transition(state, scenario, controller_rng=np.random.default_rng(6)).state
    assert terminal.terminal
    with pytest.raises(RuntimeError, match="terminal lifetime"):
        transition(terminal, scenario, controller_rng=np.random.default_rng(6))


def test_relative_motion_path_is_opt_in_and_frozen_state_is_lifetime_owned():
    scenario = config([prey("prey-0", (3.2, 5.0))], moving=False)
    policy, _ = controller_for("recovery_local")
    plain = new_lifetime(scenario, BodyPose(2.0, 5.0, 0.0), controller=policy,
                         guidance_enabled=True)
    frozen = new_lifetime(scenario, BodyPose(2.0, 5.0, 0.0), controller=policy,
                          guidance_enabled=True, relative_motion_enabled=True,
                          relative_memory_config=RelativeMotionActionConfig(trace_horizon=1),
                          relative_selector_config=RelativeMotionSelectorConfig(
                              exploration_probability=0.0, frozen_values=True))
    assert plain.relative_memory_state is None
    assert frozen.relative_memory_state is not None and frozen.relative_memory_state.entries == ()
    first = transition(frozen, scenario, controller_rng=np.random.default_rng(23), controller=policy)
    second = transition(first.state, scenario, controller_rng=np.random.default_rng(24), controller=policy)
    assert second.state.relative_memory_state.entries == ()
    assert second.state.relative_memory_state.trace == ()
    assert second.state.relative_memory_state.update_count == 0
    reset = new_lifetime(scenario, BodyPose(2.0, 5.0, 0.0), controller=policy,
                         guidance_enabled=True, relative_motion_enabled=True)
    assert reset.relative_memory_state is not second.state.relative_memory_state
