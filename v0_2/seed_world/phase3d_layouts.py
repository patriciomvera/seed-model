"""The Phase 3-D layout bank and its four-way split (draft; counts pending approval).

A **new** bank in its own id namespace ``p3d_layout_000 ... p3d_layout_047``, generated from
its own seed base, with four roles instead of the online bridge's three::

    calibration  +  discovery  +  validation  +  confirmatory_test (sealed)

Why a new bank rather than a re-labelling of the bridge's bank. The bridge's 32 training
layouts *trained* the very ``f_self`` checkpoints Phase 3-D evaluates, and its 8 validation
layouts *selected* them. Reusing either as Phase 3-D discovery material would mix a
predictor's training experience into the measurement of what that predictor fails to
predict. A fresh bank keeps the question clean, and the bridge's eight sealed confirmatory
layouts stay sealed, untouched, for whatever later phase opens them.

**No re-implementation.** Object placement and disc-valid spawn sampling come from
``seed_world.layouts`` (``_place_objects`` / ``_valid_disc_spawn``), exactly as
``online_layouts`` does, so this module cannot drift from the authoritative scheme. The only
things that differ are the seed base, the id namespace, and the role assignment.

**Disjointness is proved, not argued.** Layout ``i`` is generated from ``seed_base + i``, so
two banks whose seed *ranges* overlap silently share layouts. :func:`assert_disjoint_from_prior_banks`
compares geometry SHA-256 values against the committed Stage A manifest and the committed
online-bridge role manifest — hashes only, never payloads, so the firewalls of both earlier
banks stay intact while the check runs.

**Confirmatory sealing.** Confirmatory layouts are registered by identifier, role, generation
seed, geometry SHA-256 and spawn validity **only**. Their geometry is never written into the
manifest, printed, rendered, encoded, or evaluated, and :func:`open_layout` refuses to hand
one out at all. Seeds are never derived for them
(:func:`phase3d_seeds.resolve_mapping` raises).
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

from seed_world import collision as C
from seed_world import layouts as L
from seed_world import phase3d_config as cfg
from seed_world.geometry import World
from seed_world.pose import BodyPose
from seed_world.provenance import round_field, sha256_of

MANIFEST_VERSION: str = "1.0"
GENERATION_ALGORITHM_VERSION: str = "p3d-layout-gen-1.0"

#: Shared body radius — identical across every v0.2 arm, so a spawn is morphology-independent.
BODY_RADIUS: float = L.BODY_RADIUS

_V0_2_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_STAGE_A_MANIFEST = os.path.join(_V0_2_ROOT, "datasets", "discovery_small_v1",
                                 "layout_manifest.json")
_BRIDGE_MANIFEST = os.path.join(_V0_2_ROOT, "experiments", "online_random_walk_bridge_v1",
                                "_smoke", "online_layout_role_manifest.json")


class SealedLayoutError(PermissionError):
    """Something tried to open a sealed confirmatory layout."""


class SplitError(ValueError):
    """A split was ambiguous, unknown, or not openable in this context."""


@dataclass(frozen=True)
class Phase3DLayout:
    """One generated layout of the Phase 3-D bank."""

    layout_id: str
    index: int
    split: str
    world: World
    spawn: BodyPose
    generation_seed: int

    @property
    def is_sealed(self) -> bool:
        return self.split == cfg.SPLIT_CONFIRMATORY


def layout_id(index: int) -> str:
    return f"{cfg.LAYOUT_ID_PREFIX}_{index:03d}"


def layout_index(lid: str) -> int:
    return int(lid.rsplit("_", 1)[1])


# ---------------------------------------------------------------------------
# Deterministic generation (scheme reused from seed_world.layouts, unchanged).
# ---------------------------------------------------------------------------

def generate_world(index: int, *, seed_base: int = cfg.LAYOUT_SEED_BASE) -> World:
    """Generate the world for bank position ``index`` (seed ``seed_base + index``)."""
    rng = np.random.default_rng(seed_base + index)
    return World(width=L.WORLD_W, height=L.WORLD_H, objects=L._place_objects(rng))


def generate_spawn(world: World, index: int, *,
                   seed_base: int = cfg.LAYOUT_SEED_BASE) -> BodyPose:
    """A per-layout spawn whose FULL disc body is valid, from the same generator stream."""
    rng = np.random.default_rng(seed_base + index)
    L._place_objects(rng)          # advance the stream exactly as layouts.generate_layout does
    return L._valid_disc_spawn(world, rng)


def assign_splits(sizes: Optional[Dict[str, int]] = None, *,
                  split_seed: int = cfg.LAYOUT_SPLIT_SEED) -> Dict[str, str]:
    """Deterministic four-way role assignment by a fixed-seed permutation of indices.

    Depends only on ``split_seed`` — never on a percept, latent, residual, or model output,
    exactly as ``layouts.assign_splits`` and ``online_layouts.assign_roles`` do. The role
    order in the permutation is fixed (calibration, discovery, validation, confirmatory) so
    the assignment is reproducible from the manifest alone.
    """
    sizes = dict(sizes or cfg.CANDIDATE_SPLIT_SIZES)
    missing = set(cfg.SPLITS) - set(sizes)
    if missing:
        raise SplitError(f"split sizes must cover every split; missing {sorted(missing)}")
    n_total = sum(int(sizes[s]) for s in cfg.SPLITS)
    perm = np.random.default_rng(split_seed).permutation(n_total)
    order = [cfg.SPLIT_CALIBRATION, cfg.SPLIT_DISCOVERY, cfg.SPLIT_VALIDATION,
             cfg.SPLIT_CONFIRMATORY]
    bounds: List[tuple] = []
    lo = 0
    for split in order:
        hi = lo + int(sizes[split])
        bounds.append((split, lo, hi))
        lo = hi
    out: Dict[str, str] = {}
    for rank, idx in enumerate(int(i) for i in perm):
        for split, lo_b, hi_b in bounds:
            if lo_b <= rank < hi_b:
                out[layout_id(idx)] = split
                break
    return out


def build_bank(sizes: Optional[Dict[str, int]] = None, *,
               seed_base: int = cfg.LAYOUT_SEED_BASE) -> List[Phase3DLayout]:
    """Generate the whole bank and assert geometric uniqueness across it."""
    sizes = dict(sizes or cfg.CANDIDATE_SPLIT_SIZES)
    n_total = sum(int(sizes[s]) for s in cfg.SPLITS)
    splits = assign_splits(sizes, split_seed=cfg.LAYOUT_SPLIT_SEED)
    bank: List[Phase3DLayout] = []
    for i in range(n_total):
        world = generate_world(i, seed_base=seed_base)
        spawn = generate_spawn(world, i, seed_base=seed_base)
        bank.append(Phase3DLayout(layout_id=layout_id(i), index=i, split=splits[layout_id(i)],
                                  world=world, spawn=spawn, generation_seed=seed_base + i))
    hashes = [L.geometry_sha256(s.world) for s in bank]
    if len(set(hashes)) != n_total:
        raise RuntimeError("layout_uniqueness_conflict: duplicate geometry hashes in the bank")
    return bank


def layouts_in_split(bank: Sequence[Phase3DLayout], split: str) -> List[Phase3DLayout]:
    if split not in cfg.SPLITS:
        raise SplitError(f"unknown split {split!r}; expected one of {cfg.SPLITS}")
    return [s for s in bank if s.split == split]


def split_layout_ids(bank: Sequence[Phase3DLayout], split: str) -> List[str]:
    return [s.layout_id for s in layouts_in_split(bank, split)]


def open_layout(bank: Sequence[Phase3DLayout], lid: str, *,
                allowed_splits: Sequence[str] = cfg.OPENABLE_SPLITS) -> Phase3DLayout:
    """Fetch a layout by id, refusing sealed layouts and splits not allowed here.

    This is the firewall in executable form. ``allowed_splits`` narrows it further — the
    engineering smoke passes ``(calibration,)``, so a smoke run cannot reach a discovery or
    validation layout even by mistake.
    """
    for s in bank:
        if s.layout_id != lid:
            continue
        if s.is_sealed:
            raise SealedLayoutError(
                f"{lid} is a sealed {cfg.SPLIT_CONFIRMATORY} layout; opening it is forbidden. "
                "The confirmatory set stays sealed until Phase 3-C, under a separately frozen "
                "protocol.")
        if s.split not in allowed_splits:
            raise SplitError(
                f"{lid} is in split {s.split!r}, which is not openable here (allowed: "
                f"{tuple(allowed_splits)})")
        return s
    raise KeyError(f"unknown layout id {lid!r}")


def assert_split_requested_is_openable(split: str,
                                       allowed: Sequence[str] = cfg.OPENABLE_SPLITS) -> None:
    """Refuse an unknown, ambiguous, or sealed split by name, before anything is generated."""
    if split not in cfg.SPLITS:
        raise SplitError(f"unknown split {split!r}; expected one of {cfg.SPLITS}")
    if split in cfg.SEALED_SPLITS:
        raise SealedLayoutError(
            f"split {split!r} is sealed; requesting a confirmatory resource is a refusal "
            "condition, not a runtime option")
    if split not in allowed:
        raise SplitError(f"split {split!r} is not openable here (allowed: {tuple(allowed)})")


# ---------------------------------------------------------------------------
# Disjointness from the two prior banks (hashes only).
# ---------------------------------------------------------------------------

def _manifest_geometry_hashes(path: str) -> List[str]:
    """Every geometry SHA-256 in a committed layout manifest — hashes and ids only.

    Handles both manifest shapes: the Stage A manifest lists everything under ``layouts``;
    the online-bridge role manifest splits open entries from ``sealed_layouts`` (whose
    geometry is withheld but whose hash is registered). Reading the sealed hash is exactly
    what the bridge's own disjointness check does and opens no payload.
    """
    with open(path, "r", encoding="utf-8") as fh:
        manifest = json.load(fh)
    content = manifest["content"]
    entries = list(content.get("layouts", [])) + list(content.get("sealed_layouts", []))
    return [e["geometry_sha256"] for e in entries]


def assert_disjoint_from_prior_banks(bank: Sequence[Phase3DLayout], *,
                                     stage_a_manifest: str = _STAGE_A_MANIFEST,
                                     bridge_manifest: str = _BRIDGE_MANIFEST) -> Dict[str, Any]:
    """Assert no Phase 3-D layout reproduces a Stage A or online-bridge layout.

    Overlapping seed ranges would silently regenerate an earlier bank's layouts — including
    sealed ones — so this is checked by geometry hash rather than trusted to arithmetic.
    """
    ours = {L.geometry_sha256(s.world) for s in bank}
    prior = {"stage_a": set(_manifest_geometry_hashes(stage_a_manifest)),
             "online_bridge": set(_manifest_geometry_hashes(bridge_manifest))}
    report: Dict[str, Any] = {"n_phase_3d": len(ours), "disjoint": True, "overlap": {}}
    for name, theirs in prior.items():
        overlap = sorted(ours & theirs)
        report["overlap"][name] = overlap
        report[f"n_{name}"] = len(theirs)
        if overlap:
            report["disjoint"] = False
    if not report["disjoint"]:
        raise RuntimeError(
            f"the Phase 3-D layout bank collides with a prior bank on geometry hashes: "
            f"{report['overlap']}; a sealed layout could re-enter as discovery material")
    return report


# ---------------------------------------------------------------------------
# The hashed split manifest.
# ---------------------------------------------------------------------------

def build_split_manifest(bank: Optional[Sequence[Phase3DLayout]] = None, *,
                         sizes: Optional[Dict[str, int]] = None,
                         approved: bool = False,
                         source_commit: str = "UNRECORDED",
                         creation_timestamp: str = "UNRECORDED") -> Dict[str, Any]:
    """Assemble the hashed split manifest (``{content, manifest_sha256, provenance}``)."""
    sizes = dict(sizes or cfg.CANDIDATE_SPLIT_SIZES)
    bank = list(bank) if bank is not None else build_bank(sizes)
    disjoint = assert_disjoint_from_prior_banks(bank)

    open_entries: List[Dict[str, Any]] = []
    sealed_entries: List[Dict[str, Any]] = []
    counts = {s: 0 for s in cfg.SPLITS}
    for s in bank:
        counts[s.split] += 1
        ghash = L.geometry_sha256(s.world)
        valid = bool(C.is_valid_center(s.world, s.spawn.x, s.spawn.y, BODY_RADIUS))
        if s.is_sealed:
            sealed_entries.append({
                "layout_id": s.layout_id, "split": s.split,
                "generation_seed": s.generation_seed, "geometry_sha256": ghash,
                "registered_spawn_is_disc_valid": valid, "geometry_withheld": True,
            })
        else:
            open_entries.append({
                "layout_id": s.layout_id, "split": s.split,
                "generation_seed": s.generation_seed,
                "world": {"width": round_field(s.world.width),
                          "height": round_field(s.world.height)},
                "canonical_geometry": L.geometry_canonical(s.world),
                "geometry_sha256": ghash,
                "registered_spawn": [round_field(s.spawn.x), round_field(s.spawn.y),
                                     round_field(s.spawn.heading)],
                "registered_spawn_is_disc_valid": valid,
            })

    expected = {s: int(sizes[s]) for s in cfg.SPLITS}
    if counts != expected:
        raise SplitError(f"split counts {counts} != requested {expected}")

    content = {
        "schema": "phase3d_layout_split_manifest",
        "schema_version": cfg.SCHEMA_LAYOUT_SPLIT,
        "manifest_version": MANIFEST_VERSION,
        "generation_algorithm_version": GENERATION_ALGORITHM_VERSION,
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "protocol_status": cfg.PROTOCOL_STATUS,
        "world_dimensions": {"width": round_field(L.WORLD_W), "height": round_field(L.WORLD_H)},
        "body_radius": round_field(BODY_RADIUS),
        "n_layouts": len(bank),
        "split_design": expected,
        "layout_seed_base": cfg.LAYOUT_SEED_BASE,
        "split_seed": cfg.LAYOUT_SPLIT_SEED,
        "split_unit": "layout",
        "split_method": ("fixed-seed permutation over layout indices; no percept, latent, "
                         "residual, or model input; assigned at generation time"),
        "object_scheme_source": "seed_world.layouts._place_objects (unchanged)",
        "spawn_rule": ("seed_world.layouts._valid_disc_spawn — full-disc validity, evaluated "
                       "against the collision world, so a spawn is valid for both branches"),
        "prior_bank_disjointness": disjoint,
        "openable_splits": list(cfg.OPENABLE_SPLITS),
        "smoke_allowed_splits": list(cfg.SMOKE_ALLOWED_SPLITS),
        "confirmatory_sealing": {
            "sealed": True,
            "registered_fields": ["layout_id", "split", "generation_seed", "geometry_sha256",
                                  "registered_spawn_is_disc_valid"],
            "withheld_fields": ["canonical_geometry", "object_inventory", "registered_spawn"],
            "seeds_derived": 0,
            "note": ("the sealed layouts stay deterministically regenerable from this "
                     "specification by a later, separately authorized task; no transition, "
                     "trajectory, seed, object motion, counterfactual or layout used to "
                     "select an axis, threshold, direction, regime, reset interval or "
                     "reporting rule may later enter Phase 3-C"),
        },
        "approval": {
            "decision_key": cfg.DECISION_N_LAYOUTS,
            "status": cfg.APPROVAL_APPROVED if approved else cfg.APPROVAL_PENDING,
            "candidate": cfg.CANDIDATE_DECISIONS[cfg.DECISION_N_LAYOUTS]["candidate"],
        },
        "layouts": open_entries,
        "sealed_layouts": sealed_entries,
    }
    return {
        "content": content,
        "manifest_sha256": sha256_of(content),
        "provenance": {"source_commit": source_commit,
                       "creation_timestamp": creation_timestamp,
                       "note": "provenance excluded from manifest_sha256 (content only)."},
    }


__all__ = [
    "MANIFEST_VERSION", "GENERATION_ALGORITHM_VERSION", "BODY_RADIUS",
    "SealedLayoutError", "SplitError", "Phase3DLayout", "layout_id", "layout_index",
    "generate_world", "generate_spawn", "assign_splits", "build_bank",
    "layouts_in_split", "split_layout_ids", "open_layout",
    "assert_split_requested_is_openable", "assert_disjoint_from_prior_banks",
    "build_split_manifest",
]
