"""Deterministic confirmatory infrastructure for Seed Model v0.1 (pre-freeze).

This module builds the pre-freeze infrastructure the confirmatory predictor needs, and
NOTHING about the predictor itself. It produces four deterministic artifacts:

  1. a confirmatory scene-layout bank (40 layouts, distinct from DEMO_SCENE);
  2. an immutable train/validation/test layout split (28/6/6) + manifest;
  3. a pre-committed six-bin discretization of the continuous action space;
  4. an action-balanced evaluation-transition manifest guaranteeing 50 valid transitions
     per (geometric regime x action bin) cell for every validation/test layout.

Hard boundaries (enforced by construction and by tests):
  * NO predictor, NO training, NO PSS/ADI, NO DINOv2 / substrate-sensitivity dependency.
  * World semantics, collision rules, FOV, ray count, regime constants, and the action
    support are READ, never modified. DEMO_SCENE is excluded from every confirmatory split.
  * Everything is deterministic from fixed committed seeds; re-running reproduces identical
    geometry hashes, content, and manifest SHA-256s (volatile provenance excepted).

The geometric regime of a pose is the FROZEN classifier
(:func:`seed_world.diagnostics.classify_pose_regime`); the regime constants are the exact
repo defaults adopted unchanged in PREREGISTRATION.md sec 7/9.4. The action bins are fixed
SEMANTIC boundaries derived from the implemented action support (instinct.py), never from
empirical action frequencies.
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import numpy as np

from seed_world.diagnostics import (
    DEFAULT_BORDER_DEPTH_RATIO,
    DEFAULT_NEAR_SURFACE_FRAC,
    DEFAULT_OCCLUSION_EPS,
    classify_pose_regime,
)
from seed_world.instinct import MAX_FORWARD, MAX_TURN_DEG, MIN_FORWARD
from seed_world.world import (
    DEMO_SCENE,
    Agent,
    Scene,
    World,
    equilateral_triangle,
    square,
)

# ---------------------------------------------------------------------------
# Versions + fixed committed seeds (every magic number lives here).
# ---------------------------------------------------------------------------

MANIFEST_VERSION: str = "1.0"
LAYOUT_ALGORITHM_VERSION: str = "layout-gen-1.0"
EVAL_ALGORITHM_VERSION: str = "eval-gen-1.0"

# World size: the SAME 20x20 closed plane as DEMO_SCENE and every substrate diagnostic.
# Read from the world module's conventions, not changed.
WORLD_W: float = 20.0
WORLD_H: float = 20.0

N_LAYOUTS: int = 40
N_TRAIN: int = 28
N_VAL: int = 6
N_TEST: int = 6

LAYOUT_SEED_BASE: int = 20260714        # fixed; layout i uses LAYOUT_SEED_BASE + i
SPLIT_SEED: int = 314159                # fixed; deterministic split permutation
POSE_SEED_BASE: int = 700001            # per (layout, regime) source-pose stream
ACTION_SEED_BASE: int = 900001          # per (layout, regime, bin) action stream

N_OBJECTS_PER_LAYOUT: int = 3           # every layout has 3 central objects (border-rich)
_OBJ_CENTER_LO: float = 6.0             # objects live in the central [6,14]^2 band, so a
_OBJ_CENTER_HI: float = 14.0            # far wall sits behind them -> occlusion borders exist
_OBJ_MIN_SEP: float = 4.0               # min center-to-center separation (no overlap)
_OBJ_SQUARE_SIZE: Tuple[float, float] = (2.0, 3.0)      # side length range
_OBJ_TRI_SIZE: Tuple[float, float] = (1.2, 1.8)         # circumradius range
_PLACE_MAX_TRIES: int = 2000            # bounded, deterministic placement attempts
_SPAWN_MAX_TRIES: int = 5000

# Geometric regimes (the frozen 3-way set; border == border_occlusion).
REGIMES: Tuple[str, ...] = ("interior", "near_surface", "border")

# ---------------------------------------------------------------------------
# Action bins -- SEMANTIC, equal-support boundaries from the implemented support.
#
# Support (READ from instinct.py; asserted at import): turn in +/-20deg, forward in
# [0.2, 0.6]. Turn split at +/-5deg into left / straight / right; forward split at 0.4
# into slow / fast. Fixed degree->radian constants; NOT empirical quantiles.
# ---------------------------------------------------------------------------

TURN_SUPPORT_DEG: float = float(MAX_TURN_DEG)        # 20.0 (from instinct)
FORWARD_MIN_SUPPORT: float = float(MIN_FORWARD)      # 0.2
FORWARD_MAX_SUPPORT: float = float(MAX_FORWARD)      # 0.6

TURN_STRAIGHT_HALF_DEG: float = 5.0                  # |turn| <= 5deg => straight
FORWARD_SPLIT: float = 0.4                           # forward < 0.4 => slow, else fast

TURN_SUPPORT_RAD: float = math.radians(TURN_SUPPORT_DEG)
TURN_STRAIGHT_HALF_RAD: float = math.radians(TURN_STRAIGHT_HALF_DEG)

TURN_CLASSES: Tuple[str, ...] = ("left", "straight", "right")
FORWARD_CLASSES: Tuple[str, ...] = ("slow", "fast")
ACTION_BINS: Tuple[str, ...] = (
    "left_slow", "left_fast",
    "straight_slow", "straight_fast",
    "right_slow", "right_fast",
)

QUOTA_PER_CELL: int = 50                             # valid transitions per regime x bin
_POSE_SAMPLE_BUDGET: int = 400_000                   # bounded source-pose rejection budget
_SAMPLE_MARGIN: float = 0.5                          # source poses inset this far from walls

_HASH_DECIMALS: int = 9                              # rounding for canonical geometry/pose
_EPS: float = 1.0e-9


# ---------------------------------------------------------------------------
# Canonical serialization + hashing (mirrors instinct.canonical_manifest_json).
# ---------------------------------------------------------------------------

def canonical_json(obj) -> str:
    """Deterministic JSON (sorted keys, no spaces, ASCII) -- the hashing input."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def sha256_of(obj) -> str:
    """SHA-256 hex digest of the canonical serialization of ``obj``."""
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def _round(v: float) -> float:
    return round(float(v), _HASH_DECIMALS)


