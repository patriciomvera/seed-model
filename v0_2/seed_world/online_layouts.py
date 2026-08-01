"""The registered 48-layout common bank for the online random-walk bridge (protocol §9.1).

A **new** bank, independent of the Stage A ``discovery_small_v1`` bank, with three roles:

    32 ``train``  +  8 ``validation``  +  8 ``confirmatory_test`` (sealed)  =  48

Both arms use the same layout definitions in the same roles. That is geometrically valid
because the object-placement scheme in ``experiment/seed_world/confirmatory.py`` (v0.1) and
``v0_2/seed_world/layouts.py`` (v0.2) is numerically identical — same 20x20 world, three
central objects in ``[6,14]^2``, minimum separation 4.0, square side ``[2,3]``, triangle
circumradius ``[1.2,1.8]``, wall clearance 1.0.

**No re-implementation.** Object placement and disc-valid spawn sampling are taken from
``seed_world.layouts`` itself (``_place_objects`` / ``_valid_disc_spawn``), so this module
cannot drift from the authoritative scheme. Only two things differ from the Stage A bank:

* its **own seed base** (:data:`online_config.ONLINE_LAYOUT_SEED_BASE`), so no layout here
  can coincide with a Stage A layout — in particular not with one of the four Stage A
  sealed held-out layouts; and
* its **own id namespace** ``orw_layout_000 ... orw_layout_047``.

:func:`assert_disjoint_from_stage_a` proves the first point against the committed Stage A
layout manifest by comparing geometry hashes only. It reads hashes, never payloads.

**Confirmatory sealing (protocol §9.2).** The eight ``confirmatory_test`` layouts are
registered by identifier, role, generation seed, geometry SHA-256, and spawn validity
**only**. Their object inventories and canonical geometry are never written into the
manifest, printed, rendered, encoded, or evaluated. They stay deterministically regenerable
from the committed specification by a later, separately authorized task. This is stricter
than the Stage A manifest, deliberately.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from seed_world import collision as C
from seed_world import layouts as L
from seed_world import online_config as cfg
from seed_world.geometry import World
from seed_world.pose import BodyPose
from seed_world.provenance import round_field, sha256_of

MANIFEST_VERSION: str = "1.0"
GENERATION_ALGORITHM_VERSION: str = "orw-layout-gen-1.0"

#: Shared body radius — identical across arms, so a spawn is morphology-independent.
BODY_RADIUS: float = L.BODY_RADIUS


@dataclass(frozen=True)
class OnlineLayout:
    """One generated layout of the registered bank."""

    layout_id: str
    index: int
    role: str
    world: World
    spawn: BodyPose
    generation_seed: int

    @property
    def is_sealed(self) -> bool:
        return self.role == cfg.ROLE_CONFIRMATORY


def layout_id(index: int) -> str:
    return f"{cfg.LAYOUT_ID_PREFIX}_{index:03d}"


def layout_index(lid: str) -> int:
    return int(lid.rsplit("_", 1)[1])


# ---------------------------------------------------------------------------
# Deterministic generation (scheme reused from seed_world.layouts, unchanged).
# ---------------------------------------------------------------------------

def generate_layout(index: int, *, seed_base: int = cfg.ONLINE_LAYOUT_SEED_BASE) -> World:
    """Generate the world for bank position ``index`` (seed ``seed_base + index``).

    Uses ``layouts._place_objects`` directly: the placement scheme is authoritative there
    and is not duplicated here.
    """
    rng = np.random.default_rng(seed_base + index)
    return World(width=L.WORLD_W, height=L.WORLD_H, objects=L._place_objects(rng))


def generate_spawn(world: World, index: int, *,
                   seed_base: int = cfg.ONLINE_LAYOUT_SEED_BASE) -> BodyPose:
    """A registered per-layout spawn whose FULL disc body is valid.

    Continues the same generator stream as :func:`generate_layout`, mirroring
    ``layouts.generate_layout``. Disc-valid implies point-valid, so this spawn is valid for
    both bodies (protocol §9.3).
    """
    rng = np.random.default_rng(seed_base + index)
    L._place_objects(rng)          # advance the stream exactly as layouts.generate_layout does
    return L._valid_disc_spawn(world, rng)


def assign_roles(n_total: int = cfg.N_LAYOUTS,
                 n_train: int = cfg.N_TRAIN_LAYOUTS,
                 n_validation: int = cfg.N_VALIDATION_LAYOUTS,
                 n_confirmatory: int = cfg.N_CONFIRMATORY_LAYOUTS,
                 *, split_seed: int = cfg.ONLINE_LAYOUT_SPLIT_SEED) -> Dict[str, str]:
    """Deterministic three-way role assignment by a fixed-seed permutation of indices.

    Depends only on ``split_seed`` — never on a percept, latent, or model output, exactly as
    ``layouts.assign_splits`` does for the Stage A bank.
    """
    if n_train + n_validation + n_confirmatory != n_total:
        raise ValueError("role counts must sum to n_total")
    perm = np.random.default_rng(split_seed).permutation(n_total)
    roles: Dict[str, str] = {}
    for rank, idx in enumerate(int(i) for i in perm):
        if rank < n_train:
            role = cfg.ROLE_TRAIN
        elif rank < n_train + n_validation:
            role = cfg.ROLE_VALIDATION
        else:
            role = cfg.ROLE_CONFIRMATORY
        roles[layout_id(idx)] = role
    return roles


def build_bank(n_total: int = cfg.N_LAYOUTS, *,
               seed_base: int = cfg.ONLINE_LAYOUT_SEED_BASE) -> List[OnlineLayout]:
    """Generate the whole bank and assert geometric uniqueness across it."""
    roles = assign_roles(n_total)
    bank: List[OnlineLayout] = []
    for i in range(n_total):
        world = generate_layout(i, seed_base=seed_base)
        spawn = generate_spawn(world, i, seed_base=seed_base)
        bank.append(OnlineLayout(layout_id=layout_id(i), index=i, role=roles[layout_id(i)],
                                 world=world, spawn=spawn, generation_seed=seed_base + i))
    hashes = [L.geometry_sha256(s.world) for s in bank]
    if len(set(hashes)) != n_total:
        raise RuntimeError("layout_uniqueness_conflict: duplicate geometry hashes in the bank")
    return bank


def layouts_by_role(bank: List[OnlineLayout], role: str) -> List[OnlineLayout]:
    return [s for s in bank if s.role == role]


def role_layout_ids(bank: List[OnlineLayout], role: str) -> List[str]:
    return [s.layout_id for s in layouts_by_role(bank, role)]


def open_layout(bank: List[OnlineLayout], lid: str) -> OnlineLayout:
    """Fetch a layout by id, refusing to hand out a sealed confirmatory layout.

    This is the firewall in executable form: nothing downstream can obtain a confirmatory
    world through the ordinary accessor, so it cannot be rolled out, rendered, or encoded.
    """
    for s in bank:
        if s.layout_id == lid:
            if s.is_sealed:
                raise PermissionError(
                    f"{lid} is a sealed confirmatory_test layout; opening it is forbidden "
                    "under the registered protocol (§2.3, §9.2)")
            return s
    raise KeyError(f"unknown layout id {lid!r}")


# ---------------------------------------------------------------------------
# Stage A disjointness (protocol §9.1).
# ---------------------------------------------------------------------------

_STAGE_A_MANIFEST = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "datasets", "discovery_small_v1", "layout_manifest.json")


def stage_a_geometry_hashes(path: str = _STAGE_A_MANIFEST) -> List[str]:
    """Geometry hashes of every Stage A layout, read from the committed manifest.

    Reads **hashes and ids only**. No Stage A payload, latent, or encoded content is opened,
    which keeps the Stage A held-out firewall intact (Stage B contract §3.3).
    """
    with open(path, "r", encoding="utf-8") as fh:
        manifest = json.load(fh)
    return [entry["geometry_sha256"] for entry in manifest["content"]["layouts"]]


def assert_disjoint_from_stage_a(bank: List[OnlineLayout],
                                 path: str = _STAGE_A_MANIFEST) -> Dict[str, Any]:
    """Assert no layout of this bank reproduces a Stage A layout's geometry."""
    ours = {L.geometry_sha256(s.world) for s in bank}
    theirs = set(stage_a_geometry_hashes(path))
    overlap = sorted(ours & theirs)
    if overlap:
        raise RuntimeError(
            "online layout bank collides with the Stage A bank on geometry hashes "
            f"{overlap}; a Stage A sealed layout could re-enter as training material")
    return {"n_online": len(ours), "n_stage_a": len(theirs), "overlap": [], "disjoint": True}


