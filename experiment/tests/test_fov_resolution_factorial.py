"""Tests for the BOUNDED FACTORIAL FOV x angular-resolution re-diagnostic.

The resolution control found the near_object x rotation p99 ratio survives at 100deg/64
rays (~1.56 deg/ray) but NOT in the resolution-matched 180deg/115 rays condition -- so
FOV / render morphology interacts with the effect. This pre-committed follow-up walks a
bounded FOV x target-deg/ray grid over ONE frozen base-pose set and emits, mechanically,
one of five verdicts (robust_across_fov / fov_specific / angular_sampling_artifact /
no_effect / inconclusive).

Running against the stub is a SELF-TEST OF THE TOOL, not evidence about H1. These tests
assert the cell arithmetic, the curve-shape classifier, the finest-resolution evidence
flags, the mechanical verdict on hand-built examples for all five categories, the paired
bootstrap's determinism + pairing, identical poses + frozen labels across cells, and that
nothing about H1 or the predictor is touched.
"""

import json
import math
import warnings

import numpy as np
import pytest

from seed_world.diagnostics import (
    FF_CURVE_FLAT_REL_TOL,
    FF_FOV_DEGREES,
    FF_LARGE_EFFECT_RATIO,
    FF_STAT_PRESENT_NULL,
    FF_TARGET_DEGREES_PER_RAY,
    FF_VERDICTS,
    build_stratified_pose_set,
    classify_curve_shape,
    collect_rotation_pose_sensitivity,
    evaluate_factorial,
    factorial_criteria,
    factorial_finest_evidence,
    factorial_n_rays,
    paired_pose_bootstrap_over_cells,
)
from seed_world.perception import Encoder, StubEncoder
from seed_world.world import Sensor, World, square


def demo_world() -> World:
    return World(width=20.0, height=20.0,
                 objects=(square((10.0, 10.0), 3.0), square((6.0, 15.0), 2.0)))


class TinyEncoder(Encoder):
    @property
    def embedding_dim(self) -> int:
        return 5

    def encode(self, image):
        return np.asarray(image, dtype=np.float32).reshape(-1)[:5]


# ==========================================================================
# 1. Cell arithmetic: n_rays = round(fov/target), actual_dpr = fov/n_rays
# ==========================================================================

def test_grid_is_the_committed_bounded_factorial():
    assert FF_FOV_DEGREES == (100.0, 140.0, 180.0)
    assert FF_TARGET_DEGREES_PER_RAY == (2.8, 1.56, 0.7)


def test_factorial_n_rays_matches_hand_computed_grid():
    expected = {
        (100.0, 2.8): (36, 100.0 / 36),
        (100.0, 1.56): (64, 100.0 / 64),
        (100.0, 0.7): (143, 100.0 / 143),
        (140.0, 2.8): (50, 140.0 / 50),
        (140.0, 1.56): (90, 140.0 / 90),
        (140.0, 0.7): (200, 140.0 / 200),
        (180.0, 2.8): (64, 180.0 / 64),
        (180.0, 1.56): (115, 180.0 / 115),
        (180.0, 0.7): (257, 180.0 / 257),
    }
    for (fov, target), (exp_n, exp_a) in expected.items():
        n, a = factorial_n_rays(fov, target)
        assert n == exp_n
        assert a == pytest.approx(exp_a)
        assert a == pytest.approx(fov / n)


def test_factorial_grid_reproduces_the_resolution_control_cells():
    # 100/64 and 180/115 are exactly the reference + resolution-matched RC conditions
    # (~1.56 deg/ray), which is why matched resolution shows up inside the grid.
    assert factorial_n_rays(100.0, 1.56)[0] == 64
    assert factorial_n_rays(180.0, 1.56)[0] == 115
    assert abs(factorial_n_rays(100.0, 1.56)[1] - factorial_n_rays(180.0, 1.56)[1]) < 0.01


def test_factorial_n_rays_rejects_nonpositive():
    with pytest.raises(ValueError):
        factorial_n_rays(0.0, 1.0)
    with pytest.raises(ValueError):
        factorial_n_rays(100.0, 0.0)


# ==========================================================================
# 2. Curve-shape classifier on synthetic decreasing/flat/increasing/non_monotonic
# ==========================================================================