def geometry_canonical(world: World) -> Dict:
    """Order-invariant canonical geometry of a world (perception + collision relevant).

    Covers world bounds and every object's kind + vertex ring, rounded to a fixed
    precision. Objects are SORTED by their canonical form so two worlds that differ only
    by object ordering hash identically (a cosmetic duplicate, which must be rejected).
    """
    objs = [
        {"kind": obj.kind,
         "vertices": [[_round(x), _round(y)] for (x, y) in obj.vertices]}
        for obj in world.objects
    ]
    objs_sorted = sorted(objs, key=lambda o: canonical_json(o))
    return {"width": _round(world.width), "height": _round(world.height),
            "objects": objs_sorted}


def geometry_sha256(world: World) -> str:
    """SHA-256 of the canonical geometry -- the layout's geometric identity."""
    return sha256_of(geometry_canonical(world))


# ---------------------------------------------------------------------------
# Deterministic layout generation.
# ---------------------------------------------------------------------------

def _place_objects(rng: np.random.Generator):
    """Place N_OBJECTS_PER_LAYOUT non-overlapping central objects (deterministic).

    Squares and triangles only (the world's supported object types). Centers are drawn in
    the central band with a minimum pairwise separation so objects never overlap and each
    casts a distinct silhouette (borders are reachable). Bounded attempts; returns the
    object tuple or raises if placement is impossible (a layout_generation_conflict).
    """
    objs = []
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
            size = float(rng.uniform(*_OBJ_SQUARE_SIZE))
            obj = square((cx, cy), size, angle=angle, kind="square")
        else:
            size = float(rng.uniform(*_OBJ_TRI_SIZE))
            obj = equilateral_triangle((cx, cy), size, angle=angle, kind="triangle")
        # keep the whole object clear of the outer walls
        xs = [v[0] for v in obj.vertices]
        ys = [v[1] for v in obj.vertices]
        if min(xs) < 1.0 or max(xs) > WORLD_W - 1.0 or min(ys) < 1.0 or max(ys) > WORLD_H - 1.0:
            continue
        objs.append(obj)
        centers.append((cx, cy))
    return tuple(objs)


