"""Online random-walk bridge — seeds, streams, pairing, movement, and exposure.

Every test here maps to one registered engineering invariant of the frozen protocol
(``docs/V0_2_ONLINE_RANDOM_WALK_PROTOCOL.md`` §16.3). They are engineering gates: none
produces or interprets a scientific metric, and none runs a formal experiment.

A deterministic ``FakeEncoder`` stands in for the frozen DINOv2-small weights so the suite
stays fast and runs without them. It is a *fake*, clearly labelled: it never claims
real-encoder coverage, and the real guarded encoder is exercised by the smoke test instead.
"""

from __future__ import annotations

import math

import numpy as np
import pytest
import torch

from seed_world import collision as C
from seed_world import online_arms as A
from seed_world import online_config as cfg
from seed_world import online_exposure as EX
from seed_world import online_layouts as OL
from seed_world import online_records as REC
from seed_world import online_run as R
from seed_world import online_seeds as S
from seed_world import online_streams as ST
from seed_world.policy import random_walk_action
from tests.fake_encoder import FakeEncoder


@pytest.fixture(scope="module")
def tiny():
    """A small but structurally faithful configuration: 4 train / 2 validation layouts."""
    config = R.smoke_config(total_steps=6, validation_interval=3,
                            val_transitions_per_stream=2)
    ctx = R.build_layout_context(config)
    return config, ctx, FakeEncoder()


def _specs(ctx, config, replicate=0):
    return ST.training_stream_specs(ctx["train_layout_ids"], replicate,
                                    streams_per_layout=config.streams_per_train_layout)


def _bank(arm_id, ctx, config, encoder, replicate=0):
    return ST.StreamBank(A.build_arm(arm_id), _specs(ctx, config, replicate), ctx["bank"],
                         encoder, allow_batch_encoding=False, encode_chunk=8)


# ======================================================================
# Seeds (protocol §9.4, §9.5)
# ======================================================================

def test_seed_derivation_is_stable_and_namespaced():
    a = S.derive_seed(S.ROLE_TRAINING_POLICY, replicate=1, layout_id="orw_layout_003",
                      stream_id=2)
    b = S.derive_seed(S.ROLE_TRAINING_POLICY, replicate=1, layout_id="orw_layout_003",
                      stream_id=2)
    assert a == b and 0 <= a < 2 ** 64
    # every component participates
    assert a != S.derive_seed(S.ROLE_TRAINING_POLICY, replicate=2,
                              layout_id="orw_layout_003", stream_id=2)
    assert a != S.derive_seed(S.ROLE_TRAINING_POLICY, replicate=1,
                              layout_id="orw_layout_004", stream_id=2)
    assert a != S.derive_seed(S.ROLE_TRAINING_POLICY, replicate=1,
                              layout_id="orw_layout_003", stream_id=3)
    assert a != S.derive_seed(S.ROLE_VALIDATION_POLICY, replicate=1,
                              layout_id="orw_layout_003", stream_id=2)


def test_no_online_module_calls_the_builtin_hash():
    """Checked on the parsed AST, so prose mentioning ``hash()`` cannot mask a real call."""
    import ast
    import inspect
    from seed_world import online_figures, online_layouts
    modules = (S, cfg, EX, OL, ST, A, REC, R, online_figures, online_layouts)
    for mod in modules:
        tree = ast.parse(inspect.getsource(mod))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                assert node.func.id != "hash", (
                    f"{mod.__name__} calls the process-randomized builtin hash()")
    assert S.derivation_rule()["python_hash_prohibited"] is True


def test_validation_seeds_are_replicate_independent_and_isolated_from_training(tiny):
    config, ctx, _ = tiny
    v0 = ST.validation_stream_specs(ctx["validation_layout_ids"],
                                    streams_per_layout=config.val_streams_per_layout)
    assert all(s.replicate is None for s in v0)
    train_seeds = {s.policy_seed for s in _specs(ctx, config, 0)} | \
                  {s.policy_seed for s in _specs(ctx, config, 1)}
    val_seeds = {s.policy_seed for s in v0}
    assert not (train_seeds & val_seeds), "training and validation seed spaces must be disjoint"
    train_layouts = set(ctx["train_layout_ids"])
    assert not (train_layouts & {s.layout_id for s in v0})


