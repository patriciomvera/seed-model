"""Tests for STRATIFIED pose sampling in diagnostics.py (search, NOT classification).

Uniform pose sampling gives very few near_object poses (objects occupy little of the
world's area), so that H1-border-relevant tail is read on ~3 poses in the pilot --
statistically useless. Stratified sampling fills each REFINED regime to a minimum
count so the rare regimes can be measured with power.

The load-bearing guarantee these tests protect is ANTI-CONTAMINATION: stratification
changes ONLY which poses are drawn; the geometric classifier is untouched, so a pose's
regime is byte-identical whether it was reached via uniform or stratified sampling.
Running against the stub is a SELF-TEST OF THE TOOL, not evidence about H1: these tests
assert the search behaves and reports honestly, nothing about geometry-vs-encoder.
"""

import inspect
import json
import math
import warnings

import numpy as np
import pytest

from seed_world.diagnostics import (
    DEFAULT_NEAR_SURFACE_FRAC,
    REGIMES,
    REGIMES_REFINED,
    STRATIFY_REGIMES,
    classify_pose_regime,
    natural_regime_proportions,
    refine_pose_regime,
    run_tail_sensitivity_diagnostic,
    run_tail_sensitivity_multiseed,
    sample_base_poses,
    sample_base_poses_stratified,
)
from seed_world.perception import Encoder, StubEncoder
from seed_world.world import Agent, DEFAULT_SENSOR, World, square

THREE_AXES = ("translation_forward", "translation_lateral", "rotation")
DENOMS = ("input_dist", "input_image")
MARGIN = 1.0
BAND = DEFAULT_NEAR_SURFACE_FRAC * math.hypot(20.0, 20.0)  # ~4.24 on a 20x20 world


def all_regimes_world() -> World:
    """A 20x20 world whose objects make every refined regime reachable.

    Two squares give near_object + border poses; the open centre gives interior; the
    bare outer walls give near_wall. Small enough that near_object fills quickly.
    """
    return World(width=20.0, height=20.0,
                 objects=(square((10.0, 10.0), 3.0), square((6.0, 15.0), 2.0)))


class TinyEncoder(Encoder):
    """A different (non-stub) encoder, to prove sampling ignores the encoder entirely."""

    @property
    def embedding_dim(self) -> int:
        return 5

    def encode(self, image):
        return np.asarray(image, dtype=np.float32).reshape(-1)[:5]


def _run(world, encoder, **kw):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return run_tail_sensitivity_diagnostic(world, encoder, **kw)


def _run_ms(world, encoder, **kw):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return run_tail_sensitivity_multiseed(world, encoder, **kw)


# ==========================================================================
# 1. Stratified sampling FILLS each regime to the minimum (reachable scene)
# ==========================================================================

def test_stratified_fills_every_regime_to_the_minimum():
    world = all_regimes_world()
    min_n = 8
    strat = sample_base_poses_stratified(
        world, n_uniform_base=20, min_per_regime=min_n, margin=MARGIN, seed=0,
        near_surface_band=BAND, max_draws=50_000)
    # Every REFINED regime reached the floor...
    for rg in REGIMES_REFINED:
        assert strat.stratified_counts[rg] >= min_n, (rg, strat.stratified_counts)
        assert strat.quota_met[rg] is True
    # ...and the counts are self-consistent with the returned poses.
    assert len(strat.poses) == len(strat.refined_regimes) == len(strat.base_regimes)
    assert sum(strat.stratified_counts.values()) == len(strat.poses)
    for rg in REGIMES_REFINED:
        assert strat.refined_regimes.count(rg) == strat.stratified_counts[rg]
    # The base (3-regime) counts collapse from the refined ones exactly.
    assert (strat.stratified_counts_base["near_surface"]
            == strat.stratified_counts["near_wall"] + strat.stratified_counts["near_object"])
    # near_object was topped up beyond its natural share (the whole point).
    assert strat.n_extra > 0


def test_near_object_is_rare_naturally_but_powered_after_stratification():
    """The pilot problem, reproduced then fixed: near_object ~ a few % naturally, but
    stratification lifts it to the floor without touching the classifier."""
    world = all_regimes_world()
    nat = natural_regime_proportions(world, 3000, MARGIN, seed=0, near_surface_band=BAND)
    # near_object genuinely occupies little of the space (objects are small).
    assert nat["proportions_refined"]["near_object"] < 0.15
    # Yet a stratified draw with a modest base still reaches the floor for it.
    min_n = 10
    strat = sample_base_poses_stratified(
        world, n_uniform_base=30, min_per_regime=min_n, margin=MARGIN, seed=0,
        near_surface_band=BAND, max_draws=50_000)
    assert strat.stratified_counts["near_object"] >= min_n


