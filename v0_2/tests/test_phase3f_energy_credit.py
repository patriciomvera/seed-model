"""Phase 3-F revised path: full-episode Monte Carlo credit, and what may never enter it.

An off-by-one in the indexing here would silently change the scientific contract, so both
endpoints of the return vector are pinned explicitly and the monotonicity claim is checked
over every one of the 192 possible contact times rather than at sampled points.
"""

from __future__ import annotations

import pytest
import torch

from seed_world import phase3f_config as p3f
from seed_world import phase3f_energy_agent as AG
from seed_world import phase3f_energy_config as cfg
from seed_world import phase3f_energy_credit as CR
from seed_world import phase3f_energy_episodes as EP
from seed_world import phase3f_roles as RL
from seed_world import phase3f_value as VL
from seed_world.pipeline import renderer_for_world

from tests.fake_encoder import FakeEncoder

FIXTURE_ENERGY = 12 * cfg.METABOLIC_DECREMENT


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


# ---------------------------------------------------------------------------
# The targets, and their indexing.
# ---------------------------------------------------------------------------

def test_a_fed_episode_gets_the_exact_discounted_terminal_targets():
    returns = CR.monte_carlo_returns(5, fed=True)
    assert len(returns) == 5
    for t, value in enumerate(returns):
        assert value == pytest.approx(cfg.GAMMA ** (5 - 1 - t) * cfg.R_FOOD)


def test_a_starved_episode_gets_exactly_zero_everywhere():
    assert CR.monte_carlo_returns(7, fed=False) == [0.0] * 7
    assert all(v == cfg.R_STARVED for v in CR.monte_carlo_returns(7, fed=False))


def test_the_terminal_transition_receives_exactly_r_food():
    for total in (1, 2, 17, cfg.MAX_TRANSITIONS):
        returns = CR.monte_carlo_returns(total, fed=True)
        assert returns[-1] == pytest.approx(cfg.R_FOOD, abs=0.0)


def test_the_first_transition_of_a_fed_episode_is_the_most_discounted():
    total = 20
    returns = CR.monte_carlo_returns(total, fed=True)
    assert returns[0] == pytest.approx(cfg.GAMMA ** (total - 1))
    assert returns[0] < returns[-1]


def test_zero_based_indexing_agrees_with_the_amendments_one_based_form():
    # The amendment writes G_t = gamma**(T - t) with t in [1, T]; the code uses
    # G_t = gamma**(T - 1 - t) with t in [0, T-1]. They must be the same vector.
    total = 11
    zero_based = CR.monte_carlo_returns(total, fed=True)
    one_based = [cfg.GAMMA ** (total - t) * cfg.R_FOOD for t in range(1, total + 1)]
    assert zero_based == pytest.approx(one_based)


def test_a_zero_transition_episode_produces_no_targets():
    assert CR.monte_carlo_returns(0, fed=True) == []
    assert CR.monte_carlo_returns(0, fed=False) == []


def test_a_negative_transition_count_is_refused():
    with pytest.raises(CR.CreditError):
        CR.monte_carlo_returns(-1, fed=True)


def test_earlier_food_is_always_more_valuable_across_all_192_contact_times():
    report = CR.assert_earlier_is_better()
    assert report["n_contact_times_checked"] == cfg.MAX_TRANSITIONS == 192
    assert report["strictly_decreasing"]
    values = [CR.return_from_episode_start(k) for k in range(cfg.MAX_TRANSITIONS)]
    assert values == sorted(values, reverse=True)
    assert len(set(values)) == len(values), "no two contact times may tie"


def test_the_historical_reward_rule_would_have_failed_the_monotonicity_guard():
    """The defect the constant pulse removes, demonstrated rather than asserted.

    Under the historical ``r_drive = h_t`` the return from the episode start RISES for the
    first few contact times, so feeding immediately was worth strictly less than feeding on
    the fourth transition.
    """
    def historical(k: int) -> float:
        hunger = min(1.0, p3f.HUNGER_INITIAL + k * p3f.HUNGER_INCREMENT)
        return p3f.TD_DISCOUNT ** k * hunger

    values = [historical(k) for k in range(cfg.MAX_TRANSITIONS)]
    assert values[1] > values[0], "the historical rule paid a premium for waiting"
    assert values != sorted(values, reverse=True)
    # The revised rule has no such region.
    revised = [CR.return_from_episode_start(k) for k in range(cfg.MAX_TRANSITIONS)]
    assert revised == sorted(revised, reverse=True)


# ---------------------------------------------------------------------------
# The pass itself.
# ---------------------------------------------------------------------------

def _lived(n: int, belief_dim: int = 256):
    return [CR.LivedTransition(belief=torch.zeros(1, belief_dim), energy_t=0.5,
                               hunger_t=0.5, nominal_action=(0.0, 0.4),
                               effective_action=(0.0, 0.2), prediction_error=0.1)
            for _ in range(n)]


def test_exactly_one_backward_pass_per_episode():
    value = VL.build_value(256, seed=0)
    learner = CR.EpisodicValueLearner(value)
    record = learner.learn_from_episode(_lived(6), fed=True, outcome=cfg.OUTCOME_FED)
    assert learner.n_passes == 1
    assert record.n_updates == 6
    assert record.as_record()["passes"] == cfg.BACKWARD_PASSES_PER_EPISODE == 1
    assert not cfg.MULTI_PASS_REPLAY


def test_the_backward_pass_changes_the_value_weights():
    value = VL.build_value(256, seed=0)
    learner = CR.EpisodicValueLearner(value)
    record = learner.learn_from_episode(_lived(4), fed=True, outcome=cfg.OUTCOME_FED)
    assert record.value_state_changed


