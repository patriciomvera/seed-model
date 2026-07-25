"""Layout tests — generation-time split, disc-valid spawns, hashed manifest (§6)."""

import pytest

from seed_world import collision as C
from seed_world.layouts import (
    BODY_RADIUS,
    build_layout_manifest,
    discovery_layout_ids,
    geometry_sha256,
    held_out_layout_ids,
    layout_spec_by_id,
)
from seed_world.provenance import sha256_of


def test_split_assigned_at_generation_time_with_counts():
    m = build_layout_manifest(n_discovery=8, n_heldout=4)
    disc = discovery_layout_ids(m)
    held = held_out_layout_ids(m)
    assert len(disc) == 8 and len(held) == 4
    assert set(disc).isdisjoint(held)
    # every layout carries exactly one assignment.
    for L in m["content"]["layouts"]:
        assert L["split"] in ("discovery", "held_out")


def test_manifest_verifies_deterministic_and_sensitive():
    a = build_layout_manifest(n_discovery=8, n_heldout=4)
    assert sha256_of(a["content"]) == a["manifest_sha256"]
    b = build_layout_manifest(n_discovery=8, n_heldout=4)
    assert a["manifest_sha256"] == b["manifest_sha256"]           # deterministic
    c = build_layout_manifest(n_discovery=6, n_heldout=4)
    assert c["manifest_sha256"] != a["manifest_sha256"]           # sensitive to counts


def test_spawns_are_full_disc_valid():
    m = build_layout_manifest(n_discovery=8, n_heldout=4)
    for L in m["content"]["layouts"]:
        spec = layout_spec_by_id(L["layout_id"])
        assert C.is_valid_center(spec.world, spec.spawn.x, spec.spawn.y, BODY_RADIUS)
        assert L["spawn_validity"]["disc_inside_world_and_clear"] is True


def test_geometry_regenerates_bit_stable():
    m = build_layout_manifest(n_discovery=8, n_heldout=4)
    for L in m["content"]["layouts"]:
        spec = layout_spec_by_id(L["layout_id"])
        assert geometry_sha256(spec.world) == L["geometry_sha256"]


def test_layouts_are_geometrically_unique():
    m = build_layout_manifest(n_discovery=8, n_heldout=4)
    hashes = [L["geometry_sha256"] for L in m["content"]["layouts"]]
    assert len(set(hashes)) == len(hashes)
