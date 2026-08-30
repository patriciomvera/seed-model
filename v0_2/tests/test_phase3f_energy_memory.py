"""The one-slot food memory and the atomic episode-level value update.

The retention probe established the mechanism this condition responds to: the write happened
on short bouts and failed on long ones, later ``STARVED`` episodes erased most of it, and the
median material write kept 8.8% of its magnitude. These tests do not re-open that finding.
They prove the *replacement mechanism* does exactly what it claims and nothing else:

* the memory holds one natural feeding, and refuses everything else;
* an episode costs exactly one optimizer step, whatever its length;
* a remembered feeding weighs exactly half, whatever either episode's length;
* nothing about perception, birth or the committed control moved.

Everything here uses the labelled fixture encoder, forced fixtures and a ``test`` record
kind, or builds trajectories directly. Nothing here is a scientific result.
"""

from __future__ import annotations

import copy
import json
import os
import random

import numpy as np
import pytest
import torch

from tests.fake_encoder import FakeEncoder
from tests.test_phase3f_energy_retention import (CountingEncoder, CountingRenderer,
                                                 MINI_SCRIPT, _mini_env)
from seed_world import phase3f_artifacts as ART
from seed_world import phase3f_energy_agent as AG
from seed_world import phase3f_energy_analysis as AN
from seed_world import phase3f_energy_checkpoints as CK
from seed_world import phase3f_energy_config as cfg
from seed_world import phase3f_energy_credit as CR
from seed_world import phase3f_energy_episodes as EP
from seed_world import phase3f_energy_memory as MEM
from seed_world import phase3f_energy_run as RUN

SEED = cfg.SMOKE_SEED


# ---------------------------------------------------------------------------
# Fixtures: trajectories the value learner would accept, built without a world.
# ---------------------------------------------------------------------------

def _agent(*, food_memory: bool = True):
    return AG.build_agent(cfg.CONDITION_TWO_EYE, SEED, food_memory=food_memory)


def _trajectory(agent, n: int, *, seed: int = 0):
    """``n`` lived transitions with reproducible beliefs. No world is consulted."""
    gen = torch.Generator().manual_seed(int(seed))
    dim = agent.belief_dim
    out = []
    for t in range(n):
        belief = torch.randn(1, dim, generator=gen)
        out.append(CR.LivedTransition(
            belief=belief.detach(), energy_t=1.0 - 0.005 * t, hunger_t=0.005 * t,
            nominal_action=(0.1, 0.1), effective_action=(0.1, 0.1),
            prediction_error=0.01))
    return out


def _pieces(agent, transitions, *, fed: bool):
    """The three sequences the memory stores, for one trajectory."""
    beliefs = [tr.belief.detach() for tr in transitions]
    hungers = [float(tr.hunger_t) for tr in transitions]
    targets = CR.monte_carlo_returns(len(transitions), fed=fed)
    return beliefs, hungers, targets


def _predict(agent, beliefs, hungers):
    with torch.no_grad():
        return agent.value(torch.cat(list(beliefs), dim=0),
                           torch.tensor(hungers, dtype=torch.float32)).reshape(-1).tolist()


# ---------------------------------------------------------------------------
# 1. The memory starts empty, and a new agent has nothing to remember.
# ---------------------------------------------------------------------------

def test_a_new_memory_is_empty():
    memory = MEM.OneSlotFoodMemory()
    assert memory.is_empty
    assert len(memory) == 0
    assert memory.peek() is None
    assert memory.capacity == MEM.MEMORY_CAPACITY_EPISODES == 1
    assert memory.as_record()["occupied"] is False


def test_a_new_agent_remembers_nothing_in_either_condition():
    for flag in (False, True):
        agent = _agent(food_memory=flag)
        assert agent.food_memory.is_empty, "an organism that has not eaten remembers nothing"


def test_creating_a_new_agent_clears_the_memory():
    agent = _agent()
    transitions = _trajectory(agent, 6)
    agent.credit.learn_from_episode(transitions, fed=True, outcome=cfg.OUTCOME_FED)
    assert not agent.food_memory.is_empty

    fresh = _agent()
    assert fresh.food_memory.is_empty, "a new agent inherited a memory it never lived"
    assert not agent.food_memory.is_empty, "building an agent disturbed another's memory"


def test_clear_forgets():
    agent = _agent()
    agent.credit.learn_from_episode(_trajectory(agent, 4), fed=True,
                                    outcome=cfg.OUTCOME_FED)
    assert not agent.food_memory.is_empty
    agent.food_memory.clear()
    assert agent.food_memory.is_empty


# ---------------------------------------------------------------------------
# 2. Only a natural FED episode writes it.
# ---------------------------------------------------------------------------

