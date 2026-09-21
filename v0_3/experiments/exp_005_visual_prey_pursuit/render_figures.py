"""Reporting-only figures and summaries for frozen EXP-005 records."""
from __future__ import annotations

import gzip
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
ARMS = ("recovery_rom", "recovery_local", "recovery_local_spatial")
CONDITIONS = ("static_small", "moving_slow")
COLORS = {"recovery_rom": "#4C78A8", "recovery_local": "#F58518", "recovery_local_spatial": "#54A24B"}


def load():
    with gzip.open(HERE / "results" / "evaluation.json.gz", "rt", encoding="utf-8") as source:
        payload = json.load(source)
    analysis = json.loads((HERE / "results" / "analysis.json").read_text(encoding="utf-8"))
    return payload, analysis


def metric(record):
    trace = record["trace"]
    capture_steps = [row["step"] for row in trace if row["fed_ids"]]
    captures = sum(len(row["fed_ids"]) for row in trace)
    return {"restricted_reserve": sum(row["energy"] for row in trace) / 1024,
            "captures": captures, "capture_rate": captures / 1024,
            "first_capture": None if not capture_steps else capture_steps[0],
            "absorbed_energy": sum(row["absorbed_energy"] for row in trace),
            "cap_loss": sum(row["offered_energy"] - row["absorbed_energy"] for row in trace),
            "captured_then_terminal": bool(captures and record["terminal"])}


def cells(records):
    return {(record["case_id"], record["condition"], record["arm"]): record for record in records}


def summary(records):
    output = []
    for condition in CONDITIONS:
        for arm in ARMS:
            group = [record for record in records if record["condition"] == condition and record["arm"] == arm]
            values = [metric(record) for record in group]
            first = [value["first_capture"] for value in values if value["first_capture"] is not None]
            output.append({"condition": condition, "arm": arm, "lives": len(group),
                           "horizon_survivors": sum(record["horizon_survivor"] for record in group),
                           "early_terminal": sum(record["terminal"] for record in group),
                           "mean_restricted_reserve": float(np.mean([value["restricted_reserve"] for value in values])),
                           "no_capture_lives": sum(value["captures"] == 0 for value in values),
                           "captured_then_terminal_lives": sum(value["captured_then_terminal"] for value in values),
                           "mean_captures": float(np.mean([value["captures"] for value in values])),
                           "capture_rate_per_transition": float(np.mean([value["capture_rate"] for value in values])),
                           "first_capture_observed_lives": len(first),
                           "mean_first_capture_observed_only": None if not first else float(np.mean(first)),
                           "mean_absorbed_energy": float(np.mean([value["absorbed_energy"] for value in values])),
                           "mean_reserve_cap_loss": float(np.mean([value["cap_loss"] for value in values]))})
    return output


def save(fig, name):
    directory = HERE / "results" / "figures"
    directory.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(directory / name, dpi=180)
    plt.close(fig)


def paired_reserve(records, analysis):
    lookup = cells(records)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), sharey=True)
    for axis, condition in zip(axes, CONDITIONS):
        rom = np.array([metric(lookup[f"{case:03d}", condition, "recovery_rom"])["restricted_reserve"] for case in range(64)])
        spatial = np.array([metric(lookup[f"{case:03d}", condition, "recovery_local_spatial"])["restricted_reserve"] for case in range(64)])
        x = np.array([0, 1])
        for left, right in zip(rom, spatial): axis.plot(x, [left, right], color="#9e9e9e", alpha=.45, linewidth=.7)
        axis.scatter(np.zeros(64), rom, color=COLORS["recovery_rom"], label="ROM", zorder=3)
        axis.scatter(np.ones(64), spatial, color=COLORS["recovery_local_spatial"], label="local + spatial", zorder=3)
        axis.set_xticks(x, ["ROM", "local + spatial"]); axis.set_title(condition); axis.set_ylabel("full-horizon restricted reserve")
    primary = analysis["primary"]["result"]
    axes[1].text(.03, .96, f"moving primary Δ={primary['estimate']:.3f}\n95% {primary['descriptive_95'][0]:.3f}, {primary['descriptive_95'][1]:.3f}\nwin/tie/loss {primary['positive']}/{primary['tied']}/{primary['negative']}", transform=axes[1].transAxes, va="top", fontsize=9)
    axes[0].legend(loc="upper left"); fig.suptitle("Paired restricted reserve by condition (n=64 bundles)")
    save(fig, "paired_restricted_reserve.png")