def _valid_spawn(world: World, rng: np.random.Generator) -> Agent:
    """A valid agent spawn: inside the world, outside every object (deterministic)."""
    m = _SAMPLE_MARGIN
    for _ in range(_SPAWN_MAX_TRIES):
        x = float(rng.uniform(m, WORLD_W - m))
        y = float(rng.uniform(m, WORLD_H - m))
        if not world.point_inside_any_object(x, y):
            h = float(rng.uniform(0.0, 2.0 * math.pi))
            return Agent(x=x, y=y, heading=h)
    raise RuntimeError("layout_generation_conflict: no valid spawn found")


def generate_layout(index: int) -> Scene:
    """Deterministically generate confirmatory layout ``index`` (0..N_LAYOUTS-1).

    Fixed seed ``LAYOUT_SEED_BASE + index``; a 20x20 closed world with 3 central,
    non-overlapping square/triangle objects and a valid spawn. Uses only the existing
    world constructors and collision-free spawn test -- world semantics are unchanged.
    The ``split`` tag is a placeholder ("train"); the authoritative split is assigned by
    :func:`assign_splits`.
    """
    if not (0 <= index < N_LAYOUTS):
        raise ValueError(f"layout index out of range: {index}")
    rng = np.random.default_rng(LAYOUT_SEED_BASE + index)
    objects = _place_objects(rng)
    world = World(width=WORLD_W, height=WORLD_H, objects=objects)
    spawn = _valid_spawn(world, rng)
    return Scene(name=f"layout_{index:03d}", world=world, agent_start=spawn, split="train")


def layout_id(index: int) -> str:
    return f"layout_{index:03d}"


# ---------------------------------------------------------------------------
# Regime classification (frozen) + regime-aware source-pose sampling.
# ---------------------------------------------------------------------------

def near_surface_band(world: World) -> float:
    """The frozen near-surface band in world units: 0.15 * world diagonal."""
    return DEFAULT_NEAR_SURFACE_FRAC * math.hypot(world.width, world.height)


def regime_of_pose(world: World, agent: Agent,
                   walls_only: Optional[World] = None) -> str:
    """The FROZEN geometric regime of a pose (interior|near_surface|border)."""
    return classify_pose_regime(
        world, agent, near_surface_band=near_surface_band(world),
        border_depth_ratio=DEFAULT_BORDER_DEPTH_RATIO,
        occlusion_eps=DEFAULT_OCCLUSION_EPS, walls_only_world=walls_only)


def regime_reachable(world: World, sample: int = 3000, seed: int = 0) -> Dict[str, int]:
    """Count, over a uniform pose sample, how many land in each regime (reachability)."""
    walls_only = World(width=world.width, height=world.height)
    rng = np.random.default_rng(seed)
    counts = {r: 0 for r in REGIMES}
    m = _SAMPLE_MARGIN
    for _ in range(sample):
        x = float(rng.uniform(m, world.width - m))
        y = float(rng.uniform(m, world.height - m))
        if world.point_inside_any_object(x, y):
            continue
        h = float(rng.uniform(0.0, 2.0 * math.pi))
        counts[regime_of_pose(world, Agent(x, y, h), walls_only)] += 1
    return counts


def sample_regime_poses(world: World, regime: str, n: int, *, seed,
                        budget: int = _POSE_SAMPLE_BUDGET) -> List[Agent]:
    """Sample ``n`` DISTINCT valid source poses whose frozen regime == ``regime``.

    Rejection sampling with a bounded budget over a reproducible stream. Poses are inset
    from the walls so they are valid standing poses; the regime is the frozen classifier's
    label. Raises if the budget is exhausted before ``n`` are found (a coverage blocker).
    """
    walls_only = World(width=world.width, height=world.height)
    rng = np.random.default_rng(seed)
    m = _SAMPLE_MARGIN
    poses: List[Agent] = []
    seen = set()
    draws = 0
    while len(poses) < n and draws < budget:
        draws += 1
        x = float(rng.uniform(m, world.width - m))
        y = float(rng.uniform(m, world.height - m))
        if world.point_inside_any_object(x, y):
            continue
        h = float(rng.uniform(0.0, 2.0 * math.pi))
        a = Agent(x, y, h)
        if regime_of_pose(world, a, walls_only) != regime:
            continue
        key = (round(x, _HASH_DECIMALS), round(y, _HASH_DECIMALS), round(h, _HASH_DECIMALS))
        if key in seen:
            continue
        seen.add(key)
        poses.append(a)
    if len(poses) < n:
        raise RuntimeError(
            f"evaluation_cell_coverage_conflict: only {len(poses)}/{n} '{regime}' poses "
            f"in {budget} draws")
    return poses


