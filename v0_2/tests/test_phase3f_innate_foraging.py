"""The innate-foraging condition: motor authority, continuous feeding, and no memory.

Engineering tests only. Everything here uses the labelled fixture encoder, a ``test`` record
kind and tiny hand-built worlds; nothing here is a scientific result and nothing here reads
or writes a committed artifact.

What these tests are for, in one line each:

* the survival ROM's action is the action the physics applies, on every transition;
* a natural feeding restores energy and does **not** end the organism;
* the next source of a schedule fixed before the bout becomes active, and the organism is
  told nothing about it;
* one organism can eat twice in one life;
* the one-slot FED memory is neither written nor replayed;
* a new organism starts with clean instinct working state;
* the historical commands, modes, hashes and artifacts are untouched.
"""

from __future__ import annotations

import json
import math
import os

import numpy as np
import pytest
import torch

from tests.fake_encoder import FakeEncoder
from seed_world import phase3f_energy_agent as AG
from seed_world import phase3f_energy_body as BD
from seed_world import phase3f_energy_config as cfg
from seed_world import phase3f_energy_episodes as EP
from seed_world import phase3f_energy_food as FOOD
from seed_world import phase3f_energy_memory as MEM
from seed_world import phase3f_innate as INN
from seed_world import phase3f_instinct as INST
from seed_world import phase3f_ledger as LG
from seed_world import phase3f_roles as RL
from seed_world.geometry import World
from seed_world.pipeline import renderer_for_world

REPO_V0_2 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO_ROOT = os.path.dirname(REPO_V0_2)


# ---------------------------------------------------------------------------
# A small, fast, real environment.
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def env():
    """One real layout from the bank, as the innate probe itself would use it."""
    bank = list(RL.build_bank())
    layout = next(b for b in bank if b.role == cfg.ROLE_TRAINING)
    return EP.build_environment(layout.world, layout.layout_id,
                                world_seed=INN.INNATE_SEED)


@pytest.fixture(scope="module")
def renderers():
    cache = {}

    def _for(world):
        key = id(world)
        if key not in cache:
            cache[key] = renderer_for_world(world)
        return cache[key]
    return _for


def _agent():
    return AG.build_agent(INN.INNATE_CONDITION, INN.INNATE_SEED)


#: Fixture bouts are expensive (192 real raycast transitions each) and deterministic, so a
#: bout is walked once and shared. Only tests that need their own organism build one.
_BOUTS: dict = {}

#: How many fixture bouts the feeding tests may look through. It bounds a *fixture* search,
#: never the experiment: the registered run's shape lives in ``phase3f_innate`` and no test
#: chooses it.
FIXTURE_BOUT_SCAN = 8


def _run(env, renderers, *, episode=0, agent=None, n_sources=INN.INNATE_SOURCES_PER_EPISODE):
    if agent is None and n_sources == INN.INNATE_SOURCES_PER_EPISODE:
        if episode not in _BOUTS:
            _BOUTS[episode] = INN.run_innate_episode(
                _agent(), env, encoder=FakeEncoder(), renderer_for=renderers,
                role=INN.INNATE_ROLE, episode=episode, learning=True,
                n_sources=n_sources, record_kind="test")
        return _BOUTS[episode]
    return INN.run_innate_episode(
        agent or _agent(), env, encoder=FakeEncoder(), renderer_for=renderers,
        role=INN.INNATE_ROLE, episode=episode, learning=True, n_sources=n_sources,
        record_kind="test")


def _first_bout_with(env, renderers, *, min_feedings: int):
    """The first fixture bout with at least ``min_feedings`` natural meals, or ``None``."""
    for episode in range(FIXTURE_BOUT_SCAN):
        trace = _run(env, renderers, episode=episode)
        if trace.n_feedings >= min_feedings:
            return trace
    return None


# ---------------------------------------------------------------------------
# 11 + 12. The executed action is the declared one, and every step names its source.
# ---------------------------------------------------------------------------

def test_the_executed_action_equals_the_declared_instinct_action(env, renderers):
    trace = _run(env, renderers)
    assert trace.n_transitions > 0
    for step in trace.steps:
        assert (step.proposed_turn, step.proposed_forward) == (step.executed_turn,
                                                               step.executed_forward)
        assert step.fallback == INN.FALLBACK_NONE
        assert step.fallback_replaced_proposal is False
        # Only the body's own weakness may change the action, and only its translation.
        assert step.effective_turn == step.executed_turn
        assert step.effective_forward == pytest.approx(
            step.executed_forward * BD.translation_scale(step.energy), abs=1e-12)
    gate = INN.assert_action_authority(trace)
    assert gate["all_executed_equal_declared"] is True
    assert gate["n_fallback_replacements"] == 0
    assert trace.n_fallback_replacements == 0


