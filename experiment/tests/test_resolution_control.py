"""Tests for the RESOLUTION-CONTROL experiment additions in diagnostics.py.

The experiment blinds the established near_object x rotation signal against one
reviewer objection: is it real encoder geometry, or an artifact of 64 rays sampling a
localized object coarsely? Three sensor conditions are measured over the SAME EXACT
base poses (identical coords+headings -- the load-bearing control), and a pre-committed
rule reads the resolution-matched (180deg/115ray) condition mechanically.

Running against the stub is a SELF-TEST OF THE TOOL, not evidence about H1 -- these
tests assert pose identity, resolution parity, the mechanical verdict, and determinism,
nothing about geometry.
"""

import json
import math
import warnings

import numpy as np
import pytest

from seed_world.diagnostics import (
    DEFAULT_RC_MIN_RATIO,
    RC_CONDITION_REFERENCE,
    RC_CONDITION_WIDE_COARSE,
    RC_CONDITION_WIDE_MATCHED,
    RC_DECISIVE_CONDITION,
    RC_NULL_RATIO,
    REGIMES_REFINED,
    build_stratified_pose_set,
    classify_pose_regime,
    evaluate_resolution_control,
    refine_pose_regime,
    resolution_control_criteria,
    run_tail_sensitivity_diagnostic,
)
from seed_world.perception import Encoder, StubEncoder
from seed_world.world import Sensor, World, square

BAND = 0.15 * math.hypot(20.0, 20.0)


def demo_world() -> World:
    return World(width=20.0, height=20.0,
                 objects=(square((10.0, 10.0), 3.0), square((6.0, 15.0), 2.0)))


class TinyEncoder(Encoder):
    @property
    def embedding_dim(self) -> int:
        return 5

    def encode(self, image):
        return np.asarray(image, dtype=np.float32).reshape(-1)[:5]


def _run(world, encoder, **kw):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return run_tail_sensitivity_diagnostic(world, encoder, **kw)


CONDITIONS = {
    RC_CONDITION_REFERENCE: Sensor(fov_deg=100.0, n_rays=64),
    RC_CONDITION_WIDE_COARSE: Sensor(fov_deg=180.0, n_rays=64),
    RC_CONDITION_WIDE_MATCHED: Sensor(fov_deg=180.0, n_rays=115),
}


# ==========================================================================
# 1. Resolution parity: 180/115 matches 100/64 deg/ray; 180/64 is coarser
# ==========================================================================

def test_resolution_parity_of_the_matched_condition():
    ref = 100.0 / 64          # 1.5625 deg/ray
    matched = 180.0 / 115     # 1.5652 deg/ray -- resolution-matched
    coarse = 180.0 / 64       # 2.8125 deg/ray -- deliberately coarser
    assert abs(matched - ref) / ref < 0.01          # within 1% => matched
    assert coarse / ref > 1.7                        # ~1.8x => genuinely coarser
    # The named conditions carry those exact sensors.
    assert CONDITIONS[RC_CONDITION_REFERENCE].n_rays == 64
    assert CONDITIONS[RC_CONDITION_WIDE_MATCHED].n_rays == 115
    assert RC_DECISIVE_CONDITION == RC_CONDITION_WIDE_MATCHED


# ==========================================================================
# 2. IDENTICAL base poses across the three conditions (load-bearing control)
# ==========================================================================

def _build_and_run_all():
    world = demo_world()
    ref_sensor = CONDITIONS[RC_CONDITION_REFERENCE]
    ps = build_stratified_pose_set(world, seeds=(0, 1, 2), n_base_poses=30,
                                   min_per_regime=10, sensor=ref_sensor)
    results = {}
    for name, sen in CONDITIONS.items():
        results[name] = _run(world, StubEncoder(), sensor=sen,
                             base_poses=ps["poses"], base_pose_regimes=ps["base_regimes"],
                             base_pose_regimes_refined=ps["refined_regimes"],
                             bootstrap=True, n_resamples=250)
    return ps, results


def test_base_poses_identical_across_all_three_conditions():
    ps, results = _build_and_run_all()
    xyh = [results[n].base_poses_xyh for n in CONDITIONS]
    # Byte-identical pose arrays across every condition -- the only variable is the sensor.
    assert xyh[0] == xyh[1] == xyh[2]
    assert xyh[0] == ps["poses_xyh"]
    assert len(xyh[0]) == ps["n_poses"] > 0
    # Each condition reports its OWN sensor (that IS what differs).
    assert results[RC_CONDITION_REFERENCE].config["sensor"]["fov_deg"] == 100.0
    assert results[RC_CONDITION_WIDE_MATCHED].config["sensor"]["n_rays"] == 115


