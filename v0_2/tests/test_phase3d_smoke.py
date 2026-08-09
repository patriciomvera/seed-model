"""Split separation, the discovery guard, and the end-to-end calibration-only smoke.

Covers the required tests on split separation, confirmatory-set blocking, calibration-only
enforcement for the engineering smoke, idempotent resumption, durable attempt history without
duplication, and complete artifact hash registration — plus an end-to-end run that
demonstrates the four factorial cells and the three derived contrasts on engineering data and
puts the resulting campaign through packaging, reconstruction and the one-command validator.
"""

from __future__ import annotations

import csv
import json
import os

import pytest

from tests.fake_encoder import FakeEncoder      # shared deterministic fake, never a result
from seed_world import phase3d_artifacts as ART
from seed_world import phase3d_checkpoints as CK
from seed_world import phase3d_config as cfg
from seed_world import phase3d_layouts as PL
from seed_world import phase3d_run as R
from seed_world import phase3d_seeds as S

SMOKE_SHAPE = dict(n_layouts=1, streams_per_layout=1, transitions_per_stream=6,
                   reset_interval=3, n_checkpoint_blocks=1)


@pytest.fixture(scope="module")
def bank():
    return PL.build_bank()


@pytest.fixture(scope="module")
def smoke(tmp_path_factory):
    """One completed engineering smoke, reused across the assertions below."""
    root = str(tmp_path_factory.mktemp("campaign"))
    result = R.run_smoke(root, R.smoke_config(**SMOKE_SHAPE), FakeEncoder(),
                         session_id="session-test0001")
    return {"root": root, "result": result}


# ---------------------------------------------------------------------------
# Split separation.
# ---------------------------------------------------------------------------

def test_the_four_splits_partition_the_bank_with_no_overlap(bank):
    """Protects split separation: every layout has exactly one role, and none is shared."""
    ids = {s: set(PL.split_layout_ids(bank, s)) for s in cfg.SPLITS}
    all_ids = [lid for group in ids.values() for lid in group]
    assert len(all_ids) == len(set(all_ids)) == cfg.CANDIDATE_N_LAYOUTS
    for a in cfg.SPLITS:
        for b in cfg.SPLITS:
            if a != b:
                assert not (ids[a] & ids[b]), f"{a} and {b} share layouts"
    assert {s: len(v) for s, v in ids.items()} == cfg.CANDIDATE_SPLIT_SIZES


def test_the_split_assignment_depends_only_on_a_fixed_seed(bank):
    """Protects against a split that could drift with a percept, latent, or residual."""
    again = PL.assign_splits()
    assert {s.layout_id: s.split for s in bank} == again
    content = PL.build_split_manifest(bank)["content"]
    assert content["split_seed"] == cfg.LAYOUT_SPLIT_SEED
    assert content["split_unit"] == "layout"
    assert "no percept, latent, residual, or model input" in content["split_method"]


def test_the_phase_3d_bank_is_disjoint_from_stage_a_and_from_the_online_bridge(bank):
    """Protects against silently regenerating an earlier bank — including its sealed layouts."""
    report = PL.assert_disjoint_from_prior_banks(bank)
    assert report["disjoint"] is True
    assert report["overlap"] == {"stage_a": [], "online_bridge": []}
    assert report["n_online_bridge"] == 48 and report["n_stage_a"] == 12


# ---------------------------------------------------------------------------
# Confirmatory blocking.
# ---------------------------------------------------------------------------

def test_a_confirmatory_layout_cannot_be_opened(bank):
    """Protects the firewall: the ordinary accessor refuses a sealed layout outright."""
    sealed = PL.split_layout_ids(bank, cfg.SPLIT_CONFIRMATORY)
    assert sealed
    with pytest.raises(PL.SealedLayoutError):
        PL.open_layout(bank, sealed[0])


def test_requesting_the_confirmatory_split_is_refused_before_anything_is_generated():
    """Protects against a confirmatory resource being requested at all."""
    with pytest.raises(PL.SealedLayoutError):
        PL.assert_split_requested_is_openable(cfg.SPLIT_CONFIRMATORY)
    with pytest.raises(PL.SplitError):
        PL.assert_split_requested_is_openable("not_a_split")


def test_no_seed_is_ever_derived_for_the_confirmatory_split():
    """Protects the firewall in the seed layer, where a leak would be invisible."""
    with pytest.raises(S.SeedDomainError):
        S.resolve_mapping(split=cfg.SPLIT_CONFIRMATORY, layout_ids=["x"],
                          streams_per_layout=1)


