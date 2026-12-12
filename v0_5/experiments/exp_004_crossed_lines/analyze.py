"""Read full traces, verify assignments and measure outcomes on paired recipients."""
import argparse
import csv
import gzip
from hashlib import sha256
import json
import math
from pathlib import Path
from statistics import mean, median
import numpy as np
from .simulate import HERE, P, C, T, N, AXES, LOCK, cases, point, prev, pilot

W = P["window"]
B = P["branches"]


def read(folder):
    design = json.loads((folder / "design.json").read_bytes())
    assert design["protocol_revision"] == LOCK and design["config"] == P
    assert design["cases"] == cases()
    assert all(prev.previous.sha(prev.previous.ROOT / k) == v for k, v in design["sources"].items())
    hashes = json.loads((folder / "digests.json").read_bytes())
    assert sorted(hashes) == [c["case_id"] for c in design["cases"]]
    for name, digest in sorted(hashes.items()):
        raw = gzip.decompress((folder / "traces" / (name + ".json.gz")).read_bytes())
        assert sha256(raw).hexdigest() == digest
        pair = json.loads(raw)
        assert pair["case"] == name
        yield pair


def verify_block(name, axis, part, branch, earlier):
    start = part["initial"]
    c = start["controller"]
    steps = part["frames"]
    pre = branch == "pre"
    lo, hi = (1, T) if pre else (T+1, N)
    assert steps[-1]["t"] <= hi and (steps[-1]["t"] == hi or not part["alive"])
    assert part["alive"] == (steps[-1]["energy"] > 0)
    energy = c["energy"]
    place = c["anchor"]["updated_transition"] if c["anchor"] else None
    if pre:
        assert energy == .75 and place is None
    else:
        assert energy == earlier[-1]["energy"]
    ordinal, ready = [0, 0], [1, 1]
    for f in earlier:
        for target in f["captured"]:
            j = int(target[-1])
            ordinal[j] += 1
            ready[j] = f["t"] + 9
    for t, f in enumerate(steps, lo):
        assert f["t"] == t and energy > 0
        for j, p in enumerate(f["prey"]):
            assert (p is not None) == (t >= ready[j])
            if p is not None:
                assert math.dist(p, point(name, axis, j, ordinal[j])) < 1e-11
            if f"prey-{j}" in f["captured"]:
                assert p is not None
                ordinal[j] += 1
                ready[j] = t + 9
        debit = 0 if t <= 64 else 1/256
        after = min(1., max(0., energy-debit) + len(f["captured"])*.25)
        assert after == f["energy"] and after - energy == f["gain"]
        assert f["yolk"] == max(0, .25 - t/256)
        if f["mode"] == "return":
            assert place is not None
        if after > energy:
            assert f["place_time"] == (None if branch == "no_store" else t)
        else:
            assert f["place_time"] in (place, None)
        energy, place = after, f["place_time"]


def fork_check(row, other):
    own = row["own"]["initial"]
    assert own["signature"] == row["pre"]["final"]
    if "swap" not in row:
        return
    donor = other["own"]["initial"]["controller"]
    for arm in B[1:]:
        got = row[arm]["initial"]
        expected = dict(own["controller"], anchor=donor["anchor"])
        if arm != "place":
            expected["memory"] = donor["memory"]
        assert dict(got, signature=own["signature"]) == dict(own, controller=expected)
    assert row["swap"]["initial"] == row["no_store"]["initial"]
    for x, y in zip(row["swap"]["frames"], row["no_store"]["frames"]):
        assert dict(y, place_time=x["place_time"]) == x
        if x["gain"] > 0:
            break


def returns(frames, start):
    # Use the record available before a decision, even on a catching transition.
    old = start
    hits = []
    for f in frames:
        if old is not None and old <= T and f["mode"] == "return":
            hits.append(f["t"])
        old = f["place_time"]
    return hits


def report(name, axis, row, branch, both):
    r = row[branch]
    frames = r["frames"]
    pre = branch == "pre"
    base = 0 if pre else T
    at = lambda key: next((f["t"] - base for f in frames if key(f)), None)
    catch = at(lambda f: f["captured"])
    gain = at(lambda f: f["gain"] > 0)
    early = gain is not None and gain <= P["early_gain"]
    caught = [f["t"]-base for f in frames if f["captured"]]
    last = sum(t > T-W for t in caught)
    final = frames[-1]
    result = dict(case=name, axis=axis, paired=int(both), branch=branch, steps=len(frames),
        alive=int(r["alive"]), end_step=final["t"], reserve=final["energy"],
        captures=len(caught), first_128=sum(t <= W for t in caught), last_128=last,
        first_catch=catch, first_gain=gain, gain_64=int(early), any_gain=int(gain is not None),
        late_catch=int(last>0), recovery=int(early and last and r["alive"]) if not pre else None,
        late_alive=int(bool(last) and r["alive"]), place_at_end=int(final["place_time"] is not None))
    if not pre:
        anchor = r["initial"]["controller"]["anchor"]
        hits = returns(frames, anchor["updated_transition"] if anchor else None)
        result.update(start_place=int(anchor is not None), old_returns=len(hits),
                      first_old_return=hits[0] if hits else None,
                      new_returns=sum(f["mode"] == "return" for f in frames)-len(hits))
    return result


def divergence(a, b, key="issued"):
    return next((f["t"] for f, g in zip(a["frames"], b["frames"]) if f[key] != g[key]), None)


