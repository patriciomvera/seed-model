"""Importing the five formal ``f_self`` checkpoints, and refusing everything else.

Focused on exactly what §8 of the import task requires: importing the five formal
checkpoints, rejecting smoke or mismatched weights, preserving both hash identities, blocking
confirmatory identifiers, and preserving the pairing and predictor-input boundaries.

Most tests build a synthetic attempt directory so they run anywhere. The few that need the
real campaign artifacts skip when those are absent, because the artifacts are git-ignored by
policy and a fresh clone legitimately has none.
"""

from __future__ import annotations

import json
import os
import shutil
import zipfile

import pytest
import torch

from seed_world import phase3d_checkpoints as CK
from seed_world import phase3d_config as cfg
from seed_world import phase3d_import as IMP
from seed_world import phase3d_layouts as PL
from seed_world import stage_b_model as M
from seed_world.encoder_guard import COMMITTED_ENCODER_PARAM_SHA256
from seed_world.manifest import build_morphology_manifest
from seed_world.morphology import PRIMARY_MORPHOLOGY

REAL_ARTIFACTS = os.path.isdir(IMP.LOCAL_ARTIFACT_DIR) and bool(
    IMP.discover_binocular_checkpoints(IMP.LOCAL_ARTIFACT_DIR)
    if os.path.isdir(IMP.LOCAL_ARTIFACT_DIR) else {})
needs_real = pytest.mark.skipif(
    not REAL_ARTIFACTS,
    reason="formal campaign artifacts are git-ignored and absent in this working copy")


def _make_attempt(root, replicate, *, selected_update=None, kind="formal", mode="formal",
                  run_status="complete", arm=cfg.ARM, seed=4242, canonical=None):
    """Build a synthetic attempt directory that mimics the campaign export layout."""
    attempt = os.path.join(root, f"replicate-{replicate}", "v02_binocular",
                           f"attempt-001_2026080{replicate}T000000Z")
    os.makedirs(os.path.join(attempt, "checkpoints"), exist_ok=True)
    path = os.path.join(attempt, "checkpoints", f"v02_binocular_replicate{replicate}.pt")
    signed = CK.write_fixture_checkpoint(path, seed=seed)
    canonical = canonical or signed["checkpoint_sha256"]
    update = (cfg.BRIDGE_SELECTED_UPDATES[cfg.ARM][replicate]
              if selected_update is None else selected_update)

    with open(os.path.join(attempt, "online_selection_records.json"), "w",
              encoding="utf-8") as fh:
        json.dump({"runs": [{"content": {
            "arm": arm, "replicate": replicate, "mode": mode, "kind": kind,
            "run_status": run_status, "selected_step": update,
            "checkpoint_sha256": canonical,
            "selection": {"selection_boundary_censored":
                          update == cfg.BRIDGE_TOTAL_UPDATE_CEILING},
        }}]}, fh)
    with open(os.path.join(attempt, "online_experiment_manifest.json"), "w",
              encoding="utf-8") as fh:
        json.dump({"manifest_sha256": "x" * 64, "content": {
            "morphology_manifest_sha256":
                build_morphology_manifest(PRIMARY_MORPHOLOGY)["manifest_sha256"],
            "encoder": {"param_sha256": COMMITTED_ENCODER_PARAM_SHA256},
        }}, fh)
    return path, signed


# ---------------------------------------------------------------------------
# Rejecting what must never be imported.
# ---------------------------------------------------------------------------

def test_the_engineering_smoke_archive_is_refused_by_name(tmp_path):
    """Protects the science: eight-update smoke weights are never formal checkpoints."""
    fake = tmp_path / "engineering_smoke.zip"
    with zipfile.ZipFile(fake, "w") as z:
        z.writestr("x.json", "{}")
    with pytest.raises(IMP.ImportError_, match="engineering_smoke"):
        IMP.extract_archives({"smoke": str(fake)}, str(tmp_path / "dest"))
    assert "engineering_smoke.zip" in IMP.REJECTED_ARCHIVES
    assert set(IMP.REJECTED_ARCHIVES) >= {
        "engineering_smoke.zip", "replicate-0_1(1).zip", "replicate-2_3(1).zip"}


