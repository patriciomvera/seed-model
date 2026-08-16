"""The Phase 3-F role bank — the §7.0 firewall, made structural rather than procedural.

Phase 3-D produced a four-way layout split (calibration / discovery / validation /
confirmatory). Phase 3-F needs one more cut, because the contract's §21.2 correction forbids
the same layouts from both gating consolidation and being reported as unseen:

======================== ====================================================================
role                     what it may do
======================== ====================================================================
``discovery_training``   move weights; carry the exposure guard's registered criterion
``discovery_consolidation`` decide whether a candidate change is retained — nothing else
``validation_evaluation``   be measured, once, after every parameter is fixed
``confirmatory``         nothing: sealed, named only so it can be refused
======================== ====================================================================

The two discovery roles **partition** the Phase 3-D discovery split by a fixed-seed
permutation that depends on nothing an agent ever observes — the ``assign_splits`` idiom, one
level down. Calibration layouts are not used by Phase 3-F at all: this phase was authorized
for discovery and validation, and a narrower door is the safe one.

The firewall is enforced by :func:`assert_role_permits`, which every learning, consolidating
and evaluating call site routes through. A module that wants to move a weight has to name the
role it is moving it for, and a role that may not move weights raises.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

from seed_world import phase3d_config as p3d
from seed_world import phase3d_layouts as PL
from seed_world import phase3f_config as cfg
from seed_world.provenance import sha256_of


class RoleError(PermissionError):
    """A role was asked for something the §7.0 firewall does not permit."""


@dataclass(frozen=True)
class Phase3FLayout:
    """One layout of the bank, tagged with its Phase 3-F role."""

    layout: PL.Phase3DLayout
    role: str

    @property
    def layout_id(self) -> str:
        return self.layout.layout_id

    @property
    def world(self):
        return self.layout.world

    @property
    def spawn(self):
        return self.layout.spawn

    @property
    def is_sealed(self) -> bool:
        return self.role == cfg.ROLE_SEALED


# ---------------------------------------------------------------------------
# Role assignment.
# ---------------------------------------------------------------------------

def assign_discovery_roles(discovery_ids: Sequence[str], *,
                           split_seed: int = cfg.ROLE_SPLIT_SEED) -> Dict[str, str]:
    """Halve the Phase 3-D discovery split into training and consolidation roles.

    A fixed-seed permutation of the sorted layout ids, then a fixed cut. It depends on the
    seed and the id list only — never on a percept, latent, residual, contact count, or model
    output, exactly as ``phase3d_layouts.assign_splits`` does one level up.
    """
    ids = sorted(discovery_ids)
    n = len(ids)
    if n != cfg.N_TRAINING_LAYOUTS + cfg.N_CONSOLIDATION_LAYOUTS:
        raise RoleError(
            f"expected {cfg.N_TRAINING_LAYOUTS + cfg.N_CONSOLIDATION_LAYOUTS} discovery "
            f"layouts to partition, got {n}")
    perm = np.random.default_rng(split_seed).permutation(n)
    out: Dict[str, str] = {}
    for rank, idx in enumerate(int(i) for i in perm):
        out[ids[idx]] = (cfg.ROLE_TRAINING if rank < cfg.N_TRAINING_LAYOUTS
                         else cfg.ROLE_CONSOLIDATION)
    return out


def build_bank(bank: Optional[Sequence[PL.Phase3DLayout]] = None) -> List[Phase3FLayout]:
    """The Phase 3-F role bank, built on the unchanged Phase 3-D layout bank."""
    base = list(bank if bank is not None else PL.build_bank())
    discovery_ids = [b.layout_id for b in base if b.split == p3d.SPLIT_DISCOVERY]
    roles = assign_discovery_roles(discovery_ids)
    out: List[Phase3FLayout] = []
    for entry in base:
        if entry.split == p3d.SPLIT_DISCOVERY:
            role = roles[entry.layout_id]
        elif entry.split == p3d.SPLIT_VALIDATION:
            role = cfg.ROLE_EVALUATION
        elif entry.split == p3d.SPLIT_CONFIRMATORY:
            role = cfg.ROLE_SEALED
        else:                       # calibration: not used by Phase 3-F at all
            continue
        out.append(Phase3FLayout(layout=entry, role=role))
    return out


def layouts_in_role(bank: Sequence[Phase3FLayout], role: str) -> List[Phase3FLayout]:
    """Every layout of one role, in id order. Refuses the sealed role by name."""
    if role not in cfg.ROLES:
        raise RoleError(f"unknown role {role!r}; expected one of {cfg.ROLES}")
    if role in cfg.SEALED_ROLES:
        raise RoleError(
            f"the {role!r} role is sealed; Phase 3-F never opens it. It exists in this "
            "module only so it can be refused by name.")
    return sorted((b for b in bank if b.role == role), key=lambda b: b.layout_id)


def role_layout_ids(bank: Sequence[Phase3FLayout], role: str) -> List[str]:
    return [b.layout_id for b in layouts_in_role(bank, role)]


# ---------------------------------------------------------------------------
# The firewall.
# ---------------------------------------------------------------------------

def assert_role_permits(role: str, action: str) -> str:
    """Assert that ``role`` may perform ``action``; raise :class:`RoleError` otherwise.

    ``action`` is one of ``"plastic_update"``, ``"consolidation_decision"``, ``"measure"``.
    This is the single choke point for the §7.0 firewall: a caller that wants to move a
    weight must name the role it is moving it for.
    """
    if role not in cfg.ROLES:
        raise RoleError(f"unknown role {role!r}; expected one of {cfg.ROLES}")
    if role in cfg.SEALED_ROLES:
        raise RoleError(f"the {role!r} role is sealed and permits nothing")
    if action == "plastic_update":
        if role not in cfg.PLASTIC_ROLES:
            raise RoleError(
                f"{role!r} may not move a weight; plastic updates read {cfg.PLASTIC_ROLES} "
                "only (contract §7.0). Training on a consolidation or evaluation layout "
                "would make the later 'unseen' claim false.")
    elif action == "consolidation_decision":
        if role not in cfg.CONSOLIDATION_ROLES:
            raise RoleError(
                f"{role!r} may not decide whether a candidate change is retained; accept/"
                f"reject reads {cfg.CONSOLIDATION_ROLES} only (contract §7.0). Deciding on "
                "an evaluation layout would make it a selection set, not an evaluation set.")
    elif action == "measure":
        pass                        # every openable role may be measured
    else:
        raise RoleError(f"unknown action {action!r}")
    return role


def assert_disjoint(bank: Sequence[Phase3FLayout]) -> Dict[str, Any]:
    """Assert every openable role's layout set is disjoint from every other's."""
    sets = {r: set(role_layout_ids(bank, r)) for r in cfg.OPENABLE_ROLES}
    for a in cfg.OPENABLE_ROLES:
        for b in cfg.OPENABLE_ROLES:
            if a >= b:
                continue
            overlap = sets[a] & sets[b]
            if overlap:
                raise RoleError(
                    f"roles {a!r} and {b!r} share layouts {sorted(overlap)}; the §7.0 "
                    "firewall requires a strict partition")
    sealed = {b.layout_id for b in bank if b.role == cfg.ROLE_SEALED}
    for r in cfg.OPENABLE_ROLES:
        if sets[r] & sealed:
            raise RoleError(f"role {r!r} overlaps the sealed confirmatory reserve")
    return {"disjoint": True,
            "sizes": {r: len(sets[r]) for r in cfg.OPENABLE_ROLES},
            "sealed_reserved": len(sealed)}


# ---------------------------------------------------------------------------
# The hashed manifest.
# ---------------------------------------------------------------------------

def build_role_manifest(bank: Optional[Sequence[Phase3FLayout]] = None) -> Dict[str, Any]:
    """The hashed record of which layout carries which role, and what each role may do."""
    bank = list(bank if bank is not None else build_bank())
    disjoint = assert_disjoint(bank)
    content = {
        "schema": "phase3f_role_manifest",
        "schema_version": cfg.SCHEMA_ROLES,
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "source_bank": {"experiment_id": p3d.EXPERIMENT_ID,
                        "layout_seed_base": p3d.LAYOUT_SEED_BASE,
                        "split_seed": p3d.LAYOUT_SPLIT_SEED,
                        "split_sizes": dict(p3d.CANDIDATE_SPLIT_SIZES)},
        "role_split_seed": cfg.ROLE_SPLIT_SEED,
        "assignment_depends_on": ["the fixed role split seed", "the sorted layout ids"],
        "assignment_never_depends_on": ["percepts", "latents", "residuals", "contact counts",
                                        "any model output", "any Phase 3-F result"],
        "roles": {r: role_layout_ids(bank, r) for r in cfg.OPENABLE_ROLES},
        "sealed_layout_count": disjoint["sealed_reserved"],
        "sealed_layout_ids_recorded": False,
        "calibration_opened": False,
        "permissions": {
            "plastic_update": list(cfg.PLASTIC_ROLES),
            "consolidation_decision": list(cfg.CONSOLIDATION_ROLES),
            "read_only": list(cfg.READ_ONLY_ROLES),
        },
        "firewall": ("no validation observation, metric or result may alter weights, "
                     "learning rates, architecture, preprocessing, the exploration "
                     "schedule, the consolidation cadence or the acceptance threshold"),
        "disjoint": disjoint,
    }
    return {"content": content, "manifest_sha256": sha256_of(content)}


__all__ = [
    "RoleError", "Phase3FLayout", "assign_discovery_roles", "build_bank", "layouts_in_role",
    "role_layout_ids", "assert_role_permits", "assert_disjoint", "build_role_manifest",
]
