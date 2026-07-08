"""Tests for the tail metrics (local-sensitivity distribution) in diagnostics.py.

The tail is the H1-border probe: poses where the encoder amplifies a small INPUT
change disproportionately. Running against the stub is a SELF-TEST OF THE TOOL,
not evidence about H1 -- these tests assert the tool behaves correctly and
honestly (input-relative sensitivity, geometric/encoder-independent regimes,
axes kept separate, correct stats, the honesty warning), nothing about geometry.
"""

import inspect
import json
import math
import warnings

import numpy as np
import pytest

from seed_world.diagnostics import (
    DEFAULT_N_EPS,
    DEFAULT_TRANSLATION_FRAC,
    DEFAULT_WALL_MARGIN,
    REGIMES,
    _render_encode,
    _sensitivity_ratio,
    _summarize_distribution,
    _tail_dominates,
    classify_pose_regime,
    regime_features,
    run_tail_sensitivity_diagnostic,
    sample_base_poses,
)
from seed_world.perception import Encoder, HorizonRenderer, StubEncoder
from seed_world.world import Agent, DEFAULT_SENSOR, World, square

THREE_AXES = ("translation_forward", "translation_lateral", "rotation")
DENOMS = ("input_dist", "input_image")


def demo_world() -> World:
    return World(width=20.0, height=20.0,
                 objects=(square((10.0, 10.0), 3.0), square((6.0, 15.0), 2.0)))


class TinyEncoder(Encoder):
    """A different encoder (non-stub) to prove regime classification ignores it."""

    @property
    def embedding_dim(self) -> int:
        return 5

    def encode(self, image):
        return np.asarray(image, dtype=np.float32).reshape(-1)[:5]


def _run(world, encoder, **kw):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return run_tail_sensitivity_diagnostic(world, encoder, **kw)


# ==========================================================================
# 1. Regime classification: geometric, deterministic, encoder-INDEPENDENT
# ==========================================================================

def test_regime_classification_is_encoder_independent():
    """The anti-circularity guarantee: regime depends on geometry, not the encoder."""
    world = demo_world()
    kw = dict(n_base_poses=20, seed=3)
    a = _run(world, StubEncoder(embedding_dim=128), **kw)
    b = _run(world, StubEncoder(embedding_dim=32), **kw)
    c = _run(world, TinyEncoder(), **kw)
    # Same poses (same seed) -> identical regime labels regardless of encoder.
    assert a.pose_regimes == b.pose_regimes == c.pose_regimes
    # ...while the measured sensitivity IS free to differ across encoders.
    assert a.distributions != c.distributions


def test_classify_takes_no_encoder():
    """Structural anti-circularity: the classifier cannot even see an encoder."""
    params = set(inspect.signature(classify_pose_regime).parameters)
    assert "encoder" not in params
    params_f = set(inspect.signature(regime_features).parameters)
    assert "encoder" not in params_f


def test_regime_classification_is_deterministic():
    world = demo_world()
    a = _run(world, StubEncoder(), n_base_poses=16, seed=11)
    b = _run(world, StubEncoder(), n_base_poses=16, seed=11)
    assert a.pose_regimes == b.pose_regimes


def test_regime_bands_respect_world_geometry():
    """A border pose genuinely has an object silhouette; interior/near-surface don't."""
    band = 0.15 * math.hypot(20.0, 20.0)  # ~4.24

    # BORDER: facing a square with the far wall behind it -> big depth step.
    world = World(width=20.0, height=20.0, objects=(square((10.0, 10.0), 3.0),))
    border_pose = Agent(x=3.0, y=10.0, heading=0.0)  # looks +x straight at the square
    feats = regime_features(world, border_pose)
    assert feats["n_object_rays"] > 0                       # an object is actually in view
    assert feats["max_object_depth_ratio"] >= 0.5           # and it occludes a far surface
    assert classify_pose_regime(world, border_pose, near_surface_band=band) == "border"

    # NEAR-SURFACE: hugging a bare wall, no object in view (nearest VISIBLE surface close).
    empty = World(width=20.0, height=20.0)
    near_pose = Agent(x=2.0, y=10.0, heading=math.pi)       # faces the x=0 wall, ~2 units
    nf = regime_features(empty, near_pose)
    assert nf["n_object_rays"] == 0                         # no object -> cannot be border
    assert nf["min_visible_dist"] < band
    assert classify_pose_regime(empty, near_pose, near_surface_band=band) == "near_surface"

    # INTERIOR: open view from the centre, nearest visible surface far.
    interior_pose = Agent(x=10.0, y=10.0, heading=0.0)
    itf = regime_features(empty, interior_pose)
    assert itf["min_visible_dist"] > band
    assert classify_pose_regime(empty, interior_pose, near_surface_band=band) == "interior"


