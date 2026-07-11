"""Tests for the FULL-RUN robustness additions in diagnostics.py:

  1. Bootstrap confidence intervals on tail metrics (p95/p99/robust_max) and on the
     between-regime tail RATIOS (near_object vs interior / near_wall).
  2. The PRE-COMMITTED decision rule -- three conditions evaluated mechanically to
     robust_signal true/false/inconclusive.
  3. The wall-vs-object type split of the enters/leaves transition labels.

These exist because a point p99 of 49.61 turned out to be an n=3 outlier: the CI
width and the decision rule are the guards. Running against the stub is a SELF-TEST
OF THE TOOL, not evidence about H1 -- these tests assert the machinery is correct,
deterministic, and honest, nothing about geometry.
"""

import json
import math
import warnings

import numpy as np
import pytest

from seed_world.diagnostics import (
    DEFAULT_DR_MIN_RATIO_FACTOR,
    ENTERS_LEAVES_BY_TYPE,
    REGIMES_REFINED,
    _bootstrap_ci,
    _bootstrap_ratio_ci,
    _intervals_overlap,
    build_regime_ratio_cis,
    build_tail_cis,
    compute_transition_labels,
    decision_rule_criteria,
    evaluate_decision_rule,
    run_tail_sensitivity_diagnostic,
    run_tail_sensitivity_multiseed,
)
from seed_world.perception import StubEncoder
from seed_world.world import Agent, World, square

THREE_AXES = ("translation_forward", "translation_lateral", "rotation")
DENOMS = ("input_dist", "input_image")


def demo_world() -> World:
    return World(width=20.0, height=20.0,
                 objects=(square((10.0, 10.0), 3.0), square((6.0, 15.0), 2.0)))


def _run(world, encoder, **kw):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return run_tail_sensitivity_diagnostic(world, encoder, **kw)


def _run_ms(world, encoder, **kw):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return run_tail_sensitivity_multiseed(world, encoder, **kw)


# ==========================================================================
# 1. Bootstrap CIs: deterministic, correct on a known fixture
# ==========================================================================

def test_bootstrap_ci_is_deterministic_under_fixed_seed():
    vals = np.random.default_rng(1).normal(10.0, 2.0, size=500)
    a = _bootstrap_ci(vals, "percentile", q=99.0,
                      rng=np.random.default_rng(0), n_resamples=500)
    b = _bootstrap_ci(vals, "percentile", q=99.0,
                      rng=np.random.default_rng(0), n_resamples=500)
    assert a == b
    assert a["lo"] <= a["point"] <= a["hi"]


def test_bootstrap_ci_width_orders_with_spread():
    """A distribution with larger spread yields a wider CI (the known-fixture check)."""
    rng = np.random.default_rng(7)
    tight = rng.normal(10.0, 0.5, size=800)
    wide = rng.normal(10.0, 5.0, size=800)
    ci_tight = _bootstrap_ci(tight, "percentile", q=95.0,
                             rng=np.random.default_rng(0), n_resamples=800)
    ci_wide = _bootstrap_ci(wide, "percentile", q=95.0,
                            rng=np.random.default_rng(0), n_resamples=800)
    width_tight = ci_tight["hi"] - ci_tight["lo"]
    width_wide = ci_wide["hi"] - ci_wide["lo"]
    assert width_wide > width_tight


def test_bootstrap_ci_nan_when_too_few_samples():
    ci = _bootstrap_ci([1.0, 2.0, 3.0], "percentile", q=99.0, min_n=10,
                       rng=np.random.default_rng(0))
    assert ci["n"] == 3
    assert math.isfinite(ci["point"])          # the point estimate is still reported
    assert math.isnan(ci["lo"]) and math.isnan(ci["hi"])   # ...but the CI is undefined


def test_bootstrap_ci_robust_max_matches_definition():
    a = np.arange(0.0, 101.0)
    ci = _bootstrap_ci(a, "robust_max", robust_max_k=3, rng=np.random.default_rng(0))
    assert ci["point"] == pytest.approx(99.0)   # mean of top 3 (100,99,98)


# ==========================================================================
# 2. Ratio-with-CI computes correctly
# ==========================================================================