def test_a_corrupt_archive_is_refused_before_anything_is_extracted(tmp_path):
    """Protects against a truncated transfer failing halfway through a scientific run."""
    good = tmp_path / "ok.zip"
    with zipfile.ZipFile(good, "w") as z:
        z.writestr("a.json", "{}")
    corrupt = tmp_path / "corrupt.zip"
    corrupt.write_bytes(good.read_bytes()[:-8])
    with pytest.raises(IMP.ImportError_):
        IMP.extract_archives({"c": str(corrupt)}, str(tmp_path / "dest"))


def test_a_smoke_selection_record_is_refused_even_with_a_valid_checkpoint_file(tmp_path):
    """Protects the substitution path that a filename check alone would miss."""
    root = str(tmp_path)
    path, signed = _make_attempt(root, 0, kind=cfg.SMOKE_RECORD_KIND, mode="smoke",
                                 selected_update=8)
    with pytest.MonkeyPatch.context() as mp:
        mp.setitem(IMP.FORMAL_CHECKPOINT_SHA256, 0, signed["checkpoint_sha256"])
        with pytest.raises(IMP.ImportError_) as exc:
            IMP.verify_checkpoint(path, 0)
    message = str(exc.value)
    assert "engineering-smoke" in message
    assert "selected_step" in message


def test_a_wrong_selected_update_is_refused(tmp_path):
    """Protects against importing a checkpoint from the wrong point in training."""
    path, signed = _make_attempt(str(tmp_path), 0, selected_update=500)
    with pytest.MonkeyPatch.context() as mp:
        mp.setitem(IMP.FORMAL_CHECKPOINT_SHA256, 0, signed["checkpoint_sha256"])
        with pytest.raises(IMP.ImportError_, match="closing record"):
            IMP.verify_checkpoint(path, 0)


def test_a_mismatched_model_state_hash_is_refused(tmp_path):
    """Protects the identity check: these must be the weights the campaign selected."""
    path, _ = _make_attempt(str(tmp_path), 0)
    with pytest.MonkeyPatch.context() as mp:
        mp.setitem(IMP.FORMAL_CHECKPOINT_SHA256, 0, "0" * 64)
        with pytest.raises(IMP.ImportError_, match="model-state hash"):
            IMP.verify_checkpoint(path, 0)


def test_a_record_that_disagrees_with_the_file_is_refused(tmp_path):
    """Protects against a manifest that has been edited to match the wrong artifact."""
    path, signed = _make_attempt(str(tmp_path), 0, canonical="a" * 64)
    with pytest.MonkeyPatch.context() as mp:
        mp.setitem(IMP.FORMAL_CHECKPOINT_SHA256, 0, signed["checkpoint_sha256"])
        with pytest.raises(IMP.ImportError_, match="the campaign's own record says"):
            IMP.verify_checkpoint(path, 0)


def test_a_wrong_arm_is_refused(tmp_path):
    """Protects against the v0.1-derived arm being imported as f_self."""
    path, signed = _make_attempt(str(tmp_path), 0, arm="v01_derived")
    with pytest.MonkeyPatch.context() as mp:
        mp.setitem(IMP.FORMAL_CHECKPOINT_SHA256, 0, signed["checkpoint_sha256"])
        with pytest.raises(IMP.ImportError_, match="arm"):
            IMP.verify_checkpoint(path, 0)


def test_more_than_one_checkpoint_per_replicate_is_refused_rather_than_chosen(tmp_path):
    """Protects against a glob silently picking between two surviving attempts."""
    root = str(tmp_path)
    _make_attempt(root, 0)
    second = os.path.join(root, "replicate-0", "v02_binocular", "attempt-002_dup",
                          "checkpoints")
    os.makedirs(second, exist_ok=True)
    CK.write_fixture_checkpoint(os.path.join(second, "v02_binocular_replicate0.pt"), seed=9)
    with pytest.raises(IMP.ImportError_, match="refusing to choose"):
        IMP.discover_binocular_checkpoints(root)


