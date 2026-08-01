"""Stable, namespaced seed derivation for the online random-walk bridge (protocol §9.4).

Python's built-in ``hash()`` is randomized per process (PYTHONHASHSEED) and is therefore
**prohibited** by the protocol for any seed. Every seed in this experiment comes from one
explicit rule:

    seed(role, replicate, layout_id, stream_id, extra)
        = int( SHA256("swm-orw-1.0|" + role + "|" + replicate + "|"
                      + layout_id + "|" + stream_id + "|" + extra)[:16], 16 )

read as an unsigned 64-bit integer. Absent components serialise as the empty string, so the
key is total and unambiguous. The rule is stable across processes, machines, and Python
versions, and the fully resolved mapping is committed with the experiment manifest.

Which role depends on what (protocol §9.4) — this table is the whole design:

======================  ===============================  =========================
role                    depends on                       independent of
======================  ===============================  =========================
``layout_bank``         protocol version only            replicate, arm
``initial_pose``        replicate, layout, stream        **arm**
``training_policy``     replicate, layout, stream        **arm**
``validation_policy``   layout, stream                   **replicate**, **arm**
``model_init``          replicate                        layout, stream
``action_shuffle``      arm, replicate, layout           stream
======================  ===============================  =========================

Two consequences the protocol depends on, both covered by tests:

* nothing that generates *movement* depends on the arm, so the two bodies receive
  bit-identical attempted-command streams and bit-identical starting poses (§12.1);
* ``training_policy`` depends on the replicate, so each of the five replicates receives a
  genuinely different deterministic experience rather than a re-run of the same streams
  (§9.5, §18-L); ``validation_policy`` deliberately does not, so the validation bank is
  identical across replicates (§10.1).
"""

from __future__ import annotations

import hashlib
from typing import Any, Dict, Optional

import numpy as np

from seed_world import online_config as cfg

# Roles (protocol §9.4). Declared as constants so a typo is an ImportError, not a new seed.
ROLE_LAYOUT_BANK: str = "layout_bank"
ROLE_INITIAL_POSE: str = "initial_pose"
ROLE_TRAINING_POLICY: str = "training_policy"
ROLE_VALIDATION_POLICY: str = "validation_policy"
ROLE_MODEL_INIT: str = "model_init"
ROLE_ACTION_SHUFFLE: str = "action_shuffle"

SEED_ROLES = (ROLE_LAYOUT_BANK, ROLE_INITIAL_POSE, ROLE_TRAINING_POLICY,
              ROLE_VALIDATION_POLICY, ROLE_MODEL_INIT, ROLE_ACTION_SHUFFLE)

#: Roles that must never depend on the arm, so movement is bit-identical across bodies.
ARM_INDEPENDENT_ROLES = (ROLE_LAYOUT_BANK, ROLE_INITIAL_POSE, ROLE_TRAINING_POLICY,
                         ROLE_VALIDATION_POLICY, ROLE_MODEL_INIT)

_UINT64_HEX = 16


def _part(value: Any) -> str:
    """Serialise one key component: ``None`` -> empty string, everything else -> ``str``."""
    return "" if value is None else str(value)


def seed_key(role: str, *, replicate: Optional[int] = None,
             layout_id: Optional[str] = None, stream_id: Optional[int] = None,
             extra: Optional[str] = None) -> str:
    """The exact string hashed by :func:`derive_seed` (recorded in the seed mapping)."""
    if role not in SEED_ROLES:
        raise ValueError(f"unknown seed role {role!r}; expected one of {SEED_ROLES}")
    return "|".join([cfg.PROTOCOL_VERSION, role, _part(replicate), _part(layout_id),
                     _part(stream_id), _part(extra)])


def derive_seed(role: str, *, replicate: Optional[int] = None,
                layout_id: Optional[str] = None, stream_id: Optional[int] = None,
                extra: Optional[str] = None) -> int:
    """Stable unsigned 64-bit seed for one (role, replicate, layout, stream, extra) key.

    Never uses ``hash()``. The same key always yields the same integer, in any process on
    any machine.
    """
    key = seed_key(role, replicate=replicate, layout_id=layout_id,
                   stream_id=stream_id, extra=extra)
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
    return int(digest[:_UINT64_HEX], 16)


def rng(role: str, **kw) -> np.random.Generator:
    """A ``numpy`` generator seeded by :func:`derive_seed` for this key."""
    return np.random.default_rng(derive_seed(role, **kw))


# ---------------------------------------------------------------------------
# The resolved mapping (committed with the experiment manifest, protocol §9.4).
# ---------------------------------------------------------------------------

