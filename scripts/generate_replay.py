#!/usr/bin/env python3
"""Generate the committed web replay by driving a random walk (REPLAY_SCHEMA v0.1).

Spawns the agent in the demo scene and, each step, applies a small random turn +
forward move (using Agent.turned and the collision-aware Agent.moved_forward_sliding,
so the agent slides against walls AND interior objects instead of ghosting through
them), casts the percept, and records (pose, distances). The sequence is written
straight to web/public/replays/example_run.json so the site has real data to render.

This is a PERCEPTUAL-LOOP DEMO, not learned behavior: v0.1 has no predictor. The
motion comes from the PREINSTALLED instinct (seed_world/instinct.py), not learning.
That is recorded in the file header: trajectory_source="random_walk_with_slide"
(the "_with_slide" suffix records the collision-aware walk), plus the instinct
provenance -- instinct_version, instinct_manifest_hash, and
policy_source="instinct.random_walk_with_surface_clearance" -- tying the run to the
exact instinct that produced it.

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

from seed_world.instinct import (  # noqa: E402
    INSTINCT_VERSION,
    POLICY_SOURCE,
    SURFACE_CLEARANCE,
    manifest_hash,
    random_walk_action,
)
from seed_world.perception import HorizonRenderer  # noqa: E402
from seed_world.replay_log import write_replay  # noqa: E402
from seed_world.world import DEMO_SCENE, Sensor, perceive  # noqa: E402

# --- Demo-run parameters (how long / which seed; NOT instinct) --------------
DEFAULT_STEPS: int = 300
DEFAULT_SEED: int = 0
# The preinstalled behavior itself — the random-walk magnitudes and the
# surface-clearance standoff — lives in seed_world/instinct.py (the authoritative
# source of truth), NOT here. This script is a pure consumer: it imports the
# instinct and records which instinct it used in the replay header.

DEFAULT_OUT = os.path.join(_REPO_ROOT, "web", "public", "replays", "example_run.json")


def random_walk_steps(scene, sensor, n_steps, seed):
    """Yield (agent, distances) for the preinstalled random walk from spawn.

    The action each step comes from ``instinct.random_walk_action`` — a function
    of the agent's own RNG alone (no world, no percept). The world enters only
    afterward, through the collision core (world physics), which resolves the
    surface-clearance standoff. Instinct decision and world enforcement stay
    separate (see instinct.py / INSTINCT.md Gate 2).
    """
    rng = np.random.default_rng(seed)
    agent = scene.spawn_agent()
    for _ in range(n_steps):
        percept = perceive(scene.world, agent, sensor)
        yield agent, percept.distances  # record BEFORE moving
        turn_rad, forward = random_walk_action(rng)
        agent = agent.turned(turn_rad)
        agent = agent.moved_forward_sliding(
            forward, scene.world, clearance=SURFACE_CLEARANCE,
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
                 trajectory_source="random_walk_with_slide",
                 instinct_version=INSTINCT_VERSION,
                 instinct_manifest_hash=manifest_hash(),
                 policy_source=POLICY_SOURCE)

    size_kb = os.path.getsize(args.out) / 1024.0
    print(f"wrote {len(steps)} steps -> {args.out} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