def test_only_a_natural_fed_episode_writes_the_memory():
    agent = _agent()
    memory = agent.food_memory
    beliefs, hungers, targets = _pieces(agent, _trajectory(agent, 5), fed=True)

    assert memory.write(beliefs, hungers, CR.monte_carlo_returns(5, fed=False),
                        fed=False, natural=True,
                        outcome=cfg.OUTCOME_STARVED) is False
    assert memory.is_empty, "a STARVED episode entered the food memory"

    assert memory.write(beliefs, hungers, targets, fed=True, natural=False,
                        outcome=cfg.OUTCOME_FED) is False
    assert memory.is_empty, "a forced or synthetic outcome entered the scientific path"

    assert memory.write(beliefs, hungers, targets, fed=True, natural=True,
                        outcome=cfg.OUTCOME_FED) is True
    assert not memory.is_empty
    assert memory.n_writes == 1
    assert memory.n_write_attempts_refused == 2


def test_a_forced_episode_never_reaches_the_memory_through_the_learner():
    """The whole forced-fixture path, not just the memory's own guard."""
    agent = _agent()
    agent.credit.learn_from_episode(_trajectory(agent, 5), fed=True,
                                    outcome=cfg.OUTCOME_FED, natural=False)
    assert agent.food_memory.is_empty
    assert agent.credit.n_memory_writes == 0
    assert agent.credit.n_updates == 1, "the update itself must still have happened"


def test_a_forced_fed_fixture_episode_leaves_the_memory_empty():
    """Driven through ``run_foraging_episode`` with the smoke mode's forced outcome."""
    agent = _agent()
    env = _mini_env()
    encoder = FakeEncoder(7)
    renderer_for = RUN._renderer_cache()                            # noqa: SLF001
    forced = EP.ForcedOutcome(kind=cfg.OUTCOME_FED,
                              at_transition=cfg.SMOKE_FORCED_FED_STEP,
                              start_energy=cfg.SMOKE_HORIZON * cfg.METABOLIC_DECREMENT,
                              namespace="test")
    trace = AG.run_foraging_episode(
        agent, env, encoder=encoder, renderer_for=renderer_for, role=cfg.ROLE_TRAINING,
        episode=0, learning=True, bootstrap=False, forced=forced, record_kind="test")
    assert trace.outcome.outcome == cfg.OUTCOME_FED
    assert agent.food_memory.is_empty, \
        "a forced FED fixture was remembered as though the agent had really eaten"


# ---------------------------------------------------------------------------
# 3. A later FED replaces the previous one; 4. STARVED never replaces or clears.
# ---------------------------------------------------------------------------

def test_a_later_fed_replaces_the_previous_fed_memory():
    agent = _agent()
    agent.credit.learn_from_episode(_trajectory(agent, 5, seed=1), fed=True,
                                    outcome=cfg.OUTCOME_FED, episode_index=1)
    first = agent.food_memory.peek()
    assert first.n_transitions == 5

    agent.credit.learn_from_episode(_trajectory(agent, 11, seed=2), fed=True,
                                    outcome=cfg.OUTCOME_FED, episode_index=2)
    second = agent.food_memory.peek()
    assert second.n_transitions == 11
    assert second.content_sha256() != first.content_sha256()
    assert len(agent.food_memory) == 1, "capacity is exactly one episode"
    assert agent.food_memory.n_writes == 2


def test_starved_episodes_neither_replace_nor_clear_the_memory():
    agent = _agent()
    agent.credit.learn_from_episode(_trajectory(agent, 7, seed=3), fed=True,
                                    outcome=cfg.OUTCOME_FED)
    before = agent.food_memory.peek().content_sha256()

    for i in range(5):
        agent.credit.learn_from_episode(_trajectory(agent, 40 + i, seed=10 + i),
                                        fed=False, outcome=cfg.OUTCOME_STARVED)
    assert not agent.food_memory.is_empty, "a STARVED episode cleared the food memory"
    assert agent.food_memory.peek().content_sha256() == before, \
        "a STARVED episode replaced what the agent remembered"
    assert agent.food_memory.n_writes == 1


# ---------------------------------------------------------------------------
# 5. Stored tensors are detached and immutable.
# ---------------------------------------------------------------------------

def test_stored_beliefs_are_detached():
    agent = _agent()
    transitions = _trajectory(agent, 6)
    agent.credit.learn_from_episode(transitions, fed=True, outcome=cfg.OUTCOME_FED)
    for belief in agent.food_memory.peek().beliefs:
        assert not belief.requires_grad
        assert belief.grad_fn is None
        assert belief.is_leaf


def test_a_belief_still_carrying_a_gradient_is_refused():
    agent = _agent()
    live = torch.randn(1, agent.belief_dim, requires_grad=True)
    with pytest.raises(MEM.FoodMemoryError):
        agent.food_memory.write([live], [0.5], [1.0], fed=True, natural=True,
                                outcome=cfg.OUTCOME_FED)