def contrast(name, axis, row, by):
    x, y = by["swap"], by["own"]
    d = divergence(row["swap"], row["own"])
    index = d - T - 1 if d else None
    modes = [row[k]["frames"][index]["mode"] if d else "" for k in ("own", "swap")]
    counts = {k: x[k]-y[k] for k in ("alive", "captures", "gain_64", "recovery", "first_128", "last_128")}
    return dict(case=name, axis=axis, own_place=y["start_place"], donor_place=x["start_place"],
        first_donor_use=x["first_old_return"], first_command_change=d,
        first_pose_change=divergence(row["swap"], row["own"], "pose"),
        own_mode=modes[0], swap_mode=modes[1],
        place_vs_swap=divergence(row["place"], row["swap"]),
        own_vs_place=divergence(row["own"], row["place"]),
        swap_vs_no_store=divergence(row["swap"], row["no_store"]),
        own_captures=y["captures"], swap_captures=x["captures"],
        own_gain=y["first_gain"], swap_gain=x["first_gain"],
        own_alive=y["alive"], swap_alive=x["alive"],
        own_recovery=y["recovery"], swap_recovery=x["recovery"],
        **{"delta_"+k:v for k,v in counts.items()})


def save(folder, name, rows):
    with (folder / (name + ".csv")).open("w", newline="", encoding="utf-8") as out:
        w = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def summary(items, axis, branch):
    r = [x for x in items if x["branch"] == branch and (axis == "all" or x["axis"] == axis)
         and (branch == "pre" or x["paired"])]
    total = lambda k: sum(x[k] for x in r)
    avg = lambda k: round(mean(x[k] for x in r), 6)
    med = lambda k: median(x[k] for x in r if x[k] is not None)
    return dict(branch=branch, axis=axis, n=len(r),
        **{k:total(k) for k in ("alive", "captures", "any_gain", "gain_64", "late_catch", "late_alive")},
        recovery=total("recovery") if branch != "pre" else None,
        mean_reserve=avg("reserve"), mean_captures=avg("captures"), mean_first_128=avg("first_128"),
        mean_last_128=avg("last_128"), median_first_catch=med("first_catch"),
        median_first_gain=med("first_gain"), with_record=total("start_place") if branch != "pre" else None,
        used_record=sum(x["old_returns"]>0 for x in r) if branch != "pre" else None)


def intervals(items):
    # Both directions travel together in each resampled case.
    rng = np.random.default_rng(4004)
    keys = sorted({x["case"] for x in items if x["paired"]})
    ix = rng.integers(len(keys), size=(20000, len(keys)))
    table = {(x["case"], x["axis"], x["branch"]): x for x in items}
    stats = []
    for a, b in [("swap","own"), ("place","own"), ("swap","place"), ("no_store","swap")]:
        for outcome in ("captures","gain_64","recovery","alive","first_128","last_128"):
            changes = np.array([[table[c, s, a][outcome] - table[c, s, b][outcome]
                                 for s in AXES] for c in keys])
            lo, hi = np.percentile(changes.mean(1)[ix].mean(1), [2.5,97.5])
            stats.append(dict(comparison=a+" - "+b, outcome=outcome, cases=len(keys),
                improved=int((changes>0).sum()), tied=int((changes==0).sum()),
                worse=int((changes<0).sum()), difference=round(float(changes.mean()),6),
                low=round(float(lo),6), high=round(float(hi),6)))
    return stats


def analyze(folder):
    pre, post, diff, meals = [], [], [], []
    checks = dict(pairs=0, eligible_pairs=0, transitions=0, segments=0)
    for pair in read(folder):
        name, runs, both = pair["case"], pair["runs"], pair["both"]
        assert both == all(runs[a]["pre"]["alive"] for a in AXES)
        checks["pairs"] += 1
        checks["eligible_pairs"] += both
        for axis, other in zip(AXES, reversed(AXES)):
            row = runs[axis]
            before = row["pre"]
            assert before["initial"]["pose"] == runs[other]["pre"]["initial"]["pose"]
            assert before["initial"]["controller"] == runs[other]["pre"]["initial"]["controller"]
            arms = B if both else (["own"] if before["alive"] else [])
            assert sorted(row) == sorted(["pre", *arms])
            if arms:
                fork_check(row, runs[other])
            stats = {}
            for arm in ["pre", *arms]:
                part = row[arm]
                verify_block(name, axis, part, arm, before["frames"] if arm != "pre" else [])
                checks["segments"] += 1
                checks["transitions"] += len(part["frames"])
                stats[arm] = report(name, axis, row, arm, both)
                (pre if arm == "pre" else post).append(stats[arm])
                for f in part["frames"]:
                    for label in f["captured"]:
                        x,y = f["prey"][int(label[-1])]
                        meals.append(dict(case=name, axis=axis, branch=arm, t=f["t"], prey=label,
                                          x=x, y=y, mode=f["mode"], gain=f["gain"],
                                          stored=int(f["place_time"] == f["t"])))
            if both:
                diff.append(contrast(name, axis, row, stats))
    results = [summary(pre+post, a, b) for b in ["pre", *B] for a in ["all", *AXES]]
    for label, rows in [("training",pre), ("continuations",post), ("contrasts",diff),
                        ("meals",meals), ("summary",results), ("paired",intervals(post))]:
        save(folder, label, rows)
    checks.update(captures=len(meals), changed_command=sum(bool(x["first_command_change"]) for x in diff),
                  changed_path=sum(bool(x["first_pose_change"]) for x in diff),
                  place_vs_swap=sum(bool(x["place_vs_swap"]) for x in diff),
                  swap_vs_no_store=sum(bool(x["swap_vs_no_store"]) for x in diff))
    pilot.write_json(folder / "validation.json", checks)
    print(checks)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Keep assertions enabled")
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=HERE / "results")
    analyze(p.parse_args().out)