def test_bootstrap_ratio_ci_point_matches_hand_computed():
    high = np.r_[np.zeros(90), np.full(10, 20.0)]   # p99 ~ 20
    ref = np.r_[np.zeros(90), np.full(10, 10.0)]    # p99 ~ 10
    r = _bootstrap_ratio_ci(high, ref, "percentile", q=99.0,
                            rng=np.random.default_rng(0), n_resamples=500)
    exp = float(np.percentile(high, 99.0) / np.percentile(ref, 99.0))
    assert r["ratio"] == pytest.approx(exp)
    assert r["lo"] <= r["ratio"] <= r["hi"]
    assert r["n_high"] == 100 and r["n_ref"] == 100


def test_intervals_overlap_logic():
    assert _intervals_overlap(0.0, 1.0, 0.5, 2.0) is True
    assert _intervals_overlap(0.0, 1.0, 1.5, 2.0) is False
    assert _intervals_overlap(0.0, 1.0, 1.0, 2.0) is True     # touching = overlap
    assert _intervals_overlap(float("nan"), 1.0, 0.0, 2.0) is None


def test_build_tail_cis_and_ratio_cis_structure():
    tree = {"rotation": {"input_image": {
        "interior": list(np.random.default_rng(0).normal(1.0, 0.2, 200)),
        "near_wall": list(np.random.default_rng(1).normal(1.0, 0.2, 200)),
        "near_object": list(np.random.default_rng(2).normal(3.0, 0.5, 200)),
        "border": list(np.random.default_rng(3).normal(2.0, 0.4, 200)),
    }}}
    cis = build_tail_cis(tree, ci_percentiles=(95.0, 99.0), n_resamples=300)
    for rg in REGIMES_REFINED:
        cell = cis["rotation"]["input_image"][rg]
        assert set(cell.keys()) == {"p95", "p99", "robust_max"}
        for stat in cell.values():
            assert set(stat.keys()) == {"point", "lo", "hi", "n", "ci_level"}
    ratios = build_regime_ratio_cis(tree, ratio_stat="p99", n_resamples=300)
    cell = ratios["rotation"]["input_image"]
    assert set(cell.keys()) == {"near_object_over_interior", "near_object_over_near_wall"}
    # near_object tail is ~3x interior here, so the point ratio should exceed 1.
    assert cell["near_object_over_interior"]["ratio"] > 1.5


# ==========================================================================
# 3. Decision rule: mechanical evaluation matches hand-computed pass/fail
# ==========================================================================

def _synthetic_seed_samples(high_vals, ref_vals, axis="rotation", denom="input_image"):
    """One seed's samples_refined tree with only the two regimes the rule reads."""
    return {axis: {denom: {"interior": list(ref_vals), "near_object": list(high_vals),
                           "near_wall": [], "border": []}}}


def test_decision_rule_all_pass_is_robust_true():
    # near_object clearly > interior in every seed, big ratio, disjoint CIs.
    rng = np.random.default_rng(0)
    per_seed = [_synthetic_seed_samples(rng.normal(10.0, 0.3, 300),
                                        rng.normal(1.0, 0.1, 300)) for _ in range(3)]
    pooled = {"rotation": {"input_image": {
        rg: sum((s["rotation"]["input_image"][rg] for s in per_seed), [])
        for rg in REGIMES_REFINED}}}
    tail_cis = build_tail_cis(pooled, ci_percentiles=(95.0, 99.0), n_resamples=400)
    block = evaluate_decision_rule(per_seed, tail_cis, n_resamples=400)
    ev = block["evaluation"]
    assert ev["a_ratio_factor"]["pass"] is True
    assert ev["a_ratio_factor"]["ratio_point"] >= DEFAULT_DR_MIN_RATIO_FACTOR
    assert ev["b_ci_nonoverlap"]["pass"] is True
    assert ev["b_ci_nonoverlap"]["overlap"] is False
    assert ev["c_per_seed_ordering"]["pass"] is True
    assert ev["robust_signal"] == "true"


