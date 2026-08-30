"""The v0.2 survival ROM: what it reads, what it refuses, and what it decides.

These are engineering tests, not experiments. Every ray profile here is either produced by
the **real** raycaster against a hand-built world, or is a synthetic horizon built from
distances alone. No test anywhere in this file passes an object id, a ``kind`` label, a food
coordinate, a bearing to food or any other god-view quantity into the instinct, because
:func:`seed_world.phase3f_instinct.decide` has no parameter that would accept one.

The world fixtures are deliberately built here rather than drawn from a layout bank: a test
of a reflex arc should state the geometry it is testing in the test.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from seed_world import phase3f_energy_config as cfg
from seed_world import phase3f_instinct as INST
from seed_world import policy as POL
from seed_world.binocular import sample_binocular
from seed_world.geometry import Polygon, World
from seed_world.morphology import PRIMARY_MORPHOLOGY as MORPH
from seed_world.pose import BodyPose

N_RAYS = MORPH.n_rays_per_eye


# ---------------------------------------------------------------------------
# Fixtures: real raycasts against hand-built geometry.
# ---------------------------------------------------------------------------

def _regular_polygon(cx: float, cy: float, r: float, n: int = cfg.FOOD_N_VERTICES
                     ) -> Polygon:
    """A compact opaque polygon — the same shape class the food source uses.

    Its ``kind`` is the deliberately non-distinguishing ``"polygon"``, and no test reads it.
    """
    return Polygon(vertices=tuple(
        (cx + r * math.cos(2.0 * math.pi * k / n), cy + r * math.sin(2.0 * math.pi * k / n))
        for k in range(n)), kind=cfg.FOOD_KIND)


def _profiles(world: World, pose: BodyPose):
    """The ordered ``(left, right)`` raw distances — the only channel the ROM reads."""
    return sample_binocular(world, pose, MORPH).ordered_distances()


def _empty_room() -> World:
    return World(width=20.0, height=20.0, objects=())


def _room_with_polygon(distance_ahead: float, bearing_deg: float = 0.0,
                       radius: float = cfg.FOOD_RADIUS):
    """Agent at the room centre facing +x, one compact polygon ``distance_ahead`` away."""
    b = math.radians(bearing_deg)
    world = World(width=20.0, height=20.0,
                  objects=(_regular_polygon(10.0 + distance_ahead * math.cos(b),
                                            10.0 + distance_ahead * math.sin(b), radius),))
    return world, BodyPose(x=10.0, y=10.0, heading=0.0)


def _facing_wall(gap: float):
    """Agent ``gap`` world units from the +x wall, facing it. An extended surface."""
    return _empty_room(), BodyPose(x=20.0 - gap, y=10.0, heading=0.0)


def _flat_profiles(value: float):
    """A synthetic horizon with no discontinuity anywhere: nothing compact exists."""
    return (np.full(N_RAYS, float(value)), np.full(N_RAYS, float(value)))


def _synthetic_cue(bearing_deg: float, near: float = 4.0, far: float = 15.0,
                   half_width_deg: float = 8.0):
    """A synthetic compact patch centred at ``bearing_deg``, built from distances alone."""
    off = math.radians(INST.EYE_AXIS_OFFSET_DEG)
    out = []
    for axis in (+off, -off):
        bearings = INST.eye_bearings(N_RAYS, axis)
        d = np.full(N_RAYS, float(far))
        mask = np.abs(bearings - math.radians(bearing_deg)) <= math.radians(half_width_deg)
        d[mask] = float(near)
        out.append(d)
    return (out[0], out[1])


class _Recorder:
    """An RNG stand-in that records whether the instinct drew from it at all."""

    def __init__(self, seed: int = 0):
        self.rng = np.random.default_rng(seed)
        self.n_draws = 0

    def uniform(self, low, high):
        self.n_draws += 1
        return self.rng.uniform(low, high)


# ---------------------------------------------------------------------------
# 1. The historical random walk is untouched and still reproducible.
# ---------------------------------------------------------------------------

def test_historical_random_walk_remains_reproducible():
    """The inherited v0.1 walk is byte-identical: same parameters, same draw order."""
    assert (POL.MAX_TURN_DEG, POL.MIN_FORWARD, POL.MAX_FORWARD) == (20.0, 0.2, 0.6)
    a = [POL.random_walk_action(np.random.default_rng(11)) for _ in range(1)]
    rng = np.random.default_rng(11)
    turn = float(rng.uniform(-math.radians(20.0), math.radians(20.0)))
    forward = float(rng.uniform(0.2, 0.6))
    assert a[0] == (turn, forward), "the draw order (turn, then forward) must not move"
    # And the ROM re-exports exactly those constants rather than redefining them.
    assert (INST.MAX_TURN_DEG, INST.MIN_FORWARD, INST.MAX_FORWARD) == \
        (POL.MAX_TURN_DEG, POL.MIN_FORWARD, POL.MAX_FORWARD)


# ---------------------------------------------------------------------------
# 2. With no cue, the ROM reproduces the existing random-walk action stream exactly.
# ---------------------------------------------------------------------------

def test_no_cue_reproduces_the_exact_random_walk_stream():
    """A featureless horizon must leave the seeded walk bit-identical, draw for draw."""
    profiles = _flat_profiles(9.0)
    state = INST.new_state()
    rng_rom = np.random.default_rng(1234)
    rng_ref = np.random.default_rng(1234)
    for _ in range(64):
        d = INST.decide(rng=rng_rom, energy=0.75, ray_profiles=profiles, state=state)
        assert d.mode == INST.MODE_EXPLORE
        assert d.action == POL.random_walk_action(rng_ref)
        state = d.state


def test_a_visible_cue_does_not_consume_the_exploration_stream():
    """Only exploration draws. A directed rule must not perturb the seeded walk."""
    rec = _Recorder()
    profiles = _synthetic_cue(0.0)
    INST.decide(rng=rec, energy=0.75, ray_profiles=profiles, state=INST.new_state())
    assert rec.n_draws == 0

    rec2 = _Recorder()
    INST.decide(rng=rec2, energy=0.75, ray_profiles=_flat_profiles(9.0),
                state=INST.new_state())
    assert rec2.n_draws == 2, "exploration draws exactly turn then forward"


# ---------------------------------------------------------------------------
# 3 + 4 + 7. Compact polygon vs extended wall, from real raycasts, never from ids.
# ---------------------------------------------------------------------------

def test_compact_polygon_and_extended_wall_at_the_same_distance_decide_differently():
    """Same central surface distance, different geometry, different decision."""
    # A wall close enough to be an immediate obstacle.
    wall_world, wall_pose = _facing_wall(1.0)
    wall_profiles = _profiles(wall_world, wall_pose)
    wall_central = float(min(wall_profiles[0].min(), wall_profiles[1].min()))

    # A polygon whose nearest surface sits at the same distance ahead.
    poly_world, poly_pose = _room_with_polygon(cfg.FOOD_RADIUS + wall_central + 0.5)
    poly_profiles = _profiles(poly_world, poly_pose)
    poly_central = float(min(poly_profiles[0].min(), poly_profiles[1].min()))
    assert abs(poly_central - wall_central) < 0.35, "the fixtures must be comparable"

    wall = INST.decide(rng=np.random.default_rng(0), energy=0.75,
                       ray_profiles=wall_profiles, state=INST.new_state())
    poly = INST.decide(rng=np.random.default_rng(0), energy=0.75,
                       ray_profiles=poly_profiles, state=INST.new_state())
    assert wall.mode == INST.MODE_AVOID
    assert poly.mode == INST.MODE_APPROACH
    assert wall.action != poly.action


def test_the_rule_reads_raycast_distances_and_never_an_object_identity():
    """Identical distances decide identically, whatever the polygon's ``kind`` says."""
    world, pose = _room_with_polygon(6.0)
    profiles = _profiles(world, pose)

    relabelled = World(width=world.width, height=world.height, objects=tuple(
        Polygon(vertices=o.vertices, kind="THIS_IS_FOOD_EAT_ME") for o in world.objects))
    relabelled_profiles = _profiles(relabelled, pose)
    assert np.allclose(profiles[0], relabelled_profiles[0])

    a = INST.decide(rng=np.random.default_rng(0), energy=0.75, ray_profiles=profiles,
                    state=INST.new_state())
    b = INST.decide(rng=np.random.default_rng(0), energy=0.75,
                    ray_profiles=relabelled_profiles, state=INST.new_state())
    assert a.action == b.action and a.mode == b.mode


