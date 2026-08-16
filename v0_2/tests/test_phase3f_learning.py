"""Phase 3-F: the learning path, the role firewall, the ledger and the runner contract.

Fast structural tests. They use the deterministic fixture encoder, which is a **fake** and is
labelled as one everywhere it appears; the real guarded encoder is exercised by the smoke.
"""

from __future__ import annotations

import os

import numpy as np
import pytest
import torch

from seed_world import phase3f_agent as AG
from seed_world import phase3f_artifacts as ART
from seed_world import phase3f_config as cfg
from seed_world import phase3f_consolidation as CS
from seed_world import phase3f_episodes as EP
from seed_world import phase3f_integrator as IN
from seed_world import phase3f_ledger as LG
from seed_world import phase3f_predictor as PR
from seed_world import phase3f_roles as RL
from seed_world import phase3f_run as RUN
from seed_world import phase3f_value as VL
from seed_world.pipeline import renderer_for_world

from tests.fake_encoder import FakeEncoder

FOOD_RADIUS = 1.8
HORIZON = 6


@pytest.fixture(scope="module")
def bank():
    return RL.build_bank()


@pytest.fixture(scope="module")
def env(bank):
    entry = RL.layouts_in_role(bank, cfg.ROLE_TRAINING)[0]
    return EP.build_environment(entry.world, entry.layout_id, FOOD_RADIUS), entry.layout_id


@pytest.fixture(scope="module")
def renderer(env):
    return renderer_for_world(env[0].base_world)


# ---------------------------------------------------------------------------
# The role firewall.
# ---------------------------------------------------------------------------

def test_roles_partition_the_bank_and_seal_the_confirmatory_reserve(bank):
    report = RL.assert_disjoint(bank)
    assert report["disjoint"] is True
    assert report["sizes"][cfg.ROLE_TRAINING] == cfg.N_TRAINING_LAYOUTS
    assert report["sizes"][cfg.ROLE_CONSOLIDATION] == cfg.N_CONSOLIDATION_LAYOUTS
    assert report["sizes"][cfg.ROLE_EVALUATION] == cfg.N_EVALUATION_LAYOUTS
    assert report["sealed_reserved"] > 0


def test_no_validation_layout_may_be_trained_on_or_consolidated_on():
    with pytest.raises(RL.RoleError):
        RL.assert_role_permits(cfg.ROLE_EVALUATION, "plastic_update")
    with pytest.raises(RL.RoleError):
        RL.assert_role_permits(cfg.ROLE_EVALUATION, "consolidation_decision")
    RL.assert_role_permits(cfg.ROLE_EVALUATION, "measure")


def test_the_training_role_may_not_decide_consolidation():
    with pytest.raises(RL.RoleError):
        RL.assert_role_permits(cfg.ROLE_TRAINING, "consolidation_decision")
    with pytest.raises(RL.RoleError):
        CS.assert_consolidation_role(cfg.ROLE_TRAINING)
    CS.assert_consolidation_role(cfg.ROLE_CONSOLIDATION)


def test_the_confirmatory_reserve_cannot_be_enumerated_or_seeded(bank):
    with pytest.raises(RL.RoleError):
        RL.layouts_in_role(bank, cfg.ROLE_SEALED)
    from seed_world import phase3f_seeds as S
    with pytest.raises(S.SeedDomainError):
        S.resolve_mapping(role=cfg.ROLE_SEALED, layout_ids=["x"], seed_indices=[0],
                          episodes=1)


def test_role_manifest_never_records_the_sealed_layout_ids(bank):
    content = RL.build_role_manifest(bank)["content"]
    assert content["sealed_layout_ids_recorded"] is False
    assert cfg.ROLE_SEALED not in content["roles"]
    assert content["calibration_opened"] is False


# ---------------------------------------------------------------------------
# Causal ordering.
# ---------------------------------------------------------------------------

def _tiny_agent(condition=cfg.CONDITION_HUNGER_TWO_EYE):
    return AG.build_agent(condition, seed=0)


def test_causal_order_is_enforced_not_trusted():
    agent = _tiny_agent()
    loop = AG.CausalLoop(agent, learning=False)
    b = agent.integrator.initial(1)
    z = torch.zeros((1, cfg.BINOCULAR_LATENT_DIM))
    a = torch.zeros((1, 2))
    with pytest.raises(AG.CausalOrderViolation):
        loop.score(z)                              # score before predict
    loop.predict(b, z, a)
    with pytest.raises(AG.CausalOrderViolation):
        loop.predict(b, z, a)                      # predict twice
    loop.score(z)
    with pytest.raises(AG.CausalOrderViolation):
        loop.score(z)                              # score twice