def test_a_partial_import_is_refused(tmp_path):
    """Protects the replicate unit: four of five checkpoints is not a smaller experiment."""
    root = str(tmp_path)
    for rep in (0, 1):
        _make_attempt(root, rep)
    with pytest.raises(IMP.ImportError_, match="missing formal checkpoints"):
        IMP.verify_all(root)


# ---------------------------------------------------------------------------
# The pinned identities.
# ---------------------------------------------------------------------------

def test_the_five_expected_identities_are_pinned_and_consistent():
    """Protects the table itself against drift from the closing record."""
    assert sorted(IMP.FORMAL_CHECKPOINT_SHA256) == [0, 1, 2, 3, 4]
    assert all(len(h) == 64 for h in IMP.FORMAL_CHECKPOINT_SHA256.values())
    assert len(set(IMP.FORMAL_CHECKPOINT_SHA256.values())) == 5
    assert len(cfg.BRIDGE_SELECTED_UPDATES[cfg.ARM]) == 5
    assert IMP.BRIDGE_RUNNER_COMMIT.startswith("08f47632")
    assert IMP.BRIDGE_PROTOCOL_SHA256.startswith("44f83b0f")


# ---------------------------------------------------------------------------
# The two hash identities.
# ---------------------------------------------------------------------------

@needs_real
def test_both_hash_identities_are_preserved_and_distinct_for_all_five():
    """Protects the distinction on the real artifacts, where it actually matters."""
    imported = IMP.verify_all()
    assert len(imported) == 5
    for c in imported:
        assert c.checkpoint_sha256 == IMP.FORMAL_CHECKPOINT_SHA256[c.formal_replicate]
        assert c.file_sha256 != c.checkpoint_sha256
        assert len(c.file_sha256) == 64
        assert c.parameter_count == 1_069_952
    assert len({c.file_sha256 for c in imported}) == 5


@needs_real
def test_the_import_manifest_carries_both_hashes_and_complete_provenance():
    """Protects the manifest a later reader must be able to audit from."""
    result = IMP.import_formal_checkpoints()
    entries = result["entries"]
    assert len(entries) == 5
    for e in entries:
        assert not e.missing_provenance()
        assert e.availability == CK.AVAILABILITY_PRESENT
        assert e.file_sha256 and e.checkpoint_sha256
        assert e.file_sha256 != e.checkpoint_sha256
    content = result["manifest"]["content"]
    assert content["import"]["hash_semantics"]["expected_to_be_equal"] == "false"
    assert content["import"]["rejected_archives"]
    assert [e["selected_update"] for e in content["checkpoints"]] == \
        list(cfg.BRIDGE_SELECTED_UPDATES[cfg.ARM])
    assert content["right_censoring"]["n_at_ceiling"] == 3


@needs_real
def test_the_real_checkpoints_load_frozen_in_manifest_order():
    """Protects the end of the chain: verified identity, then a frozen predictor."""
    result = IMP.import_formal_checkpoints()
    predictors = CK.load_manifest_ordered(result["manifest"], IMP.LOCAL_ARTIFACT_DIR)
    assert [p.entry.formal_replicate for p in predictors] == [0, 1, 2, 3, 4]
    for p in predictors:
        p.assert_frozen()
        assert p.module.training is False
        assert all(not q.requires_grad for q in p.module.parameters())
        assert p.identity()["checkpoint_sha256"] == \
            IMP.FORMAL_CHECKPOINT_SHA256[p.entry.formal_replicate]


@needs_real
def test_campaign_identity_anchors_all_verify():
    """Protects the four independent anchors on the real campaign export."""
    report = IMP.verify_campaign_identity()
    assert report["runner_commit_in_history"] is True
    assert report["protocol_sha256_on_disk"] == IMP.BRIDGE_PROTOCOL_SHA256
    assert report["encoder_param_sha256"] == COMMITTED_ENCODER_PARAM_SHA256
    assert report["identity"]["experiment_id"] == cfg.BRIDGE_EXPERIMENT_ID


# ---------------------------------------------------------------------------
# Confirmatory blocking and the predictor-input boundary.
# ---------------------------------------------------------------------------

