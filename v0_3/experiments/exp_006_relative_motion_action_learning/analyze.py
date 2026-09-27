"""Fixed, prospective EXP-006 analysis and supported SVG figures."""
from __future__ import annotations

import gzip
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ARMS = ("legacy_local_spatial", "guided_local_spatial", "relative_frozen", "relative_adaptive")
CONDITIONS = ("static_small", "moving_slow")
WINDOWS = {"full": (1, 1024), "early": (1, 512), "late": (513, 1024),
           "w1": (1, 256), "w2": (257, 512), "w3": (513, 768), "w4": (769, 1024)}
SEED = 202609270601
DRAWS = 10_000


def reserve(record, window="full"):
    start, stop = WINDOWS[window]
    return sum(row["energy_after"] for row in record["trace"] if start <= row["step"] <= stop) / (stop - start + 1)


def bundles(records):
    grouped = defaultdict(dict)
    for record in records:
        key = (record["condition"], record["arm"])
        if key in grouped[record["case_id"]]:
            raise RuntimeError(f"duplicate cell: {record['case_id']} {key}")
        grouped[record["case_id"]][key] = record
    expected = {(c, a) for c in CONDITIONS for a in ARMS}
    if len(grouped) != 64 or any(set(cells) != expected for cells in grouped.values()):
        raise RuntimeError("incomplete 64-case, eight-cell coverage")
    result = [{"case_id": case, "reflection": next(iter(cells.values()))["reflection"], "cells": cells}
              for case, cells in sorted(grouped.items())]
    if sum(item["reflection"] for item in result) != 32:
        raise RuntimeError("expected 32 reflected cases")
    return result


def bootstrap(values, reflections, seed):
    values, reflections = np.asarray(values, float), np.asarray(reflections, bool)
    strata = (values[~reflections], values[reflections])
    if tuple(map(len, strata)) != (32, 32):
        raise RuntimeError("stratified bootstrap requires two 32-case strata")
    rng = np.random.default_rng(seed)
    # Whole-case resampling remains stratified; vectorization avoids changing the declared draws.
    draws = np.mean(np.stack([x[rng.integers(0, len(x), size=(DRAWS, len(x)))].mean(axis=1) for x in strata]), axis=0)
    return {"estimate": float(values.mean()), "descriptive_95": [float(x) for x in np.quantile(draws, (.025, .975), method="linear")],
            "positive": int((values > 0).sum()), "tied": int((values == 0).sum()), "negative": int((values < 0).sum()),
            "case_bundles": len(values), "bootstrap_draws": DRAWS, "bootstrap_seed": seed, "quantile_method": "numpy linear"}


def contrast(grouped, left, right, condition, window, seed):
    values = [reserve(item["cells"][(condition, left)], window) - reserve(item["cells"][(condition, right)], window) for item in grouped]
    return bootstrap(values, [item["reflection"] for item in grouped], seed)


def action_metrics(records, window):
    start, stop = WINDOWS[window]
    rows = [row for record in records for row in record["trace"] if start <= row["step"] <= stop]
    relative = [row["relative"] for row in rows if row["relative"] is not None]
    selected = [item for item in relative if item["eligible"] and item["fallback"] is None]
    return {"approach": sum(row["mode"] == "approach" for row in rows),
            "relative_reorientation": sum(row["mode"] == "relative_motion_reorientation" for row in rows),
            "zero_speed_waiting": sum(row["issued_action"][1] == 0.0 for row in rows),
            "relative_eligible": len(selected), "relative_exploration": sum(item["exploration"] for item in selected),
            "relative_nonexploratory_selection": sum(not item["exploration"] for item in selected),
            "relative_fallback": sum(item["fallback"] is not None for item in relative),
            "relative_credit_rows": sum(bool(row["relative_update"] and row["relative_update"]["new_keys"]) for row in rows),
            "relative_positive_reward_rows": sum(bool(row["relative_update"]) and row["relative_update"]["reward"] > 0 for row in rows)}