def test_a_broad_near_surface_never_triggers_compact_pursuit():
    """At every approach distance, a wall is an extended surface and is never pursued."""
    for gap in (0.6, 0.8, 1.0, 1.5, 2.0, 4.0, 8.0):
        world, pose = _facing_wall(gap)
        compact, obstacle, _ = INST.read_local_field(_profiles(world, pose))
        assert compact is None, f"a wall at gap {gap} was read as a compact target"
        d = INST.decide(rng=np.random.default_rng(0), energy=0.75,
                        ray_profiles=_profiles(world, pose), state=INST.new_state())
        assert d.mode in (INST.MODE_AVOID, INST.MODE_EXPLORE)
        assert d.cue_present is False
        if obstacle is not None:
            assert d.mode == INST.MODE_AVOID


# ---------------------------------------------------------------------------
# 5 + 6. Mirror symmetry, and a centred cue.
# ---------------------------------------------------------------------------

def _mirror(profiles):
    """The organism's own left/right reflection: swap the eyes and reverse each horizon."""
    left, right = profiles
    return (right[::-1].copy(), left[::-1].copy())


def test_mirrored_ray_profiles_produce_mirrored_turn_decisions():
    """Reflect the horizon and every directed decision reflects with it."""
    for bearing in (10.0, 25.0, 45.0, 70.0):
        profiles = _synthetic_cue(bearing)
        a = INST.decide(rng=np.random.default_rng(0), energy=0.75, ray_profiles=profiles,
                        state=INST.new_state())
        b = INST.decide(rng=np.random.default_rng(0), energy=0.75,
                        ray_profiles=_mirror(profiles), state=INST.new_state())
        assert a.mode == b.mode == INST.MODE_APPROACH
        assert a.turn_rad == pytest.approx(-b.turn_rad, abs=1e-12)
        assert a.forward == b.forward
        assert a.cue_offset_rad == pytest.approx(-b.cue_offset_rad, abs=1e-9)


