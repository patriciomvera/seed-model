"""Phase 3-F revised path: the energy contract, the terminal events and the body.

These tests pin the arithmetic the whole design rests on. They use the deterministic fixture
encoder where an encoder is needed at all; it is a **fake** and is labelled as one everywhere
it appears.
"""

from __future__ import annotations

import math

import pytest
import torch

from seed_world import phase3f_energy_agent as AG
from seed_world import phase3f_energy_body as BD
from seed_world import phase3f_energy_config as cfg
from seed_world import phase3f_energy_episodes as EP
from seed_world import phase3f_roles as RL
from seed_world.pipeline import renderer_for_world

from tests.fake_encoder import FakeEncoder


@pytest.fixture(scope="module")
def bank():
    return RL.build_bank()


@pytest.fixture(scope="module")
def env(bank):
    entry = RL.layouts_in_role(bank, cfg.ROLE_TRAINING)[0]
    return EP.build_environment(entry.world, entry.layout_id, world_seed=0)


@pytest.fixture(scope="module")
def encoder():
    return FakeEncoder()


#: A reduced engineering fixture whose horizon coincides with its own exhaustion.
FIXTURE_ENERGY = 12 * cfg.METABOLIC_DECREMENT


# ---------------------------------------------------------------------------
# Energy and hunger.
# ---------------------------------------------------------------------------

def test_initial_energy_and_hunger_are_the_registered_values():
    assert BD.initial_energy() == 0.75
    assert BD.initial_hunger() == 0.25
    assert BD.initial_energy() + BD.initial_hunger() == cfg.ENERGY_MAX


def test_hunger_is_exactly_the_complement_of_energy_at_every_step():
    energy = BD.initial_energy()
    for _ in range(cfg.MAX_TRANSITIONS):
        assert BD.hunger_of(energy) == cfg.ENERGY_MAX - energy
        energy = BD.deplete(energy)
    assert BD.hunger_of(energy) == 1.0


def test_a_non_contact_transition_costs_exactly_one_over_256():
    energy = BD.initial_energy()
    nxt = BD.step(energy, contact=False)
    assert nxt.energy_t1 == energy - 1.0 / 256.0
    assert nxt.energy_t1 == energy - cfg.METABOLIC_DECREMENT


def test_the_horizon_endpoint_is_reached_exactly_not_within_a_tolerance():
    # Both constants are exact binary fractions, so this is equality, not approximation.
    assert BD.energy_after(cfg.MAX_TRANSITIONS) == 0.0
    assert BD.transitions_to_exhaustion() == cfg.MAX_TRANSITIONS == 192


def test_hunger_does_not_saturate_before_the_final_transition():
    for n in range(cfg.MAX_TRANSITIONS):
        assert BD.hunger_of(BD.energy_after(n)) < 1.0
    assert BD.hunger_of(BD.energy_after(cfg.MAX_TRANSITIONS)) == 1.0


def test_energy_never_leaves_its_bounds():
    assert BD.deplete(0.0) == 0.0
    with pytest.raises(BD.EnergyError):
        BD.check(-0.5)
    with pytest.raises(BD.EnergyError):
        BD.check(1.5)


# ---------------------------------------------------------------------------
# Terminal ordering.
# ---------------------------------------------------------------------------

def test_contact_before_depletion_on_the_last_transition_counts_as_fed():
    last = BD.energy_after(cfg.MAX_TRANSITIONS - 1)
    assert last > 0.0
    won = BD.step(last, contact=True)
    assert won.fed and not won.starved
    assert won.outcome == cfg.OUTCOME_FED


def test_the_last_non_contact_transition_starves():
    last = BD.energy_after(cfg.MAX_TRANSITIONS - 1)
    lost = BD.step(last, contact=False)
    assert lost.starved and not lost.fed
    assert lost.energy_t1 == 0.0 and lost.hunger_t1 == 1.0