def test_replicates_receive_different_training_experience(tiny):
    config, ctx, _ = tiny
    s0 = _specs(ctx, config, 0)[0]
    s1 = _specs(ctx, config, 1)[0]
    assert s0.layout_id == s1.layout_id and s0.stream_id == s1.stream_id
    assert s0.policy_seed != s1.policy_seed and s0.pose_seed != s1.pose_seed
    cmds0 = [random_walk_action(np.random.default_rng(s0.policy_seed)) for _ in range(1)]
    g0, g1 = np.random.default_rng(s0.policy_seed), np.random.default_rng(s1.policy_seed)
    seq0 = [random_walk_action(g0) for _ in range(20)]
    seq1 = [random_walk_action(g1) for _ in range(20)]
    assert seq0 != seq1, "a different replicate must not regenerate the same command stream"
    assert cmds0[0] == seq0[0]


# ======================================================================
# The exogenous command generator (protocol §7.3)
# ======================================================================

def test_command_generator_is_exogenous():
    import inspect
    from seed_world import policy
    sig = inspect.signature(random_walk_action)
    assert list(sig.parameters) == ["rng"], "the policy takes ONLY an rng"
    src = inspect.getsource(policy)
    for forbidden in ("world", "percept", "pose", "collision", "geometry", "morphology",
                      "raycast", "binocular"):
        assert f"import {forbidden}" not in src and f"from seed_world.{forbidden}" not in src
    assert policy.POLICY_MANIFEST["uses_perception"] is False
    assert policy.POLICY_MANIFEST["uses_global_state"] is False


# ======================================================================
# Layout bank and roles (protocol §9.1, §9.2)
# ======================================================================

def test_bank_has_the_registered_roles_and_is_disjoint_from_stage_a():
    bank = OL.build_bank()
    assert len(bank) == 48
    assert len(OL.role_layout_ids(bank, cfg.ROLE_TRAIN)) == 32
    assert len(OL.role_layout_ids(bank, cfg.ROLE_VALIDATION)) == 8
    assert len(OL.role_layout_ids(bank, cfg.ROLE_CONFIRMATORY)) == 8
    assert OL.assert_disjoint_from_stage_a(bank)["disjoint"] is True


def test_sealed_confirmatory_layouts_cannot_be_opened():
    bank = OL.build_bank()
    sealed = OL.role_layout_ids(bank, cfg.ROLE_CONFIRMATORY)[0]
    with pytest.raises(PermissionError):
        OL.open_layout(bank, sealed)


def test_role_manifest_withholds_confirmatory_geometry():
    man = OL.build_role_manifest()["content"]
    assert {e["layout_id"] for e in man["layouts"]}.isdisjoint(
        {e["layout_id"] for e in man["sealed_layouts"]})
    for e in man["sealed_layouts"]:
        assert set(e) == {"layout_id", "role", "generation_seed", "geometry_sha256",
                          "registered_spawn_is_disc_valid", "geometry_withheld"}
        assert "canonical_geometry" not in e and "registered_spawn" not in e


# ======================================================================
# Initial poses (protocol §9.3)
# ======================================================================

def test_initial_poses_are_deterministic_and_jointly_valid(tiny):
    config, ctx, _ = tiny
    point, disc = A.build_arm(cfg.ARM_V01_DERIVED), A.build_arm(cfg.ARM_V02_BINOCULAR)
    for spec in _specs(ctx, config):
        world = OL.open_layout(ctx["bank"], spec.layout_id).world
        x, y, h, _ = ST.sample_initial_pose(world, spec.pose_seed)
        x2, y2, h2, _ = ST.sample_initial_pose(world, spec.pose_seed)
        assert (x, y, h) == (x2, y2, h2), "initial-pose sampling must be deterministic"
        assert point.is_valid_pose(world, x, y) and disc.is_valid_pose(world, x, y)
        assert C.min_surface_clearance(world, x, y) >= OL.BODY_RADIUS + C.CONTACT_EPS


# ======================================================================
# Pairing, divergence, and headings (protocol §7.4, §12)
# ======================================================================