def test_mirror_symmetry_holds_for_real_geometry():
    """The same reflection, with real raycasts against a polygon off to one side."""
    world, pose = _room_with_polygon(6.0, bearing_deg=30.0)
    a = INST.decide(rng=np.random.default_rng(0), energy=0.75,
                    ray_profiles=_profiles(world, pose), state=INST.new_state())
    mirrored, mpose = _room_with_polygon(6.0, bearing_deg=-30.0)
    b = INST.decide(rng=np.random.default_rng(0), energy=0.75,
                    ray_profiles=_profiles(mirrored, mpose), state=INST.new_state())
    assert a.mode == b.mode == INST.MODE_APPROACH
    assert a.turn_rad == pytest.approx(-b.turn_rad, abs=1e-9)


def test_a_centred_compact_signal_produces_forward_approach():
    """Dead ahead means no turn and the long forward step, at every usable distance."""
    for distance in (3.0, 4.0, 6.0, 8.0, 10.0):
        world, pose = _room_with_polygon(distance)
        d = INST.decide(rng=np.random.default_rng(0), energy=0.75,
                        ray_profiles=_profiles(world, pose), state=INST.new_state())
        assert d.mode == INST.MODE_APPROACH, distance
        assert d.turn_rad == 0.0
        assert d.forward == INST.APPROACH_FORWARD_ALIGNED
        assert abs(d.cue_offset_rad) < math.radians(1.0)


def test_the_approach_action_always_comes_from_the_inherited_support():
    """No new continuous motor range: directed actions are drawn from the fixed support."""
    turns = {math.radians(t) for t in INST.TURN_SUPPORT_DEG}
    for bearing in range(-85, 90, 5):
        d = INST.decide(rng=np.random.default_rng(0), energy=0.75,
                        ray_profiles=_synthetic_cue(float(bearing)),
                        state=INST.new_state())
        if d.mode == INST.MODE_EXPLORE:
            continue
        assert any(abs(d.turn_rad - t) < 1e-12 for t in turns), bearing
        assert d.forward in INST.FORWARD_SUPPORT


