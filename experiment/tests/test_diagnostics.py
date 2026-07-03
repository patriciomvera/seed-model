"""Tests for seed_world.diagnostics: the perceptual smoothness pre-check.

Running against the stub is a self-test of the TOOL, not evidence about H1 --
these tests assert the tool behaves sanely and honestly, nothing about geometry.
"""

import math
import warnings

import numpy as np
import pytest

from seed_world.diagnostics import (
    DiagnosticResult,
    run_smoothness_diagnostic,
    sample_base_poses,
)
from seed_world.perception import Encoder, HorizonRenderer, StubEncoder
from seed_world.world import Agent, World, square


def demo_world() -> World:
    return World(width=20.0, height=20.0,
                 objects=(square((14.0, 10.0), 3.0), square((6.0, 14.0), 2.0)))


THREE_AXES = ("translation_forward", "translation_lateral", "rotation")


# --------------------------------------------------------------------------
# Structural caution flag (Part A)
# --------------------------------------------------------------------------

def test_stub_is_not_reference_geometry():
    assert StubEncoder().is_reference_geometry is False


def test_encoder_abc_defaults_to_non_reference():
    class BareEncoder(Encoder):
        @property
        def embedding_dim(self) -> int:
            return 4

        def encode(self, image):
            return np.zeros(4, dtype=np.float32)

    # A new encoder is non-reference unless it explicitly opts in.
    assert BareEncoder().is_reference_geometry is False


# --------------------------------------------------------------------------
# End-to-end + honesty
# --------------------------------------------------------------------------

def test_runs_end_to_end_with_all_three_axes_present():
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        res = run_smoothness_diagnostic(demo_world(), StubEncoder(),
                                        n_base_poses=10, seed=1)
    assert isinstance(res, DiagnosticResult)
    assert set(res.sweeps.keys()) == set(THREE_AXES)
    # Translation axes carry world-unit eps; rotation carries radians -- separate.
    assert res.sweeps["translation_forward"].unit == "world_units"
    assert res.sweeps["translation_lateral"].unit == "world_units"
    assert res.sweeps["rotation"].unit == "radians"
    # Both embedding metrics reported per eps row.
    row = res.sweeps["rotation"].per_eps[0]
    assert "embed_l2" in row and "embed_cosine" in row
    assert "input_dist_change" in row and "input_image_change" in row


def test_non_reference_warning_fires_on_stub():
    with pytest.warns(UserWarning, match="NON-REFERENCE ENCODER"):
        res = run_smoothness_diagnostic(demo_world(), StubEncoder(),
                                        n_base_poses=6, seed=0)
    assert res.is_reference_geometry is False
    assert any("not evidence about h1" in w.lower() for w in res.warnings)


def test_output_is_sane_and_monotone_ish_on_stub():
    """Stub is smooth: change should grow with eps and embed should track input."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        res = run_smoothness_diagnostic(demo_world(), StubEncoder(),
                                        n_base_poses=16, seed=2)
    for name in THREE_AXES:
        sp = res.sweeps[name].spearman
        # Bigger perturbation -> bigger input change (real geometry, encoder-free).
        assert sp["eps_vs_input_image"] > 0.5
        # On the trivially-smooth stub, embedding change tracks input change.
        assert sp["input_image_vs_embed_l2"] > 0.5
        # Per-unit sensitivity is finite and positive.
        assert res.sweeps[name].sensitivity["embed_l2_per_unit"] > 0.0


# --------------------------------------------------------------------------
# Input-side measurement is encoder-independent
# --------------------------------------------------------------------------

def test_input_side_is_encoder_independent():
    """Distance/image change must not depend on which encoder is used."""
    world = demo_world()

    class TinyEncoder(Encoder):
        @property
        def embedding_dim(self) -> int:
            return 5

        def encode(self, image):
            return np.asarray(image, dtype=np.float32).reshape(-1)[:5]

    kw = dict(n_base_poses=8, seed=7)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        a = run_smoothness_diagnostic(world, StubEncoder(embedding_dim=128), **kw)
        b = run_smoothness_diagnostic(world, StubEncoder(embedding_dim=32), **kw)
        c = run_smoothness_diagnostic(world, TinyEncoder(), **kw)

    for name in THREE_AXES:
        for res in (b, c):
            for ra, rr in zip(a.sweeps[name].per_eps, res.sweeps[name].per_eps):
                assert ra["input_dist_change"] == rr["input_dist_change"]
                assert ra["input_image_change"] == rr["input_image_change"]
        # ... while the embedding side is free to differ.
    assert a.sweeps["rotation"].per_eps[-1]["embed_l2"] != \
        c.sweeps["rotation"].per_eps[-1]["embed_l2"]


# --------------------------------------------------------------------------
# Determinism
# --------------------------------------------------------------------------

def test_determinism_under_fixed_seed():
    world = demo_world()
    kw = dict(n_base_poses=10, seed=123)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        a = run_smoothness_diagnostic(world, StubEncoder(), **kw)
        b = run_smoothness_diagnostic(world, StubEncoder(), **kw)
    assert a.to_dict() == b.to_dict()


def test_different_seed_changes_sampling():
    world = demo_world()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        a = run_smoothness_diagnostic(world, StubEncoder(), n_base_poses=10, seed=1)
        b = run_smoothness_diagnostic(world, StubEncoder(), n_base_poses=10, seed=2)
    assert a.to_dict() != b.to_dict()


# --------------------------------------------------------------------------
# Sampling respects world bounds and the clamp
# --------------------------------------------------------------------------

def test_sampling_respects_world_bounds():
    world = demo_world()
    margin = 2.0
    poses = sample_base_poses(world, n=200, margin=margin, seed=5)
    for p in poses:
        assert margin <= p.x <= world.width - margin
        assert margin <= p.y <= world.height - margin
        assert world.contains(p.x, p.y)


def test_perturbations_stay_in_bounds():
    """With margin = wall_margin + max_eps, no perturbation leaves the world."""
    world = demo_world()
    wall_margin, max_eps = 0.5, 1.5
    margin = wall_margin + max_eps
    poses = sample_base_poses(world, n=100, margin=margin, seed=9)
    for p in poses:
        fwd = p.moved_forward(max_eps, world=world, margin=wall_margin)
        lx, ly = -math.sin(p.heading), math.cos(p.heading)
        latx, laty = world.clamp(p.x + lx * max_eps, p.y + ly * max_eps, margin=wall_margin)
        for x, y in ((fwd.x, fwd.y), (latx, laty)):
            assert world.contains(x, y)


def test_sample_poses_rejects_bad_margin():
    world = World(width=10.0, height=10.0)
    with pytest.raises(ValueError):
        sample_base_poses(world, n=4, margin=6.0, seed=0)  # > half the dimension


def test_json_roundtrip_is_serializable():
    import json

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        res = run_smoothness_diagnostic(demo_world(), StubEncoder(),
                                        n_base_poses=6, seed=0)
    # to_dict must be plain-JSON serializable (no numpy scalars leaking through).
    json.dumps(res.to_dict())
