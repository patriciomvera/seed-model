"""``f_self`` checkpoint verification, manifest-ordered loading, and frozen-predictor proof.

Covers the required tests on encoder hash verification, morphology hash verification,
checkpoint hash verification, manifest-ordered loading of multiple checkpoints, preservation
of the formal replicate and checkpoint identity, real freezing of every parameter,
evaluation-mode enforcement, and the absence of any predictor state change during evaluation.

Everything here runs on **signed fixtures**. The formal campaign's checkpoint artifacts are
not present in this repository; the tests therefore exercise the real loading contract — real
model class, real ``state_dict``, real SHA-256 verification — while asserting that the real
artifacts are correctly reported as a blocker rather than substituted.
"""

from __future__ import annotations

import os

import numpy as np
import pytest
import torch

from seed_world import encoder_guard as EG
from seed_world import phase3d_checkpoints as CK
from seed_world import phase3d_config as cfg
from seed_world import stage_b_config as sbcfg
from seed_world import stage_b_model as M
from seed_world.manifest import build_morphology_manifest
from seed_world.morphology import PRIMARY_MORPHOLOGY
from seed_world.pipeline import build_perception_pipeline_manifest
from seed_world.provenance import sha256_of

N_BLOCKS = 3


def _signed_entries(root, n=N_BLOCKS, **overrides):
    """Write ``n`` signed fixture checkpoints and return their fully provenanced entries."""
    morph = build_morphology_manifest(PRIMARY_MORPHOLOGY)["manifest_sha256"]
    percep = build_perception_pipeline_manifest()["manifest_sha256"]
    updates = cfg.BRIDGE_SELECTED_UPDATES[cfg.ARM]
    entries = []
    for i in range(n):
        rel = f"fixture_block{i:02d}.pt"
        signed = CK.write_fixture_checkpoint(os.path.join(root, rel), seed=500 + i)
        fields = dict(
            block_index=i, formal_replicate=int(cfg.BRIDGE_REPLICATES[i]),
            selected_update=int(updates[i]), relative_path=rel,
            checkpoint_sha256=signed["checkpoint_sha256"],
            file_sha256=signed["file_sha256"],
            availability=CK.AVAILABILITY_FIXTURE,
            encoder_param_sha256=EG.COMMITTED_ENCODER_PARAM_SHA256,
            morphology_manifest_sha256=morph,
            perception_pipeline_manifest_sha256=percep,
            training_manifest_sha256="FIXTURE-TRAINING-MANIFEST",
            selection_record_sha256="FIXTURE-SELECTION-RECORD")
        fields.update(overrides)
        entries.append(CK.CheckpointEntry(**fields))
    return entries


# ---------------------------------------------------------------------------
# Hash verification: encoder, morphology, checkpoint.
# ---------------------------------------------------------------------------

def test_encoder_param_sha256_procedure_is_deterministic_and_refuses_trainable_parameters():
    """Protects encoder hash verification: the v0.1 procedure, reproduced and enforced.

    Uses a tiny frozen module rather than the real DINOv2 weights (which are exercised by the
    ``slow`` tests); what is being protected here is the *procedure*, not the weight values.
    """
    module = torch.nn.Linear(4, 3)
    torch.nn.init.constant_(module.weight, 0.25)
    torch.nn.init.constant_(module.bias, -0.5)
    module.requires_grad_(False)
    assert EG.compute_param_sha256(module) == EG.compute_param_sha256(module)

    hot = torch.nn.Linear(4, 3)
    with pytest.raises(EG.EncoderIntegrityError, match="requires_grad"):
        EG.compute_param_sha256(hot)


def test_every_checkpoint_entry_carries_the_committed_encoder_hash(tmp_path):
    """Protects cross-version comparability: a checkpoint without encoder identity is unusable."""
    entries = _signed_entries(str(tmp_path))
    assert all(e.encoder_param_sha256 == EG.COMMITTED_ENCODER_PARAM_SHA256 for e in entries)
    naked = _signed_entries(str(tmp_path), encoder_param_sha256=None)
    with pytest.raises(CK.CheckpointError, match="incomplete"):
        CK.assert_provenance_complete(naked, allow_fixtures=True)


def test_morphology_manifest_hash_is_verified_and_tampering_is_detected(tmp_path):
    """Protects morphology hash verification: the body the checkpoint was trained in."""
    manifest = build_morphology_manifest(PRIMARY_MORPHOLOGY)
    assert sha256_of(manifest["content"]) == manifest["manifest_sha256"]
    tampered = dict(manifest["content"])
    tampered["schema_version"] = "tampered"
    assert sha256_of(tampered) != manifest["manifest_sha256"]

    entries = _signed_entries(str(tmp_path), morphology_manifest_sha256=None)
    with pytest.raises(CK.CheckpointError, match="incomplete"):
        CK.assert_provenance_complete(entries, allow_fixtures=True)


