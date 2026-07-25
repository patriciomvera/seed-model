"""Policy — the v0.2 locomotion policy, inherited exactly from v0.1 (SCOPE §method).

The unbiased random walk, ported verbatim from v0.1's ``instinct.random_walk_action``: each
step draw a turn uniform in ``±MAX_TURN_DEG`` then a forward distance uniform in
``[MIN_FORWARD, MAX_FORWARD]``. The draw order (turn, then forward) is fixed — it defines the
RNG stream, so changing it would change every seeded trajectory.

Discipline inherited from ``INSTINCT.md`` (made structural here): this module imports neither
``world`` nor any perception module, and ``random_walk_action`` consumes ONLY the agent's own
RNG — no world, no percept, no pose, no morphology. The policy therefore cannot depend on
perception, which is what makes the two morphology arms a clean paired intervention: the same
seed yields the same action and body-pose sequence regardless of ``interocular_ratio``.

Note on the v0.1 surface-clearance standoff. v0.1's ``instinct.py`` also declared a 0.3
``SURFACE_CLEARANCE``, but the committed v0.1 rollouts never applied it (they moved with the
point-agent contact epsilon). In v0.2 the physical **disc body** (radius ``D/2``) provides
clearance via swept-disc collision (Stage A), so the unused scalar is deliberately not
reintroduced. This module carries the action policy only; clearance is the body's job.
"""

from __future__ import annotations

import hashlib
import json
import math
from typing import Any, Dict, Tuple

POLICY_VERSION: str = "0.2"
POLICY_SOURCE: str = "policy.random_walk (unbiased; inherited from v0.1 instinct.random_walk_action)"

# Inherited verbatim from v0.1 instinct.py (do not retune).
MAX_TURN_DEG: float = 20.0     # per-step turn drawn from +/- this (degrees)
MIN_FORWARD: float = 0.2       # per-step forward move, world units (lower bound)
MAX_FORWARD: float = 0.6       # per-step forward move, world units (upper bound)


def random_walk_action(rng: Any) -> Tuple[float, float]:
    """Return one unbiased random-walk action ``(turn_rad, forward)`` — exact v0.1 port.

    Consumes ONLY ``rng`` (the agent's own randomness): no world, no percept, no pose. Draw
    order is fixed — turn first, then forward — because it defines the seeded RNG stream.

    Parameters
    ----------
    rng:
        Any object exposing ``uniform(low, high) -> float`` (e.g. a NumPy ``Generator``).
        Passed in, never created here, so the caller owns seeding and reproducibility.
    """
    max_turn_rad = math.radians(MAX_TURN_DEG)
    turn_rad = float(rng.uniform(-max_turn_rad, max_turn_rad))
    forward = float(rng.uniform(MIN_FORWARD, MAX_FORWARD))
    return turn_rad, forward


# ---------------------------------------------------------------------------
# Policy manifest — machine-readable declaration + deterministic hash.
# ---------------------------------------------------------------------------

POLICY_MANIFEST: Dict[str, Any] = {
    "version": POLICY_VERSION,
    "policy_source": POLICY_SOURCE,
    "inherited_from": "v0.1 instinct.random_walk_action",
    "locality_gate": True,             # consumes only the agent's own RNG (Gate 2)
    "uses_global_state": False,
    "uses_perception": False,          # the policy cannot read any percept
    "draw_order": ["turn_rad", "forward"],
    "parameters": {
        "max_turn_deg": MAX_TURN_DEG,
        "min_forward": MIN_FORWARD,
        "max_forward": MAX_FORWARD,
    },
    "surface_clearance_note": (
        "v0.1's declared 0.3 SURFACE_CLEARANCE was never applied in the committed v0.1 "
        "rollouts; in v0.2 the physical disc body provides clearance via swept-disc "
        "collision, so the scalar is deliberately not reintroduced."
    ),
}


def canonical_manifest_json(manifest: Dict[str, Any] = POLICY_MANIFEST) -> str:
    """Deterministic JSON serialization of the policy manifest (sorted keys, no spaces)."""
    return json.dumps(manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def manifest_hash(manifest: Dict[str, Any] = POLICY_MANIFEST) -> str:
    """SHA-256 hex digest of the canonical policy-manifest serialization."""
    return hashlib.sha256(canonical_manifest_json(manifest).encode("utf-8")).hexdigest()


__all__ = [
    "POLICY_VERSION", "POLICY_SOURCE",
    "MAX_TURN_DEG", "MIN_FORWARD", "MAX_FORWARD",
    "random_walk_action",
    "POLICY_MANIFEST", "canonical_manifest_json", "manifest_hash",
]