def test_policy_source_logging_identifies_every_step(env, renderers):
    trace = _run(env, renderers)
    assert {s.policy_source for s in trace.steps} == {INST.POLICY_SOURCE}
    assert {s.mode for s in trace.steps} <= set(INST.ARBITRATION_ORDER)
    for record in (s.as_record() for s in trace.steps):
        assert record["policy_source"] == INST.POLICY_SOURCE
        assert record["mode"] in INST.ARBITRATION_ORDER
        assert record["fallback"] == INN.FALLBACK_NONE


def test_a_substituted_action_is_refused_rather_than_recorded(env, renderers):
    """The authority gate is a mechanism: forge a replacement and it raises."""
    trace = _run(env, renderers)
    forged = INN.InnateTrace(
        role=trace.role, layout_id=trace.layout_id, world_seed=trace.world_seed,
        episode=trace.episode, outcome=trace.outcome, n_transitions=1,
        max_transitions=trace.max_transitions,
        steps=[type(trace.steps[0])(**{**trace.steps[0].__dict__,
                                       "executed_turn": trace.steps[0].executed_turn + 0.1})])
    with pytest.raises(INST.InstinctAuthorityError):
        INN.assert_action_authority(forged)


# ---------------------------------------------------------------------------
# 13 + 14 + 15. Feeding is an event inside a life.
# ---------------------------------------------------------------------------

def test_a_food_contact_restores_energy_and_does_not_terminate_the_organism(env, renderers):
    fed = _first_bout_with(env, renderers, min_feedings=1)
    assert fed is not None, "no natural feeding occurred in any fixture bout"
    meal = fed.feedings[0]
    assert meal.energy_after == pytest.approx(float(cfg.ENERGY_ON_FEED))
    assert meal.energy_after > meal.energy_before
    # The organism kept living: there are transitions after the meal, and the bout's
    # verdict is not "FED". Feeding is no longer a terminal event.
    assert fed.n_transitions - 1 > meal.timestep
    assert fed.outcome in INN.INNATE_OUTCOMES
    assert fed.outcome != cfg.OUTCOME_FED
    after = [s for s in fed.steps if s.timestep > meal.timestep]
    assert after and any(s.realized_translation > 0.0 for s in after), \
        "the organism must keep moving and searching after it eats"


def test_a_second_deterministic_source_becomes_available_after_a_feeding(env, renderers):
    fed = _first_bout_with(env, renderers, min_feedings=1)
    assert fed is not None
    assert fed.feedings[0].next_source_available is True
    assert fed.n_sources_consumed >= 1

    pose = env.start_pose(role=INN.INNATE_ROLE, episode=fed.episode)
    sources = FOOD.predeclare_sequence(
        env.base_world, role=INN.INNATE_ROLE, world_seed=env.world_seed,
        layout_id=env.layout_id, episode=fed.episode,
        count=INN.INNATE_SOURCES_PER_EPISODE, start_pose=(pose.x, pose.y))
    assert len(sources) == INN.INNATE_SOURCES_PER_EPISODE
    assert len({s.center for s in sources}) == len(sources), "the sources must be distinct"
    # Deterministic: resolving the succession again gives the same succession.
    again = FOOD.predeclare_sequence(
        env.base_world, role=INN.INNATE_ROLE, world_seed=env.world_seed,
        layout_id=env.layout_id, episode=fed.episode,
        count=INN.INNATE_SOURCES_PER_EPISODE, start_pose=(pose.x, pose.y))
    assert [s.center for s in again] == [s.center for s in sources]


def test_the_same_organism_can_naturally_feed_twice_in_one_episode(env, renderers):
    trace = _first_bout_with(env, renderers, min_feedings=2)
    assert trace is not None, "no fixture bout produced two natural feedings"
    assert trace.repeated_feeding is True
    assert [f.meal_index for f in trace.feedings][:2] == [1, 2]
    assert trace.feedings[1].timestep > trace.feedings[0].timestep
    assert trace.feedings[1].source_index == trace.feedings[0].source_index + 1
    assert all(f.energy_after == pytest.approx(float(cfg.ENERGY_ON_FEED))
               for f in trace.feedings)
    assert trace.n_sources_consumed == trace.n_feedings