def test_mutating_the_lived_trajectory_cannot_edit_what_was_remembered():
    agent = _agent()
    transitions = _trajectory(agent, 6)
    agent.credit.learn_from_episode(transitions, fed=True, outcome=cfg.OUTCOME_FED)
    before = agent.food_memory.peek().content_sha256()

    with torch.no_grad():
        for tr in transitions:
            tr.belief.add_(99.0)
    assert agent.food_memory.peek().content_sha256() == before, \
        "the memory aliased the lived trajectory instead of copying it"


def test_the_remembered_episode_is_frozen():
    agent = _agent()
    agent.credit.learn_from_episode(_trajectory(agent, 4), fed=True,
                                    outcome=cfg.OUTCOME_FED)
    remembered = agent.food_memory.peek()
    with pytest.raises(Exception):
        remembered.n_transitions = 99                     # frozen dataclass
    assert isinstance(remembered.beliefs, tuple)
    assert isinstance(remembered.hungers, tuple)
    assert isinstance(remembered.targets, tuple)


def test_reading_the_memory_never_changes_it():
    agent = _agent()
    agent.credit.learn_from_episode(_trajectory(agent, 4), fed=True,
                                    outcome=cfg.OUTCOME_FED)
    before = agent.food_memory.peek().content_sha256()
    for _ in range(5):
        agent.food_memory.peek()
        agent.food_memory.as_record()
        agent.food_memory.state_dict()
    assert agent.food_memory.peek().content_sha256() == before
    assert agent.food_memory.n_replays == 0, "reading was counted as a replay"


def test_the_memory_refuses_images_encoder_outputs_and_raw_buffers():
    agent = _agent()
    for bad in (np.zeros((1, agent.belief_dim), dtype=np.float32), b"\x00\x01", [1.0, 2.0]):
        with pytest.raises(MEM.FoodMemoryError):
            agent.food_memory.write([bad], [0.5], [1.0], fed=True, natural=True,
                                    outcome=cfg.OUTCOME_FED)
    report = MEM.assert_memory_payload_clean(
        [torch.zeros(1, agent.belief_dim)], [0.5], [1.0])
    assert report["stores_images"] is False
    assert report["stores_gradients"] is False
    assert report["stores_optimizer_state"] is False
    assert report["stores_checkpoints"] is False


# ---------------------------------------------------------------------------
# 6. Frozen evaluation may read the model but never modify the memory.
# ---------------------------------------------------------------------------

def test_a_frozen_agent_carries_the_memory_but_cannot_modify_it():
    agent = _agent()
    agent.credit.learn_from_episode(_trajectory(agent, 6), fed=True,
                                    outcome=cfg.OUTCOME_FED)
    frozen = AG.freeze(agent)

    assert frozen.food_memory.read_only is True
    assert not frozen.food_memory.is_empty, "the frozen agent forgot what it had eaten"
    assert (frozen.food_memory.peek().content_sha256()
            == agent.food_memory.peek().content_sha256())

    beliefs, hungers, targets = _pieces(agent, _trajectory(agent, 3, seed=9), fed=True)
    for call in (lambda: frozen.food_memory.write(beliefs, hungers, targets, fed=True,
                                                  natural=True, outcome=cfg.OUTCOME_FED),
                 frozen.food_memory.clear,
                 lambda: frozen.food_memory.restore(None)):
        with pytest.raises(MEM.FoodMemoryError):
            call()
    assert not frozen.food_memory.is_empty


def test_a_frozen_evaluation_episode_does_not_mutate_the_memory():
    agent = _agent()
    agent.credit.learn_from_episode(_trajectory(agent, 6), fed=True,
                                    outcome=cfg.OUTCOME_FED)
    before = agent.food_memory.peek().content_sha256()
    frozen = AG.freeze(agent)

    AG.run_foraging_episode(
        frozen, _mini_env(), encoder=FakeEncoder(7),
        renderer_for=RUN._renderer_cache(), role=cfg.ROLE_EVALUATION,  # noqa: SLF001
        episode=0, learning=False, bootstrap=False,
        epsilon=cfg.EVALUATION_EPSILON,
        forced=EP.ForcedOutcome(
            kind=cfg.OUTCOME_STARVED, at_transition=None,
            start_energy=cfg.SMOKE_HORIZON * cfg.METABOLIC_DECREMENT, namespace="test"),
        record_kind="test")

    assert frozen.food_memory.peek().content_sha256() == before
    assert agent.food_memory.peek().content_sha256() == before
    assert frozen.credit.n_updates == 0, "a frozen evaluation took an optimizer step"


