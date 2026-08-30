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


def test_recurrent_conditions_carry_state_and_the_stateless_control_does_not():
    z = torch.randn((1, cfg.BINOCULAR_LATENT_DIM))
    intero = IN.pack_interoceptive(0.5, (0.1, 0.4), 0.02)
    two = IN.build_integrator(cfg.CONDITION_HUNGER_TWO_EYE)
    flat = IN.build_integrator(cfg.CONDITION_STATELESS_TWO_EYE)
    b_a = two.step(z, intero, two.initial(1))
    b_b = two.step(z, intero, b_a)
    assert not torch.allclose(b_a, b_b), "the recurrent state must carry temporal context"
    f_a = flat.step(z, intero, flat.initial(1))
    f_b = flat.step(z, intero, f_a)
    assert torch.equal(f_a, f_b), "the stateless control has no temporal persistence"


# ---------------------------------------------------------------------------
# The 2026-08-17 capacity amendment: temporal persistence, isolated.
# ---------------------------------------------------------------------------

def test_stateless_parameter_count_is_exactly_the_registered_value():
    flat = IN.build_integrator(cfg.CONDITION_STATELESS_TWO_EYE)
    assert flat.parameter_count() == 790_528
    expected = (cfg.INTEGRATOR_INPUT_DIM * cfg.STATELESS_FUSION_HIDDEN
                + cfg.STATELESS_FUSION_HIDDEN
                + cfg.STATELESS_FUSION_HIDDEN * cfg.STATELESS_BELIEF_DIM
                + cfg.STATELESS_BELIEF_DIM)
    assert flat.parameter_count() == expected


def test_capacity_difference_from_the_gru_is_within_tolerance():
    two = IN.build_integrator(cfg.CONDITION_HUNGER_TWO_EYE).parameter_count()
    flat = IN.build_integrator(cfg.CONDITION_STATELESS_TWO_EYE).parameter_count()
    assert two == 791_040
    assert abs(two - flat) == 512
    assert abs(two - flat) / two <= cfg.MAX_CAPACITY_MISMATCH
    match = IN.capacity_report()["stateless_capacity_match"]
    assert match["matched"] is True
    assert match["absolute_difference"] == 512


def test_both_two_eye_conditions_emit_the_same_belief_width():
    for condition in (cfg.CONDITION_HUNGER_TWO_EYE, cfg.CONDITION_STATELESS_TWO_EYE):
        assert IN.build_integrator(condition).belief_dim == 256
        assert cfg.belief_dim(condition) == 256


def test_both_two_eye_conditions_receive_identical_current_inputs():
    """Same call signature, same widths, same ordered pair - one variable apart."""
    z = torch.randn((1, cfg.BINOCULAR_LATENT_DIM))
    intero = IN.pack_interoceptive(0.4, (0.05, 0.35), 0.01)
    for condition in (cfg.CONDITION_HUNGER_TWO_EYE, cfg.CONDITION_STATELESS_TWO_EYE):
        module = IN.build_integrator(condition)
        out = module.step(z, intero, module.initial(1))
        assert out.shape == (1, 256)
        with pytest.raises(IN.IntegratorError):
            module.step(torch.zeros((1, cfg.LATENT_DIM_PER_EYE)), intero, module.initial(1))


def test_the_stateless_output_cannot_depend_on_any_earlier_history():
    report = IN.assert_stateless(IN.build_integrator(cfg.CONDITION_STATELESS_TWO_EYE))
    assert report["stateless"] is True
    assert report["max_output_deviation_over_histories"] == 0.0
    assert report["includes_a_walked_divergent_prefix"] is True
    assert report["has_recurrent_hidden_state"] is False


def test_the_recurrent_output_does_depend_on_earlier_history():
    report = IN.assert_stateless(IN.build_integrator(cfg.CONDITION_HUNGER_TWO_EYE))
    assert report["stateless"] is False
    assert report["max_output_deviation_over_histories"] > 0.0
    assert report["has_recurrent_hidden_state"] is True