# ---------------------------------------------------------------------------
# Action bins: fixed semantic classification + in-bin sampling.
# ---------------------------------------------------------------------------

def action_in_support(action: Tuple[float, float]) -> bool:
    """True if ``(turn_rad, forward)`` lies within the registered action support."""
    turn_rad, forward = float(action[0]), float(action[1])
    return (abs(turn_rad) <= TURN_SUPPORT_RAD + _EPS
            and FORWARD_MIN_SUPPORT - _EPS <= forward <= FORWARD_MAX_SUPPORT + _EPS)


def _turn_class(turn_rad: float) -> str:
    if turn_rad < -TURN_STRAIGHT_HALF_RAD:
        return "left"
    if turn_rad > TURN_STRAIGHT_HALF_RAD:
        return "right"
    return "straight"                     # -5deg <= turn <= +5deg (inclusive)


def _forward_class(forward: float) -> str:
    return "slow" if forward < FORWARD_SPLIT else "fast"   # [0.4,0.6] => fast


def classify_action_bin(action: Tuple[float, float]) -> str:
    """Map a valid ``(turn_rad, forward)`` action to exactly one of the six bins.

    SEMANTIC boundaries (fixed, not empirical): turn < -5deg = left, |turn| <= 5deg =
    straight, turn > +5deg = right; forward in [0.2,0.4) = slow, [0.4,0.6] = fast. Raises
    ``ValueError`` for an action outside the registered support (not a valid action).
    """
    if not action_in_support(action):
        raise ValueError(f"action outside registered support: {action!r}")
    return f"{_turn_class(float(action[0]))}_{_forward_class(float(action[1]))}"


def _turn_subrange(turn_class: str) -> Tuple[float, float]:
    if turn_class == "left":
        return (-TURN_SUPPORT_RAD, -TURN_STRAIGHT_HALF_RAD)   # [-20deg, -5deg)
    if turn_class == "right":
        return (TURN_STRAIGHT_HALF_RAD, TURN_SUPPORT_RAD)     # (+5deg, +20deg]
    return (-TURN_STRAIGHT_HALF_RAD, TURN_STRAIGHT_HALF_RAD)  # [-5deg, +5deg]


def _forward_subrange(forward_class: str) -> Tuple[float, float]:
    return (FORWARD_MIN_SUPPORT, FORWARD_SPLIT) if forward_class == "slow" \
        else (FORWARD_SPLIT, FORWARD_MAX_SUPPORT)


def sample_action_in_bin(bin_label: str, rng: np.random.Generator) -> Tuple[float, float]:
    """Draw one action strictly inside ``bin_label`` (so it classifies back to it)."""
    turn_class, forward_class = bin_label.split("_")
    tlo, thi = _turn_subrange(turn_class)
    flo, fhi = _forward_subrange(forward_class)
    # Sample strictly inside the open interior of each sub-range so a measure-zero draw on
    # a boundary can never cross into a neighbouring bin.
    pad_t = (thi - tlo) * 1e-6
    pad_f = (fhi - flo) * 1e-6
    turn = float(rng.uniform(tlo + pad_t, thi - pad_t))
    forward = float(rng.uniform(flo + pad_f, fhi - pad_f))
    action = (turn, forward)
    assert classify_action_bin(action) == bin_label
    return action


