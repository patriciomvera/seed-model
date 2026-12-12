"""Build a network-independent replay. Only screen coordinates are rounded."""
import argparse
import base64
import csv
import gzip
import json
import math
from pathlib import Path
import struct
from .analyze import read_runs
from .simulate import HERE, setup, pilot

MODES = ["start", "approach", "avoid", "explore", "persist", "return", "recovery"]


def frame(f):
    x, y, theta = f["pose"]
    prey = [
        s for p in f["prey"] for s in ([round(n*4000) for n in p] if p else [65535, 65535])]
    bits = (int("prey-0" in f["captured"]) + 2 * int("prey-1" in f["captured"]) +
            4 * int(f["anchor"]) + 8 * f["writes"] + 16 * int(f["wall"]))
    return struct.pack("<HHhHHHHHBBh", round(x*4000), round(y*4000),
        round(math.remainder(theta, math.tau)*10000), *prey, round(f["energy"]*256),
        bits, MODES.index(f["mode"]), round(math.degrees(f["issued"][0])*100))


def pack(case, r):
    d, a = r["delay"], r["arm"]
    _, s, *_ = setup(case, a, d)
    opening = dict(r["initial"], mode="start", issued=[0], captured=[], anchor=False, writes=0,
                   wall=False, prey=[p.position(0) if p.available else None for p in s.prey])
    raw = b"".join(frame(f) for f in [opening, *r["frames"]])
    return base64.b64encode(raw).decode("ascii")


def build(folder):
    data, index = {}, {}
    for case, runs in read_runs(folder):
        index[case["case_id"]] = case
        for r in runs:
            key = f'{r["case"]}-{r["delay"]}-{r["arm"]}'
            if r["arm"] == "U" and r["delay"] >= 64:
                # Reuse only the verified identical suffix. Retain separate starts.
                y = next(y for y in runs if y["arm"] == "Y" and y["delay"] == r["delay"])
                assert r["frames"][64:] == y["frames"][64:]
                r = dict(r, frames=r["frames"][:64])
            data[key] = pack(case, r)
    for branch in json.loads(gzip.decompress((folder / "E14-branches.json.gz").read_bytes())):
        if branch["intervention"] == "location":
            r = branch["run"]
            data["E14-0-" + r["arm"] + "x"] = pack(index["E14"], r)
    assert len(data) == 386
    with (folder / "summary.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    meta = dict(modes=MODES, hues={key: c["food_hue"] for key,c in index.items()},
                summary=rows, traces=data)
    html = (HERE / "viewer.html").read_text(encoding="utf8")
    assert html.count("/*DATA*/") == 1
    (folder / "Seed-EXP003.html").write_bytes(html.replace("/*DATA*/", pilot.encoded(meta).decode()).encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=HERE / "results")
    build(parser.parse_args().out)
