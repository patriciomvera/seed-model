"""Render the post-hoc, equal-window capture figure from committed EXP-002 data.

Run from any working directory. Requires matplotlib; does not run simulations.
Source: commit 81539eb64f433793acd2a62e44da80a0b3308cd1, EXP-002 analysis.json.
"""

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


IDENTITY = "c7616a2f68041446eb3e154cd7d2fcd957f903ffc54db778c538289cd18e3185"
HERE = Path(__file__).resolve().parent
SOURCE = (
    HERE.parents[2]
    / "v0_4/experiments/exp_002_shared_world_evaluation/results"
    / IDENTITY
    / "analysis.json"
)


def summarize(rows, condition):
    pairs = {}
    for row in rows:
        if row["condition"] == condition:
            pairs.setdefault(row["case_id"], []).append(row)
    before, after = [], []
    for pair in pairs.values():
        if len(pair) != 2 or sum(r["survivor"] for r in pair) != 1:
            continue
        focal = next(r for r in pair if r["survivor"])
        companion = next(r for r in pair if not r["survivor"])
        end = companion["terminal_step"]
        if end < 128 or end + 128 > 1024:
            continue
        before.append(sum(end - 127 <= t <= end for t in focal["feeding_steps"]))
        after.append(sum(end < t <= end + 128 for t in focal["feeding_steps"]))
    return len(before), sum(before), sum(after)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--analysis", type=Path, default=SOURCE)
    parser.add_argument("--output", type=Path, default=HERE / "V04_OBS_002_CAPTURE_WINDOWS.svg")
    args = parser.parse_args()
    rows = json.loads(args.analysis.read_text(encoding="utf-8"))["individual_outcomes"]
    values = [summarize(rows, condition) for condition in ("B", "C")]
    if values != [(31, 78, 102), (25, 54, 85)]:
        raise ValueError("Input differs from the documented EXP-002 cohort.")

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11,
                         "svg.fonttype": "none", "svg.hashsalt": "V04-OBS-002"})
    fig, ax = plt.subplots(figsize=(10, 6.2))
    fig.patch.set_facecolor("#ffffff")
    fig.subplots_adjust(left=.10, right=.96, top=.74, bottom=.29)
    colors = ["#7b8495", "#237d94"]
    for phase, offset in enumerate((-.18, .18)):
        heights = [v[phase + 1] / v[0] for v in values]
        bars = ax.bar([i + offset for i in range(2)], heights, width=.32,
                      color=colors[phase], label=("Before" if phase == 0 else "After"))
        ax.bar_label(bars, labels=[f"{v:.2f}" for v in heights], padding=6, fontsize=13)
    ax.set_ylim(0, 4.15)
    ax.set_yticks(range(5))
    ax.set_ylabel("Mean captures per survivor / 128 transitions", labelpad=12)
    ax.set_xticks([0, 1], ["B · Invisible companion\n31 eligible survivors",
                          "C · Visible companion\n25 eligible survivors"])
    ax.set_axisbelow(True)
    ax.yaxis.grid(True, color="#e4e8ed")
    ax.tick_params(axis="both", length=0, pad=9)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.legend(loc="upper right", bbox_to_anchor=(1, 1.18), frameon=False, ncols=2)
    fig.text(.10, .94, "Feeding around companion exhaustion", fontsize=21, weight="bold", color="#172033")
    fig.text(.10, .875, "EXP-002 · Equal 128-transition windows · Post-hoc descriptive analysis", fontsize=11, color="#566174")
    fig.text(.10, .17, "Before: d−127 to d.  After: d+1 to d+128.  d = companion exhaustion transition.", fontsize=10)
    fig.text(.10, .125, "Only pairs with one survivor at 1,024; C case 043 lacks a complete later window.", fontsize=10)
    fig.text(.10, .08, "Outcome-selected comparison; these are not the prospective early spatial windows or a causal effect.", fontsize=9, color="#566174")
    fig.text(.10, .035, "Source: EXP-002 individual feeding steps · commit 81539eb64f433793acd2a62e44da80a0b3308cd1", fontsize=8, color="#566174")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output, metadata={"Date": None} if args.output.suffix == ".svg" else None)
    plt.close(fig)
    print(json.dumps({"B": values[0], "C": values[1], "output": str(args.output)}))


if __name__ == "__main__":
    main()