def test_the_stateless_control_preserves_ordered_eye_identity():
    """Swapping the two halves must change the belief, or eye order is not carried."""
    flat = IN.build_integrator(cfg.CONDITION_STATELESS_TWO_EYE)
    intero = IN.pack_interoceptive(0.3, (0.0, 0.4), 0.0)
    d = cfg.LATENT_DIM_PER_EYE
    torch.manual_seed(3)
    left, right = torch.randn((1, d)), torch.randn((1, d))
    normal = flat.step(torch.cat([left, right], dim=-1), intero, flat.initial(1))
    swapped = flat.step(torch.cat([right, left], dim=-1), intero, flat.initial(1))
    assert not torch.allclose(normal, swapped)


def test_both_two_eye_conditions_connect_to_identical_downstream_interfaces():
    shapes = {}
    for condition in (cfg.CONDITION_HUNGER_TWO_EYE, cfg.CONDITION_STATELESS_TWO_EYE):
        agent = AG.build_agent(condition, seed=0)
        counts = agent.parameter_counts()
        shapes[condition] = (counts["forward_model"], counts["value"])
        assert agent.forward_model.belief_dim == 256
        assert agent.value.belief_dim == 256
    assert len(set(shapes.values())) == 1, (
        "the two two-eye conditions must present identical downstream predictor and value "
        "heads, or the contrast would change more than temporal persistence")


def test_the_stateless_control_receives_no_privileged_information():
    """Its inputs are the ordered pair plus the agent's own 4-vector, and nothing else."""
    import inspect
    src = inspect.getsource(IN.StatelessFusion).lower()
    for leak in ("food", "distance", "bearing", "pose", "layout", "contact"):
        assert leak not in src
    assert cfg.INTEGRATOR_INPUT_DIM == cfg.BINOCULAR_LATENT_DIM + cfg.INTEROCEPTIVE_DIM


def test_the_retired_condition_cannot_be_rebuilt_or_minted():
    retired = "hunger_two_eye_non_integrated"
    assert retired in cfg.RETIRED_CONDITIONS
    assert retired not in cfg.CONDITIONS
    with pytest.raises(IN.IntegratorError):
        IN.build_integrator(retired)
    with pytest.raises(ValueError):
        cfg.belief_dim(retired)
    agent = AG.build_agent(cfg.CONDITION_STATELESS_TWO_EYE, seed=0)
    with pytest.raises(PR.PredictorError):
        PR.make_identity(agent.forward_model, condition=retired, seed=0,
                         training_role=cfg.ROLE_TRAINING, n_updates=1)


def test_no_capacity_or_coverage_mismatch_is_silently_omitted():
    report = IN.capacity_report()
    assert report["stateless_capacity_match"]["matched"] is True
    assert report["single_eye_capacity_match"]["matched"] is True
    unmatched = {row["quantity"] for row in report["unmatched_differences"]}
    assert unmatched == {"encoded angular coverage"}
    corrected = report["previously_unmatched_now_corrected"]
    assert corrected[0]["was"] == 0 and corrected[0]["now"] == 790_528
    assert "stereo disparity" in report["does_not_isolate"]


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
    assert match["this_condition_parameters"] == 790128
    assert match["absolute_difference"] == 912
    assert match["matched"] is True
    unmatched = {row["quantity"] for row in report["unmatched_differences"]}
    assert "encoded angular coverage" in unmatched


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
                             training_role=cfg.ROLE_TRAINING, n_updates=5,
                             integrator=agent.integrator).as_record()
    assert ident["inherits_legacy_weights"] is False
    assert ident["pipeline"] == "full_strip_v1"
    assert ident["belief_dim"] == cfg.INTEGRATOR_HIDDEN
    assert ident["integrator_family"] == "recurrent_gru"
    assert ident["stateless"] is False
    assert ident["integrator_parameters"] == 791_040
    PR.assert_checkpoint_usable(ident, belief_dim=cfg.INTEGRATOR_HIDDEN,
                                condition=cfg.CONDITION_HUNGER_TWO_EYE)


