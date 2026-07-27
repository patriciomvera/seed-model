"""Stage B integrity tests — verification, split, pairing, held-out firewall, immutability.

These tests read the committed Stage A corpus read-only. They never write into
``datasets/discovery_small_v1/`` and never touch held-out geometry: the held-out layout IDs
appear only as strings that must be *rejected*.
"""

import hashlib
import json
import os

import numpy as np
import pytest

from seed_world import stage_b_config as cfg
from seed_world import stage_b_data as D
from seed_world import stage_b_run as SB

_V0_2 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_DS = os.path.join(_V0_2, "datasets", "discovery_small_v1")


@pytest.fixture(scope="module")
def verification():
    return D.verify_stage_a()


# --------------------------------------------------------------------------- manifests

def test_stage_a_manifest_and_source_hashes_verify(verification):
    v = verification
    assert v["layout_manifest_sha256"] == cfg.LAYOUT_MANIFEST_SHA256
    assert v["primary_morphology_manifest_sha256"] == cfg.PRIMARY_MORPHOLOGY_MANIFEST_SHA256
    assert v["duplicated_morphology_manifest_sha256"] == \
        cfg.DUPLICATED_MORPHOLOGY_MANIFEST_SHA256
    # every recorded artifact hash is a real 64-hex digest of a real file
    for arm in v["arms"].values():
        assert len(arm["payload_sha256"]) == 64 and len(arm["provenance_sha256"]) == 64
        assert arm["payload_sha256"] == D.file_sha256(
            os.path.join(_DS, arm["payload_file"]))
        assert arm["n_transitions"] == cfg.EXPECTED_TRANSITIONS_PER_ARM


def test_layout_manifest_content_hash_is_recomputed_not_trusted():
    lm = json.load(open(os.path.join(_DS, "layout_manifest.json"), encoding="utf-8"))
    from seed_world.provenance import sha256_of
    assert sha256_of(lm["content"]) == lm["manifest_sha256"] == cfg.LAYOUT_MANIFEST_SHA256


def test_verification_rejects_a_tampered_layout_manifest(tmp_path):
    """A single altered byte in the hashed content must fail verification."""
    import shutil
    dst = tmp_path / "ds"
    shutil.copytree(_DS, dst)
    lm = json.load(open(dst / "layout_manifest.json", encoding="utf-8"))
    lm["content"]["layouts"][0]["split"] = "discovery"  # flip a held-out assignment
    (dst / "layout_manifest.json").write_text(json.dumps(lm, indent=1), encoding="utf-8")
    with pytest.raises(D.StageBIntegrityError):
        D.verify_stage_a(dataset_dir=str(dst))


# --------------------------------------------------------------------------- split

def test_split_is_deterministic_and_matches_the_specified_rule(verification):
    split = D.compute_split(verification["discovery_layout_ids"])
    assert split["algorithm"] == "stage_b_discovery_split_v1"
    assert len(split["train_layout_ids"]) == 6
    assert len(split["validation_layout_ids"]) == 2
    # recompute the digest rule independently of the implementation
    digests = {lid: hashlib.sha256(
        f"stage_b_discovery_split_v1|{lid}".encode()).hexdigest()
        for lid in verification["discovery_layout_ids"]}
    expected = [lid for _, lid in sorted((d, l) for l, d in digests.items())]
    assert split["train_layout_ids"] == expected[:6]
    assert split["validation_layout_ids"] == expected[6:]
    # and it is stable across calls
    assert D.compute_split(verification["discovery_layout_ids"]) == split


def test_split_is_disjoint_and_exhaustive_at_the_layout_level(verification):
    split = D.compute_split(verification["discovery_layout_ids"])
    tr, va = set(split["train_layout_ids"]), set(split["validation_layout_ids"])
    assert not (tr & va)
    assert tr | va == set(verification["discovery_layout_ids"])
    assert len(tr | va) == cfg.EXPECTED_DISCOVERY_LAYOUTS


def test_split_manifest_hash_verifies_and_excludes_held_out(verification):
    from seed_world.provenance import sha256_of
    sm = D.build_split_manifest(verification)
    assert sha256_of(sm["content"]) == sm["manifest_sha256"]
    c = sm["content"]
    assert not set(c["split"]["train_layout_ids"]) & set(c["held_out_layout_ids"])
    assert not set(c["split"]["validation_layout_ids"]) & set(c["held_out_layout_ids"])


# --------------------------------------------------------------------------- held-out

def test_held_out_layouts_are_registered_but_never_loaded(verification):
    held = set(verification["held_out_layout_ids"])
    assert len(held) == cfg.EXPECTED_HELD_OUT_LAYOUTS
    for cid, _ in cfg.CONDITIONS:
        data = D.load_condition(cid, verification)
        assert not set(np.asarray(data.layout_ids).tolist()) & held
        assert set(np.asarray(data.layout_ids).tolist()) == set(
            verification["discovery_layout_ids"])


def test_a_held_out_reference_is_rejected_not_silently_filtered(verification, tmp_path):
    """Relabelling one emitted transition to a held-out layout must raise."""
    import shutil
    dst = tmp_path / "ds"
    shutil.copytree(_DS, dst)
    prov_path = dst / "primary_provenance.json"
    prov = json.load(open(prov_path, encoding="utf-8"))
    prov["transitions"][0]["layout_id"] = verification["held_out_layout_ids"][0]
    prov_path.write_text(json.dumps(prov, indent=1), encoding="utf-8")
    with pytest.raises(D.StageBIntegrityError, match="HELD-OUT"):
        D.verify_stage_a(dataset_dir=str(dst))


