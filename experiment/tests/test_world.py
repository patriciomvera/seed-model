"""Basic geometry tests for seed_world.world.

These pin the perceptual contract: a ray aimed at a known wall returns the
expected distance, an object in front carves a localized dip into the distance
profile, and the no-hit sentinel behaves cleanly.
"""

import math

import numpy as np
import pytest

from seed_world.world import (
    Agent,
    Percept,
    Scene,
    Sensor,
    World,
    equilateral_triangle,
    perceive,
    square,
)

TOL = 1e-9


def test_single_ray_hits_far_wall_at_expected_distance():
    """n_rays=1 casts one ray along the heading; distance to the +x wall is exact."""
    world = World(width=10.0, height=10.0)  # empty box
    agent = Agent(x=3.0, y=5.0, heading=0.0)  # facing +x
    sensor = Sensor(fov_deg=100.0, n_rays=1, max_range=100.0)

    p = perceive(world, agent, sensor)

    assert len(p) == 1
    # East wall is at x = 10, agent at x = 3 -> distance 7.
    assert p.distances[0] == pytest.approx(7.0, abs=TOL)
    assert bool(p.hit_mask[0]) is True
    # Bin-center with n_rays=1 -> ray exactly along heading.
    assert p.ray_angles[0] == pytest.approx(0.0, abs=TOL)
    assert p.hit_points[0] == pytest.approx((10.0, 5.0), abs=1e-9)


def test_four_cardinal_walls():
    """Facing each wall in turn returns the correct axis-aligned distance."""
    world = World(width=8.0, height=6.0)
    sensor = Sensor(n_rays=1, max_range=100.0)
    x, y = 2.0, 1.5
    cases = {
        0.0: world.width - x,             # +x -> east wall
        math.pi / 2: world.height - y,    # +y -> north wall
        math.pi: x,                       # -x -> west wall
        -math.pi / 2: y,                  # -y -> south wall
    }
    for heading, expected in cases.items():
        p = perceive(world, Agent(x=x, y=y, heading=heading), sensor)
        assert p.distances[0] == pytest.approx(expected, abs=1e-9)


def test_object_in_front_produces_localized_dip():
    """A square dead ahead pulls the central rays in below the wall-distance edges."""
    world = World(width=30.0, height=20.0,
                  objects=(square(center=(20.0, 10.0), size=4.0),))
    agent = Agent(x=5.0, y=10.0, heading=0.0)  # facing +x, straight at the square
    # Narrow FOV so every ray reaches the far (east) wall unless the square
    # blocks it -- makes the object's dip unambiguous against the wall baseline.
    sensor = Sensor(fov_deg=40.0, n_rays=64, max_range=100.0)

    p = perceive(world, agent, sensor)
    d = p.distances

    # Center rays hit the square's near face at x = 18 (distance 13 head-on).
    # With even n_rays no ray is exactly on the heading, so the most head-on ray
    # sits ~0.78 deg off and reads 13 / cos(0.78 deg) ~= 13.0012 -- allow for it.
    center = len(d) // 2
    assert d[center] == pytest.approx(13.0, abs=0.02)
    assert d.min() == pytest.approx(13.0, abs=0.02)

    # Edge rays miss the square and travel farther (to a wall).
    assert d[0] > d[center] + 1.0
    assert d[-1] > d[center] + 1.0

    # The dip is localized: the global minimum is near the center, and the
    # minimum is clearly shallower than the median (which is dominated by walls).
    argmin = int(np.argmin(d))
    assert abs(argmin - center) <= 6
    assert d.min() < np.median(d) - 1.0

    # Every ray hit something in this closed world.
    assert p.hit_mask.all()


def test_no_hit_sentinel_when_range_too_short():
    """With max_range smaller than the world, rays miss and are filled cleanly."""
    world = World(width=100.0, height=100.0)
    agent = Agent(x=50.0, y=50.0, heading=0.0)
    # Nearest wall is 50 units away; cap range at 5 so nothing is reachable.
    sensor = Sensor(n_rays=16, max_range=5.0)

    p = perceive(world, agent, sensor)

    assert not p.hit_mask.any()
    # no_hit_value defaults to max_range.
    assert np.allclose(p.distances, 5.0)


def test_no_hit_value_is_configurable():
    world = World(width=100.0, height=100.0)
    agent = Agent(x=50.0, y=50.0, heading=0.0)
    sensor = Sensor(n_rays=8, max_range=5.0, no_hit_value=-1.0)

    p = perceive(world, agent, sensor)

    assert not p.hit_mask.any()
    assert np.allclose(p.distances, -1.0)


def test_ray_offsets_are_bin_centered_and_symmetric():
    sensor = Sensor(fov_deg=90.0, n_rays=4)
    offs = sensor.ray_offsets()

    # Symmetric about heading.
    assert offs == pytest.approx(-offs[::-1], abs=TOL)
    # Bin centers span (-45, +45) deg but never touch the exact edges.
    assert offs.min() > -math.radians(45.0)
    assert offs.max() < math.radians(45.0)
    # Ordered right (negative) -> left (positive).
    assert np.all(np.diff(offs) > 0)


def test_distances_shape_matches_n_rays():
    world = World(width=10.0, height=10.0)
    agent = Agent(x=5.0, y=5.0, heading=0.3)
    for n in (1, 7, 64, 128):
        p = perceive(world, agent, Sensor(n_rays=n))
        assert p.distances.shape == (n,)
        assert p.ray_angles.shape == (n,)
        assert p.hit_points.shape == (n, 2)


def test_perception_is_deterministic():
    world = World(width=15.0, height=15.0,
                  objects=(square(center=(10.0, 10.0), size=3.0),))
    agent = Agent(x=4.0, y=4.0, heading=math.radians(35.0))
    sensor = Sensor()
    p1 = perceive(world, agent, sensor)
    p2 = perceive(world, agent, sensor)
    assert np.array_equal(p1.distances, p2.distances)


def test_heading_rotation_changes_the_horizon():
    """Rotating the agent changes which surfaces the rays strike."""
    world = World(width=20.0, height=20.0,
                  objects=(square(center=(15.0, 10.0), size=3.0),))
    agent = Agent(x=10.0, y=10.0, heading=0.0)
    sensor = Sensor()

    facing = perceive(world, agent, sensor)
    away = perceive(world, agent.turned(math.pi), sensor)

    # Different views; turning away from the square should not be identical.
    assert not np.array_equal(facing.distances, away.distances)


def test_scene_split_and_spawn():
    world = World(width=10.0, height=10.0)
    start = Agent(x=2.0, y=2.0, heading=0.0)
    scene = Scene(name="held_out_A", world=world, agent_start=start, split="eval")

    assert scene.split == "eval"
    assert scene.spawn_agent() == start
    # Scene.perceive from the spawn pose matches a direct call.
    p_scene = scene.perceive(sensor=Sensor(n_rays=1, max_range=100.0))
    p_direct = perceive(world, start, Sensor(n_rays=1, max_range=100.0))
    assert np.array_equal(p_scene.distances, p_direct.distances)


def test_scene_rejects_bad_split():
    with pytest.raises(ValueError):
        Scene(name="x", world=World(10, 10), agent_start=Agent(1, 1), split="test")


def test_agent_cannot_leave_the_world():
    """moved_forward clamps to the world so the agent stays inside the plane."""
    world = World(width=10.0, height=10.0)
    agent = Agent(x=9.0, y=5.0, heading=0.0)  # near east wall, facing it
    moved = agent.moved_forward(100.0, world=world)
    assert world.contains(moved.x, moved.y)
    assert moved.x == pytest.approx(10.0, abs=TOL)