def test_ordering_proof_is_zero_to_n_minus_one(env, renderer):
    agent = _tiny_agent()
    e, layout_id = env
    trace = AG.run_learned_episode(
        agent, e, encoder=FakeEncoder(), renderer=renderer, role=cfg.ROLE_TRAINING,
        layout_id=layout_id, seed_index=0, episode=0, horizon=HORIZON, learning=True,
        exploring=True)
    assert trace.ordering["updates_at_prediction_is_0_to_n_minus_1"] is True
    assert trace.ordering["n_predictions"] == trace.ordering["n_updates"]
    assert trace.ordering["scored_and_trained_tensor_identical"] is True


def test_a_leaked_update_is_caught():
    """Forge the exact corruption the proof exists to detect."""
    agent = _tiny_agent()
    loop = AG.CausalLoop(agent, learning=False)
    loop.updates_at_prediction = [0, 2, 3]
    loop.n_predictions = 3
    loop.n_updates = 3
    with pytest.raises(AG.CausalOrderViolation):
        loop.ordering_proof()


# ---------------------------------------------------------------------------
# The integrator and its controls.
# ---------------------------------------------------------------------------

def test_belief_resets_only_at_episode_boundaries():
    for condition in cfg.LEARNED_CONDITIONS:
        integrator = IN.build_integrator(condition)
        b0 = integrator.initial(1)
        assert torch.count_nonzero(b0) == 0
        assert b0.shape == (1, integrator.belief_dim)


def test_recurrent_conditions_carry_state_and_the_control_does_not():
    z = torch.randn((1, cfg.BINOCULAR_LATENT_DIM))
    intero = IN.pack_interoceptive(0.5, (0.1, 0.4), 0.02)
    two = IN.build_integrator(cfg.CONDITION_HUNGER_TWO_EYE)
    flat = IN.build_integrator(cfg.CONDITION_NON_INTEGRATED)
    b_a = two.step(z, intero, two.initial(1))
    b_b = two.step(z, intero, b_a)
    assert not torch.allclose(b_a, b_b), "the recurrent state must carry temporal context"
    f_a = flat.step(z, intero, flat.initial(1))
    f_b = flat.step(z, intero, f_a)
    assert torch.allclose(f_a, f_b), "the non-integrated control has no temporal persistence"
    assert flat.parameter_count() == 0


def test_left_right_ordering_is_structural():
    z = torch.cat([torch.ones((1, cfg.LATENT_DIM_PER_EYE)),
                   torch.zeros((1, cfg.LATENT_DIM_PER_EYE))], dim=-1)
    intero = IN.pack_interoceptive(0.25, (0.0, 0.4), 0.0)
    left_only = IN.SingleEyeIntegrator(eye="left")
    right_only = IN.SingleEyeIntegrator(eye="right")
    right_only.load_state_dict(left_only.state_dict())
    b_left = left_only.step(z, intero, left_only.initial(1))
    b_right = right_only.step(z, intero, right_only.initial(1))
    assert not torch.allclose(b_left, b_right), (
        "the two eyes occupy fixed, distinguishable halves of the ordered pair")


def test_wrong_width_input_is_refused():
    two = IN.build_integrator(cfg.CONDITION_HUNGER_TWO_EYE)
    with pytest.raises(IN.IntegratorError):
        two.step(torch.zeros((1, cfg.LATENT_DIM_PER_EYE)),
                 IN.pack_interoceptive(0.25, (0.0, 0.4), 0.0), two.initial(1))


def test_capacity_arithmetic_for_the_controls():
    report = IN.capacity_report()
    match = report["single_eye_capacity_match"]
    assert match["two_eye_parameters"] == 791040
    assert match["single_eye_parameters"] == 790128
    assert match["absolute_difference"] == 912
    assert match["matched"] is True
    unmatched = {row["quantity"] for row in report["unmatched_differences"]}
    assert "encoded angular coverage" in unmatched
    assert "integrator parameters and temporal persistence" in unmatched


