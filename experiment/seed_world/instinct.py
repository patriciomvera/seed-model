"""Instinct layer — the authoritative source of truth for preinstalled behavior.

This module is the executable form of the design law in ``INSTINCT.md``. Every
constant and rule here is something the agent is *born with* — hard-coded, not
learned — and each one has passed **both gates** of the inclusion test in
``INSTINCT.md`` (2026-07-06 entry):

  * **Gate 1 (honesty).** Is this something that could have been *learned* but we
    *pre-installed*? If so it is suspect and must be defended, because
    pre-installing something learnable smuggles in the very structure the program
    claims emerges (see ``PREREGISTRATION.md`` H1). Instinct must stay explicit
    and minimal.
  * **Gate 2 (locality).** A rule may depend only on the agent's own state and its
    first-person perceptual neighborhood — never on global world state, a
    god's-eye view, object identities, or any derived variable computed from
    information the agent could not itself sense (see the 2026-07-07 derived-
    variable strengthening in ``INSTINCT.md``).

**Why this file is code, not prose.** ``INSTINCT.md`` is enforceable by reading;
this module makes the same discipline *machine-checkable*. The ``INSTINCT_MANIFEST``
is a declaration of exactly what was preinstalled and the local-only information
each rule consumes, and :func:`manifest_hash` lets any run be forensically tied to
the exact instinct it used. If a rule is ever added that reaches for global state,
:func:`_validate` (run at import) fails loudly and the manifest hash changes.

**Deliberately dependency-light.** This module imports neither ``world`` nor
``perception``: an instinct decision is a function of the agent's own internal
state alone, so the policy path *cannot* touch world geometry, god-view
coordinates, or object identities. That absence is a structural guarantee of
Gate 2, and it is what the no-leakage test asserts (Gate A).

**Discipline.** Name the *function*, never the phenomenology. "Instinct" here is a
pre-installed rule, not a drive, an urge, or a want (``INSTINCT.md``).

Scope note (v0.1). The only preinstalled behaviors are (1) an **unbiased random
walk** — the null locomotion policy, "the mechanism, not the reason" per
``PROTOCOL.md`` — and (2) a **surface-clearance standoff**. Motivation
(curiosity / prediction-error seeking) is a **v0.3+** direction and is NOT here;
adding it would be a new, declared rule.
"""

from __future__ import annotations

import hashlib
import json
import math
from typing import Any, Dict, Tuple

# ---------------------------------------------------------------------------
# Version. Bumped whenever the preinstalled behavior changes. It is part of the
# hashed manifest, so a version bump alone changes the manifest hash.
# ---------------------------------------------------------------------------

INSTINCT_VERSION: str = "0.1"

# A stable, human-readable name for the composed v0.1 policy, recorded in every
# replay header (``policy_source``) so the data says which instinct drove it.
POLICY_SOURCE: str = "instinct.random_walk_with_surface_clearance"


# ---------------------------------------------------------------------------
# Preinstalled constants — behavior only. Each documents WHAT it governs, WHY it
# is instinct rather than learnable, and (where applicable) its future EMERGENCE
# condition: the milestone at which a learned model could plausibly grow the same
# behavior, at which point hard-coding it would no longer be defensible.
# ---------------------------------------------------------------------------

# --- Rule 1: unbiased random-walk locomotion (the v0.1 null policy) ---------
#
# Governs: the magnitude of the per-step turn and forward move of the random
# walk. Each step the agent turns by a uniform angle in +/- MAX_TURN_DEG and
# advances a uniform distance in [MIN_FORWARD, MAX_FORWARD].
#
# Why instinct, not learnable: the random walk is deliberately NOT motivation
# (PROTOCOL.md) — it is a fixed, preinstalled locomotion capability chosen for
# even coverage of the world, the unbiased baseline against which any future
# motivated policy is measured. It is minimal (turn + step) and consumes no
# perception, so it forfeits no emergent capacity: it is a mechanism, not a
# learned preference about where to go.
#
# Future emergence condition (v0.3+): when the predictor exists, a curiosity /
# prediction-error-seeking objective could REPLACE this unbiased draw with a
# learned action bias (PROTOCOL.md, agent-motivation entry). At that point the
# *bias* becomes learned; these magnitudes remain a preinstalled locomotion
# range unless themselves made adaptive — which would be a new declared rule.
MAX_TURN_DEG: float = 20.0     # per-step turn drawn from +/- this (degrees)
MIN_FORWARD: float = 0.2       # per-step forward move, world units (lower bound)
MAX_FORWARD: float = 0.6       # per-step forward move, world units (upper bound)

