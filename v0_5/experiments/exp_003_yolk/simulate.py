"""EXP-003. Isolated matched lives using the frozen v0.5 physics and L controller."""
import argparse
import gzip
import hashlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, replace
from pathlib import Path

from v0_5.experiments.exp_002_first_meal import simulate as previous
from v0_5.experiments.five_larvae import run as pilot, world
from .development import Development

HERE = Path(__file__).resolve().parent
CONFIG = json.loads((HERE / "config.json").read_bytes())
FROZEN = "d7d8fcf6d84b52b331e44a1dbaa77d7640f2a792"
N = CONFIG["horizon"]


class CreditAudit:
    """Observe actual credit after the private decision, without a second update."""
    def __init__(self, controller):
        self.controller = controller
        self.reward = None

    def decide(self, **inputs):
        return self.controller.decide(**inputs)

    def complete(self, *args, **inputs):
        memory, change = self.controller.complete(*args, **inputs)
        self.reward = change.reward
        return memory, change


def cases():
    items = []
    for i in range(CONFIG["partitions"]):
        for case in pilot.cases(f"exp003-eval-{i:02}"):
            items.append(dict(case, case_id=f"E{len(items):02}"))
    return items


def setup(case, arm, delay):
    cfg, state, models, rngs, alloc, appearance = pilot.initial_world(case)
    profile = CONFIG["profiles"][arm]
    development = Development(0, profile["yolk"])
    own = replace(state.controllers[0], energy=profile["usable"])
    assert cfg.metabolic_cost == models[0].basal_cost == 1/256
    assert all(p.energy_yield == .25 and p.reappearance_delay == 8 for p in state.prey)
    assert 0 < own.energy <= 1 and 0 <= delay <= N
    prey = tuple(replace(p, phase=p.phase - p.sign * p.angular_speed * delay,
                         available=delay == 0, reappears_at_step=delay or None)
                 for p in state.prey)
    state = replace(state, controllers=(own,), poses=state.poses[:1], prey=prey)
    return cfg, state, models[0], rngs[0], alloc, appearance, development


def signature(s, rng, allocator, dev):
    return pilot.digest(dict(state=asdict(s), private=rng.bit_generator.state,
                             allocation=allocator.bit_generator.state, development=asdict(dev)))


def life(case, arm, delay):
    cid = case["case_id"]
    config, s, model, rng, alloc, appearance, dev = setup(case, arm, delay)
    opening = signature(s, rng, alloc, dev)
    initial = dict(pose=list(case["poses"][0]), energy=s.controllers[0].energy, yolk=dev.yolk)
    frames, counts = [], [0, 0]
    while s.completed < N and not s.controllers[0].terminal:
        t = s.completed + 1
        prey = list(s.prey)
        for j, p in enumerate(prey):
            if not p.available and p.reappears_at_step == s.completed:
                if s.completed != delay:
                    counts[j] += 1
                    theta = previous.angle(cid, j, counts[j])
                    p = replace(p, phase=theta - p.sign * p.angular_speed * s.completed)
                prey[j] = replace(p, available=True, reappears_at_step=None)
        s = replace(s, prey=tuple(prey))
        before = s.controllers[0]
        later, cfg, adjusted = dev.prepare(config, model)
        audited = CreditAudit(adjusted)
        after, event = world.transition(s, cfg, (audited,), (rng,), alloc, appearance, True)
        own, pose = after.controllers[0], after.poses[0]
        absorbed = own.energy - max(0, before.energy - cfg.metabolic_cost)
        captured = [c["prey"] for c in event["claims"]]
        anchor = own.anchor is not None and own.anchor.updated_transition == t
        assert audited.reward == absorbed
        assert own.completed == later.age == t
        assert not (anchor and not captured)
        assert all(v["winner"] == 0 for v in event["claims"])
        action = event["actions"][0]
        frames.append(dict(t=t, pose=[pose.x, pose.y, pose.heading],
            prey=[list(p.position(t)) if p.available else None for p in s.prey],
            captured=captured, energy=own.energy, yolk=later.yolk, absorbed=absorbed,
            debit=cfg.metabolic_cost, reward=audited.reward, anchor=anchor,
            writes=own.memory.update_count - before.memory.update_count,
            mode=action["mode"], authority=action["authority"], issued=action["issued"],
            effective=action["effective"], wall=bool(event["contacts"])))
        dev, s = later, after
    return dict(case=cid, arm=arm, delay=delay, initial=initial, opening=opening,
                frames=frames, final=signature(s, rng, alloc, dev))


def run_case(job):
    out, case = job
    runs = [life(case, a, d) for d in CONFIG["delays"] for a in CONFIG["profiles"]]
    payload = pilot.encoded(runs)
    key = case["case_id"]
    (out / "traces" / (key + ".json.gz")).write_bytes(gzip.compress(payload, compresslevel=6, mtime=0))
    return key, hashlib.sha256(payload).hexdigest()


def main():
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=HERE / "results")
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    receipt = previous.inputs()
    assert receipt["simulation_sha256"] == "072e3b108f207145d9d9d52029e565076474abcb21e4a93ecda85beb2acf9bfc"
    items = cases()
    assert len({c["controller_seeds"][0] for c in items}) == 16
    folder = args.out.resolve()
    (folder / "traces").mkdir(exist_ok=False, parents=True)
    files = ["simulate.py", "development.py", "config.json", "PROTOCOL.md", "__init__.py"]
    pilot.write_json(folder / "design.json", dict(protocol_revision=FROZEN, parent_inputs=receipt,
        cases=items, config=CONFIG, sources={f: previous.sha(HERE/f) for f in files}))
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        digests = {}
        for key, digest in pool.map(run_case, [(folder, c) for c in items]):
            print(key, digest[:12], flush=True)
            digests[key] = digest
    pilot.write_json(folder / "digests.json", digests)


if __name__ == "__main__":
    main()
