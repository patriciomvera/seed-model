"""Five independent randomness domains for Phase 3-F, with auditable derivation.

The rule is the ``phase3d_seeds`` rule, re-namespaced to the Phase 3-F **data namespace**
(``cfg.DATA_NAMESPACE``, frozen independently of the protocol revision) so no
Phase 3-F stream can collide with a Phase 3-D or online-bridge stream (Python's ``hash()``
stays prohibited — it is randomized per process)::

    seed(domain, role, layout_id, seed_index, episode, condition, extra)
        = int( SHA256(DATA_NAMESPACE + "|" + domain + "|" + role + "|" + layout_id
                      + "|" + seed_index + "|" + episode + "|" + condition + "|"
                      + extra)[:16], 16 )

read as an unsigned 64-bit integer. Absent components serialise as the empty string.

======================  ==================================================================
domain                  what it randomizes
======================  ==================================================================
``food``                where the single food source sits in a layout
``episode``             the agent's start pose at the beginning of each episode
``policy``              the unbiased random-walk command stream
``explore``             the exploration coin and the exploring draw of the learned agent
``init``                learned-parameter initialization
======================  ==================================================================

Three dependency rules the design leans on, all covered by tests:

* **the food domain depends on the layout and on nothing else.** A source therefore sits in
  the same place for every role, every seed, every episode and every condition, so no
  condition can be handed an easier world than another.
* **the food domain does not depend on the policy, explore or init domains**, so no agent's
  behaviour — random or learned — can move its own food.
* **the policy and episode domains do not depend on the condition**, so the random-walk
  baseline and every learned condition receive bit-identical start poses and, where they
  both draw from the walk, bit-identical commands.
"""

from __future__ import annotations

import hashlib
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

from seed_world import phase3f_config as cfg

_UINT64_HEX = 16

DOMAIN_FOOD: str = "food"
DOMAIN_EPISODE: str = "episode"
DOMAIN_POLICY: str = "policy"
DOMAIN_EXPLORE: str = "explore"
DOMAIN_INIT: str = "init"

DOMAINS = (DOMAIN_FOOD, DOMAIN_EPISODE, DOMAIN_POLICY, DOMAIN_EXPLORE, DOMAIN_INIT)

#: Key components each domain may depend on. Enforced by :func:`seed_key`, so a forbidden
#: dependency raises rather than silently producing a different number.
DOMAIN_DEPENDENCIES: Dict[str, tuple] = {
    DOMAIN_FOOD: ("layout_id",),
    DOMAIN_EPISODE: ("role", "layout_id", "seed_index", "episode"),
    DOMAIN_POLICY: ("role", "layout_id", "seed_index", "episode"),
    DOMAIN_EXPLORE: ("role", "layout_id", "seed_index", "episode", "condition"),
    DOMAIN_INIT: ("condition", "seed_index"),
}

#: Domains that must never depend on the condition, because they generate the world and the
#: trajectory every condition is measured on.
CONDITION_INDEPENDENT_DOMAINS = (DOMAIN_FOOD, DOMAIN_EPISODE, DOMAIN_POLICY)

#: The food domain is independent of everything but the layout — the strongest statement in
#: this module, and the one that makes cross-condition comparison meaningful.
FOOD_DEPENDS_ONLY_ON_LAYOUT: bool = True


class SeedDomainError(ValueError):
    """A seed was requested for an unknown domain or a forbidden key component."""


def _part(value: Any) -> str:
    return "" if value is None else str(value)


def seed_key(domain: str, *, role: Optional[str] = None, layout_id: Optional[str] = None,
             seed_index: Optional[int] = None, episode: Optional[int] = None,
             condition: Optional[str] = None, extra: Optional[str] = None) -> str:
    """The exact string hashed by :func:`derive_seed` (recorded in the seed mapping)."""
    if domain not in DOMAINS:
        raise SeedDomainError(f"unknown RNG domain {domain!r}; expected one of {DOMAINS}")
    allowed = DOMAIN_DEPENDENCIES[domain]
    supplied = {"role": role, "layout_id": layout_id, "seed_index": seed_index,
                "episode": episode, "condition": condition, "extra": extra}
    for name, value in supplied.items():
        if value is not None and name not in allowed and name != "extra":
            raise SeedDomainError(
                f"the {domain!r} domain may not depend on {name!r}; allowed components are "
                f"{allowed}. Adding a dependency changes the stream and must be a protocol "
                "decision, not an accident at a call site.")
    if extra is not None and "extra" not in allowed:
        raise SeedDomainError(f"the {domain!r} domain may not carry an 'extra' component")
    return "|".join([cfg.DATA_NAMESPACE, domain, _part(role), _part(layout_id),
                     _part(seed_index), _part(episode), _part(condition), _part(extra)])


def derive_seed(domain: str, **kw) -> int:
    """Stable unsigned 64-bit seed for one key. Never uses ``hash()``."""
    digest = hashlib.sha256(seed_key(domain, **kw).encode("utf-8")).hexdigest()
    return int(digest[:_UINT64_HEX], 16)


