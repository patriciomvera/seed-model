"""Phase 3-F revised path: food placement, bootstrap, checkpoints and the formal firewall.

These tests pin the properties that make a later comparison meaningful — that every condition
faces the same physical world, that the source moves, that evaluation placements are unseen,
that a bootstrap cannot manufacture its own exposure, and that no token opens the formal gate
while O7 and O8 are unresolved.
"""

from __future__ import annotations

import os

import pytest

from seed_world import phase3f_config as p3f
from seed_world import phase3f_energy_agent as AG
from seed_world import phase3f_energy_bootstrap as BS
from seed_world import phase3f_energy_checkpoints as CK
from seed_world import phase3f_energy_config as cfg
from seed_world import phase3f_energy_episodes as EP
from seed_world import phase3f_energy_food as FOOD
from seed_world import phase3f_energy_run as RUN
from seed_world import phase3f_energy_seeds as S
from seed_world import phase3f_energy_workload as WL
from seed_world import phase3f_perception as PX
from seed_world import phase3f_roles as RL
from seed_world import phase3f_seeds as HS


@pytest.fixture(scope="module")
def bank():
    return RL.build_bank()


@pytest.fixture(scope="module")
def train_layout(bank):
    return RL.layouts_in_role(bank, cfg.ROLE_TRAINING)[0]


# ---------------------------------------------------------------------------
# Food placement.
# ---------------------------------------------------------------------------

def test_placement_changes_across_episode_ids(train_layout):
    placements = [FOOD.place_food(train_layout.world, role=cfg.ROLE_TRAINING, world_seed=0,
                                  layout_id=train_layout.layout_id, episode=e).center
                  for e in range(12)]
    assert len(set(placements)) == len(placements), "the source must move between bouts"


def test_placement_is_identical_across_paired_conditions(train_layout):
    """The key carries no condition, so every arm faces the same physical schedule."""
    schedule = [FOOD.place_food(train_layout.world, role=cfg.ROLE_TRAINING, world_seed=0,
                                layout_id=train_layout.layout_id, episode=e)
                for e in range(8)]
    # Re-resolving under a different condition is not even expressible: the key has no slot.
    again = [FOOD.place_food(train_layout.world, role=cfg.ROLE_TRAINING, world_seed=0,
                             layout_id=train_layout.layout_id, episode=e)
             for e in range(8)]
    report = FOOD.assert_schedules_paired(schedule, again)
    assert report["identical"] and report["distinct_positions"] == 8


def test_condition_identity_cannot_affect_placement():
    report = S.assert_food_key_excludes_condition()
    assert set(report["refused_components"]) == {"condition", "model_seed"}
    assert report["food_key_components"] == ["role", "world_seed", "layout_id", "episode"]
    for forbidden in ("condition", "model_seed"):
        with pytest.raises(S.SeedDomainError):
            S.seed_key(S.DOMAIN_FOOD, role=cfg.ROLE_TRAINING, world_seed=0,
                       layout_id="p3d_layout_000", episode=0,
                       **{forbidden: 1 if "seed" in forbidden else "x"})


def test_a_different_world_seed_gives_a_different_schedule(train_layout):
    a = [FOOD.place_food(train_layout.world, role=cfg.ROLE_TRAINING, world_seed=0,
                         layout_id=train_layout.layout_id, episode=e).center
         for e in range(6)]
    b = [FOOD.place_food(train_layout.world, role=cfg.ROLE_TRAINING, world_seed=1,
                         layout_id=train_layout.layout_id, episode=e).center
         for e in range(6)]
    assert a != b