def action_bin_definitions() -> Dict:
    """The serialized, pre-committed six-bin definition (boundaries, units, labels)."""
    return {
        "support": {
            "turn_rad": [-TURN_SUPPORT_RAD, TURN_SUPPORT_RAD],
            "turn_deg": [-TURN_SUPPORT_DEG, TURN_SUPPORT_DEG],
            "forward": [FORWARD_MIN_SUPPORT, FORWARD_MAX_SUPPORT],
            "source": "instinct.MAX_TURN_DEG / MIN_FORWARD / MAX_FORWARD (read, unchanged)",
        },
        "turn_split_deg": TURN_STRAIGHT_HALF_DEG,
        "forward_split": FORWARD_SPLIT,
        "method": "fixed semantic boundaries derived from the implemented support; "
                  "NOT empirical quantiles",
        "turn_bins": {
            "left": {"turn_deg": "< -5", "range_deg": [-TURN_SUPPORT_DEG, -TURN_STRAIGHT_HALF_DEG],
                     "left_inclusive": True, "right_inclusive": False},
            "straight": {"turn_deg": "-5 <= turn <= +5",
                         "range_deg": [-TURN_STRAIGHT_HALF_DEG, TURN_STRAIGHT_HALF_DEG],
                         "left_inclusive": True, "right_inclusive": True},
            "right": {"turn_deg": "> +5", "range_deg": [TURN_STRAIGHT_HALF_DEG, TURN_SUPPORT_DEG],
                      "left_inclusive": False, "right_inclusive": True},
        },
        "forward_bins": {
            "slow": {"forward": "0.2 <= forward < 0.4", "range": [FORWARD_MIN_SUPPORT, FORWARD_SPLIT],
                     "left_inclusive": True, "right_inclusive": False},
            "fast": {"forward": "0.4 <= forward <= 0.6", "range": [FORWARD_SPLIT, FORWARD_MAX_SUPPORT],
                     "left_inclusive": True, "right_inclusive": True},
        },
        "bins": list(ACTION_BINS),
        "classifier": "seed_world.confirmatory.classify_action_bin",
        "units": {"turn": "radians (compared via fixed degree constants)", "forward": "world units"},
    }


# ---------------------------------------------------------------------------
# World transition (existing semantics; no predictor).
# ---------------------------------------------------------------------------

def apply_action(world: World, agent: Agent, action: Tuple[float, float]
                 ) -> Tuple[Agent, bool]:
    """Apply ``(turn_rad, forward)`` with the EXISTING world semantics: turn in place,
    then move forward with hard collision + sliding. Returns ``(target_agent, collided)``.

    ``collided`` is True when the sliding path deviates from the free straight move (a
    surface was contacted). The end pose is guaranteed valid (inside the world, outside
    every object) by :func:`seed_world.world.slide_move`.
    """
    turn_rad, forward = float(action[0]), float(action[1])
    turned = agent.turned(turn_rad)
    free = turned.moved_forward(forward)                       # pure straight endpoint
    slid = turned.moved_forward_sliding(forward, world)        # collision-aware endpoint
    collided = (math.hypot(free.x - slid.x, free.y - slid.y) > 1.0e-6
                or not world.contains(free.x, free.y)
                or world.point_inside_any_object(free.x, free.y))
    return slid, bool(collided)


# ---------------------------------------------------------------------------
# Split assignment (deterministic; pre-predictor metadata only).
# ---------------------------------------------------------------------------

def assign_splits() -> Dict[str, str]:
    """Deterministic 28/6/6 train/validation/test assignment over layout_000..039.

    A fixed-seed permutation of the 40 layout indices, then the first 28 -> train, next 6
    -> validation, last 6 -> test. Depends ONLY on the committed SPLIT_SEED (pre-predictor
    metadata): never on embeddings, substrate sensitivity, or any predictor output.
    """
    perm = np.random.default_rng(SPLIT_SEED).permutation(N_LAYOUTS)
    splits: Dict[str, str] = {}
    for rank, idx in enumerate(int(i) for i in perm):
        if rank < N_TRAIN:
            splits[layout_id(idx)] = "train"
        elif rank < N_TRAIN + N_VAL:
            splits[layout_id(idx)] = "validation"
        else:
            splits[layout_id(idx)] = "test"
    return splits


# ---------------------------------------------------------------------------
# Layout manifest.
# ---------------------------------------------------------------------------

def _object_inventory(world: World) -> List[Dict]:
    return [
        {"kind": obj.kind,
         "vertices": [[_round(x), _round(y)] for (x, y) in obj.vertices]}
        for obj in world.objects
    ]


