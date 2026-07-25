"""Pipeline tests — BinocularLatent structure, no fusion, manifests, paired arms (§3, §4, §8)."""

import math

import numpy as np
import pytest

from seed_world.geometry import World, square
from seed_world.morphology import MorphologyConfig
from seed_world.pose import BodyPose
from seed_world.binocular import sample_binocular
from seed_world import pipeline as P
from seed_world.provenance import sha256_of


def _world():
    return World(20.0, 20.0, objects=(square((14.0, 10.0), 3.0),))


# --- structural (torch-free) -------------------------------------------------------------

def test_binocular_latent_has_only_two_ordered_fields():
    # No fused / disparity / depth representation exists in the perception stack.
    assert set(P.BinocularLatent.__dataclass_fields__) == {"z_L", "z_R"}
    lat = P.BinocularLatent(z_L=np.zeros(384, np.float32), z_R=np.ones(384, np.float32))
    a, b = lat.ordered()
    assert a is lat.z_L and b is lat.z_R
    for name in ("disparity", "depth", "fused", "triangulated", "concat"):
        assert not hasattr(lat, name)


def test_perception_pipeline_manifest_verifies_and_is_sensitive():
    m = P.build_perception_pipeline_manifest()
    assert sha256_of(m["content"]) == m["manifest_sha256"]
    c = m["content"]
    # records the full path: rasterization, preprocessing, encoder, latent, determinism.
    assert set(c) >= {"strip_rasterization", "image", "distance", "encoder_preprocessing",
                      "encoder", "latent", "determinism"}
    assert c["encoder_preprocessing"]["image_mean"] == [0.485, 0.456, 0.406]
    assert c["latent"]["dim"] == 384
    m2 = P.build_perception_pipeline_manifest(latent_storage_dtype="float16")
    assert m2["manifest_sha256"] != m["manifest_sha256"]


def test_inherited_preprocessing_constants_pinned():
    p = P.DINOV2_PREPROCESSING
    assert p["resize_shortest_edge"] == 256
    assert p["crop_size"] == [224, 224]
    assert p["resample"] == 3               # bicubic
    assert p["image_mean"] == [0.485, 0.456, 0.406]
    assert p["image_std"] == [0.229, 0.224, 0.225]


# --- encoder-dependent (slow) ------------------------------------------------------------

torch = pytest.importorskip("torch")
pytest.importorskip("transformers")


def _encoder():
    from seed_world.encoder import DINOv2Encoder
    try:
        return DINOv2Encoder()
    except Exception as exc:
        pytest.skip(f"frozen encoder weights unavailable: {exc}")


@pytest.mark.slow
def test_live_processor_matches_inherited_constants():
    enc = _encoder()
    P.verify_processor(enc.processor)       # raises on any preprocessing drift


@pytest.mark.slow
def test_latent_shapes_and_left_right_order():
    enc = _encoder()
    W = _world()
    pose = BodyPose(6.0, 8.0, math.radians(20.0))
    m = MorphologyConfig(interocular_ratio=0.5)
    r = P.renderer_for_world(W)
    lat = P.perceive_latent(W, pose, m, r, enc)
    assert lat.z_L.shape == (384,) and lat.z_R.shape == (384,)
    assert lat.z_L.dtype == np.float32 and lat.z_R.dtype == np.float32
    # z_L is the LEFT eye: it must match encoding the left eye's strip directly.
    bp = sample_binocular(W, pose, m)
    z_left_direct = enc.encode(r.render(bp.left.distances))
    assert np.array_equal(lat.z_L, z_left_direct)


@pytest.mark.slow
def test_colocated_arm_duplicates_and_primary_has_parallax():
    enc = _encoder()
    W = _world()
    pose = BodyPose(6.0, 8.0, math.radians(20.0))
    r = P.renderer_for_world(W)
    colo = MorphologyConfig(interocular_ratio=0.0, eye_placement="colocated")
    bpC = sample_binocular(W, pose, colo)
    # zero-separation, same-axis eyes: identical strips AND identical latents.
    assert np.array_equal(r.render(bpC.left.distances), r.render(bpC.right.distances))
    zC = P.encode_binocular(bpC, r, enc)
    assert np.array_equal(zC.z_L, zC.z_R)
    # the primary arm has genuine parallax between the eyes.
    zP = P.perceive_latent(W, pose, MorphologyConfig(interocular_ratio=0.5), r, enc)
    assert not np.array_equal(zP.z_L, zP.z_R)


@pytest.mark.slow
def test_pipeline_latent_determinism():
    enc = _encoder()
    W = _world()
    pose = BodyPose(7.0, 9.0, 0.5)
    m = MorphologyConfig(interocular_ratio=0.5)
    r = P.renderer_for_world(W)
    a = P.perceive_latent(W, pose, m, r, enc)
    b = P.perceive_latent(W, pose, m, r, enc)
    assert np.array_equal(a.z_L, b.z_L) and np.array_equal(a.z_R, b.z_R)
