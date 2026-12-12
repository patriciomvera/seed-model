"""Find every first Y/U command difference, then test remembered places in both directions."""
import argparse
import csv
import gzip
import hashlib
import json
import math
from collections import Counter
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from v0_4.reference.spatial_memory import directed_action
from v0_5.experiments.exp_003_yolk import analyze, verify
from v0_5.experiments.exp_003_yolk import simulate as sim

HERE = Path(__file__).resolve().parent
RESULTS = sim.HERE / "results"
SOURCE = "af779bb1ff847db45e5b6dd14dcc67a6ea8c73df"


def first_difference(y, u, field):
    for t, (left, right) in enumerate(zip(y, u), 1):
        if left[field] != right[field]:
            return t
    return None if len(y) == len(u) else min(len(y), len(u)) + 1


def scan(case, delay, runs):
    y, u = (runs[a]["frames"] for a in "YU")
    assert runs["Y"]["initial"]["pose"] == runs["U"]["initial"]["pose"]
    assert all(r["initial"]["energy"] + r["initial"]["yolk"] == 1 for r in runs.values())
    pose = first_difference(y, u, "pose")
    issued = first_difference(y, u, "issued")
    award = first_difference(y, u, "captured")
    write = first_difference(y, u, "anchor")
    identical = pose is None and issued is None and award is None
    row = dict(case=case["case_id"], delay=delay, identical_path_commands_catches=int(identical),
               first_pose_difference=pose, first_command_difference=issued, first_capture_difference=award,
               first_place_write_difference=write, mode_Y=None, mode_U=None, probe=0)
    if issued is not None:
        assert issued <= min(len(y), len(u))
        modes = [frames[issued-1]["mode"] for frames in (y, u)]
        row.update(mode_Y=modes[0], mode_U=modes[1], probe=int(modes == ["return", "return"]))
    return row


def replay(case, original, step, coordinates=None):
    """Reconstruct from birth. Hook the transition immediately before sensing."""
    normal = sim.world.transition
    snapshot = {}

    def observe(state, cfg, models, rngs, allocation, appearance, visible):
        if state.completed + 1 == step:
            assert not snapshot
            own = state.controllers[0]
            sight = sim.world.sensor.observe(state, cfg, 0, appearance, visible)
            snapshot.update(body=own, poses=state.poses, prey=state.prey,
                            world=cfg.world, geometry=cfg.body,
                            sensation=sim.pilot.digest([[x.tolist() for x in group] for group in sight[:2]]),
                            rng=sim.pilot.digest([rngs[0].bit_generator.state, allocation.bit_generator.state]))
            if coordinates is not None:
                incoming = replace(own.anchor, x=coordinates[0], y=coordinates[1])
                patched = replace(own, anchor=incoming)
                assert replace(patched, anchor=own.anchor) == own
                assert incoming.updated_transition == own.anchor.updated_transition
                assert incoming.gain == own.anchor.gain
                state = replace(state, controllers=(patched,))
        return normal(state, cfg, models, rngs, allocation, appearance, visible)

    with patch.object(sim.world, "transition", observe):
        run = sim.life(case, original["arm"], original["delay"])
    if coordinates is None:
        assert sim.pilot.encoded(run) == sim.pilot.encoded(original)
    else:
        assert run["opening"] == original["opening"]
        assert sim.pilot.encoded(run["frames"][:step-1]) == sim.pilot.encoded(original["frames"][:step-1])
    return snapshot, run


def outcome(run):
    frames = run["frames"]
    return len(frames), sum(len(f["captured"]) for f in frames), int(frames[-1]["energy"] > 0)


def test_pair(case, pair, runs, earlier):
    t = pair["first_command_difference"]
    before = {a: replay(case, runs[a], t)[0] for a in "YU"}
    y, u = before["Y"], before["U"]
    for key in ("poses", "prey", "world", "geometry", "sensation", "rng"):
        assert y[key] == u[key], (pair, key)
    assert y["body"].orientation == u["body"].orientation
    assert pair["first_pose_difference"] == t
    assert (pair["first_capture_difference"] or t) >= t
    assert pair["first_place_write_difference"] < t
    last = u["body"].anchor.updated_transition
    assert y["body"].anchor.updated_transition < last
    yf, uf = (runs[a]["frames"][last-1] for a in "YU")
    assert yf["captured"] == uf["captured"] and yf["captured"]
    assert yf["absorbed"] == 0 < uf["absorbed"] and not yf["anchor"] and uf["anchor"]
    assert yf["energy"] == uf["energy"] == 1
    events, branches = [], []
    for recipient, donor in (("Y", "U"), ("U", "Y")):
        original = runs[recipient]
        own, other = (before[a]["body"] for a in (recipient, donor))
        old, source = own.anchor, other.anchor
        assert (old.x, old.y) != (source.x, source.y)
        pre, changed = replay(case, original, t, (source.x, source.y))
        assert pre == before[recipient]
        factual, alternative = original["frames"][t-1], changed["frames"][t-1]
        expected = runs[donor]["frames"][t-1]
        assert alternative["mode"] == factual["mode"] == "return"
        assert factual["issued"] != expected["issued"]
        correct = list(alternative["issued"]) == expected["issued"]
        realized = alternative["pose"] == expected["pose"]
        assert list(directed_action(old, own.orientation)[0]) == factual["issued"]
        if case["case_id"] == "E14" and pair["delay"] == 0:
            assert sim.pilot.encoded(changed) == sim.pilot.encoded(earlier[recipient])
        active, captures, survivor = outcome(original)
        alt_active, alt_captures, alt_survivor = outcome(changed)
        events.append(dict(case=case["case_id"], delay=pair["delay"], step=t, recipient=recipient,
            donor=donor, usable=own.energy, yolk=original["frames"][t-2]["yolk"],
            own_place_step=old.updated_transition, donor_place_step=source.updated_transition,
            own_x=old.x, own_y=old.y, copied_x=source.x, copied_y=source.y,
            inside_arrival_radius=int(directed_action(old, own.orientation)[1]),
            turn_deg=round(math.degrees(factual["issued"][0]), 8),
            donor_deg=round(math.degrees(expected["issued"][0]), 8),
            copied_deg=round(math.degrees(alternative["issued"][0]), 8),
            command_matches_donor=int(correct), pose_matches_donor=int(realized),
            active=active, copied_active=alt_active, captures=captures, copied_captures=alt_captures,
            survived=survivor, copied_survived=alt_survivor,
            shared_sensation_sha256=pre["sensation"], shared_rng_sha256=pre["rng"],
            factual_final=original["final"], copied_final=changed["final"]))
        branches.append(dict(step=t, donor=donor, run=changed))
    return events, branches