def test_curve_shape_decreasing():
    assert classify_curve_shape([3.0, 2.0, 1.0]) == "decreasing"


def test_curve_shape_flat_within_noise():
    assert classify_curve_shape([1.05, 1.0, 1.02]) == "flat"
    # A constant curve is flat.
    assert classify_curve_shape([2.0, 2.0, 2.0]) == "flat"


def test_curve_shape_increasing():
    assert classify_curve_shape([1.0, 2.0, 3.0]) == "increasing"


def test_curve_shape_non_monotonic_dip_then_rebound():
    assert classify_curve_shape([1.0, 3.0, 1.0]) == "non_monotonic"
    assert classify_curve_shape([3.0, 1.0, 3.0]) == "non_monotonic"


def test_curve_shape_tolerance_ignores_small_wiggle():
    # A tiny down-then-up wiggle below tolerance is flat, not non_monotonic (p99 noise).
    assert classify_curve_shape([2.00, 1.98, 2.01]) == "flat"


def test_curve_shape_degenerate_inputs():
    assert classify_curve_shape([]) == "flat"
    assert classify_curve_shape([1.7]) == "flat"
    assert classify_curve_shape([float("nan"), float("nan")]) == "flat"


# ==========================================================================
# 3. Finest-resolution evidence flags (existence via CI; 2.0 marks LARGE only)
# ==========================================================================

def test_finest_evidence_large_when_ratio_high_and_ci_clears_null():
    ev = factorial_finest_evidence(2.5, 1.4)
    assert ev["statistically_present"] is True
    assert ev["large_actionable_effect"] is True


def test_finest_evidence_present_but_not_large_when_ratio_below_two():
    ev = factorial_finest_evidence(1.5, 1.2)
    assert ev["statistically_present"] is True
    assert ev["large_actionable_effect"] is False


def test_finest_evidence_absent_when_ci_lower_below_null():
    ev = factorial_finest_evidence(2.5, 0.8)   # big ratio but CI includes/crosses 1.0
    assert ev["statistically_present"] is False
    assert ev["large_actionable_effect"] is False


def test_finest_evidence_nan_ci_is_absent():
    ev = factorial_finest_evidence(3.0, float("nan"))
    assert ev["statistically_present"] is False
    assert ev["large_actionable_effect"] is False


def test_finest_evidence_boundary_is_inclusive_at_two():
    # ratio exactly 2.0 with CI lower just above 1.0 -> large (>= is inclusive).
    ev = factorial_finest_evidence(FF_LARGE_EFFECT_RATIO, 1.01)
    assert ev["large_actionable_effect"] is True
    # null boundary is strict: CI lower exactly at 1.0 is NOT present.
    assert factorial_finest_evidence(3.0, FF_STAT_PRESENT_NULL)["statistically_present"] is False


# ==========================================================================
# 4. Mechanical verdict on hand-built examples for ALL FIVE categories
# ==========================================================================

def _cell(target, actual, n_rays, ratio, lo, hi):
    return {"target_dpr": target, "actual_dpr": actual, "n_rays": n_rays,
            "ratio": ratio, "ci_lo": lo, "ci_hi": hi}


def _fov_curve(ratios, los):
    """Three coarse->fine cells at the standard target dprs with given ratios + CI lowers."""
    targets = [2.8, 1.56, 0.7]
    actuals = [2.8, 1.56, 0.7]
    n_rays = [36, 64, 143]
    return [_cell(t, a, n, r, lo, r + 1.0)
            for t, a, n, r, lo in zip(targets, actuals, n_rays, ratios, los)]


def test_verdict_robust_across_fov():
    per_fov = {
        100.0: _fov_curve([3.0, 3.0, 3.0], [2.4, 2.4, 2.4]),
        140.0: _fov_curve([2.8, 2.9, 2.7], [2.1, 2.2, 2.0]),
        180.0: _fov_curve([2.5, 2.6, 2.5], [2.0, 2.1, 2.0]),
    }
    ev = evaluate_factorial(per_fov)["evaluation"]
    assert ev["verdict"] == "robust_across_fov"
    assert ev["n_large_actionable_finest"] == 3


