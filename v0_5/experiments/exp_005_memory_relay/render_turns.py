"""Replay the two one-draw interventions in L3-035 and build an offline viewer."""

import argparse
import json
import math
from pathlib import Path

from .morphology import DRAW_BODY_JS, fixed_geometry
from .relay import arena, scene
from .replicate import HERE
from .two_turns import probe


def display(frames, t):
    """Project the recorded motion into the original 360 by 310 close-up."""
    z = min(1.0, max(0.0, (t - 257) / 10))
    u = z * z * (3 - 2 * z)
    unit = 102 - 67 * u
    cx, cy = 2.24 + 2.76 * u, 5.42 - .42 * u

    def project(point, precision=2):
        return [round(180 + (point[0] - cx) * unit, precision),
                round(155 + (cy - point[1]) * unit, precision)]

    frame = frames[t]
    trail = [project(frames[j]["pose"]) for j in range(max(234, t - 41), t + 1)]
    prey = []
    for i, point in enumerate(frame["prey"]):
        if point is not None:
            x, y = project(point)
            if -20 <= x <= 380 and -20 <= y <= 330:
                prey.append([x, y, int(frame["caught"] == f"prey-{i}")])
    pose = frame["pose"]
    shape = [*project(pose, 3), round(-math.degrees(pose[2]), 3), trail, prey]
    turn, advance = frame["effective"]
    hit = int(frame["caught"] is not None)
    label = "Caught prey" if hit else "Turn in place" if not advance else frame["mode"].capitalize()
    value = frame["used"]
    draw = "—" if value is None else f"{value:.4f}" + ("*" if frame["draw"] != value else "")
    return [shape, label, f"{round(math.degrees(turn)):+d}°", f"{advance:.2f}",
            draw, f"{frame['energy']:.3f}", hit]


def render(raw=None):
    """Use the same geometry and birth configuration as the open-water C."""
    cfg = arena.birth(scene(35, "C"), "C")[0]
    geometry = fixed_geometry(cfg)
    runs = [{f["t"]: f for f in run["frames"]} for run in probe(raw)["runs"]]
    rows = [[display(run, t) for run in runs] for t in range(247, 282)]
    template = (HERE / "two_turns.html").read_text(encoding="utf8")

    def encode(obj):
        # Keep display data stable across numerical libraries and JSON writers.
        def compact(v):
            if isinstance(v, dict):
                return {k: compact(x) for k, x in v.items()}
            if isinstance(v, list):
                return [compact(x) for x in v]
            if isinstance(v, float):
                v = round(v, 10)
                return int(v) if v.is_integer() else v
            return v
        return json.dumps(compact(obj), ensure_ascii=False, allow_nan=False, separators=(",", ":"))

    return (template.replace("/*RECORDS*/", encode(rows))
            .replace("/*BODY*/", encode(geometry))
            .replace("/*DRAW_BODY*/", DRAW_BODY_JS))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--raw", type=Path, help="Optional original EXP-005 records directory")
    args = parser.parse_args()
    args.out.write_text(render(args.raw), encoding="utf8", newline="\n")