def build_layout_bank() -> List[Scene]:
    """Generate all 40 confirmatory layouts and assert bank-level invariants."""
    bank = [generate_layout(i) for i in range(N_LAYOUTS)]
    ids = [s.name for s in bank]
    assert ids == [layout_id(i) for i in range(N_LAYOUTS)], "layout IDs mismatch"
    hashes = [geometry_sha256(s.world) for s in bank]
    if len(set(hashes)) != N_LAYOUTS:
        raise RuntimeError("layout_uniqueness_conflict: duplicate geometry hashes")
    demo_hash = geometry_sha256(DEMO_SCENE.world)
    if demo_hash in set(hashes):
        raise RuntimeError("layout_uniqueness_conflict: a layout equals DEMO_SCENE")
    return bank


def build_layout_manifest(*, source_commit: str = "UNRECORDED",
                          creation_timestamp: str = "UNRECORDED") -> Dict:
    """Assemble the immutable layout manifest (content + provenance).

    ``manifest_sha256`` is computed over the DETERMINISTIC content only (provenance --
    timestamp + source commit -- is excluded so regeneration is reproducible).
    """
    bank = build_layout_bank()
    splits = assign_splits()
    walls_only_cache: Dict[str, World] = {}

    layouts = []
    split_counts = {"train": 0, "validation": 0, "test": 0}
    for i, scene in enumerate(bank):
        w = scene.world
        walls_only_cache[scene.name] = World(width=w.width, height=w.height)
        reach = regime_reachable(w, sample=1500, seed=LAYOUT_SEED_BASE + i)
        for r in REGIMES:
            if reach[r] < 1:
                raise RuntimeError(
                    f"regime_coverage_conflict: {scene.name} has no reachable '{r}' pose")
        split = splits[scene.name]
        split_counts[split] += 1
        layouts.append({
            "layout_id": scene.name,
            "split": split,
            "generation_seed": LAYOUT_SEED_BASE + i,
            "world": {"width": _round(w.width), "height": _round(w.height)},
            "object_inventory": _object_inventory(w),
            "canonical_geometry": geometry_canonical(w),
            "geometry_sha256": geometry_sha256(w),
            "agent_start": [_round(scene.agent_start.x), _round(scene.agent_start.y),
                            _round(scene.agent_start.heading)],
            "validity": {
                "inside_world_spawn": bool(
                    w.contains(scene.agent_start.x, scene.agent_start.y)),
                "spawn_outside_objects": bool(
                    not w.point_inside_any_object(scene.agent_start.x, scene.agent_start.y)),
            },
            "regime_reachability": {r: int(reach[r]) for r in REGIMES},
        })

    assert split_counts == {"train": N_TRAIN, "validation": N_VAL, "test": N_TEST}, \
        f"split counts != {N_TRAIN}/{N_VAL}/{N_TEST}: {split_counts}"

    content = {
        "manifest_version": MANIFEST_VERSION,
        "generation_algorithm_version": LAYOUT_ALGORITHM_VERSION,
        "world_dimensions": {"width": _round(WORLD_W), "height": _round(WORLD_H)},
        "n_layouts": N_LAYOUTS,
        "split_design": {"train_pct": 70, "validation_pct": 15, "test_pct": 15,
                         "train": N_TRAIN, "validation": N_VAL, "test": N_TEST},
        "split_seed": SPLIT_SEED,
        "split_method": "fixed-seed permutation over pre-predictor layout indices; "
                        "no predictor/embedding/substrate input",
        "regime_definition": {
            "near_surface_frac": DEFAULT_NEAR_SURFACE_FRAC,
            "border_depth_ratio": DEFAULT_BORDER_DEPTH_RATIO,
            "occlusion_eps": DEFAULT_OCCLUSION_EPS,
            "classifier": "seed_world.diagnostics.classify_pose_regime",
            "note": "frozen repo defaults adopted unchanged (PREREGISTRATION.md sec 7/9.4)",
        },
        "demo_scene_excluded": True,
        "demo_scene_geometry_sha256": geometry_sha256(DEMO_SCENE.world),
        "layouts": layouts,
    }
    manifest_sha256 = sha256_of(content)
    return {
        "content": content,
        "manifest_sha256": manifest_sha256,
        "provenance": {
            "source_commit": source_commit,
            "creation_timestamp": creation_timestamp,
            "note": "provenance is EXCLUDED from manifest_sha256 (which covers content "
                    "only) so deterministic regeneration reproduces the hash.",
        },
    }


