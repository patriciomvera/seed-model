"""Hand-computable prospective analysis checks for EXP-005."""
import importlib.util
from pathlib import Path

import pytest

ANALYZER = Path(__file__).parents[1] / "experiments" / "exp_005_visual_prey_pursuit" / "analyze.py"
SPEC = importlib.util.spec_from_file_location("exp005_analyze", ANALYZER)
analyze = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(analyze)


def record(case_id, reflection, condition, arm, rows):
    return {"case_id": f"{case_id:03d}", "reflection": reflection, "condition": condition, "arm": arm,
            "trace": rows, "horizon_survivor": False}


def row(step, energy, captures=()):
    return {"step": step, "energy": energy, "fed_ids": list(captures), "absorbed_energy": .25 * len(captures),
            "offered_energy": .25 * len(captures), "association_update": None, "retrieval_hits": 0,
            "motor_authority": "proposal", "decision_mode": "approach", "compact_candidate_count": 1}


def synthetic_records():
    records = []
    for case_id in range(64):
        for condition in analyze.CONDITIONS:
            for arm in analyze.ARMS:
                energy = .5 if arm == "recovery_rom" else .75 if arm == "recovery_local" else 1.0
                records.append(record(case_id, bool(case_id % 2), condition, arm,
                                      [row(1, energy, ("prey-0",)), row(513, energy)]))
    return records


def run_synthetic_checks():
    short = record(0, False, "moving_slow", "recovery_rom", [row(1, .5), row(513, .25)])
    assert analyze.restricted_reserve(short) == pytest.approx(.75 / 1024)
    assert analyze.restricted_reserve(short, "early") == pytest.approx(.5 / 512)
    assert analyze.restricted_reserve(short, "late") == pytest.approx(.25 / 512)
    assert analyze.window_rows(short, "w2") == []
    result = analyze.analysis(synthetic_records())
    assert result["completed_lifetimes"] == 384
    assert result["primary"]["result"]["estimate"] == pytest.approx(1 / 1024)
    assert result["primary"]["result"]["positive"] == 64
    assert len(result["contrasts"]) == len(set(result["contrasts"]))
    with pytest.raises(RuntimeError, match="incomplete six-cell"):
        analyze.complete_bundles(synthetic_records()[:-1])


def test_synthetic_analysis_contract():
    run_synthetic_checks()