def test_roles_receive_disjoint_placements_and_evaluation_is_unseen(bank):
    train = RL.layouts_in_role(bank, cfg.ROLE_TRAINING)[:2]
    evaluate = RL.layouts_in_role(bank, cfg.ROLE_EVALUATION)[:2]
    schedules = {
        cfg.ROLE_TRAINING: FOOD.build_schedule(
            [(e.layout_id, e.world) for e in train], role=cfg.ROLE_TRAINING,
            world_seed=0, episodes=6),
        cfg.ROLE_EVALUATION: FOOD.build_schedule(
            [(e.layout_id, e.world) for e in evaluate], role=cfg.ROLE_EVALUATION,
            world_seed=0, episodes=6),
    }
    report = FOOD.assert_roles_disjoint(schedules)
    assert report["layouts_disjoint"] and report["placements_unseen_in_training"]
    assert report["shared"] == 0


def test_the_source_never_starts_in_contact_with_the_body(bank):
    from seed_world.morphology import PRIMARY_MORPHOLOGY

    entry = RL.layouts_in_role(bank, cfg.ROLE_TRAINING)[0]
    env = EP.build_environment(entry.world, entry.layout_id, world_seed=0)
    for episode in range(12):
        pose = env.start_pose(role=cfg.ROLE_TRAINING, episode=episode)
        food = env.place(role=cfg.ROLE_TRAINING, episode=episode, start=pose)
        assert not food.is_contact(pose.x, pose.y), "the bout would begin already solved"
        gap = ((pose.x - food.center[0]) ** 2 + (pose.y - food.center[1]) ** 2) ** 0.5
        assert gap >= PRIMARY_MORPHOLOGY.radius + food.radius \
            + cfg.FOOD_START_SEPARATION_MARGIN - 1e-9


def test_illegal_samples_are_deterministically_rejected_and_counted(train_layout):
    a = FOOD.place_food(train_layout.world, role=cfg.ROLE_TRAINING, world_seed=0,
                        layout_id=train_layout.layout_id, episode=0)
    b = FOOD.place_food(train_layout.world, role=cfg.ROLE_TRAINING, world_seed=0,
                        layout_id=train_layout.layout_id, episode=0)
    assert a.center == b.center and a.resample_count == b.resample_count
    assert a.resample_count >= 0
    legal, reason = FOOD.is_legal_center(train_layout.world, a.center[0], a.center[1],
                                         a.radius)
    assert legal and reason == ""


def test_every_placement_is_reachable_by_the_body(bank):
    entry = RL.layouts_in_role(bank, cfg.ROLE_TRAINING)[0]
    for episode in range(10):
        food = FOOD.place_food(entry.world, role=cfg.ROLE_TRAINING, world_seed=0,
                               layout_id=entry.layout_id, episode=episode)
        report = FOOD.assert_reachable(entry.world, food.center, food.radius)
        assert report["reachable"] and report["n_admissible_body_centres"] > 0


def test_no_visibility_or_fov_criterion_exists_in_the_placement_law():
    assert not cfg.PLACEMENT_USES_VISIBILITY
    manifest = FOOD.build_schedule_manifest({})["content"]
    assert manifest["placement_law"]["uses_visibility_or_fov"] is False
    assert manifest["placement_law"]["uses_condition_or_learned_metric"] is False
    source = open(FOOD.__file__, encoding="utf-8").read()
    for banned in ("sample_binocular", "EyePercept", "encoded_aperture", "field_of_view"):
        assert banned not in source, f"{banned} would make placement depend on what is seen"


def test_the_food_geometry_is_unchanged_from_the_historical_design():
    assert cfg.FOOD_RADIUS == 1.8
    assert cfg.FOOD_N_VERTICES == p3f.FOOD_N_VERTICES == 12
    assert cfg.FOOD_KIND == p3f.FOOD_KIND
    assert cfg.FOOD_NON_COLLIDABLE == p3f.FOOD_NON_COLLIDABLE is True
    assert cfg.FOOD_WALL_BAND == p3f.FOOD_WALL_BAND
    assert cfg.FOOD_SURFACE_CLEARANCE == p3f.FOOD_SURFACE_CLEARANCE


def test_the_source_never_enters_the_collision_world(train_layout):
    food = FOOD.place_food(train_layout.world, role=cfg.ROLE_TRAINING, world_seed=0,
                           layout_id=train_layout.layout_id, episode=0)
    FOOD.assert_food_absent_from_collision_world(train_layout.world, food)
    assert len(FOOD.perception_world(train_layout.world, food).objects) \
        == len(train_layout.world.objects) + 1


