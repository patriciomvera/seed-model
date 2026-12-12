"""Recheck stream equality. Probe E14 after selecting the discordant D0 pair."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from dataclasses import asdict, replace
import gzip
import json
import math
from pathlib import Path
from unittest.mock import patch

from . import simulate as sim
from .simulate import HERE, CONFIG, pilot, world


def capture(case, a, d, expected, save_probe=False):
    terminal = []
    original = sim.signature
    normal = world.transition
    snapshots = []

    def sign(state, rng, alloc, dev):
        if state.completed:
            terminal.append((state, rng.bit_generator.state, alloc.bit_generator.state, dev))
        return original(state, rng, alloc, dev)

    def watch(*args):
        if args[0].completed in (26, 64):
            snapshots.append(deepcopy(args))
        return normal(*args)

    with patch.object(sim, "signature", sign), patch.object(world, "transition", watch):
        run = sim.life(case, a, d)
    assert pilot.encoded(run) == pilot.encoded(expected)
    if save_probe:
        return snapshots[0]
    return terminal[0], snapshots[1]


def verify_pair(job):
    folder, case = job
    data = json.loads(gzip.decompress((folder / "traces" / (case["case_id"] + ".json.gz")).read_bytes()))
    index = {(r["arm"], r["delay"]): r for r in data}
    count = 0
    for delay in CONFIG["delays"]:
        if delay < 64:
            continue
        (y, yl), (u, ul) = [capture(case, a, delay, index[a, delay]) for a in "YU"]
        assert y == u  # Full controller/world, private RNG, allocator RNG and development.
        # The raw signatures include JSON spelling of the empty pool (0 vs 0.0).
        assert y[3].yolk == u[3].yolk == 0
        assert yl[0] == ul[0] and yl[0].completed == 64
        assert yl[3][0].bit_generator.state == ul[3][0].bit_generator.state
        assert yl[4].bit_generator.state == ul[4].bit_generator.state
        count += 1
    return count


def probe(folder):
    case = sim.cases()[14]
    runs = json.loads(gzip.decompress((folder / "traces/E14.json.gz").read_bytes()))
    src = {r["arm"]: r for r in runs if r["delay"] == 0}
    snapshots = {a: capture(case, a, 0, src[a], True) for a in "YU"}
    sy, su = [snapshots[a][0] for a in "YU"]
    assert sy.completed == su.completed == 26 and sy.poses == su.poses and sy.prey == su.prey
    assert sy.controllers[0].orientation == su.controllers[0].orientation
    assert sy.controllers[0].energy == su.controllers[0].energy == 1
    assert snapshots["Y"][3][0].bit_generator.state == snapshots["U"][3][0].bit_generator.state
    assert all(y["issued"] == u["issued"] and y["pose"] == u["pose"]
               for y, u in zip(src["Y"]["frames"][:26], src["U"]["frames"][:26]))
    anchors = {a: s[0].controllers[0].anchor for a, s in snapshots.items()}
    assert [anchors[a].updated_transition for a in "YU"] == [13, 26]
    results = []
    for receiver, donor in (("Y", "Y"), ("Y", "U"), ("U", "U"), ("U", "Y")):
        state, *rest = deepcopy(snapshots[receiver])
        own = replace(state.controllers[0], anchor=anchors[donor])
        _, evt = world.transition(replace(state, controllers=(own,)), *rest)
        decision = evt["actions"][0]
        factual = src[donor]["frames"][26]
        assert decision["mode"] == "return"
        assert list(decision["issued"]) == factual["issued"]
        results.append(dict(receiver=receiver, anchor_from=donor, stored_step=anchors[donor].updated_transition,
                            issued_turn_degrees=math.degrees(decision["issued"][0]),
                            forward=decision["issued"][1], mode=decision["mode"]))
    assert results[0]["issued_turn_degrees"] == -results[2]["issued_turn_degrees"] != 0
    return results


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=HERE / "results")
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        count = sum(pool.map(verify_pair, [(args.out, c) for c in sim.cases()]))
    assert count == 96
    report = dict(converged_at_64_and_terminal_including_rng=count,
                  post_hoc_E14_step27=probe(args.out))
    pilot.write_json(args.out / "diagnostics.json", report)
    print(report)
