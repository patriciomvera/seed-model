"""Dataset tests — paired arms, payload/provenance separation, held-out reservation (§4,§6,§7).

Structural tests use a fast, deterministic FAKE encoder (no torch): identical strips -> identical
latents, different strips -> different latents, which is all the plumbing and paired-arm asserts
need. One slow test exercises the real frozen encoder end-to-end on a tiny config.
"""

import hashlib
import json
import os

import numpy as np
import pytest

from seed_world import dataset as D
from seed_world.layouts import build_layout_manifest, held_out_layout_ids
from seed_world.manifest import build_morphology_manifest, verify_manifest
from seed_world.provenance import sha256_of


class FakeEncoder:
    """Deterministic torch-free encoder: latent is a fixed function of the image bytes."""
    embedding_dim = 384
    param_sha256 = "fake-encoder-" + "0" * 51
    revision = None

    def encode(self, image):
        img = np.asarray(image, dtype=np.float32)
        seed = int.from_bytes(hashlib.sha256(img.tobytes()).digest()[:8], "little")
        return np.random.default_rng(seed).standard_normal(384).astype(np.float32)

    def runtime_provenance(self):
        return {"class": "FakeEncoder"}


TINY = D.GenerationConfig(n_discovery=2, n_heldout=1, trajectories_per_layout=1,
                          steps_per_trajectory=3)


@pytest.fixture(scope="module")
def generated(tmp_path_factory):
    out = tmp_path_factory.mktemp("ds")
    manifest = D.generate(str(out), config=TINY, encoder=FakeEncoder(),
                          source_commit="test", creation_timestamp="test")
    return str(out), manifest


def test_payload_exposes_only_model_facing_fields(generated):
    out, _ = generated
    view = D.load_payload(os.path.join(out, "primary_payload.npz"))
    assert set(view.fields) == {"transition_id", "z_L_t", "z_R_t", "action", "z_L_t1", "z_R_t1"}
    assert view["z_L_t"].shape[1] == 384 and view["z_L_t"].dtype == np.float32
    # No god's-eye field is reachable through the payload view.
    for forbidden in ("pose_t", "layout_id", "trajectory_id", "geometry", "hit_points", "seeds"):
        with pytest.raises(KeyError):
            view[forbidden]
        assert not hasattr(view, forbidden)


def test_payload_npz_contains_no_god_view_arrays(generated):
    out, _ = generated
    with np.load(os.path.join(out, "primary_payload.npz"), allow_pickle=False) as z:
        assert set(z.files) == {"transition_id", "z_L_t", "z_R_t", "action", "z_L_t1", "z_R_t1"}


def test_provenance_is_separate_and_carries_god_view(generated):
    out, _ = generated
    prov = D.load_provenance(os.path.join(out, "primary_provenance.json"))
    rec = prov["transitions"][0]
    assert set(rec) >= {"pose_t", "pose_t1", "layout_id", "trajectory_id", "step_index",
                        "seeds", "morphology_manifest_sha256", "encoder_manifest_sha256",
                        "encoder_param_sha256", "layout_manifest_sha256",
                        "perception_pipeline_manifest_sha256"}


def test_colocated_arm_duplicates_and_primary_has_parallax(generated):
    out, _ = generated
    colo = D.load_payload(os.path.join(out, "colocated_payload.npz"))
    prim = D.load_payload(os.path.join(out, "primary_payload.npz"))
    assert np.array_equal(colo["z_L_t"], colo["z_R_t"])       # zero-parallax duplicate
    assert np.array_equal(colo["z_L_t1"], colo["z_R_t1"])
    assert not np.array_equal(prim["z_L_t"], prim["z_R_t"])   # genuine parallax