def test_the_first_source_of_a_bout_is_the_historical_placement(env, renderers):
    """Continuity: the succession's head is exactly what ``place_food`` always drew."""
    pose = env.start_pose(role=INN.INNATE_ROLE, episode=3)
    one = FOOD.place_food(env.base_world, role=INN.INNATE_ROLE, world_seed=env.world_seed,
                          layout_id=env.layout_id, episode=3, start_pose=(pose.x, pose.y))
    seq = FOOD.predeclare_sequence(env.base_world, role=INN.INNATE_ROLE,
                                   world_seed=env.world_seed, layout_id=env.layout_id,
                                   episode=3, count=5, start_pose=(pose.x, pose.y))
    assert seq[0] == one


def test_episode_termination_is_the_registered_horizon_or_genuine_starvation(env,
                                                                             renderers):
    trace = _run(env, renderers)
    assert trace.max_transitions == EP.resolve_horizon(None) == cfg.MAX_TRANSITIONS
    assert trace.outcome in INN.INNATE_OUTCOMES
    if trace.outcome == INN.OUTCOME_HORIZON:
        assert trace.n_transitions == trace.max_transitions
        assert trace.final_energy > 0.0
    else:
        assert trace.final_energy <= 0.0
        assert trace.n_transitions <= trace.max_transitions


# ---------------------------------------------------------------------------
# 16. No food-memory write or replay.
# ---------------------------------------------------------------------------

def test_no_food_memory_write_or_replay_occurs(env, renderers):
    agent = _agent()
    assert agent.food_memory.as_record()["occupied"] is False
    for episode in range(4):
        trace = _run(env, renderers, episode=episode, agent=agent)
        gate = INN.assert_no_food_memory_use(trace)
        assert gate["n_writes"] == 0 and gate["n_replays"] == 0
    record = agent.food_memory.as_record()
    assert record["n_writes"] == 0 and record["n_replays"] == 0
    assert record["occupied"] is False
    assert record["n_write_attempts_refused"] == 0
    assert record["read_only"] is True, "the memory is closed for the whole condition"


def test_the_memory_is_structurally_closed_during_an_innate_bout(env, renderers):
    """Not a promise: a write attempted during this condition raises."""
    agent = _agent()
    _run(env, renderers, agent=agent)
    with pytest.raises(MEM.FoodMemoryError):
        agent.food_memory.write([torch.zeros(1, 4)], [0.5], [1.0], fed=True, natural=True,
                                outcome=cfg.OUTCOME_FED)


def test_no_backward_value_pass_and_no_learned_selector_run(env, renderers):
    """The value head is untouched; the predictor and integrator keep learning."""
    agent = _agent()
    before = agent.state_hashes()
    trace = _run(env, renderers, agent=agent)
    after = agent.state_hashes()
    assert after["value"] == before["value"], "the value head must not be updated here"
    assert (after["integrator"], after["forward_model"]) != \
        (before["integrator"], before["forward_model"])
    assert trace.ordering["scored_and_trained_tensor_identical"] is True


# ---------------------------------------------------------------------------
# 17. A new organism starts clean.
# ---------------------------------------------------------------------------

def test_a_new_organism_starts_with_clean_instinct_working_state(env, renderers):
    for episode in (0, 1, 2):
        trace = _run(env, renderers, episode=episode)
        assert trace.instinct_state_at_birth == {"mode": INST.MODE_EXPLORE,
                                                 "cue_offset_rad": None, "lost_age": 0}
    fresh = INST.new_state()
    assert fresh == INST.InstinctState()
    assert INST.new_state() is not INST.new_state() or fresh.cue_offset_rad is None


def test_the_instinct_state_never_carries_a_food_identity_or_trajectory():
    fields = set(INST.InstinctState.__dataclass_fields__)
    assert fields == {"mode", "cue_offset_rad", "lost_age"}
    for banned in ("food", "identity", "center", "coordinate", "image", "latent",
                   "trajectory", "belief", "episode"):
        assert not any(banned in f for f in fields)


# ---------------------------------------------------------------------------
# 10 (loop side). No privileged input reaches the agent path.
# ---------------------------------------------------------------------------