def test_per_eye_recoverability_probe_detects_a_discarded_eye():
    rng = np.random.default_rng(0)
    left = rng.normal(size=(40, 8))
    right = rng.normal(size=(40, 8))
    both = np.concatenate([left, right], axis=1)
    good = IN.eye_recovery_probe(both, left, right, ridge=1e-6)
    assert good["both_eyes_recoverable"] is True
    assert good["is_an_agent_input"] is False
    left_only = np.concatenate([left, np.zeros_like(right)], axis=1)
    bad = IN.eye_recovery_probe(left_only, left, right, ridge=1e-6)
    assert bad["right_r2"] < good["right_r2"]


# ---------------------------------------------------------------------------
# Predictor lineage and value updates.
# ---------------------------------------------------------------------------

def test_predictor_identity_records_the_full_lineage():
    agent = _tiny_agent()
    ident = PR.make_identity(agent.forward_model, condition=agent.condition, seed=0,
                             training_role=cfg.ROLE_TRAINING, n_updates=5).as_record()
    assert ident["inherits_legacy_weights"] is False
    assert ident["pipeline"] == "full_strip_v1"
    assert ident["belief_dim"] == cfg.INTEGRATOR_HIDDEN
    PR.assert_checkpoint_usable(ident, belief_dim=cfg.INTEGRATOR_HIDDEN)


def test_value_updates_consume_only_agent_facing_transitions():
    import inspect
    src = inspect.getsource(VL.DriveValueLearner.update)
    for leak in ("food", "distance", "bearing", "pose", "layout"):
        assert leak not in src
    params = list(inspect.signature(VL.DriveValueLearner.update).parameters)
    assert params == ["self", "belief_t", "hunger_t", "r_drive", "belief_t1", "hunger_t1",
                      "terminal"]


def test_value_learner_records_reward_only_on_terminal_resolutions():
    agent = _tiny_agent()
    learner = agent.value_learner
    b = agent.integrator.initial(1)
    for _ in range(5):
        learner.update(b, 0.4, 0.0, b, 0.41, terminal=False)
    learner.update(b, 0.4, 0.4, b, 0.0, terminal=True)
    summary = learner.summary()
    assert summary["n_rewarded_updates"] == 1
    assert summary["n_zero_reward_updates"] == 5
    assert summary["all_r_drive_non_negative"] is True
    assert summary["reward_only_on_terminal_resolution"] is True


def test_candidate_actions_stay_inside_the_unchanged_support():
    from seed_world import policy as POL
    import math
    for turn, fwd in cfg.candidate_actions():
        assert abs(turn) <= math.radians(POL.MAX_TURN_DEG) + 1e-12
        assert POL.MIN_FORWARD - 1e-12 <= fwd <= POL.MAX_FORWARD + 1e-12
    assert len(set(cfg.candidate_actions())) == cfg.N_CANDIDATE_ACTIONS


def test_action_selection_is_argmax_of_the_named_component():
    scored = [VL.ScoredAction(index=i, turn=0.0, forward=0.2, drive_value=v,
                              predicted_error=0.0, total=v)
              for i, v in enumerate([0.1, 0.9, 0.4])]
    assert VL.select_action(scored).index == 1


def test_the_random_walk_baseline_is_unchanged():
    from seed_world import policy as POL
    assert POL.manifest_hash() == POL.manifest_hash(POL.POLICY_MANIFEST)
    assert POL.POLICY_MANIFEST["parameters"] == {"max_turn_deg": 20.0, "min_forward": 0.2,
                                                 "max_forward": 0.6}
    assert POL.POLICY_MANIFEST["inherited_from"] == "v0.1 instinct.random_walk_action"


# ---------------------------------------------------------------------------
# Consolidation.
# ---------------------------------------------------------------------------

def test_rejection_restores_the_stable_reference():
    agent = _tiny_agent()
    consolidator = CS.Consolidator(agent)
    stable_hashes = consolidator.stable.state_hashes()
    with torch.no_grad():                       # move the plastic model
        for p in agent.forward_model.parameters():
            p.add_(torch.randn_like(p) * 0.05)
    assert agent.state_hashes() != stable_hashes

    worse = CS.Evidence(mean_residual=0.9, resolution_rate=0.0, action_sensitivity=0.01,
                        n_episodes=4)
    better = CS.Evidence(mean_residual=0.1, resolution_rate=0.5, action_sensitivity=0.01,
                         n_episodes=4)
    assert all(CS.decide(worse, better).values()) is True
    assert CS.decide(better, worse)["improves_prediction_or_resolution"] is False

    # exercise the recovery path directly
    agent.integrator.load_state_dict(consolidator.stable.integrator.state_dict())
    agent.forward_model.load_state_dict(consolidator.stable.forward_model.state_dict())
    agent.value.load_state_dict(consolidator.stable.value.state_dict())
    assert agent.state_hashes() == stable_hashes