def test_arms_share_actions_and_poses(generated):
    out, _ = generated
    colo = D.load_payload(os.path.join(out, "colocated_payload.npz"))
    prim = D.load_payload(os.path.join(out, "primary_payload.npz"))
    assert np.array_equal(colo["action"], prim["action"])     # identical action sequence
    # poses live in provenance; they must be identical across arms step-for-step.
    p = D.load_provenance(os.path.join(out, "primary_provenance.json"))["transitions"]
    c = D.load_provenance(os.path.join(out, "colocated_provenance.json"))["transitions"]
    for rp, rc in zip(p, c):
        assert rp["pose_t"] == rc["pose_t"] and rp["pose_t1"] == rc["pose_t1"]


def test_no_transitions_from_held_out_layouts(generated):
    out, manifest = generated
    held = set(manifest["held_out_layout_ids"])
    assert held  # there is a reserved layout
    for arm in ("primary", "colocated"):
        prov = D.load_provenance(os.path.join(out, f"{arm}_provenance.json"))
        emitted = {r["layout_id"] for r in prov["transitions"]}
        assert emitted.isdisjoint(held)
        assert emitted <= set(manifest["discovery_layout_ids"])


def test_artifacts_carry_and_verify_manifest_hashes(generated):
    out, manifest = generated
    lm = json.load(open(os.path.join(out, "layout_manifest.json"), encoding="utf-8"))
    verify_manifest(lm)
    assert manifest["manifests"]["layout_manifest_sha256"] == lm["manifest_sha256"]
    # every provenance record references the same committed hashes as the dataset manifest.
    prov = D.load_provenance(os.path.join(out, "primary_provenance.json"))
    rec = prov["transitions"][0]
    assert rec["layout_manifest_sha256"] == lm["manifest_sha256"]
    assert rec["perception_pipeline_manifest_sha256"] == \
        manifest["manifests"]["perception_pipeline_manifest_sha256"]
    # the primary arm's morphology hash matches a fresh build of the primary morphology.
    from seed_world.morphology import MorphologyConfig
    mh = build_morphology_manifest(MorphologyConfig(interocular_ratio=0.5))["manifest_sha256"]
    assert rec["morphology_manifest_sha256"] == mh


def test_transition_ids_unique_and_counts_correct(generated):
    out, manifest = generated
    n_expected = TINY.n_discovery * TINY.trajectories_per_layout * TINY.steps_per_trajectory
    for arm in ("primary", "colocated"):
        view = D.load_payload(os.path.join(out, f"{arm}_payload.npz"))
        ids = view["transition_id"]
        assert len(ids) == n_expected
        assert len(set(ids.tolist())) == n_expected
    # primary vs co-located transition ids differ (arm is part of the id).
    a = set(D.load_payload(os.path.join(out, "primary_payload.npz"))["transition_id"].tolist())
    b = set(D.load_payload(os.path.join(out, "colocated_payload.npz"))["transition_id"].tolist())
    assert a.isdisjoint(b)


@pytest.mark.slow
def test_real_encoder_tiny_end_to_end(tmp_path):
    pytest.importorskip("torch")
    pytest.importorskip("transformers")
    from seed_world.encoder import DINOv2Encoder
    try:
        enc = DINOv2Encoder()
    except Exception as exc:
        pytest.skip(f"frozen encoder weights unavailable: {exc}")
    out = str(tmp_path / "real")
    D.generate(out, config=D.GenerationConfig(n_discovery=2, n_heldout=1,
               trajectories_per_layout=1, steps_per_trajectory=2), encoder=enc)
    colo = D.load_payload(os.path.join(out, "colocated_payload.npz"))
    prim = D.load_payload(os.path.join(out, "primary_payload.npz"))
    assert np.array_equal(colo["z_L_t"], colo["z_R_t"])          # real-encoder duplicate
    assert not np.array_equal(prim["z_L_t"], prim["z_R_t"])      # real parallax
    dm = json.load(open(os.path.join(out, "dataset_manifest.json"), encoding="utf-8"))
    assert dm["manifests"]["encoder_param_sha256"] == enc.param_sha256