# --------------------------------------------------------------------------- pairing

def test_paired_arms_are_one_to_one_and_identically_ordered(verification):
    p = D.load_condition("primary", verification)
    d = D.load_condition("duplicated", verification)
    rec = D.assert_paired(p, d)
    assert rec["n_pairs"] == cfg.EXPECTED_TRANSITIONS_PER_ARM
    assert p.pair_keys == d.pair_keys
    assert np.array_equal(p.action, d.action)
    # the arms really are different data (primary has distinct eyes; duplicated does not)
    dim = cfg.LATENT_DIM_PER_EYE
    assert not np.array_equal(p.z_lr_t[:, :dim], p.z_lr_t[:, dim:])
    assert np.array_equal(d.z_lr_t[:, :dim], d.z_lr_t[:, dim:])


def test_subset_keeps_cross_arm_pairing_within_each_partition(verification):
    split = D.compute_split(verification["discovery_layout_ids"])
    p = D.load_condition("primary", verification)
    d = D.load_condition("duplicated", verification)
    for ids in (split["train_layout_ids"], split["validation_layout_ids"]):
        D.assert_paired(p.subset(ids), d.subset(ids))
    assert len(p.subset(split["train_layout_ids"])) == 2400
    assert len(p.subset(split["validation_layout_ids"])) == 800


def test_action_support_matches_the_frozen_normalization(verification):
    p = D.load_condition("primary", verification)
    rec = D.verify_action_support(p.action)
    assert rec["within_frozen_support"]
    assert abs(rec["turn_max"]) <= cfg.TURN_SUPPORT + 1e-12
    assert cfg.FORWARD_MIN - 1e-12 <= rec["forward_min"]
    assert rec["forward_max"] <= cfg.FORWARD_MAX + 1e-12


# --------------------------------------------------------------------------- inputs

def test_model_facing_arrays_carry_no_forbidden_metadata(verification):
    """The loaded tensors are exactly (z_L;z_R) and action -- nothing else is numeric."""
    p = D.load_condition("primary", verification)
    assert p.z_lr_t.shape[1] == cfg.BINOCULAR_LATENT_DIM == 768
    assert p.z_lr_t1.shape[1] == cfg.BINOCULAR_LATENT_DIM
    assert p.action.shape[1] == cfg.ACTION_DIM
    # layout ids / pair keys exist, but as non-numeric provenance held outside the model path
    assert p.layout_ids.dtype == object
    assert isinstance(p.pair_keys[0], tuple)
    with np.load(os.path.join(_DS, "primary_payload.npz"), allow_pickle=False) as z:
        assert set(z.files) == {"transition_id", "z_L_t", "z_R_t", "action",
                                "z_L_t1", "z_R_t1"}


def test_left_right_concatenation_order_is_left_then_right(verification):
    p = D.load_condition("primary", verification)
    prov = json.load(open(os.path.join(_DS, "primary_provenance.json"),
                          encoding="utf-8"))["transitions"]
    with np.load(os.path.join(_DS, "primary_payload.npz"), allow_pickle=False) as z:
        payload = {k: z[k] for k in z.files}
    keys = [(t["layout_id"], t["trajectory_id"], int(t["step_index"])) for t in prov]
    order = sorted(range(len(keys)), key=lambda i: keys[i])
    dim = cfg.LATENT_DIM_PER_EYE
    assert np.array_equal(p.z_lr_t[:, :dim], payload["z_L_t"][order])
    assert np.array_equal(p.z_lr_t[:, dim:], payload["z_R_t"][order])


# --------------------------------------------------------------------------- artifacts

def test_stage_b_artifact_paths_are_outside_the_stage_a_corpus():
    ds = os.path.abspath(_DS)
    for p in (SB.DEFAULT_OUT_DIR,
              os.path.join(SB.DEFAULT_OUT_DIR, SB.SPLIT_MANIFEST_NAME),
              os.path.join(SB.DEFAULT_OUT_DIR, SB.EXPERIMENT_MANIFEST_NAME),
              os.path.join(SB.DEFAULT_OUT_DIR, SB.METRICS_NAME)):
        assert not os.path.abspath(p).startswith(ds + os.sep)
    assert os.path.basename(SB.DEFAULT_OUT_DIR) == cfg.EXPERIMENT_ID


def test_stage_a_corpus_is_byte_identical_to_the_committed_tree():
    """Stage A immutability (contract §9.2), checked against git's recorded blobs."""
    import subprocess
    repo = os.path.dirname(_V0_2)
    tree = subprocess.run(
        ["git", "ls-tree", "-r", "HEAD", "--", "v0_2/datasets/discovery_small_v1"],
        capture_output=True, text=True, cwd=repo)
    if tree.returncode != 0 or not tree.stdout.strip():
        pytest.skip("git unavailable")
    for line in tree.stdout.strip().splitlines():
        meta, path = line.split("\t")
        blob = meta.split()[2]
        actual = subprocess.run(["git", "hash-object", path],
                                capture_output=True, text=True, cwd=repo).stdout.strip()
        assert actual == blob, f"{path} changed: {actual} != {blob}"
