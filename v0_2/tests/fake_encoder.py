"""A deterministic stand-in for the frozen encoder, for fast structural tests only.

It is a **fake**, and it is labelled as one everywhere it appears: ``is_reference_geometry``
is ``False``, and no test that uses it claims real-encoder coverage. The real guarded
``DINOv2Encoder`` — which verifies the committed ``param_sha256`` before any inference — is
exercised by the smoke test instead. Nothing here downloads or substitutes weights.

The projection is a fixed-seed linear map of the flattened strip, so it is exactly
reproducible in-process and across processes, which is what the latent-cache and pairing
tests need.
"""

from __future__ import annotations

import numpy as np

STRIP_SHAPE = (64, 224)


class FakeEncoder:
    """Deterministic 384-d projection of a horizon strip (tests only, never a result)."""

    embedding_dim = 384
    is_reference_geometry = False
    frozen = True

    def __init__(self, seed: int = 7):
        rng = np.random.default_rng(seed)
        n = STRIP_SHAPE[0] * STRIP_SHAPE[1]
        self._w = (rng.normal(size=(n, self.embedding_dim)) * 0.01).astype(np.float32)

    def encode(self, image: np.ndarray) -> np.ndarray:
        v = np.asarray(image, dtype=np.float32).reshape(-1)
        return (v @ self._w).astype(np.float32)


__all__ = ["FakeEncoder", "STRIP_SHAPE"]
