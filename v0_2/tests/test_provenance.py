"""Contract §12 — Provenance invariants.

The derived morphology serializes deterministically; any change to a manifest-bearing field
changes the content hash; and a replay carries and verifies the morphology-manifest hash
before use. Mirrors the v0.1 manifest idiom (``{content, manifest_sha256, provenance}`` with
``sha256_of``).
"""

import os

import pytest

from seed_world.manifest import (
    build_morphology_manifest,
    load_manifest,
    replay_header,
    verify_manifest,
    verify_replay_header,
)
from seed_world.morphology import MorphologyConfig, PRIMARY_MORPHOLOGY
from seed_world.provenance import canonical_json, sha256_of

M = PRIMARY_MORPHOLOGY

_MANIFEST_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "manifests", "morphology_manifest.json")


def test_manifest_matches_v0_1_idiom():
    man = build_morphology_manifest(M)
    # M = load_manifest(...); assert sha256_of(M['content']) == M['manifest_sha256']
    assert sha256_of(man["content"]) == man["manifest_sha256"]
    verify_manifest(man)


def test_serialization_is_deterministic():
    a = build_morphology_manifest(M)
    b = build_morphology_manifest(M)
    assert a["manifest_sha256"] == b["manifest_sha256"]
    assert canonical_json(a["content"]) == canonical_json(b["content"])


def test_provenance_is_excluded_from_the_hash():
    a = build_morphology_manifest(M, source_commit="aaa", creation_timestamp="t1")
    b = build_morphology_manifest(M, source_commit="bbb", creation_timestamp="t2")
    # Different provenance, identical content hash (provenance is not hashed).
    assert a["manifest_sha256"] == b["manifest_sha256"]
    assert a["provenance"] != b["provenance"]


@pytest.mark.parametrize("cfg", [
    MorphologyConfig(diameter=2.0),
    MorphologyConfig(interocular_ratio=0.25),
    MorphologyConfig(interocular_ratio=0.75),
    MorphologyConfig(eye_fov_deg=100.0),
    MorphologyConfig(n_rays_per_eye=64),
    MorphologyConfig(max_range=500.0),
])
def test_any_morphology_field_change_changes_the_hash(cfg):
    base = build_morphology_manifest(M)["manifest_sha256"]
    changed = build_morphology_manifest(cfg)["manifest_sha256"]
    assert changed != base


def test_committed_manifest_on_disk_is_present_and_verifies():
    assert os.path.exists(_MANIFEST_PATH), "committed morphology manifest is missing"
    man = load_manifest(_MANIFEST_PATH)
    verify_manifest(man)
    # The committed manifest is the a-priori primary morphology.
    assert man["content"]["is_primary"] is True
    # And it matches a fresh build of the primary morphology.
    assert man["manifest_sha256"] == build_morphology_manifest(M)["manifest_sha256"]


def test_replay_carries_and_verifies_the_manifest_hash_before_use():
    man = build_morphology_manifest(M)
    header = replay_header(M, man)
    assert header["morphology_manifest_sha256"] == man["manifest_sha256"]
    # A matching header verifies (no exception).
    verify_replay_header(header, man)
    # A replay produced under a different body must fail loudly before use.
    other = build_morphology_manifest(MorphologyConfig(interocular_ratio=0.25))
    with pytest.raises(AssertionError):
        verify_replay_header(header, other)


def test_tampered_manifest_fails_loudly():
    man = build_morphology_manifest(M)
    man["content"]["morphology"]["diameter"] = 99.0  # tamper after hashing
    with pytest.raises(AssertionError):
        verify_manifest(man)