def test_the_approach_turn_reduces_the_cue_offset():
    """The chosen turn never points further from the cue than doing nothing would."""
    for bearing in range(-85, 90, 5):
        d = INST.decide(rng=np.random.default_rng(0), energy=0.75,
                        ray_profiles=_synthetic_cue(float(bearing)),
                        state=INST.new_state())
        if d.mode != INST.MODE_APPROACH:
            continue
        assert abs(d.cue_offset_rad - d.turn_rad) <= abs(d.cue_offset_rad) + 1e-12
        assert d.forward > 0.0, "an approach must advance"


# ---------------------------------------------------------------------------
# 8. Bounded persistence survives a brief loss and expires exactly.
# ---------------------------------------------------------------------------

def test_bounded_persistence_survives_brief_loss_and_expires_exactly():
    """Exactly ``PERSIST_HORIZON_STEPS`` persisting steps, then exploration. No more."""
    seen = INST.decide(rng=np.random.default_rng(0), energy=0.75,
                       ray_profiles=_synthetic_cue(20.0), state=INST.new_state())
    assert seen.mode == INST.MODE_APPROACH

    blank = _flat_profiles(9.0)
    state = seen.state
    modes = []
    for _ in range(INST.PERSIST_HORIZON_STEPS + 3):
        d = INST.decide(rng=np.random.default_rng(0), energy=0.75, ray_profiles=blank,
                        state=state)
        modes.append(d.mode)
        state = d.state
    assert modes[:INST.PERSIST_HORIZON_STEPS] == \
        [INST.MODE_PERSIST] * INST.PERSIST_HORIZON_STEPS
    assert modes[INST.PERSIST_HORIZON_STEPS:] == [INST.MODE_EXPLORE] * 3
    assert state.cue_offset_rad is None and state.lost_age == 0


def test_the_persistence_trace_is_corrected_by_the_bodys_own_turn():
    """The retained trace is body-relative, so it is updated by the turn just executed."""
    seen = INST.decide(rng=np.random.default_rng(0), energy=0.75,
                       ray_profiles=_synthetic_cue(20.0), state=INST.new_state())
    assert seen.state.cue_offset_rad == pytest.approx(
        float(seen.cue_offset_rad) - float(seen.turn_rad), abs=1e-12)


def test_the_working_state_holds_nothing_but_a_mode_an_angle_and_an_age():
    """Structural: there is nowhere in the state for an identity or a trajectory."""
    assert set(INST.InstinctState.__dataclass_fields__) == {"mode", "cue_offset_rad",
                                                            "lost_age"}
    fresh = INST.new_state()
    assert fresh.cue_offset_rad is None and fresh.lost_age == 0
    assert fresh.mode == INST.MODE_EXPLORE


# ---------------------------------------------------------------------------
# 9. Hunger changes survival priority, and never supplies a direction.
# ---------------------------------------------------------------------------

def test_hunger_lengthens_persistence_but_supplies_no_direction():
    """Same horizon, different energy: same turns while visible, longer pursuit when hungry."""
    profiles = _synthetic_cue(25.0)
    fed = INST.decide(rng=np.random.default_rng(0), energy=0.9, ray_profiles=profiles,
                      state=INST.new_state())
    starving = INST.decide(rng=np.random.default_rng(0), energy=0.2,
                           ray_profiles=profiles, state=INST.new_state())
    assert fed.action == starving.action, "energy must not move the body's direction"
    assert fed.cue_offset_rad == starving.cue_offset_rad
    assert fed.survival_priority == "baseline"
    assert starving.survival_priority == "urgent"
    assert starving.persist_horizon > fed.persist_horizon


def test_hunger_only_changes_how_long_a_lost_cue_persists():
    blank = _flat_profiles(9.0)
    for energy, expected in ((0.9, INST.PERSIST_HORIZON_STEPS),
                             (0.2, INST.PERSIST_HORIZON_STEPS
                              + INST.PERSIST_URGENT_BONUS_STEPS)):
        seen = INST.decide(rng=np.random.default_rng(0), energy=energy,
                           ray_profiles=_synthetic_cue(20.0), state=INST.new_state())
        state, n = seen.state, 0
        for _ in range(12):
            d = INST.decide(rng=np.random.default_rng(0), energy=energy,
                            ray_profiles=blank, state=state)
            if d.mode != INST.MODE_PERSIST:
                break
            n += 1
            state = d.state
        assert n == expected, energy


