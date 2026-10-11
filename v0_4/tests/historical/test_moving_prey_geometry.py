"""Focused deterministic checks for EXP-005 prey geometry and movement only."""
import math

import pytest

from v0_4.reference.geometry import World, equilateral_triangle
from v0_4.reference.moving_prey import MovingPrey, orbit_clearance


def prey(direction=1, phase=0.0):
    return MovingPrey("prey-0", (5.0, 3.5), 0.75, phase, direction, 0.05, 0.25)


def test_positions_follow_configured_orbit_for_both_directions():
    positive = prey(1, math.pi / 6)
    negative = prey(-1, math.pi / 6)
    assert positive.angular_speed == pytest.approx(0.05 / 0.75)
    assert math.dist(positive.position(17), positive.center) == pytest.approx(0.75)
    assert positive.position(1)[1] > positive.position(0)[1]
    assert negative.position(1)[1] < negative.position(0)[1]


def test_static_position_is_time_zero_position():
    moving = prey(1, 1.2)
    assert moving.position(0) == pytest.approx(moving.position(999, moving=False))


def test_reflection_matches_every_point_and_reverses_handedness():
    original = prey(1, 0.4)
    reflected = original.reflected(10.0)
    for step in (0, 1, 23, 1024):
        x, y = original.position(step)
        assert reflected.position(step) == pytest.approx((x, 10.0 - y))
    assert reflected.sign == -original.sign


def test_complete_orbits_clear_walls_and_inert_triangle():
    world = World(12.0, 10.0, (equilateral_triangle((4.0, 5.0), 0.45, kind="inert_triangle"),))
    assert orbit_clearance(prey(), world) > 0.0
    assert orbit_clearance(MovingPrey("prey-1", (6.0, 6.5), 0.75, 0.8, -1, 0.05, 0.25), world) > 0.0
