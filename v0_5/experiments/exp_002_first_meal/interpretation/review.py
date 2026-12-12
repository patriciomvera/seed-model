"""Post hoc readings of EXP-002. Run from any directory with Python 3.10+."""
import argparse
import gzip
import hashlib
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / "results"
DIGESTS = json.loads((RESULTS / "digests.json").read_bytes())


def read(key):
    data = gzip.decompress((RESULTS / "traces" / (key + ".json.gz")).read_bytes())
    if hashlib.sha256(data).hexdigest() != DIGESTS[key]:
        raise ValueError(f"Trace digest mismatch in {key}")
    world = json.loads(data)
    assert world["key"] == key and len(world["frames"]) == 1025
    return world


def survivors(world):
    return {i for i, b in enumerate(world["frames"][-1]["bodies"], 1) if b[4]}


def group_effects(control, offer, focal):
    c, o = survivors(control), survivors(offer)
    kind = ("identical_set" if c == o else
            "same_count_different_ids" if len(c) == len(o) else "different_count")
    return {"control": sorted(c), "offer": sorted(o), "set_comparison": kind,
            "focal_delta": int(focal in o) - int(focal in c)}


def first_exposure(world, focal):
    t = next((t for t, f in enumerate(world["frames"]) if f.get("claims")), None)
    if t is None:
        return None
    who = {c["winner"] + 1 for c in world["frames"][t]["claims"]}
    # Distinguish opening-source winners even if an organism wins two prey at once.
    took_zero = any(c["winner"] + 1 == focal and c["prey"] == "prey-0"
                    for c in world["frames"][t]["claims"])
    positive = any(step == t and i == focal and keys for step, i, keys, _ in world["updates"])
    return {"step": t, "first_eaters": sorted(who), "focal_took_zero": took_zero,
            "focal_positive_write": positive}


def compare_schedules(r, f, focal):
    prefix = min(r["returns"][0][0], f["returns"][0][0])
    assert r["frames"][:prefix] == f["frames"][:prefix]
    assert first_exposure(r, focal) == first_exposure(f, focal)
    food = first_exposure(r, focal)
    return {"equal_through": prefix - 1, "opening": food,
            "focal_alive_R": focal in survivors(r), "focal_alive_F": focal in survivors(f)}


def command_changes(r, f):
    changes = {}
    for t, (x, y) in enumerate(zip(r["frames"][1:], f["frames"][1:], strict=True), 1):
        for i, (a, b) in enumerate(zip(x["actions"], y["actions"], strict=True), 1):
            if i in changes or a is None or b is None:
                continue
            if math.dist(a["issued"], b["issued"]) > 1e-9:
                changes[i] = {"t": t, "issued_R": a["issued"], "issued_F": b["issued"]}
    return changes


def example(r, f):
    changes = command_changes(r, f)
    a, b = r["frames"][23], f["frames"][23]
    assert r["frames"][:11] == f["frames"][:11]
    assert r["returns"][0][:3] == f["returns"][0][:3] == [11, 0, 1]
    assert r["returns"][0][3:] != f["returns"][0][3:]
    assert changes[5]["t"] == min(x["t"] for x in changes.values()) == 14
    assert changes[2]["t"] == 15
    assert [i for i, q in changes.items() if q["t"] == 14] == [5]
    assert changes[5]["issued_R"][1] == 0.2 and changes[5]["issued_F"][1] == 0.6
    for world, mode, sign in ((r, "avoid", 1), (f, "approach", -1)):
        cmd = world["frames"][15]["actions"][1]
        assert cmd["mode"] == mode and math.isclose(cmd["issued"][0], math.radians(20 * sign))
    assert survivors(r) == {2} and survivors(f) == {3}
    assert all(x["prey"][1] == y["prey"][1] for x, y in zip(
        r["frames"][:24], f["frames"][:24], strict=True))
    assert len(a["claims"]) == len(b["claims"]) == 1
    assert a["claims"][0]["prey"] == b["claims"][0]["prey"] == "prey-1"
    assert a["claims"][0]["eligible"] == [1] and b["claims"][0]["eligible"] == [4]
    assert r["updates"][0] == f["updates"][0] and r["updates"][0][:2] == [2, 2]
    assert r["frames"][2]["bodies"][1][3] == 0.9921875
    return {"keys": [r["key"], f["key"]], "first_write": r["updates"][0],
            "first_return_R": r["returns"][0], "first_return_F": f["returns"][0],
            "first_issued_difference_by_id": changes, "prey_1_at_23": a["prey"][1][:2],
            "winner_R_at_23": a["claims"][0]["winner"] + 1,
            "winner_F_at_23": b["claims"][0]["winner"] + 1,
            "ID2_exhaustion_F": next(t for t, fr in enumerate(f["frames"]) if not fr["bodies"][1][4])}


def review():
    out = {"classification": "exploratory post hoc", "comparisons": {}, "totals": {}}
    for arm in ("C", "B"):
        rows = {}
        for case in range(4):
            stem = f"{case:03d}-{arm}"
            controls = {s: read(f"{stem}-{s}-0") for s in "RF"}
            for focal in range(1, 6):
                offer = {s: read(f"{stem}-{s}-{focal}") for s in "RF"}
                record = {s: group_effects(controls[s], offer[s], focal) for s in "RF"}
                record["cross_schedule"] = compare_schedules(offer["R"], offer["F"], focal)
                rows[f"{stem}-{focal}"] = record
                if (case, arm, focal) == (1, "C", 2):
                    out["worked_example"] = example(offer["R"], offer["F"])
        out["comparisons"].update(rows)
        for s in "RF":
            x = [p[s] for p in rows.values()]
            counts = {k: sum(v["set_comparison"] == k for v in x)
                      for k in ("identical_set", "same_count_different_ids", "different_count")}
            counts["changed_set_same_focal_status"] = sum(
                v["control"] != v["offer"] and v["focal_delta"] == 0 for v in x)
            out["totals"][arm + "-" + s] = counts
        both = [p["cross_schedule"] for p in rows.values()]
        subset = [v for v in both if v["opening"] and v["opening"]["focal_took_zero"]
                  and v["opening"]["focal_positive_write"]]
        out["totals"][arm + "-first-prey-0-positive"] = {
            "n": len(subset), "both": sum(v["focal_alive_R"] and v["focal_alive_F"] for v in subset),
            "R_only": sum(v["focal_alive_R"] and not v["focal_alive_F"] for v in subset),
            "F_only": sum(v["focal_alive_F"] and not v["focal_alive_R"] for v in subset),
            "neither": sum(not v["focal_alive_R"] and not v["focal_alive_F"] for v in subset)}
    return out


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--json", action="store_true", help="Print full recomputation as JSON")
    args = cli.parse_args()
    result = review()
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        expected = json.loads((HERE / "review.json").read_bytes())
        if json.loads(json.dumps(result)) != expected:
            raise ValueError("Recomputed values disagree with review.json")
        print("All post hoc counts and the worked example match.")
        print(json.dumps(result["totals"], indent=2))
