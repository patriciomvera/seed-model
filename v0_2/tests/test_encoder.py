"""Encoder tests — hash guard before inference, latent shape/dtype, determinism (§2, §9)."""

import numpy as np
import pytest

from seed_world import encoder as E
from seed_world.encoder_guard import COMMITTED_ENCODER_PARAM_SHA256, EncoderIntegrityError
from seed_world.provenance import sha256_of

torch = pytest.importorskip("torch")
pytest.importorskip("transformers")


def _load():
    try:
        return E.DINOv2Encoder()
    except Exception as exc:  # offline / weights unavailable
        pytest.skip(f"frozen encoder weights unavailable: {exc}")


@pytest.mark.slow
def test_hash_guard_passes_at_load_and_matches_committed():
    enc = _load()
    assert enc.param_sha256 == COMMITTED_ENCODER_PARAM_SHA256


@pytest.mark.slow
def test_inference_is_blocked_when_weights_mismatch(monkeypatch):
    # The guard runs in __init__, BEFORE encode() can ever be reached: a mismatched committed
    # hash makes construction fail loudly, so no inference is possible on a drifted encoder.
    monkeypatch.setattr(E, "COMMITTED_ENCODER_PARAM_SHA256", "deadbeef" * 8)
    with pytest.raises(EncoderIntegrityError):
        E.DINOv2Encoder()


@pytest.mark.slow
def test_latent_shape_dtype_and_determinism():
    enc = _load()
    strip = np.load(__import__("os").path.join(
        __import__("os").path.dirname(__file__), "fixtures", "golden_strip.npy"))
    z1 = enc.encode(strip)
    z2 = enc.encode(strip)
    assert z1.shape == (384,)
    assert z1.dtype == np.float32
    assert np.isfinite(z1).all()
    assert np.array_equal(z1, z2)          # same input -> bit-identical latent


def test_encoder_manifest_verifies_and_is_sensitive():
    m = E.build_encoder_manifest()
    assert sha256_of(m["content"]) == m["manifest_sha256"]
    assert m["content"]["embedding_dim"] == 384
    assert m["content"]["token_rule"].startswith("last_hidden_state[:, 0, :]")
    other = E.build_encoder_manifest(revision="some-pinned-revision")
    assert other["manifest_sha256"] != m["manifest_sha256"]