def test_border_needs_an_object_not_just_a_wall():
    """A convex empty room has no occlusion border anywhere (walls don't occlude)."""
    empty = World(width=20.0, height=20.0)
    band = 0.15 * math.hypot(20.0, 20.0)
    for hdg in np.linspace(0, 2 * math.pi, 12, endpoint=False):
        r = classify_pose_regime(empty, Agent(x=10.0, y=10.0, heading=float(hdg)),
                                 near_surface_band=band)
        assert r != "border"


# ==========================================================================
# 2. Sensitivity is INPUT-relative (not action magnitude)
# ==========================================================================

def test_sensitivity_ratio_is_input_relative():
    # Tiny input change but a big embedding jump -> HIGH sensitivity (fracture).
    assert _sensitivity_ratio(10.0, 0.01) == pytest.approx(1000.0)
    # Both change proportionally -> LOW, constant sensitivity.
    assert _sensitivity_ratio(0.02, 0.01) == pytest.approx(2.0)
    assert _sensitivity_ratio(5.0, 5.0) == pytest.approx(1.0)
    # Scaling d_z and d_x together leaves the ratio unchanged: it is a RATIO to the
    # input, never a function of the action magnitude.
    assert _sensitivity_ratio(20.0, 0.02) == pytest.approx(_sensitivity_ratio(10.0, 0.01))
    # Exact-degenerate input change is dropped (NaN), but a tiny nonzero one is kept.
    assert math.isnan(_sensitivity_ratio(5.0, 0.0))
    assert math.isfinite(_sensitivity_ratio(5.0, 1e-9))


def test_pipeline_sensitivity_divides_by_input_not_eps():
    """A stored sample equals d(embed)/d(input), and is NOT d(embed)/eps."""
    world = demo_world()
    sensor = DEFAULT_SENSOR
    n, seed = 6, 5
    res = _run(world, StubEncoder(), n_base_poses=n, seed=seed)

    # Reconstruct the pose set + forward perturbation exactly as the diagnostic did.
    t_max = DEFAULT_TRANSLATION_FRAC * min(world.width, world.height)
    teps = np.linspace(t_max / DEFAULT_N_EPS, t_max, DEFAULT_N_EPS)
    margin = DEFAULT_WALL_MARGIN + float(teps.max())
    poses = sample_base_poses(world, n, margin, seed=seed)
    renderer = HorizonRenderer(render_range=math.hypot(world.width, world.height))
    enc = StubEncoder()

    eps0 = float(teps[0])
    d0, img0, e0 = _render_encode(world, poses[0], sensor, renderer, enc)
    moved = poses[0].moved_forward(eps0, world=world, margin=DEFAULT_WALL_MARGIN)
    d1, img1, e1 = _render_encode(world, moved, sensor, renderer, enc)
    el2 = float(np.linalg.norm(e1 - e0))
    dimg = float(np.linalg.norm(img1 - img0))
    s_input = el2 / dimg

    regime0 = res.pose_regimes[0]
    stored = res.samples["translation_forward"]["input_image"][regime0]
    # The input-relative value must appear among that regime's stored samples.
    assert min(abs(v - s_input) for v in stored) < 1e-9
    # And it must NOT be the action-relative value d(embed)/eps.
    assert abs(s_input - el2 / eps0) > 1e-9


# ==========================================================================
# 3. The three axes stay separate
# ==========================================================================

def test_three_axes_are_separate_and_not_pooled():
    res = _run(demo_world(), StubEncoder(), n_base_poses=12, seed=1)
    assert set(res.distributions.keys()) == set(THREE_AXES)
    for axis in THREE_AXES:
        assert set(res.distributions[axis].keys()) == set(DENOMS)
        for denom in DENOMS:
            assert set(res.distributions[axis][denom].keys()) == set(REGIMES)
    # Rotation and translation are genuinely distinct distributions (not merged).
    rot = res.distributions["rotation"]["input_image"]["border"]
    fwd = res.distributions["translation_forward"]["input_image"]["border"]
    assert rot != fwd


# ==========================================================================
# 4. Distribution summary statistics are correct on a known fixture
# ==========================================================================

def test_distribution_summary_stats_on_known_fixture():
    a = np.arange(0.0, 101.0)  # 0..100 inclusive
    s = _summarize_distribution(a, percentiles=(90.0, 95.0, 99.0, 99.5),
                                robust_max_k=3)
    assert s["n"] == 101
    assert s["mean"] == pytest.approx(50.0)
    assert s["median"] == pytest.approx(50.0)
    assert s["p90"] == pytest.approx(90.0)
    assert s["p99"] == pytest.approx(99.0)
    assert s["p99_5"] == pytest.approx(99.5)
    # robust max = mean of the top 3 (100, 99, 98), NOT the raw max.
    assert s["robust_max"] == pytest.approx(99.0)
    assert s["raw_max"] == pytest.approx(100.0)