def test_the_split_manifest_withholds_confirmatory_geometry(bank):
    """Protects sealing at the artifact level: hashes only, never object inventories."""
    content = PL.build_split_manifest(bank)["content"]
    for entry in content["sealed_layouts"]:
        assert entry["geometry_withheld"] is True
        assert "canonical_geometry" not in entry
        assert "registered_spawn" not in entry
        assert entry["geometry_sha256"]
    assert content["confirmatory_sealing"]["seeds_derived"] == 0
    assert len(content["sealed_layouts"]) == cfg.CANDIDATE_SPLIT_SIZES[cfg.SPLIT_CONFIRMATORY]


# ---------------------------------------------------------------------------
# Calibration-only enforcement for the smoke.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("split", [cfg.SPLIT_DISCOVERY, cfg.SPLIT_VALIDATION,
                                   cfg.SPLIT_CONFIRMATORY])
def test_the_smoke_refuses_every_split_except_calibration(split):
    """Protects the rule that an engineering smoke may only touch calibration layouts."""
    with pytest.raises((R.SmokeError, PL.SealedLayoutError, PL.SplitError)):
        R.smoke_config(split=split)


def test_a_smoke_run_with_a_non_calibration_split_is_refused(tmp_path):
    """Protects the runner too, not merely the configuration factory."""
    config = R.RunConfig(mode=cfg.MODE_SMOKE, split=cfg.SPLIT_DISCOVERY, **SMOKE_SHAPE)
    with pytest.raises((PL.SplitError, PL.SealedLayoutError)):
        R.run_smoke(str(tmp_path), config, FakeEncoder())


def test_the_smoke_used_only_calibration_layouts(smoke, bank):
    """Protects the executed run, not only its configuration."""
    calibration = set(PL.split_layout_ids(bank, cfg.SPLIT_CALIBRATION))
    used = {c.layout_id for c in smoke["result"]["cells"]}
    assert used and used <= calibration
    assert all(c.split == cfg.SPLIT_CALIBRATION for c in smoke["result"]["cells"])


def test_every_smoke_artifact_is_marked_non_scientific(smoke):
    """Protects against a smoke number being mistaken for a result."""
    root = smoke["root"]
    for name in (ART.CAMPAIGN_MANIFEST_NAME, ART.CAMPAIGN_STATUS_NAME):
        with open(os.path.join(root, name), encoding="utf-8") as fh:
            assert json.load(fh)["kind"] == cfg.SMOKE_RECORD_KIND
    with open(os.path.join(root, ART.SUMMARIES_DIR, ART.INTEGRITY_REPORT_NAME),
              encoding="utf-8") as fh:
        report = json.load(fh)
    assert report["kind"] == cfg.SMOKE_RECORD_KIND
    assert report["marker"] == cfg.SMOKE_MARKER
    assert report["confirmatory_split_opened"] is False
    assert report["f_dynamic_trained"] is False


# ---------------------------------------------------------------------------
# The end-to-end demonstration.
# ---------------------------------------------------------------------------

def test_the_four_cells_and_three_contrasts_are_demonstrated_end_to_end(smoke):
    """Protects the whole instrument on engineering data: four raw cells, three contrasts."""
    cells = smoke["result"]["cells"]
    assert cells
    for c in cells:
        assert set(c.cell_means) == set(cfg.CELLS)
    units = smoke["result"]["metrics"]["units"]
    assert units
    for u in units:
        assert set(u["contrasts"]) == set(cfg.CONTRASTS)


def test_multi_checkpoint_support_is_exercised(tmp_path):
    """Protects the manifest-ordered design against regressing to one checkpoint."""
    result = R.run_smoke(str(tmp_path), R.smoke_config(**{**SMOKE_SHAPE,
                                                         "n_checkpoint_blocks": 2}),
                         FakeEncoder(), session_id="session-multi001")
    blocks = {c.checkpoint_identity["block_id"] for c in result["cells"]}
    assert blocks == {"block-00", "block-01"}
    assert set(result["metrics"]["checkpoint_by_condition"]) == blocks


def test_raw_cells_are_persisted_before_any_derived_contrast(smoke):
    """Protects the ordering rule at the artifact level."""
    session = smoke["result"]["session_id"]
    base = os.path.join(smoke["root"], ART.ENGINEERING_DIR, ART.SMOKE_SUBDIR, session)
    with open(os.path.join(base, "factorial_cells.json"), encoding="utf-8") as fh:
        raw = json.load(fh)
    assert raw["units"]
    for unit in raw["units"]:
        assert set(unit["cells"]) == set(cfg.CELLS)
        assert "contrasts" not in unit
    assert os.path.isfile(os.path.join(base, "factorial_metrics.json"))