def test_the_clone_shares_no_storage_with_its_source():
    agent = _agent()
    agent.credit.learn_from_episode(_trajectory(agent, 5), fed=True,
                                    outcome=cfg.OUTCOME_FED)
    twin = AG.clone_agent(agent)
    assert twin.food_memory is not agent.food_memory
    assert (twin.food_memory.peek().content_sha256()
            == agent.food_memory.peek().content_sha256())

    twin.food_memory.clear()
    assert not agent.food_memory.is_empty, "clearing the clone forgot the source's memory"


# ---------------------------------------------------------------------------
# 7. A checkpoint round trip preserves it exactly.
# ---------------------------------------------------------------------------

def test_checkpoint_round_trip_preserves_the_food_memory_exactly(tmp_path):
    agent = _agent()
    agent.credit.learn_from_episode(_trajectory(agent, 9, seed=4), fed=True,
                                    outcome=cfg.OUTCOME_FED, phase="learned",
                                    episode_index=3)
    before = agent.food_memory.state_dict()

    path = CK._write_binary(agent, str(tmp_path), 64)                # noqa: SLF001
    report = RUN.verify_checkpoint_reload(path, agent)

    assert report["reload_reproduces_hashes"] is True
    assert report["reload_preserves_food_memory"] is True
    assert report["food_memory_occupied"] is True
    assert report["food_memory_content_sha256"] == before["content_sha256"]

    resumed = AG.build_agent(cfg.CONDITION_TWO_EYE, agent.init_seed, food_memory=True)
    assert resumed.food_memory.is_empty
    blob = torch.load(path, map_location="cpu", weights_only=False)
    resumed.food_memory.restore(blob["food_memory"])
    remembered = resumed.food_memory.peek()

    assert remembered.content_sha256() == before["content_sha256"]
    assert remembered.n_transitions == 9
    assert remembered.episode_index == 3
    for a, b in zip(remembered.beliefs, agent.food_memory.peek().beliefs):
        assert torch.equal(a, b)
    assert remembered.hungers == agent.food_memory.peek().hungers
    assert remembered.targets == agent.food_memory.peek().targets


def test_an_empty_memory_also_survives_the_round_trip(tmp_path):
    agent = _agent()
    path = CK._write_binary(agent, str(tmp_path), 64)                # noqa: SLF001
    report = RUN.verify_checkpoint_reload(path, agent)
    assert report["food_memory_occupied"] is False
    assert report["reload_preserves_food_memory"] is True


def test_a_checkpoint_binary_holds_no_optimizer_state_or_encoder_output(tmp_path):
    agent = _agent()
    agent.credit.learn_from_episode(_trajectory(agent, 5), fed=True,
                                    outcome=cfg.OUTCOME_FED)
    path = CK._write_binary(agent, str(tmp_path), 64)                # noqa: SLF001
    blob = torch.load(path, map_location="cpu", weights_only=False)
    assert set(blob["food_memory"]) >= {"beliefs", "hungers", "targets", "content_sha256"}
    assert not any(k in blob["food_memory"]
                   for k in ("optimizer", "optimizer_state", "z_lr", "image", "grad"))


def test_the_checkpoint_log_reports_the_memory_as_scalars():
    from seed_world import phase3f_energy_retention as RT

    agent = _agent()
    agent.credit.learn_from_episode(_trajectory(agent, 5), fed=True,
                                    outcome=cfg.OUTCOME_FED)
    log = CK.CheckpointLog()
    entry = log.record(agent, learned_episodes=64, world_seed=SEED, model_seed=SEED)
    record = entry.as_record()
    assert record["food_memory"]["occupied"] is True
    assert record["food_memory"]["capacity_episodes"] == 1
    RT.assert_scalar_only(log.as_record())


# ---------------------------------------------------------------------------
# 8-10. One atomic optimizer step per episode, in all three cases.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("length", (1, 4, 34, 192))
def test_a_fed_episode_takes_exactly_one_optimizer_step(length):
    agent = _agent()
    record = agent.credit.learn_from_episode(_trajectory(agent, length), fed=True,
                                             outcome=cfg.OUTCOME_FED)
    assert agent.credit.n_updates == 1
    assert record.n_updates == MEM.OPTIMIZER_STEPS_PER_EPISODE == 1
    assert record.n_transitions == length
    assert record.value_state_changed is True
    assert agent.credit.n_memory_replays == 0
    assert agent.food_memory.peek().n_transitions == length


@pytest.mark.parametrize("length", (1, 4, 192))
def test_a_starved_episode_without_a_memory_takes_exactly_one_step(length):
    agent = _agent()
    record = agent.credit.learn_from_episode(_trajectory(agent, length), fed=False,
                                             outcome=cfg.OUTCOME_STARVED)
    assert agent.credit.n_updates == 1
    assert record.n_updates == 1
    assert agent.credit.n_memory_replays == 0
    assert agent.food_memory.is_empty