def test_regime_labels_fixed_from_reference_not_recomputed_per_condition():
    """The near_object membership is the reference sensor's, identical across conditions
    (a pose that is near_object under 100/64 stays near_object under 180/115)."""
    ps, results = _build_and_run_all()
    ref_refined = results[RC_CONDITION_REFERENCE].pose_regimes_refined
    for name in CONDITIONS:
        assert results[name].pose_regimes_refined == ref_refined
        assert results[name].sampling == "provided"


def test_provided_labels_match_reference_classification():
    """The injected labels ARE the reference classifier's output (anti-contamination)."""
    world = demo_world()
    ref_sensor = CONDITIONS[RC_CONDITION_REFERENCE]
    ps = build_stratified_pose_set(world, seeds=(0,), n_base_poses=20, min_per_regime=6,
                                   sensor=ref_sensor)
    for a, base_lbl, ref_lbl in zip(ps["poses"], ps["base_regimes"], ps["refined_regimes"]):
        b = classify_pose_regime(world, a, ref_sensor, near_surface_band=ps["near_surface_band"])
        assert b == base_lbl
        assert refine_pose_regime(b, world, a, ref_sensor) == ref_lbl


# ==========================================================================
# 3. Decision rule evaluates mechanically -- survives / collapses / inconclusive
# ==========================================================================

def _ratio_ci(ratio, lo, hi):
    return {"ratio": ratio, "lo": lo, "hi": hi}


def test_effect_survives_true_on_synthetic_high_ratio_disjoint_ci():
    per_cond = {
        RC_CONDITION_REFERENCE: _ratio_ci(3.2, 2.5, 4.1),
        RC_CONDITION_WIDE_COARSE: _ratio_ci(2.9, 2.2, 3.6),
        RC_CONDITION_WIDE_MATCHED: _ratio_ci(3.0, 2.4, 3.7),   # >= 2.0 AND CI excludes 1.0
    }
    ev = evaluate_resolution_control(per_cond)["evaluation"]
    assert ev["effect_survives"] == "true"
    assert ev["decisive_condition"] == RC_CONDITION_WIDE_MATCHED
    assert ev["ci_excludes_null"] is True


def test_effect_collapses_false_when_ratio_below_threshold():
    per_cond = {
        RC_CONDITION_REFERENCE: _ratio_ci(3.2, 2.5, 4.1),
        RC_CONDITION_WIDE_MATCHED: _ratio_ci(1.4, 1.1, 1.7),   # < 2.0 -> collapses
    }
    ev = evaluate_resolution_control(per_cond)["evaluation"]
    assert ev["effect_survives"] == "false"


def test_effect_collapses_false_when_ci_overlaps_one():
    per_cond = {
        RC_CONDITION_WIDE_MATCHED: _ratio_ci(2.5, 0.8, 4.0),   # ratio ok but CI spans 1.0
    }
    ev = evaluate_resolution_control(per_cond)["evaluation"]
    assert ev["ci_excludes_null"] is False
    assert ev["effect_survives"] == "false"


def test_effect_inconclusive_on_empty_decisive_bin():
    per_cond = {
        RC_CONDITION_REFERENCE: _ratio_ci(3.2, 2.5, 4.1),
        RC_CONDITION_WIDE_MATCHED: _ratio_ci(float("nan"), float("nan"), float("nan")),
    }
    ev = evaluate_resolution_control(per_cond)["evaluation"]
    assert ev["effect_survives"] == "inconclusive"


def test_decision_rule_boundary_is_inclusive_at_threshold():
    # ratio exactly at the threshold, CI just above 1.0 -> survives (>= is inclusive).
    per_cond = {RC_CONDITION_WIDE_MATCHED: _ratio_ci(DEFAULT_RC_MIN_RATIO, 1.01, 3.0)}
    ev = evaluate_resolution_control(per_cond)["evaluation"]
    assert ev["effect_survives"] == "true"


def test_criteria_are_pre_committed_and_named():
    crit = resolution_control_criteria()
    assert crit["decisive_condition"] == RC_CONDITION_WIDE_MATCHED
    assert crit["high_regime"] == "near_object"
    assert crit["ref_regime"] == "interior"
    assert crit["axis"] == "rotation"
    assert crit["statistic"] == "p99"
    assert crit["min_ratio"] == DEFAULT_RC_MIN_RATIO
    assert crit["null_ratio"] == RC_NULL_RATIO
    assert "PRE-COMMITTED" in crit["commitment_note"]


