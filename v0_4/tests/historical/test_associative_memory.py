"""Deterministic engineering checks for bounded associative approach selection."""

from __future__ import annotations

import inspect
from dataclasses import replace

import numpy as np
import pytest

from v0_4.reference.associative_memory import (CANDIDATE_LOCAL_V1, SCENE_CONTEXT_V1,
                                           AssociativeMemoryConfig, association_key, new_memory_state,
                                           score, update_after_transition)
from v0_4.reference.food import Food
from v0_4.reference.geometry import World
from v0_4.reference.instinct import InstinctState, MODE_APPROACH, _directed_action, new_state
from v0_4.reference.memory_controller import AssociativeController
from v0_4.reference.pose import BodyPose
from v0_4.reference.static_foraging import (StaticFood, StaticForagingConfig, new_lifetime, observe,
                                        transition)


def _profiles(kind="two"):
    far = np.full(77, 20.0)
    if kind == "avoid":
        return np.full(77, 0.8), np.full(77, 0.8)
    if kind in ("explore", "persist", "expire"):
        return far, far
    if kind == "one":
        one = far.copy(); one[35:40] = 5.0
        return one, one
    if kind == "right":
        right = far.copy(); right[52:58] = 6.0
        return right, right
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


def test_delayed_credit_uses_distinct_key_ages_and_excludes_outside_window():
    config = AssociativeMemoryConfig(capacity=4, learning_rate=0.5, trace_horizon=3,
                                     trace_decay=0.5, retention_max_age=10)
    first, second = _key(1), _key(2)
    state, _ = update_after_transition(new_memory_state(), issued_approach_key=first,
                                       energy_before=0.5, energy_after=0.5, config=config)
    state, _ = update_after_transition(state, issued_approach_key=second,
                                       energy_before=0.5, energy_after=0.5, config=config)
    state, delayed = update_after_transition(state, issued_approach_key=None,
                                             energy_before=0.5, energy_after=1.0, config=config)
    # At ages two and one, weights are 0.25 and 0.5: credits are 1/3 and 2/3.
    assert delayed.credited_keys == (first, second)
    assert delayed.credit_fractions == pytest.approx((1.0 / 3.0, 2.0 / 3.0))
    values = {entry.key: entry.value for entry in state.entries}
    assert values[first] == pytest.approx(1.0 / 12.0)
    assert values[second] == pytest.approx(1.0 / 6.0)
    state, outside = update_after_transition(state, issued_approach_key=None,
                                             energy_before=0.5, energy_after=1.0, config=config)
    assert outside.credited_keys == (second,)
    assert outside.credit_fractions == pytest.approx((1.0,))
    values = {entry.key: entry.value for entry in state.entries}
    assert values[first] == pytest.approx(1.0 / 12.0), "the age-three occurrence receives no credit"
    assert values[second] == pytest.approx(1.0 / 3.0)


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


@pytest.mark.parametrize("representation", (SCENE_CONTEXT_V1, CANDIDATE_LOCAL_V1))
def test_neutral_controller_matches_rom_modes_state_and_rng(representation):
    controller = AssociativeController(enabled=False,
                                       memory_config=AssociativeMemoryConfig(representation=representation))
    fixtures = [("one", new_state()), ("avoid", new_state()), ("explore", new_state()),
                ("persist", InstinctState(mode="persist", cue_offset_rad=0.3, lost_age=0)),
                ("expire", InstinctState(mode="persist", cue_offset_rad=0.3, lost_age=4))]
    for kind, instinct_state in fixtures:
        first_rng, second_rng = np.random.default_rng(17), np.random.default_rng(17)
        result = controller.decide(ray_profiles=_profiles(kind), energy=0.75, instinct_state=instinct_state,
                                   rng=first_rng, memory_state=controller.new_memory_state())
        from v0_4.reference.instinct import decide
        reference = decide(rng=second_rng, energy=0.75, ray_profiles=_profiles(kind), state=instinct_state)
        assert result.decision.action == reference.action
        assert result.decision.mode == reference.mode
        assert result.decision.state == reference.state
        assert first_rng.bit_generator.state == second_rng.bit_generator.state