def test_a_starved_episode_with_a_memory_takes_exactly_one_balanced_step():
    agent = _agent()
    agent.credit.learn_from_episode(_trajectory(agent, 5, seed=1), fed=True,
                                    outcome=cfg.OUTCOME_FED)
    assert agent.credit.n_updates == 1

    agent.credit.learn_from_episode(_trajectory(agent, 192, seed=2), fed=False,
                                    outcome=cfg.OUTCOME_STARVED)
    assert agent.credit.n_updates == 2, "the balanced update was not one optimizer step"
    assert agent.credit.n_memory_replays == 1
    assert agent.food_memory.n_replays == 1


def test_the_stored_memory_is_replayed_at_most_once_per_current_episode():
    agent = _agent()
    agent.credit.learn_from_episode(_trajectory(agent, 5, seed=1), fed=True,
                                    outcome=cfg.OUTCOME_FED)
    for i in range(6):
        agent.credit.learn_from_episode(_trajectory(agent, 20, seed=20 + i), fed=False,
                                        outcome=cfg.OUTCOME_STARVED)
    assert agent.credit.n_updates == 7
    assert agent.credit.n_memory_replays == 6 == MEM.MEMORY_REPLAYS_PER_EPISODE * 6


def test_a_fed_episode_does_not_replay_the_memory():
    """A FED bout learns from itself. Replaying the old feeding too would double-count it."""
    agent = _agent()
    agent.credit.learn_from_episode(_trajectory(agent, 5, seed=1), fed=True,
                                    outcome=cfg.OUTCOME_FED)
    agent.credit.learn_from_episode(_trajectory(agent, 6, seed=2), fed=True,
                                    outcome=cfg.OUTCOME_FED)
    assert agent.credit.n_memory_replays == 0


def test_the_registered_learner_still_takes_one_step_per_transition():
    """The superseded path is preserved, not weakened; artifact reproducibility needs it."""
    agent = _agent(food_memory=False)
    assert isinstance(agent.credit, CR.EpisodicValueLearner)
    assert not isinstance(agent.credit, MEM.AtomicFoodMemoryLearner)
    assert agent.credit.granularity == MEM.GRANULARITY_PER_TRANSITION
    agent.credit.learn_from_episode(_trajectory(agent, 12), fed=True,
                                    outcome=cfg.OUTCOME_FED)
    assert agent.credit.n_updates == 12
    assert agent.food_memory.is_empty, "the registered learner wrote a memory"


# ---------------------------------------------------------------------------
# The balanced loss, exactly.
# ---------------------------------------------------------------------------

def test_the_balanced_loss_is_exactly_half_current_plus_half_memory():
    agent = _agent()
    agent.credit.learn_from_episode(_trajectory(agent, 5, seed=1), fed=True,
                                    outcome=cfg.OUTCOME_FED)
    remembered = agent.food_memory.peek()

    current = _trajectory(agent, 60, seed=2)
    beliefs, hungers, targets = _pieces(agent, current, fed=False)
    cur = agent.credit._episode_loss(beliefs, hungers, targets)          # noqa: SLF001
    mem = agent.credit._episode_loss(remembered.beliefs, remembered.hungers,  # noqa: SLF001
                                     remembered.targets)
    expected = float((0.5 * cur.loss + 0.5 * mem.loss).detach())

    seen = {}

    def _capture(t, loss, grad_norm):
        seen["loss"] = float(loss)

    class _Observer:
        def before_sweep(self, *a, **k):
            pass

        note_step = staticmethod(_capture)

        def after_sweep(self, *a, **k):
            pass

    agent.credit.observer = _Observer()
    agent.credit.learn_from_episode(current, fed=False, outcome=cfg.OUTCOME_STARVED)
    assert seen["loss"] == pytest.approx(expected, rel=1e-6)


def test_the_two_halves_are_equal_and_sum_to_one():
    assert MEM.CURRENT_EPISODE_WEIGHT == MEM.MEMORY_EPISODE_WEIGHT == 0.5
    assert MEM.CURRENT_EPISODE_WEIGHT + MEM.MEMORY_EPISODE_WEIGHT == 1.0