def test_decision_rule_fails_when_ratio_below_factor():
    # near_object only ~1.2x interior -> condition (a) fails -> robust_signal false.
    rng = np.random.default_rng(1)
    per_seed = [_synthetic_seed_samples(rng.normal(1.2, 0.02, 300),
                                        rng.normal(1.0, 0.02, 300)) for _ in range(3)]
    pooled = {"rotation": {"input_image": {
        rg: sum((s["rotation"]["input_image"][rg] for s in per_seed), [])
        for rg in REGIMES_REFINED}}}
    tail_cis = build_tail_cis(pooled, ci_percentiles=(95.0, 99.0), n_resamples=400)
    block = evaluate_decision_rule(per_seed, tail_cis, n_resamples=400)
    ev = block["evaluation"]
    assert ev["a_ratio_factor"]["pass"] is False       # ~1.2 < 1.5
    assert ev["robust_signal"] == "false"


def test_decision_rule_per_seed_ordering_catches_a_flipped_seed():
    """Pooled may look fine, but if ONE seed flips the ordering, (c) fails."""
    rng = np.random.default_rng(2)
    good = [_synthetic_seed_samples(rng.normal(10.0, 0.3, 300),
                                    rng.normal(1.0, 0.1, 300)) for _ in range(2)]
    flipped = _synthetic_seed_samples(rng.normal(1.0, 0.1, 300),   # near_object LOW
                                      rng.normal(10.0, 0.3, 300))  # interior HIGH
    per_seed = good + [flipped]
    pooled = {"rotation": {"input_image": {
        rg: sum((s["rotation"]["input_image"][rg] for s in per_seed), [])
        for rg in REGIMES_REFINED}}}
    tail_cis = build_tail_cis(pooled, ci_percentiles=(95.0, 99.0), n_resamples=400)
    block = evaluate_decision_rule(per_seed, tail_cis, n_resamples=400)
    ev = block["evaluation"]
    assert ev["c_per_seed_ordering"]["pass"] is False
    assert ev["c_per_seed_ordering"]["per_seed"]["2"]["holds"] is False
    assert ev["robust_signal"] == "false"


def test_decision_rule_inconclusive_on_empty_bin():
    # interior empty in a seed -> (c) undeterminable -> inconclusive.
    rng = np.random.default_rng(3)
    per_seed = [_synthetic_seed_samples(rng.normal(10.0, 0.3, 200), []) for _ in range(3)]
    pooled = {"rotation": {"input_image": {
        rg: sum((s["rotation"]["input_image"][rg] for s in per_seed), [])
        for rg in REGIMES_REFINED}}}
    tail_cis = build_tail_cis(pooled, n_resamples=200)
    block = evaluate_decision_rule(per_seed, tail_cis, n_resamples=200)
    assert block["evaluation"]["robust_signal"] == "inconclusive"


def test_decision_rule_criteria_are_pre_committed_and_named():
    crit = decision_rule_criteria()
    assert crit["axis"] == "rotation"
    assert crit["high_regime"] == "near_object"
    assert crit["ref_regime"] == "interior"
    assert crit["statistic"] == "p99"
    assert crit["min_ratio_factor"] == DEFAULT_DR_MIN_RATIO_FACTOR
    assert "PRE-COMMITTED" in crit["commitment_note"]
    assert set(crit["conditions"]) == {"a_ratio_factor", "b_ci_nonoverlap",
                                       "c_per_seed_ordering"}


def test_multiseed_stamps_decision_rule_block():
    ms = _run_ms(demo_world(), StubEncoder(), seeds=(0, 1, 2), n_base_poses=40,
                 sampling="stratified", min_per_regime=12, natural_sample_size=400,
                 n_resamples=300)
    assert "criteria" in ms.decision_rule and "evaluation" in ms.decision_rule
    assert ms.decision_rule["evaluation"]["robust_signal"] in ("true", "false",
                                                               "inconclusive")
    # CIs present on the multiseed result.
    assert ms.tail_cis["rotation"]["input_image"]["near_object"]["p99"]["n"] >= 0
    assert "near_object_over_interior" in ms.regime_ratio_cis["rotation"]["input_image"]


# ==========================================================================
# 4. Wall-enters vs object-enters split correct on hand-built transitions
# ==========================================================================