def survival_capture(rows):
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    labels = [f"{row['condition'].replace('_', ' ')}\n{row['arm'].replace('recovery_', '')}" for row in rows]
    x = np.arange(6)
    axes[0].bar(x - .18, [row["horizon_survivors"] for row in rows], .36, label="horizon survivors", color="#54A24B")
    axes[0].bar(x + .18, [row["early_terminal"] for row in rows], .36, label="early terminal", color="#E45756")
    axes[0].set_xticks(x, labels, rotation=25, ha="right"); axes[0].set_ylabel("lives (n=64/cell)"); axes[0].legend(); axes[0].set_title("Survival outcome")
    axes[1].bar(x - .18, [row["mean_captures"] for row in rows], .36, label="mean captures", color="#4C78A8")
    axes[1].bar(x + .18, [row["no_capture_lives"] for row in rows], .36, label="no-capture lives", color="#B279A2")
    axes[1].set_xticks(x, labels, rotation=25, ha="right"); axes[1].set_ylabel("count"); axes[1].legend(); axes[1].set_title("Capture outcome")
    save(fig, "survival_and_capture_outcomes.png")


def time_series(records):
    fig, axes = plt.subplots(2, 2, figsize=(12, 7), sharex=True)
    for column, condition in enumerate(CONDITIONS):
        for arm in ARMS:
            group = [record for record in records if record["condition"] == condition and record["arm"] == arm]
            energy = np.zeros(1024); captures = np.zeros(1024)
            for record in group:
                for row in record["trace"]:
                    energy[row["step"] - 1] += row["energy"] / 64
                    captures[row["step"] - 1] += len(row["fed_ids"]) / 64
            axes[0, column].plot(np.arange(1, 1025), energy, label=arm.replace("recovery_", ""), color=COLORS[arm])
            axes[1, column].plot(np.arange(1, 1025), np.cumsum(captures), label=arm.replace("recovery_", ""), color=COLORS[arm])
        axes[0, column].set_title(condition); axes[0, column].set_ylabel("mean reserve, fixed n=64")
        axes[1, column].set_ylabel("mean cumulative captures, fixed n=64"); axes[1, column].set_xlabel("completed transition")
        axes[0, column].legend(fontsize=8)
    fig.suptitle("Fixed-cohort energy and cumulative captures; terminal energy tail is zero")
    save(fig, "energy_and_cumulative_captures.png")


def windows(records):
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), sharey=True)
    bounds = ((1, 256), (257, 512), (513, 768), (769, 1024))
    for axis, condition in zip(axes, CONDITIONS):
        for arm in ARMS:
            rates = []
            group = [record for record in records if record["condition"] == condition and record["arm"] == arm]
            for start, stop in bounds:
                rates.append(np.mean([sum(len(row["fed_ids"]) for row in record["trace"] if start <= row["step"] <= stop) / 256 for record in group]))
            axis.plot(range(1, 5), rates, marker="o", label=arm.replace("recovery_", ""), color=COLORS[arm])
        axis.set_xticks(range(1, 5), ["1-256", "257-512", "513-768", "769-1024"], rotation=25); axis.set_title(condition); axis.set_ylabel("mean capture rate / transition, fixed n=64"); axis.legend(fontsize=8)
    fig.suptitle("Predeclared within-life capture windows")
    save(fig, "within_life_windows.png")