def analyze(records):
    grouped = bundles(records)
    output = {"completed_cases": 64, "completed_lifetimes": 512, "horizon": 1024,
              "restricted_reserve": "sum post-transition reserve over fixed window / window length; unobserved terminal tail is zero",
              "windows": {name: list(value) for name, value in WINDOWS.items()}, "primary": {}, "secondary_contrasts": {}, "outcomes": {}, "mechanisms": {}}
    output["primary"] = {"identifier": "relative_adaptive-minus-relative_frozen|moving_slow|full",
                         "result": contrast(grouped, "relative_adaptive", "relative_frozen", "moving_slow", "full", SEED)}
    comparisons = (("guided_local_spatial", "legacy_local_spatial"), ("relative_frozen", "guided_local_spatial"),
                   ("relative_adaptive", "guided_local_spatial"), ("relative_adaptive", "legacy_local_spatial"),
                   ("relative_adaptive", "relative_frozen"))
    index = 1
    for condition in CONDITIONS:
        for left, right in comparisons:
            for window in ("full", "early", "late", "w1", "w2", "w3", "w4"):
                key = f"{left}-minus-{right}|{condition}|{window}"
                output["secondary_contrasts"][key] = contrast(grouped, left, right, condition, window, SEED + index)
                index += 1
    for arm in ARMS:
        for window in ("full", "early", "late", "w1", "w2", "w3", "w4"):
            values = [reserve(item["cells"][("moving_slow", arm)], window) - reserve(item["cells"][("static_small", arm)], window) for item in grouped]
            output["secondary_contrasts"][f"moving_slow-minus-static_small|{arm}|{window}"] = bootstrap(values, [item["reflection"] for item in grouped], SEED + index)
            index += 1
    for condition in CONDITIONS:
        for arm in ARMS:
            cell = [item["cells"][(condition, arm)] for item in grouped]
            captures = [sum(len(row["captures"]) for row in record["trace"]) for record in cell]
            output["outcomes"][f"{condition}|{arm}"] = {"mean_restricted_reserve": float(np.mean([reserve(record) for record in cell])),
                "horizon_survivors": sum(record["T"] == 1024 and not record["terminal"] for record in cell),
                "captures_total": int(sum(captures)), "mean_captures": float(np.mean(captures)), "no_capture_lives": int(sum(x == 0 for x in captures)),
                "mean_completed_transitions": float(np.mean([record["T"] for record in cell]))}
            output["mechanisms"][f"{condition}|{arm}"] = {window: action_metrics(cell, window) for window in ("w1", "w2", "w3", "w4")}
    return grouped, output


def svg(path, title, lines):
    width, height, margin = 1000, 550, 70
    colors = ("#444444", "#3274a1", "#e1812c", "#3a923a")
    content = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}"><rect width="100%" height="100%" fill="white"/><text x="30" y="28" font-size="16">{title}</text>']
    for i, (label, values) in enumerate(lines):
        points = " ".join(f"{margin + x * (width - 2*margin) / max(1, len(values)-1):.1f},{height-margin-y*(height-2*margin):.1f}" for x, y in enumerate(values))
        content.append(f'<polyline fill="none" stroke="{colors[i % len(colors)]}" stroke-width="2" points="{points}"/><text x="{margin}" y="{55+i*18}" fill="{colors[i % len(colors)]}" font-size="13">{label}</text>')
    content.append("</svg>\n")
    path.write_text("".join(content), encoding="utf-8", newline="\n")


def figures(grouped, result):
    directory = HERE / "results" / "figures"; directory.mkdir(parents=True, exist_ok=True)
    primary = [reserve(item["cells"][("moving_slow", "relative_adaptive")]) - reserve(item["cells"][("moving_slow", "relative_frozen")]) for item in grouped]
    svg(directory / "paired_primary.svg", "EXP-006 adaptive minus frozen paired restricted reserve (moving_slow)", [("case difference shifted to 0..1", [(x - min(primary)) / max(1e-12, max(primary)-min(primary)) for x in primary])])
    lines = []
    for condition in CONDITIONS:
        for arm in ARMS:
            records = [item["cells"][(condition, arm)] for item in grouped]
            lines.append((f"{condition}/{arm}", [float(np.mean([reserve(record, w) for record in records])) for w in ("w1", "w2", "w3", "w4")]))
    svg(directory / "reserve_windows.svg", "Mean restricted reserve by prospective 256-step window", lines)
    lines = []
    for arm in ("relative_frozen", "relative_adaptive"):
        records = [item["cells"][("moving_slow", arm)] for item in grouped]
        lines.append((f"{arm} exploration share", [action_metrics(records, w)["relative_exploration"] / max(1, action_metrics(records, w)["relative_eligible"]) for w in ("w1", "w2", "w3", "w4")]))
    svg(directory / "relative_action_windows.svg", "Relative eligible action selections: exploratory share", lines)


def main():
    with gzip.open(HERE / "results" / "evaluation.json.gz", "rt", encoding="utf-8") as source:
        payload = json.load(source)
    grouped, result = analyze(payload["records"])
    result.update({key: payload[key] for key in ("experiment_id", "input_identity", "config_hash", "manifest_hash", "execution_metadata")})
    (HERE / "results" / "analysis.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")
    figures(grouped, result)
    print(json.dumps(result["primary"], indent=2))


if __name__ == "__main__":
    main()
