"""Render the offline E14 page from the four archived trajectories."""
import argparse
import gzip
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from v0_5.experiments.exp_003_yolk import simulate, viewer


def build():
    case = simulate.cases()[14]
    results = simulate.HERE / "results"
    with gzip.open(results / "traces/E14.json.gz", "rb") as stream:
        runs = {r["arm"]: r for r in json.load(stream)
                if r["delay"] == 0 and r["arm"] in ("Y", "U")}
    with gzip.open(results / "E14-branches.json.gz", "rb") as stream:
        runs.update({r["run"]["arm"] + "x": r["run"] for r in json.load(stream)
                     if r["intervention"] == "location"})
    if set(runs) != {"U", "Y", "Ux", "Yx"}:
        raise ValueError("Missing an E14 comparison")
    payload = {key: viewer.pack(case, run) for key, run in runs.items()}
    for step in (13, 26):
        payload[f"f{step}"] = runs["U"]["frames"][step - 1]["pose"]
    page = (HERE / "template.html").read_text(encoding="utf-8")
    for tag, data in (("/*TRACE*/", payload), ("/*MODES*/", viewer.MODES)):
        if page.count(tag) != 1:
            raise ValueError(f"Expected exactly one {tag}")
        page = page.replace(tag, json.dumps(data, separators=(",", ":")))
    license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")
    return page.replace("/*LICENSE*/", license_text)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Destination HTML file")
    path = parser.parse_args().output
    path.write_text(build(), encoding="utf-8", newline="\n")