def test_the_revised_namespace_cannot_collide_with_the_historical_one():
    report = S.assert_namespace_is_new()
    assert report["distinct"]
    assert report["historical_namespace"] == HS.cfg.DATA_NAMESPACE
    assert report["revised_namespace"] == cfg.DATA_NAMESPACE
    assert cfg.DATA_NAMESPACE not in cfg.SUPERSEDED_PROTOCOL_VERSIONS


def test_the_perceptual_lineage_namespace_is_frozen_so_step_zero_stays_valid():
    assert cfg.PERCEPTION_LINEAGE_NAMESPACE == p3f.DATA_NAMESPACE
    assert cfg.PERCEPTION_LINEAGE_NAMESPACE != cfg.DATA_NAMESPACE
    # The lineage id must be byte-identical to the historical one.
    assert PX.lineage_id() == PX.lineage_id(PX.SELECTED_PIPELINE)
    committed = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "experiments", p3f.EXPERIMENT_ID, "step_zero.json")
    if os.path.isfile(committed):
        import json
        record = json.load(open(committed, encoding="utf-8"))
        recorded = record["content"]["arms"][PX.SELECTED_PIPELINE]["lineage_id"]
        assert recorded == PX.lineage_id(), \
            "the revised namespace must not move the perceptual lineage"


def test_rng_domains_do_not_collide(bank):
    ids = [e.layout_id for e in RL.layouts_in_role(bank, cfg.ROLE_TRAINING)[:3]]
    report = S.assert_domains_disjoint(role=cfg.ROLE_TRAINING, world_seed=0,
                                       layout_ids=ids, episodes=6,
                                       conditions=cfg.LEARNED_CONDITIONS)
    assert report["disjoint"] and report["collisions"] == []


# ---------------------------------------------------------------------------
# Bootstrap.
# ---------------------------------------------------------------------------

def _fake_outcome(fed: bool, episode: int = 0, forced=None) -> EP.EpisodeOutcome:
    return EP.EpisodeOutcome(
        role=cfg.ROLE_TRAINING, layout_id="p3d_layout_000", world_seed=0, episode=episode,
        max_transitions=cfg.MAX_TRANSITIONS, n_transitions=10,
        outcome=cfg.OUTCOME_FED if fed else cfg.OUTCOME_STARVED, fed=fed,
        transition_of_contact=9 if fed else None, n_collisions=0, n_zero_displacement=0,
        path_length=1.0, energy_at_contact=0.5 if fed else None, final_energy=0.0,
        final_hunger=1.0, hunger_auc=5.0, start_distance_to_food=5.0, n_fallback=10,
        n_learned_selection=0, n_epsilon_explore=0, forced=forced)


def test_bootstrap_stops_at_the_sixteenth_natural_fed():
    calls = {"n": 0}

    def runner(layout_id, episode):
        calls["n"] += 1
        return _fake_outcome(fed=(episode % 2 == 0), episode=episode)

    result = BS.run_bootstrap(episode_runner=runner, layout_ids=["a", "b"])
    assert result.status == BS.STATUS_READY and result.ready
    assert result.n_fed == cfg.BOOTSTRAP_MIN_NATURAL_FED == 16
    assert result.n_episodes == 31, "the 16th FED lands on the 31st episode of this pattern"
    assert calls["n"] == result.n_episodes


def test_the_cap_invalidates_the_job_rather_than_adjusting_anything():
    result = BS.run_bootstrap(episode_runner=lambda l, e: _fake_outcome(fed=False, episode=e),
                              layout_ids=["a"])
    assert result.status == BS.STATUS_INVALID and result.invalid
    assert result.n_episodes == cfg.BOOTSTRAP_HARD_CAP_EPISODES == 128
    assert result.min_required == cfg.BOOTSTRAP_MIN_NATURAL_FED
    record = result.as_record()
    assert record["threshold_lowered"] is False and record["cap_raised"] is False
    assert "failed learning" in record["interpretation"]


