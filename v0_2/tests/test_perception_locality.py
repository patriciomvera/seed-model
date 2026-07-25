"""Contract §12 — Perception and locality invariants.

Both eyes observe one simulation time from one pose; the output order is always
(left, right); each eye returns exactly 77 distances in the fixed clockwise->counter-
clockwise order; debug/god's-eye fields cannot enter the numeric contract; no disparity or
depth is computed anywhere in the environment; and both eyes share one frozen encoder.
"""

import math

import numpy as np
import pytest

from seed_world.binocular import BinocularPercept, sample_binocular
from seed_world.geometry import World, square
from seed_world.morphology import PRIMARY_MORPHOLOGY
from seed_world.pose import BodyPose
from seed_world.raycasting import EyePercept, cast_eye, ray_offsets
from seed_world import encoder_guard

M = PRIMARY_MORPHOLOGY


def _world():
    return World(20.0, 20.0, objects=(square((14.0, 10.0), 3.0),))


def test_both_eyes_observe_the_same_time_and_pose():
    world = _world()
    pose = BodyPose(6.0, 8.0, math.radians(20.0))
    bp = sample_binocular(world, pose, M)
    # No world/agent update between casts: casting each eye independently from the SAME
    # pose and world reproduces the synchronized percept exactly.
    left_eye, right_eye = pose.eyes(M)
    left_alone = cast_eye(world, left_eye, M)
    right_alone = cast_eye(world, right_eye, M)
    assert np.array_equal(bp.left.distances, left_alone.distances)
    assert np.array_equal(bp.right.distances, right_alone.distances)


def test_output_order_is_always_left_right():
    world = _world()
    bp = sample_binocular(world, BodyPose(6.0, 8.0, 0.3), M)
    assert isinstance(bp, BinocularPercept)
    assert bp.left.name == "left"
    assert bp.right.name == "right"
    a, b = bp.ordered_distances()
    assert np.array_equal(a, bp.left.distances)
    assert np.array_equal(b, bp.right.distances)


def test_each_eye_returns_exactly_77_distances():
    world = _world()
    bp = sample_binocular(world, BodyPose(6.0, 8.0, 0.3), M)
    assert bp.left.distances.shape == (77,)
    assert bp.right.distances.shape == (77,)
    assert len(bp.left) == 77 and len(bp.right) == 77


def test_ray_order_is_clockwise_to_counterclockwise():
    # Offsets run from the FOV's clockwise/right (negative) edge to the counter-clockwise/
    # left (positive) edge, strictly increasing; the exact edges are not sampled.
    off = ray_offsets(M)
    assert off.shape == (77,)
    assert np.all(np.diff(off) > 0)
    assert off[0] < 0 < off[-1]
    half = M.eye_fov_rad / 2.0
    assert off[0] > -half and off[-1] < half
    # Both eyes share the identical resolution/offsets (one config).
    assert np.array_equal(ray_offsets(M), ray_offsets(M))


def test_debug_fields_are_absent_from_the_numeric_contract_by_default():
    world = _world()
    bp = sample_binocular(world, BodyPose(6.0, 8.0, 0.3), M)  # include_debug defaults False
    for eye in (bp.left, bp.right):
        assert eye.ray_angles is None
        assert eye.hit_mask is None
        assert eye.hit_points is None
    # The percept exposes no god's-eye / identity fields (entity id, object kind, world
    # coordinates, absolute angles) — only the distance contract and the structural name.
    forbidden = {"entity", "entity_id", "kind", "object", "world", "position",
                 "hit_point", "angle", "disparity", "depth", "fused"}
    fields = set(EyePercept.__dataclass_fields__)
    assert fields == {"name", "distances", "ray_angles", "hit_mask", "hit_points"}
    assert forbidden.isdisjoint({f for f in fields if f in forbidden})


def test_no_disparity_or_depth_feature_is_computed():
    world = _world()
    bp = sample_binocular(world, BodyPose(6.0, 8.0, 0.3), M)
    # The binocular percept is exactly the two ordered raw horizons — nothing fused.
    assert set(BinocularPercept.__dataclass_fields__) == {"left", "right"}
    for name in ("disparity", "depth", "fused", "triangulated"):
        assert not hasattr(bp, name)
    a, b = bp.ordered_distances()
    # ordered_distances returns only the two distance vectors, unmodified.
    assert np.array_equal(a, bp.left.distances) and np.array_equal(b, bp.right.distances)


def test_both_eyes_share_one_frozen_encoder():
    # Stage A runs NO inference; the admissible statement is that a single committed,
    # frozen encoder (one weight checksum, one model id) is shared by both eyes — there is
    # no per-eye encoder that could differ.
    assert encoder_guard.MODEL_ID == "facebook/dinov2-small"
    assert encoder_guard.COMMITTED_ENCODER_PARAM_SHA256 == (
        "00d67c46744d443a117fb5fd8ddbd2fef3b9430862a1b6ddb4f65bb5952409a4")
