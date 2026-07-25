"""Morphology manifest: deterministic serialization + SHA-256 (contract §10).

Serializes a :class:`~seed_world.morphology.MorphologyConfig` into the v0.1 manifest idiom
so artifacts stay legible across versions:

    from seed_world.provenance import sha256_of
    M = load_manifest("v0_2/manifests/morphology_manifest.json")
    assert sha256_of(M["content"]) == M["manifest_sha256"]

Every manifest is a JSON object with a ``content`` payload and a ``manifest_sha256``
computed over that payload's canonical serialization (:func:`sha256_of`). Provenance
(timestamp, source commit) is recorded but EXCLUDED from the hash, so deterministic
regeneration reproduces the digest. Verification is an ``assert`` that fails loudly.

Scope (Stage A): BODY / SENSOR fields only — the morphology's parameters, derived values,
and perception constants (contract §10). This is NOT a general experiment-manifest schema,
and it deliberately does NOT include the encoder weight checksum: encoder integrity is a
separate artifact (``seed_world.encoder_guard``). The hash makes any change of body or
sensors visible as a change of experimental condition (contract §10, §12).
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, Optional

from seed_world.morphology import MorphologyConfig
from seed_world.provenance import HASH_DECIMALS, sha256_of

MANIFEST_VERSION: str = "1.0"
SCHEMA: str = "morphology_manifest"
SCHEMA_VERSION: str = "morphology-manifest-1.0"


def _round_floats(obj: Any) -> Any:
    """Recursively round every float to the canonical precision (deterministic hashing).

    Matches v0.1's fixed-precision rounding of hashed content so the digest is stable
    across platforms whose float formatting differs in the last ULPs. Booleans (a subclass
    of int) are preserved; ints are left as-is.
    """
    if isinstance(obj, bool):
        return obj
    if isinstance(obj, float):
        return round(obj, HASH_DECIMALS)
    if isinstance(obj, dict):
        return {k: _round_floats(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_round_floats(v) for v in obj]
    return obj


def build_morphology_content(morphology: MorphologyConfig) -> Dict[str, Any]:
    """The deterministic, hashable manifest content for a morphology (body/sensor only)."""
    return {
        "manifest_version": MANIFEST_VERSION,
        "schema": SCHEMA,
        "schema_version": SCHEMA_VERSION,
        "is_primary": bool(morphology.is_primary),
        "morphology": _round_floats(morphology.manifest_fields()),
        "note": "Body/sensor morphology only (contract §10). Encoder-weight integrity is a "
                "separate artifact (seed_world.encoder_guard); no experiment schema here.",
    }


def build_morphology_manifest(morphology: MorphologyConfig, *,
                              source_commit: str = "UNRECORDED",
                              creation_timestamp: str = "UNRECORDED") -> Dict[str, Any]:
    """Assemble the morphology manifest: ``{content, manifest_sha256, provenance}``.

    ``manifest_sha256`` covers the deterministic ``content`` only; provenance is excluded
    so regeneration reproduces the hash (contract §10, v0.1 idiom).
    """
    content = build_morphology_content(morphology)
    return {
        "content": content,
        "manifest_sha256": sha256_of(content),
        "provenance": {
            "source_commit": source_commit,
            "creation_timestamp": creation_timestamp,
            "note": "provenance is EXCLUDED from manifest_sha256 (content only) so "
                    "deterministic regeneration reproduces the hash.",
        },
    }


def verify_manifest(manifest: Dict[str, Any]) -> str:
    """Assert the manifest's ``manifest_sha256`` matches ``sha256_of(content)``; return it.

    Fails loudly (``AssertionError``) on mismatch — never a warning (contract §12,
    Provenance / inherited v0.1 verification pattern).
    """
    content = manifest["content"]
    expected = manifest["manifest_sha256"]
    actual = sha256_of(content)
    assert actual == expected, (
        f"morphology manifest hash mismatch: content hashes to {actual}, "
        f"manifest records {expected}")
    return actual


def write_manifest(manifest: Dict[str, Any], path: str) -> str:
    """Write a manifest to ``path`` (pretty JSON) and return the path."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=1)
    return path


def load_manifest(path: str) -> Dict[str, Any]:
    """Load a manifest JSON object from ``path``."""
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


# ---------------------------------------------------------------------------
# Replay provenance (contract §10, §12): every replay carries + verifies the hash.
#
# Stage A has no moving world and no replay pipeline, but the provenance invariant — a
# replay records the morphology-manifest hash and verifies it BEFORE use — is demonstrable
# now with these minimal helpers, so the contract can be tested rather than deferred.
# ---------------------------------------------------------------------------

def replay_header(morphology: MorphologyConfig, manifest: Dict[str, Any]) -> Dict[str, Any]:
    """The minimum morphology provenance a replay header must record (contract §10).

    Includes the morphology-manifest SHA-256 plus the body/sensor identity fields a reader
    needs to know which body produced the replay. ``verify_replay_header`` must pass before
    a consumer trusts the replay.
    """
    return {
        "manifest_version": MANIFEST_VERSION,
        "morphology_manifest_sha256": manifest["manifest_sha256"],
        "diameter": float(morphology.diameter),
        "radius": float(morphology.radius),
        "interocular_ratio": float(morphology.interocular_ratio),
        "interocular_distance": float(morphology.interocular_distance),
        "eye_axis_offset_deg": float(morphology.eye_axis_offset_deg),
        "eye_fov_deg": float(morphology.eye_fov_deg),
        "n_rays_per_eye": int(morphology.n_rays_per_eye),
        "sampling": "bin_center",
        "left_right_order": ["left", "right"],
    }


def verify_replay_header(header: Dict[str, Any], manifest: Dict[str, Any]) -> None:
    """Assert a replay header's morphology-manifest hash matches — BEFORE use (contract §12).

    Two checks, both failing loudly: the manifest itself is internally consistent
    (``verify_manifest``), and the header's recorded hash equals the manifest's hash. A
    consumer calls this before trusting any replay produced under that morphology.
    """
    verify_manifest(manifest)
    recorded = header["morphology_manifest_sha256"]
    expected = manifest["manifest_sha256"]
    assert recorded == expected, (
        f"replay morphology-manifest hash mismatch: header records {recorded}, "
        f"manifest is {expected} — the replay was produced under a different body/sensor.")


__all__ = [
    "MANIFEST_VERSION", "SCHEMA", "SCHEMA_VERSION",
    "build_morphology_content", "build_morphology_manifest",
    "verify_manifest", "write_manifest", "load_manifest",
    "replay_header", "verify_replay_header",
]


if __name__ == "__main__":  # pragma: no cover - manual regeneration tool
    import datetime
    import subprocess

    from seed_world.morphology import PRIMARY_MORPHOLOGY

    _here = os.path.dirname(os.path.abspath(__file__))
    _out = os.path.join(os.path.dirname(_here), "manifests", "morphology_manifest.json")
    try:
        _commit = subprocess.check_output(["git", "rev-parse", "HEAD"]).decode().strip()
    except Exception:
        _commit = "UNRECORDED"
    _ts = datetime.datetime.now(datetime.timezone.utc).isoformat()
    _manifest = build_morphology_manifest(
        PRIMARY_MORPHOLOGY, source_commit=_commit, creation_timestamp=_ts)
    verify_manifest(_manifest)
    _path = write_manifest(_manifest, _out)
    print("morphology_manifest ->", _path)
    print("manifest_sha256     ->", _manifest["manifest_sha256"])