def test_object_enters_fires_not_wall_enters_on_bg_to_object():
    world = World(width=20.0, height=20.0, objects=(square((10.0, 10.0), 3.0),))
    before = Agent(x=10.0, y=3.0, heading=-math.pi / 2)  # looks at the y=0 wall
    after = Agent(x=10.0, y=3.0, heading=math.pi / 2)    # looks up at the square
    lab = compute_transition_labels(world, before, after)
    # A ray crossed background -> object: object_enters fires, wall_enters does NOT.
    assert lab.object_enters_fov is True
    assert lab.wall_enters_fov is False
    # The coarse label is retained and equals object_enters.
    assert lab.surface_enters_fov is True
    # And the reverse: the wall/background left those rays (wall_leaves), object did not.
    assert lab.wall_leaves_fov is True
    assert lab.object_leaves_fov is False


def test_object_leaves_fires_wall_enters_on_object_to_bg():
    world = World(width=20.0, height=20.0, objects=(square((10.0, 10.0), 3.0),))
    up = Agent(x=10.0, y=3.0, heading=math.pi / 2)      # square in view
    down = Agent(x=10.0, y=3.0, heading=-math.pi / 2)   # bare wall
    lab = compute_transition_labels(world, up, down)
    assert lab.object_leaves_fov is True
    assert lab.wall_enters_fov is True                  # wall/bg becomes nearest
    assert lab.object_enters_fov is False
    assert lab.surface_leaves_fov is True               # coarse retained


def test_no_type_events_when_hitset_unchanged():
    world = World(width=20.0, height=20.0, objects=(square((10.0, 10.0), 3.0),))
    before = Agent(x=3.0, y=10.0, heading=math.pi)      # bare wall, object off-cone
    after = Agent(x=3.0, y=9.0, heading=math.pi)
    lab = compute_transition_labels(world, before, after)
    for f in (lab.object_enters_fov, lab.object_leaves_fov,
              lab.wall_enters_fov, lab.wall_leaves_fov):
        assert f is False


def test_pipeline_reports_type_split_counts_and_tail_bins():
    res = _run(demo_world(), StubEncoder(), n_base_poses=30, seed=1, n_resamples=200)
    for axis in THREE_AXES:
        tc = res.transition_label_counts[axis]
        for k in ("object_enters_fov", "object_leaves_fov",
                  "wall_enters_fov", "wall_leaves_fov"):
            assert k in tc
        # Documented mirror in this single-wall-entity world.
        assert tc["object_enters_fov"] == tc["wall_leaves_fov"]
        assert tc["object_leaves_fov"] == tc["wall_enters_fov"]
        for denom in DENOMS:
            elt = res.distributions_by_transition[axis][denom]["enters_leaves_by_type"]
            assert set(elt.keys()) == set(ENTERS_LEAVES_BY_TYPE)


# ==========================================================================
# 5. Determinism + regression
# ==========================================================================

def _json(d):
    return json.dumps(d, sort_keys=True)


def test_full_run_shape_is_deterministic():
    kw = dict(seeds=(0, 1, 2), n_base_poses=40, sampling="stratified",
              min_per_regime=12, natural_sample_size=400, n_resamples=300)
    a = _run_ms(demo_world(), StubEncoder(), **kw)
    b = _run_ms(demo_world(), StubEncoder(), **kw)
    assert _json(a.to_dict()) == _json(b.to_dict())


def test_bootstrap_can_be_disabled():
    res = _run(demo_world(), StubEncoder(), n_base_poses=20, seed=0, bootstrap=False)
    assert res.tail_cis == {}
    assert res.regime_ratio_cis == {}
    assert res.config["bootstrap"]["enabled"] is False
    ms = _run_ms(demo_world(), StubEncoder(), seeds=(0, 1), n_base_poses=20,
                 bootstrap=False)
    assert ms.decision_rule == {}
    assert ms.tail_cis == {}


def test_existing_transition_labels_unchanged_by_the_split():
    """The coarse enters/leaves values are exactly what they were before the split."""
    world = World(width=20.0, height=20.0, objects=(square((10.0, 10.0), 3.0),))
    before = Agent(x=10.0, y=3.0, heading=-math.pi / 2)
    after = Agent(x=10.0, y=3.0, heading=math.pi / 2)
    lab = compute_transition_labels(world, before, after)
    # surface_enters == object_enters, surface_leaves == object_leaves (unchanged coarse).
    assert lab.surface_enters_fov == lab.object_enters_fov
    assert lab.surface_leaves_fov == lab.object_leaves_fov
    assert lab.hitset_changed is True
