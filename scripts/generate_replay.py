#!/usr/bin/env python3
"""Generate the committed web replay by driving a random walk (REPLAY_SCHEMA v0.1).

Spawns the agent in the demo scene and, each step, applies a small random turn +
forward move (using Agent.turned and the collision-aware Agent.moved_forward_sliding,
so the agent slides against walls AND interior objects instead of ghosting through
them), casts the percept, and records (pose, distances). The sequence is written
straight to web/public/replays/example_run.json so the site has real data to render.

This is a PERCEPTUAL-LOOP DEMO, not learned behavior: v0.1 has no predictor and no
policy. That is recorded in the file via trajectory_source="random_walk_with_slide"
-- the "_with_slide" suffix records that poses come from the collision-aware walk.

Usage:
    python scripts/generate_replay.py [--steps N] [--seed S] [--out PATH]
"""

from __future__ import annotations

import argparse
import math
import os
import sys

# Make the seed_world package importable (it lives under experiment/).
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_REPO_ROOT, "experiment"))

import numpy as np  # noqa: E402

from seed_world.perception import HorizonRenderer  # noqa: E402
from seed_world.replay_log import write_replay  # noqa: E402
from seed_world.world import DEMO_SCENE, Sensor, perceive  # noqa: E402

# --- Named random-walk parameters (all configurable) -----------------------
DEFAULT_STEPS: int = 300
DEFAULT_SEED: int = 0
MAX_TURN_DEG: float = 20.0       # per-step turn drawn from +/- this
MIN_FORWARD: float = 0.2         # per-step forward move, world units
MAX_FORWARD: float = 0.6
# Demo-only visual standoff: keep the (point) agent roughly this far off ALL
# surfaces (walls + objects) so the god-view isn't grazing edges. It is a
# DIRECTIONAL stop distance layered on top of eps-only collision, NOT a body
# radius (the point-agent assumption is unchanged); a grazing approach can still
# end nearer than this. The collision core itself defaults to a tiny eps.
SURFACE_CLEARANCE: float = 0.3

DEFAULT_OUT = os.path.join(_REPO_ROOT, "web", "public", "replays", "example_run.json")


def random_walk_steps(scene, sensor, n_steps, seed):
    """Yield (agent, distances) for a clamped random walk from the spawn pose."""
    rng = np.random.default_rng(seed)
    agent = scene.spawn_agent()
    max_turn = math.radians(MAX_TURN_DEG)
    for _ in range(n_steps):
        percept = perceive(scene.world, agent, sensor)
        yield agent, percept.distances  # record BEFORE moving
        agent = agent.turned(float(rng.uniform(-max_turn, max_turn)))
        agent = agent.moved_forward_sliding(
            float(rng.uniform(MIN_FORWARD, MAX_FORWARD)),
            scene.world, clearance=SURFACE_CLEARANCE,
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps", type=int, default=DEFAULT_STEPS)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--out", type=str, default=DEFAULT_OUT)
    args = parser.parse_args()

    scene = DEMO_SCENE
    sensor = Sensor()  # v0.1 defaults
    # Match the perception module's convention: render_range = world diagonal,
    # so the strip has the same contrast the experiment would encode.
    renderer = HorizonRenderer(
        render_range=math.hypot(scene.world.width, scene.world.height))

    steps = list(random_walk_steps(scene, sensor, args.steps, args.seed))

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    write_replay(args.out, scene.world, sensor, renderer, steps,
                 trajectory_source="random_walk_with_slide")

    size_kb = os.path.getsize(args.out) / 1024.0
    print(f"wrote {len(steps)} steps -> {args.out} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