def selections(records):
    lookup = cells(records)
    spatial = [(metric(lookup[f"{case:03d}", "moving_slow", "recovery_local_spatial"])["restricted_reserve"], f"{case:03d}") for case in range(64)]
    paired = [(metric(lookup[f"{case:03d}", "moving_slow", "recovery_local_spatial"])["restricted_reserve"] - metric(lookup[f"{case:03d}", "moving_slow", "recovery_rom"])["restricted_reserve"], f"{case:03d}") for case in range(64)]
    selected = [("lowest moving spatial-arm reserve", min(spatial)), ("smallest primary paired advantage", min(paired))]
    ordered = sorted(spatial)
    selected.append(("median moving spatial-arm reserve", ordered[(len(ordered) - 1) // 2]))
    seen = set(); output = []
    for rule, (value, case_id) in selected:
        if case_id not in seen:
            output.append({"rule": rule, "case_id": case_id, "value": value}); seen.add(case_id)
    return output


def trajectory_atlas(records, selected):
    lookup = cells(records); columns = ARMS + ("static_spatial",)
    fig, axes = plt.subplots(len(selected), len(columns), figsize=(15, 4.2 * len(selected)), squeeze=False)
    for row_index, selected_case in enumerate(selected):
        case_id = selected_case["case_id"]
        for col_index, column in enumerate(columns):
            condition = "static_small" if column == "static_spatial" else "moving_slow"
            arm = "recovery_local_spatial" if column == "static_spatial" else column
            record = lookup[(case_id, condition, arm)]; axis = axes[row_index, col_index]
            trace = record["trace"]
            poses = np.array([item["pose"][:2] for item in trace])
            axis.plot(poses[:, 0], poses[:, 1], color=COLORS[arm], linewidth=1.2, label="organism")
            if len(poses) > 2: axis.quiver(poses[::64, 0], poses[::64, 1], np.diff(poses[::64, 0], append=poses[-1, 0]), np.diff(poses[::64, 1], append=poses[-1, 1]), angles="xy", scale_units="xy", scale=1, width=.003, color=COLORS[arm], alpha=.7)
            for prey_index, prey_color in enumerate(("#444444", "#777777")):
                points = np.array([item["prey_before"][prey_index]["position"] for item in trace])
                axis.plot(points[:, 0], points[:, 1], color=prey_color, linestyle="--", linewidth=.8, label=f"prey {prey_index}" if row_index == 0 and col_index == 0 else None)
            capture = [item["pose"][:2] for item in trace if item["fed_ids"]]
            if capture: axis.scatter(*np.array(capture).T, marker="o", s=16, color="#D62728", label="capture" if row_index == 0 and col_index == 0 else None)
            events = [item["pose"][:2] for item in trace if item["motor_authority"] in ("return", "recovery")]
            if events: axis.scatter(*np.array(events).T, marker="s", s=8, color="#9467BD", alpha=.45, label="return/recovery" if row_index == 0 and col_index == 0 else None)
            axis.scatter(poses[-1, 0], poses[-1, 1], marker="X" if record["terminal"] else "*", s=50, color="#000000", label="terminal/end" if row_index == 0 and col_index == 0 else None)
            axis.set(xlim=(0, 12), ylim=(0, 10), aspect="equal", title=f"{case_id}: {condition}, {arm.replace('recovery_', '')}")
            if col_index == 0: axis.set_ylabel(selected_case["rule"])
    handles, labels = axes[0, 0].get_legend_handles_labels(); fig.legend(handles, labels, loc="upper center", ncol=5); fig.suptitle("Predeclared trajectory selections: arrows show sampled organism direction; X=terminal, star=horizon end", y=.995)
    save(fig, "trajectory_atlas.png")


def main():
    payload, analysis = load(); records = payload["records"]; rows = summary(records); selected = selections(records)
    paired_reserve(records, analysis); survival_capture(rows); time_series(records); windows(records); trajectory_atlas(records, selected)
    output = {"payload_sha256": __import__("hashlib").sha256((HERE / "results" / "evaluation.json.gz").read_bytes()).hexdigest(), "analysis_source_sha256": __import__("hashlib").sha256((HERE / "analyze.py").read_bytes()).hexdigest(), "summary": rows, "trajectory_selection": selected}
    (HERE / "results" / "reporting_summary.json").write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
