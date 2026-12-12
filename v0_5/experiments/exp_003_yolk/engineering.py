"""Regression checks on a separate seed namespace, before evaluation."""
from dataclasses import asdict
import math
from .simulate import Development, CreditAudit, setup, life, pilot, world


def check():
    case = pilot.cases("exp003-engineering")[0]
    cfg, reference, model, rng, alloc, app, _ = setup(case, "B", 0)
    _, candidate, _, rng2, alloc2, _, dev = setup(case, "B", 0)
    for t in range(1, 257):
        reference, factual = world.transition(reference, cfg, (model,), (rng,), alloc, app, True)
        dev, body, controller = dev.prepare(cfg, model)
        candidate, simulated = world.transition(candidate, body, (CreditAudit(controller),),
                                                 (rng2,), alloc2, app, True)
        assert candidate == reference and simulated == factual
        assert rng2.bit_generator.state == rng.bit_generator.state
        assert alloc2.bit_generator.state == alloc.bit_generator.state
        if reference.controllers[0].terminal:
            break
    print("Disabled extension matches original state, events and streams through", t)
    for arm, end in (("B", 192), ("Y", 256), ("U", 256)):
        f = life(case, arm, 1024)["frames"]
        assert len(f) == end and f[-1]["energy"] == 0
        assert all(not r["writes"] and not r["anchor"] and not r["reward"] for r in f)
    assert Development(4, 1/512).advance(1/256) == (Development(5, 0), 1/512)
    for d in (0, 64, 160):
        cfg, s, *_ = setup(case, "Y", d)
        _, ref, *_ = setup(case, "B", 0)
        assert all(math.dist(p.position(d), q.position(0)) < 1e-12 for p, q in zip(s.prey, ref.prey))
    print("Fasting limits, partial payment and release phases verified")


if __name__ == "__main__":
    check()