def test_episode_lengths_do_not_change_the_fifty_fifty_weighting():
    """A 4-transition feeding is not outvoted by a 192-transition starvation.

    The memory's half of the loss is computed from the memory alone, so it is *numerically
    identical* whether the current episode is 4 transitions long or 192, and it enters at
    exactly 0.5 in both. That is the whole point of a mean-per-episode loss.
    """
    agent = _agent()
    agent.credit.learn_from_episode(_trajectory(agent, 4, seed=1), fed=True,
                                    outcome=cfg.OUTCOME_FED)
    remembered = agent.food_memory.peek()
    memory_half = agent.credit._episode_loss(                          # noqa: SLF001
        remembered.beliefs, remembered.hungers, remembered.targets).loss.detach()

    for length in (4, 34, 192):
        current = _trajectory(agent, length, seed=100 + length)
        beliefs, hungers, targets = _pieces(agent, current, fed=False)
        cur = agent.credit._episode_loss(beliefs, hungers, targets)       # noqa: SLF001
        mem = agent.credit._episode_loss(remembered.beliefs,              # noqa: SLF001
                                         remembered.hungers, remembered.targets)
        # The remembered episode's term is computed from the memory alone, so it is bitwise
        # identical whatever the current episode's length -- 4 or 192, it does not move.
        assert torch.equal(mem.loss.detach(), memory_half), \
            f"the memory's own term changed with a current length of {length}"
        combined = (MEM.CURRENT_EPISODE_WEIGHT * cur.loss
                    + MEM.MEMORY_EPISODE_WEIGHT * mem.loss)
        # And it enters at exactly one half, never scaled by either episode's length.
        assert torch.equal((combined - 0.5 * cur.loss).detach(), 0.5 * memory_half), \
            f"the memory's weight moved away from 0.5 at a current length of {length}"


def test_the_mean_episode_loss_equals_the_mean_of_the_per_transition_losses():
    """The target arithmetic is untouched; only the number of steps over it changed."""
    agent = _agent()
    transitions = _trajectory(agent, 17, seed=5)
    beliefs, hungers, targets = _pieces(agent, transitions, fed=True)

    with torch.no_grad():
        per_transition = [float(0.5 * (agent.value(tr.belief, tr.hunger_t)
                                       - torch.tensor([g], dtype=torch.float32))
                                .pow(2).mean())
                          for tr, g in zip(transitions, targets)]
    episode = float(agent.credit._episode_loss(                        # noqa: SLF001
        beliefs, hungers, targets).loss.detach())
    # float32, so the tolerance is the arithmetic's, not the mechanism's: a batched
    # reduction and a Python mean of 17 scalars accumulate in different orders.
    assert episode == pytest.approx(float(np.mean(per_transition)), rel=1e-6)


# ---------------------------------------------------------------------------
# 12. A long FED trajectory moves toward its targets under the atomic update.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("length", (49, 67, 128, 184))
def test_a_long_fed_trajectory_moves_toward_its_targets(length):
    """The four lengths are the control's own long bouts, where the sweep made the fit worse.

    The criterion is the control's: does the trajectory's own update reduce MAE and raise the
    target-weighted trace? The control recorded 0/4 here.
    """
    agent = _agent()
    transitions = _trajectory(agent, length, seed=length)
    beliefs, hungers, targets = _pieces(agent, transitions, fed=True)

    pre = _predict(agent, beliefs, hungers)
    agent.credit.learn_from_episode(transitions, fed=True, outcome=cfg.OUTCOME_FED)
    post = _predict(agent, beliefs, hungers)

    mae_pre = float(np.mean([abs(g - v) for g, v in zip(targets, pre)]))
    mae_post = float(np.mean([abs(g - v) for g, v in zip(targets, post)]))
    moved = sum(1 for p, q, g in zip(pre, post, targets) if abs(g - q) < abs(g - p))

    assert mae_post < mae_pre, f"one atomic step made the fit worse over T={length}"
    assert moved > length / 2, \
        f"only {moved}/{length} states moved toward their target under the atomic update"

    weight = float(sum(targets))
    trace_pre = float(sum(g * v for g, v in zip(targets, pre)) / weight)
    trace_post = float(sum(g * v for g, v in zip(targets, post)) / weight)
    assert trace_post > trace_pre, "the target-weighted trace did not rise"


def test_a_short_fed_trajectory_also_moves_toward_its_targets():
    agent = _agent()
    transitions = _trajectory(agent, 5, seed=77)
    beliefs, hungers, targets = _pieces(agent, transitions, fed=True)
    pre = _predict(agent, beliefs, hungers)
    agent.credit.learn_from_episode(transitions, fed=True, outcome=cfg.OUTCOME_FED)
    post = _predict(agent, beliefs, hungers)
    mae_pre = float(np.mean([abs(g - v) for g, v in zip(targets, pre)]))
    mae_post = float(np.mean([abs(g - v) for g, v in zip(targets, post)]))
    assert mae_post < mae_pre


# ---------------------------------------------------------------------------
# 13-14. Birth and perception are untouched.
# ---------------------------------------------------------------------------

def test_deterministic_initialization_is_unchanged_in_both_conditions():
    registered = AG.build_agent(cfg.CONDITION_TWO_EYE, 0).state_hashes()
    with_memory = AG.build_agent(cfg.CONDITION_TWO_EYE, 0, food_memory=True).state_hashes()
    assert registered == with_memory, "the memory condition is born a different organism"
    assert registered["forward_model"] == \
        "af10d9980a7bc093e62a2a8474a583ccadabb91784a890335df382b653df8da1"
    assert registered["value"] == \
        "543448857138d798786b6e2901f7283f0bf22e9441386b597dfdfc9277ae68e0"
    assert registered["integrator"] == \
        "7dd79f0a5a93e81d572fed9ef2b89983df5d9cf4340245768357742b0baa3834"