def test_verdict_fov_specific():
    per_fov = {
        100.0: _fov_curve([3.0, 3.0, 3.0], [2.4, 2.4, 2.4]),   # finest large
        140.0: _fov_curve([1.2, 1.1, 1.0], [0.8, 0.8, 0.8]),   # finest absent
        180.0: _fov_curve([1.0, 1.0, 1.0], [0.8, 0.8, 0.8]),   # finest absent
    }
    ev = evaluate_factorial(per_fov)["evaluation"]
    assert ev["verdict"] == "fov_specific"
    assert ev["n_large_actionable_finest"] == 1


def test_verdict_angular_sampling_artifact():
    # No FOV statistically present at finest, and >=1 decreasing coarse->fine curve.
    per_fov = {
        100.0: _fov_curve([3.0, 1.8, 1.0], [0.9, 0.85, 0.8]),   # decreasing, finest absent
        140.0: _fov_curve([2.6, 1.6, 1.0], [0.9, 0.85, 0.8]),   # decreasing, finest absent
        180.0: _fov_curve([1.05, 1.0, 1.0], [0.9, 0.9, 0.9]),   # flat, finest absent
    }
    ev = evaluate_factorial(per_fov)["evaluation"]
    assert ev["verdict"] == "angular_sampling_artifact"
    assert ev["n_statistically_present_finest"] == 0
    assert ev["per_fov"]["100.0"]["curve_shape"] == "decreasing"


def test_verdict_no_effect():
    # Nothing present at finest, all flat near ~1 (no decreasing signature).
    per_fov = {
        100.0: _fov_curve([1.02, 1.0, 1.01], [0.9, 0.9, 0.9]),
        140.0: _fov_curve([0.98, 1.0, 0.99], [0.9, 0.9, 0.9]),
        180.0: _fov_curve([1.0, 1.0, 1.0], [0.9, 0.9, 0.9]),
    }
    ev = evaluate_factorial(per_fov)["evaluation"]
    assert ev["verdict"] == "no_effect"
    assert all(s == "flat" for s in ev["curve_shapes"].values())


def test_verdict_inconclusive_on_dip_then_rebound_at_finest():
    # Non-monotonic (dip then rebound), nothing large, nothing present -> inconclusive.
    per_fov = {
        100.0: _fov_curve([2.5, 1.0, 2.4], [0.9, 0.8, 0.9]),   # non_monotonic, finest absent
        140.0: _fov_curve([1.0, 1.0, 1.0], [0.9, 0.9, 0.9]),
        180.0: _fov_curve([1.0, 1.0, 1.0], [0.9, 0.9, 0.9]),
    }
    ev = evaluate_factorial(per_fov)["evaluation"]
    assert ev["per_fov"]["100.0"]["curve_shape"] == "non_monotonic"
    assert ev["verdict"] == "inconclusive"


def test_verdict_inconclusive_on_present_but_not_large_everywhere():
    # CI clears 1.0 (present) but ratio < 2.0 (not large) -> inconclusive, NOT artifact.
    per_fov = {
        100.0: _fov_curve([1.6, 1.6, 1.6], [1.2, 1.2, 1.2]),
        140.0: _fov_curve([1.5, 1.5, 1.5], [1.1, 1.1, 1.1]),
        180.0: _fov_curve([1.4, 1.4, 1.4], [1.05, 1.05, 1.05]),
    }
    ev = evaluate_factorial(per_fov)["evaluation"]
    assert ev["n_statistically_present_finest"] == 3
    assert ev["n_large_actionable_finest"] == 0
    assert ev["verdict"] == "inconclusive"


def test_verdict_is_always_one_of_five():
    per_fov = {100.0: _fov_curve([1.0, 1.0, 1.0], [0.9, 0.9, 0.9])}
    ev = evaluate_factorial(per_fov)["evaluation"]
    assert ev["verdict"] in FF_VERDICTS


def test_evaluate_orders_cells_coarse_to_fine_regardless_of_input_order():
    # Shuffle the cell order; the classifier must still see coarse->fine.
    cells = _fov_curve([3.0, 1.8, 1.0], [0.9, 0.85, 0.8])
    shuffled = [cells[2], cells[0], cells[1]]
    ev = evaluate_factorial({100.0: shuffled})["evaluation"]
    fov = ev["per_fov"]["100.0"]
    assert fov["ratios_coarse_to_fine"] == [3.0, 1.8, 1.0]
    assert fov["curve_shape"] == "decreasing"
    # finest cell is the smallest actual dpr.
    assert fov["finest_cell"]["actual_dpr"] == 0.7