def derivation_rule() -> Dict[str, Any]:
    """Machine-readable statement of the derivation rule and the role dependency table."""
    return {
        "algorithm": (
            "int(SHA256(protocol_version|role|replicate|layout_id|stream_id|extra)"
            "[:16], 16)  -> unsigned 64-bit, passed to numpy.random.default_rng"
        ),
        "protocol_version": cfg.PROTOCOL_VERSION,
        "absent_component_encoding": "empty string",
        "python_hash_prohibited": True,
        "roles": {
            ROLE_LAYOUT_BANK: {"depends_on": ["protocol_version"],
                               "independent_of": ["replicate", "arm"]},
            ROLE_INITIAL_POSE: {"depends_on": ["replicate", "layout_id", "stream_id"],
                                "independent_of": ["arm"]},
            ROLE_TRAINING_POLICY: {"depends_on": ["replicate", "layout_id", "stream_id"],
                                   "independent_of": ["arm"]},
            ROLE_VALIDATION_POLICY: {"depends_on": ["layout_id", "stream_id"],
                                     "independent_of": ["replicate", "arm"]},
            ROLE_MODEL_INIT: {"depends_on": ["replicate"],
                              "independent_of": ["layout_id", "stream_id"]},
            ROLE_ACTION_SHUFFLE: {"depends_on": ["arm", "replicate", "layout_id"],
                                  "independent_of": ["stream_id"]},
        },
        "consequences": [
            "movement-generating roles are arm-independent, so both bodies receive "
            "bit-identical attempted commands and starting poses (protocol §12.1)",
            "training_policy depends on the replicate, so each replicate has a different "
            "deterministic experience (protocol §9.5, §18-L)",
            "validation_policy does not depend on the replicate, so the validation bank is "
            "identical across replicates (protocol §10.1)",
        ],
    }


def resolve_mapping(train_layout_ids, validation_layout_ids, *,
                    replicates=cfg.REPLICATES,
                    streams_per_train_layout: int = cfg.FORMAL_STREAMS_PER_TRAIN_LAYOUT,
                    streams_per_validation_layout: int = cfg.VAL_STREAMS_PER_LAYOUT
                    ) -> Dict[str, Any]:
    """Fully resolve every seed this experiment will use, for the committed record.

    Emits the key **and** the integer for each, so a later run can be audited without
    re-deriving anything. Confirmatory layouts never appear: no seed is derived for them.
    """
    model_init = {str(r): {"key": seed_key(ROLE_MODEL_INIT, replicate=r),
                           "seed": derive_seed(ROLE_MODEL_INIT, replicate=r)}
                  for r in replicates}

    training: Dict[str, Any] = {}
    initial_pose: Dict[str, Any] = {}
    for r in replicates:
        for lid in train_layout_ids:
            for k in range(streams_per_train_layout):
                tag = f"{r}/{lid}/{k}"
                training[tag] = derive_seed(ROLE_TRAINING_POLICY, replicate=r,
                                            layout_id=lid, stream_id=k)
                initial_pose[tag] = derive_seed(ROLE_INITIAL_POSE, replicate=r,
                                                layout_id=lid, stream_id=k)

    validation: Dict[str, Any] = {}
    validation_pose: Dict[str, Any] = {}
    for lid in validation_layout_ids:
        for k in range(streams_per_validation_layout):
            tag = f"{lid}/{k}"
            validation[tag] = derive_seed(ROLE_VALIDATION_POLICY, layout_id=lid, stream_id=k)
            validation_pose[tag] = derive_seed(ROLE_INITIAL_POSE, layout_id=lid, stream_id=k,
                                               extra="validation")

    return {
        "rule": derivation_rule(),
        "model_init": model_init,
        "training_policy": training,
        "training_initial_pose": initial_pose,
        "validation_policy": validation,
        "validation_initial_pose": validation_pose,
        "counts": {
            "model_init": len(model_init),
            "training_policy": len(training),
            "training_initial_pose": len(initial_pose),
            "validation_policy": len(validation),
            "validation_initial_pose": len(validation_pose),
        },
        "confirmatory_seeds_derived": 0,
    }


__all__ = [
    "ROLE_LAYOUT_BANK", "ROLE_INITIAL_POSE", "ROLE_TRAINING_POLICY",
    "ROLE_VALIDATION_POLICY", "ROLE_MODEL_INIT", "ROLE_ACTION_SHUFFLE",
    "SEED_ROLES", "ARM_INDEPENDENT_ROLES",
    "seed_key", "derive_seed", "rng", "derivation_rule", "resolve_mapping",
]
