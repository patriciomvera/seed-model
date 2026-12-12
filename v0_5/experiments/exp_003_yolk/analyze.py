"""Reconstruct EXP-003 energy, event timing and paired endpoints from raw lives."""
import argparse
import csv
import gzip
import hashlib
import json
import math
from collections import Counter
from pathlib import Path
from statistics import mean
from .simulate import HERE, CONFIG, N, previous, pilot, cases, setup, FROZEN


def read_runs(folder):
    design = json.loads((folder / "design.json").read_bytes())
    digests = json.loads((folder / "digests.json").read_bytes())
    assert design["cases"] == cases() and design["config"] == CONFIG
    assert design["protocol_revision"] == FROZEN
    assert all(previous.sha(HERE / path) == sha for path, sha in design["sources"].items())
    assert set(digests) == {c["case_id"] for c in cases()}
    for case in cases():
        cid = case["case_id"]
        raw = gzip.decompress((folder / "traces" / (cid + ".json.gz")).read_bytes())
        assert hashlib.sha256(raw).hexdigest() == digests[cid]
        runs = json.loads(raw)
        assert [(r["case"], r["delay"], r["arm"]) for r in runs] == [
            (cid, d, a) for d in CONFIG["delays"] for a in CONFIG["profiles"]]
        yield case, runs


def inspect(case, run):
    d, a = run["delay"], run["arm"]
    cid, fs = run["case"], run["frames"]
    init = run["initial"]
    assert init["pose"] == case["poses"][0]
    e, y = init["energy"], init["yolk"]
    assert (e, y) == {"B": (.75, 0), "Y": (.75, .25), "U": (1, 0)}[a]
    E0 = e + y
    active_from, ordinal = [d+1, d+1], [0, 0]
    prey = setup(case, a, 0)[1].prey
    phase = [p.phase for p in prey]
    total, caploss, distance = 0., 0., 0.
    pos = init["pose"]
    meal, paid, urgent, events = [], [], [], []
    for t, f in enumerate(fs, 1):
        assert f["t"] == t and e > 0 and t <= N
        assert len(f["captured"]) == len(set(f["captured"]))
        assert set(f["captured"]) <= {"prey-0", "prey-1"}
        for j, xy in enumerate(f["prey"]):
            assert (xy is not None) == (t >= active_from[j])
            if xy is not None:
                p = prey[j]
                elapsed = t - active_from[j] + 1
                theta = phase[j] + p.sign*p.angular_speed*elapsed
                expected = (p.center[0]+p.radius*math.cos(theta), p.center[1]+p.radius*math.sin(theta))
                assert math.dist(xy, expected) < 1e-10
            if f"prey-{j}" in f["captured"]:
                assert xy is not None
                active_from[j] = t + 9
                ordinal[j] += 1
                phase[j] = previous.angle(cid, j, ordinal[j])
        y_after = max(0, y - 1/256)
        debit = 1/256 - (y-y_after)
        n = len(f["captured"])
        absorbed = min(n*.25, 1 - (e-debit))
        updated = e - debit + absorbed
        assert (f["debit"], f["yolk"], f["energy"]) == (debit, y_after, updated)
        assert f["reward"] == f["absorbed"] == absorbed
        assert f["anchor"] == (updated > e)
        assert f["writes"] in (0, 1) and (not f["writes"] or absorbed > 0)
        assert f["effective"][0] == f["issued"][0]
        assert abs(f["effective"][1]-f["issued"][1]*min(1, e/.75)) < 1e-12
        distance += math.dist(f["pose"][:2], pos[:2])
        pos = f["pose"]
        total += absorbed
        caploss += n*.25-absorbed
        if n:
            meal.extend([t]*n)
            events.append(dict(case=cid, delay=d, arm=a, step=t, prey="+".join(f["captured"]),
                               absorbed=absorbed, lost=n*.25-absorbed, write=f["writes"],
                               anchor=int(f["anchor"]), support_used=int(y > y_after)))
        if absorbed:
            paid.append(t)
        if updated <= .5:
            urgent.append(t)
        e, y = updated, y_after
        assert e + y == E0 + total - t/256
    assert len(fs) == N or e == 0
    if d == N:
        assert not meal and len(fs) == (192 if a == "B" else 256)
        assert urgent[0] == (64 if a == "B" else 128)
    first = lambda seq: seq[0] if seq else None
    return dict(case=cid, hue=case["food_hue"], delay=d, arm=a, first_offer=d+1 if len(fs)>d else None,
                first_capture=first(meal), first_absorbed=first(paid), first_urgent=first(urgent),
                yolk_end=64 if a=="Y" else None, captures=len(meal), through64=sum(t<=64 for t in meal),
                after64=sum(t>64 for t in meal), absorbed=total, lost=caploss,
                writes=sum(f["writes"] for f in fs), anchors=sum(f["anchor"] for f in fs),
                distance=round(distance, 6), active=len(fs), exhausted=len(fs) if not e else None,
                survived=int(e>0), end_reserve=e), events