def test_the_two_two_eye_checkpoints_cannot_be_interchanged():
    """Belief width cannot separate them any more, so family and statelessness must."""
    recurrent = AG.build_agent(cfg.CONDITION_HUNGER_TWO_EYE, seed=0)
    stateless = AG.build_agent(cfg.CONDITION_STATELESS_TWO_EYE, seed=0)
    r_id = PR.make_identity(recurrent.forward_model, condition=recurrent.condition, seed=0,
                            training_role=cfg.ROLE_TRAINING, n_updates=1,
                            integrator=recurrent.integrator).as_record()
    s_id = PR.make_identity(stateless.forward_model, condition=stateless.condition, seed=0,
                            training_role=cfg.ROLE_TRAINING, n_updates=1,
                            integrator=stateless.integrator).as_record()
    assert r_id["belief_dim"] == s_id["belief_dim"] == 256
    with pytest.raises(PR.PredictorError):
        PR.assert_checkpoint_usable(r_id, condition=cfg.CONDITION_STATELESS_TWO_EYE)
    with pytest.raises(PR.PredictorError):
        PR.assert_checkpoint_usable(s_id, condition=cfg.CONDITION_HUNGER_TWO_EYE)
    PR.assert_checkpoint_usable(r_id, condition=cfg.CONDITION_HUNGER_TWO_EYE)
    PR.assert_checkpoint_usable(s_id, condition=cfg.CONDITION_STATELESS_TWO_EYE)


def test_a_checkpoint_without_the_new_identity_is_refused():
    agent = AG.build_agent(cfg.CONDITION_STATELESS_TWO_EYE, seed=0)
    ident = PR.make_identity(agent.forward_model, condition=agent.condition, seed=0,
                             training_role=cfg.ROLE_TRAINING, n_updates=1,
                             integrator=agent.integrator).as_record()
    stripped = dict(ident)
    stripped.pop("integrator_family")
    with pytest.raises(PR.PredictorError):
        PR.assert_checkpoint_usable(stripped, condition=cfg.CONDITION_STATELESS_TWO_EYE)
    superseded = dict(ident)
    superseded["protocol_version"] = cfg.SUPERSEDED_PROTOCOL_VERSIONS[0]
    with pytest.raises(PR.PredictorError):
        PR.assert_checkpoint_usable(superseded, condition=cfg.CONDITION_STATELESS_TWO_EYE)
    with pytest.raises(PR.PredictorError):
        PR.assert_checkpoint_usable(ident, condition=cfg.CONDITION_STATELESS_TWO_EYE,
                                    campaign_sha256="0" * 64)


def test_a_retired_zero_parameter_artifact_is_refused():
    agent = AG.build_agent(cfg.CONDITION_STATELESS_TWO_EYE, seed=0)
    ident = PR.make_identity(agent.forward_model, condition=agent.condition, seed=0,
                             training_role=cfg.ROLE_TRAINING, n_updates=1,
                             integrator=agent.integrator).as_record()
    stale = dict(ident)
    stale["condition"] = "hunger_two_eye_non_integrated"
    with pytest.raises(PR.PredictorError):
        PR.assert_checkpoint_usable(stale)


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


# ---------------------------------------------------------------------------
# Identity handling across the 2026-08-17 revision.
# ---------------------------------------------------------------------------

def test_the_protocol_revision_advanced_and_names_what_it_supersedes():
    assert cfg.PROTOCOL_VERSION == "swm-p3f-0.2-exploratory"
    assert "swm-p3f-0.1-exploratory" in cfg.SUPERSEDED_PROTOCOL_VERSIONS
    assert cfg.PROTOCOL_VERSION not in cfg.SUPERSEDED_PROTOCOL_VERSIONS


def test_the_data_namespace_is_frozen_so_the_world_did_not_move():
    """A scientific revision must not silently relocate every food source."""
    from seed_world import phase3f_seeds as S
    from seed_world import phase3f_perception as PX
    assert cfg.DATA_NAMESPACE == "swm-p3f-0.1-exploratory"
    assert cfg.DATA_NAMESPACE != cfg.PROTOCOL_VERSION
    assert S.seed_key(S.DOMAIN_FOOD, layout_id="p3d_layout_012").startswith(
        cfg.DATA_NAMESPACE)
    # The perceptual lineage is namespaced by the data identity too.
    assert PX.lineage_id() == (
        "1d361fcf999b729c44a449a6cdb13acf601edbc4e61fc1cc7ee3af63c5c57b49")