def test_the_two_hashes_are_distinct_and_mean_different_things(tmp_path):
    """Protects the distinction the campaign's own records rely on.

    ``file_sha256`` hashes the serialized ``.pt`` bytes (transport custody);
    ``checkpoint_sha256`` hashes the model state (weight identity, and the value the online
    bridge's selection records carry). They are never equal, and only the second answers
    "are these the same weights?".
    """
    (entry,) = _signed_entries(str(tmp_path), n=1)
    path = os.path.join(str(tmp_path), entry.relative_path)
    assert entry.file_sha256 == CK.file_sha256(path)
    assert entry.checkpoint_sha256 == M.state_dict_sha256(
        torch.load(path, map_location="cpu", weights_only=True))
    assert entry.file_sha256 != entry.checkpoint_sha256
    assert CK.HASH_SEMANTICS["expected_to_be_equal"] == "false"
    assert entry.identity()["checkpoint_sha256"] == entry.checkpoint_sha256


def test_identity_survives_re_serialization_on_this_stack(tmp_path):
    """Records what re-serializing actually does here, rather than what one might assume.

    On this torch build, saving an identical state produces byte-identical output, so a plain
    re-save changes *neither* hash. The point stands anyway and is what this pins: the identity
    hash is computed from the loaded weights, so it is invariant to how they were serialized —
    which is why it, not the custody hash, is the check that answers the scientific question.
    """
    (entry,) = _signed_entries(str(tmp_path), n=1)
    path = os.path.join(str(tmp_path), entry.relative_path)
    state = torch.load(path, map_location="cpu", weights_only=True)
    torch.save(state, path)

    assert M.state_dict_sha256(
        torch.load(path, map_location="cpu", weights_only=True)) == entry.checkpoint_sha256
    assert CK.load_checkpoint(entry, str(tmp_path)).entry.checkpoint_sha256 == \
        entry.checkpoint_sha256


def test_wrong_weights_are_refused_even_when_the_file_hash_is_consistent(tmp_path):
    """Protects the identity layer: the bytes arriving intact is not the scientific check."""
    (entry,) = _signed_entries(str(tmp_path), n=1)
    other = CK.write_fixture_checkpoint(os.path.join(str(tmp_path), "other.pt"), seed=999)
    swapped = CK.CheckpointEntry(**{**entry.__dict__, "relative_path": "other.pt",
                                    "file_sha256": other["file_sha256"]})
    with pytest.raises(CK.CheckpointError, match="checkpoint_sha256 mismatch"):
        CK.load_checkpoint(swapped, str(tmp_path))


def test_loading_without_a_recorded_identity_hash_is_forbidden(tmp_path):
    """Protects against unverified weights entering by omission rather than by decision."""
    (entry,) = _signed_entries(str(tmp_path), n=1, checkpoint_sha256=None)
    with pytest.raises(CK.CheckpointError, match="unverified"):
        CK.load_checkpoint(entry, str(tmp_path))


def test_a_truncated_checkpoint_is_refused_by_the_custody_hash(tmp_path):
    """Protects against a truncated or corrupt transfer being loaded."""
    (entry,) = _signed_entries(str(tmp_path), n=1)
    path = tmp_path / entry.relative_path
    path.write_bytes(path.read_bytes()[:-4096])
    with pytest.raises(CK.CheckpointError, match="file_sha256 mismatch"):
        CK.load_checkpoint(entry, str(tmp_path))


def test_a_missing_checkpoint_file_is_a_blocker_not_a_skip(tmp_path):
    """Protects the blocker: an absent artifact stops a run, it does not degrade it."""
    (entry,) = _signed_entries(str(tmp_path), n=1)
    os.remove(os.path.join(str(tmp_path), entry.relative_path))
    with pytest.raises(CK.MissingCheckpointArtifacts):
        CK.load_checkpoint(entry, str(tmp_path))


# ---------------------------------------------------------------------------
# Manifest-ordered loading and identity.
# ---------------------------------------------------------------------------

def test_multiple_checkpoints_load_in_manifest_order(tmp_path):
    """Protects the design around a LIST: order is the manifest's, and it is not re-sorted."""
    entries = _signed_entries(str(tmp_path))
    reordered = [entries[2], entries[0], entries[1]]
    manifest = CK.build_checkpoint_manifest(reordered)
    loaded = CK.load_manifest_ordered(manifest, str(tmp_path), allow_fixtures=True)
    assert [p.entry.block_index for p in loaded] == [2, 0, 1]
    assert len(loaded) == 3