def same_path_example(case, runs):
    """E00 at zero delay. Check the two stored places on the first intervening return."""
    contexts = {a: replay(case, runs[a], 60)[0] for a in "YU"}
    report = {}
    for a, context in contexts.items():
        own = context["body"]
        spot = own.anchor
        frames = runs[a]["frames"]
        assert spot.updated_transition == (19 if a == "Y" else 57)
        assert frames[72]["anchor"] and not any(f["anchor"] for f in frames[57:72])
        assert frames[59]["mode"] == "return"
        assert list(directed_action(spot, own.orientation)[0]) == frames[59]["issued"]
        report[a] = dict(stored_step=spot.updated_transition, x=spot.x, y=spot.y,
                         turn60=math.degrees(frames[59]["issued"][0]),
                         captures=sum(len(f["captured"]) for f in frames))
    assert (report["Y"]["x"], report["Y"]["y"]) != (report["U"]["x"], report["U"]["y"])
    assert report["Y"]["turn60"] == report["U"]["turn60"]
    return report


def generate(out):
    verify.verify()
    earlier = {x["run"]["arm"]: x["run"] for x in json.loads(
        gzip.decompress((RESULTS/"E14-branches.json.gz").read_bytes())) if x["intervention"] == "location"}
    pairs, probes, branches = [], [], []
    for case, records in analyze.read_runs(RESULTS):
        for d in sim.CONFIG["delays"]:
            runs = {x["arm"]: x for x in records if x["delay"] == d and x["arm"] in "YU"}
            row = scan(case, d, runs)
            pairs.append(row)
            if case["case_id"] == "E00" and d == 0:
                assert row["identical_path_commands_catches"] and row["first_place_write_difference"] == 57
                example = same_path_example(case, runs)
            if row["probe"]:
                events, paths = test_pair(case, row, runs, earlier)
                probes.extend(events)
                branches.extend(paths)
    selected = [r for r in pairs if r["probe"]]
    counts = Counter((r["survived"], r["copied_survived"]) for r in probes)
    payload = sim.pilot.encoded(branches)
    summary = dict(source=SOURCE, study="EXP-003", status="post hoc", pairs=len(pairs),
        identical=sum(r["identical_path_commands_catches"] for r in pairs),
        different_commands=sum(r["first_command_difference"] is not None for r in pairs),
        return_pairs=len(selected), distinct_cases=len({r["case"] for r in selected}),
        coordinate_copies=len(probes), copied_commands_match=sum(r["command_matches_donor"] for r in probes),
        copied_poses_match=sum(r["pose_matches_donor"] for r in probes),
        survival_gains=counts[0, 1], survival_losses=counts[1, 0],
        both_survive=counts[1, 1], neither_survives=counts[0, 0],
        more_catches=sum(r["copied_captures"] > r["captures"] for r in probes),
        fewer_catches=sum(r["copied_captures"] < r["captures"] for r in probes),
        same_catches=sum(r["copied_captures"] == r["captures"] for r in probes),
        E00_delay0_step60=example,
        modified_runs_sha256=hashlib.sha256(payload).hexdigest())
    assert len(pairs) == 128 and len(probes) == 2*len(selected)
    out.mkdir(parents=True, exist_ok=False)
    analyze.write_csv(out, "pairs.csv", pairs)
    analyze.write_csv(out, "interventions.csv", probes)
    sim.pilot.write_json(out / "summary.json", summary)
    (out / "continuations.json.gz").write_bytes(gzip.compress(payload, compresslevel=6, mtime=0))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, help="Create a new folder instead of checking the archived record")
    args = parser.parse_args()
    if args.out:
        generate(args.out)
    else:
        with TemporaryDirectory() as temp:
            target = Path(temp) / "repeat"
            generate(target)
            for path in target.iterdir():
                new = path.read_bytes()
                old = (HERE / "evidence" / path.name).read_bytes()
                if path.suffix == ".gz":
                    new, old = gzip.decompress(new), gzip.decompress(old)
                if new != old:
                    raise ValueError(f"Difference in {path.name}")
            print("All intervention records, controls and uncompressed trajectories match.")
