"""Autonomous world dynamics: independence, reconstructibility, and the static counterfactual.

Covers the required tests that autonomous object trajectories are independent of agent actions
and of any non-``world`` RNG consumption, that the trajectory is reconstructible from the
manifest plus the initial state, and that the static counterfactual is constructed correctly
rather than by omitting the object.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from seed_world import phase3d_config as cfg
from seed_world import phase3d_dynamics as DYN
from seed_world import phase3d_seeds as S
from seed_world.geometry import World
from seed_world.provenance import sha256_of

WORLD = World(width=20.0, height=20.0, objects=())


def _dyn() -> DYN.ConstantVelocityReflecting:
    d = DYN.ConstantVelocityReflecting()
    d.bind_arena(WORLD)
    return d


def _state(**kw) -> DYN.ObjectState:
    base = dict(object_id="auto_obj_0", x=10.0, y=10.0, vx=0.2, vy=0.1, step=0)
    base.update(kw)
    return DYN.ObjectState(**base)


# ---------------------------------------------------------------------------
# Interface shape.
# ---------------------------------------------------------------------------

def test_advance_has_no_channel_for_agent_state():
    """Protects independence structurally: there is no parameter an action could arrive on."""
    import inspect
    params = list(inspect.signature(DYN.AutonomousDynamics.advance).parameters)
    assert params == ["self", "state"]


def test_advance_consumes_no_randomness():
    """Protects reconstructibility: repeated advances from one state are bit-identical."""
    d = _dyn()
    s = _state()
    first = d.trajectory(s, 25)
    second = d.trajectory(s, 25)
    assert first == second


def test_initialization_is_the_only_randomness_and_comes_from_the_world_domain():
    """Protects the seed design: the same world key always yields the same initial state."""
    kw = dict(split=cfg.SPLIT_CALIBRATION, layout_id="p3d_layout_000", stream_id=1)
    a = _dyn().initialize(WORLD, S.rng(cfg.DOMAIN_WORLD, **kw))
    b = _dyn().initialize(WORLD, S.rng(cfg.DOMAIN_WORLD, **kw))
    assert a == b
    c = _dyn().initialize(WORLD, S.rng(cfg.DOMAIN_WORLD, split=cfg.SPLIT_CALIBRATION,
                                       layout_id="p3d_layout_000", stream_id=2))
    assert a != c


# ---------------------------------------------------------------------------
# Independence.
# ---------------------------------------------------------------------------

def test_trajectory_is_identical_under_different_agent_action_sequences():
    """Protects the central requirement: independence of the action in WORLD coordinates."""
    rng = np.random.default_rng(0)
    sequences = [
        [(0.0, 0.0)] * 8,
        [(0.3, 0.6)] * 8,
        [(float(rng.uniform(-0.3, 0.3)), float(rng.uniform(0.2, 0.6))) for _ in range(8)],
    ]
    report = DYN.assert_action_independence(DYN.ConstantVelocityReflecting(), WORLD,
                                            seed=12345, action_sequences=sequences,
                                            n_steps=40)
    assert report["identical"] is True
    assert report["independence"].startswith("world coordinates")


def test_trajectory_is_unaffected_by_consumption_of_policy_reset_and_shuffle_streams():
    """Protects against a shared generator: burning other domains must not move the object."""
    kw = dict(split=cfg.SPLIT_CALIBRATION, layout_id="p3d_layout_003", stream_id=0)
    d = DYN.ConstantVelocityReflecting()
    (s0,) = d.initialize(WORLD, S.rng(cfg.DOMAIN_WORLD, **kw))
    reference = d.trajectory(s0, 30)

    S.rng(cfg.DOMAIN_POLICY, **kw).random(5000)
    S.rng(cfg.DOMAIN_RESET, **kw).random(5000)
    S.rng(cfg.DOMAIN_SHUFFLE, split=kw["split"], layout_id=kw["layout_id"]).random(5000)

    d2 = DYN.ConstantVelocityReflecting()
    (s1,) = d2.initialize(WORLD, S.rng(cfg.DOMAIN_WORLD, **kw))
    assert d2.trajectory(s1, 30) == reference


# ---------------------------------------------------------------------------
# The law itself.
# ---------------------------------------------------------------------------

def test_object_stays_inside_its_arena_under_reflection():
    """Protects the boundary rule: the whole square must never leave the inset arena."""
    d = _dyn()
    lo_x, lo_y, hi_x, hi_y = d.arena(WORLD)
    state = _state(x=lo_x + 0.01, y=hi_y - 0.01, vx=-0.3, vy=0.3)
    for s in d.trajectory(state, 500):
        assert lo_x - 1e-9 <= s.x <= hi_x + 1e-9
        assert lo_y - 1e-9 <= s.y <= hi_y + 1e-9


def test_reflection_preserves_speed_and_records_boundary_events():
    """Protects the specular rule: reflection changes direction, never magnitude."""
    d = _dyn()
    state = _state(x=10.0, y=10.0, vx=0.29, vy=-0.17)
    traj = d.trajectory(state, 300)
    speeds = {round(s.speed, 12) for s in traj}
    assert len(speeds) == 1
    assert traj[-1].n_boundary_events > 0


def test_speed_above_the_recorded_hard_bound_is_refused():
    """Protects the recorded parameter bounds: widening them must be a protocol decision."""
    with pytest.raises(DYN.DynamicsError):
        DYN.ConstantVelocityReflecting(speed_min=0.1, speed_max=99.0)
    with pytest.raises(DYN.DynamicsError):
        DYN.ConstantVelocityReflecting(side=-1.0)


def test_advancing_without_a_bound_arena_is_an_error_not_a_guess():
    """Protects against advancing an object against the wrong layout."""
    with pytest.raises(DYN.DynamicsError):
        DYN.ConstantVelocityReflecting().advance(_state())


# ---------------------------------------------------------------------------
# The static counterfactual.
# ---------------------------------------------------------------------------

def test_static_counterfactual_keeps_position_and_identity_and_zeroes_velocity():
    """Protects the construction: the SAME object held still, never a different object."""
    s = _state(x=7.5, y=12.25, vx=0.2, vy=-0.1, step=9)
    frozen = s.frozen_counterfactual()
    assert (frozen.x, frozen.y) == (s.x, s.y)
    assert frozen.object_id == s.object_id
    assert (frozen.vx, frozen.vy) == (0.0, 0.0)
    assert frozen.step == 0


def test_static_law_never_moves_the_object_but_still_presents_a_polygon():
    """Protects the rule that the static object is never omitted from rendering."""
    static = DYN.build_dynamics(DYN.LAW_STATIC)
    (s0,) = static.initialize(WORLD, S.rng(cfg.DOMAIN_WORLD, split=cfg.SPLIT_CALIBRATION,
                                           layout_id="p3d_layout_000", stream_id=0))
    traj = static.trajectory(s0, 20)
    assert {(s.x, s.y) for s in traj} == {(s0.x, s0.y)}
    assert len(static.polygon(traj[-1]).vertices) == 4


# ---------------------------------------------------------------------------
# The manifest.
# ---------------------------------------------------------------------------

def test_manifest_records_everything_the_scope_document_requires():
    """Protects the WORLD_DYNAMICS_MANIFEST contract from silent omissions."""
    content = _dyn().manifest()["content"]
    for key in ("movement_law", "velocity_distribution", "units", "parameter_bounds",
                "object_geometry", "initialization_procedure", "update_order", "rng",
                "boundary_response", "object_object_collision_policy", "agent_interaction",
                "occlusion_treatment", "static_counterfactual_construction",
                "reset_interaction", "schema_version", "canonical_serialization"):
        assert key in content, key
    assert content["rng"]["domain"] == cfg.DOMAIN_WORLD
    assert content["rng"]["consumed_during_advance"] is False
    assert content["agent_interaction"]["reads_agent_actions"] is False
    assert content["agent_interaction"]["object_agent_policy"] == "non_collidable_perceptual_only"
    assert content["agent_interaction"]["perceptual_action_invariance_claimed"] is False
    assert content["occlusion_treatment"]["rendered_in_both_branches"] is True


def test_manifest_marks_the_law_as_a_candidate_awaiting_approval():
    """Protects against a candidate law being read as a frozen one."""
    approval = _dyn().manifest()["content"]["approval"]
    assert approval["status"] == cfg.APPROVAL_PENDING
    assert cfg.DECISION_MOVEMENT_LAW in approval["decision_keys"]
    assert cfg.DECISION_NON_COLLIDABLE in approval["decision_keys"]


def test_manifest_hash_covers_content_and_detects_tampering():
    """Protects the integrity record: an altered manifest is a different experiment."""
    manifest = _dyn().manifest()
    assert sha256_of(manifest["content"]) == manifest["manifest_sha256"]
    tampered = {"content": {**manifest["content"],
                            "velocity_distribution": {"speed_min": 9.0, "speed_max": 9.0}},
                "manifest_sha256": manifest["manifest_sha256"]}
    with pytest.raises(DYN.DynamicsError):
        DYN.reconstruct_trajectory(tampered, WORLD, _state().as_record(), 3)


def test_trajectory_reconstructs_from_the_manifest_and_the_initial_state_alone():
    """Protects auditability: a reader with the manifest can rebuild the exact trajectory."""
    d = DYN.ConstantVelocityReflecting()
    (s0,) = d.initialize(WORLD, S.rng(cfg.DOMAIN_WORLD, split=cfg.SPLIT_CALIBRATION,
                                      layout_id="p3d_layout_002", stream_id=0))
    expected = d.trajectory(s0, 50)
    rebuilt = DYN.reconstruct_trajectory(d.manifest(), WORLD, s0.as_exact_record(), 50)
    assert rebuilt == expected


def test_the_rounded_canonical_record_is_not_sufficient_to_rebuild_a_trajectory():
    """Records the honest limit: the hashed record is lossy, so reconstruction uses hex floats.

    Asserted rather than hidden. The canonical record rounds to 9 decimals so a hash stays
    stable across platforms whose float formatting differs in the last ULPs; that rounding
    compounds over steps, so a reader who rebuilds from it gets a nearby — not identical —
    trajectory. ``as_exact_record`` exists for reconstruction precisely because of this.
    """
    d = DYN.ConstantVelocityReflecting()
    (s0,) = d.initialize(WORLD, S.rng(cfg.DOMAIN_WORLD, split=cfg.SPLIT_CALIBRATION,
                                      layout_id="p3d_layout_002", stream_id=0))
    exact = DYN.reconstruct_trajectory(d.manifest(), WORLD, s0.as_exact_record(), 50)
    rounded = DYN.reconstruct_trajectory(d.manifest(), WORLD, s0.as_record(), 50)
    assert rounded != exact
    assert max(abs(a.x - b.x) for a, b in zip(rounded, exact)) < 1e-6
    assert DYN.ObjectState.from_record(s0.as_exact_record()) == s0


def test_only_one_candidate_law_plus_its_null_are_offered():
    """Protects against a sweep of competing worlds appearing where one candidate belongs."""
    assert set(DYN.LAWS) == {DYN.LAW_CONSTANT_VELOCITY_REFLECTING, DYN.LAW_STATIC}
    with pytest.raises(DYN.DynamicsError):
        DYN.build_dynamics("some_other_world")
