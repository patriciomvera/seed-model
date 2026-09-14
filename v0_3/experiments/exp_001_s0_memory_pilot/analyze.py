"""Frozen analysis for EXP-001; consumes saved records without changing organism behavior."""

from __future__ import annotations

import gzip
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent


def load():
    with gzip.open(HERE / "results" / "evaluation.json.gz", "rt", encoding="utf-8") as handle:
        return json.load(handle)


def svg_lifetimes(pairs, path):
    width, height, margin = 900, 700, 60
    lines = []
    for index, pair in enumerate(pairs):
        y = margin + index * (height - 2 * margin) / max(1, len(pairs) - 1)
        x0 = margin + pair["disabled"]["T"] / 512 * (width - 2 * margin)
        x1 = margin + pair["enabled"]["T"] / 512 * (width - 2 * margin)
        color = "#1b9e77" if pair["delta_T"] > 0 else "#d95f02" if pair["delta_T"] < 0 else "#777777"
        lines.append(f'<line x1="{x0:.2f}" y1="{y:.2f}" x2="{x1:.2f}" y2="{y:.2f}" stroke="{color}" stroke-width="2"/>')
        lines.append(f'<circle cx="{x0:.2f}" cy="{y:.2f}" r="3" fill="#555"/><circle cx="{x1:.2f}" cy="{y:.2f}" r="3" fill="{color}"/>')
    path.write_text("<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"900\" height=\"700\">"
                    "<rect width=\"100%\" height=\"100%\" fill=\"white\"/>"
                    "<text x=\"60\" y=\"30\" font-size=\"16\">EXP-001 paired restricted lifetimes (gray disabled, colored enabled)</text>"
                    + "".join(lines) + "</svg>\n", encoding="utf-8")


def svg_survival(records, path):
    width, height, margin = 900, 500, 60
    paths = []
    for arm, color in (("disabled", "#555555"), ("enabled", "#1b9e77")):
        group = [record for record in records if record["arm"] == arm]
        points = []
        for time in range(513):
            alive = sum(1 for record in group if record["T"] > time or (record["T"] == 512 and record["horizon_survivor"])) / len(group)
            points.append(f"{margin + time / 512 * (width - 2 * margin):.2f},{height - margin - alive * (height - 2 * margin):.2f}")
        paths.append(f'<polyline fill="none" stroke="{color}" stroke-width="2" points="{" ".join(points)}"/>')
    path.write_text("<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"900\" height=\"500\">"
                    "<rect width=\"100%\" height=\"100%\" fill=\"white\"/>"
                    "<text x=\"60\" y=\"30\" font-size=\"16\">Fraction alive through the common 512-transition horizon</text>"
                    + "".join(paths) + "</svg>\n", encoding="utf-8")


def main():
    payload = load(); records = payload["records"]
    by_case = defaultdict(dict)
    for record in records:
        by_case[record["case_id"]][record["arm"]] = record
    pairs = []
    for case_id in sorted(by_case):
        arms = by_case[case_id]
        if set(arms) != {"enabled", "disabled"}:
            raise RuntimeError(f"incomplete pair {case_id}")
        pairs.append({"case_id": case_id, "reflection": arms["enabled"]["reflection"],
                      "enabled": arms["enabled"], "disabled": arms["disabled"],
                      "delta_T": arms["enabled"]["T"] - arms["disabled"]["T"]})
    if len(pairs) != 32:
        raise RuntimeError(f"expected 32 pairs, found {len(pairs)}")
    generator = np.random.default_rng(2026091401)
    strata = [[pair["delta_T"] for pair in pairs if pair["reflection"] == reflected] for reflected in (False, True)]
    samples = np.array([np.mean(np.concatenate([generator.choice(stratum, len(stratum), replace=True) for stratum in strata]))
                        for _ in range(10000)])
    deltas = [pair["delta_T"] for pair in pairs]
    wins = sum(delta > 0 for delta in deltas); ties = sum(delta == 0 for delta in deltas); losses = sum(delta < 0 for delta in deltas)
    def sums(arm):
        subset = [pair[arm] for pair in pairs]
        metric_names = list(subset[0]["metrics"])
        return {name: sum(item["metrics"][name] for item in subset) for name in metric_names}
    analysis = {"manifest_hash": payload["manifest_hash"], "config_hash": payload["config_hash"],
                "completed_pairs": len(pairs), "completed_lifetimes": len(records), "deltas": deltas,
                "mean_delta_T": float(np.mean(deltas)), "bootstrap_95": [float(np.quantile(samples, .025)), float(np.quantile(samples, .975))],
                "win_tie_loss": {"enabled": wins, "tie": ties, "disabled": losses},
                "horizon_survival": {arm: sum(pair[arm]["horizon_survivor"] for pair in pairs) for arm in ("enabled", "disabled")},
                "first_feed_never": {arm: sum(pair[arm]["first_feed"] is None for pair in pairs) for arm in ("enabled", "disabled")},
                "metrics": {"enabled": sums("enabled"), "disabled": sums("disabled")},
                "pairs": [{"case_id": pair["case_id"], "reflection": pair["reflection"], "enabled_T": pair["enabled"]["T"], "disabled_T": pair["disabled"]["T"], "delta_T": pair["delta_T"]} for pair in pairs]}
    results = HERE / "results"; results.mkdir(exist_ok=True)
    (results / "analysis.json").write_text(json.dumps(analysis, indent=2) + "\n", encoding="utf-8")
    svg_lifetimes(pairs, results / "paired_lifetimes.svg"); svg_survival(records, results / "survival.svg")
    print(json.dumps(analysis, indent=2))


if __name__ == "__main__":
    main()
