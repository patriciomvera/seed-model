"""Four independent randomness domains for Phase 3-D, with auditable derivation.

Phase 3-D needs four kinds of randomness that must never contaminate one another:

======================  ==================================================================
domain                  what it randomizes
======================  ==================================================================
``policy``              the exogenous attempted ``(turn, forward)`` command stream
``reset``               the periodic sampling intervention: when and to where the agent
                        is re-placed
``world``               the autonomous object's initialization (position, direction, speed)
``shuffle``             the evaluation-time action permutation
======================  ==================================================================

The independence requirement is structural, not stylistic. If the world stream shared a
generator with the policy stream, an autonomous trajectory would silently depend on the
agent's actions and ``Delta_world`` would stop measuring what it claims to measure. If the
shuffle stream drew from the policy generator, running the shuffled cell would change the
trajectory and the four factorial cells would no longer be matched.

The rule is the ``online_seeds`` rule, re-namespaced (Python's ``hash()`` stays prohibited —
it is randomized per process)::

    seed(domain, split, layout_id, stream_id, block, extra)
        = int( SHA256("swm-p3d-0.1-draft|" + domain + "|" + split + "|" + layout_id + "|"
                      + stream_id + "|" + block + "|" + extra)[:16], 16 )

read as an unsigned 64-bit integer. Absent components serialise as the empty string, so the
key is total and unambiguous.

Two dependency rules the design leans on, both covered by tests:

* **nothing that generates movement or resets depends on the branch or on the checkpoint
  block.** The static and moving branches of a matched pair therefore receive bit-identical
  commands, bit-identical reset timings, and bit-identical reset poses.
* **the world domain does not depend on the policy seed, and the shuffle domain depends on
  neither.** Changing the agent's action sequence cannot move the object; evaluating the
  shuffled cell cannot move the agent.

Every generator is constructed from its own :func:`derive_seed` value, so the four domains
are four disjoint streams by construction rather than by discipline.
"""

from __future__ import annotations

import hashlib
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

from seed_world import phase3d_config as cfg

_UINT64_HEX = 16

#: The domains, re-exported from the config so there is exactly one vocabulary.
DOMAINS = cfg.RNG_DOMAINS

#: Key components a domain is allowed to depend on. Enforced by :func:`derive_seed`, so a
#: forbidden dependency is an exception rather than a silently different number.
DOMAIN_DEPENDENCIES: Dict[str, tuple] = {
    cfg.DOMAIN_POLICY: ("split", "layout_id", "stream_id", "extra"),
    cfg.DOMAIN_RESET: ("split", "layout_id", "stream_id", "extra"),
    cfg.DOMAIN_WORLD: ("split", "layout_id", "stream_id", "extra"),
    cfg.DOMAIN_SHUFFLE: ("split", "layout_id", "block", "extra"),
}

#: Domains that must never depend on the checkpoint block, because they generate the paired
#: trajectory every block is evaluated on. If one of them varied by block, the blocks would
#: no longer share a matched transition set.
BLOCK_INDEPENDENT_DOMAINS = (cfg.DOMAIN_POLICY, cfg.DOMAIN_RESET, cfg.DOMAIN_WORLD)

#: No domain may depend on the branch. There is no ``branch`` key component at all — the
#: absence is the guarantee, and :func:`seed_key` has no parameter that could carry one.
BRANCH_INDEPENDENT: bool = True


class SeedDomainError(ValueError):
    """A seed was requested for an unknown domain or a forbidden key component."""


def _part(value: Any) -> str:
    """Serialise one key component: ``None`` -> empty string, everything else -> ``str``."""
    return "" if value is None else str(value)


def seed_key(domain: str, *, split: Optional[str] = None, layout_id: Optional[str] = None,
             stream_id: Optional[int] = None, block: Optional[Any] = None,
             extra: Optional[str] = None) -> str:
    """The exact string hashed by :func:`derive_seed` (recorded in the seed mapping).

    Note there is deliberately **no** ``branch`` parameter: a branch cannot influence a seed
    because there is no slot for it.
    """
    if domain not in DOMAINS:
        raise SeedDomainError(f"unknown RNG domain {domain!r}; expected one of {DOMAINS}")
    allowed = DOMAIN_DEPENDENCIES[domain]
    supplied = {"split": split, "layout_id": layout_id, "stream_id": stream_id,
                "block": block, "extra": extra}
    for name, value in supplied.items():
        if value is not None and name not in allowed:
            raise SeedDomainError(
                f"the {domain!r} domain may not depend on {name!r}; allowed components are "
                f"{allowed}. Adding a dependency changes the stream and must be a protocol "
                "decision, not an accident at a call site.")
    return "|".join([cfg.PROTOCOL_VERSION, domain, _part(split), _part(layout_id),
                     _part(stream_id), _part(block), _part(extra)])


def derive_seed(domain: str, **kw) -> int:
    """Stable unsigned 64-bit seed for one key. Never uses ``hash()``."""
    digest = hashlib.sha256(seed_key(domain, **kw).encode("utf-8")).hexdigest()
    return int(digest[:_UINT64_HEX], 16)