def test_historical_default_key_and_quantization_reference_are_frozen():
    profiles = (np.linspace(0.0, 20.0, 77), np.linspace(20.0, 0.0, 77))
    from v0_4.reference.instinct import Segment
    candidate = Segment(0, 1, -0.2, 0.3, 4.9, False)
    action = _directed_action(candidate.center_bearing_rad)
    # Independently recorded legacy output: four ordered pools per eye plus six local fields.
    assert association_key(profiles, 0.75, candidate, action) == (1, 3, 5, 7, 7, 4, 2, 0, 6, 1, 1, 6, 2, 3)
    assert AssociativeMemoryConfig().representation == SCENE_CONTEXT_V1
    with pytest.raises(ValueError, match="unsupported associative representation"):
        AssociativeMemoryConfig(representation="unknown")


def test_candidate_local_key_reuses_local_experience_across_context_and_rejects_mixed_state():
    profiles = _profiles()
    changed_context = tuple(np.array(profile, copy=True) for profile in profiles)
    # Alter a pooled surrounding ray while leaving the selected compact patch untouched.
    changed_context[0][0:10] = 12.0
    controller = AssociativeController(memory_config=AssociativeMemoryConfig(
        representation=CANDIDATE_LOCAL_V1, trace_horizon=1))
    candidates = controller._candidates(profiles)
    changed_candidates = controller._candidates(changed_context)
    assert candidates and changed_candidates
    candidate, changed_candidate = candidates[-1], changed_candidates[-1]
    action, changed_action = _directed_action(candidate.center_bearing_rad), _directed_action(changed_candidate.center_bearing_rad)
    local_key = association_key(profiles, 0.75, candidate, action, controller.memory_config)
    changed_local_key = association_key(changed_context, 0.75, changed_candidate, changed_action, controller.memory_config)
    historical = AssociativeMemoryConfig()
    scene_key = association_key(profiles, 0.75, candidate, action, historical)
    changed_scene_key = association_key(changed_context, 0.75, changed_candidate, changed_action, historical)
    assert len(local_key) == 6 and len(scene_key) == 14
    assert local_key == changed_local_key and scene_key != changed_scene_key
    state, _ = update_after_transition(controller.new_memory_state(), issued_approach_key=local_key,
                                       energy_before=0.75, energy_after=1.0, config=controller.memory_config)
    value, _ = score(state, changed_local_key, controller.memory_config)
    assert value > 0.0
    historical_state, _ = update_after_transition(new_memory_state(historical), issued_approach_key=scene_key,
                                                  energy_before=0.75, energy_after=1.0, config=historical)
    historical_value, _ = score(historical_state, changed_scene_key, historical)
    assert historical_value == 0.0
    with pytest.raises(ValueError, match="representation"):
        score(state, local_key, historical)


@pytest.mark.parametrize("kind,instinct_state", (
    ("two", new_state()), ("avoid", new_state()), ("explore", new_state()),
    ("persist", InstinctState(mode="persist", cue_offset_rad=0.3, lost_age=0)),
))
def test_controller_rejects_mismatched_state_before_all_decision_paths(kind, instinct_state):
    controller = AssociativeController(memory_config=AssociativeMemoryConfig(representation=CANDIDATE_LOCAL_V1))
    supplied = new_memory_state(AssociativeMemoryConfig(representation=SCENE_CONTEXT_V1))
    generator = np.random.default_rng(23)
    before_rng = generator.bit_generator.state
    with pytest.raises(ValueError, match="representation"):
        controller.decide(ray_profiles=_profiles(kind), energy=0.75, instinct_state=instinct_state,
                          rng=generator, memory_state=supplied)
    assert generator.bit_generator.state == before_rng
    assert supplied == new_memory_state(AssociativeMemoryConfig(representation=SCENE_CONTEXT_V1))


def test_controller_rejects_mismatched_state_for_disabled_decision_and_completion():
    controller = AssociativeController(enabled=False,
                                       memory_config=AssociativeMemoryConfig(representation=CANDIDATE_LOCAL_V1))
    supplied = new_memory_state(AssociativeMemoryConfig(representation=SCENE_CONTEXT_V1))
    generator = np.random.default_rng(29)
    before_rng = generator.bit_generator.state
    with pytest.raises(ValueError, match="representation"):
        controller.decide(ray_profiles=_profiles(), energy=0.75, instinct_state=new_state(),
                          rng=generator, memory_state=supplied)
    with pytest.raises(ValueError, match="representation"):
        controller.complete(supplied, selected_key=None, mode="explore", energy_before=0.75, energy_after=0.7)
    assert generator.bit_generator.state == before_rng and supplied.representation == SCENE_CONTEXT_V1
    valid = controller.decide(ray_profiles=_profiles("avoid"), energy=0.75, instinct_state=new_state(),
                              rng=np.random.default_rng(29))
    assert valid.memory_state.representation == CANDIDATE_LOCAL_V1