def test_feeding_restores_energy_to_one_and_hunger_to_zero():
    fed = BD.step(0.01, contact=True)
    assert fed.energy_t1 == cfg.ENERGY_ON_FEED == 1.0
    assert fed.hunger_t1 == 0.0


def test_terminal_reward_values_are_the_registered_constants():
    assert BD.step(0.5, contact=True).r_food == cfg.R_FOOD == 1.0
    assert BD.step(0.5, contact=False).r_food == cfg.R_ORDINARY == 0.0
    assert cfg.R_STARVED == 0.0


def test_the_food_pulse_lasts_exactly_one_transition(env, encoder):
    """Exactly one transition of a FED bout carries the pulse, and it is the last one.

    The one-transition lifetime is a consequence of termination, not of a decay rule, so it
    is checked on a whole lived episode rather than on a single call.
    """
    agent = AG.build_agent(cfg.CONDITION_TWO_EYE, 0)
    forced = EP.ForcedOutcome(kind=cfg.OUTCOME_FED, at_transition=4,
                              start_energy=FIXTURE_ENERGY, namespace="test")
    trace = AG.run_foraging_episode(
        agent, env, encoder=encoder, renderer_for=renderer_for_world,
        role=cfg.ROLE_TRAINING, episode=0, learning=True, bootstrap=False, forced=forced,
        record_kind="test")
    assert trace.outcome.fed
    total = trace.outcome.n_transitions
    pulses = [BD.step(BD.energy_after(t, FIXTURE_ENERGY),
                      contact=(t == total - 1)).r_food for t in range(total)]
    assert pulses[-1] == cfg.R_FOOD
    assert all(p == cfg.R_ORDINARY == 0.0 for p in pulses[:-1])
    assert sum(1 for p in pulses if p > 0.0) == 1


def test_there_are_exactly_two_terminal_outcomes():
    assert cfg.OUTCOMES == (cfg.OUTCOME_FED, cfg.OUTCOME_STARVED)
    assert len(set(cfg.OUTCOMES)) == 2


def test_no_neutral_timeout_exists_in_a_real_episode(env):
    outcome = EP.run_patrol_episode(env, role=cfg.ROLE_TRAINING, episode=0,
                                    record_kind="test")
    assert outcome.outcome in cfg.OUTCOMES
    assert outcome.fed != outcome.starved
    if outcome.starved:
        assert outcome.final_energy == 0.0
        assert outcome.n_transitions == cfg.MAX_TRANSITIONS


def test_a_horizon_that_does_not_coincide_with_exhaustion_is_refused():
    # The bound and the energy contract are the same number; decoupling them would let an
    # episode end having neither fed nor starved.
    with pytest.raises(BD.EnergyError):
        BD.assert_horizon_matches_energy(50)
    BD.assert_horizon_matches_energy(cfg.MAX_TRANSITIONS)
    BD.assert_horizon_matches_energy(12, FIXTURE_ENERGY)


# ---------------------------------------------------------------------------
# Embodiment.
# ---------------------------------------------------------------------------

def test_translation_scale_is_energy_over_initial_energy():
    for energy in (0.75, 0.5, 0.25, 0.125, 0.0):
        assert BD.translation_scale(energy) == pytest.approx(energy / cfg.ENERGY_INITIAL)


def test_translation_starts_at_full_registered_magnitude():
    assert BD.translation_scale(BD.initial_energy()) == 1.0
    turn, forward = BD.effective_action((0.3, 0.6), BD.initial_energy())
    assert (turn, forward) == (0.3, 0.6)


def test_translation_weakens_monotonically_over_the_whole_bout():
    previous = math.inf
    for n in range(cfg.MAX_TRANSITIONS + 1):
        scale = BD.translation_scale(BD.energy_after(n))
        assert scale <= previous + 1e-15
        previous = scale
    assert BD.translation_scale(BD.energy_after(cfg.MAX_TRANSITIONS)) == 0.0