def test_unreachable_regime_reports_unmet_quota_and_terminates():
    """No objects => near_object and border can never fill; the sampler must TERMINATE
    (bounded by max_draws) and report quota_met=False, not loop forever or pad."""
    empty = World(width=20.0, height=20.0)  # bare room: only interior + near_wall exist
    strat = sample_base_poses_stratified(
        empty, n_uniform_base=40, min_per_regime=5, margin=MARGIN, seed=0,
        near_surface_band=BAND, max_draws=2_000)
    assert strat.quota_met["near_object"] is False
    assert strat.quota_met["border"] is False
    # The reachable regimes still filled.
    assert strat.quota_met["interior"] is True
    assert strat.quota_met["near_wall"] is True
    # It stopped at the cap (never an infinite loop) and no unreachable pose was faked.
    assert strat.n_draws_total <= 2_000
    assert strat.stratified_counts["near_object"] == 0
    assert strat.stratified_counts["border"] == 0


def test_diagnostic_warns_on_unmet_stratified_quota():
    empty = World(width=20.0, height=20.0)
    with pytest.warns(UserWarning, match="STRATIFIED QUOTA UNMET"):
        run_tail_sensitivity_diagnostic(
            empty, StubEncoder(), n_base_poses=30, seed=0, sampling="stratified",
            min_per_regime=5, natural_sample_size=200, stratified_max_draws=1_500)


# ==========================================================================
# 2. ANTI-CONTAMINATION: classification byte-identical, uniform vs stratified
# ==========================================================================

def test_stratification_does_not_change_classification():
    """The sampler's own labels equal an INDEPENDENT re-classification of its poses --
    stratification chose which poses to keep, never how they are labeled."""
    world = all_regimes_world()
    strat = sample_base_poses_stratified(
        world, n_uniform_base=25, min_per_regime=6, margin=MARGIN, seed=3,
        near_surface_band=BAND, max_draws=50_000)
    for a, base_lbl, ref_lbl in zip(strat.poses, strat.base_regimes, strat.refined_regimes):
        base = classify_pose_regime(world, a, DEFAULT_SENSOR, near_surface_band=BAND)
        assert base == base_lbl                         # base regime unchanged
        assert refine_pose_regime(base, world, a) == ref_lbl  # refined regime unchanged


def test_pipeline_regimes_match_independent_classification_under_stratified():
    """Through the full diagnostic: pose_regimes/refined equal a fresh classification of
    the SAME reconstructed stratified poses (the diagnostic re-classified, unchanged)."""
    world = all_regimes_world()
    kw = dict(n_base_poses=25, seed=7, sampling="stratified", min_per_regime=6,
              natural_sample_size=300, stratified_max_draws=50_000)
    res = _run(world, StubEncoder(), **kw)

    # Reconstruct the exact stratified pose set the diagnostic drew (same seed pipeline).
    from seed_world.diagnostics import (
        DEFAULT_N_EPS, DEFAULT_TRANSLATION_FRAC, DEFAULT_WALL_MARGIN,
    )
    t_max = DEFAULT_TRANSLATION_FRAC * min(world.width, world.height)
    teps = np.linspace(t_max / DEFAULT_N_EPS, t_max, DEFAULT_N_EPS)
    margin = DEFAULT_WALL_MARGIN + float(teps.max())
    ss = np.random.SeedSequence(7)
    strat_seed, _ = (int(c.generate_state(1)[0]) for c in ss.spawn(2))
    strat = sample_base_poses_stratified(
        world, 25, 6, margin, seed=strat_seed, near_surface_band=BAND,
        max_draws=50_000)
    expected = [classify_pose_regime(world, a, DEFAULT_SENSOR, near_surface_band=BAND)
                for a in strat.poses]
    assert res.pose_regimes == expected