def test_a_forced_outcome_is_refused_by_the_natural_bootstrap():
    with pytest.raises(BS.BootstrapError):
        BS.run_bootstrap(
            episode_runner=lambda l, e: _fake_outcome(fed=True, episode=e,
                                                      forced=cfg.OUTCOME_FED),
            layout_ids=["a"])


def test_forced_fixtures_are_refused_outside_the_engineering_namespaces():
    for kind in cfg.OUTCOMES:
        forced = EP.ForcedOutcome(kind=kind, namespace=cfg.PROBE_RECORD_KIND)
        with pytest.raises(EP.ForcedOutcomeError):
            EP.assert_forced_outcome_allowed(forced, cfg.PROBE_RECORD_KIND)
        with pytest.raises(EP.ForcedOutcomeError):
            EP.assert_forced_outcome_allowed(forced, cfg.FORMAL_RECORD_KIND)
    ok = EP.ForcedOutcome(kind=cfg.OUTCOME_FED, namespace=cfg.SMOKE_RECORD_KIND)
    EP.assert_forced_outcome_allowed(ok, cfg.SMOKE_RECORD_KIND)


def test_paired_bootstrap_action_streams_are_identical_across_conditions(bank):
    """Two conditions sharing a world seed walk bit-identical physical bootstrap bouts."""
    entry = RL.layouts_in_role(bank, cfg.ROLE_TRAINING)[0]
    env = EP.build_environment(entry.world, entry.layout_id, world_seed=0)
    a = [EP.run_patrol_episode(env, role=cfg.ROLE_TRAINING, episode=e, keep_sidecar=True,
                               record_kind="test") for e in range(3)]
    b = [EP.run_patrol_episode(env, role=cfg.ROLE_TRAINING, episode=e, keep_sidecar=True,
                               record_kind="test") for e in range(3)]
    report = BS.assert_paired_action_streams(a, b)
    assert report["identical_action_streams"] and report["identical_outcomes"]


def test_bootstrap_is_separate_from_the_256_learned_episodes():
    assert cfg.LEARNED_EPISODES_PER_JOB == 256
    manifest = BS.build_bootstrap_manifest()["content"]
    assert manifest["consumes_learned_episodes"] is False
    counts = WL.workload()["content"]["episodes_per_job"]
    assert counts["learned"] == 256
    assert counts["bootstrap_consumes_learned_episodes"] is False
    assert counts["total_max"] == 128 + 256 + 128


# ---------------------------------------------------------------------------
# Checkpoints.
# ---------------------------------------------------------------------------

def test_the_checkpoint_schedule_is_exactly_64_128_192_256():
    assert cfg.CHECKPOINT_LEARNED_EPISODES == (64, 128, 192, 256)
    for good in cfg.CHECKPOINT_LEARNED_EPISODES:
        assert CK.is_checkpoint_episode(good)
    for bad in (1, 32, 63, 100, 255, 257, 512):
        assert not CK.is_checkpoint_episode(bad)


def test_checkpoints_are_passive_by_construction():
    report = CK.assert_passive()
    assert report["passive"] and not report["referenced"]
    for banned in ("load_state_dict", "accept", "reject", "restore", "Consolidator"):
        assert banned in report["forbidden_identifiers"]


def test_a_checkpoint_records_and_never_selects():
    agent = AG.build_agent(cfg.CONDITION_TWO_EYE, 0)
    log = CK.CheckpointLog()
    before = agent.state_hashes()
    entry = log.record(agent, learned_episodes=64, world_seed=0, model_seed=0)
    assert agent.state_hashes() == before, "recording a checkpoint changed a weight"
    record = entry.as_record()
    assert record["passive"]
    assert record["accepted_or_rejected_weights"] is False
    assert record["restored_weights"] is False
    assert record["auxiliary_episodes_generated"] == 0


