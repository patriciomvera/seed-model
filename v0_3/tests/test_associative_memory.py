"""Deterministic engineering checks for bounded associative approach selection."""

from __future__ import annotations

import inspect

import numpy as np
import pytest

from seed_model.associative_memory import (AssociativeMemoryConfig, new_memory_state,
                                           score, update_after_transition)
from seed_model.food import Food
from seed_model.geometry import World
from seed_model.instinct import InstinctState, MODE_APPROACH, new_state
from seed_model.memory_controller import AssociativeController
from seed_model.pose import BodyPose
from seed_model.static_foraging import StaticFood, StaticForagingConfig, new_lifetime, transition


def _profiles(kind="two"):
    far = np.full(77, 20.0)
    if kind == "avoid":
        return np.full(77, 0.8), np.full(77, 0.8)
    if kind in ("explore", "persist", "expire"):
        return far, far
    if kind == "one":
        one = far.copy(); one[35:40] = 5.0
        return one, one
    two = far.copy(); two[18:24] = 5.0; two[52:58] = 6.0
    return two, two


def _key(index=1):
    return tuple([index] * 14)


def test_update_equation_duplicate_trace_window_and_empty_trace():
    config = AssociativeMemoryConfig(capacity=4, learning_rate=0.5, trace_horizon=3,
                                     trace_decay=0.5, retention_max_age=10)
    state, first = update_after_transition(new_memory_state(), issued_approach_key=_key(1),
                                           energy_before=0.4, energy_after=1.0, config=config)
    assert first.reward == pytest.approx(0.6)
    assert state.entries[0].value == pytest.approx(0.3)
    state, second = update_after_transition(state, issued_approach_key=_key(1),
                                            energy_before=1.0, energy_after=0.4, config=config)
    # Same key at ages one and zero combines to one credit fraction and updates once.
    assert second.credited_keys == (_key(1),)
    assert second.credit_fractions == pytest.approx((1.0,))
    assert state.entries[0].value == pytest.approx(-0.15)
    empty, update = update_after_transition(new_memory_state(), issued_approach_key=None,
                                            energy_before=0.4, energy_after=0.8, config=config)
    assert empty.entries == () and update.credited_keys == () and empty.update_count == 0
    one_step = AssociativeMemoryConfig(capacity=2, learning_rate=1.0, trace_horizon=1,
                                       trace_decay=0.5, retention_max_age=10)
    delayed, _ = update_after_transition(new_memory_state(), issued_approach_key=_key(2),
                                         energy_before=0, energy_after=1, config=one_step)
    outside, delayed_update = update_after_transition(delayed, issued_approach_key=None,
                                                      energy_before=1, energy_after=0, config=one_step)
    assert delayed_update.credited_keys == () and outside.entries[0].value == pytest.approx(1.0)


def test_retention_revision_expiry_and_capacity_eviction_are_bounded():
    config = AssociativeMemoryConfig(capacity=2, learning_rate=1.0, trace_horizon=1,
                                     trace_decay=0.5, retention_max_age=10)
    state = new_memory_state()
    state, _ = update_after_transition(state, issued_approach_key=_key(1), energy_before=0, energy_after=1, config=config)
    state, _ = update_after_transition(state, issued_approach_key=_key(1), energy_before=1, energy_after=0, config=config)
    assert state.entries[0].value == pytest.approx(-1.0), "contradictory outcomes revise Q"
    state, _ = update_after_transition(state, issued_approach_key=_key(2), energy_before=0, energy_after=0, config=config)
    state, third = update_after_transition(state, issued_approach_key=_key(3), energy_before=0, energy_after=0, config=config)
    assert len(state.entries) <= config.capacity
    assert third.evicted_key == _key(1), "oldest update loses a capacity tie deterministically"
    expiry = AssociativeMemoryConfig(capacity=2, learning_rate=1.0, trace_horizon=1,
                                     trace_decay=0.5, retention_max_age=0)
    expired, _ = update_after_transition(new_memory_state(), issued_approach_key=_key(2),
                                         energy_before=0, energy_after=0, config=expiry)
    expired, _ = update_after_transition(expired, issued_approach_key=None,
                                         energy_before=0, energy_after=0, config=expiry)
    value, reread = score(expired, _key(2), expiry)
    assert value == 0.0 and reread.entries == expired.entries, "expired retrieval is neutral and read-only"


def test_neutral_controller_matches_rom_modes_state_and_rng():
    controller = AssociativeController(enabled=False)
    fixtures = [("one", new_state()), ("avoid", new_state()), ("explore", new_state()),
                ("persist", InstinctState(mode="persist", cue_offset_rad=0.3, lost_age=0)),
                ("expire", InstinctState(mode="persist", cue_offset_rad=0.3, lost_age=4))]
    for kind, instinct_state in fixtures:
        first_rng, second_rng = np.random.default_rng(17), np.random.default_rng(17)
        result = controller.decide(ray_profiles=_profiles(kind), energy=0.75, instinct_state=instinct_state,
                                   rng=first_rng, memory_state=controller.new_memory_state())
        from seed_model.instinct import decide
        reference = decide(rng=second_rng, energy=0.75, ray_profiles=_profiles(kind), state=instinct_state)
        assert result.decision.action == reference.action
        assert result.decision.mode == reference.mode
        assert result.decision.state == reference.state
        assert first_rng.bit_generator.state == second_rng.bit_generator.state


