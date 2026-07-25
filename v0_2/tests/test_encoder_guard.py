"""Contract discipline (item 8) — frozen-encoder integrity guard.

The ``param_sha256`` procedure (order-sensitive, gradient-refusing) is tested with a
lightweight stub so it runs without torch. The real-weights verification against the
committed v0.1 checksum is exercised too, but skipped when torch/transformers or the
weights are unavailable (offline CI) — Stage A performs the CHECK ONLY, no inference.
"""

import numpy as np
import pytest

from seed_world.encoder_guard import (
    COMMITTED_ENCODER_PARAM_SHA256,
    EncoderIntegrityError,
    compute_param_sha256,
    verify_encoder_frozen,
)


class _FakeTensor:
    """Minimal stand-in exposing the surface ``compute_param_sha256`` touches."""

    def __init__(self, arr, requires_grad=False):
        self._arr = np.asarray(arr, dtype=np.float32)
        self.requires_grad = requires_grad

    def detach(self):
        return self

    def cpu(self):
        return self

    def numpy(self):
        return self._arr


class _FakeModel:
    def __init__(self, params):
        self._params = list(params)

    def parameters(self):
        return iter(self._params)


def test_param_hash_is_deterministic_and_order_sensitive():
    p1 = _FakeTensor([1.0, 2.0, 3.0])
    p2 = _FakeTensor([4.0, 5.0])
    a = compute_param_sha256(_FakeModel([p1, p2]))
    b = compute_param_sha256(_FakeModel([p1, p2]))
    assert a == b                       # deterministic
    c = compute_param_sha256(_FakeModel([p2, p1]))
    assert c != a                       # order matters (as in v0.1)


def test_param_hash_refuses_trainable_parameters():
    trainable = _FakeTensor([1.0], requires_grad=True)
    with pytest.raises(EncoderIntegrityError):
        compute_param_sha256(_FakeModel([trainable]))


def test_empty_model_is_rejected():
    with pytest.raises(EncoderIntegrityError):
        compute_param_sha256(_FakeModel([]))


def test_committed_checksum_is_the_v0_1_value():
    assert COMMITTED_ENCODER_PARAM_SHA256 == (
        "00d67c46744d443a117fb5fd8ddbd2fef3b9430862a1b6ddb4f65bb5952409a4")


@pytest.mark.slow
def test_real_frozen_weights_match_committed_checksum():
    pytest.importorskip("torch")
    pytest.importorskip("transformers")
    try:
        record = verify_encoder_frozen()
    except EncoderIntegrityError:
        raise  # a genuine drift must fail loudly, not be skipped
    except Exception as exc:  # offline / weights unavailable — cannot check here
        pytest.skip(f"frozen encoder weights unavailable: {exc}")
    assert record["param_sha256"] == COMMITTED_ENCODER_PARAM_SHA256
    assert record["match"] == "true"