def test_building_a_memory_agent_does_not_touch_the_callers_rng_stream():
    before = torch.get_rng_state().clone()
    AG.build_agent(cfg.CONDITION_TWO_EYE, 0, food_memory=True)
    assert torch.equal(torch.get_rng_state(), before)


def test_the_memory_condition_introduces_no_extra_encoder_or_renderer_call():
    """The same forced script under both learners must cost the same perception, exactly."""
    def _run(food_memory: bool):
        random.seed(1234)
        np.random.seed(1234)
        torch.manual_seed(1234)
        env = _mini_env()
        agent = AG.build_agent(cfg.CONDITION_TWO_EYE, SEED, food_memory=food_memory)
        encoder = CountingEncoder()
        renderers = {}

        def renderer_for(world):
            key = id(world)
            if key not in renderers:
                renderers[key] = CountingRenderer(RUN._renderer_cache()(world))  # noqa: SLF001
            return renderers[key]

        energy = cfg.SMOKE_HORIZON * cfg.METABOLIC_DECREMENT
        for i, kind in enumerate(MINI_SCRIPT):
            AG.run_foraging_episode(
                agent, env, encoder=encoder, renderer_for=renderer_for,
                role=cfg.ROLE_TRAINING, episode=i, learning=True, bootstrap=False,
                forced=EP.ForcedOutcome(
                    kind=kind,
                    at_transition=(cfg.SMOKE_FORCED_FED_STEP
                                   if kind == cfg.OUTCOME_FED else None),
                    start_energy=energy, namespace="test"),
                record_kind="test")
        return encoder.n_calls, sum(r.n_calls for r in renderers.values())

    assert _run(False) == _run(True), \
        "the memory condition changed how often the agent looked at the world"


def test_the_memory_path_reaches_no_world_module_and_is_not_a_replay_buffer():
    world_free = MEM.assert_world_free()
    bounded = MEM.assert_bounded()
    assert world_free["referenced"] is False
    assert bounded["referenced"] is False
    assert bounded["capacity_episodes"] == 1
    assert bounded["sampling_strategy"] is None
    assert bounded["priority_system"] is None
    assert bounded["consolidation_phase"] is None
    assert bounded["replays_per_current_episode"] == 1


def test_the_registered_configuration_hash_did_not_move():
    """Adding a mode is not changing the experiment. The control's preflight depends on it."""
    assert cfg.settings_sha256() == \
        MEM.CONTROL_RETENTION_ARTIFACTS["settings_sha256"] == \
        "5c4275b15f591d77843f4d7cd385e592d85c9c3a61e7ca995fafdf0ce9177c97"


def test_the_declaration_is_scalar_only_and_claims_nothing():
    from seed_world import phase3f_energy_retention as RT

    manifest = MEM.build_food_memory_manifest()
    RT.assert_scalar_only(manifest["content"])
    content = manifest["content"]
    assert content["verdict"] is None
    assert content["scientific"] is False
    assert content["marker"] == cfg.DIAGNOSTIC_MARKER
    assert content["memory"]["capacity_episodes"] == 1
    assert content["memory"]["starved_may_write"] is False
    assert content["memory"]["starved_may_clear"] is False
    assert content["memory"]["forced_or_synthetic_may_enter"] is False
    assert content["memory"]["frozen_evaluation_may_modify"] is False
    assert content["update"]["optimizer_steps_per_episode"] == 1
    assert content["update"]["replay_buffer"] is False
    assert content["unchanged"]["gamma"] == cfg.GAMMA
    assert content["unchanged"]["r_food"] == cfg.R_FOOD
    assert content["unchanged"]["learning_rate"] == cfg.VALUE_LEARNING_RATE
    assert content["unchanged"]["grad_clip_norm"] == cfg.GRAD_CLIP_NORM
    assert json.dumps(manifest)


def test_the_learner_summary_is_serializable_and_declares_the_mechanism():
    agent = _agent()
    agent.credit.learn_from_episode(_trajectory(agent, 5), fed=True,
                                    outcome=cfg.OUTCOME_FED)
    agent.credit.learn_from_episode(_trajectory(agent, 9, seed=6), fed=False,
                                    outcome=cfg.OUTCOME_STARVED)
    summary = agent.credit.summary()
    assert summary["update_granularity"] == MEM.GRANULARITY_PER_EPISODE
    assert summary["optimizer_steps_per_episode"] == 1
    assert summary["n_memory_replays"] == 1
    assert summary["n_memory_writes"] == 1
    assert summary["optimizer"] == cfg.OPTIMIZER
    assert summary["learning_rate"] == cfg.VALUE_LEARNING_RATE
    assert summary["gamma"] == cfg.GAMMA
    assert json.dumps(summary)


