"""Build a self-contained, recorded replay for a local desktop browser."""
import argparse
import base64
import csv
import json
import math
from pathlib import Path
import struct
from .analyze import read
from .simulate import HERE, T, P, AXES, point

MODES = ["start", "approach", "avoid", "explore", "persist", "return", "recovery"]


def pack(f):
    x, y, theta = f["pose"]
    flags = (MODES.index(f["mode"]) + 8 * int("prey-0" in f["captured"])
             + 16 * int("prey-1" in f["captured"]) + 32 * int(f["gain"] > 0))
    return struct.pack("<HHhHHhB", round(x*4000), round(y*4000),
        round(math.remainder(theta, math.tau)*10000), round(f["energy"]*256),
        f["place_time"] or 0, round(math.degrees(f["issued"][0])*100), flags)


def segment(r, arm):
    c = r["initial"]["controller"]
    opening = dict(pose=[r["initial"]["pose"][k] for k in ("x","y","heading")], mode="start",
                   issued=[0.], energy=c["energy"], captured=[], gain=0,
                   place_time=c["anchor"]["updated_transition"] if c["anchor"] else None)
    return base64.b64encode(b"".join(pack(f) for f in [opening, *r["frames"]])).decode("ascii")


def build(folder):
    data = {}
    for p in read(folder):
        item = {}
        for a in AXES:
            item[a] = {b:segment(r,b) for b,r in p["runs"][a].items()}
        n = max(sum(bool(f["captured"]) for f in p["runs"][a]["pre"]["frames"] + (
                p["runs"][a][b]["frames"] if b != "pre" else []))
                for a in AXES for b in p["runs"][a])
        item["schedule"] = [[round(point(p["case"], "H", j, k)[0],6) for k in range(n+1)] for j in (0,1)]
        data[p["case"]] = item
    with (folder / "summary.csv").open() as fh:
        outcomes = list(csv.DictReader(fh))
    with (folder / "spatial_summary.csv").open() as fh:
        distance = [r for r in csv.DictReader(fh) if r["cohort"]=="survivors_with_both_places"]
    content = dict(data=data, modes=MODES, outcomes=outcomes, distance=distance)
    html = (HERE / "viewer.html").read_text(encoding="utf-8")
    assert html.count("/*EMBED*/") == 1
    html = html.replace("/*EMBED*/",json.dumps(content, separators=(",",":")))
    (folder / "Seed-EXP004.html").write_bytes(html.encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=HERE / "results")
    build(parser.parse_args().out)
