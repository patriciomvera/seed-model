"""Prospectively declared analysis for EXP-005 saved complete lifetime records."""
from __future__ import annotations

import argparse
import gzip
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ARMS = ("recovery_rom", "recovery_local", "recovery_local_spatial")
CONDITIONS = ("static_small", "moving_slow")
HORIZON = 1024
WINDOWS = {"full": (1, 1024), "early": (1, 512), "late": (513, 1024),
           "w1": (1, 256), "w2": (257, 512), "w3": (513, 768), "w4": (769, 1024)}
BOOTSTRAP_DRAWS = 10_000


def window_rows(record, window):
    """Completed-transition records in an inclusive fixed window; missing tail is zero."""
    start, stop = WINDOWS[window]
    return [row for row in record["trace"] if start <= row["step"] <= stop]


def restricted_reserve(record, window="full"):
    """Mean recorded reserve over a fixed window, with absent terminal tail equal to zero."""
    start, stop = WINDOWS[window]
    return sum(row["energy"] for row in record["trace"] if start <= row["step"] <= stop) / (stop - start + 1)


def life_metrics(record, window="full"):
    rows = window_rows(record, window)
    length = WINDOWS[window][1] - WINDOWS[window][0] + 1
    captures = sum(len(row["fed_ids"]) for row in rows)
    capture_steps = [row["step"] for row in rows if row["fed_ids"]]
    feeding_gaps = [right - left for left, right in zip(capture_steps, capture_steps[1:])]
    return {"restricted_reserve": restricted_reserve(record, window), "captures": captures,
            "capture_rate": captures / length,
            "absorbed_energy": sum(row["absorbed_energy"] for row in rows),
            "reserve_cap_loss": sum(row["offered_energy"] - row["absorbed_energy"] for row in rows),
            "first_capture": None if not capture_steps else capture_steps[0],
            "feeding_gaps": feeding_gaps,
            "eligible_transitions": sum(row["compact_candidate_count"] > 0 for row in rows),
            "association_updates": sum(row["association_update"] is not None for row in rows),
            "retrieval_hits": sum(row["retrieval_hits"] for row in rows),
            "return_transitions": sum(row["motor_authority"] == "return" for row in rows)}


def complete_bundles(records):
    cells = defaultdict(dict)
    for record in records:
        key = (record["condition"], record["arm"])
        if key in cells[record["case_id"]]:
            raise RuntimeError(f"duplicate case cell: {record['case_id']} {key}")
        cells[record["case_id"]][key] = record
    expected = {(condition, arm) for condition in CONDITIONS for arm in ARMS}
    if len(cells) != 64 or any(set(bundle) != expected for bundle in cells.values()):
        raise RuntimeError("incomplete six-cell case coverage")
    bundles = [{"case_id": case_id, "reflection": next(iter(bundle.values()))["reflection"], "cells": bundle}
               for case_id, bundle in sorted(cells.items())]
    if sum(bundle["reflection"] for bundle in bundles) != 32:
        raise RuntimeError("unbalanced reflection strata")
    return bundles


def bootstrap(values, reflections, seed):
    """Resample whole case-bundle contrast values separately in the two world strata."""
    values = np.asarray(values, dtype=float)
    reflections = np.asarray(reflections, dtype=bool)
    strata = (values[~reflections], values[reflections])
    if any(len(stratum) != 32 for stratum in strata):
        raise RuntimeError("expected 32 case bundles in each world stratum")
    generator = np.random.default_rng(seed)
    draws = np.array([np.mean([generator.choice(stratum, len(stratum), replace=True).mean() for stratum in strata])
                      for _ in range(BOOTSTRAP_DRAWS)])
    return {"estimate": float(values.mean()), "descriptive_95": [float(value) for value in np.quantile(draws, [.025, .975], method="linear")],
            "positive": int((values > 0).sum()), "tied": int((values == 0).sum()), "negative": int((values < 0).sum()),
            "case_bundles": len(values), "bootstrap_draws": BOOTSTRAP_DRAWS, "bootstrap_seed": seed}


def contrast_key(left, right, condition, window):
    return f"arms={left}-minus-{right}|condition={condition}|window={window}"


def arm_contrast(bundles, left, right, condition, window, seed):
    values = [restricted_reserve(bundle["cells"][(condition, left)], window) - restricted_reserve(bundle["cells"][(condition, right)], window) for bundle in bundles]
    return bootstrap(values, [bundle["reflection"] for bundle in bundles], seed)


def pursuit_metrics(record):
    """Observer-only candidate episodes, deliberately without prey identity attribution."""
    starts = losses = capture_following = 0
    in_episode = last_approach = False
    for row in record["trace"]:
        pursuing = row["decision_mode"] == "approach" and row["compact_candidate_count"] > 0
        if pursuing and not in_episode:
            starts += 1
        if in_episode and not pursuing and row["compact_candidate_count"] == 0:
            losses += 1
        if row["fed_ids"] and last_approach:
            capture_following += len(row["fed_ids"])
        in_episode = pursuing
        last_approach = pursuing
    return {"pursuit_episodes": starts, "candidate_loss_after_pursuit": losses,
            "captures_following_pursuit": capture_following}