def test_every_summary_csv_carries_the_checkpoint_identity(smoke):
    """Protects the rule that checkpoint identity survives into every CSV row."""
    summaries = os.path.join(smoke["root"], ART.SUMMARIES_DIR)
    for name in (ART.FACTORIAL_CELLS_CSV, ART.FACTORIAL_COMPARISON_CSV,
                 ART.METRICS_LONG_CSV, ART.CHECKPOINT_BY_CONDITION_CSV):
        with open(os.path.join(summaries, name), encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        assert rows, name
        for row in rows:
            assert row["block_id"]
            assert row["formal_replicate"] != ""
            assert row["selected_update"] != ""
            assert row["right_censored"] in ("True", "False")


def test_the_summaries_are_readable_without_opening_a_checkpoint_or_an_npz(smoke):
    """Protects the inspection requirement: consolidated CSVs plus one JSON report."""
    summaries = os.path.join(smoke["root"], ART.SUMMARIES_DIR)
    present = set(os.listdir(summaries))
    assert set(ART.SUMMARY_CSV_NAMES) <= present
    assert ART.INTEGRITY_REPORT_NAME in present


def test_the_branch_parity_and_freezing_proofs_are_written(smoke):
    """Protects the evidence trail for the two claims the design rests on."""
    session = smoke["result"]["session_id"]
    base = os.path.join(smoke["root"], ART.ENGINEERING_DIR, ART.SMOKE_SUBDIR, session)
    with open(os.path.join(base, "branch_parity.json"), encoding="utf-8") as fh:
        parity = json.load(fh)
    assert parity["streams"]
    assert all(s["identical_agent_trajectory_bitwise"] for s in parity["streams"])
    with open(os.path.join(base, "frozen_predictor_check.json"), encoding="utf-8") as fh:
        assert json.load(fh)["unchanged"] is True


def test_the_sidecar_holds_no_predictor_visible_field(smoke):
    """Protects data separation in the artifact that is most likely to blur it."""
    session = smoke["result"]["session_id"]
    base = os.path.join(smoke["root"], ART.ENGINEERING_DIR, ART.SMOKE_SUBDIR, session)
    with open(os.path.join(base, "sidecar_rows.json"), encoding="utf-8") as fh:
        rows = json.load(fh)["rows"]
    assert rows
    assert set(rows[0]).isdisjoint(cfg.PREDICTOR_VISIBLE_FIELDS)


# ---------------------------------------------------------------------------
# Artifacts, resumption, and validation.
# ---------------------------------------------------------------------------

def test_every_artifact_is_hash_registered_and_the_campaign_validates(smoke):
    """Protects complete artifact hash registration on a real run's output."""
    report = ART.validate_campaign(smoke["root"], strict=False)
    assert report["ok"] is True, report["errors"]
    assert report["n_entries"] > 0
    for entry in smoke["result"]["index"]["entries"]:
        assert entry["sha256"] and entry["bytes"] >= 0 and entry["package"]


def test_a_reconstructed_campaign_passes_the_one_command_validator(tmp_path):
    """Protects the export/reconstruct/validate loop on a real run's output."""
    root = str(tmp_path / "campaign")
    R.run_smoke(root, R.smoke_config(**SMOKE_SHAPE), FakeEncoder(),
                session_id="session-export01")
    ART.build_packages(root)
    dest = str(tmp_path / "rebuilt")
    report = ART.validate_reconstructed(os.path.join(root, ART.EXPORT_DIR), dest,
                                        strict=False)
    assert report["ok"] is True, report["errors"]


def test_resumption_is_idempotent_and_attempt_history_is_preserved(tmp_path):
    """Protects the durable-state rule: one valid result per session, every attempt kept."""
    root = str(tmp_path)
    for _ in range(3):
        R.run_smoke(root, R.smoke_config(**SMOKE_SHAPE), FakeEncoder(),
                    session_id="session-repeat01")
    status = R.read_campaign_status(root)
    assert len(status["sessions"]) == 1, "a repeated session must not duplicate its result"
    assert status["sessions"][0]["session_id"] == "session-repeat01"
    assert status["n_attempts"] == 3, "every attempt must survive"
    assert [a["attempt"] for a in status["attempts"]] == [1, 2, 3]
    assert [a["replaced_existing_session"] for a in status["attempts"]] == [False, True, True]


def test_two_smoke_sessions_are_kept_apart_by_explicit_identity(tmp_path):
    """Protects against mixing smoke sessions without explicit session identities."""
    root = str(tmp_path)
    R.run_smoke(root, R.smoke_config(**SMOKE_SHAPE), FakeEncoder(), session_id="session-aaa")
    R.run_smoke(root, R.smoke_config(**SMOKE_SHAPE), FakeEncoder(), session_id="session-bbb")
    status = R.read_campaign_status(root)
    assert {s["session_id"] for s in status["sessions"]} == {"session-aaa", "session-bbb"}
    base = os.path.join(root, ART.ENGINEERING_DIR, ART.SMOKE_SUBDIR)
    assert {"session-aaa", "session-bbb"} <= set(os.listdir(base))
    index = ART.build_campaign_index(root)
    paths = {e["relative_path"] for e in index["entries"]}
    assert any("session-aaa" in p for p in paths)
    assert any("session-bbb" in p for p in paths)


def test_no_artifact_contains_a_private_absolute_path_or_a_credential(smoke):
    """Protects against leaking machine paths or secrets into a shareable bundle."""
    index = ART.build_campaign_index(smoke["root"])
    assert ART.assert_no_secrets(smoke["root"], index)


# ---------------------------------------------------------------------------
# The discovery guard.
# ---------------------------------------------------------------------------

def _approved_all():
    return {k: {"status": cfg.APPROVAL_APPROVED, "approved_by": "Pato",
                "approved_on": "2026-08-09", "value": cfg.candidate(k)}
            for k in cfg.DECISION_KEYS}


def _complete_hashes():
    return {k: "0" * 64 for k in ("world_dynamics", "reset_policy", "layout_split",
                                  "f_self_checkpoints", "morphology",
                                  "perception_pipeline")}


def test_discovery_is_refused_in_this_repository_state():
    """Protects the central limit of this task: infrastructure is not authorization."""
    with pytest.raises(R.DiscoveryRefused) as exc:
        R.guard_discovery(R.RunConfig(mode=cfg.MODE_DISCOVERY, split=cfg.SPLIT_DISCOVERY),
                          confirm=None, checkpoint_entries=CK.expected_formal_entries())
    message = str(exc.value)
    assert "DRAFT_NOT_FROZEN" in message
    assert "confirmation token" in message
    assert "approval field(s) remain unresolved" in message
    assert "required manifest hash(es) absent" in message
    assert "checkpoint provenance incomplete" in message


def test_the_guard_still_refuses_when_only_the_approvals_are_supplied(tmp_path):
    """Protects against one condition being read as sufficient."""
    with pytest.raises(R.DiscoveryRefused) as exc:
        R.guard_discovery(R.RunConfig(mode=cfg.MODE_DISCOVERY, split=cfg.SPLIT_DISCOVERY),
                          confirm=cfg.DISCOVERY_CONFIRMATION_TOKEN,
                          approvals=_approved_all(), manifest_hashes=_complete_hashes(),
                          checkpoint_entries=CK.expected_formal_entries())
    assert "checkpoint provenance incomplete" in str(exc.value)


def test_requesting_a_confirmatory_resource_is_its_own_refusal():
    """Protects the sealed split at the guard, by name, before any generation."""
    with pytest.raises(R.DiscoveryRefused, match="confirmatory resource"):
        R.guard_discovery(R.RunConfig(mode=cfg.MODE_DISCOVERY,
                                      split=cfg.SPLIT_CONFIRMATORY),
                          confirm=cfg.DISCOVERY_CONFIRMATION_TOKEN,
                          approvals=_approved_all(), manifest_hashes=_complete_hashes())


def test_an_ambiguous_split_is_refused():
    """Protects against a run starting on an unrecognized split name."""
    with pytest.raises(R.DiscoveryRefused, match="ambiguous split"):
        R.guard_discovery(R.RunConfig(mode=cfg.MODE_DISCOVERY, split="maybe_discovery"),
                          confirm=cfg.DISCOVERY_CONFIRMATION_TOKEN,
                          approvals=_approved_all(), manifest_hashes=_complete_hashes())


def test_an_output_identity_conflict_is_refused(smoke):
    """Protects an existing valid attempt from being overwritten by a new run."""
    with pytest.raises(R.DiscoveryRefused, match="conflicts with an existing valid attempt"):
        R.guard_discovery(R.RunConfig(mode=cfg.MODE_DISCOVERY, split=cfg.SPLIT_DISCOVERY),
                          confirm=cfg.DISCOVERY_CONFIRMATION_TOKEN,
                          approvals=_approved_all(), manifest_hashes=_complete_hashes(),
                          out_dir=smoke["root"])


def test_the_guard_passes_through_for_non_discovery_modes():
    """Protects the smoke path from being blocked by the discovery guard."""
    assert R.guard_discovery(R.RunConfig(mode=cfg.MODE_SMOKE), confirm=None)["discovery"] \
        is False