def test_a_starved_pass_uses_terminal_target_zero():
    value = VL.build_value(256, seed=0)
    learner = CR.EpisodicValueLearner(value)
    record = learner.learn_from_episode(_lived(5), fed=False,
                                        outcome=cfg.OUTCOME_STARVED)
    assert record.terminal_target == 0.0
    assert record.first_target == 0.0
    assert learner.summary()["starved_targets_all_zero"]


def test_the_value_optimizer_lineage_is_unchanged():
    value = VL.build_value(256, seed=0)
    learner = CR.EpisodicValueLearner(value)
    assert isinstance(learner.optimizer, torch.optim.AdamW)
    group = learner.optimizer.param_groups[0]
    assert group["lr"] == p3f.VALUE_LEARNING_RATE == cfg.VALUE_LEARNING_RATE
    assert group["weight_decay"] == p3f.WEIGHT_DECAY
    assert cfg.OPTIMIZER == p3f.OPTIMIZER


def test_the_episode_buffer_holds_one_episode_and_clears():
    buffer = CR.EpisodeBuffer()
    for item in _lived(3):
        buffer.append(item)
    assert len(buffer) == 3
    assert len(buffer.close()) == 3
    assert len(buffer) == 0, "the lived episode may never be replayed twice"
    assert buffer.n_episodes_closed == 1


# ---------------------------------------------------------------------------
# What may never enter.
# ---------------------------------------------------------------------------

def test_the_credit_module_imports_no_world_module():
    report = CR.assert_world_free()
    assert not report["referenced"]
    assert "phase3f_energy_food" in report["forbidden_modules"]
    assert "phase3f_energy_episodes" in report["forbidden_modules"]


def test_a_payload_carrying_a_god_s_eye_field_is_refused():
    for bad in ("food_position", "agent_food_bearing", "agent_food_distance", "pose_t",
                "layout_id", "start_distance_to_food"):
        with pytest.raises(CR.CreditError):
            CR.assert_payload_clean({bad: 1.0, "hunger_t": 0.5})


def test_the_lived_transition_has_no_field_for_privileged_state():
    fields = set(CR.LivedTransition.fields())
    assert fields.isdisjoint(CR.FORBIDDEN_PAYLOAD_FIELDS)
    assert fields == {"belief", "energy_t", "hunger_t", "nominal_action",
                      "effective_action", "prediction_error"}
    CR.assert_payload_clean(_lived(2))


def test_no_future_information_reaches_action_selection(env, encoder):
    """The value head is read during the bout and written only after the terminal event.

    If a target computed from a later transition could reach an earlier decision, the
    parameter hash would have to move mid-episode. It does not.
    """
    agent = AG.build_agent(cfg.CONDITION_TWO_EYE, 0)
    forced = EP.ForcedOutcome(kind=cfg.OUTCOME_FED, at_transition=6,
                              start_energy=FIXTURE_ENERGY, namespace="test")
    before = agent.state_hashes()["value"]
    passes_before = agent.credit.n_passes
    trace = AG.run_foraging_episode(
        agent, env, encoder=encoder, renderer_for=renderer_for_world,
        role=cfg.ROLE_TRAINING, episode=0, learning=True, bootstrap=False, forced=forced,
        record_kind="test")
    after = agent.state_hashes()["value"]
    assert agent.credit.n_passes == passes_before + 1, "exactly one pass, at the end"
    assert before != after, "the pass must actually have moved the value weights"
    assert trace.ordering["value_updated_only_after_terminal_event"]
    assert trace.backward_pass["n_updates"] == trace.outcome.n_transitions


def test_the_causal_predict_score_update_order_is_enforced(env, encoder):
    agent = AG.build_agent(cfg.CONDITION_TWO_EYE, 0)
    loop = AG.CausalLoop(agent, learning=True)
    belief = agent.integrator.initial(1)
    z = torch.zeros(1, 768)
    action = torch.zeros(1, 2)
    with pytest.raises(AG.CausalOrderViolation):
        loop.score(z)
    loop.predict(belief, z, action)
    with pytest.raises(AG.CausalOrderViolation):
        loop.predict(belief, z, action)
    with pytest.raises(AG.CausalOrderViolation):
        loop.update()


def test_the_ordering_proof_is_zero_to_n_minus_one(env, encoder):
    agent = AG.build_agent(cfg.CONDITION_TWO_EYE, 0)
    forced = EP.ForcedOutcome(kind=cfg.OUTCOME_STARVED, start_energy=FIXTURE_ENERGY,
                              namespace="test")
    trace = AG.run_foraging_episode(
        agent, env, encoder=encoder, renderer_for=renderer_for_world,
        role=cfg.ROLE_TRAINING, episode=0, learning=True, bootstrap=False, forced=forced,
        record_kind="test")
    proof = trace.ordering
    assert proof["updates_at_prediction_is_0_to_n_minus_1"]
    assert proof["n_predictions"] == proof["n_updates"] == trace.outcome.n_transitions


def test_the_credit_manifest_records_the_rule_and_its_guards():
    content = CR.build_credit_manifest()["content"]
    assert content["rule"] == cfg.CREDIT_ASSIGNMENT_RULE == "full_episode_monte_carlo"
    assert content["supersedes"] == "TD(0)-only food credit with no replay"
    assert content["backward_passes_per_episode"] == 1
    assert content["multi_pass_replay"] is False
    assert content["external_consolidation_dataset"] is None
    assert content["monotonicity_guard"]["strictly_decreasing"]
    assert content["optimizer_lineage_unchanged"]
    assert content["indexing"]["zero_based"]
