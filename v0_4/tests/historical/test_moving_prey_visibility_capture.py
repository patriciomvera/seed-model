"""Focused EXP-005 checks for inherited ray perception and frontal mouth geometry."""
import math

import numpy as np

from v0_4.reference.instinct import read_local_field
from v0_4.reference.moving_prey import (MovingPrey, MovingPreyConfig, MovingPreyState,
                                    mouth_center, observe, swept_mouth_contact)
from v0_4.reference.pose import BodyPose
from v0_4.reference.geometry import World, square
from v0_4.reference.lifecycle import birth
from v0_4.reference.static_foraging import StaticForagingConfig


def scene(prey, world=None):
    world = World(12.0, 10.0) if world is None else world
    return MovingPreyConfig(world, (prey,), StaticForagingConfig(world, ()), True)


def observation_for(prey, pose, world=None):
    config = scene(prey, world)
    state = MovingPreyState(birth(pose), config.prey)
    return observe(state, config).ray_profiles


def empty_observation(pose, world=None):
    world = World(12.0, 10.0) if world is None else world
    config = MovingPreyConfig(world, (), StaticForagingConfig(world, ()), True)
    return observe(MovingPreyState(birth(pose), ()), config).ray_profiles


def test_small_prey_uses_ordered_rays_and_becomes_a_compact_candidate():
    prey = MovingPrey("prey", (3.25, 5.0), 0.75, 0.0, 1, 0.05, 0.25)
    profiles = observation_for(prey, BodyPose(2.0, 5.0, 0.0))
    compact, _obstacle, _segments = read_local_field(profiles)
    assert len(profiles) == 2
    assert compact is not None


def test_prey_outside_field_or_behind_an_obstacle_adds_no_ray_signal():
    behind = MovingPrey("prey", (0.25, 5.0), 0.75, 0.0, 1, 0.05, 0.25)
    pose = BodyPose(2.0, 5.0, 0.0)
    assert all(np.array_equal(a, b) for a, b in zip(observation_for(behind, pose), empty_observation(pose)))
    blocked = MovingPrey("prey", (5.25, 5.0), 0.75, 0.0, 1, 0.05, 0.25)
    world = World(12.0, 10.0, (square((3.5, 5.0), 0.8, kind="inert_obstacle"),))
    assert all(np.array_equal(a, b) for a, b in zip(observation_for(blocked, pose, world), empty_observation(pose, world)))


def test_mouth_is_frontal_and_rejects_side_or_rear_body_contact():
    pose = BodyPose(2.0, 2.0, 0.0)
    assert mouth_center(pose) == (2.5, 2.0)
    assert swept_mouth_contact(pose, pose, (2.65, 2.0), (2.65, 2.0), 0.05)
    assert not swept_mouth_contact(pose, pose, (2.0, 2.45), (2.0, 2.45), 0.05)
    assert not swept_mouth_contact(pose, pose, (1.55, 2.0), (1.55, 2.0), 0.05)


def test_swept_contact_detects_crossing_and_is_boolean_per_prey():
    start = BodyPose(1.0, 5.0, 0.0)
    end = BodyPose(2.0, 5.0, 0.0)
    assert swept_mouth_contact(start, end, (2.0, 5.3), (2.0, 4.7), 0.05)
    assert isinstance(swept_mouth_contact(start, end, (2.0, 5.3), (2.0, 4.7), 0.05), bool)