def test_the_loader_returns_a_list_so_a_single_checkpoint_default_cannot_creep_in(tmp_path):
    """Protects against infrastructure quietly becoming single-checkpoint."""
    entries = _signed_entries(str(tmp_path), n=1)
    loaded = CK.load_manifest_ordered(CK.build_checkpoint_manifest(entries), str(tmp_path),
                                      allow_fixtures=True)
    assert isinstance(loaded, list)


def test_formal_replicate_and_selected_update_survive_into_every_identity(tmp_path):
    """Protects provenance: the closed campaign's identities are carried, never renamed."""
    entries = _signed_entries(str(tmp_path))
    loaded = CK.load_manifest_ordered(CK.build_checkpoint_manifest(entries), str(tmp_path),
                                      allow_fixtures=True)
    updates = cfg.BRIDGE_SELECTED_UPDATES[cfg.ARM]
    for i, p in enumerate(loaded):
        ident = p.identity()
        assert ident["formal_replicate"] == cfg.BRIDGE_REPLICATES[i]
        assert ident["selected_update"] == updates[i]
        assert ident["block_id"] == f"block-{i:02d}"
        assert ident["checkpoint_sha256"] == entries[i].checkpoint_sha256
        assert ident["right_censored"] == (updates[i] == cfg.BRIDGE_TOTAL_UPDATE_CEILING)
        assert ident["source_experiment_id"] == cfg.BRIDGE_EXPERIMENT_ID


def test_right_censoring_is_flagged_on_the_checkpoints_that_sit_on_the_ceiling(tmp_path):
    """Protects the ceiling record: a censored checkpoint is never read as converged."""
    entries = _signed_entries(str(tmp_path), n=5)
    assert [e.right_censored for e in entries] == [False, True, False, True, True]
    manifest = CK.build_checkpoint_manifest(entries)
    rc = manifest["content"]["right_censoring"]
    assert rc["n_at_ceiling"] == 3
    assert rc["convergence_established_within_budget"] is False


def test_manifest_records_the_checkpoint_set_decision_as_pending(tmp_path):
    """Protects against the five-checkpoint design being silently frozen."""
    entries = _signed_entries(str(tmp_path), n=5)
    content = CK.build_checkpoint_manifest(entries)["content"]
    decision = content["checkpoint_set_decision"]
    assert decision["status"] == cfg.APPROVAL_PENDING
    assert decision["uses_all_five_selected_checkpoints"] is True
    assert content["replicate_unit"]["unit"] == "f_self checkpoint block"
    assert "transitions" in content["replicate_unit"]["not_replicate_units"]


def test_a_smaller_subset_must_preserve_the_unused_checkpoint_identities(tmp_path):
    """Protects the rule that a subset decision may not erase what it declined to use."""
    entries = _signed_entries(str(tmp_path), n=2)
    unused = CK.expected_formal_entries()[2:]
    content = CK.build_checkpoint_manifest(
        entries, unused_entries=unused, subset_rule="lowest two formal replicate indices",
        resource_justification="engineering smoke")["content"]
    assert content["checkpoint_set_decision"]["uses_all_five_selected_checkpoints"] is False
    assert len(content["unused_checkpoint_identities"]) == 3
    assert {u["formal_replicate"] for u in content["unused_checkpoint_identities"]} == {2, 3, 4}


def test_duplicate_block_or_formal_identities_are_refused(tmp_path):
    """Protects against two blocks silently claiming the same checkpoint."""
    entries = _signed_entries(str(tmp_path), n=2)
    dup = CK.CheckpointEntry(**{**entries[1].__dict__, "block_index": 0})
    with pytest.raises(CK.CheckpointError, match="duplicate checkpoint block"):
        CK.build_checkpoint_manifest([entries[0], dup])


def test_manifest_hash_mismatch_refuses_to_yield_entries(tmp_path):
    """Protects the manifest itself: an altered checkpoint list is a different experiment."""
    manifest = CK.build_checkpoint_manifest(_signed_entries(str(tmp_path), n=1))
    manifest["content"]["n_checkpoints"] = 99
    with pytest.raises(CK.CheckpointError, match="manifest hash mismatch"):
        CK.entries_from_manifest(manifest)


# ---------------------------------------------------------------------------
# Freezing.
# ---------------------------------------------------------------------------