def test_acceptance_requires_every_check():
    base = dict(mean_residual=0.5, resolution_rate=0.2, action_sensitivity=0.01,
                n_episodes=4)
    stable = CS.Evidence(**base)
    lost_sensitivity = CS.Evidence(mean_residual=0.1, resolution_rate=0.5,
                                   action_sensitivity=-0.01, n_episodes=4)
    assert CS.decide(stable, lost_sensitivity)[
        "preserves_positive_action_sensitivity"] is False
    single_episode = CS.Evidence(mean_residual=0.1, resolution_rate=0.5,
                                 action_sensitivity=0.01, n_episodes=1)
    assert CS.decide(stable, single_episode)[
        "holds_across_more_than_one_episode"] is False
    destroyed = CS.Evidence(mean_residual=5.0, resolution_rate=0.9,
                            action_sensitivity=0.01, n_episodes=4)
    assert CS.decide(stable, destroyed)["does_not_destroy_self_prediction"] is False


def test_parameter_distance_is_zero_for_a_clone():
    agent = _tiny_agent()
    twin = AG.clone_agent(agent)
    d = CS.parameter_distance(agent, twin)
    assert d["total"] == pytest.approx(0.0, abs=1e-9)


def test_freeze_produces_a_model_that_cannot_learn():
    agent = _tiny_agent()
    frozen = AG.freeze(agent)
    assert all(not p.requires_grad for p in frozen.forward_model.parameters())
    assert all(not p.requires_grad for p in frozen.integrator.parameters())
    assert frozen.state_hashes() == agent.state_hashes()


# ---------------------------------------------------------------------------
# The Emergence Ledger.
# ---------------------------------------------------------------------------

def test_every_ledger_entry_has_exactly_one_origin():
    report = LG.validate(LG.PRE_REGISTERED)
    assert report["each_behavior_has_exactly_one_origin"] is True


def test_a_duplicate_or_unknown_origin_is_refused():
    with pytest.raises(LG.LedgerError):
        LG.validate([LG.LedgerEntry("x", "not_an_origin", "e", True)])
    dup = LG.LedgerEntry("x", LG.ORIGIN_LEARNED, "e", True)
    other = LG.LedgerEntry("x", LG.ORIGIN_INSTINCT, "e", False)
    with pytest.raises(LG.LedgerError):
        LG.validate([dup, other])


def test_pre_registered_rows_are_present_and_correctly_classified():
    by_behavior = {e.behavior: e for e in LG.PRE_REGISTERED}
    assert by_behavior["hunger exists and creates internal pressure"].origin == \
        LG.ORIGIN_INSTINCT
    assert by_behavior["actual food contact resolves hunger"].origin == LG.ORIGIN_PHYSICS
    for learned in ("food recognition", "searching behaviour", "route and obstacle behaviour"):
        assert by_behavior[learned].origin == LG.ORIGIN_LEARNED
        assert by_behavior[learned].claimable is True


def test_smoke_behaviour_is_never_evidence_of_emergence():
    ledger = LG.build_ledger(record_kind=cfg.SMOKE_RECORD_KIND)["content"]
    assert ledger["anything_claimable"] is False
    assert all(row["claimable"] is False for row in ledger["entries"])
    formal = LG.build_ledger(record_kind=cfg.FORMAL_RECORD_KIND)["content"]
    assert formal["anything_claimable"] is True


def test_inter_agent_origin_is_present_and_empty():
    ledger = LG.build_ledger(record_kind=cfg.FORMAL_RECORD_KIND)["content"]
    assert ledger["structurally_empty_origins"] == {LG.ORIGIN_INTER_AGENT: []}


def test_ledger_has_a_human_readable_form():
    text = LG.render_text(LG.build_ledger(record_kind=cfg.FORMAL_RECORD_KIND))
    assert "EMERGENCE LEDGER" in text
    for origin in LG.ORIGINS:
        assert origin in text


