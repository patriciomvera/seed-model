"""Deterministic serialization + hashing — the one shared provenance helper (v0.2).

This mirrors the v0.1 idiom exactly (``seed_model.confirmatory.canonical_json`` /
``sha256_of``) so artifacts stay legible across versions:

    from v0_4.reference.provenance import sha256_of
    M = load_manifest("v0_2/manifests/morphology_manifest.json")
    assert sha256_of(M["content"]) == M["manifest_sha256"]

There is exactly ONE hashing helper in v0.2. No other module writes a second one; every
manifest, replay header, and content hash routes through :func:`sha256_of` over the
canonical serialization produced by :func:`canonical_json`. Verification everywhere is an
``assert`` that fails loudly, never a warning.

Why a ``provenance`` module and not ``confirmatory``: v0.2 Stage A has no confirmatory
pipeline (that is a much later phase). Naming the home ``confirmatory`` would mislead. The
*helper names* and the *canonical serialization* are what must match v0.1, and they do.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

# Fixed rounding precision for canonical geometry/pose fields, matching v0.1's
# ``confirmatory._HASH_DECIMALS``. Rounding at serialization keeps a hash stable across
# platforms whose float formatting differs in the last ULPs.
HASH_DECIMALS: int = 9


def canonical_json(obj: Any) -> str:
    """Deterministic JSON (sorted keys, no spaces, ASCII) — the hashing input.

    Identical convention to v0.1: ``json.dumps(obj, sort_keys=True,
    separators=(",", ":"), ensure_ascii=True)``. Two objects that differ only by key
    order or whitespace serialize identically and therefore hash identically.
    """
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def sha256_of(obj: Any) -> str:
    """SHA-256 hex digest of the canonical serialization of ``obj``."""
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def round_field(value: float) -> float:
    """Round a float to the canonical precision used in hashed content."""
    return round(float(value), HASH_DECIMALS)


__all__ = ["HASH_DECIMALS", "canonical_json", "sha256_of", "round_field"]