def test_the_experiment_runner_cannot_open_confirmatory_layouts():
    """Protects the sealed split against the new experiment entry point."""
    from seed_world import phase3d_experiment as EXP
    bank = PL.build_bank()
    with pytest.raises((PL.SealedLayoutError, PL.SplitError)):
        EXP.build_split_data(bank, cfg.SPLIT_CONFIRMATORY, EXP.ExploratoryConfig(),
                             encoder=None, n_layouts=1)


def test_the_exploratory_configuration_is_marked_exploratory_and_unfrozen():
    """Protects against a reversible candidate being read as an approved decision."""
    from seed_world import phase3d_experiment as EXP
    record = EXP.ExploratoryConfig().record()["content"]
    assert record["configuration_status"] == "exploratory_candidate"
    assert record["frozen"] is False and record["approved"] is False
    assert record["world"]["agent_object_physical_collision"] is False
    assert record["world"]["binocular_raycast_participation"] is True
    assert record["world"]["occlusion"] is True
    assert record["resets"]["redesigned_for_this_run"] is False


def test_pairing_and_the_predictor_input_boundary_survive_the_experiment_path(tmp_path):
    """Protects the two invariants the factorial's validity depends on, on the real path."""
    from tests.fake_encoder import FakeEncoder
    from seed_world import phase3d_experiment as EXP
    from seed_world import phase3d_rollout as RO

    bank = PL.build_bank()
    config = EXP.ExploratoryConfig(streams_per_layout=1, transitions_per_stream=6)
    data = EXP.build_split_data(bank, cfg.SPLIT_CALIBRATION, config, FakeEncoder(),
                                n_layouts=1)
    for ps in data.streams:
        assert ps.parity["identical_agent_trajectory_bitwise"] is True
        for a, b in zip(ps.static.transitions, ps.moving.transitions):
            assert a.pose_t == b.pose_t and a.pose_t1 == b.pose_t1
            assert a.pair_id == b.pair_id and a.transition_id != b.transition_id

    for batch in (data.static, data.moving):
        RO.assert_payload_clean(batch)
        assert set(vars(batch)) == set(cfg.PREDICTOR_VISIBLE_FIELDS)
    assert set(data.annotations[0]).isdisjoint(cfg.PREDICTOR_VISIBLE_FIELDS)
    assert {"co_located", "min_agent_object_separation", "visible_change"} <= \
        set(data.annotations[0])


def test_per_branch_visibility_is_coherent_and_stays_in_the_sidecar():
    """Protects the instrumentation that separates a real effect from a selection asymmetry.

    Geometric visibility ("some ray lands on the object") is strictly weaker than perceptual
    change ("the encoded strip differs"), because the strip is rasterised and a small
    displacement can leave every pixel untouched. Both are recorded, neither may reach the
    predictor, and the flags must stay mutually coherent.
    """
    from tests.fake_encoder import FakeEncoder
    from seed_world import phase3d_experiment as EXP

    bank = PL.build_bank()
    config = EXP.ExploratoryConfig(streams_per_layout=1, transitions_per_stream=16)
    data = EXP.build_split_data(bank, cfg.SPLIT_CALIBRATION, config, FakeEncoder(),
                                n_layouts=1)
    fields = {"visible_static", "visible_moving", "visible_both", "visible_static_only",
              "visible_moving_only", "n_rays_on_object_static", "n_rays_on_object_moving"}
    assert fields <= set(data.annotations[0])
    assert fields.isdisjoint(cfg.PREDICTOR_VISIBLE_FIELDS)

    for a in data.annotations:
        assert a["visible_static"] == (a["n_rays_on_object_static"] > 0)
        assert a["visible_moving"] == (a["n_rays_on_object_moving"] > 0)
        assert a["visible_both"] == (a["visible_static"] and a["visible_moving"])
        assert a["visible_static_only"] == (a["visible_static"] and not a["visible_moving"])
        assert a["visible_moving_only"] == (a["visible_moving"] and not a["visible_static"])
        # A perceptual change requires the object to be in view somewhere; the converse does
        # not hold, which is exactly the resolution gap the run had to measure.
        if a["visible_change"]:
            assert a["visible_static"] or a["visible_moving"]