# ==========================================================================
# 5. Pre-committed criteria block (serializable, named, before interpretation)
# ==========================================================================

def test_criteria_are_pre_committed_and_named():
    crit = factorial_criteria()
    assert crit["fov_degrees"] == [100.0, 140.0, 180.0]
    assert crit["target_degrees_per_ray"] == [2.8, 1.56, 0.7]
    assert crit["high_regime"] == "near_object"
    assert crit["ref_regime"] == "interior"
    assert crit["axis"] == "rotation"
    assert crit["statistic"] == "p99"
    assert crit["large_effect_ratio"] == FF_LARGE_EFFECT_RATIO
    assert crit["null_ratio"] == FF_STAT_PRESENT_NULL
    assert "PRE-COMMITTED" in crit["commitment_note"]
    assert set(crit["verdict_logic"]) == set(FF_VERDICTS)
    json.dumps(crit)   # serializable


def test_evaluate_output_is_json_serializable():
    per_fov = {f: _fov_curve([2.0, 2.0, 2.0], [1.5, 1.5, 1.5]) for f in FF_FOV_DEGREES}
    json.dumps(evaluate_factorial(per_fov))


# ==========================================================================
# 6. Paired-pose bootstrap: determinism, pairing, pose-count guard
# ==========================================================================

def _synthetic_arrays(seed, n_high, n_ref, n_eps, scale_high, scale_ref):
    rng = np.random.default_rng(seed)
    hi = rng.random((n_high, n_eps)) * scale_high
    rf = rng.random((n_ref, n_eps)) * scale_ref
    return hi, rf


def test_paired_bootstrap_is_deterministic_under_same_seed():
    hi, rf = _synthetic_arrays(1, 40, 60, 6, 3.0, 1.0)
    cells = [("c0", hi, rf)]
    a = paired_pose_bootstrap_over_cells(cells, q=99.0, n_resamples=500, bootstrap_seed=7)
    b = paired_pose_bootstrap_over_cells(cells, q=99.0, n_resamples=500, bootstrap_seed=7)
    assert a["c0"] == b["c0"]


def test_paired_bootstrap_reuses_one_resample_across_cells():
    # Two cells with IDENTICAL arrays must get IDENTICAL CIs -- proof the same pose-index
    # resample was applied to both (pairing across cells), not independent draws.
    hi, rf = _synthetic_arrays(2, 30, 50, 6, 2.0, 1.0)
    out = paired_pose_bootstrap_over_cells(
        [("a", hi, rf), ("b", hi.copy(), rf.copy())], q=99.0, n_resamples=400, bootstrap_seed=0)
    assert out["a"]["ratio"] == out["b"]["ratio"]
    assert out["a"]["lo"] == out["b"]["lo"]
    assert out["a"]["hi"] == out["b"]["hi"]


def test_paired_bootstrap_point_ratio_matches_flat_p99():
    hi, rf = _synthetic_arrays(3, 35, 55, 6, 4.0, 1.0)
    out = paired_pose_bootstrap_over_cells([("c", hi, rf)], q=99.0, n_resamples=200)
    expected = float(np.percentile(hi, 99.0)) / float(np.percentile(rf, 99.0))
    assert out["c"]["ratio"] == pytest.approx(expected)
    assert out["c"]["lo"] <= out["c"]["ratio"] <= out["c"]["hi"]
    assert out["c"]["n_high_poses"] == 35
    assert out["c"]["n_ref_poses"] == 55


def test_paired_bootstrap_rejects_mismatched_pose_counts():
    hi0, rf0 = _synthetic_arrays(4, 30, 50, 6, 2.0, 1.0)
    hi1, rf1 = _synthetic_arrays(5, 31, 50, 6, 2.0, 1.0)   # 31 != 30 high poses
    with pytest.raises(ValueError):
        paired_pose_bootstrap_over_cells([("a", hi0, rf0), ("b", hi1, rf1)])