def test_candidate_local_executed_experience_revises_and_reacquires_selection():
    """Controlled probes inspect a history built only from immediately selected keys."""
    config = AssociativeMemoryConfig(representation=CANDIDATE_LOCAL_V1)
    controller = AssociativeController(memory_config=config)
    energy, instinct_state, memory = 0.75, new_state(), controller.new_memory_state()

    # Controlled exposure: the right compact candidate is the only permitted approach choice.
    acquired = controller.decide(ray_profiles=_profiles("right"), energy=energy,
                                 instinct_state=instinct_state, rng=np.random.default_rng(2), memory_state=memory)
    assert acquired.selected_key is not None and acquired.decision.mode == MODE_APPROACH
    memory, update = controller.complete(acquired.memory_state, selected_key=acquired.selected_key,
                                         mode=acquired.decision.mode, energy_before=energy, energy_after=0.9)
    assert update is not None and update.credited_keys == (acquired.selected_key,)
    assert memory.entries[0].value == pytest.approx(0.075)  # 0 + 0.5 * (0.15 - 0)
    energy, instinct_state = 0.9, acquired.decision.state

    # Fixed-input probe, not another training transition: positive retained experience changes
    # the actual issued two-candidate command relative to the same ROM proposal.
    positive_probe = controller.decide(ray_profiles=_profiles(), energy=energy, instinct_state=new_state(),
                                       rng=np.random.default_rng(2), memory_state=memory)
    assert positive_probe.selected_key == acquired.selected_key
    assert positive_probe.decision.action != positive_probe.rom_decision.action

    # This executed selected choice receives contrary bodily evidence; no rejected key is credited.
    contrary = controller.decide(ray_profiles=_profiles(), energy=energy, instinct_state=instinct_state,
                                 rng=np.random.default_rng(2), memory_state=memory)
    assert contrary.selected_key == acquired.selected_key
    memory, update = controller.complete(contrary.memory_state, selected_key=contrary.selected_key,
                                         mode=contrary.decision.mode, energy_before=energy, energy_after=0.823)
    assert update is not None and update.credited_keys == (contrary.selected_key,)
    value = next(entry.value for entry in memory.entries if entry.key == contrary.selected_key)
    assert value == pytest.approx(-0.001)  # 0.075 + 0.5 * (-0.077 - 0.075)
    energy, instinct_state = 0.823, contrary.decision.state

    revised_probe = controller.decide(ray_profiles=_profiles(), energy=energy, instinct_state=new_state(),
                                      rng=np.random.default_rng(2), memory_state=memory)
    assert revised_probe.decision.action == revised_probe.rom_decision.action

    # A controlled encounter gives the now-selected competing visible candidate a negative
    # consequence. This is again the actual selected key, never a substituted credit.
    competitor = controller.decide(ray_profiles=_profiles("right"), energy=energy,
                                   instinct_state=instinct_state, rng=np.random.default_rng(2), memory_state=memory)
    assert competitor.selected_key != acquired.selected_key
    memory, update = controller.complete(competitor.memory_state, selected_key=competitor.selected_key,
                                         mode=competitor.decision.mode, energy_before=energy, energy_after=0.76)
    assert update is not None and update.credited_keys == tuple(sorted((acquired.selected_key, competitor.selected_key)))
    energy, instinct_state = 0.76, competitor.decision.state

    # A later controlled re-encounter actually selects the previously revised right candidate.
    favorable = controller.decide(ray_profiles=_profiles("right"), energy=energy,
                                  instinct_state=instinct_state, rng=np.random.default_rng(2), memory_state=memory)
    assert favorable.selected_key == acquired.selected_key
    memory, update = controller.complete(favorable.memory_state, selected_key=favorable.selected_key,
                                         mode=favorable.decision.mode, energy_before=energy, energy_after=0.86)
    assert update is not None and favorable.selected_key in update.credited_keys
    value = next(entry.value for entry in memory.entries if entry.key == favorable.selected_key)
    assert value > 0.0

    restored_probe = controller.decide(ray_profiles=_profiles(), energy=0.86, instinct_state=new_state(),
                                       rng=np.random.default_rng(2), memory_state=memory)
    assert restored_probe.decision.action != restored_probe.rom_decision.action