def write_csv(folder, filename, rows):
    with (folder / filename).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def analyze(folder):
    lives, moves, matched, summaries, pairs = [], [], [], [], []
    checked = 0
    for case, runs in read_runs(folder):
        rows, data = {}, {}
        for r in runs:
            row, events = inspect(case, r)
            rows[r["delay"], r["arm"]] = row
            data[r["delay"], r["arm"]] = r["frames"]
            lives.append(row)
            moves.extend(events)
        for delay in CONFIG["delays"]:
            for control in "BU":
                ref, y = rows[delay, control], rows[delay, "Y"]
                f0, f1 = data[delay, control], data[delay, "Y"]
                first_move = next((i for i, (f, g) in enumerate(zip(f0, f1), 1)
                                   if f["pose"] != g["pose"]), None)
                first_command = next((i for i, (f, g) in enumerate(zip(f0, f1), 1)
                                      if f["issued"] != g["issued"]), None)
                if delay >= 64 and control == "U":
                    assert f0[63]["energy"] == f1[63]["energy"] == .75
                    assert not first_move and not first_command and f0[64:] == f1[64:]
                    checked += 1
                matched.append(dict(case=ref["case"], delay=delay, comparison="Y-"+control,
                    y=y["survived"], control=ref["survived"], change=y["survived"]-ref["survived"],
                    y_first=y["first_capture"], control_first=ref["first_capture"],
                    active_delta=y["active"]-ref["active"], captures_delta=y["captures"]-ref["captures"],
                    absorbed_delta=y["absorbed"]-ref["absorbed"], lost_delta=y["lost"]-ref["lost"],
                    first_different_pose=first_move, first_different_command=first_command))
    for d in CONFIG["delays"]:
        for a in CONFIG["profiles"]:
            group = [r for r in lives if r["delay"] == d and r["arm"] == a]
            assert len(group) == 16
            summaries.append(dict(delay=d, arm=a, n=len(group),
                reached_offer=sum(r["first_offer"] is not None for r in group),
                caught=sum(bool(r["captures"]) for r in group),
                absorbed_meal=sum(bool(r["absorbed"]) for r in group),
                caught_by64=sum(bool(r["through64"]) for r in group),
                caught_after64=sum(bool(r["after64"]) for r in group),
                survivors=sum(r["survived"] for r in group),
                mean_active=mean(r["active"] for r in group),
                mean_captures=mean(r["captures"] for r in group),
                mean_lost=mean(r["lost"] for r in group)))
        for comp in ("Y-B", "Y-U"):
            group = [r for r in matched if r["delay"] == d and r["comparison"] == comp]
            assert len(group) == 16
            counts = Counter((r["y"], r["control"]) for r in group)
            pairs.append(dict(delay=d, comparison=comp, n=len(group), gains=counts[1,0],
                losses=counts[0,1], both_alive=counts[1,1], both_dead=counts[0,0],
                difference=mean(r["change"] for r in group),
                diverged_pose=sum(r["first_different_pose"] is not None for r in group),
                diverged_command=sum(r["first_different_command"] is not None for r in group)))
    for name, table in [("lives", lives), ("captures", moves), ("matched", matched),
                        ("summary", summaries), ("pairs", pairs)]:
        write_csv(folder, name+".csv", table)
    assert len(lives) == 384 and len(matched) == 256 and checked == 96
    receipt = dict(worlds=len(lives), paired_records=len(matched), active_steps=sum(r["active"] for r in lives),
                   captures=sum(r["captures"] for r in lives), steps_with_captures=len(moves),
                   convergence_checks=checked, internal_payments=64*16*8,
                   no_food_worlds=sum(r["delay"] == N for r in lives))
    pilot.write_json(folder/"validation.json", receipt)
    print(receipt)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=HERE / "results")
    analyze(parser.parse_args().out)