def test_energy_outside_the_bounded_range_is_refused():
    for bad in (-0.001, 1.5, float("nan")):
        with pytest.raises(INST.InstinctInputError):
            INST.decide(rng=np.random.default_rng(0), energy=bad,
                        ray_profiles=_flat_profiles(9.0), state=INST.new_state())


# ---------------------------------------------------------------------------
# 10. No privileged information can reach the rule.
# ---------------------------------------------------------------------------

def test_the_rule_accepts_only_the_declared_local_inputs():
    """The absence of a fifth parameter is the mechanism, not a promise in a docstring."""
    import inspect

    sig = inspect.signature(INST.decide)
    assert set(sig.parameters) == set(INST.LOCAL_INPUTS) == {"rng", "energy", "ray_profiles",
                                                             "state"}
    assert all(p.kind is inspect.Parameter.KEYWORD_ONLY for p in sig.parameters.values())
    for forbidden in ("food", "food_center", "food_position", "distance_to_food",
                      "bearing_to_food", "world", "layout", "pose", "target", "route",
                      "kind", "object_id", "progress"):
        with pytest.raises(TypeError):
            INST.decide(rng=np.random.default_rng(0), energy=0.75,
                        ray_profiles=_flat_profiles(9.0), state=INST.new_state(),
                        **{forbidden: 1.0})


def test_the_module_imports_no_world_food_layout_or_sidecar_module():
    """Gate A, executable: read the module's own import statements and check them."""
    import ast
    import os

    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "seed_world", "phase3f_instinct.py")
    tree = ast.parse(open(path, encoding="utf-8").read())
    modules = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module)
            # ``from seed_world import x`` imports modules through ``names``.
            if node.module == "seed_world":
                modules.update(f"seed_world.{a.name}" for a in node.names)

    forbidden = ("world", "geometry", "food", "layout", "sidecar", "raycast", "binocular",
                 "pose", "morphology", "artifact", "render", "encoder", "collision",
                 "memory", "episode", "roles", "value", "predictor", "config", "run")
    for name in sorted(modules):
        # The package prefix is not a module the ROM reads; check what it imports FROM it.
        leaf = name[len("seed_world."):].lower() if name.startswith("seed_world.") else \
            name.lower()
        if leaf == "seed_world":
            continue
        assert not any(f in leaf for f in forbidden), f"forbidden import {name!r}"
    assert "seed_world.policy" in modules, "the inherited walk is imported, not copied"
    assert modules <= {"__future__", "hashlib", "inspect", "json", "math", "dataclasses",
                       "typing", "numpy", "seed_world", "seed_world.policy"}, sorted(modules)


def test_the_manifest_names_every_excluded_channel():
    for name in ("food_identity", "food_coordinates", "true_distance_to_food",
                 "true_bearing_to_food", "routes_or_waypoints", "god_view",
                 "object_identities", "scene_wide_normalization", "progress_flags",
                 "future_observations", "episodic_food_memory"):
        assert name in INST.INSTINCT_MANIFEST["excluded_information"]
    assert INST.INSTINCT_MANIFEST["uses_global_state"] is False


# ---------------------------------------------------------------------------
# 12. Every decision names its policy source and its mode.
# ---------------------------------------------------------------------------

def test_every_decision_carries_a_policy_source_and_a_declared_mode():
    fixtures = [_flat_profiles(9.0), _synthetic_cue(0.0), _synthetic_cue(-40.0),
                _profiles(*_facing_wall(0.8))]
    for profiles in fixtures:
        d = INST.decide(rng=np.random.default_rng(3), energy=0.5, ray_profiles=profiles,
                        state=INST.new_state())
        assert d.policy_source == INST.POLICY_SOURCE
        assert d.mode in INST.ARBITRATION_ORDER
        assert d.as_record()["policy_source"] == INST.POLICY_SOURCE


def test_assert_executed_refuses_a_substituted_action():
    d = INST.decide(rng=np.random.default_rng(0), energy=0.75,
                    ray_profiles=_synthetic_cue(0.0), state=INST.new_state())
    INST.assert_executed(d, d.action)
    with pytest.raises(INST.InstinctAuthorityError):
        INST.assert_executed(d, (d.turn_rad + 0.01, d.forward))