def test_acquired_history_changes_only_a_permitted_approach_choice():
    controller = AssociativeController(enabled=True)
    initial = controller.new_memory_state()
    base = controller.decide(ray_profiles=_profiles(), energy=0.75, instinct_state=new_state(),
                             rng=np.random.default_rng(2), memory_state=initial)
    alternative = base.candidate_scores[-1].key
    memory = initial
    for _ in range(4):
        memory, _ = update_after_transition(memory, issued_approach_key=alternative,
                                            energy_before=0.2, energy_after=1.0,
                                            config=controller.memory_config)
    changed = controller.decide(ray_profiles=_profiles(), energy=0.75, instinct_state=new_state(),
                                rng=np.random.default_rng(2), memory_state=memory)
    assert changed.rom_decision.mode == changed.decision.mode == MODE_APPROACH
    assert changed.selection_source == "memory"
    assert changed.decision.action != changed.rom_decision.action
    assert changed.decision.state.cue_offset_rad == pytest.approx(
        changed.decision.cue_offset_rad - changed.decision.turn_rad)
    cue_lost = controller.decide(ray_profiles=_profiles("persist"), energy=0.75,
                                 instinct_state=changed.decision.state, rng=np.random.default_rng(2),
                                 memory_state=memory)
    assert cue_lost.decision.mode == "persist"
    assert cue_lost.decision.state.cue_offset_rad == pytest.approx(
        changed.decision.state.cue_offset_rad - cue_lost.decision.turn_rad)
    # Strong learned scores cannot supersede an inherited avoidance mode.
    avoid = controller.decide(ray_profiles=_profiles("avoid"), energy=0.75, instinct_state=new_state(),
                              rng=np.random.default_rng(2), memory_state=memory)
    assert avoid.decision == avoid.rom_decision and avoid.selection_source == "rom"


def test_memory_decision_api_excludes_outcomes_and_observer_metadata():
    assert tuple(inspect.signature(AssociativeController.decide).parameters) == (
        "self", "ray_profiles", "energy", "instinct_state", "rng", "memory_state")
    assert tuple(inspect.signature(AssociativeController.complete).parameters) == (
        "self", "memory_state", "selected_key", "mode", "energy_before", "energy_after")


def test_integrated_outcome_updates_once_and_lifetimes_are_independent():
    controller = AssociativeController(enabled=True)
    food = StaticFood(Food(2.9, 5.0, 0.4, "site"), energy_yield=0.5)
    config = StaticForagingConfig(World(12.0, 10.0), (food,), metabolic_cost=0.1)
    first = new_lifetime(config, BodyPose(2.0, 5.0, 0.0), energy=0.5, controller=controller)
    result = transition(first, config, controller=controller, controller_rng=np.random.default_rng(9))
    assert result.observer.memory_update is not None
    assert result.observer.memory_update.reward == pytest.approx(result.observer.final_energy - 0.5)
    assert result.state.memory_state is not None and result.state.memory_state.entries
    before_diagnostic = result.state.memory_state
    # Reading a new observation has no update side effect.
    from seed_model.static_foraging import observe
    observe(result.state, config)
    assert result.state.memory_state == before_diagnostic
    newborn = new_lifetime(config, BodyPose(2.0, 2.0, 0.0), controller=controller)
    assert newborn.memory_state == controller.new_memory_state()
    assert result.state.memory_state != newborn.memory_state


def test_reappearance_is_prepared_before_memory_controller_selection():
    controller = AssociativeController(enabled=False)
    food = StaticFood(Food(4.8, 5.0, 0.4, "site"), energy_yield=0.2, reappearance_delay=0)
    config = StaticForagingConfig(World(12.0, 10.0), (food,), metabolic_cost=0.01)
    first = new_lifetime(config, BodyPose(4.0, 5.0, 0.0), controller=controller)
    consumed = transition(first, config, action=(0.0, 0.0))
    prepared = transition(consumed.state, config, controller=controller, controller_rng=np.random.default_rng(3))
    assert prepared.observer.rom_action is not None
    assert prepared.observation.energy == prepared.state.organism.energy
    assert prepared.state.organism.instinct_state == prepared.decision.state


def test_terminal_transition_receives_its_final_permitted_update():
    controller = AssociativeController(enabled=True)
    food = StaticFood(Food(4.5, 5.0, 0.4, "visible-not-contacted"), energy_yield=0.0)
    config = StaticForagingConfig(World(12.0, 10.0), (food,), metabolic_cost=0.1)
    state = new_lifetime(config, BodyPose(2.0, 5.0, 0.0), energy=0.05, controller=controller)
    result = transition(state, config, controller=controller, controller_rng=np.random.default_rng(4))
    assert result.state.terminal and result.observer.memory_update is not None
    assert result.state.memory_state is not None and result.state.memory_state.update_count == 1
    with pytest.raises(RuntimeError, match="cannot act or feed"):
        transition(result.state, config, controller=controller, controller_rng=np.random.default_rng(4))