def test_paired_bootstrap_nan_ci_below_min_n():
    hi, rf = _synthetic_arrays(6, 4, 4, 6, 2.0, 1.0)   # 4 poses < DEFAULT_MIN_BOOTSTRAP_N
    out = paired_pose_bootstrap_over_cells([("c", hi, rf)], q=99.0, n_resamples=200, min_n=10)
    assert math.isfinite(out["c"]["ratio"])            # point estimate still defined
    assert math.isnan(out["c"]["lo"]) and math.isnan(out["c"]["hi"])


def test_paired_bootstrap_tolerates_nan_padded_values():
    hi, rf = _synthetic_arrays(7, 30, 40, 6, 3.0, 1.0)
    hi[0, 2] = np.nan
    hi[5, :] = np.nan      # a wholly-degenerate pose row
    out = paired_pose_bootstrap_over_cells([("c", hi, rf)], q=99.0, n_resamples=200)
    assert math.isfinite(out["c"]["ratio"])
    assert out["c"]["lo"] <= out["c"]["hi"]


# ==========================================================================
# 7. Collector: identical poses + FROZEN labels across cells; determinism
# ==========================================================================

CELL_SENSORS = {
    "100_2.8": Sensor(fov_deg=100.0, n_rays=36),
    "180_0.7": Sensor(fov_deg=180.0, n_rays=257),
}


def _pose_set():
    world = demo_world()
    ref = Sensor(fov_deg=100.0, n_rays=64)
    ps = build_stratified_pose_set(world, seeds=(0, 1), n_base_poses=30, min_per_regime=10,
                                   sensor=ref)
    return world, ps


def test_collector_row_counts_match_frozen_regime_counts():
    world, ps = _pose_set()
    n_no = ps["refined_regimes"].count("near_object")
    n_int = ps["refined_regimes"].count("interior")
    per_denom, reps = collect_rotation_pose_sensitivity(
        world, StubEncoder(), CELL_SENSORS["100_2.8"], ps["poses"], ps["refined_regimes"])
    for dn in ("input_image", "input_dist"):
        assert per_denom[dn]["near_object"].shape == (n_no, len(reps))
        assert per_denom[dn]["interior"].shape == (n_int, len(reps))


def test_collector_uses_frozen_labels_not_the_cell_sensor():
    """near_object/interior membership is the caller's FROZEN labels; the SAME poses feed
    every cell, so the per-regime row counts are identical across sensor cells (the label
    is never recomputed from a FOV-dependent sensor output)."""
    world, ps = _pose_set()
    shapes = {}
    for name, sen in CELL_SENSORS.items():
        per_denom, reps = collect_rotation_pose_sensitivity(
            world, StubEncoder(), sen, ps["poses"], ps["refined_regimes"])
        shapes[name] = (per_denom["input_image"]["near_object"].shape[0],
                        per_denom["input_image"]["interior"].shape[0])
    assert shapes["100_2.8"] == shapes["180_0.7"]


def test_collector_is_deterministic():
    world, ps = _pose_set()
    a, _ = collect_rotation_pose_sensitivity(
        world, StubEncoder(), CELL_SENSORS["100_2.8"], ps["poses"], ps["refined_regimes"])
    b, _ = collect_rotation_pose_sensitivity(
        world, StubEncoder(), CELL_SENSORS["100_2.8"], ps["poses"], ps["refined_regimes"])
    for dn in ("input_image", "input_dist"):
        for rg in ("near_object", "interior"):
            np.testing.assert_array_equal(np.nan_to_num(a[dn][rg]), np.nan_to_num(b[dn][rg]))


def test_collector_labels_are_encoder_independent():
    world, ps = _pose_set()
    a, _ = collect_rotation_pose_sensitivity(
        world, StubEncoder(embedding_dim=128), CELL_SENSORS["100_2.8"],
        ps["poses"], ps["refined_regimes"])
    c, _ = collect_rotation_pose_sensitivity(
        world, TinyEncoder(), CELL_SENSORS["100_2.8"], ps["poses"], ps["refined_regimes"])
    # Different encoders -> different sensitivities, but SAME pose partition (row counts).
    assert a["input_image"]["near_object"].shape == c["input_image"]["near_object"].shape
    assert a["input_image"]["interior"].shape == c["input_image"]["interior"].shape


