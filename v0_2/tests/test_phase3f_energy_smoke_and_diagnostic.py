"""Phase 3-F revised path: the smoke shape, the hunger diagnostic and the manifests.

These run the real orchestration with the deterministic **fixture** encoder, so nothing here
is a scientific result — the point is that the plumbing executes end to end and that every
record says what it is.
"""

from __future__ import annotations

import json
import os

import numpy as np
import pytest
import torch

from seed_world import phase3f_artifacts as ART
from seed_world import phase3f_energy_agent as AG
from seed_world import phase3f_energy_body as BD
from seed_world import phase3f_energy_config as cfg
from seed_world import phase3f_energy_diagnostic as DG
from seed_world import phase3f_energy_episodes as EP
from seed_world import phase3f_energy_run as RUN
from seed_world import phase3f_roles as RL

from tests.fake_encoder import FakeEncoder


@pytest.fixture(scope="module")
def bank():
    return RL.build_bank()


@pytest.fixture(scope="module")
def smoke_record(bank, tmp_path_factory):
    out = tmp_path_factory.mktemp("energy_smoke")
    return RUN.run_smoke(encoder=FakeEncoder(), out_dir=str(out), bank=bank), out


# ---------------------------------------------------------------------------
# The smoke.
# ---------------------------------------------------------------------------

def test_the_smoke_runs_every_condition_with_both_forced_outcomes(smoke_record):
    record, _ = smoke_record
    content = record["content"]
    assert set(content["conditions"]) == set(cfg.CONDITIONS)
    for condition, entry in content["conditions"].items():
        outcomes = [e["outcome"] for e in entry["episodes"]]
        assert outcomes == [cfg.OUTCOME_FED, cfg.OUTCOME_STARVED], condition


def test_forced_fixtures_are_visibly_marked(smoke_record):
    record, _ = smoke_record
    content = record["content"]
    assert content["forced_outcome_marker"] == cfg.FORCED_OUTCOME_MARKER
    assert content["forced_outcome_marker"] == "ENGINEERING_ONLY_FORCED_OUTCOME"
    for entry in content["conditions"].values():
        for episode in entry["episodes"]:
            assert episode["forced_fixture"]["marker"] == cfg.FORCED_OUTCOME_MARKER
            assert episode["forced_fixture"]["non_scientific"] is True
            assert episode["forced_outcome_fixture"]["non_scientific"] is True


def test_the_smoke_record_denies_being_evidence(smoke_record):
    record, _ = smoke_record
    content = record["content"]
    assert content["record_kind"] == cfg.SMOKE_RECORD_KIND
    assert content["scientific"] is False
    assert content["claimable_as_learned_foraging"] is False
    assert "NEVER EVIDENCE" in content["marker"]


def test_the_smoke_exercises_both_backward_pass_targets(smoke_record):
    record, _ = smoke_record
    for condition, entry in record["content"]["conditions"].items():
        if not entry["learned"]:
            continue
        targets = [e["backward_pass"]["terminal_target"] for e in entry["episodes"]]
        assert targets == [cfg.R_FOOD, cfg.R_STARVED], condition
        assert entry["credit_summary"]["n_fed_passes"] == 1
        assert entry["credit_summary"]["n_starved_passes"] == 1


def test_the_smoke_changes_weights_causally(smoke_record):
    record, _ = smoke_record
    for condition, entry in record["content"]["conditions"].items():
        if entry["learned"]:
            assert entry["weights_changed"] is True, condition
            assert entry["state_hashes"]["start"] != entry["state_hashes"]["end"]


def test_the_smoke_serializes_and_reloads_a_passive_checkpoint(smoke_record):
    record, _ = smoke_record
    for condition, entry in record["content"]["conditions"].items():
        if not entry["learned"]:
            continue
        assert entry["checkpoint"]["passive"] is True
        assert entry["checkpoint"]["recorded_at"] == [64]
        assert entry["checkpoint"]["consolidation_decisions"] == 0
        reload = entry["checkpoint_reload"]
        assert reload["reload_reproduces_hashes"] is True
        assert reload["live_agent_modified"] is False