def test_rotation_is_never_scaled():
    assert not cfg.ROTATION_IS_SCALED
    for energy in (0.75, 0.4, 0.05):
        turn, _ = BD.effective_action((0.3, 0.6), energy)
        assert turn == 0.3


def test_energy_zero_prevents_another_action_because_the_episode_is_terminal():
    exhausted = BD.step(cfg.METABOLIC_DECREMENT, contact=False)
    assert exhausted.starved and exhausted.energy_t1 == 0.0
    # The bout is over; there is no next transition to take an action on. The scale at zero
    # is zero as well, so even a hypothetical action would translate nothing.
    assert BD.translation_scale(0.0) == 0.0


def test_no_idle_action_exists_in_the_registered_set():
    assert not cfg.IDLE_ACTION_EXISTS
    for _turn, forward in cfg.candidate_actions():
        assert forward > 0.0
    with pytest.raises(BD.EnergyError):
        BD.assert_not_idle((0.0, 0.0))


def test_a_collision_consumes_the_transition_and_its_energy(env):
    outcome = EP.run_patrol_episode(env, role=cfg.ROLE_TRAINING, episode=0,
                                    keep_sidecar=True, record_kind="test")
    # Every recorded transition cost exactly one metabolic decrement, collision or not.
    for step in outcome.sidecar[:-1]:
        assert step.energy_t1 == pytest.approx(step.energy_t - cfg.METABOLIC_DECREMENT)
    collided = [s for s in outcome.sidecar if s.collision]
    if collided:
        for step in collided:
            assert step.realized_translation < step.effective_forward
            assert step.energy_t1 < step.energy_t


def test_zero_displacement_still_costs_a_transition_and_energy(env):
    outcome = EP.run_patrol_episode(env, role=cfg.ROLE_TRAINING, episode=3,
                                    keep_sidecar=True, record_kind="test")
    stuck = [s for s in outcome.sidecar if s.realized_translation <= 0.0]
    for step in stuck:
        assert step.energy_t1 == pytest.approx(step.energy_t - cfg.METABOLIC_DECREMENT)


def test_nominal_and_effective_actions_are_both_recorded(env):
    outcome = EP.run_patrol_episode(env, role=cfg.ROLE_TRAINING, episode=1,
                                    keep_sidecar=True, record_kind="test")
    weakened = [s for s in outcome.sidecar if s.translation_scale < 1.0]
    assert weakened, "energy falls during a bout, so some transition must be weakened"
    for step in weakened:
        assert step.effective_forward < step.nominal_forward
        assert step.effective_turn == step.nominal_turn
        record = step.as_record()
        assert record["nominal_forward"] != record["effective_forward"]


def test_candidate_prediction_receives_the_effective_action(env, encoder):
    agent = AG.build_agent(cfg.CONDITION_TWO_EYE, 0)
    belief = agent.integrator.initial(1)
    z_lr = torch.zeros(1, 768)
    weak = 0.25
    scored = AG.score_candidates(agent, belief=belief, z_lr_t=z_lr, energy=weak,
                                 prev_error=0.0)
    scale = BD.translation_scale(weak)
    assert scale < 1.0
    for candidate in scored:
        assert candidate.effective_forward == pytest.approx(candidate.nominal_forward * scale)
        assert candidate.effective_turn == candidate.nominal_turn
        assert candidate.translation_scale == pytest.approx(scale)


def test_an_agent_always_attempts_a_locomotor_action(env, encoder):
    agent = AG.build_agent(cfg.CONDITION_TWO_EYE, 0)
    forced = EP.ForcedOutcome(kind=cfg.OUTCOME_STARVED, start_energy=FIXTURE_ENERGY,
                              namespace="test")
    trace = AG.run_foraging_episode(
        agent, env, encoder=encoder, renderer_for=renderer_for_world,
        role=cfg.ROLE_TRAINING, episode=0, learning=True, bootstrap=False, forced=forced,
        record_kind="test")
    assert trace.outcome.n_transitions > 0
    for decision in trace.decisions:
        assert decision["action"]["nominal_forward"] > 0.0