def test_collector_length_mismatch_errors():
    world, ps = _pose_set()
    with pytest.raises(ValueError):
        collect_rotation_pose_sensitivity(
            world, StubEncoder(), CELL_SENSORS["100_2.8"], ps["poses"],
            ps["refined_regimes"][:-1])


# ==========================================================================
# 8. Full pipeline over the stub -> a valid verdict, end to end + deterministic
# ==========================================================================

def _run_factorial(world, ps, encoder, *, denom="input_image", n_resamples=200,
                   bootstrap_seed=0):
    per_fov = {}
    for fov in FF_FOV_DEGREES:
        cells_hr, meta = [], []
        for target in FF_TARGET_DEGREES_PER_RAY:
            n_rays, actual = factorial_n_rays(fov, target)
            sen = Sensor(fov_deg=fov, n_rays=n_rays)
            per_denom, reps = collect_rotation_pose_sensitivity(
                world, encoder, sen, ps["poses"], ps["refined_regimes"])
            hi = per_denom[denom]["near_object"]
            rf = per_denom[denom]["interior"]
            cells_hr.append((f"{fov}_{target}", hi, rf))
            meta.append((target, actual, n_rays, hi, rf))
        boot = paired_pose_bootstrap_over_cells(
            cells_hr, q=99.0, n_resamples=n_resamples, bootstrap_seed=bootstrap_seed)
        fov_cells = []
        for (target, actual, n_rays, hi, rf), (_, bc) in zip(meta, boot.items()):
            fov_cells.append({"target_dpr": target, "actual_dpr": actual, "n_rays": n_rays,
                              "ratio": bc["ratio"], "ci_lo": bc["lo"], "ci_hi": bc["hi"]})
        per_fov[fov] = fov_cells
    return evaluate_factorial(per_fov)


def test_full_pipeline_emits_a_verdict_over_the_stub():
    world, ps = _pose_set()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        block = _run_factorial(world, ps, StubEncoder())
    assert block["evaluation"]["verdict"] in FF_VERDICTS
    assert block["evaluation"]["n_fov"] == 3
    json.dumps(block)


def test_full_pipeline_is_deterministic_under_same_seed():
    world, ps = _pose_set()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        a = _run_factorial(world, ps, StubEncoder(), bootstrap_seed=0)
        b = _run_factorial(world, ps, StubEncoder(), bootstrap_seed=0)
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


# ==========================================================================
# 9. Notebook artifact records the static provenance/closure metadata with the
#    EXACT expected values and types (and keeps repo_commit DYNAMIC).
# ==========================================================================

import ast
import pathlib

_NOTEBOOK = (pathlib.Path(__file__).resolve().parents[1]
             / "colab" / "swm_dinov2_substrate_gate.ipynb")


def _artifact_cell_const_dict_items():
    """Constant key->value pairs from the notebook cell that builds the factorial artifact.

    Parses the notebook statically (no execution) and, from the cell that defines the
    closure flag, collects every dict entry whose key AND value are literals -- so the
    assertions below check the SERIALIZED values and their Python types exactly, while a
    dynamic value like ``repo_commit: REPO_COMMIT`` (a Name, not a literal) is absent.
    """
    nb = json.loads(_NOTEBOOK.read_text(encoding="utf-8"))
    srcs = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
    src = next(s for s in srcs if "substrate_diagnostic_phase_complete" in s)
    found = {}
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.Dict):
            for k, v in zip(node.keys, node.values):
                if isinstance(k, ast.Constant) and isinstance(v, ast.Constant):
                    found[k.value] = v.value
    return found


def test_notebook_records_substrate_closure_provenance_values_and_types():
    items = _artifact_cell_const_dict_items()

    assert items["factorial_implementation_commit"] == "3a32597"
    assert type(items["factorial_implementation_commit"]) is str

    assert items["statistical_unit_documentation_commit"] == "7f993fc"
    assert type(items["statistical_unit_documentation_commit"]) is str

    # Exactly the boolean True (not 1, not "true").
    assert items["substrate_diagnostic_phase_complete"] is True
    assert type(items["substrate_diagnostic_phase_complete"]) is bool


def test_notebook_repo_commit_stays_dynamic():
    # repo_commit must remain the runtime HEAD (a Name expression), never a hardcoded
    # literal -- so it does NOT appear among the constant dict items.
    assert "repo_commit" not in _artifact_cell_const_dict_items()
