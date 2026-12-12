"""Exploratory distances for matched continuations, in body lengths."""
import argparse
import json
import math
from pathlib import Path
from statistics import mean
from .simulate import HERE, C, AXES, T, pilot
from .analyze import read, save


def compute(folder):
    records = []
    bins = [(1,16),(17,32),(33,64),(65,128),(129,256),(257,384),(385,512)]
    for pair in read(folder):
        if not pair["both"]:
            continue
        for axis, other in zip(AXES, reversed(AXES)):
            row = pair["runs"][axis]
            idx = AXES.index(axis)
            arms = [row[x] for x in ["own","swap"]]
            place = arms[1]["initial"]["controller"]["anchor"]
            donor = None
            if place is not None:
                donor = pair["runs"][other]["pre"]["frames"][place["updated_transition"]-1]["pose"][:2]
                assert abs(donor[idx]-C) > 0
            for start, end in bins:
                if not all(len(x["frames"]) >= end and x["frames"][end-1]["energy"]>0 for x in arms):
                    continue
                values = dict(case=pair["case"], axis=axis, start=start, end=end,
                    both_alive_final=int(all(x["alive"] for x in arms)),
                    both_places=int(all(x["initial"]["controller"]["anchor"] is not None for x in arms)))
                for arm,p in zip(["own","swap"], arms):
                    pos = [f["pose"][:2] for f in p["frames"][start-1:end]]
                    values[arm+"_line"] = mean(abs(q[idx]-C) for q in pos)
                    values[arm+"_donor"] = mean(math.dist(q,donor) for q in pos) if donor else None
                records.append(values)
    save(folder, "spatial", records)
    stats = []
    for population in ("available","survivors","survivors_with_both_places"):
        for start, end in bins:
            cohort = [x for x in records if x["start"]==start and
                      (population == "available" or x["both_alive_final"]) and
                      (population != "survivors_with_both_places" or x["both_places"])]
            for what in ("line","donor"):
                s = [x for x in cohort if x["own_"+what] is not None]
                a = mean(x["own_"+what] for x in s)
                b = mean(x["swap_"+what] for x in s)
                stats.append(dict(cohort=population, start=start, end=end, target=what, n=len(s),
                                  own=round(a,5), swap=round(b,5), difference=round(b-a,5)))
    save(folder, "spatial_summary", stats)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=HERE / "results")
    compute(p.parse_args().out)
