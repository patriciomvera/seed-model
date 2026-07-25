"""Golden fixture (§1) — the encoder-stage bit-identity check, environment-gated.

The strip-stage bit-identity (pure NumPy, portable) is asserted in ``test_render.py``. Here
we check the ENCODER stage: v0.2's encoder, fed the committed v0.1 strip, reproduces v0.1's
latent bit-for-bit — but only when the current software stack matches the one that generated
the golden (encoder numerics are stack/device-specific; see the determinism scope). On a
different stack the check skips with a clear reason rather than failing spuriously.
"""

import json
import os

import numpy as np
import pytest

_FIXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")


def _meta():
    with open(os.path.join(_FIXTURES, "golden_meta.json"), encoding="utf-8") as fh:
        return json.load(fh)


def test_golden_fixture_present_and_consistent():
    meta = _meta()
    strip = np.load(os.path.join(_FIXTURES, "golden_strip.npy"))
    latent = np.load(os.path.join(_FIXTURES, "golden_latent.npy"))
    assert list(strip.shape) == meta["strip_shape"] == [64, 224]
    assert list(latent.shape) == meta["latent_shape"] == [384]
    assert str(latent.dtype) == "float32"


@pytest.mark.slow
def test_golden_latent_bit_identical_within_recorded_env():
    torch = pytest.importorskip("torch")
    transformers = pytest.importorskip("transformers")
    meta = _meta()
    env = meta["env"]
    cur = {"torch_version": torch.__version__,
           "transformers_version": transformers.__version__,
           "device": "cuda" if torch.cuda.is_available() else "cpu",
           "numpy_version": np.__version__}
    if cur != env:
        pytest.skip(f"env differs from golden-generating env; latent bit-identity not "
                    f"claimed cross-stack. current={cur} golden={env}")

    from seed_world.encoder import DINOv2Encoder
    try:
        enc = DINOv2Encoder()
    except Exception as exc:
        pytest.skip(f"frozen encoder weights unavailable: {exc}")

    strip = np.load(os.path.join(_FIXTURES, "golden_strip.npy"))
    golden_latent = np.load(os.path.join(_FIXTURES, "golden_latent.npy"))
    z = enc.encode(strip)
    assert np.array_equal(z, golden_latent), \
        "v0.2 encoder latent is not bit-identical to v0.1's within the recorded env"