# ---------------------------------------------------------------------------
# The registered layout-role manifest.
# ---------------------------------------------------------------------------

def build_role_manifest(bank: Optional[List[OnlineLayout]] = None, *,
                        source_commit: str = "UNRECORDED",
                        creation_timestamp: str = "UNRECORDED") -> Dict[str, Any]:
    """Assemble the hashed layout-role manifest (``{content, manifest_sha256, provenance}``).

    Train and validation layouts are registered in full (geometry, spawn, hash). Confirmatory
    layouts are registered by **id, role, generation seed, geometry hash, and spawn validity
    only** — no geometry is written (protocol §9.2).
    """
    bank = bank if bank is not None else build_bank()
    disjoint = assert_disjoint_from_stage_a(bank)

    open_entries: List[Dict[str, Any]] = []
    sealed_entries: List[Dict[str, Any]] = []
    counts = {r: 0 for r in cfg.ROLES}
    for s in bank:
        counts[s.role] += 1
        ghash = L.geometry_sha256(s.world)
        valid = bool(C.is_valid_center(s.world, s.spawn.x, s.spawn.y, BODY_RADIUS))
        if s.is_sealed:
            sealed_entries.append({
                "layout_id": s.layout_id,
                "role": s.role,
                "generation_seed": s.generation_seed,
                "geometry_sha256": ghash,
                "registered_spawn_is_disc_valid": valid,
                "geometry_withheld": True,
            })
        else:
            open_entries.append({
                "layout_id": s.layout_id,
                "role": s.role,
                "generation_seed": s.generation_seed,
                "world": {"width": round_field(s.world.width),
                          "height": round_field(s.world.height)},
                "canonical_geometry": L.geometry_canonical(s.world),
                "geometry_sha256": ghash,
                "registered_spawn": [round_field(s.spawn.x), round_field(s.spawn.y),
                                     round_field(s.spawn.heading)],
                "registered_spawn_is_disc_valid": valid,
            })

    expected = {cfg.ROLE_TRAIN: cfg.N_TRAIN_LAYOUTS,
                cfg.ROLE_VALIDATION: cfg.N_VALIDATION_LAYOUTS,
                cfg.ROLE_CONFIRMATORY: cfg.N_CONFIRMATORY_LAYOUTS}
    if counts != expected:
        raise RuntimeError(f"role counts {counts} != registered {expected}")

    content = {
        "schema": "online_layout_role_manifest",
        "schema_version": "online-layout-role-1.0",
        "manifest_version": MANIFEST_VERSION,
        "generation_algorithm_version": GENERATION_ALGORITHM_VERSION,
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "world_dimensions": {"width": round_field(L.WORLD_W), "height": round_field(L.WORLD_H)},
        "body_radius": round_field(BODY_RADIUS),
        "n_layouts": len(bank),
        "role_design": expected,
        "layout_seed_base": cfg.ONLINE_LAYOUT_SEED_BASE,
        "split_seed": cfg.ONLINE_LAYOUT_SPLIT_SEED,
        "split_unit": "layout",
        "split_method": ("fixed-seed permutation over layout indices; no percept, latent, or "
                         "model input; assigned at generation time"),
        "object_scheme_source": ("seed_world.layouts._place_objects (identical scheme to v0.1 "
                                 "confirmatory._place_objects)"),
        "spawn_rule": ("seed_world.layouts._valid_disc_spawn — full-disc validity, which "
                       "implies point validity, so a spawn is valid for both bodies"),
        "stage_a_disjointness": disjoint,
        "confirmatory_sealing": {
            "sealed": True,
            "registered_fields": ["layout_id", "role", "generation_seed", "geometry_sha256",
                                  "registered_spawn_is_disc_valid"],
            "withheld_fields": ["canonical_geometry", "object_inventory", "registered_spawn"],
            "note": ("stricter than the Stage A manifest by design; the layouts stay "
                     "deterministically regenerable from this specification by a later, "
                     "separately authorized task (protocol §9.2)"),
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
    "OnlineLayout", "layout_id", "layout_index",
    "generate_layout", "generate_spawn", "assign_roles", "build_bank",
    "layouts_by_role", "role_layout_ids", "open_layout",
    "stage_a_geometry_hashes", "assert_disjoint_from_stage_a", "build_role_manifest",
]