def test_the_smoke_records_the_causal_ordering(smoke_record):
    record, _ = smoke_record
    for entry in record["content"]["conditions"].values():
        if not entry["learned"]:
            continue
        for episode in entry["episodes"]:
            proof = episode["ordering_proof"]
            assert proof["updates_at_prediction_is_0_to_n_minus_1"]
            assert proof["value_updated_only_after_terminal_event"]


def test_the_smoke_applies_energy_scaled_actions(smoke_record):
    record, _ = smoke_record
    for entry in record["content"]["conditions"].values():
        if not entry["learned"]:
            continue
        for episode in entry["episodes"]:
            actions = [d["action"] for d in episode["decisions_sample"]]
            assert actions, "a decision sample must be recorded"
            for action in actions:
                assert action["effective_forward"] <= action["nominal_forward"]
                assert action["effective_turn"] == action["nominal_turn"]
                assert 0.0 <= action["translation_scale"] <= 1.0


def test_the_smoke_reports_the_shut_formal_gate(smoke_record):
    record, _ = smoke_record
    gate = record["content"]["formal_gate"]
    assert gate["formal_campaign_authorizable"] is False
    assert set(gate["blocking_open_decisions"]) == {"O7", "O8"}
    assert record["content"]["consolidation_calls"] == 0


def test_the_smoke_writes_a_hash_valid_record(smoke_record):
    record, out = smoke_record
    path = os.path.join(str(out), RUN.RESULT_FILE)
    assert os.path.isfile(path)
    reread = ART.read(path)
    assert reread["manifest_sha256"] == record["manifest_sha256"]


def test_a_smoke_record_is_refused_by_a_formal_index(smoke_record):
    record, _ = smoke_record
    with pytest.raises(ART.ArtifactError):
        ART.assert_not_in_formal_index([record])


def test_the_smoke_fixture_horizon_coincides_with_its_own_exhaustion(smoke_record):
    record, _ = smoke_record
    content = record["content"]
    assert content["fixture_horizon"] == BD.transitions_to_exhaustion(
        content["fixture_energy"])
    assert content["fixture_horizon"] == cfg.SMOKE_HORIZON == 12


# ---------------------------------------------------------------------------
# The hunger diagnostic.
# ---------------------------------------------------------------------------

def _samples(agent, n=3):
    return [{"belief": torch.randn(1, agent.belief_dim) * 0.1,
             "z_lr": torch.zeros(1, 768)} for _ in range(n)]


def test_the_diagnostic_holds_belief_and_candidates_fixed_and_varies_only_hunger():
    agent = AG.build_agent(cfg.CONDITION_TWO_EYE, 0)
    report = DG.run_hunger_diagnostic(agent, _samples(agent))
    construction = report["construction"]
    assert construction["belief_held_fixed"] and construction["candidate_set_held_fixed"]
    assert construction["intervened_variable"].startswith("hunger")
    assert construction["hunger_low"] == cfg.DIAGNOSTIC_HUNGER_LOW == 0.25
    assert construction["hunger_high"] == cfg.DIAGNOSTIC_HUNGER_HIGH == 0.75
    assert construction["energy_low"] == pytest.approx(0.75)
    assert construction["energy_high"] == pytest.approx(0.25)


def test_both_diagnostic_hunger_values_lie_inside_the_trained_support():
    # A bout traverses h from 0.25 to 1.0, so both probe values are interpolations.
    assert cfg.HUNGER_INITIAL <= cfg.DIAGNOSTIC_HUNGER_LOW <= cfg.ENERGY_MAX
    assert cfg.HUNGER_INITIAL <= cfg.DIAGNOSTIC_HUNGER_HIGH <= cfg.ENERGY_MAX
    agent = AG.build_agent(cfg.CONDITION_TWO_EYE, 0)
    with pytest.raises(DG.DiagnosticError):
        DG.run_hunger_diagnostic(agent, _samples(agent), hunger_low=0.05)


