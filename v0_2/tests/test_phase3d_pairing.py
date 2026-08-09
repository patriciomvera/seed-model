"""Paired static/moving branches: the agent must be physically identical, the object must not.

This is the load-bearing test module for Phase 3-D. It covers the required tests on equality
of initial poses, actions and action sequences, initial geometry, bit-identical agent
trajectories, reset triggers, reset steps, sampled reset poses, post-reset pose equality, the
absence of any transition crossing a reset boundary, reset accounting, the static
counterfactual, the object's exclusion from collision and sliding in **both** branches, its
inclusion in raycasting, range, opacity and occlusion, unique transition identities, and
explicit branch and pair identity.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from seed_world import collision as C
from seed_world import phase3d_config as cfg
from seed_world import phase3d_dynamics as DYN
from seed_world import phase3d_layouts as PL
from seed_world import phase3d_resets as RS
from seed_world import phase3d_rollout as RO
from seed_world import phase3d_seeds as S
from seed_world import phase3d_world as PW
from seed_world.binocular import sample_binocular
from seed_world.geometry import World, square
from seed_world.morphology import PRIMARY_MORPHOLOGY
from seed_world.online_arms import V02BinocularArm
from seed_world.policy import random_walk_action
from seed_world.pose import BodyPose

N_TRANSITIONS = 24
RESET_INTERVAL = 6


@pytest.fixture(scope="module")
def bank():
    return PL.build_bank()


@pytest.fixture(scope="module")
def calibration_layout(bank):
    lid = PL.split_layout_ids(bank, cfg.SPLIT_CALIBRATION)[0]
    return PL.open_layout(bank, lid, allowed_splits=cfg.SMOKE_ALLOWED_SPLITS)


@pytest.fixture(scope="module")
def policy():
    return RS.ResetPolicy(policy=RS.POLICY_PERIODIC, interval=RESET_INTERVAL)


@pytest.fixture(scope="module")
def paired(calibration_layout, policy):
    return RO.pair_stream(layout=calibration_layout, split=cfg.SPLIT_CALIBRATION,
                          stream_id=0, n_transitions=N_TRANSITIONS, reset_policy=policy,
                          dynamics_factory=lambda: DYN.build_dynamics())


# ---------------------------------------------------------------------------
# Branch parity: the agent.
# ---------------------------------------------------------------------------

def test_initial_agent_poses_are_identical(paired):
    """Protects the matched pair at step 0: both branches start from the same pose."""
    assert paired.static.transitions[0].pose_t == paired.moving.transitions[0].pose_t


def test_actions_and_the_whole_action_sequence_are_identical(paired):
    """Protects the shared exogenous command stream: same draws, same order, exactly."""
    s = [(t.attempted_turn, t.attempted_forward) for t in paired.static.transitions]
    m = [(t.attempted_turn, t.attempted_forward) for t in paired.moving.transitions]
    assert s == m
    assert len(s) == N_TRANSITIONS


def test_initial_geometry_is_identical(paired):
    """Protects the counterfactual: same layout geometry and same initial object state."""
    report = PW.assert_initial_geometry_equal(paired.static.worlds, paired.moving.worlds)
    assert report["identical_layout_geometry"] is True
    assert report["identical_initial_object_state"] is True


def test_agent_trajectory_is_bit_identical_across_branches(paired):
    """Protects the central claim: identical, not approximately identical, no tolerance."""
    for a, b in zip(paired.static.transitions, paired.moving.transitions):
        assert a.pose_t == b.pose_t
        assert a.pose_t1 == b.pose_t1
        assert a.realized_translation == b.realized_translation
        assert a.realized_rotation == b.realized_rotation
        assert (a.collision, a.sliding) == (b.collision, b.sliding)
    assert paired.parity["identical_agent_trajectory_bitwise"] is True
    assert paired.parity["comparison"] == "exact equality (no tolerance)"


def test_the_object_actually_moves_in_the_moving_branch(paired):
    """Protects against a vacuous pass: parity would be trivial if nothing ever moved."""
    assert paired.parity["object_states_differ_between_branches"] is True
    positions = {(t.object_state_t["x"], t.object_state_t["y"])
                 for t in paired.moving.transitions}
    assert len(positions) > 1


def test_branch_divergence_is_detected_rather_than_tolerated(paired):
    """Protects the guard itself: a perturbed pose must fail parity, not slip through."""
    import dataclasses
    corrupted = dataclasses.replace(paired.moving.transitions[3],
                                    pose_t1=(paired.moving.transitions[3].pose_t1[0] + 1e-12,
                                             paired.moving.transitions[3].pose_t1[1],
                                             paired.moving.transitions[3].pose_t1[2]))
    broken = RO.StreamRollout(
        branch=paired.moving.branch, split=paired.moving.split,
        layout_id=paired.moving.layout_id, stream_id=paired.moving.stream_id,
        transitions=[*paired.moving.transitions[:3], corrupted,
                     *paired.moving.transitions[4:]],
        resets=paired.moving.resets, worlds=paired.moving.worlds,
        perception_points=paired.moving.perception_points,
        point_index_t=paired.moving.point_index_t,
        point_index_t1=paired.moving.point_index_t1)
    with pytest.raises(RO.RolloutError, match="bit-identical"):
        RO.assert_branch_parity(paired.static, broken)


# ---------------------------------------------------------------------------
# Resets.
# ---------------------------------------------------------------------------

def test_reset_triggers_and_reset_steps_are_identical(paired, policy):
    """Protects the shared schedule: same timesteps, same count, in both branches."""
    expected = list(policy.reset_steps(N_TRANSITIONS))
    assert [e.timestep for e in paired.static.resets] == expected
    assert [e.timestep for e in paired.moving.resets] == expected
    # 24 transitions at interval 6: resets before t=6, 12 and 18. Never at t=0 (there is
    # nothing to re-place yet) and never at t=24 (there is no transition there).
    assert expected == [6, 12, 18]


def test_sampled_reset_poses_and_pre_reset_poses_are_identical(paired):
    """Protects reset pairing: same pose before, same sampled pose after, exactly."""
    report = RS.assert_branch_reset_parity(paired.static.resets, paired.moving.resets)
    assert report["identical_sampled_poses"] is True
    assert report["identical_pre_reset_poses"] is True
    for a, b in zip(paired.static.resets, paired.moving.resets):
        assert a.pose_after == b.pose_after
        assert a.pose_before == b.pose_before


def test_post_reset_pose_equality_carries_into_the_next_transition(paired):
    """Protects the handover: the transition at a reset step starts from the sampled pose."""
    for event in paired.static.resets:
        row_s = next(t for t in paired.static.transitions if t.timestep == event.timestep)
        row_m = next(t for t in paired.moving.transitions if t.timestep == event.timestep)
        assert row_s.pose_t == event.pose_after
        assert row_m.pose_t == event.pose_after


def test_no_transition_crosses_a_reset_boundary(paired, policy):
    """Protects the episode structure: every transition lies wholly inside one episode."""
    RS.assert_no_transition_crosses_reset(
        policy, [t.as_record() for t in paired.static.transitions])
    for t in paired.static.transitions:
        assert t.episode_index == policy.episode_index(t.timestep)


def test_reset_accounting_matches_the_schedule_exactly(paired, policy):
    """Protects the record: every reset is counted, and none is invented."""
    acct = RS.ResetAccountant(policy=policy)
    for event in paired.static.resets:
        acct.record(event)
    acct.assert_accounting(n_streams=1, n_transitions=N_TRANSITIONS)
    report = acct.report(n_streams=1, n_transitions=N_TRANSITIONS)
    assert report["resets_performed"] == report["resets_expected"]
    assert report["n_episodes_per_stream"] == policy.n_episodes(N_TRANSITIONS)


def test_a_reset_recorded_off_schedule_is_refused(policy):
    """Protects against reset timing being decided at a call site."""
    acct = RS.ResetAccountant(policy=policy)
    with pytest.raises(RS.ResetPolicyError):
        acct.record(RS.ResetEvent(layout_id="x", split=cfg.SPLIT_CALIBRATION, stream_id=0,
                                  timestep=RESET_INTERVAL + 1, episode_index=1,
                                  pose_before=(0, 0, 0), pose_after=(1, 1, 0),
                                  n_proposals=1, reset_seed=0))


def test_reset_timing_reads_only_the_timestep(policy):
    """Protects outcome-independence: no branch, block, or residual can move a reset."""
    assert policy.is_reset_step(0) is False
    assert policy.is_reset_step(RESET_INTERVAL) is True
    assert policy.is_reset_step(RESET_INTERVAL + 1) is False
    manifest = policy.manifest()["content"]
    assert manifest["depends_on_branch"] is False
    assert manifest["depends_on_checkpoint_block"] is False
    assert manifest["depends_on_scientific_residuals"] is False
    assert manifest["is_a_sampling_intervention"] is True
    assert "curiosity" in manifest["is_not"]
    assert manifest["rng_domain"] == cfg.DOMAIN_RESET
    assert cfg.DOMAIN_POLICY in manifest["rng_domains_not_consumed"]


def test_reset_policy_round_trips_through_its_hashed_manifest(policy):
    """Protects manifest-driven configuration: the policy is rebuilt, not re-typed."""
    rebuilt = RS.ResetPolicy.from_manifest(policy.manifest())
    assert (rebuilt.policy, rebuilt.interval) == (policy.policy, policy.interval)
    bad = policy.manifest()
    bad["content"]["interval_transitions_per_stream"] = 999
    with pytest.raises(RS.ResetPolicyError):
        RS.ResetPolicy.from_manifest(bad)


# ---------------------------------------------------------------------------
# The object: excluded from physics, included in perception.
# ---------------------------------------------------------------------------

def test_object_is_absent_from_the_collision_world_in_both_branches(paired):
    """Protects non-collidability: the object may never be a surface the agent hits."""
    for rollout in (paired.static, paired.moving):
        rollout.worlds.assert_object_absent_from_collision_world()
        assert len(rollout.worlds.collision_world.objects) == \
            len(rollout.worlds.perception_world(rollout.branch, 0).objects) - 1


def test_agent_trajectory_equals_a_walk_that_never_knew_about_the_object(calibration_layout,
                                                                        policy, paired):
    """Protects the strongest form of the claim: the object plays no part in the physics.

    Recomputes the trajectory from the policy and reset streams against the bare layout world,
    with no dynamics object constructed at all, and requires bit-identical poses.
    """
    arm = V02BinocularArm()
    radius = arm.morphology.radius
    world = calibration_layout.world
    p_rng = S.rng(cfg.DOMAIN_POLICY, split=cfg.SPLIT_CALIBRATION,
                  layout_id=calibration_layout.layout_id, stream_id=0)
    r_rng = S.rng(cfg.DOMAIN_RESET, split=cfg.SPLIT_CALIBRATION,
                  layout_id=calibration_layout.layout_id, stream_id=0)
    x, y, h = (calibration_layout.spawn.x, calibration_layout.spawn.y,
               calibration_layout.spawn.heading)
    poses = []
    for t in range(N_TRANSITIONS):
        if policy.is_reset_step(t):
            x, y, h, _ = RS.sample_reset_pose(world, r_rng, radius=radius)
        turn, forward = random_walk_action(p_rng)
        poses.append(((x, y, h), (turn, forward)))
        x, y, h = arm.step_body(world, x, y, h, turn, forward).pose

    for (pose, action), row in zip(poses, paired.moving.transitions):
        assert pose == row.pose_t
        assert action == (row.attempted_turn, row.attempted_forward)


def test_object_is_opaque_shortens_range_and_occludes():
    """Protects perception: the object must be a real surface for the eyes in both branches.

    Built on a bare world so the geometry is unambiguous: the agent faces +x from (5, 10) and
    a 2x2 object sits at (10, 10), with a second surface behind it at (15, 10).
    """
    behind = square((15.0, 10.0), 2.0, kind="behind")
    bare = World(width=20.0, height=20.0, objects=(behind,))
    obj = square((10.0, 10.0), 2.0, kind="autonomous_object")
    with_obj = World(width=20.0, height=20.0, objects=(behind, obj))
    body = BodyPose(x=5.0, y=10.0, heading=0.0)

    a = sample_binocular(with_obj, body, PRIMARY_MORPHOLOGY)
    b = sample_binocular(bare, body, PRIMARY_MORPHOLOGY)
    da = np.asarray(a.left.distances, dtype=float)
    db = np.asarray(b.left.distances, dtype=float)

    assert (da < db - 1e-9).any(), "the object must shorten at least one ray (opacity)"
    assert da.min() < db.min(), "the nearest range must shorten (range measurement)"
    # Occlusion: rays that previously reached the far surface now stop at the near object.
    occluded = (db > 9.0) & (da < 5.0)
    assert occluded.any(), "the object must be able to occlude a surface behind it"


def test_object_is_non_collidable_where_it_would_otherwise_block_the_agent():
    """Protects the physics exclusion directly: the same move is blocked only if the object is a surface."""
    bare = World(width=20.0, height=20.0, objects=())
    obj = square((10.0, 10.0), 2.0, kind="autonomous_object")
    with_obj = World(width=20.0, height=20.0, objects=(obj,))
    r = PRIMARY_MORPHOLOGY.radius

    free = C.swept_disc_move(bare, 5.0, 10.0, 4.0, 0.0, r)
    blocked = C.swept_disc_move(with_obj, 5.0, 10.0, 4.0, 0.0, r)
    assert free[0] == pytest.approx(9.0)
    assert blocked[0] < free[0], "the object WOULD block if it were a collision surface"


def test_object_visibility_diagnostic_is_godseye_and_mechanical(paired):
    """Protects the exploratory regime groundwork: visibility is computed, never labelled by hand."""
    rollout = paired.moving
    row = rollout.transitions[0]
    vis = PW.object_visibility(rollout.worlds, rollout.branch, row.timestep, row.pose_t,
                               PRIMARY_MORPHOLOGY)
    assert set(vis) >= {"visible", "n_rays_on_object", "branch", "step"}
    assert isinstance(vis["visible"], bool)
    assert vis["n_rays_on_object"] >= 0


def test_static_counterfactual_holds_the_object_at_its_initial_position(paired):
    """Protects the construction: the static object is present, identical, and still."""
    initial = paired.static.worlds.initial_states[0]
    for t in paired.static.transitions:
        assert (t.object_state_t["x"], t.object_state_t["y"]) == \
               (round(initial.x, 9), round(initial.y, 9))
        assert (t.object_state_t["vx"], t.object_state_t["vy"]) == (0.0, 0.0)
    for step in (0, 5, N_TRANSITIONS):
        paired.static.worlds.assert_object_present_in_perception(cfg.BRANCH_STATIC, step)
        paired.moving.worlds.assert_object_present_in_perception(cfg.BRANCH_MOVING, step)


# ---------------------------------------------------------------------------
# Identity.
# ---------------------------------------------------------------------------

def test_pair_ids_are_shared_and_transition_ids_encode_the_branch_explicitly(paired):
    """Protects identity: one pair, two branch views, never two unrelated rows."""
    for a, b in zip(paired.static.transitions, paired.moving.transitions):
        assert a.pair_id == b.pair_id
        assert a.transition_id != b.transition_id
        assert a.transition_id == RO.transition_id(pair=a.pair_id, branch=cfg.BRANCH_STATIC)
        assert b.transition_id == RO.transition_id(pair=a.pair_id, branch=cfg.BRANCH_MOVING)
        assert (a.branch, b.branch) == (cfg.BRANCH_STATIC, cfg.BRANCH_MOVING)


def test_transition_identities_are_unique_across_streams_and_layouts(bank, policy):
    """Protects uniqueness: no id may repeat within a run."""
    streams = []
    for lid in PL.split_layout_ids(bank, cfg.SPLIT_CALIBRATION)[:2]:
        layout = PL.open_layout(bank, lid, allowed_splits=cfg.SMOKE_ALLOWED_SPLITS)
        for k in range(2):
            streams.append(RO.pair_stream(
                layout=layout, split=cfg.SPLIT_CALIBRATION, stream_id=k, n_transitions=8,
                reset_policy=policy, dynamics_factory=lambda: DYN.build_dynamics()))
    report = RO.assert_unique_transition_ids(streams)
    assert report["unique_transition_ids"] is True
    assert report["unique_pair_ids"] is True
    assert report["n_transitions"] == 2 * report["n_pairs"]


def test_pair_id_has_no_branch_component():
    """Protects branch-independence of the shared identity, by inspection of the signature."""
    import inspect
    assert "branch" not in inspect.signature(RO.pair_id).parameters
    assert "branch" in inspect.signature(RO.transition_id).parameters


# ---------------------------------------------------------------------------
# Exposure accounting.
# ---------------------------------------------------------------------------

def test_exposure_is_reported_in_evaluated_transitions_not_optimizer_updates(paired, policy):
    """Protects against the online bridge's update coordinate leaking into Phase 3-D."""
    report = RO.exposure_report([paired], reset_policy=policy)
    assert report["exposure_unit"] == "evaluated_transitions"
    assert report["optimizer_updates"] is None
    assert report["n_matched_pairs"] == N_TRANSITIONS
    assert report["n_evaluated_transitions_all_cells"] == N_TRANSITIONS * 4
    assert report["n_branch_transitions"] == N_TRANSITIONS * 2
    assert 0.0 <= report["contact_fraction"] <= 1.0