def test_arms_share_commands_and_headings_but_diverge_in_position(tiny):
    config, ctx, enc = tiny
    a = _bank(cfg.ARM_V01_DERIVED, ctx, config, enc)
    b = _bank(cfg.ARM_V02_BINOCULAR, ctx, config, enc)
    assert [(s.x, s.y, s.heading) for s in a.streams] == \
           [(s.x, s.y, s.heading) for s in b.streams], "identical starting poses"

    any_divergence = False
    for _ in range(config.total_steps):
        ba, bb = a.step(), b.step()
        assert np.array_equal(ba.action, bb.action), "attempted commands must be identical"
        for da, db in zip(ba.diagnostics, bb.diagnostics):
            assert da["paired_command_id"] == db["paired_command_id"]
            assert da["heading_t"] == db["heading_t"]
            assert da["heading_t1"] == db["heading_t1"], "rotation is never blocked"
            assert da["realized_rotation"] == da["attempted_rotation"]
            if da["pose_t1"][:2] != db["pose_t1"][:2]:
                any_divergence = True
                assert da["realized_transition_id"] != db["realized_transition_id"]
    assert any_divergence, "the point and the disc must realize different positions"


def test_realized_transition_id_differs_only_when_the_pose_differs():
    pid = A.paired_command_id(replicate=0, layout_id="orw_layout_000", stream_id=0,
                              timestep=0, turn=0.1, forward=0.3)
    same = (1.0, 2.0, 0.5)
    assert A.realized_transition_id(arm_id="a", paired_id=pid, pose_t=same, pose_t1=same) != \
           A.realized_transition_id(arm_id="b", paired_id=pid, pose_t=same, pose_t1=same)


# ======================================================================
# Movement semantics (protocol §12.2)
# ======================================================================

def test_point_slide_collides_and_slides_tangentially():
    from seed_world.geometry import World
    w = World(width=10.0, height=10.0)
    # Head straight into the +x wall from very close: blocked, no tangential motion.
    x, y, coll, slid = A.point_slide_move(w, 9.9, 5.0, 1.0, 0.0)
    assert coll and x < 10.0 and abs(y - 5.0) < 1e-9 and not slid
    # Oblique approach: blocked in x, still sliding along the wall in y.
    x, y, coll, slid = A.point_slide_move(w, 9.9, 5.0, 1.0, 1.0)
    assert coll and slid and y > 5.0 and x < 10.0


def test_realized_pose_validity_uses_the_movers_own_invariant():
    """A disc resting exactly at its standoff is legal, and must not be called invalid.

    ``collision.swept_disc_move`` is designed to stop the centre at ``r + CONTACT_EPS`` and
    asserts only ``clearance >= r - CONTACT_EPS``; floating point puts a resting contact a
    fraction of a ULP under the *spawn* threshold. Post-move validity therefore asserts what
    the authoritative solver guarantees, while spawn validity stays strict. Conflating the
    two produced a real false failure across the 32-layout bank, so it is pinned here.
    """
    arm = A.build_arm(cfg.ARM_V02_BINOCULAR)
    world = OL.build_bank()[0].world
    # Drive the disc hard into a wall so it comes to rest exactly on the standoff.
    x, y = C.swept_disc_move(world, 1.0, 10.0, -5.0, 0.0, arm.morphology.radius)
    clearance = C.min_surface_clearance(world, x, y)
    assert clearance >= arm.morphology.radius - C.CONTACT_EPS
    assert arm.is_valid_realized_pose(world, x, y), "a resting contact is a legal pose"
    # Genuinely invalid states are still rejected by both predicates.
    assert not arm.is_valid_realized_pose(world, -1.0, 10.0)
    assert not arm.is_valid_pose(world, -1.0, 10.0)


def test_every_realized_pose_stays_valid_for_its_body(tiny):
    config, ctx, enc = tiny
    for arm_id in cfg.ARMS:
        arm = A.build_arm(arm_id)
        bank = _bank(arm_id, ctx, config, enc)
        for _ in range(config.total_steps):
            bank.step()
            for st in bank.streams:
                assert arm.is_valid_realized_pose(st.world, st.x, st.y)


def test_streams_are_persistent_and_never_reset(tiny):
    config, ctx, enc = tiny
    bank = _bank(cfg.ARM_V02_BINOCULAR, ctx, config, enc)
    starts = [(s.x, s.y) for s in bank.streams]
    prev_t1 = None
    for step in range(1, config.total_steps + 1):
        batch = bank.step()
        for d, st in zip(batch.diagnostics, bank.streams):
            assert d["stream_timestep"] == step - 1
            assert st.timestep == step
            assert d["pose_t1"] == [st.x, st.y, st.heading]
        if prev_t1 is not None:
            for d, p in zip(batch.diagnostics, prev_t1):
                assert d["pose_t"] == p, "pose_t must be the previous pose_t1 exactly"
        prev_t1 = [d["pose_t1"] for d in batch.diagnostics]
    assert bank.movement_summary()["resets_performed"] == 0
    assert bank.movement_summary()["reset_policy"] == "none"
    assert starts != [(s.x, s.y) for s in bank.streams]


