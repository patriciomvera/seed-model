"""Minimal, version-owned reproducible RNG utilities."""

from __future__ import annotations

import hashlib
from typing import Any

import numpy as np

NAMESPACE = "seed-model-v0.3-foundation"


def derive_seed(domain: str, *parts: Any) -> int:
    """Derive a stable 64-bit seed from a declared domain and public values."""
    if not domain:
        raise ValueError("an RNG domain is required")
    payload = "|".join([NAMESPACE, domain, *(str(part) for part in parts)])
    return int.from_bytes(hashlib.sha256(payload.encode("utf-8")).digest()[:8], "big")


def rng(domain: str, *parts: Any) -> np.random.Generator:
    """Create an independent NumPy generator for one declared domain."""
    return np.random.default_rng(derive_seed(domain, *parts))