def test_the_checkpoint_log_is_append_only():
    agent = AG.build_agent(cfg.CONDITION_TWO_EYE, 0)
    log = CK.CheckpointLog()
    log.record(agent, learned_episodes=64, world_seed=0, model_seed=0)
    log.record(agent, learned_episodes=128, world_seed=0, model_seed=0)
    with pytest.raises(CK.CheckpointError):
        log.record(agent, learned_episodes=64, world_seed=0, model_seed=0)
    with pytest.raises(CK.CheckpointError):
        log.record(agent, learned_episodes=100, world_seed=0, model_seed=0)
    assert log.episodes == [64, 128]
    assert log.as_record()["append_only"]


def test_a_historical_checkpoint_is_refused_under_the_revised_identity():
    report = CK.assert_historical_identity_refused()
    assert report["refused"]
    assert p3f.PROTOCOL_VERSION in report["reason"]


def test_a_revised_checkpoint_is_refused_under_a_superseded_identity():
    agent = AG.build_agent(cfg.CONDITION_TWO_EYE, 0)
    identity = CK.make_identity(agent, world_seed=0, model_seed=0,
                                learned_episodes=64).as_record()
    CK.assert_usable(identity, condition=cfg.CONDITION_TWO_EYE)
    for field, bad in (("protocol_version", p3f.PROTOCOL_VERSION),
                       ("data_namespace", p3f.DATA_NAMESPACE),
                       ("credit_rule", p3f.CREDIT_ASSIGNMENT_RULE)):
        stale = dict(identity)
        stale[field] = bad
        with pytest.raises(CK.CheckpointError):
            CK.assert_usable(stale, condition=cfg.CONDITION_TWO_EYE)


def test_a_checkpoint_cannot_be_moved_between_conditions():
    agent = AG.build_agent(cfg.CONDITION_TWO_EYE, 0)
    identity = CK.make_identity(agent, world_seed=0, model_seed=0,
                                learned_episodes=64).as_record()
    with pytest.raises(CK.CheckpointError):
        CK.assert_usable(identity, condition=cfg.CONDITION_STATELESS_TWO_EYE)


def test_a_checkpoint_without_an_identity_is_refused_rather_than_assumed():
    with pytest.raises(CK.CheckpointError):
        CK.assert_usable({"condition": cfg.CONDITION_TWO_EYE})


def test_a_retired_condition_cannot_mint_a_checkpoint():
    class _Stub:
        condition = "hunger_two_eye_non_integrated"
        belief_dim = 256

        def state_hashes(self):
            return {}

    with pytest.raises(CK.CheckpointError):
        CK.make_identity(_Stub(), world_seed=0, model_seed=0, learned_episodes=64)


# ---------------------------------------------------------------------------
# Consolidation is gone.
# ---------------------------------------------------------------------------

def test_the_revised_runner_never_reaches_the_consolidation_mechanism():
    """No import of, and no call into, the retired mechanism.

    Checked against the parsed import graph rather than the raw text, so the module may name
    the retired mechanism in a docstring in order to explain that it does not use it.
    """
    import ast

    report = RUN.assert_no_consolidation_path()
    assert not report["consolidation_reachable"]

    imported: set = set()
    for module in (RUN, AG, EP, CK, BS):
        tree = ast.parse(open(module.__file__, encoding="utf-8").read())
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(a.name for a in node.names)
            elif isinstance(node, ast.ImportFrom):
                imported.add(node.module or "")
                imported.update(f"{node.module}.{a.name}" for a in node.names)
    assert not any("consolidation" in name for name in imported), sorted(imported)


def test_the_workload_contains_zero_consolidation_episodes():
    report = WL.assert_no_consolidation()
    assert report["consolidation_episodes_per_job"] == 0
    assert report["consolidation_episodes_total"] == 0
    content = WL.workload()["content"]
    assert content["consolidation"]["enabled"] is False
    assert content["consolidation"]["decisions_per_job"] == 0
    # The historical share is retained for contrast, not as a live budget.
    assert content["consolidation"]["historical_for_contrast"]["audit_share"] \
        == pytest.approx(4096 / 4480)