def test_streams_are_balanced_across_training_layouts(tiny):
    config, ctx, enc = tiny
    bank = _bank(cfg.ARM_V01_DERIVED, ctx, config, enc)
    counts = bank.layout_stream_counts()
    assert set(counts.values()) == {config.streams_per_train_layout}
    assert len(counts) == config.n_train_layouts


# ======================================================================
# Latent caching (protocol §8.4)
# ======================================================================

def test_cached_latent_equals_uncached_encoding(tiny):
    config, ctx, enc = tiny
    for arm_id in cfg.ARMS:
        arm = A.build_arm(arm_id)
        bank = _bank(arm_id, ctx, config, enc)
        bank.step()
        for st in bank.streams[:4]:
            fresh = arm.assemble_latent(
                A.encode_many(enc, arm.strips(st.world, st.renderer, st.x, st.y, st.heading),
                              allow_batch=False))
            assert np.array_equal(st.z, fresh), "the cached latent must be exact"


def test_batch_z_t_is_the_previous_z_t1(tiny):
    config, ctx, enc = tiny
    bank = _bank(cfg.ARM_V01_DERIVED, ctx, config, enc)
    first = bank.step()
    second = bank.step()
    assert np.array_equal(second.z_t, first.z_t1)


# ======================================================================
# Exposure accounting (protocol §8.6)
# ======================================================================

def test_exposure_accounting_is_exact_and_replay_free(tiny):
    config, ctx, enc = tiny
    bank = _bank(cfg.ARM_V02_BINOCULAR, ctx, config, enc)
    acct = EX.ExposureAccountant(batch_size=config.batch_size, n_streams=config.batch_size,
                                 total_steps=config.total_steps)
    for step in range(1, config.total_steps + 1):
        acct.record_batch(bank.step().diagnostics)
        snap = acct.snapshot()
        assert snap["examples_presented"] == config.batch_size * step
        assert snap["generated_transitions"] == config.batch_size * step
        assert snap["distinct_transitions"] == config.batch_size * step
        assert snap["replay_ratio"] == 0 and snap["observed_reuse"] == 0


def test_formal_arithmetic_at_steps_1_and_1000():
    acct = EX.ExposureAccountant()
    assert acct.expected_at(1) == {"examples_presented": 256, "generated_transitions": 256,
                                   "distinct_transitions": 256}
    assert acct.expected_at(1000) == {"examples_presented": 256_000,
                                      "generated_transitions": 256_000,
                                      "distinct_transitions": 256_000}
    arith = cfg.registered_arithmetic()
    assert arith["generated_training_transitions"] == 256_000
    assert arith["v0_1_distinct_training_transitions"] == 280_000
    assert arith["absolute_difference_fewer"] == 24_000
    assert arith["fraction_of_v0_1_pct"] == 91.43
    assert arith["relative_shortfall_pct"] == 8.57


def test_a_repeated_transition_identity_is_rejected():
    acct = EX.ExposureAccountant(batch_size=1)
    d = {"paired_command_id": "p", "realized_transition_id": "r",
         "attempted_translation": 0.3, "realized_translation": 0.3,
         "collision": False, "sliding": False}
    acct.record_batch([dict(d)])
    with pytest.raises(EX.ExposureViolation):
        acct.record_batch([dict(d)])


def test_a_replay_buffer_is_refused():
    with pytest.raises(EX.ExposureViolation):
        EX.ExposureAccountant(replay_buffer_size=1024).assert_invariants()


# ======================================================================
# The registered schedule (protocol §10.2)
# ======================================================================

def test_registered_validation_grid():
    assert len(cfg.eligible_steps()) == 40
    assert len(cfg.validation_schedule()) == 41
    assert 0 not in cfg.eligible_steps()
    assert cfg.reference_window_steps() == (500, 525, 550, 575, 600, 625, 650, 675, 700)
    assert len(cfg.reference_window_steps()) == 9
    assert cfg.validation_schedule()[0] == 0


def test_no_stopping_rule_exists_anywhere_in_the_online_stack():
    import inspect
    for mod in (cfg, EX, R, ST):
        src = inspect.getsource(mod).lower()
        assert "is_plateaued" not in src, f"{mod.__name__} must not use the plateau rule"