def test_stratified_regimes_are_encoder_independent():
    """Sampling and its regime labels are pure geometry: identical for any encoder,
    while the measured sensitivity is free to differ."""
    world = all_regimes_world()
    kw = dict(n_base_poses=25, seed=3, sampling="stratified", min_per_regime=6,
              natural_sample_size=200, stratified_max_draws=50_000)
    a = _run(world, StubEncoder(embedding_dim=128), **kw)
    b = _run(world, TinyEncoder(), **kw)
    assert a.pose_regimes == b.pose_regimes
    assert a.pose_regimes_refined == b.pose_regimes_refined
    assert a.stratified_sampling["stratified_counts_refined"] == \
        b.stratified_sampling["stratified_counts_refined"]
    assert a.natural_proportions == b.natural_proportions
    # ...but the sensitivity measured on those poses may differ across encoders.
    assert a.distributions != b.distributions


# ==========================================================================
# 3. NATURAL-PROPORTION recording is correct on a known scene
# ==========================================================================

def test_natural_proportions_match_an_independent_uniform_draw():
    """The recorded natural proportions equal a hand-rolled uniform draw + classify with
    the SAME seed/margin -- proving the separate-uniform-draw estimator is faithful."""
    world = all_regimes_world()
    n, seed = 400, 5
    nat = natural_regime_proportions(world, n, MARGIN, seed=seed, near_surface_band=BAND)

    poses = sample_base_poses(world, n, MARGIN, seed=seed)
    exp_base = {r: 0 for r in REGIMES}
    exp_ref = {r: 0 for r in REGIMES_REFINED}
    for a in poses:
        b = classify_pose_regime(world, a, DEFAULT_SENSOR, near_surface_band=BAND)
        exp_base[b] += 1
        exp_ref[refine_pose_regime(b, world, a)] += 1

    assert nat["n"] == n
    assert nat["counts"] == exp_base
    assert nat["counts_refined"] == exp_ref
    # Proportions are counts / n, and each set sums to 1 (a partition of the sample).
    for r in REGIMES:
        assert nat["proportions"][r] == pytest.approx(exp_base[r] / n)
    assert sum(nat["proportions"].values()) == pytest.approx(1.0)
    assert sum(nat["proportions_refined"].values()) == pytest.approx(1.0)
    # Refined proportions collapse to the base ones.
    assert (nat["proportions_refined"]["near_wall"]
            + nat["proportions_refined"]["near_object"]) == pytest.approx(
        nat["proportions"]["near_surface"])


def test_result_carries_both_stratified_counts_and_natural_proportions():
    """The output must carry BOTH the over-sampled stratified counts AND the natural
    proportions, clearly labeled and never conflated."""
    world = all_regimes_world()
    res = _run(world, StubEncoder(), n_base_poses=30, seed=1, sampling="stratified",
               min_per_regime=8, natural_sample_size=800, stratified_max_draws=50_000)
    # (a) stratified counts, measured with power.
    sc = res.stratified_sampling["stratified_counts_refined"]
    assert sc["near_object"] >= 8
    # (b) natural proportions, the honest context denominator.
    assert set(res.natural_proportions["proportions_refined"]) == set(REGIMES_REFINED)
    assert res.natural_proportions["n"] == 800
    # The two disagree for near_object (over-sampled vs its small natural share) -- that
    # divergence is exactly why both are reported.
    strat_share = sc["near_object"] / sum(sc.values())
    nat_share = res.natural_proportions["proportions_refined"]["near_object"]
    assert strat_share > nat_share


def test_uniform_mode_leaves_natural_proportions_empty():
    """In uniform mode the sample IS the natural distribution; the separate context
    draw is not run and the field is empty (documented behavior)."""
    res = _run(all_regimes_world(), StubEncoder(), n_base_poses=20, seed=0)
    assert res.sampling == "uniform"
    assert res.natural_proportions == {}
    assert res.stratified_sampling == {}


# ==========================================================================
# 4. DETERMINISM under fixed seed (single + multi-seed, stratified)
# ==========================================================================

def _json(d):
    return json.dumps(d, sort_keys=True)  # NaN-aware (empty bins -> literal "NaN")


def test_stratified_sampler_is_deterministic():
    world = all_regimes_world()
    kw = dict(n_uniform_base=20, min_per_regime=6, margin=MARGIN, seed=11,
              near_surface_band=BAND, max_draws=50_000)
    a = sample_base_poses_stratified(world, **kw)
    b = sample_base_poses_stratified(world, **kw)
    assert a.stratified_counts == b.stratified_counts
    assert a.n_draws_total == b.n_draws_total
    assert [(p.x, p.y, p.heading) for p in a.poses] == [(p.x, p.y, p.heading) for p in b.poses]