# ---------------------------------------------------------------------------
# Evaluation-transition manifest (action-balanced coverage).
# ---------------------------------------------------------------------------

def _transition_record(layout_id_: str, split: str, source: Agent,
                       action: Tuple[float, float], target: Agent, collided: bool,
                       regime: str, bin_label: str, seed: int) -> Dict:
    core = {
        "layout_id": layout_id_,
        "split": split,
        "source": [_round(source.x), _round(source.y), _round(source.heading)],
        "action": [_round(action[0]), _round(action[1])],
        "target": [_round(target.x), _round(target.y), _round(target.heading)],
        "source_regime": regime,
        "action_bin": bin_label,
    }
    transition_id = sha256_of(core)
    return {
        "transition_id": transition_id,
        **core,
        "collided": bool(collided),
        "generation_seed": seed,
        "provenance": {"algorithm_version": EVAL_ALGORITHM_VERSION},
    }


def build_layout_eval_transitions(scene: Scene, split: str) -> Tuple[List[Dict], Dict]:
    """900 action-balanced transitions for one val/test layout (3 regimes x 6 bins x 50).

    For each regime, sample 50 distinct source poses (shared across the six bins); for each
    bin, draw one in-bin action per pose and apply the existing world transition. Every
    source regime is re-verified with the frozen classifier and every action with the fixed
    bin classifier. Returns ``(records, cell_counts)``.
    """
    world = scene.world
    walls_only = World(width=world.width, height=world.height)
    idx = int(scene.name.split("_")[1])
    records: List[Dict] = []
    cell_counts: Dict[str, int] = {}
    seen_ids = set()

    for ri, regime in enumerate(REGIMES):
        poses = sample_regime_poses(
            world, regime, QUOTA_PER_CELL, seed=[POSE_SEED_BASE, idx, ri])
        # frozen-classifier re-verification of every source pose
        for p in poses:
            assert regime_of_pose(world, p, walls_only) == regime
        for bi, bin_label in enumerate(ACTION_BINS):
            arng = np.random.default_rng([ACTION_SEED_BASE, idx, ri, bi])
            cell_seed = int(np.random.SeedSequence(
                [ACTION_SEED_BASE, idx, ri, bi]).generate_state(1)[0])
            n_cell = 0
            for p in poses:
                action = sample_action_in_bin(bin_label, arng)
                assert classify_action_bin(action) == bin_label
                target, collided = apply_action(world, p, action)
                assert world.contains(target.x, target.y)
                assert not world.point_inside_any_object(target.x, target.y)
                rec = _transition_record(scene.name, split, p, action, target,
                                         collided, regime, bin_label, cell_seed)
                assert rec["transition_id"] not in seen_ids, "duplicate transition id"
                seen_ids.add(rec["transition_id"])
                records.append(rec)
                n_cell += 1
            cell_counts[f"{regime}:{bin_label}"] = n_cell
            assert n_cell == QUOTA_PER_CELL

    assert len(records) == len(REGIMES) * len(ACTION_BINS) * QUOTA_PER_CELL == 900
    return records, cell_counts