def test_acquired_history_changes_only_a_permitted_approach_choice():
    controller = AssociativeController(enabled=True)
    initial = controller.new_memory_state()
    training_profiles = _profiles()
    training_energy = 0.75
    base = controller.decide(ray_profiles=training_profiles, energy=training_energy, instinct_state=new_state(),
                             rng=np.random.default_rng(2), memory_state=initial)
    alternative_candidate = controller._candidates(training_profiles)[-1]
    alternative_action = _directed_action(alternative_candidate.center_bearing_rad)
    alternative = association_key(training_profiles, training_energy, alternative_candidate,
                                  alternative_action, controller.memory_config)
    assert alternative == base.candidate_scores[-1].key
    memory = initial
    # These are synthetic permitted completed experiences, not S0 survival observations. Each
    # uses the same local observation, selected candidate/action, and energy represented by key.
    for _ in range(4):
        memory, _ = update_after_transition(memory, issued_approach_key=alternative,
                                            energy_before=training_energy, energy_after=1.0,
                                            config=controller.memory_config)
    changed = controller.decide(ray_profiles=training_profiles, energy=training_energy, instinct_state=new_state(),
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


@pytest.mark.parametrize("representation", (SCENE_CONTEXT_V1, CANDIDATE_LOCAL_V1))
def test_integrated_outcome_updates_once_and_lifetimes_are_independent(representation):
    controller = AssociativeController(enabled=True,
                                       memory_config=AssociativeMemoryConfig(representation=representation))
    food = StaticFood(Food(2.9, 5.0, 0.4, "site"), energy_yield=0.5)
    config = StaticForagingConfig(World(12.0, 10.0), (food,), metabolic_cost=0.1)
    first = new_lifetime(config, BodyPose(2.0, 5.0, 0.0), energy=0.5, controller=controller)
    result = transition(first, config, controller=controller, controller_rng=np.random.default_rng(9))
    assert result.observer.memory_update is not None
    assert result.observer.memory_update.reward == pytest.approx(result.observer.final_energy - 0.5)
    assert result.state.memory_state is not None and result.state.memory_state.entries
    assert result.state.memory_state.representation == representation
    assert result.observer.memory_update.credited_keys == (result.state.memory_state.trace[-1].key,)
    before_diagnostic = result.state.memory_state
    # Reading a new observation has no update side effect.
    observe(result.state, config)
    assert result.state.memory_state == before_diagnostic
    newborn = new_lifetime(config, BodyPose(2.0, 2.0, 0.0), controller=controller)
    assert newborn.memory_state == controller.new_memory_state()
    assert result.state.memory_state != newborn.memory_state


class _RecordingController:
    """Test-only wrapper that records the exact allowed observation passed to selection."""

    def __init__(self, enabled):
        self.delegate = AssociativeController(enabled=enabled)
        self.observations = []

    def new_memory_state(self):
        return self.delegate.new_memory_state()

    def decide(self, **kwargs):
        self.observations.append(tuple(np.array(profile, copy=True) for profile in kwargs["ray_profiles"]))
        return self.delegate.decide(**kwargs)

    def complete(self, *args, **kwargs):
        return self.delegate.complete(*args, **kwargs)


@pytest.mark.parametrize("enabled", (False, True))
def test_reappearance_is_prepared_before_memory_controller_selection(enabled):
    controller = _RecordingController(enabled)
    food = StaticFood(Food(4.8, 5.0, 0.4, "site"), energy_yield=0.2, reappearance_delay=0)
    config = StaticForagingConfig(World(12.0, 10.0), (food,), metabolic_cost=0.01)
    first = new_lifetime(config, BodyPose(4.0, 5.0, 0.0), controller=controller)
    consumed = transition(first, config, action=(0.0, 0.0))
    depleted_observation = observe(consumed.state, config)
    expected_prepared = replace(consumed.state, foods=tuple(
        replace(item, available=True, reappears_at_step=None) for item in consumed.state.foods))
    expected_observation = observe(expected_prepared, config)
    assert not np.allclose(expected_observation.ray_profiles[0], depleted_observation.ray_profiles[0])
    prepared = transition(consumed.state, config, controller=controller, controller_rng=np.random.default_rng(3))
    recorded = controller.observations[-1]
    np.testing.assert_allclose(recorded[0], expected_observation.ray_profiles[0], rtol=0.0, atol=1e-12)
    np.testing.assert_allclose(recorded[1], expected_observation.ray_profiles[1], rtol=0.0, atol=1e-12)
    assert not np.allclose(recorded[0], depleted_observation.ray_profiles[0])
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