def test_every_parameter_is_frozen_and_carries_no_gradient(tmp_path):
    """Protects real freezing, parameter by parameter — not merely 'we did not call backward'."""
    (entry,) = _signed_entries(str(tmp_path), n=1)
    p = CK.load_checkpoint(entry, str(tmp_path))
    params = list(p.module.parameters())
    assert params, "the predictor must expose parameters to freeze"
    assert all(not q.requires_grad for q in params)
    assert all(q.grad is None for q in params)


def test_evaluation_mode_is_enforced_and_training_mode_is_refused(tmp_path):
    """Protects evaluation-mode enforcement, including against a later re-enable."""
    (entry,) = _signed_entries(str(tmp_path), n=1)
    p = CK.load_checkpoint(entry, str(tmp_path))
    assert p.module.training is False
    p.assert_frozen()
    p.module.train()
    with pytest.raises(CK.FrozenPredictorViolation, match="training mode"):
        p.assert_frozen()


def test_a_thawed_parameter_is_detected(tmp_path):
    """Protects the freeze guard: re-enabling a gradient must fail loudly."""
    (entry,) = _signed_entries(str(tmp_path), n=1)
    p = CK.load_checkpoint(entry, str(tmp_path))
    next(iter(p.module.parameters())).requires_grad_(True)
    with pytest.raises(CK.FrozenPredictorViolation, match="requires_grad"):
        p.assert_frozen()


def test_no_parameter_or_buffer_changes_during_evaluation(tmp_path):
    """Protects the central freezing claim across a realistic evaluation workload."""
    entries = _signed_entries(str(tmp_path))
    preds = CK.load_manifest_ordered(CK.build_checkpoint_manifest(entries), str(tmp_path),
                                     allow_fixtures=True)
    before = [p.fingerprint_at_load for p in preds]
    rng = np.random.default_rng(0)
    z = rng.normal(size=(32, sbcfg.BINOCULAR_LATENT_DIM)).astype(np.float32)
    a = rng.uniform(-0.3, 0.6, size=(32, 2)).astype(np.float32)
    for _ in range(5):
        for p in preds:
            out = p.predict(z, a)
            assert out.shape == z.shape
            assert np.isfinite(out).all()
    report = CK.assert_no_state_change(preds, before)
    assert report["unchanged"] is True
    assert set(report["covers"]) >= {"parameters", "buffers", "evaluation mode"}


def test_a_mutated_weight_is_detected_by_the_fingerprint(tmp_path):
    """Protects the guard itself: an undetected mutation would make the check decorative."""
    (entry,) = _signed_entries(str(tmp_path), n=1)
    p = CK.load_checkpoint(entry, str(tmp_path))
    with torch.no_grad():
        next(iter(p.module.parameters())).add_(1e-7)
    with pytest.raises(CK.FrozenPredictorViolation, match="changed during evaluation"):
        p.assert_unchanged()


def test_predict_runs_under_inference_mode_and_produces_no_graph(tmp_path):
    """Protects against an accidental gradient path through a frozen predictor."""
    (entry,) = _signed_entries(str(tmp_path), n=1)
    p = CK.load_checkpoint(entry, str(tmp_path))
    z = np.zeros((4, sbcfg.BINOCULAR_LATENT_DIM), dtype=np.float32)
    a = np.zeros((4, 2), dtype=np.float32)
    out = p.predict(z, a)
    assert isinstance(out, np.ndarray)
    assert all(q.grad is None for q in p.module.parameters())


# ---------------------------------------------------------------------------
# The missing-artifact blocker.
# ---------------------------------------------------------------------------

def test_the_formal_checkpoints_are_reported_as_a_blocker_in_this_repository():
    """Protects honesty: the real artifacts are absent, and that stops a discovery run."""
    entries = CK.expected_formal_entries()
    assert len(entries) == 5
    assert all(e.availability == CK.AVAILABILITY_MISSING for e in entries)
    assert all(e.checkpoint_sha256 is None for e in entries)
    with pytest.raises(CK.MissingCheckpointArtifacts, match="BLOCKED"):
        CK.assert_provenance_complete(entries)


def test_signed_fixtures_may_never_enter_a_discovery_index(tmp_path):
    """Protects the fixture boundary: opting in must be explicit and local to a test path."""
    entries = _signed_entries(str(tmp_path), n=1)
    with pytest.raises(CK.CheckpointError, match="fixture"):
        CK.assert_provenance_complete(entries)
    assert CK.assert_provenance_complete(entries, allow_fixtures=True)["n_checkpoints"] == 1


def test_an_empty_checkpoint_list_is_refused():
    """Protects against a run that evaluates nothing being reported as a run."""
    with pytest.raises(CK.CheckpointError, match="at least one"):
        CK.assert_provenance_complete([])
