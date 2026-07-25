"""Render tests — strip rasterization + the v0.1 golden strip (torch-free, portable)."""

import json
import os

import numpy as np
import pytest

from seed_world.render import HorizonRenderer

_FIXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")


def test_render_shape_dtype_range():
    r = HorizonRenderer(render_range=28.284271247461902)
    img = r.render(np.linspace(0.5, 25.0, 64))
    assert img.shape == (64, 224)
    assert img.dtype == np.float32
    assert img.min() >= 0.0 and img.max() <= 1.0


def test_render_is_deterministic():
    r = HorizonRenderer(render_range=28.284271247461902)
    d = np.linspace(0.5, 25.0, 77)
    assert np.array_equal(r.render(d), r.render(d))


def test_render_respects_ray_ordering():
    # distances[0] is the agent's rightmost ray -> lands on the RIGHT image column.
    r = HorizonRenderer(render_range=30.0)
    d = np.full(64, 25.0)
    d[0] = 0.5                      # a near surface on the agent's far right
    img = r.render(d)
    near_col = img.mean(axis=0)     # per-column mean nearness
    assert near_col[-1] > near_col[0]   # right column brighter than left


def test_golden_strip_bit_identical_to_v0_1():
    # The v0.2 renderer, in v0.1 configuration, reproduces v0.1's strip bit-for-bit for the
    # same synthetic 64-ray input. Pure NumPy -> portable across environments.
    meta = json.load(open(os.path.join(_FIXTURES, "golden_meta.json"), encoding="utf-8"))
    distances = np.load(os.path.join(_FIXTURES, "golden_distances.npy"))
    golden_strip = np.load(os.path.join(_FIXTURES, "golden_strip.npy"))
    rc = meta["render"]
    r = HorizonRenderer(height=rc["height"], width=rc["width"], mapping=rc["mapping"],
                        render_range=rc["render_range"], knee_frac=rc["knee_frac"])
    strip = r.render(distances)
    assert strip.shape == tuple(meta["strip_shape"])
    assert strip.dtype == np.float32
    assert np.array_equal(strip, golden_strip), "v0.2 strip is not bit-identical to v0.1's"