def test_full_pipeline_emits_a_verdict_over_real_conditions():
    ps, results = _build_and_run_all()
    per_cond = {
        name: results[name].regime_ratio_cis["rotation"]["input_image"]["near_object_over_interior"]
        for name in CONDITIONS
    }
    block = evaluate_resolution_control(per_cond)
    assert block["evaluation"]["effect_survives"] in ("true", "false", "inconclusive")
    # The block reports every condition (full picture), not just the decisive one.
    assert set(block["evaluation"]["per_condition_ratio_ci"]) == set(CONDITIONS)
    json.dumps(block)   # serializable


# ==========================================================================
# 4. build_stratified_pose_set: pools across seeds, labels present, reproducible
# ==========================================================================

def test_pose_set_pools_across_seeds_and_labels_align():
    world = demo_world()
    ps = build_stratified_pose_set(world, seeds=(0, 1, 2), n_base_poses=25,
                                   min_per_regime=8, sensor=CONDITIONS[RC_CONDITION_REFERENCE])
    n = ps["n_poses"]
    assert len(ps["poses"]) == len(ps["base_regimes"]) == len(ps["refined_regimes"]) == n
    assert len(ps["poses_xyh"]) == n
    # near_object filled across the pool (>= min_per_regime * n_seeds since each seed fills).
    assert ps["regime_counts_refined"]["near_object"] >= 8 * 3
    assert sum(ps["regime_counts_refined"].values()) == n
    assert set(ps["per_seed_stratified_counts"]) == {"0", "1", "2"}


def test_pose_set_is_deterministic():
    world = demo_world()
    kw = dict(seeds=(0, 1, 2), n_base_poses=20, min_per_regime=6,
              sensor=CONDITIONS[RC_CONDITION_REFERENCE])
    a = build_stratified_pose_set(world, **kw)
    b = build_stratified_pose_set(world, **kw)
    assert a["poses_xyh"] == b["poses_xyh"]
    assert a["refined_regimes"] == b["refined_regimes"]


# ==========================================================================
# 5. Determinism + regression
# ==========================================================================

def _json(d):
    return json.dumps(d, sort_keys=True)


def test_provided_run_is_deterministic():
    world = demo_world()
    ps = build_stratified_pose_set(world, seeds=(0, 1), n_base_poses=20, min_per_regime=6,
                                   sensor=CONDITIONS[RC_CONDITION_REFERENCE])
    kw = dict(sensor=CONDITIONS[RC_CONDITION_WIDE_MATCHED], base_poses=ps["poses"],
              base_pose_regimes=ps["base_regimes"],
              base_pose_regimes_refined=ps["refined_regimes"], n_resamples=250)
    a = _run(world, StubEncoder(), **kw)
    b = _run(world, StubEncoder(), **kw)
    assert _json(a.to_dict()) == _json(b.to_dict())


def test_provided_labels_are_encoder_independent():
    world = demo_world()
    ps = build_stratified_pose_set(world, seeds=(0,), n_base_poses=20, min_per_regime=6,
                                   sensor=CONDITIONS[RC_CONDITION_REFERENCE])
    kw = dict(sensor=CONDITIONS[RC_CONDITION_WIDE_MATCHED], base_poses=ps["poses"],
              base_pose_regimes=ps["base_regimes"],
              base_pose_regimes_refined=ps["refined_regimes"], n_resamples=200)
    a = _run(world, StubEncoder(embedding_dim=128), **kw)
    c = _run(world, TinyEncoder(), **kw)
    assert a.pose_regimes_refined == c.pose_regimes_refined
    assert a.base_poses_xyh == c.base_poses_xyh


def test_injection_validation_errors():
    world = demo_world()
    # labels without poses -> error.
    with pytest.raises(ValueError):
        _run(world, StubEncoder(), base_pose_regimes=["interior"])
    # length mismatch -> error.
    ps = build_stratified_pose_set(world, seeds=(0,), n_base_poses=15, min_per_regime=5,
                                   sensor=CONDITIONS[RC_CONDITION_REFERENCE])
    with pytest.raises(ValueError):
        _run(world, StubEncoder(), base_poses=ps["poses"],
             base_pose_regimes=ps["base_regimes"][:-1])


def test_uniform_and_stratified_paths_unchanged_by_injection_feature():
    """Not passing base_poses leaves the sampled modes byte-for-byte as before."""
    world = demo_world()
    u = _run(world, StubEncoder(), n_base_poses=20, seed=3)
    assert u.sampling == "uniform"
    assert u.base_poses_xyh and len(u.base_poses_xyh) == 20
    s = _run(world, StubEncoder(), n_base_poses=20, seed=3, sampling="stratified",
             min_per_regime=6, natural_sample_size=200)
    assert s.sampling == "stratified"
    # Determinism of the sampled paths is preserved.
    u2 = _run(world, StubEncoder(), n_base_poses=20, seed=3)
    assert _json(u.to_dict()) == _json(u2.to_dict())