def test_the_historical_consolidation_code_still_exists_and_is_untouched():
    """Retired from the formal path, not deleted from the record."""
    from seed_world import phase3f_consolidation as CS

    assert hasattr(CS, "Consolidator") and hasattr(CS, "decide")


# ---------------------------------------------------------------------------
# The formal firewall.
# ---------------------------------------------------------------------------

def test_no_token_can_open_the_formal_gate():
    for token in (None, "", "I-HAVE-SEPARATE-AUTHORIZATION-FOR-A-PHASE-3F-FORMAL-RUN",
                  p3f.FORMAL_CONFIRMATION_TOKEN, "anything"):
        with pytest.raises(RUN.FormalAuthorizationBlocked):
            RUN.authorize_formal(token=token)


def test_no_formal_token_is_minted_for_the_revised_design():
    assert cfg.FORMAL_CONFIRMATION_TOKEN is None
    report = RUN.formal_gate_report()
    assert report["token_minted"] is False
    assert all(v == "refused" for v in report["tokens_probed"].values())


def test_the_gate_names_the_unresolved_decisions():
    report = RUN.formal_gate_report()
    assert report["formal_campaign_authorizable"] is False
    assert set(report["blocking_open_decisions"]) == {"O7", "O8"}
    assert "threshold" in report["detail"]["O7"] or "thresholds" in report["detail"]["O7"]


def test_the_historical_identities_are_recorded_as_unauthorized():
    report = RUN.formal_gate_report()["historical_identities_unauthorized"]
    assert report["protocol_sha256"] == cfg.HISTORICAL_PROTOCOL_SHA256
    assert report["campaign_sha256"] == cfg.HISTORICAL_CAMPAIGN_SHA256
    assert "unauthorized" in report["status"]


def test_the_campaign_draft_authorizes_nothing():
    content = RUN.campaign_draft()["content"]
    assert content["draft"] is True and content["authorized"] is False
    assert set(content["blocked_by"]) == {"O7", "O8"}
    assert content["n_jobs"] == len(cfg.CONDITIONS) * cfg.N_SEEDS == 16
    assert content["consolidation_episodes"] == 0


def test_the_workload_cannot_authorize_a_campaign():
    content = WL.workload()["content"]
    assert content["authorizes_formal_campaign"] is False
    assert content["full_proposed_campaign"]["authorized"] is False
    assert set(content["full_proposed_campaign"]["blocked_by"]) == {"O7", "O8"}


def test_no_scientific_value_is_a_cli_flag():
    import sys
    sys.path.insert(0, os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
    import run_phase_3f_energy as CLI

    flags = CLI.option_strings()
    for banned in ("--condition", "--seed", "--episodes", "--horizon", "--radius",
                   "--epsilon", "--lr", "--gamma", "--token", "--bootstrap-min",
                   "--bootstrap-cap", "--force"):
        assert banned not in flags, f"{banned} would make a scientific value a CLI knob"
    assert flags == {"-h", "--help", "--encoder", "--out-dir"}


def test_the_evaluation_uses_no_external_exploration():
    assert cfg.EVALUATION_EPSILON == 0.0
    assert cfg.EXPLORATION_EPSILON == 0.20


def test_the_probe_identity_is_separate_from_the_formal_configuration():
    assert cfg.PROBE_PROTOCOL_VERSION != cfg.PROTOCOL_VERSION
    assert cfg.PROBE_MIN_NATURAL_FED == 4 < cfg.BOOTSTRAP_MIN_NATURAL_FED == 16
    assert cfg.PROBE_BOOTSTRAP_CAP_EPISODES == 32 < cfg.BOOTSTRAP_HARD_CAP_EPISODES == 128
    assert cfg.PROBE_LEARNED_EPISODES == 32 < cfg.LEARNED_EPISODES_PER_JOB == 256
    assert cfg.PROBE_EVALUATION_EPISODES == 16 < cfg.EVALUATION_EPISODES_PER_JOB == 128
