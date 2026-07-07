"""Replay-log writer: Python experiment -> web replay JSON (REPLAY_SCHEMA v0.1).

Serializes a static scene plus a sequence of (pose, distances) steps into the
single JSON document the web visualization reads. See REPLAY_SCHEMA.md for the
contract; field names and render params here are the authority's mirror image.

v0.1 scope: geometry only. No embeddings, no predictions -- the latent panel
waits until the predictor exists, and logging stub embeddings would be logging
noise dressed as a result. Pure standard library + the seed_world dataclasses;
no torch, no numpy required at write time.

Future refinement (documented, not built): stream raw per-step records to
experiment/logs/*.jsonl during a run, then compile to this replay JSON in a
separate export step. For v0.1 we emit one committed JSON directly -- the goal is
a working end-to-end artifact, not the logging pipeline.
"""

from __future__ import annotations

import json
from typing import Dict, Iterable, List, Sequence, Tuple

from seed_world.perception import HorizonRenderer
from seed_world.world import Agent, Sensor, World

REPLAY_SCHEMA_VERSION: str = "0.1"

# Rounding: distances dominate file size (n_rays per step); keep them small.
DEFAULT_DISTANCE_DECIMALS: int = 3
DEFAULT_POSE_DECIMALS: int = 4

Step = Tuple[Agent, Sequence[float]]


# ---------------------------------------------------------------------------
# Header serialization (written once; the world is static).
# ---------------------------------------------------------------------------

def world_to_json(world: World) -> Dict:
    """World bounds + object polygons (vertex rings) for the top-down god view.

    ``kind`` is a god-view label only -- the agent never perceives it.
    """
    return {
        "width": float(world.width),
        "height": float(world.height),
        "objects": [
            {"kind": obj.kind,
             "vertices": [[float(x), float(y)] for (x, y) in obj.vertices]}
            for obj in world.objects
        ],
    }


def sensor_to_json(sensor: Sensor) -> Dict:
    """The four Sensor params that fix ray angles and the value scale."""
    return {
        "fov_deg": float(sensor.fov_deg),
        "n_rays": int(sensor.n_rays),
        "max_range": float(sensor.max_range),
        # Resolved in Sensor.__post_init__ (defaults to max_range).
        "no_hit_value": float(sensor.no_hit_value),
    }


def render_to_json(renderer: HorizonRenderer) -> Dict:
    """The full HorizonRenderer parameter set JS needs to reproduce the strip.

    A mismatch on ANY of these makes the web strip diverge from the experiment
    (see REPLAY_SCHEMA.md 2.3). Emit them all; JS must read, not hard-code, them.
    """
    return {
        "mapping": renderer.mapping,
        "render_range": float(renderer.render_range),
        "knee_frac": float(renderer.knee_frac),
        "min_thickness": float(renderer.min_thickness),
        "min_opacity": float(renderer.min_opacity),
        "edge_softness": float(renderer.edge_softness),
        "height": int(renderer.height),
        "width": int(renderer.width),
    }


def _ray_ordering_json() -> Dict:
    """Machine-readable right->left convention plus the mirror warning."""
    return {
        "convention": "right_cw_to_left_ccw",
        "index_0": "agent_rightmost_ray",
        "index_last": "agent_leftmost_ray",
        "offset_formula_rad": "-fov/2 + (i + 0.5) * fov / n_rays",
        "warning": ("First-person strip: map distances[0] to the RIGHT (or "
                    "reverse before drawing). Naive left-to-right rendering "
                    "MIRRORS the horizon."),
    }


# ---------------------------------------------------------------------------
# Document assembly.
# ---------------------------------------------------------------------------

def build_replay(world: World, sensor: Sensor, renderer: HorizonRenderer,
                 steps: Iterable[Step], *, trajectory_source: str = "random_walk",
                 instinct_version: str = None,
                 instinct_manifest_hash: str = None,
                 policy_source: str = None,
                 distance_decimals: int = DEFAULT_DISTANCE_DECIMALS,
                 pose_decimals: int = DEFAULT_POSE_DECIMALS) -> Dict:
    """Build the replay document (header + steps) per REPLAY_SCHEMA v0.1.

    ``steps`` is an iterable of ``(Agent, distances)``. ``distances`` must have
    length ``sensor.n_rays`` on every step (raw world units, ordered right->left
    as produced by ``perceive``). Nothing is reordered here -- the writer logs
    ``distances`` exactly as given, so the contract's ordering is preserved.

    ``instinct_version`` / ``instinct_manifest_hash`` / ``policy_source`` are
    run-provenance metadata (REPLAY_SCHEMA.md 2.6): the exact preinstalled
    instinct (``seed_world/instinct.py``) that drove the trajectory. They extend
    the ``trajectory_source`` discipline and do not touch the per-step contract.
    Left ``None`` when a caller records no instinct provenance (honestly "unknown"
    rather than a fabricated value).
    """
    n_rays = int(sensor.n_rays)

    steps_json: List[Dict] = []
    for i, (agent, distances) in enumerate(steps):
        dvals = list(distances)
        if len(dvals) != n_rays:
            raise ValueError(
                f"step {i}: distances length {len(dvals)} != sensor.n_rays {n_rays}")
        steps_json.append({
            "step": i,
            "pose": {
                "x": round(float(agent.x), pose_decimals),
                "y": round(float(agent.y), pose_decimals),
                "heading": round(float(agent.heading), pose_decimals),
            },
            "distances": [round(float(d), distance_decimals) for d in dvals],
        })

    header = {
        "schema_version": REPLAY_SCHEMA_VERSION,
        "world": world_to_json(world),
        "sensor": sensor_to_json(sensor),
        "render": render_to_json(renderer),
        "ray_ordering": _ray_ordering_json(),
        "trajectory_source": trajectory_source,
        # Run provenance: which preinstalled instinct produced these poses
        # (REPLAY_SCHEMA.md 2.6). None = not recorded for this run.
        "instinct_version": instinct_version,
        "instinct_manifest_hash": instinct_manifest_hash,
        "policy_source": policy_source,
    }
    return {"header": header, "steps": steps_json}


def write_replay(path: str, world: World, sensor: Sensor,
                 renderer: HorizonRenderer, steps: Iterable[Step],
                 *, trajectory_source: str = "random_walk",
                 instinct_version: str = None,
                 instinct_manifest_hash: str = None,
                 policy_source: str = None,
                 distance_decimals: int = DEFAULT_DISTANCE_DECIMALS,
                 pose_decimals: int = DEFAULT_POSE_DECIMALS) -> Dict:
    """Build the replay document and write it to ``path`` as JSON. Returns it."""
    document = build_replay(
        world, sensor, renderer, steps,
        trajectory_source=trajectory_source,
        instinct_version=instinct_version,
        instinct_manifest_hash=instinct_manifest_hash,
        policy_source=policy_source,
        distance_decimals=distance_decimals, pose_decimals=pose_decimals,
    )
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(document, fh, separators=(",", ":"))
    return document


__all__ = [
    "REPLAY_SCHEMA_VERSION",
    "DEFAULT_DISTANCE_DECIMALS", "DEFAULT_POSE_DECIMALS",
    "world_to_json", "sensor_to_json", "render_to_json",
    "build_replay", "write_replay",
]