def test_god_view_lives_only_in_the_sidecar(env, renderers):
    trace = _run(env, renderers)
    gate = INN.assert_sidecar_never_entered_agent_path(trace)
    assert gate["privileged_input_violations"] == 0
    assert gate["instinct_accepted_inputs"] == sorted(INST.LOCAL_INPUTS)
    agent_fields = set(INN.InnateStep.__dataclass_fields__)
    sidecar_fields = set(INN.InnateSidecarStep.__dataclass_fields__)
    assert "true_distance_to_food" in sidecar_fields
    assert "true_distance_to_food" not in agent_fields
    assert "true_bearing_to_food" not in agent_fields
    for record in (s.as_record() for s in trace.steps[:16]):
        assert not any("food" in k for k in record)


def test_the_sidecar_is_produced_but_never_consulted_by_a_decision(env, renderers):
    """The sidecar is measurement: it exists, and the decision record does not reference it."""
    trace = _run(env, renderers)
    assert trace.sidecar, "the post-hoc sidecar must be recorded"
    assert len(trace.sidecar) <= len(trace.steps)
    p = INN.pursuit_summary(trace)["pursuit"]
    assert p["sidecar_is_post_hoc_only"] is True


# ---------------------------------------------------------------------------
# Instrumentation the integrated observations need.
# ---------------------------------------------------------------------------

def test_the_trace_counts_every_mode_and_every_replacement(env, renderers):
    trace = _run(env, renderers)
    assert sum(trace.mode_counts.values()) == trace.n_transitions
    assert set(trace.mode_counts) <= set(INST.ARBITRATION_ORDER)
    record = trace.as_record()
    for key in ("mode_counts", "n_feedings", "repeated_feeding_in_one_organism",
                "n_collisions", "collision_rate", "capped_time_to_first_food",
                "n_fallback_replacements", "pursuit"):
        assert key in record


def test_the_summary_answers_the_integrated_observations(env, renderers):
    traces = [_run(env, renderers, episode=e) for e in (0, 1)]
    s = INN.summarize(traces)
    for key in ("mode_counts", "n_natural_feedings", "n_episodes_with_repeated_feeding",
                "any_repeated_feeding_in_one_organism", "energy_restored_on_every_feeding",
                "search_resumes_after_feeding", "collision_rate",
                "capped_time_to_first_food", "orientation", "pursuit", "surfaces",
                "n_fallback_replacements", "n_privileged_input_violations"):
        assert key in s
    assert s["n_fallback_replacements"] == 0
    assert s["n_privileged_input_violations"] == 0
    closure = INN.functional_closure(s)
    assert set(closure["checks"]) == {
        "at_least_one_repeated_feeding_in_one_organism",
        "median_cue_offset_decreases_during_visible_pursuit",
        "median_post_hoc_food_distance_decreases_during_visible_pursuit",
        "feeding_restores_energy_and_search_resumes",
        "zero_privileged_input_or_action_authority_violations"}


def test_orientation_counts_turns_toward_a_visible_cue(env, renderers):
    trace = _run(env, renderers)
    o = INN.orientation_summary(trace)
    assert o["n_steps_with_visible_cue"] == (o["n_turns_toward_cue"]
                                             + o["n_turns_away_from_cue"]
                                             + o["n_turns_zero_already_aligned"])
    assert o["n_approach_turns_away_from_cue"] == 0, \
        "the approach rule may never turn away from the signal it is approaching"
    # The total may differ from the approach subset for exactly one designed reason:
    # avoidance outranks approach, so a step that sees both turns away from the obstacle.
    for step in trace.steps:
        if (step.cue_present and step.cue_offset_rad is not None
                and step.executed_turn != 0.0
                and (step.executed_turn > 0.0) != (step.cue_offset_rad > 0.0)):
            assert step.mode == INST.MODE_AVOID


# ---------------------------------------------------------------------------
# 12 (ledger). Every claimed behaviour has exactly one origin.
# ---------------------------------------------------------------------------

def test_every_behaviour_is_classified_in_the_emergence_ledger():
    ledger = INN.build_ledger()
    content = ledger["content"]
    LG.validate(list(LG.PRE_REGISTERED) + list(INN.ledger_rows()))
    behaviours = {row["behavior"]: row for row in content["entries"]}
    for behaviour in ("exploring when no compact local signal is visible",
                      "investigating a compact perceptual discontinuity",
                      "orienting the body toward a visible local signal",
                      "turning away from an extended near surface",
                      "continuing to pursue briefly after a signal disappears"):
        assert behaviours[behaviour]["origin"] == LG.ORIGIN_INSTINCT
        assert behaviours[behaviour]["claimable"] is False
    assert behaviours["a consumed source disappearing and the next one becoming visible"][
        "origin"] == LG.ORIGIN_PHYSICS
    assert behaviours["the true distance from body to source falling during a pursuit bout"][
        "origin"] == LG.ORIGIN_ARTIFACT
    assert content["validation"]["each_behavior_has_exactly_one_origin"] is True