# ---------------------------------------------------------------------------
# Artifacts, campaign and retry semantics.
# ---------------------------------------------------------------------------

def test_smoke_records_are_refused_by_a_formal_index():
    smoke = {"content": {"record_kind": cfg.SMOKE_RECORD_KIND}}
    formal = {"content": {"record_kind": cfg.FORMAL_RECORD_KIND}}
    ART.assert_not_in_formal_index([formal])
    with pytest.raises(ART.ArtifactError):
        ART.assert_not_in_formal_index([formal, smoke])


def test_smoke_output_lives_in_a_separate_tree():
    assert ART.out_dir(cfg.MODE_SMOKE).endswith("_smoke")
    assert ART.out_dir(cfg.MODE_FORMAL_JOB).endswith("formal_v1")


def test_the_campaign_matrix_is_deterministic_and_total():
    a = RUN.campaign_record()
    b = RUN.campaign_record()
    assert a["manifest_sha256"] == b["manifest_sha256"]
    jobs = a["content"]["jobs"]
    assert len(jobs) == len(cfg.CONDITIONS) * len(cfg.SEEDS)
    assert len({j["job_id"] for j in jobs}) == len(jobs)
    assert a["content"]["stop_at_first_failure"] is True
    assert a["content"]["arm_seed_layout_selectable_by_cli"] is False


def test_a_tampered_artifact_fails_revalidation(tmp_path):
    path = os.path.join(tmp_path, "r.json")
    ART.write(path, ART.envelope({"a": 1}))
    assert ART.read(path)["content"] == {"a": 1}
    import json
    with open(path, "r+", encoding="utf-8") as fh:
        record = json.load(fh)
        record["content"]["a"] = 2
        fh.seek(0)
        json.dump(record, fh)
        fh.truncate()
    with pytest.raises(ART.ArtifactError):
        ART.read(path)


def test_a_failed_job_is_never_resumed_in_place(tmp_path):
    root = str(tmp_path)
    jid = "cond__seed00"
    assert ART.next_attempt(root, jid) == 0
    partial = ART.attempt_dir(root, jid, 0)
    ART.write(os.path.join(partial, ART.RESULT_FILE),
              ART.envelope({"run_status": cfg.RUN_STATUS_FAILED}))
    assert ART.job_is_complete(root, jid) is None
    assert ART.next_attempt(root, jid) == 1, "a retry claims a NEW attempt directory"
    good = ART.attempt_dir(root, jid, 1)
    ART.write(os.path.join(good, ART.RESULT_FILE),
              ART.envelope({"run_status": cfg.RUN_STATUS_COMPLETE}))
    assert ART.job_is_complete(root, jid) == good
    assert ART.next_attempt(root, jid) == 2


def test_formal_execution_requires_the_token():
    with pytest.raises(RUN.AuthorizationError):
        RUN.authorize_formal(token=None, expected_protocol_sha256=None)
    with pytest.raises(RUN.AuthorizationError):
        RUN.authorize_formal(token="please", expected_protocol_sha256=None)


def test_the_forced_resolution_fixture_is_refused_by_a_formal_job(env, renderer):
    e, layout_id = env
    with pytest.raises(RUN.RunError):
        RUN.run_job(condition=cfg.CONDITION_HUNGER_TWO_EYE, seed=0, encoder=FakeEncoder(),
                    shape=RUN.shape_for(cfg.MODE_SMOKE), horizon=HORIZON,
                    food_radius=FOOD_RADIUS, record_kind=cfg.FORMAL_RECORD_KIND,
                    forced_resolution_step=1)


def test_no_scientific_value_is_a_cli_flag():
    """Enumerate the parser's real options rather than grepping the help text."""
    import importlib.util
    import sys
    tools = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "tools", "run_phase_3f.py")
    spec = importlib.util.spec_from_file_location("run_phase_3f_cli", tools)
    module = importlib.util.module_from_spec(spec)
    sys.modules["run_phase_3f_cli"] = module
    spec.loader.exec_module(module)

    options = module.option_strings()
    for banned in ("--condition", "--seed", "--layout", "--lr", "--learning-rate",
                   "--horizon", "--radius", "--epsilon", "--discount", "--arm",
                   "--gamma", "--episodes"):
        assert banned not in options, f"{banned} must not be a CLI flag"
    assert {"--encoder", "--out-dir", "--token", "--job"} <= options