def test_summary_handles_empty():
    s = _summarize_distribution([])
    assert s["n"] == 0
    assert math.isnan(s["mean"]) and math.isnan(s["p99"]) and math.isnan(s["robust_max"])


# ==========================================================================
# 5. Tail-dominates-mean warning
# ==========================================================================

def test_tail_dominates_flag_on_synthetic_heavy_tail():
    heavy = np.array([1.0] * 95 + [1000.0] * 5)     # p99 ~ 1000, mean ~ 51
    assert _tail_dominates(_summarize_distribution(heavy), ratio=10.0) is True
    uniform = np.arange(1.0, 101.0)                  # p99 ~ 99, mean ~ 50
    assert _tail_dominates(_summarize_distribution(uniform), ratio=10.0) is False
    # Degenerate cases never flag.
    assert _tail_dominates(_summarize_distribution([]), ratio=10.0) is False


def test_result_exposes_tail_dominance_flags_field():
    res = _run(demo_world(), StubEncoder(), n_base_poses=10, seed=2)
    assert isinstance(res.tail_dominance_flags, list)


# ==========================================================================
# 6. Honesty gate -- non-reference warning fires AND is stored
# ==========================================================================

def test_non_reference_warning_fires_on_stub():
    with pytest.warns(UserWarning, match="NON-REFERENCE ENCODER"):
        res = run_tail_sensitivity_diagnostic(demo_world(), StubEncoder(),
                                              n_base_poses=8, seed=0)
    assert res.is_reference_geometry is False
    assert any("self-test of the tool" in w.lower() for w in res.warnings)


# ==========================================================================
# 7. Determinism, pose map, H1-border comparison, serialization
# ==========================================================================

def test_determinism_under_fixed_seed():
    world = demo_world()
    a = _run(world, StubEncoder(), n_base_poses=12, seed=42)
    b = _run(world, StubEncoder(), n_base_poses=12, seed=42)
    # NaN-aware comparison: empty stratification bins (e.g. an unpopulated refined
    # regime or cross-tab cell) summarize to NaN, and NaN != NaN would make a plain
    # dict-equality spuriously fail on a run that is in fact byte-for-byte
    # deterministic. json.dumps emits a literal "NaN" token, so identical structures
    # compare equal -- the correct determinism check.
    assert json.dumps(a.to_dict(), sort_keys=True) == json.dumps(b.to_dict(), sort_keys=True)


def test_high_sensitivity_pose_map():
    res = _run(demo_world(), StubEncoder(), n_base_poses=16, seed=7, n_top_poses=8)
    for denom in DENOMS:
        poses = res.high_sensitivity_poses[denom]
        assert len(poses) <= 8
        # Sorted strictly non-increasing by sensitivity.
        sens = [p["sensitivity"] for p in poses]
        assert sens == sorted(sens, reverse=True)
        for p in poses:
            assert set(p.keys()) == {"axis", "regime", "sensitivity", "x", "y",
                                     "heading", "eps"}
            assert p["axis"] in THREE_AXES
            assert p["regime"] in REGIMES
            assert math.isfinite(p["sensitivity"])


def test_h1_border_comparison_structure():
    res = _run(demo_world(), StubEncoder(), n_base_poses=18, seed=4)
    for axis in THREE_AXES:
        for denom in DENOMS:
            comp = res.h1_border_comparison[axis][denom]
            for stat in ("p99", "robust_max"):
                c = comp[stat]
                assert set(c.keys()) == {"interior", "near_surface", "border",
                                         "border_over_interior", "ordering_matches_h1"}
                # ordering flag is a bool when all three regimes are populated, else None.
                assert c["ordering_matches_h1"] in (True, False, None)


def test_json_serializable_and_samples_excluded():
    res = _run(demo_world(), StubEncoder(), n_base_poses=8, seed=0)
    d = res.to_dict()
    json.dumps(d)                       # must not raise (no numpy scalars leaking)
    assert "samples" not in d           # raw samples are in-memory only
    assert res.samples                   # ...but present on the object for plotting


def test_regime_counts_sum_to_n_poses():
    n = 20
    res = _run(demo_world(), StubEncoder(), n_base_poses=n, seed=9)
    assert sum(res.regime_counts.values()) == n
    assert len(res.pose_regimes) == n