def build_evaluation_transition_manifest(layout_manifest: Dict, *,
                                         source_commit: str = "UNRECORDED",
                                         creation_timestamp: str = "UNRECORDED") -> Dict:
    """Assemble the evaluation-transition manifest for every validation/test layout.

    Uses the split from ``layout_manifest``; regenerates each eval layout deterministically
    (same seeds as the bank) so geometry matches. ``manifest_sha256`` covers content only.
    """
    split_of = {L["layout_id"]: L["split"] for L in layout_manifest["content"]["layouts"]}
    eval_layouts = [(L["layout_id"], L["split"])
                    for L in layout_manifest["content"]["layouts"]
                    if L["split"] in ("validation", "test")]
    eval_layouts.sort(key=lambda t: t[0])

    per_layout = []
    totals = {"validation": 0, "test": 0}
    all_ids = set()
    for lid, split in eval_layouts:
        idx = int(lid.split("_")[1])
        scene = generate_layout(idx)
        assert scene.name == lid
        # geometry must match the committed layout manifest exactly
        assert geometry_sha256(scene.world) == \
            next(L["geometry_sha256"] for L in layout_manifest["content"]["layouts"]
                 if L["layout_id"] == lid)
        records, cell_counts = build_layout_eval_transitions(scene, split)
        for r in records:
            assert r["transition_id"] not in all_ids, "duplicate transition id across layouts"
            all_ids.add(r["transition_id"])
        totals[split] += len(records)
        per_layout.append({
            "layout_id": lid, "split": split,
            "n_transitions": len(records),
            "cell_counts": cell_counts,
            "transitions": records,
        })

    n_val_layouts = sum(1 for _, s in eval_layouts if s == "validation")
    n_test_layouts = sum(1 for _, s in eval_layouts if s == "test")
    content = {
        "manifest_version": MANIFEST_VERSION,
        "generation_algorithm_version": EVAL_ALGORITHM_VERSION,
        "layout_manifest_sha256": layout_manifest["manifest_sha256"],
        "regimes": list(REGIMES),
        "action_bins": list(ACTION_BINS),
        "action_bin_definitions": action_bin_definitions(),
        "quota_per_cell": QUOTA_PER_CELL,
        "transitions_per_layout": len(REGIMES) * len(ACTION_BINS) * QUOTA_PER_CELL,
        "n_validation_layouts": n_val_layouts,
        "n_test_layouts": n_test_layouts,
        "totals": {"validation": totals["validation"], "test": totals["test"]},
        "demo_scene_excluded": True,
        "pose_seed_base": POSE_SEED_BASE,
        "action_seed_base": ACTION_SEED_BASE,
        "sampling_note": "source poses from the frozen regime classifier; actions from the "
                         "fixed semantic bins; transitions via existing world+collision "
                         "semantics. No predictor/DINOv2/substrate-sensitivity input.",
        "layouts": per_layout,
    }
    return {
        "content": content,
        "manifest_sha256": sha256_of(content),
        "provenance": {"source_commit": source_commit,
                       "creation_timestamp": creation_timestamp,
                       "note": "provenance excluded from manifest_sha256 (content only)."},
    }


# ---------------------------------------------------------------------------
# Build entry point.
# ---------------------------------------------------------------------------

def write_manifests(out_dir: str, *, source_commit: str = "UNRECORDED",
                    creation_timestamp: str = "UNRECORDED") -> Dict[str, str]:
    """Build both manifests and write them to ``out_dir``; return the two file paths."""
    import os
    os.makedirs(out_dir, exist_ok=True)
    lm = build_layout_manifest(source_commit=source_commit,
                               creation_timestamp=creation_timestamp)
    em = build_evaluation_transition_manifest(
        lm, source_commit=source_commit, creation_timestamp=creation_timestamp)
    lm_path = os.path.join(out_dir, "layout_manifest.json")
    em_path = os.path.join(out_dir, "evaluation_transition_manifest.json")
    with open(lm_path, "w", encoding="utf-8") as fh:
        json.dump(lm, fh, indent=1)
    with open(em_path, "w", encoding="utf-8") as fh:
        json.dump(em, fh, indent=1)
    return {"layout_manifest": lm_path, "evaluation_transition_manifest": em_path}


if __name__ == "__main__":  # pragma: no cover - manual regeneration tool
    import datetime
    import os
    import subprocess

    _here = os.path.dirname(os.path.abspath(__file__))
    _out = os.path.join(os.path.dirname(_here), "manifests")
    try:
        _commit = subprocess.check_output(["git", "rev-parse", "HEAD"]).decode().strip()
    except Exception:
        _commit = "UNRECORDED"
    _ts = datetime.datetime.now(datetime.timezone.utc).isoformat()
    _paths = write_manifests(_out, source_commit=_commit, creation_timestamp=_ts)
    for _k, _p in _paths.items():
        print(_k, "->", _p)
