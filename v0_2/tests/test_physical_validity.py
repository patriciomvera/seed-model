"""Contract §12 — Physical validity invariants.

The full disc stays inside the world and outside objects after every move; a point-valid
but body-intersecting spawn is rejected; contact tolerance is not a substitute for the body
radius; sliding never penetrates; the agent's own body is not a surface for its eyes; and
identical inputs reproduce identical poses and percepts.
"""

import math

import numpy as np
import pytest

from seed_world import collision as C
from seed_world.binocular import sample_binocular
from seed_world.geometry import World, square, equilateral_triangle
from seed_world.morphology import PRIMARY_MORPHOLOGY
from seed_world.pose import BodyPose

M = PRIMARY_MORPHOLOGY
R = M.radius  # 0.5

# Post-move physical invariant (contract §12): the whole disc stays inside the world and
# does not OVERLAP any surface — clearance >= r. This is distinct from spawn validity, which
# additionally demands the numerical standoff r + CONTACT_EPS. A move legitimately leaves the
# disc resting at the standoff (clearance ~ r + eps), so the no-overlap threshold is r.
_NO_OVERLAP_TOL = 1e-9


def _world():
    return World(20.0, 20.0, objects=(
        square((10.0, 10.0), 4.0, angle=0.3),
        equilateral_triangle((5.0, 15.0), 2.0, angle=1.0),
    ))


def _assert_no_overlap(world, pose):
    assert world.contains(pose.x, pose.y)
    assert not world.point_inside_any_object(pose.x, pose.y)
    assert C.min_surface_clearance(world, pose.x, pose.y) >= R - _NO_OVERLAP_TOL


def test_full_disc_stays_valid_after_every_move():
    world = _world()
    rng = np.random.default_rng(20260725)
    pose = BodyPose(3.0, 3.0, 0.0)
    assert C.is_valid_pose(world, pose, M)      # the SPAWN meets the strict r + eps guard
    for _ in range(400):
        pose = pose.turned(float(rng.uniform(-math.pi, math.pi)))
        dist = float(rng.uniform(0.0, 3.0))
        pose = C.swept_forward(world, pose, dist, M)
        # The complete disc remains inside the world and outside all solid objects.
        _assert_no_overlap(world, pose)


def test_spawn_valid_as_point_but_body_intersects_is_rejected():
    world = _world()
    # Center 0.3 from the left wall: valid for a POINT, but the r=0.5 disc pokes through.
    assert world.contains(0.3, 10.0)
    assert not world.point_inside_any_object(0.3, 10.0)
    assert not C.is_valid_center(world, 0.3, 10.0, R)
    # Center just outside the square as a point, but within r of its face: rejected.
    # Square side 4 centered at (10,10) (rotated) — a center 0.2 from a face intersects.
    near = 8.0 - 0.2  # just left of the (approx) left face at x~8 for the unrotated case
    # Use an axis-aligned square to make the face position exact.
    world2 = World(20.0, 20.0, objects=(square((10.0, 10.0), 4.0),))  # faces at x=8,12
    assert not world2.point_inside_any_object(near, 10.0)
    assert not C.is_valid_center(world2, near, 10.0, R)     # body radius crosses x=8
    assert C.is_valid_center(world2, 8.0 - R - 1e-3, 10.0, R)  # a hair further out: ok


def test_contact_tolerance_is_not_a_body_radius():
    world = World(20.0, 20.0)
    # The tolerance is many orders of magnitude below the radius.
    assert C.CONTACT_EPS < R * 1e-3
    # A center only CONTACT_EPS from a wall (but still ~r inside the body) is INVALID:
    # tolerance cannot stand in for the radius.
    assert not C.is_valid_center(world, C.CONTACT_EPS, 10.0, R)
    assert not C.is_valid_center(world, R * 0.5, 10.0, R)
    # Valid exactly when the center is at least r (+ eps) from every surface.
    assert C.is_valid_center(world, R + C.CONTACT_EPS, 10.0, R)


def test_sliding_never_penetrates_any_surface():
    world = _world()
    rng = np.random.default_rng(4242)
    # Drive the disc hard into walls, edges, vertices and corners; clearance must never
    # drop below the radius (a penetration).
    starts = [BodyPose(1.0, 1.0, 0.0), BodyPose(19.0, 19.0, 0.0),
              BodyPose(10.0, 3.0, math.pi / 2), BodyPose(18.0, 2.0, -0.5)]
    for start in starts:
        pose = start
        assert C.is_valid_pose(world, pose, M)   # every start is a strictly-valid spawn
        for _ in range(200):
            pose = pose.turned(float(rng.uniform(-math.pi, math.pi)))
            pose = C.swept_forward(world, pose, float(rng.uniform(0.0, 5.0)), M)
            # Never a penetration: the disc surface never crosses any wall, edge, or vertex.
            assert C.min_surface_clearance(world, pose.x, pose.y) >= R - _NO_OVERLAP_TOL


def test_own_body_is_not_a_surface_for_its_own_eyes():
    # An open world, body far from every wall: no ray may return a near-zero (self) hit.
    world = World(1000.0, 1000.0)
    pose = BodyPose(500.0, 500.0, 0.4)
    bp = sample_binocular(world, pose, M)
    ld, rd = bp.ordered_distances()
    # Nearest wall is ~500 away; the body radius is 0.5. If the body were a surface, some
    # ray would read ~r. Every distance must be far larger than the body.
    assert ld.min() > 100.0 and rd.min() > 100.0
    # And the world geometry simply has no representation of the agent disc.
    assert len(world.objects) == 0


def test_determinism_of_poses_and_percepts():
    world = _world()

    def run():
        rng = np.random.default_rng(999)
        pose = BodyPose(2.0, 2.0, 0.1)
        percepts = []
        for _ in range(50):
            pose = pose.turned(float(rng.uniform(-1.0, 1.0)))
            pose = C.swept_forward(world, pose, float(rng.uniform(0.0, 2.0)), M)
            bp = sample_binocular(world, pose, M)
            percepts.append((pose.x, pose.y, pose.heading, bp.left.distances.copy(),
                             bp.right.distances.copy()))
        return percepts

    a = run()
    b = run()
    for (ax, ay, ah, al, ar), (bx, by, bh, bl, br) in zip(a, b):
        assert (ax, ay, ah) == (bx, by, bh)
        assert np.array_equal(al, bl)
        assert np.array_equal(ar, br)