# --- Rule 2: surface-clearance standoff -------------------------------------
#
# Governs: how far off ANY surface (walls + objects) the point agent is kept
# during locomotion — a DIRECTIONAL standoff layered on the eps-only collision
# core in world.py. It is NOT a body radius (the point-agent assumption is
# unchanged); a grazing approach can still end nearer than this.
#
# Origin & why instinct: this began as the demo's visual standoff (keep the
# god-view off grazing edges). It is formalized here as a preinstalled avoidance
# bias — an innate "keep a margin from surfaces" predisposition. Per Gate 1 it is
# something that COULD be learned, so it is admitted only as an explicit, minimal,
# declared instinct, never silently. Per Gate 2 it is local: it is a scalar the
# agent applies to its own locomotion; the surface contact itself is resolved by
# world physics (the collision core), not by any god-view input.
#
# Future emergence condition (v0.3+): a learned forward model could develop
# obstacle standoff endogenously from collision-surprise / prediction error
# (near-surface states are the hardest stratum — PREREGISTRATION.md H1). Once the
# predictor can express that, a hard-coded clearance stops being defensible and
# the standoff should move to the learned model.
SURFACE_CLEARANCE: float = 0.3  # directional standoff off all surfaces, world units


# ---------------------------------------------------------------------------
# The preinstalled policy — expressed as a function of LOCAL STATE ONLY.
#
# Gate 2 made structural: this function's ONLY input is the agent's own internal
# randomness source. It receives no world, no percept, no pose — it *cannot* read
# global state, so it is local by construction, and the no-leakage test asserts
# exactly that. The returned action is applied by the caller through the world's
# collision core (world physics), which is where — legitimately — true geometry
# enters. The instinct DECISION and the world's ENFORCEMENT stay separate.
# ---------------------------------------------------------------------------

def random_walk_action(rng: Any) -> Tuple[float, float]:
    """Return one unbiased random-walk action ``(turn_rad, forward)``.

    Consumes **only** ``rng`` — the agent's own internal randomness (its allowed
    internal state). It reads no world geometry, no percept, no god-view: an
    embodied agent could take this action with its eyes closed, which is exactly
    why the walk is the *unbiased* null policy (PROTOCOL.md).

    Parameters
    ----------
    rng:
        Any object exposing ``uniform(low, high) -> float`` (e.g. a NumPy
        ``Generator``). Passed in, never created here, so the caller owns
        seeding and reproducibility.

    Returns
    -------
    (turn_rad, forward):
        ``turn_rad`` — signed turn in radians, uniform in ``+/- MAX_TURN_DEG``.
        ``forward`` — forward distance, uniform in ``[MIN_FORWARD, MAX_FORWARD]``.

    Draw order (turn, then forward) is fixed: it defines the RNG stream, so
    changing it would change every seeded trajectory.
    """
    max_turn_rad = math.radians(MAX_TURN_DEG)
    turn_rad = float(rng.uniform(-max_turn_rad, max_turn_rad))
    forward = float(rng.uniform(MIN_FORWARD, MAX_FORWARD))
    return turn_rad, forward


# ---------------------------------------------------------------------------
# INSTINCT_MANIFEST — the machine-readable declaration of what was preinstalled.
#
# This is the honest ledger for the instinct side: every preinstalled behavior,
# the local-only information it consumes, and the information it is FORBIDDEN to
# consume (Gate 2). ``uses_global_state`` MUST be False in v0.1; ``_validate``
# enforces it, and the manifest hash pins the whole declaration into every run.
# ---------------------------------------------------------------------------

# Information no instinct rule may consume (Gate 2, incl. the 2026-07-07 derived-
# variable strengthening). Listed once, referenced by every rule, so the ban is
# stated in the data, not just the prose.
_FORBIDDEN_GLOBAL_INFORMATION = (
    "true_world_layout",
    "global_coordinates",
    "distance_to_global_center",
    "god_view",
    "object_identities",
    "object_bounding_boxes",
    "global_normalization",       # density, map size, scene-wide scale
    "other_agent_hidden_state",
    "global_counts_or_aggregates",
)

INSTINCT_MANIFEST: Dict[str, Any] = {
    "version": INSTINCT_VERSION,
    "policy_source": POLICY_SOURCE,
    "locality_gate": True,        # Gate 2 satisfied by construction
    "uses_global_state": False,   # MUST be False in v0.1 (enforced by _validate)
    "forbidden_information": list(_FORBIDDEN_GLOBAL_INFORMATION),
    "rules": [
        {
            "name": "random_walk_locomotion",
            "summary": (
                "Unbiased random walk: each step turn a small random angle, then "
                "move forward a small random distance. The v0.1 null locomotion "
                "policy — a mechanism for even world coverage, not a motivation."
            ),
            "local_information": [
                "own_internal_rng_state",   # the agent's own randomness
                "own_heading",              # applied to its own pose by the caller
            ],
            "excluded_information": list(_FORBIDDEN_GLOBAL_INFORMATION),
            "action_bias": "none (uniform random turn and forward step)",
            "parameters": {
                "max_turn_deg": MAX_TURN_DEG,
                "min_forward": MIN_FORWARD,
                "max_forward": MAX_FORWARD,
            },
        },
        {
            "name": "surface_clearance_standoff",
            "summary": (
                "Keep a directional standoff off any surface during locomotion — "
                "a preinstalled avoidance margin layered on the eps-only collision "
                "core. Not a body radius; the point-agent assumption is unchanged."
            ),
            "local_information": [
                "own_pose",             # where the agent is
                "own_intended_motion",  # the step it is about to take
            ],
            # The surface contact is resolved by world physics (the collision
            # core in world.py), which is the environment enforcing
            # impenetrability with true geometry — NOT an instinct input. The
            # instinct contribution is only the standoff scalar below.
            "excluded_information": list(_FORBIDDEN_GLOBAL_INFORMATION),
            "action_bias": "avoid grazing sensed surfaces (stop a standoff short)",
            "parameters": {
                "surface_clearance": SURFACE_CLEARANCE,
            },
        },
    ],
}


