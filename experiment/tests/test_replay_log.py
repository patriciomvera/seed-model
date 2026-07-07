"""Tests for seed_world.replay_log: the Python->JS replay contract (v0.1)."""

import json

import numpy as np
import pytest

from seed_world.perception import HorizonRenderer
from seed_world.replay_log import (
    REPLAY_SCHEMA_VERSION,
    build_replay,
    write_replay,
)
from seed_world.world import Agent, Sensor, World, perceive, square


def known_scene():
    world = World(width=20.0, height=20.0,
                  objects=(square((14.0, 10.0), 3.0, kind="square"),
                           square((6.0, 15.0), 2.0, kind="square")))
    sensor = Sensor(n_rays=32, fov_deg=90.0, max_range=100.0)
    renderer = HorizonRenderer(render_range=28.0)
    return world, sensor, renderer


def walk_steps(world, sensor, n):
    """A short deterministic walk producing (agent, distances) steps."""
    agent = Agent(x=6.0, y=8.0, heading=0.2)
    out = []
    for _ in range(n):
        out.append((agent, perceive(world, agent, sensor).distances))
        agent = agent.turned(0.1).moved_forward(0.4, world=world, margin=0.3)
    return out


# --------------------------------------------------------------------------

def test_emits_valid_parseable_json_with_header_and_steps():
    world, sensor, renderer = known_scene()
    doc = build_replay(world, sensor, renderer, walk_steps(world, sensor, 5))

    # Round-trips through JSON unchanged (no non-serializable leftovers).
    reparsed = json.loads(json.dumps(doc))
    assert reparsed == doc

    assert set(doc.keys()) == {"header", "steps"}
    header = doc["header"]
    for field in ("schema_version", "world", "sensor", "render",
                  "ray_ordering", "trajectory_source"):
        assert field in header
    assert header["schema_version"] == REPLAY_SCHEMA_VERSION
    assert header["trajectory_source"] == "random_walk"


def test_header_render_params_match_the_renderer():
    world, sensor, renderer = known_scene()
    doc = build_replay(world, sensor, renderer, walk_steps(world, sensor, 3))
    r = doc["header"]["render"]
    # All params JS needs to reproduce the strip identically must be present.
    for field in ("mapping", "render_range", "knee_frac", "min_thickness",
                  "min_opacity", "edge_softness", "height", "width"):
        assert field in r
    assert r["mapping"] == renderer.mapping
    assert r["render_range"] == pytest.approx(renderer.render_range)
    assert r["width"] == renderer.width


def test_sensor_header_fields():
    world, sensor, renderer = known_scene()
    doc = build_replay(world, sensor, renderer, walk_steps(world, sensor, 2))
    s = doc["header"]["sensor"]
    assert s == {"fov_deg": 90.0, "n_rays": 32, "max_range": 100.0,
                 "no_hit_value": 100.0}  # no_hit_value defaults to max_range


def test_step_count_matches_requested():
    world, sensor, renderer = known_scene()
    for n in (1, 7, 20):
        doc = build_replay(world, sensor, renderer, walk_steps(world, sensor, n))
        assert len(doc["steps"]) == n
        assert [st["step"] for st in doc["steps"]] == list(range(n))


def test_distances_length_equals_n_rays_every_step():
    world, sensor, renderer = known_scene()
    doc = build_replay(world, sensor, renderer, walk_steps(world, sensor, 15))
    for st in doc["steps"]:
        assert len(st["distances"]) == sensor.n_rays


def test_pose_fields_present():
    world, sensor, renderer = known_scene()
    doc = build_replay(world, sensor, renderer, walk_steps(world, sensor, 4))
    for st in doc["steps"]:
        assert set(st["pose"].keys()) == {"x", "y", "heading"}


def test_object_polygons_round_trip_into_header():
    world, sensor, renderer = known_scene()
    doc = build_replay(world, sensor, renderer, walk_steps(world, sensor, 2))
    hdr_objs = doc["header"]["world"]["objects"]
    assert len(hdr_objs) == len(world.objects)
    for hobj, wobj in zip(hdr_objs, world.objects):
        assert hobj["kind"] == wobj.kind
        got = [tuple(v) for v in hobj["vertices"]]
        want = [(float(x), float(y)) for (x, y) in wobj.vertices]
        assert got == pytest.approx(want)
    # World bounds round-trip too.
    assert doc["header"]["world"]["width"] == world.width
    assert doc["header"]["world"]["height"] == world.height


def test_ray_ordering_recorded_and_distances_not_reordered():
    world, sensor, renderer = known_scene()
    # Distinctive, monotonically increasing vector so any reversal is obvious.
    distances = np.arange(sensor.n_rays, dtype=float)
    agent = Agent(x=5.0, y=5.0, heading=0.0)
    doc = build_replay(world, sensor, renderer, [(agent, distances)])

    ordering = doc["header"]["ray_ordering"]
    assert ordering["convention"] == "right_cw_to_left_ccw"
    assert ordering["index_0"] == "agent_rightmost_ray"
    assert "MIRROR" in ordering["warning"].upper()

    # The writer must log distances exactly as given (index 0 stays index 0).
    logged = doc["steps"][0]["distances"]
    assert logged[0] == 0.0
    assert logged[-1] == float(sensor.n_rays - 1)
    assert logged == list(np.arange(sensor.n_rays, dtype=float))


def test_distances_rounded_to_three_decimals():
    world, sensor, renderer = known_scene()
    agent = Agent(x=5.0, y=5.0, heading=0.0)
    distances = np.full(sensor.n_rays, 1.23456789)
    doc = build_replay(world, sensor, renderer, [(agent, distances)],
                       distance_decimals=3)
    assert doc["steps"][0]["distances"][0] == 1.235


def test_wrong_distances_length_raises():
    world, sensor, renderer = known_scene()
    agent = Agent(x=5.0, y=5.0, heading=0.0)
    with pytest.raises(ValueError, match="n_rays"):
        build_replay(world, sensor, renderer, [(agent, np.zeros(sensor.n_rays - 1))])


def test_write_replay_produces_a_file(tmp_path):
    world, sensor, renderer = known_scene()
    out = tmp_path / "run.json"
    write_replay(str(out), world, sensor, renderer, walk_steps(world, sensor, 6))
    with open(out, encoding="utf-8") as fh:
        doc = json.load(fh)
    assert len(doc["steps"]) == 6
    assert doc["header"]["schema_version"] == REPLAY_SCHEMA_VERSION


def test_provenance_fields_present_and_default_null():
    # The three instinct-provenance header fields exist; unset -> null (honest
    # "unknown"), never fabricated. Per-step contract is unchanged.
    world, sensor, renderer = known_scene()
    doc = build_replay(world, sensor, renderer, walk_steps(world, sensor, 2))
    header = doc["header"]
    for field in ("instinct_version", "instinct_manifest_hash", "policy_source"):
        assert field in header
        assert header[field] is None


def test_provenance_fields_recorded_when_given():
    world, sensor, renderer = known_scene()
    doc = build_replay(
        world, sensor, renderer, walk_steps(world, sensor, 2),
        instinct_version="0.1", instinct_manifest_hash="deadbeef",
        policy_source="instinct.random_walk_with_surface_clearance")
    header = doc["header"]
    assert header["instinct_version"] == "0.1"
    assert header["instinct_manifest_hash"] == "deadbeef"
    assert header["policy_source"] == "instinct.random_walk_with_surface_clearance"
    # Still a valid, JSON-round-tripping document.
    assert json.loads(json.dumps(doc)) == doc
