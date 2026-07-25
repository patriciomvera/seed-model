"""Layout generation + discovery/held-out reservation at generation time (v0.2).

Generates the static discovery-phase layout set and assigns each layout to ``discovery`` or
``held_out`` AT GENERATION TIME, recording the assignment in a hashed layout manifest
following the v0.1 idiom (``{content, manifest_sha256, provenance}``). The indivisible split
unit is the LAYOUT: a layout and every trajectory derived from it share one assignment; no
transition from a held-out layout may cross the partition (task §6, SCOPE held-out
discipline).

Held-out layouts are RESERVED: their definitions are registered in the manifest, but this
module only *defines* them — raycasting, encoding, and emission happen elsewhere and operate
on discovery layouts only.

World scheme inherited from v0.1 (20×20 plane, 3 central non-overlapping square/triangle
objects) but spawns are validated for the full DISC body (radius ``D/2``), not a point agent
(Stage A §4). Spawn validity uses the shared body radius, which is identical across the two
morphology arms, so a layout's spawn is morphology-independent — a precondition for the
paired-arm design.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Tuple

import numpy as np

from seed_world import collision as C
from seed_world.geometry import Polygon, World, equilateral_triangle, square
from seed_world.morphology import PRIMARY_MORPHOLOGY
from seed_world.pose import BodyPose
from seed_world.provenance import round_field, sha256_of

# ---------------------------------------------------------------------------
# Versions + fixed committed seeds (every magic number lives here).
# ---------------------------------------------------------------------------

MANIFEST_VERSION: str = "1.0"
LAYOUT_ALGORITHM_VERSION: str = "v0.2-layout-gen-1.0"

WORLD_W: float = 20.0
WORLD_H: float = 20.0

DEFAULT_N_DISCOVERY: int = 8
DEFAULT_N_HELDOUT: int = 4

LAYOUT_SEED_BASE: int = 20260725       # layout i uses LAYOUT_SEED_BASE + i
SPLIT_SEED: int = 271828               # fixed permutation for the discovery/held-out split

SPLITS: Tuple[str, ...] = ("discovery", "held_out")

# Object placement (inherited from v0.1 confirmatory scheme).
N_OBJECTS_PER_LAYOUT: int = 3
_OBJ_CENTER_LO: float = 6.0            # objects live in the central [6,14]^2 band
_OBJ_CENTER_HI: float = 14.0
_OBJ_MIN_SEP: float = 4.0              # min center-to-center separation (no overlap)
_OBJ_SQUARE_SIZE: Tuple[float, float] = (2.0, 3.0)
_OBJ_TRI_SIZE: Tuple[float, float] = (1.2, 1.8)
_OBJ_WALL_CLEAR: float = 1.0          # keep whole object this far off the outer walls
_PLACE_MAX_TRIES: int = 2000
_SPAWN_MAX_TRIES: int = 5000

# Shared body radius (identical across arms; spawns are morphology-independent).
BODY_RADIUS: float = PRIMARY_MORPHOLOGY.radius


@dataclass(frozen=True)
class LayoutSpec:
    """A generated layout: id, world, disc-valid spawn pose, and its generation seed."""

    layout_id: str
    world: World
    spawn: BodyPose
    generation_seed: int


def layout_id(index: int) -> str:
    return f"layout_{index:03d}"


# ---------------------------------------------------------------------------
# Deterministic generation.
# ---------------------------------------------------------------------------

def _place_objects(rng: np.random.Generator) -> Tuple[Polygon, ...]:
    """Place ``N_OBJECTS_PER_LAYOUT`` non-overlapping central objects (deterministic)."""
    objs: List[Polygon] = []
    centers: List[Tuple[float, float]] = []
    tries = 0
    while len(objs) < N_OBJECTS_PER_LAYOUT:
        tries += 1
        if tries > _PLACE_MAX_TRIES:
            raise RuntimeError("layout_generation_conflict: could not place objects")
        cx = float(rng.uniform(_OBJ_CENTER_LO, _OBJ_CENTER_HI))
        cy = float(rng.uniform(_OBJ_CENTER_LO, _OBJ_CENTER_HI))
        if any(math.hypot(cx - px, cy - py) < _OBJ_MIN_SEP for px, py in centers):
            continue
        angle = float(rng.uniform(0.0, 2.0 * math.pi))
        if rng.integers(0, 2) == 0:
            obj = square((cx, cy), float(rng.uniform(*_OBJ_SQUARE_SIZE)), angle=angle)
        else:
            obj = equilateral_triangle((cx, cy), float(rng.uniform(*_OBJ_TRI_SIZE)), angle=angle)
        xs = [v[0] for v in obj.vertices]
        ys = [v[1] for v in obj.vertices]
        if (min(xs) < _OBJ_WALL_CLEAR or max(xs) > WORLD_W - _OBJ_WALL_CLEAR
                or min(ys) < _OBJ_WALL_CLEAR or max(ys) > WORLD_H - _OBJ_WALL_CLEAR):
            continue
        objs.append(obj)
        centers.append((cx, cy))
    return tuple(objs)


def _valid_disc_spawn(world: World, rng: np.random.Generator) -> BodyPose:
    """A spawn whose FULL disc body is valid: inside the world, clear of every object (§4)."""
    r = BODY_RADIUS
    lo, hi_x, hi_y = r, world.width - r, world.height - r
    for _ in range(_SPAWN_MAX_TRIES):
        x = float(rng.uniform(lo, hi_x))
        y = float(rng.uniform(lo, hi_y))
        if C.is_valid_center(world, x, y, r):
            h = float(rng.uniform(0.0, 2.0 * math.pi))
            return BodyPose(x=x, y=y, heading=h)
    raise RuntimeError("layout_generation_conflict: no valid disc spawn found")


def generate_layout(index: int) -> LayoutSpec:
    """Deterministically generate layout ``index`` (seed ``LAYOUT_SEED_BASE + index``)."""
    seed = LAYOUT_SEED_BASE + index
    rng = np.random.default_rng(seed)
    world = World(width=WORLD_W, height=WORLD_H, objects=_place_objects(rng))
    spawn = _valid_disc_spawn(world, rng)
    return LayoutSpec(layout_id=layout_id(index), world=world, spawn=spawn,
                      generation_seed=seed)


def assign_splits(n_total: int, n_heldout: int, *, split_seed: int = SPLIT_SEED
                  ) -> Dict[str, str]:
    """Deterministic discovery/held-out assignment over ``layout_000..(n_total-1)``.

    A fixed-seed permutation reserves the last ``n_heldout`` ranks as held-out; the rest are
    discovery. Depends only on ``split_seed`` — never on any percept, latent, or model output.
    """
    perm = np.random.default_rng(split_seed).permutation(n_total)
    splits: Dict[str, str] = {}
    for rank, idx in enumerate(int(i) for i in perm):
        splits[layout_id(idx)] = "held_out" if rank >= n_total - n_heldout else "discovery"
    return splits


# ---------------------------------------------------------------------------
# Canonical geometry + hashing (mirrors the v0.1 confirmatory idiom).
# ---------------------------------------------------------------------------

def _object_inventory(world: World) -> List[Dict]:
    return [{"kind": o.kind, "vertices": [[round_field(x), round_field(y)]
                                          for (x, y) in o.vertices]}
            for o in world.objects]


def geometry_canonical(world: World) -> Dict:
    """Order-invariant canonical geometry (objects sorted by canonical form)."""
    objs = _object_inventory(world)
    objs_sorted = sorted(objs, key=lambda o: sha256_of(o))
    return {"width": round_field(world.width), "height": round_field(world.height),
            "objects": objs_sorted}


def geometry_sha256(world: World) -> str:
    return sha256_of(geometry_canonical(world))


# ---------------------------------------------------------------------------
# Layout bank + manifest.
# ---------------------------------------------------------------------------

def build_layout_bank(n_total: int) -> List[LayoutSpec]:
    """Generate ``n_total`` layouts and assert geometric uniqueness."""
    bank = [generate_layout(i) for i in range(n_total)]
    hashes = [geometry_sha256(s.world) for s in bank]
    if len(set(hashes)) != n_total:
        raise RuntimeError("layout_uniqueness_conflict: duplicate geometry hashes")
    return bank


def build_layout_manifest(*, n_discovery: int = DEFAULT_N_DISCOVERY,
                          n_heldout: int = DEFAULT_N_HELDOUT,
                          source_commit: str = "UNRECORDED",
                          creation_timestamp: str = "UNRECORDED") -> Dict:
    """Assemble the immutable layout manifest (content + provenance).

    Records every layout's geometry, disc-valid spawn, and its discovery/held-out assignment.
    ``manifest_sha256`` covers the deterministic content only.
    """
    n_total = n_discovery + n_heldout
    bank = build_layout_bank(n_total)
    splits = assign_splits(n_total, n_heldout)

    layouts = []
    counts = {"discovery": 0, "held_out": 0}
    for spec in bank:
        w = spec.world
        split = splits[spec.layout_id]
        counts[split] += 1
        layouts.append({
            "layout_id": spec.layout_id,
            "split": split,
            "generation_seed": spec.generation_seed,
            "world": {"width": round_field(w.width), "height": round_field(w.height)},
            "object_inventory": _object_inventory(w),
            "canonical_geometry": geometry_canonical(w),
            "geometry_sha256": geometry_sha256(w),
            "spawn": [round_field(spec.spawn.x), round_field(spec.spawn.y),
                      round_field(spec.spawn.heading)],
            "spawn_validity": {
                "disc_inside_world_and_clear": bool(
                    C.is_valid_center(w, spec.spawn.x, spec.spawn.y, BODY_RADIUS)),
            },
        })
    assert counts == {"discovery": n_discovery, "held_out": n_heldout}, counts

    content = {
        "manifest_version": MANIFEST_VERSION,
        "generation_algorithm_version": LAYOUT_ALGORITHM_VERSION,
        "world_dimensions": {"width": round_field(WORLD_W), "height": round_field(WORLD_H)},
        "body_radius": round_field(BODY_RADIUS),
        "n_layouts": n_total,
        "split_design": {"discovery": n_discovery, "held_out": n_heldout},
        "split_seed": SPLIT_SEED,
        "split_unit": "layout",
        "split_method": "fixed-seed permutation over layout indices; no percept/latent/model "
                        "input; assigned at generation time",
        "layout_seed_base": LAYOUT_SEED_BASE,
        "object_scheme": {
            "n_objects": N_OBJECTS_PER_LAYOUT, "center_band": [_OBJ_CENTER_LO, _OBJ_CENTER_HI],
            "min_separation": _OBJ_MIN_SEP, "square_size": list(_OBJ_SQUARE_SIZE),
            "triangle_circumradius": list(_OBJ_TRI_SIZE), "wall_clearance": _OBJ_WALL_CLEAR,
            "note": "inherited from v0.1; spawns validated for the full disc body",
        },
        "layouts": layouts,
    }
    return {
        "content": content,
        "manifest_sha256": sha256_of(content),
        "provenance": {"source_commit": source_commit,
                       "creation_timestamp": creation_timestamp,
                       "note": "provenance excluded from manifest_sha256 (content only)."},
    }


def discovery_layout_ids(manifest: Dict) -> List[str]:
    return [L["layout_id"] for L in manifest["content"]["layouts"] if L["split"] == "discovery"]


def held_out_layout_ids(manifest: Dict) -> List[str]:
    return [L["layout_id"] for L in manifest["content"]["layouts"] if L["split"] == "held_out"]


def layout_spec_by_id(lid: str) -> LayoutSpec:
    """Regenerate a single layout deterministically from its id (same seed as the bank)."""
    return generate_layout(int(lid.split("_")[1]))


__all__ = [
    "MANIFEST_VERSION", "LAYOUT_ALGORITHM_VERSION", "WORLD_W", "WORLD_H",
    "DEFAULT_N_DISCOVERY", "DEFAULT_N_HELDOUT", "LAYOUT_SEED_BASE", "SPLIT_SEED",
    "SPLITS", "BODY_RADIUS", "LayoutSpec", "layout_id",
    "generate_layout", "assign_splits", "geometry_canonical", "geometry_sha256",
    "build_layout_bank", "build_layout_manifest",
    "discovery_layout_ids", "held_out_layout_ids", "layout_spec_by_id",
]