# ---------------------------------------------------------------------------
# Identity, manifest and validation.
# ---------------------------------------------------------------------------

def test_the_identity_is_new_and_does_not_reuse_v0_1():
    assert INST.INSTINCT_VERSION == "0.2"
    assert INST.POLICY_SOURCE == "phase3f_instinct.survival_rom_v0_2"
    assert INST.manifest_hash() != \
        "b73d6fcaf5741aa46214eb5193e1179c82f68a9f44ec3631f65b7be18178e75e"


def test_every_rule_has_a_manifest_entry_and_the_arbitration_order_is_the_code():
    names = [r["name"] for r in INST.RULES]
    assert set(names) == set(INST.ARBITRATION_ORDER)
    assert INST.ARBITRATION_ORDER == (INST.MODE_AVOID, INST.MODE_APPROACH,
                                      INST.MODE_PERSIST, INST.MODE_EXPLORE)
    assert INST.INSTINCT_MANIFEST["arbitration_order"] == list(INST.ARBITRATION_ORDER)


def test_every_fixed_parameter_is_represented_in_the_manifest():
    declared = INST.declared_parameter_constants()
    assert declared, "the scan must find the ROM's constants"
    for name, value in declared.items():
        assert name.lower() in INST.PARAMETERS, name
        registered = INST.PARAMETERS[name.lower()]
        assert (list(registered) if isinstance(registered, (list, tuple))
                else registered) == value


def test_an_unregistered_parameter_makes_validation_fail(monkeypatch):
    monkeypatch.setattr(INST, "SOME_NEW_THRESHOLD", 1.5, raising=False)
    with pytest.raises(INST.InstinctManifestError):
        INST.validate()


def test_the_manifest_hash_moves_when_a_rule_or_a_parameter_changes():
    base = INST.manifest_hash()
    tweaked = dict(INST.INSTINCT_MANIFEST)
    tweaked["parameters"] = dict(INST.PARAMETERS, avoid_range=INST.AVOID_RANGE + 0.1)
    assert INST.manifest_hash(tweaked) != base

    reworded = dict(INST.INSTINCT_MANIFEST)
    rules = [dict(r) for r in INST.RULES]
    rules[0]["summary"] = rules[0]["summary"] + " (changed)"
    reworded["rules"] = rules
    assert INST.manifest_hash(reworded) != base

    assert INST.manifest_hash() == base, "reading the manifest must not mutate it"


def test_the_motor_support_matches_the_registered_candidate_set():
    """The ROM declares its repertoire instead of importing the config; pin the equality."""
    assert INST.TURN_SUPPORT_DEG == cfg.CANDIDATE_TURNS_DEG
    assert INST.FORWARD_SUPPORT == cfg.CANDIDATE_FORWARDS


def test_validation_and_the_manifest_survive_python_dash_O():
    """Critical invariants raise explicit exceptions, so ``-O`` cannot strip them."""
    import os
    import subprocess
    import sys

    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    script = (
        "from seed_world import phase3f_instinct as I;"
        "import numpy as np;"
        "print(I.VALIDATION['manifest_sha256']);"
        "ok=False\n"
        "try:\n"
        "    I.decide(rng=np.random.default_rng(0), energy=5.0,"
        "             ray_profiles=(np.ones(77), np.ones(77)), state=I.new_state())\n"
        "except I.InstinctInputError:\n"
        "    ok=True\n"
        "d=I.decide(rng=np.random.default_rng(0), energy=0.5,"
        "           ray_profiles=(np.ones(77), np.ones(77)), state=I.new_state())\n"
        "try:\n"
        "    I.assert_executed(d, (99.0, 99.0))\n"
        "except I.InstinctAuthorityError:\n"
        "    ok = ok and True\n"
        "else:\n"
        "    ok = False\n"
        "print('GUARDS_ACTIVE' if ok else 'GUARDS_STRIPPED')\n")
    out = subprocess.run([sys.executable, "-O", "-c", script], cwd=root,
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    lines = out.stdout.split()
    assert lines[0] == INST.manifest_hash()
    assert "GUARDS_ACTIVE" in out.stdout