def test_step_zero_and_guard_artifacts_remain_valid_under_the_new_revision():
    step_zero = ART.read(os.path.join(ART.DEFAULT_OUT_DIR, ART.STEP_ZERO_FILE))
    guard = ART.read(os.path.join(ART.DEFAULT_OUT_DIR, ART.GUARD_FILE))
    assert step_zero["manifest_sha256"] == (
        "7bbed85d2ce9971b96b9f66796631736bf6b311c63a869636928133bde607b29")
    assert guard["manifest_sha256"] == (
        "8039523878da64c5268582194ebddd3ddaf6ac1bd0694b9e5018d432bd5d9ca4")
    carry = RUN.gate_carry_forward(step_zero, guard)
    assert carry["valid"] is True, carry["failed_checks"]
    assert carry["gates_regenerated"] is False
    assert carry["produced_under"] in cfg.SUPERSEDED_PROTOCOL_VERSIONS
    assert guard["content"]["selected"]["horizon"] == 192
    assert guard["content"]["selected"]["food_radius"] == 1.8


def test_the_campaign_is_still_four_conditions_and_sixteen_unique_jobs():
    record = RUN.campaign_record()
    jobs = record["content"]["jobs"]
    assert len(cfg.CONDITIONS) == 4
    assert len(jobs) == 16
    assert len({j["job_id"] for j in jobs}) == 16
    assert cfg.CONDITION_STATELESS_TWO_EYE in {j["condition"] for j in jobs}
    assert "hunger_two_eye_non_integrated" not in {j["condition"] for j in jobs}


def test_the_campaign_hash_moved_with_the_condition_definition():
    """No artifact may claim compatibility with both campaigns."""
    record = RUN.campaign_record()
    assert record["manifest_sha256"] != (
        "4b2a3eb31ae7596cb70794167393f437df02fe2b516d5ab9bb7a62e136c58e1d")
    assert record["content"]["protocol_version"] == cfg.PROTOCOL_VERSION


# ---------------------------------------------------------------------------
# The registered workload.
# ---------------------------------------------------------------------------

def test_workload_arithmetic_matches_the_campaign_registry():
    from seed_world import phase3f_workload as WL
    record = WL.workload(horizon=192)
    agreement = WL.assert_matches_campaign(RUN.campaign_record(), record)
    assert agreement["agrees_with_campaign"] is True
    assert agreement["n_jobs"] == 16
    assert agreement["n_learned_jobs"] == 12


def test_workload_reports_counts_and_never_invents_a_wall_clock():
    from seed_world import phase3f_workload as WL
    c = WL.workload(horizon=192)["content"]
    assert c["wall_clock_estimated_here"] is False
    assert c["kind"].startswith("operational metadata")
    assert c["jobs"] == {"total": 16, "learned": 12, "baseline": 4,
                         "unit": "one (condition, seed) pair"}
    assert c["horizon"] == 192
    assert c["encoding"]["eye_images_per_episode_upper_bound"] == 2 * (192 + 1)
    assert c["encoding"]["baseline_encodes"] == 0
    assert c["candidate_actions"]["per_learned_transition"] == cfg.N_CANDIDATE_ACTIONS
    assert c["candidate_actions"]["costs_encoder_calls"] is False
    assert c["conditions"]["random_walk_baseline"] == cfg.CONDITION_RANDOM_WALK
    assert c["conditions"]["trains_parameters"][cfg.CONDITION_RANDOM_WALK] is False
    assert c["conditions"]["trains_parameters"][cfg.CONDITION_STATELESS_TWO_EYE] is True
    assert "step_zero.json" in c["durable_artifact_categories"]
    assert "encoder weights" in c["kept_out_of_version_control"]


def test_workload_transition_totals_are_internally_consistent():
    from seed_world import phase3f_workload as WL
    c = WL.workload(horizon=192)["content"]
    eps = c["episodes_per_job"]
    assert eps["total"] == eps["train"] + eps["evaluation"] + eps["consolidation"]
    assert c["transitions"]["per_learned_job"] == eps["total"] * c["horizon"]
    assert c["transitions"]["per_learned_condition"] == (
        c["transitions"]["per_learned_job"] * cfg.N_SEEDS)
    assert c["transitions"]["registered_upper_bound"] is True