def rng(domain: str, **kw) -> np.random.Generator:
    """A fresh generator seeded by :func:`derive_seed`, so no caller can advance another."""
    return np.random.default_rng(derive_seed(domain, **kw))


def derivation_rule() -> Dict[str, Any]:
    """Machine-readable statement of the rule and the domain dependency table."""
    return {
        "algorithm": ("int(SHA256(data_namespace|domain|role|layout_id|seed_index|episode|"
                      "condition|extra)[:16], 16) -> unsigned 64-bit, passed to "
                      "numpy.random.default_rng"),
        "data_namespace": cfg.DATA_NAMESPACE,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "namespace_is_frozen_across_protocol_revisions": True,
        "absent_component_encoding": "empty string",
        "python_hash_prohibited": True,
        "domains": {d: {"depends_on": list(DOMAIN_DEPENDENCIES[d]),
                        "independent_of": sorted(
                            {"role", "layout_id", "seed_index", "episode", "condition"}
                            - set(DOMAIN_DEPENDENCIES[d]))}
                    for d in DOMAINS},
        "condition_independent_domains": list(CONDITION_INDEPENDENT_DOMAINS),
        "food_depends_only_on_layout": FOOD_DEPENDS_ONLY_ON_LAYOUT,
        "consequences": [
            "the food source sits in the same place for every role, seed, episode and "
            "condition, so no condition is handed an easier world",
            "no agent behaviour, random or learned, can move its own food",
            "the random-walk baseline and every learned condition start each episode from "
            "bit-identical poses",
        ],
    }


def resolve_mapping(*, role: str, layout_ids: Sequence[str], seed_indices: Sequence[int],
                    episodes: int, conditions: Sequence[str] = ()) -> Dict[str, Any]:
    """Fully resolve every seed a run shape will use, for the committed record."""
    if role == cfg.ROLE_SEALED:
        raise SeedDomainError(
            "no seed is derived for the sealed confirmatory role; it stays sealed")

    out: Dict[str, Any] = {"rule": derivation_rule(), "role": role}
    food: Dict[str, Any] = {}
    for lid in layout_ids:
        food[lid] = {"key": seed_key(DOMAIN_FOOD, layout_id=lid),
                     "seed": derive_seed(DOMAIN_FOOD, layout_id=lid)}
    out[DOMAIN_FOOD] = food

    for domain in (DOMAIN_EPISODE, DOMAIN_POLICY):
        table: Dict[str, Any] = {}
        for lid in layout_ids:
            for s in seed_indices:
                for e in range(int(episodes)):
                    tag = f"{lid}/{s}/{e}"
                    table[tag] = {
                        "key": seed_key(domain, role=role, layout_id=lid, seed_index=s,
                                        episode=e),
                        "seed": derive_seed(domain, role=role, layout_id=lid, seed_index=s,
                                            episode=e)}
        out[domain] = table

    explore: Dict[str, Any] = {}
    for cond in (conditions or ()):
        for lid in layout_ids:
            for s in seed_indices:
                for e in range(int(episodes)):
                    tag = f"{cond}/{lid}/{s}/{e}"
                    explore[tag] = {
                        "key": seed_key(DOMAIN_EXPLORE, role=role, layout_id=lid,
                                        seed_index=s, episode=e, condition=cond),
                        "seed": derive_seed(DOMAIN_EXPLORE, role=role, layout_id=lid,
                                            seed_index=s, episode=e, condition=cond)}
    out[DOMAIN_EXPLORE] = explore

    init: Dict[str, Any] = {}
    for cond in (conditions or ()):
        for s in seed_indices:
            init[f"{cond}/{s}"] = {
                "key": seed_key(DOMAIN_INIT, condition=cond, seed_index=s),
                "seed": derive_seed(DOMAIN_INIT, condition=cond, seed_index=s)}
    out[DOMAIN_INIT] = init

    out["counts"] = {d: len(out[d]) for d in DOMAINS}
    out["confirmatory_seeds_derived"] = 0
    return out


def assert_domains_disjoint(*, role: str, layout_ids: Sequence[str],
                            seed_indices: Sequence[int], episodes: int,
                            conditions: Sequence[str] = ()) -> Dict[str, Any]:
    """Assert no two domains collide on a seed value for the same run shape."""
    mapping = resolve_mapping(role=role, layout_ids=layout_ids, seed_indices=seed_indices,
                              episodes=episodes, conditions=conditions)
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
    "DOMAIN_FOOD", "DOMAIN_EPISODE", "DOMAIN_POLICY", "DOMAIN_EXPLORE", "DOMAIN_INIT",
    "DOMAINS", "DOMAIN_DEPENDENCIES", "CONDITION_INDEPENDENT_DOMAINS",
    "FOOD_DEPENDS_ONLY_ON_LAYOUT", "SeedDomainError", "seed_key", "derive_seed", "rng",
    "derivation_rule", "resolve_mapping", "assert_domains_disjoint",
]
