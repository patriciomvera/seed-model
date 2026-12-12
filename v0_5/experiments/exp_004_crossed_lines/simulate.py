"""Matched vertical and horizontal feeding histories and reciprocal interventions."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from dataclasses import asdict, replace
import gzip
from hashlib import sha256
import json
import math
from pathlib import Path

from v0_5.experiments.exp_003_yolk import simulate as prev

HERE = Path(__file__).resolve().parent
P = json.loads((HERE / "config.json").read_bytes())
LOCK = "c077b9709d27c7acfeffad758a9e468d7721ee4c"
T, N = P["exchange"], P["horizon"]
C = P["side"] / 2
pilot = prev.pilot
world = prev.world
AXES = ("V", "H")


def draw(key):
    raw = sha256(("seed/v05/exp004/" + key).encode()).digest()
    return (int.from_bytes(raw[:8], "big") >> 11) / (1 << 53)


def cases():
    items = []
    for i in range(P["partitions"]):
        for case in pilot.cases(f"{P['namespace']}-{i:02}"):
            name = f"L{len(items):02}"
            case["case_id"] = name
            case["poses"][0] = [C, C, math.tau * draw(name + "/heading")]
            items.append(case)
    return items


def point(name, axis, j, ordinal):
    r = draw(f"{name}/{j}/{ordinal}")
    offset = P["min_offset"] + (P["max_offset"] - P["min_offset"]) * r
    q = C + (2 * j - 1) * offset
    return (C, q) if axis == "V" else (q, C)


def spawn(p, location):
    # Constant 45-degree prey orientation, symmetric under exchange of x and y.
    phase = math.pi / 4
    x, y = location
    center = (x - p.radius * math.cos(phase), y - p.radius * math.sin(phase))
    fixed = replace(p, center=center, phase=phase, speed=0., available=True,
                    reappears_at_step=None)
    assert math.dist(fixed.position(0, False), location) < 1e-12
    return fixed


def birth(case, axis):
    cfg, s, model, rng, alloc, appearance, dev = prev.setup(case, P["profile"], 0)
    cfg = replace(cfg, moving=False, world=replace(cfg.world, width=P["side"], height=P["side"]))
    prey = tuple(spawn(p, point(case["case_id"], axis, j, 0)) for j, p in enumerate(s.prey))
    assert len(prey) == 2 and len(s.poses) == 1
    return (cfg, replace(s, prey=prey), model, rng, alloc, appearance, dev, [0, 0])


def intervene(checkpoint, donor, arm):
    cfg, s, model, rng, alloc, appearance, dev, indices = deepcopy(checkpoint)
    own = before = s.controllers[0]
    assert own.completed == T and not own.terminal
    if arm != "own":
        assert donor.completed == T and not donor.terminal
        own = replace(own, anchor=deepcopy(donor.anchor))
        if arm != "place":
            own = replace(own, memory=deepcopy(donor.memory))
    assert replace(own, anchor=before.anchor, memory=before.memory) == before
    assert own.memory.completed_transitions == T
    return (cfg, replace(s, controllers=(own,)), model, rng, alloc, appearance, dev, indices)


def step_block(name, axis, start, stop, arm):
    cfg, s, model, rng, alloc, appearance, dev, indices = start
    frames = []
    initial = dict(signature=prev.signature(s, rng, alloc, dev), indices=indices[:],
                   controller=asdict(s.controllers[0]), pose=asdict(s.poses[0]),
                   prey=[asdict(p) for p in s.prey])
    while s.completed < stop and not s.controllers[0].terminal:
        t = s.completed + 1
        prey = list(s.prey)
        for j, p in enumerate(prey):
            if not p.available and p.reappears_at_step == s.completed:
                indices[j] += 1
                prey[j] = spawn(p, point(name, axis, j, indices[j]))
        s = replace(s, prey=tuple(prey))
        before = s.controllers[0]
        later, body, adjusted = dev.prepare(cfg, model)
        audit = prev.CreditAudit(adjusted)
        after, event = world.transition(s, body, (audit,), (rng,), alloc, appearance, True)
        own, pose = after.controllers[0], after.poses[0]
        gain = own.energy - before.energy
        claims = [c["prey"] for c in event["claims"]]
        new = own.anchor is not None and own.anchor.updated_transition == t
        assert new == (gain > 0) and (not new or claims)
        assert len(claims) <= 1 and all(c["winner"] == 0 for c in event["claims"])
        assert audit.reward == own.energy - max(0, before.energy - body.metabolic_cost)
        assert own.completed == later.age == t
        if arm == "no_store" and new:
            own = replace(own, anchor=None)
            after = replace(after, controllers=(own,))
        action = event["actions"][0]
        frames.append(dict(t=t, pose=[pose.x, pose.y, pose.heading], energy=own.energy,
            yolk=later.yolk, gain=gain, credit=audit.reward, captured=claims,
            prey=[p.position(t, False) if p.available else None for p in s.prey],
            place_time=own.anchor.updated_transition if own.anchor else None,
            writes=own.memory.update_count - before.memory.update_count,
            mode=action["mode"], issued=action["issued"], effective=action["effective"],
            contact=bool(event["contacts"])))
        dev, s = later, after
    end = (cfg, s, model, rng, alloc, appearance, dev, indices)
    return end, dict(initial=initial, frames=frames, final=prev.signature(s, rng, alloc, dev),
                     alive=not s.controllers[0].terminal)


def evaluate(case):
    name = case["case_id"]
    checkpoints = {}
    runs = {}
    for axis in AXES:
        checkpoints[axis], record = step_block(name, axis, birth(case, axis), T, "pre")
        runs[axis] = {"pre": record}
    both = all(runs[a]["pre"]["alive"] for a in AXES)
    for axis, other in zip(AXES, reversed(AXES)):
        if not runs[axis]["pre"]["alive"]:
            continue
        donor = checkpoints[other][1].controllers[0]
        for arm in P["branches"] if both else ["own"]:
            start = intervene(checkpoints[axis], donor, arm)
            _, part = step_block(name, axis, start, N, arm)
            runs[axis][arm] = part
        assert runs[axis]["own"]["initial"]["signature"] == runs[axis]["pre"]["final"]
        if both:
            assert runs[axis]["swap"]["initial"] == runs[axis]["no_store"]["initial"]
    return {"case": name, "runs": runs, "both": both}


def run_case(job):
    folder, case = job
    payload = pilot.encoded(evaluate(case))
    key = case["case_id"]
    (folder / "traces" / (key + ".json.gz")).write_bytes(gzip.compress(payload, compresslevel=6, mtime=0))
    return key, sha256(payload).hexdigest()


def main():
    if not __debug__:
        raise RuntimeError("Keep assertions enabled")
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=HERE / "results")
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    receipt = prev.previous.inputs()
    assert receipt["simulation_sha256"] == "072e3b108f207145d9d9d52029e565076474abcb21e4a93ecda85beb2acf9bfc"
    parent_files = [prev.HERE / f for f in ("__init__.py", "simulate.py", "config.json", "development.py")]
    files = [HERE / f for f in ("__init__.py", "simulate.py", "config.json", "PROTOCOL.md")]
    sources = {str(f.relative_to(prev.previous.ROOT).as_posix()): prev.previous.sha(f)
               for f in parent_files + files}
    items = cases()
    assert len({c["controller_seeds"][0] for c in items}) == 64
    folder = args.out.resolve()
    (folder / "traces").mkdir(exist_ok=False, parents=True)
    pilot.write_json(folder / "design.json", dict(protocol_revision=LOCK, parent_inputs=receipt,
        cases=items, config=P, sources=sources))
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        digests = {}
        for key, digest in pool.map(run_case, [(folder, c) for c in items]):
            print(key, digest[:12], flush=True)
            digests[key] = digest
    pilot.write_json(folder / "digests.json", digests)


if __name__ == "__main__":
    main()