def rng(domain: str, **kw) -> np.random.Generator:
    """A fresh ``numpy`` generator seeded by :func:`derive_seed` for this key.

    A *fresh* generator every time is the point: no caller can advance another domain's
    stream, because no two domains ever share a generator object.
    """
    return np.random.default_rng(derive_seed(domain, **kw))


def derivation_rule() -> Dict[str, Any]:
    """Machine-readable statement of the rule and the domain dependency table."""
    return {
        "algorithm": ("int(SHA256(protocol_version|domain|split|layout_id|stream_id|block|"
                      "extra)[:16], 16) -> unsigned 64-bit, passed to "
                      "numpy.random.default_rng"),
        "protocol_version": cfg.PROTOCOL_VERSION,
        "absent_component_encoding": "empty string",
        "python_hash_prohibited": True,
        "domains": {d: {"depends_on": list(DOMAIN_DEPENDENCIES[d]),
                        "independent_of": sorted(
                            {"split", "layout_id", "stream_id", "block", "extra"}
                            - set(DOMAIN_DEPENDENCIES[d])) + ["branch"]}
                    for d in DOMAINS},
        "block_independent_domains": list(BLOCK_INDEPENDENT_DOMAINS),
        "branch_independent": BRANCH_INDEPENDENT,
        "consequences": [
            "no domain has a branch key component, so the static and moving branches of a "
            "matched pair receive bit-identical commands, reset timings and reset poses",
            "policy, reset and world do not depend on the checkpoint block, so every "
            "checkpoint block is evaluated on the same matched transition set",
            "the shuffle domain is disjoint from policy, reset and world, so evaluating a "
            "shuffled cell cannot move the agent or the object",
            "each generator is constructed fresh from its own seed, so no domain can "
            "advance another domain's stream",
        ],
    }


def resolve_mapping(*, split: str, layout_ids: Sequence[str], streams_per_layout: int,
                    blocks: Sequence[Any] = ()) -> Dict[str, Any]:
    """Fully resolve every seed a run will use, for the committed record.

    Emits the key **and** the integer for each, so a later audit needs no re-derivation.
    Confirmatory layouts never appear here: :mod:`seed_world.phase3d_layouts` refuses to hand
    one out, so no seed is ever derived for one.
    """
    if split == cfg.SPLIT_CONFIRMATORY:
        raise SeedDomainError(
            "no seed is derived for the sealed confirmatory split; it stays sealed until "
            "Phase 3-C, under a separately frozen protocol")

    out: Dict[str, Any] = {"rule": derivation_rule(), "split": split}
    for domain in (cfg.DOMAIN_POLICY, cfg.DOMAIN_RESET, cfg.DOMAIN_WORLD):
        table: Dict[str, Dict[str, Any]] = {}
        for lid in layout_ids:
            for k in range(int(streams_per_layout)):
                tag = f"{lid}/{k}"
                table[tag] = {"key": seed_key(domain, split=split, layout_id=lid, stream_id=k),
                              "seed": derive_seed(domain, split=split, layout_id=lid,
                                                  stream_id=k)}
        out[domain] = table

    shuffle: Dict[str, Dict[str, Any]] = {}
    for lid in layout_ids:
        for b in (blocks or ("",)):
            tag = f"{lid}/{b}"
            shuffle[tag] = {
                "key": seed_key(cfg.DOMAIN_SHUFFLE, split=split, layout_id=lid, block=b),
                "seed": derive_seed(cfg.DOMAIN_SHUFFLE, split=split, layout_id=lid, block=b)}
    out[cfg.DOMAIN_SHUFFLE] = shuffle

    out["counts"] = {d: len(out[d]) for d in DOMAINS}
    out["confirmatory_seeds_derived"] = 0
    return out


def assert_domains_disjoint(*, split: str, layout_ids: Sequence[str],
                            streams_per_layout: int, blocks: Sequence[Any] = ()) -> Dict[str, Any]:
    """Assert no two domains collide on a seed value for the same run shape.

    A collision would not be fatal on its own — two generators seeded identically still run
    independently — but it is a strong signal that a key component was dropped, so it is
    treated as an error rather than a curiosity.
    """
    mapping = resolve_mapping(split=split, layout_ids=layout_ids,
                              streams_per_layout=streams_per_layout, blocks=blocks)
    seen: Dict[int, str] = {}
    collisions: List[Dict[str, Any]] = []
    for domain in DOMAINS:
        for tag, entry in mapping[domain].items():
            s = int(entry["seed"])
            owner = f"{domain}:{tag}"
            if s in seen:
                collisions.append({"seed": s, "first": seen[s], "second": owner})
            else:
                seen[s] = owner
    if collisions:
        raise SeedDomainError(f"seed collisions across RNG domains: {collisions}")
    return {"n_seeds": len(seen), "collisions": [], "disjoint": True}


__all__ = [
    "DOMAINS", "DOMAIN_DEPENDENCIES", "BLOCK_INDEPENDENT_DOMAINS", "BRANCH_INDEPENDENT",
    "SeedDomainError", "seed_key", "derive_seed", "rng", "derivation_rule",
    "resolve_mapping", "assert_domains_disjoint",
]
