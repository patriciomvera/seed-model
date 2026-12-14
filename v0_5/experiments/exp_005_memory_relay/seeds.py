"""Prospective schedule. Generating inputs does not evaluate decisions."""
import math
from v0_5.experiments.exp_004_crossed_lines import simulate as e

KEY = "exp005-relay-20261214-v1"
R, L = 128, 64


def replica(i):
    c = e.pilot.cases(f"{KEY}-rep-{i//2:03}")[i%2]
    c["case_id"] = f"R{i:03}"
    return c


def relay(i, who):
    c = e.pilot.cases(f"{KEY}-link-{who}-{i//2:03}")[i%2]
    cid = f"L3-{i:03}"
    c.update(case_id=cid + who, axis="VH"[(i//2)%2], sign=(-1, 1)[(i//4)%2])
    c["poses"][0] = [5., 5., math.tau * e.draw(f"{KEY}/{cid}/heading")]
    return c


def manifest():
    cases = [replica(i) for i in range(R)] + [relay(i, w) for i in range(L) for w in "ABC"]
    seeds = [s for c in cases for s in c["seeds"].values()]
    old = e.prev.cases() + e.cases() + e.pilot.cases("pilot") + e.pilot.cases("engineering")
    assert len(set(seeds)) == len(seeds)
    assert set(seeds).isdisjoint(s for c in old for s in c["seeds"].values())
    return cases