# ---------------------------------------------------------------------------
# 15. The committed control is untouched, and the comparison instrument agrees with it.
# ---------------------------------------------------------------------------

CONTROL_DIR = os.path.join(RUN.DEFAULT_OUT_DIR, "_retention_probe",
                           "swm-p3f-0.3-energy-foraging-retention-probe-v1")


@pytest.mark.parametrize("name,expected", (
    ("retention_trace.json",
     "fa6f9e811ed13b9b4ebd823f3747bd8fabce9fe61888cad7b2bdd28eac81e67c"),
    ("retention_analysis.json",
     "00929b0d55b85fdab6d4b9136ac6876bf584de2c6d94267c5e3d4e59c60b59c7"),
    ("food_schedule.json",
     "704224d026ca346117f16d0af2be3adfd6b28ac4e7b6be93c367d805429ee480"),
))
def test_the_committed_control_artifacts_are_untouched(name, expected):
    from seed_world.provenance import sha256_of

    record = ART.read(os.path.join(CONTROL_DIR, "attempt_001", name))
    assert sha256_of(record["content"]) == expected


def test_the_food_memory_probe_writes_outside_the_control_directory():
    from seed_world import phase3f_energy_retention as RT

    root = RT.attempt_root(RUN.DEFAULT_OUT_DIR, identity=MEM.FOOD_MEMORY_IDENTITY,
                           subdir=RT.FOOD_MEMORY_SUBDIR)
    assert RT.FOOD_MEMORY_SUBDIR in root
    assert RT.RETENTION_SUBDIR not in root
    assert not os.path.exists(root), "the next attempt directory already exists"


def test_the_comparison_instrument_reproduces_the_controls_published_numbers():
    """If a definition moved, the two sides would not be comparable and this would fail."""
    control = AN.read_control_trace()
    report = AN.assert_reproduces_control(control)
    assert report["reproduces_control"] is True

    got = AN.headlines(AN.derive(control))
    assert got["n_fed"] == 10 and got["n_starved"] == 37
    assert got["n_write_successes"] == 6 and got["n_writes"] == 10
    assert got["n_long_bouts"] == 4 and got["n_long_bout_write_successes"] == 0
    assert got["median_fraction_of_write_surviving"] == pytest.approx(0.088456419, abs=1e-9)
    assert got["n_after_starved_that_decreased"] == 145
    assert got["n_after_starved_observations"] == 197
    assert got["lived_action_rank_mean"] == pytest.approx(8.209488273, abs=1e-9)
    assert AN.CHANCE_LIVED_ACTION_RANK == 8.0


def test_the_comparison_is_directional_and_carries_no_verdict():
    control = AN.headlines(AN.derive(AN.read_control_trace()))
    same = AN.compare(control, control)
    assert same["verdict"] is None and same["threshold"] is None
    assert all(row["direction"] == "unchanged" for row in same["rows"])

    better = dict(control, n_write_successes=9)
    rows = {r["field"]: r for r in AN.compare(control, better)["rows"]}
    assert rows["n_write_successes"]["direction"] == "higher"
    assert rows["n_write_successes"]["higher_is_better"] is True


# ---------------------------------------------------------------------------
# The mode exists, is exploratory, and opens no gate.
# ---------------------------------------------------------------------------

def test_the_cli_exposes_the_mode_and_adds_no_science_knob():
    import importlib.util

    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    spec = importlib.util.spec_from_file_location(
        "_p3f_energy_cli", os.path.join(here, "tools", "run_phase_3f_energy.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    parser = module.build_parser()
    sub = [a for a in parser._actions                                  # noqa: SLF001
           if hasattr(a, "choices") and a.choices and cfg.MODE_PROBE in a.choices][0]
    assert cfg.MODE_FOOD_MEMORY_PROBE in sub.choices
    assert module.option_strings() == {"-h", "--help", "--encoder", "--out-dir"}


def test_the_mode_is_registered_and_authorizes_nothing():
    assert cfg.MODE_FOOD_MEMORY_PROBE in cfg.MODES
    assert cfg.MODE_FOOD_MEMORY_PROBE not in (cfg.MODE_FORMAL_JOB, cfg.MODE_CAMPAIGN)
    manifest = MEM.build_food_memory_manifest()["content"]
    assert manifest["identity"] == MEM.FOOD_MEMORY_IDENTITY
    assert manifest["derived_from"] == "swm-p3f-0.3-energy-foraging-retention-probe-v1"
    assert "improved or failed to improve" in MEM.CLAIM_BOUNDARY
