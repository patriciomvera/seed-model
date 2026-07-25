"""Contract §12 — Configuration invariants.

The authoritative :class:`MorphologyConfig` validates its primary parameters and pins the
primary morphology; both eyes share every sensor convention through the single config.
"""

import math

import pytest

from seed_world.morphology import (
    MorphologyConfig,
    PRIMARY_MORPHOLOGY,
    PRIMARY_N_RAYS_PER_EYE,
    parity_matched_ray_count,
)


def test_diameter_must_be_positive():
    MorphologyConfig(diameter=0.5)  # ok
    for bad in (0.0, -1.0):
        with pytest.raises(ValueError):
            MorphologyConfig(diameter=bad)


def test_interocular_ratio_bounds():
    for good in (0.25, 0.5, 0.75, 1.0):
        MorphologyConfig(interocular_ratio=good)
    for bad in (-0.01, 1.01, 2.0):
        with pytest.raises(ValueError):
            MorphologyConfig(interocular_ratio=bad)


def test_ratio_zero_only_for_tagged_colocated_control():
    # 0 is rejected as the primary/anterior-arc morphology ...
    with pytest.raises(ValueError):
        MorphologyConfig(interocular_ratio=0.0)
    with pytest.raises(ValueError):
        MorphologyConfig(interocular_ratio=0.0, eye_placement="anterior_arc")
    # ... and permitted only for the explicitly tagged co-located control.
    cfg = MorphologyConfig(interocular_ratio=0.0, eye_placement="colocated")
    assert cfg.eye_placement == "colocated"
    # A nonzero separation is not co-located.
    with pytest.raises(ValueError):
        MorphologyConfig(interocular_ratio=0.5, eye_placement="colocated")


def test_primary_value_is_exactly_half():
    assert PRIMARY_MORPHOLOGY.interocular_ratio == 0.5
    assert PRIMARY_MORPHOLOGY.is_primary


def test_both_eyes_share_fov_resolution_range_sentinel_sampling():
    m = PRIMARY_MORPHOLOGY
    left, right = m.eyes()
    # A single config drives both eyes: FOV, ray count, range, sentinel, and sampling are
    # not per-eye and cannot diverge.
    assert m.eye_fov_deg == 120.0
    assert m.no_hit_value == m.max_range
    # The two eyes are mirror-symmetric specs of one config (same |axis offset|, |lateral|).
    assert left.axis_offset_rad == pytest.approx(-right.axis_offset_rad)
    assert left.lateral == pytest.approx(-right.lateral)
    assert left.forward == pytest.approx(right.forward)


def test_primary_uses_exactly_77_rays():
    assert PRIMARY_MORPHOLOGY.n_rays_per_eye == PRIMARY_N_RAYS_PER_EYE == 77
    # And the count is the v0.1 angular-parity value (100/64 = 1.5625 deg/ray over 120 deg).
    assert parity_matched_ray_count(120.0) == 77


def test_n_rays_must_be_positive():
    with pytest.raises(ValueError):
        MorphologyConfig(n_rays_per_eye=0)


def test_ray_resolution_matches_v0_1_within_quarter_percent():
    m = PRIMARY_MORPHOLOGY
    assert m.ray_resolution_deg == pytest.approx(120.0 / 77.0)
    assert abs(m.ray_resolution_deviation_from_v0_1) < 0.003  # ~0.26%


def test_primary_axis_offset_is_thirty_degrees():
    assert PRIMARY_MORPHOLOGY.eye_axis_offset_deg == pytest.approx(30.0, abs=1e-9)
    assert PRIMARY_MORPHOLOGY.eye_axis_offset_rad == pytest.approx(math.radians(30.0))
