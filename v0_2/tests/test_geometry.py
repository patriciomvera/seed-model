"""Contract §12 — Geometry invariants.

Eye origins lie on the disc arc at the correct separation, are mirror-symmetric about the
heading, carry ±30° visual axes, and transform rigidly with the body under translation,
rotation, and scaling.
"""

import math

import numpy as np
import pytest

from seed_world.morphology import MorphologyConfig, PRIMARY_MORPHOLOGY
from seed_world.pose import BodyPose

TOL = 1e-9


def _origin_vec(pose, world_eye):
    return np.array([world_eye.origin[0] - pose.x, world_eye.origin[1] - pose.y])


@pytest.mark.parametrize("heading", [0.0, 0.3, 1.0, 2.5, -1.2, math.pi])
def test_eye_anchors_lie_on_the_disc_arc(heading):
    m = PRIMARY_MORPHOLOGY
    pose = BodyPose(7.0, 3.0, heading)
    left, right = pose.eyes(m)
    r = m.radius  # D/2
    assert np.linalg.norm(_origin_vec(pose, left)) == pytest.approx(r, abs=TOL)
    assert np.linalg.norm(_origin_vec(pose, right)) == pytest.approx(r, abs=TOL)


@pytest.mark.parametrize("heading", [0.0, 0.7, -2.0, math.pi / 3])
def test_interocular_distance_is_half_D(heading):
    m = PRIMARY_MORPHOLOGY
    pose = BodyPose(1.0, 1.0, heading)
    left, right = pose.eyes(m)
    sep = math.hypot(left.origin[0] - right.origin[0], left.origin[1] - right.origin[1])
    assert sep == pytest.approx(0.5 * m.diameter, abs=TOL)
    assert sep == pytest.approx(m.interocular_distance, abs=TOL)


@pytest.mark.parametrize("heading", [0.0, 0.9, -1.5, 2.2])
def test_eye_anchors_mirror_symmetric_about_heading(heading):
    m = PRIMARY_MORPHOLOGY
    pose = BodyPose(4.0, 5.0, heading)
    left, right = pose.eyes(m)
    hx, hy = pose.h
    vL = _origin_vec(pose, left)
    vR = _origin_vec(pose, right)
    # Reflect vL across the heading axis: v' = 2 (v·h) h - v. Should equal vR.
    dot = vL[0] * hx + vL[1] * hy
    reflected = np.array([2 * dot * hx - vL[0], 2 * dot * hy - vL[1]])
    assert reflected == pytest.approx(vR, abs=TOL)


@pytest.mark.parametrize("heading", [0.0, 0.4, -0.8, 3.0])
def test_primary_eye_axis_offsets_are_exactly_plus_minus_30(heading):
    m = PRIMARY_MORPHOLOGY
    pose = BodyPose(2.0, 2.0, heading)
    left, right = pose.eyes(m)
    assert left.axis_angle - heading == pytest.approx(math.radians(30.0), abs=TOL)
    assert right.axis_angle - heading == pytest.approx(math.radians(-30.0), abs=TOL)


def test_translation_moves_both_origins_identically():
    m = PRIMARY_MORPHOLOGY
    pose = BodyPose(3.0, 3.0, 0.6)
    moved = pose.translated(2.5, -1.5)
    l0, r0 = pose.eyes(m)
    l1, r1 = moved.eyes(m)
    for a, b in ((l0, l1), (r0, r1)):
        assert b.origin[0] - a.origin[0] == pytest.approx(2.5, abs=TOL)
        assert b.origin[1] - a.origin[1] == pytest.approx(-1.5, abs=TOL)
        # Axes unchanged by pure translation.
        assert b.axis_angle == pytest.approx(a.axis_angle, abs=TOL)


def test_rotation_rigidly_rotates_origins_and_axes_about_center():
    m = PRIMARY_MORPHOLOGY
    delta = 0.75
    pose = BodyPose(5.0, 5.0, 0.2)
    rotated = pose.turned(delta)
    for e0, e1 in zip(pose.eyes(m), rotated.eyes(m)):
        v0 = _origin_vec(pose, e0)
        v1 = _origin_vec(rotated, e1)
        # Distance from the center is preserved (rigid rotation, circular body).
        assert np.linalg.norm(v1) == pytest.approx(np.linalg.norm(v0), abs=TOL)
        # The origin vector rotates by exactly delta.
        c, s = math.cos(delta), math.sin(delta)
        expected = np.array([c * v0[0] - s * v0[1], s * v0[0] + c * v0[1]])
        assert v1 == pytest.approx(expected, abs=TOL)
        # The visual axis rotates by exactly delta.
        assert e1.axis_angle - e0.axis_angle == pytest.approx(delta, abs=TOL)


def test_changing_diameter_scales_lengths_but_not_angles():
    m1 = MorphologyConfig(diameter=1.0)
    m2 = MorphologyConfig(diameter=2.0)
    pose = BodyPose(6.0, 6.0, 0.5)
    l1, r1 = pose.eyes(m1)
    l2, r2 = pose.eyes(m2)
    sep1 = math.hypot(l1.origin[0] - r1.origin[0], l1.origin[1] - r1.origin[1])
    sep2 = math.hypot(l2.origin[0] - r2.origin[0], l2.origin[1] - r2.origin[1])
    # Separation and radius scale with D ...
    assert sep2 == pytest.approx(2.0 * sep1, abs=TOL)
    assert m2.radius == pytest.approx(2.0 * m1.radius, abs=TOL)
    # ... but no angle changes.
    assert m2.eye_axis_offset_deg == pytest.approx(m1.eye_axis_offset_deg, abs=TOL)
    assert l2.axis_angle == pytest.approx(l1.axis_angle, abs=TOL)
    assert (m2.binocular_overlap_interval_deg()
            == pytest.approx(m1.binocular_overlap_interval_deg(), abs=TOL))


def test_derived_fov_overlap_and_periphery_intervals():
    m = PRIMARY_MORPHOLOGY
    assert m.eye_fov_interval_deg("left") == pytest.approx((-30.0, 90.0), abs=1e-9)
    assert m.eye_fov_interval_deg("right") == pytest.approx((-90.0, 30.0), abs=1e-9)
    assert m.panorama_interval_deg() == pytest.approx((-90.0, 90.0), abs=1e-9)
    assert m.binocular_overlap_interval_deg() == pytest.approx((-30.0, 30.0), abs=1e-9)
    periph = m.monocular_periphery_intervals_deg()
    assert periph["left"] == pytest.approx((30.0, 90.0), abs=1e-9)
    assert periph["right"] == pytest.approx((-90.0, -30.0), abs=1e-9)