def test_the_forfeited_claims_are_recorded_in_both_the_manifest_and_the_ledger():
    assert "searching behaviour as such (a preinstalled exploration routine now exists)" \
        in INST.FORFEITED_EMERGENCE_CLAIMS
    for row in INN.ledger_rows():
        if row.origin == LG.ORIGIN_INSTINCT:
            assert row.claimable is False


# ---------------------------------------------------------------------------
# 18. Historical commands, modes, artifacts and hashes are untouched.
# ---------------------------------------------------------------------------

def test_historical_modes_and_flags_are_untouched():
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "run_phase_3f_energy", os.path.join(REPO_V0_2, "tools", "run_phase_3f_energy.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.option_strings() == {"-h", "--help", "--encoder", "--out-dir"}
    choices = module.build_parser()._subparsers._group_actions[0].choices
    for historical in (cfg.MODE_VERIFY, "manifests", cfg.MODE_WORKLOAD, cfg.MODE_SMOKE,
                       cfg.MODE_PROBE, cfg.MODE_RETENTION_PROBE,
                       cfg.MODE_FOOD_MEMORY_PROBE, cfg.MODE_STATUS, cfg.MODE_FORMAL_JOB,
                       cfg.MODE_CAMPAIGN):
        assert historical in choices
    assert cfg.MODE_INNATE_PROBE in choices
    assert cfg.MODE_INNATE_PROBE == "innate-foraging-probe"


def test_the_registered_settings_hash_did_not_move():
    """Adding a mode is not a configuration change; every historical preflight still holds."""
    assert cfg.settings_sha256() == \
        "5c4275b15f591d77843f4d7cd385e592d85c9c3a61e7ca995fafdf0ce9177c97"


def test_the_committed_food_schedule_is_reproduced_exactly():
    """Extracting the placement draw must not have moved one committed placement."""
    from seed_world import phase3f_energy_run as R

    bank = list(RL.build_bank())
    shape = R.shape_for(cfg.MODE_PROBE)
    train = R._environments(bank, cfg.ROLE_TRAINING, shape.world_seed,
                            shape.n_training_layouts)
    ev = R._environments(bank, cfg.ROLE_EVALUATION, shape.world_seed,
                         shape.n_evaluation_layouts)
    schedules = {
        cfg.ROLE_TRAINING: FOOD.build_schedule(
            [(e.layout_id, e.base_world) for e in train], role=cfg.ROLE_TRAINING,
            world_seed=shape.world_seed,
            episodes=shape.bootstrap_cap + shape.learned_episodes),
        cfg.ROLE_EVALUATION: FOOD.build_schedule(
            [(e.layout_id, e.base_world) for e in ev], role=cfg.ROLE_EVALUATION,
            world_seed=shape.world_seed, episodes=shape.evaluation_episodes),
    }
    rebuilt = FOOD.build_schedule_manifest(schedules)["manifest_sha256"]
    committed = json.load(open(os.path.join(
        REPO_V0_2, "experiments", "phase_3f_energy_foraging_v1", "_local_probe",
        cfg.PROBE_PROTOCOL_VERSION, "food_schedule.json"), encoding="utf-8"))
    assert rebuilt == committed["manifest_sha256"] == \
        "704224d026ca346117f16d0af2be3adfd6b28ac4e7b6be93c367d805429ee480"


def test_the_frozen_v0_1_instinct_is_preserved_unmodified():
    """v0.2 adds a substrate; it does not destroy historical reproducibility."""
    import hashlib

    path = os.path.join(REPO_ROOT, "experiment", "seed_world", "instinct.py")
    digest = hashlib.sha256(open(path, "rb").read()).hexdigest()
    assert digest == \
        "6ab7073a515706ad299d5555de12e83dbcb07eb8353c9d282e56eebbdce1ee45"
    source = open(path, encoding="utf-8").read()
    assert 'INSTINCT_VERSION: str = "0.1"' in source
    assert 'POLICY_SOURCE: str = "instinct.random_walk_with_surface_clearance"' in source
    assert INST.POLICY_SOURCE not in source, "the v0.2 identity has not leaked into v0.1"


def test_the_historical_foraging_loop_still_ends_the_bout_on_feeding():
    """The two-outcome contract is unchanged where it always applied."""
    assert cfg.OUTCOMES == (cfg.OUTCOME_FED, cfg.OUTCOME_STARVED)
    assert INN.OUTCOME_HORIZON not in cfg.OUTCOMES
    assert INN.INNATE_OUTCOMES == (INN.OUTCOME_HORIZON, cfg.OUTCOME_STARVED)
    source = open(os.path.join(REPO_V0_2, "seed_world", "phase3f_energy_agent.py"),
                  encoding="utf-8").read()
    assert "if transition.fed:" in source and "break" in source


# ---------------------------------------------------------------------------
# 19. Validation survives ``python -O`` in the loop too.
# ---------------------------------------------------------------------------

def test_the_loop_guards_survive_python_dash_O():
    import subprocess
    import sys

    script = (
        "from seed_world import phase3f_innate as INN\n"
        "from seed_world import phase3f_instinct as INST\n"
        "step = INN.InnateStep(timestep=0, mode=INST.MODE_EXPLORE,\n"
        "    policy_source=INST.POLICY_SOURCE, proposed_turn=0.0, proposed_forward=0.2,\n"
        "    executed_turn=0.5, executed_forward=0.2, fallback=INN.FALLBACK_NONE,\n"
        "    fallback_replaced_proposal=False, effective_turn=0.5, effective_forward=0.2,\n"
        "    cue_present=False, cue_offset_rad=None, cue_distance=None, cue_width_rad=None,\n"
        "    obstacle_present=False, obstacle_distance=None, survival_priority='baseline',\n"
        "    energy=0.75, hunger=0.25, lost_age=0, persist_horizon=4, collision=False,\n"
        "    realized_translation=0.2, residual=0.0, fed=False)\n"
        "tr = INN.InnateTrace(role='r', layout_id='l', world_seed=0, episode=0,\n"
        "    outcome=INN.OUTCOME_HORIZON, n_transitions=1, max_transitions=1, steps=[step])\n"
        "ok = False\n"
        "try:\n"
        "    INN.assert_action_authority(tr)\n"
        "except INST.InstinctAuthorityError:\n"
        "    ok = True\n"
        "print('GUARDS_ACTIVE' if ok else 'GUARDS_STRIPPED')\n")
    out = subprocess.run([sys.executable, "-O", "-c", script], cwd=REPO_V0_2,
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert "GUARDS_ACTIVE" in out.stdout


# ---------------------------------------------------------------------------
# The run refuses to write into a formal namespace.
# ---------------------------------------------------------------------------

def test_the_innate_loop_refuses_a_formal_record_kind(env, renderers):
    with pytest.raises(INN.InnateError):
        INN.run_innate_episode(_agent(), env, encoder=FakeEncoder(),
                               renderer_for=renderers, role=INN.INNATE_ROLE, episode=0,
                               record_kind=cfg.FORMAL_RECORD_KIND)


def test_the_probe_writes_scalar_artifacts_under_its_own_identity(tmp_path, renderers):
    bank = [b for b in RL.build_bank() if b.role == cfg.ROLE_TRAINING][:1]
    out = INN.run_innate_probe(encoder=FakeEncoder(), out_dir=str(tmp_path), bank=bank,
                               episodes=1, n_layouts=1)
    content = out["result"]["content"]
    assert content["record_kind"] == INN.INNATE_RECORD_KIND
    assert content["marker"] == INN.INNATE_MARKER
    assert content["scientific"] is False and content["verdict"] is None
    assert content["shape"]["seed_search"] is False and content["shape"]["tuning"] is False
    assert content["shape"]["food_memory_mechanism"] is False
    assert content["instinct"]["manifest_sha256"] == INST.manifest_hash()
    for name in (INN.RESULT_FILE, INN.LEDGER_FILE, INN.INSTINCT_MANIFEST_FILE,
                 INN.SOURCE_SCHEDULE_FILE):
        assert os.path.exists(os.path.join(str(tmp_path), name))
    blob = json.dumps(content)
    for banned in ("weights", "state_dict", "optimizer", "latent", "tensor("):
        assert banned not in blob.lower() or banned == "weights"
    assert "belief" not in blob