# ---------------------------------------------------------------------------
# Deterministic manifest hash — forensic provenance.
#
# Canonical serialization (sorted keys, fixed separators) -> SHA-256. Same
# manifest always yields the same hash; any change to a rule (a parameter, a
# name, a declared information source, the version) changes it. Recorded in every
# replay header so a run can be tied to the exact instinct that produced it.
# ---------------------------------------------------------------------------

def canonical_manifest_json(manifest: Dict[str, Any] = INSTINCT_MANIFEST) -> str:
    """Deterministic JSON serialization of a manifest (sorted keys, no spaces)."""
    return json.dumps(manifest, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True)


def manifest_hash(manifest: Dict[str, Any] = INSTINCT_MANIFEST) -> str:
    """SHA-256 hex digest of the canonical manifest serialization."""
    return hashlib.sha256(canonical_manifest_json(manifest).encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# Self-validation — an impossible instinct value fails loudly at import.
# ---------------------------------------------------------------------------

def _validate() -> None:
    """Assert ranges/types so a malformed instinct never loads silently."""
    # --- constant ranges + types --------------------------------------------
    assert isinstance(MAX_TURN_DEG, float) and 0.0 < MAX_TURN_DEG <= 180.0, \
        f"MAX_TURN_DEG must be a float in (0, 180], got {MAX_TURN_DEG!r}"
    assert isinstance(MIN_FORWARD, float) and MIN_FORWARD > 0.0, \
        f"MIN_FORWARD must be a positive float, got {MIN_FORWARD!r}"
    assert isinstance(MAX_FORWARD, float) and MAX_FORWARD >= MIN_FORWARD, \
        f"MAX_FORWARD must be a float >= MIN_FORWARD, got {MAX_FORWARD!r}"
    assert isinstance(SURFACE_CLEARANCE, float) and 0.0 <= SURFACE_CLEARANCE < 1.0e3, \
        f"SURFACE_CLEARANCE must be a float in [0, 1e3), got {SURFACE_CLEARANCE!r}"

    # --- manifest invariants -------------------------------------------------
    assert INSTINCT_MANIFEST["version"] == INSTINCT_VERSION
    assert INSTINCT_MANIFEST["policy_source"] == POLICY_SOURCE
    # Gate 2: v0.1 is single-agent and local by construction. These two flags are
    # the machine-readable promise; flipping either without cause is a red flag.
    assert INSTINCT_MANIFEST["locality_gate"] is True, "locality gate must hold"
    assert INSTINCT_MANIFEST["uses_global_state"] is False, \
        "no instinct rule may use global state in v0.1"

    rules = INSTINCT_MANIFEST["rules"]
    assert isinstance(rules, list) and rules, "manifest must declare >= 1 rule"
    for rule in rules:
        for key in ("name", "summary", "local_information",
                    "excluded_information", "action_bias"):
            assert key in rule, f"rule {rule.get('name')!r} missing {key!r}"
        assert rule["local_information"], \
            f"rule {rule['name']!r} declares no local information source"
        # Every rule must explicitly exclude every forbidden global source.
        for forbidden in _FORBIDDEN_GLOBAL_INFORMATION:
            assert forbidden in rule["excluded_information"], \
                (f"rule {rule['name']!r} does not exclude forbidden source "
                 f"{forbidden!r}")
        # A rule can consume no forbidden source as LOCAL information.
        for local in rule["local_information"]:
            assert local not in _FORBIDDEN_GLOBAL_INFORMATION, \
                (f"rule {rule['name']!r} lists forbidden source {local!r} as "
                 f"local information — Gate 2 violation")


_validate()


__all__ = [
    "INSTINCT_VERSION",
    "POLICY_SOURCE",
    "MAX_TURN_DEG", "MIN_FORWARD", "MAX_FORWARD", "SURFACE_CLEARANCE",
    "random_walk_action",
    "INSTINCT_MANIFEST",
    "canonical_manifest_json", "manifest_hash",
]