def analysis(records, seed=202609210501):
    bundles = complete_bundles(records)
    output = {"completed_cases": len(bundles), "completed_lifetimes": len(records), "horizon": HORIZON,
              "restricted_reserve": "sum completed-transition reserve / fixed window length; missing terminal tail is zero",
              "windows": {key: list(value) for key, value in WINDOWS.items()}, "contrasts": {}, "outcomes": {}}
    primary_key = contrast_key("recovery_local_spatial", "recovery_rom", "moving_slow", "full")
    output["primary"] = {"identifier": primary_key,
                         "result": arm_contrast(bundles, "recovery_local_spatial", "recovery_rom", "moving_slow", "full", seed)}
    for condition in CONDITIONS:
        for left, right in (("recovery_local", "recovery_rom"), ("recovery_local_spatial", "recovery_local")):
            key = contrast_key(left, right, condition, "full")
            output["contrasts"][key] = arm_contrast(bundles, left, right, condition, "full", seed + len(output["contrasts"]) + 1)
    for arm in ARMS:
        values = [restricted_reserve(bundle["cells"][("moving_slow", arm)]) - restricted_reserve(bundle["cells"][("static_small", arm)]) for bundle in bundles]
        key = f"conditions=moving_slow-minus-static_small|arm={arm}|window=full"
        output["contrasts"][key] = bootstrap(values, [bundle["reflection"] for bundle in bundles], seed + len(output["contrasts"]) + 1)
    for window in ("early", "late"):
        key = contrast_key("recovery_local_spatial", "recovery_rom", "moving_slow", window)
        output["contrasts"][key] = arm_contrast(bundles, "recovery_local_spatial", "recovery_rom", "moving_slow", window, seed + len(output["contrasts"]) + 1)
    early = output["contrasts"][contrast_key("recovery_local_spatial", "recovery_rom", "moving_slow", "early")]["estimate"]
    late = output["contrasts"][contrast_key("recovery_local_spatial", "recovery_rom", "moving_slow", "late")]["estimate"]
    output["late_minus_early_primary"] = late - early
    for condition in CONDITIONS:
        for arm in ARMS:
            records_for_cell = [bundle["cells"][(condition, arm)] for bundle in bundles]
            full = [life_metrics(record) for record in records_for_cell]
            windows = {window: [life_metrics(record, window) for record in records_for_cell] for window in ("w1", "w2", "w3", "w4")}
            pursuit = [pursuit_metrics(record) for record in records_for_cell]
            output["outcomes"][f"condition={condition}|arm={arm}"] = {
                "horizon_survivors": sum(record["horizon_survivor"] for record in records_for_cell),
                "no_capture_lives": sum(metric["captures"] == 0 for metric in full),
                "mean_first_capture_observed_only": None if not any(metric["first_capture"] for metric in full) else float(np.mean([metric["first_capture"] for metric in full if metric["first_capture"] is not None])),
                "mean_captures": float(np.mean([metric["captures"] for metric in full])),
                "mean_candidate_eligible_transitions": float(np.mean([metric["eligible_transitions"] for metric in full])),
                "mean_feeding_gap_observed_only": None if not any(metric["feeding_gaps"] for metric in full) else float(np.mean([gap for metric in full for gap in metric["feeding_gaps"]])),
                "mean_absorbed_energy": float(np.mean([metric["absorbed_energy"] for metric in full])),
                "mean_reserve_cap_loss": float(np.mean([metric["reserve_cap_loss"] for metric in full])),
                "window_capture_rates_fixed_denominator": {window: float(np.mean([metric["capture_rate"] for metric in values])) for window, values in windows.items()},
                "mean_association_updates": float(np.mean([metric["association_updates"] for metric in full])),
                "mean_retrieval_hits": float(np.mean([metric["retrieval_hits"] for metric in full])),
                "mean_return_transitions": float(np.mean([metric["return_transitions"] for metric in full])),
                "observer_pursuit": {key: float(np.mean([value[key] for value in pursuit])) for key in pursuit[0]}}
    return output


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--synthetic-check", action="store_true")
    args = parser.parse_args()
    if args.synthetic_check:
        from tests.test_exp005_analysis import run_synthetic_checks
        run_synthetic_checks()
        print("synthetic analysis verified")
        return
    with gzip.open(HERE / "results" / "evaluation.json.gz", "rt", encoding="utf-8") as source:
        payload = json.load(source)
    result = analysis(payload["records"])
    result.update({key: payload[key] for key in ("manifest_hash", "config_hash", "input_identity", "executable_inputs")})
    (HERE / "results" / "analysis.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result["primary"], indent=2))


if __name__ == "__main__":
    main()