def test_stratified_single_seed_determinism():
    world = all_regimes_world()
    kw = dict(n_base_poses=24, seed=42, sampling="stratified", min_per_regime=6,
              natural_sample_size=300, stratified_max_draws=50_000)
    a = _run(world, StubEncoder(), **kw)
    b = _run(world, StubEncoder(), **kw)
    assert _json(a.to_dict()) == _json(b.to_dict())


def test_stratified_multiseed_determinism():
    world = all_regimes_world()
    kw = dict(seeds=(0, 1, 2), n_base_poses=20, sampling="stratified", min_per_regime=5,
              natural_sample_size=200, stratified_max_draws=50_000)
    a = _run_ms(world, StubEncoder(), **kw)
    b = _run_ms(world, StubEncoder(), **kw)
    assert _json(a.to_dict()) == _json(b.to_dict())


# ==========================================================================
# 5. EXISTING uniform-sampling behavior UNCHANGED (regression)
# ==========================================================================

def test_uniform_default_is_byte_identical_to_explicit_uniform():
    """The default path and an explicit sampling='uniform' produce identical output --
    the stratified feature did not perturb the uniform behavior."""
    world = all_regimes_world()
    default = _run(world, StubEncoder(), n_base_poses=20, seed=9)
    explicit = _run(world, StubEncoder(), n_base_poses=20, seed=9, sampling="uniform")
    assert _json(default.to_dict()) == _json(explicit.to_dict())


def test_uniform_pose_set_unchanged_by_new_arguments():
    """Passing the new stratified knobs but leaving sampling='uniform' must not change
    which poses are drawn (they are inert unless sampling='stratified')."""
    world = all_regimes_world()
    a = _run(world, StubEncoder(), n_base_poses=18, seed=4)
    b = _run(world, StubEncoder(), n_base_poses=18, seed=4, sampling="uniform",
             min_per_regime=999, natural_sample_size=5, stratified_max_draws=10)
    assert a.pose_regimes == b.pose_regimes
    assert _json(a.to_dict()) == _json(b.to_dict())


def test_sampling_mode_is_validated():
    with pytest.raises(ValueError):
        _run(all_regimes_world(), StubEncoder(), n_base_poses=8, seed=0,
             sampling="not_a_mode")


# ==========================================================================
# 6. Multi-seed pooling of stratified counts + natural proportions
# ==========================================================================

def test_multiseed_pools_stratified_counts_and_natural_proportions():
    world = all_regimes_world()
    seeds = (0, 1, 2)
    ms = _run_ms(world, StubEncoder(), seeds=seeds, n_base_poses=20,
                 sampling="stratified", min_per_regime=5, natural_sample_size=300,
                 stratified_max_draws=50_000)
    assert ms.sampling == "stratified"
    # Pooled stratified counts == sum of per-seed stratified counts.
    for rg in REGIMES_REFINED:
        pooled = ms.stratified_sampling["stratified_counts_refined"][rg]
        per_seed = sum(ms.per_seed_stratified_sampling[str(s)]
                       ["stratified_counts_refined"][rg] for s in seeds)
        assert pooled == per_seed
        # With every seed reaching the floor, the pool is >= n_seeds * min.
        assert pooled >= 5 * len(seeds)
    # Pooled natural counts == sum of per-seed natural counts; proportions sum to 1.
    for rg in REGIMES_REFINED:
        pooled_c = ms.natural_proportions["counts_refined"][rg]
        per_seed_c = sum(ms.per_seed_natural_proportions[str(s)]
                         ["counts_refined"][rg] for s in seeds)
        assert pooled_c == per_seed_c
    assert sum(ms.natural_proportions["proportions_refined"].values()) == pytest.approx(1.0)
    assert ms.stratified_sampling["stratify_regimes"] == list(STRATIFY_REGIMES)


def test_multiseed_uniform_leaves_sampling_context_empty():
    ms = _run_ms(all_regimes_world(), StubEncoder(), seeds=(0, 1), n_base_poses=12)
    assert ms.sampling == "uniform"
    assert ms.natural_proportions == {}
    assert ms.stratified_sampling == {}
    d = ms.to_dict()
    json.dumps(d)  # serializable
    assert d["natural_proportions"] == {}


# ==========================================================================
# 7. Structural: the sampler and natural-proportion recorder take NO encoder
# ==========================================================================

def test_sampler_and_natural_recorder_take_no_encoder():
    for fn in (sample_base_poses_stratified, natural_regime_proportions):
        assert "encoder" not in set(inspect.signature(fn).parameters)