def test_the_diagnostic_reports_the_required_quantities():
    agent = AG.build_agent(cfg.CONDITION_TWO_EYE, 0)
    results = DG.run_hunger_diagnostic(agent, _samples(agent))["results"]
    for key in ("n_selection_changed", "selection_change_rate", "n_ranking_changed",
                "mean_margin_delta_high_minus_low", "n_fallback_would_fire_low_hunger",
                "n_fallback_would_fire_high_hunger"):
        assert key in results


def test_the_diagnostic_defines_no_threshold_and_returns_no_verdict():
    agent = AG.build_agent(cfg.CONDITION_TWO_EYE, 0)
    report = DG.run_hunger_diagnostic(agent, _samples(agent))
    assert report["marker"] == cfg.DIAGNOSTIC_MARKER == "EXPLORATORY_DIAGNOSTIC_ONLY"
    assert report["acceptance_threshold_defined"] is False
    assert report["verdict"] is None
    assert "decides nothing" in report["interpretation_limit"]


def test_the_diagnostic_never_labels_candidates_by_food_coordinates():
    agent = AG.build_agent(cfg.CONDITION_TWO_EYE, 0)
    bad = _samples(agent)
    bad[0]["agent_food_bearing"] = 1.23
    with pytest.raises(DG.DiagnosticError):
        DG.run_hunger_diagnostic(agent, bad)
    construction = DG.run_hunger_diagnostic(agent, _samples(agent))["construction"]
    assert construction["candidates_labelled_by_food_coordinates"] is False


def test_the_diagnostic_manifest_names_the_open_decision():
    content = DG.build_diagnostic_manifest()["content"]
    assert content["open_decision"] == "O8"
    assert content["acceptance_threshold_defined"] is False
    assert content["blocks_formal_authorization"] is True


# ---------------------------------------------------------------------------
# Manifests and verify.
# ---------------------------------------------------------------------------

def test_every_durable_manifest_writes_and_revalidates(tmp_path):
    written = RUN.write_manifests(str(tmp_path))
    assert set(written) == {RUN.SETTINGS_FILE, RUN.ENERGY_MANIFEST_FILE,
                            RUN.CREDIT_MANIFEST_FILE, RUN.CHECKPOINT_MANIFEST_FILE,
                            RUN.BOOTSTRAP_MANIFEST_FILE, RUN.DIAGNOSTIC_MANIFEST_FILE,
                            RUN.CAMPAIGN_DRAFT_FILE, RUN.WORKLOAD_FILE}
    report = RUN.status(str(tmp_path))
    for name, entry in report["artifacts"].items():
        assert entry != "missing", name
        assert entry["valid"], name


def test_a_tampered_manifest_fails_revalidation(tmp_path):
    RUN.write_manifests(str(tmp_path))
    path = os.path.join(str(tmp_path), RUN.WORKLOAD_FILE)
    blob = json.load(open(path, encoding="utf-8"))
    blob["content"]["horizon"] = 999
    json.dump(blob, open(path, "w", encoding="utf-8"))
    with pytest.raises(ART.ArtifactError):
        ART.read(path)


def test_verify_reports_the_revised_identity_and_the_frozen_lineage():
    report = RUN.verify()
    assert report["protocol_version"] == cfg.PROTOCOL_VERSION
    assert report["data_namespace"] == cfg.DATA_NAMESPACE
    assert report["perception_lineage_namespace"] == cfg.PERCEPTION_LINEAGE_NAMESPACE
    assert report["credit_rule"] == "full_episode_monte_carlo"
    assert report["blocked_modes"] == [cfg.MODE_FORMAL_JOB, cfg.MODE_CAMPAIGN]
    assert report["formal_gate"]["formal_campaign_authorizable"] is False
    assert report["consolidation_episodes"]["consolidation_episodes_per_job"] == 0
    assert report["monotonicity_guard"]["strictly_decreasing"]
    assert report["checkpoints_are_passive"]["passive"]
