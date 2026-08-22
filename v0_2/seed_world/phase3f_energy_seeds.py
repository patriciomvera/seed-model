"""Randomness domains for the revised energy-foraging path.

The derivation rule is the inherited one, re-namespaced to the **revised** data namespace so
no revised stream can collide with a historical Phase 3-F stream::

    seed(domain, role, world_seed, layout_id, episode, condition, extra)
        = int(SHA256(DATA_NAMESPACE + "|" + domain + "|" + ...)[:16], 16)

The one structural change from :mod:`seed_world.phase3f_seeds` is the **food** domain.

Historically the food key was the layout id alone, so one source sat in the same place for
every episode of a layout. Amendment §10 supersedes that: a source now moves between
episodes, so its key must carry the episode. The replacement key is::

    food: (data_namespace, role, world_seed, layout_id, episode)

and its two halves are equally load-bearing:

* the key **contains** ``world_seed``, so a paired experimental seed faces one fixed physical
  food schedule, and ``episode``, so the position varies across the bout index;
* the key **excludes** ``condition``, the learned model seed, the current weights, any
  learned metric, any field-of-view state, any candidate action and any policy output — so
  no condition can be handed an easier schedule and no agent's behaviour can move its own
  food. ``seed_key`` raises on a forbidden component rather than silently producing a
  different number, which is what makes the exclusion a mechanism rather than a promise.

**world_seed versus model seed.** A job is one ``(condition, seed)``. That ``seed`` plays two
roles which the revised design separates by name: as the *world seed* it selects the physical
schedule every condition shares, and as the *model seed* it initializes learned parameters.
Only the world seed may reach the ``food``, ``episode`` and ``policy`` domains; only the model
identity may reach ``init``.
"""

from __future__ import annotations

import hashlib
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

from seed_world import phase3f_energy_config as cfg

_UINT64_HEX = 16

DOMAIN_FOOD: str = "food"
DOMAIN_EPISODE: str = "episode"
DOMAIN_POLICY: str = "policy"
DOMAIN_EXPLORE: str = "explore"
DOMAIN_INIT: str = "init"
DOMAIN_EVALUATION: str = "evaluation"

DOMAINS = (DOMAIN_FOOD, DOMAIN_EPISODE, DOMAIN_POLICY, DOMAIN_EXPLORE, DOMAIN_INIT,
           DOMAIN_EVALUATION)

#: Key components each domain may depend on. Enforced by :func:`seed_key`.
DOMAIN_DEPENDENCIES: Dict[str, tuple] = {
    # Amendment O5: role + paired world seed + layout + episode, and nothing else.
    DOMAIN_FOOD: ("role", "world_seed", "layout_id", "episode"),
    DOMAIN_EPISODE: ("role", "world_seed", "layout_id", "episode"),
    DOMAIN_POLICY: ("role", "world_seed", "layout_id", "episode"),
    DOMAIN_EXPLORE: ("role", "world_seed", "layout_id", "episode", "condition"),
    DOMAIN_INIT: ("condition", "model_seed"),
    # The evaluation patrol stream is fixed in the manifest (amendment O10) and is
    # deliberately condition-independent, so every condition's fallback draws alike.
    DOMAIN_EVALUATION: ("role", "world_seed", "layout_id", "episode"),
}

#: Domains that must never depend on the condition, because they generate the physical world
#: and the paired trajectory every condition is measured on.
CONDITION_INDEPENDENT_DOMAINS = (DOMAIN_FOOD, DOMAIN_EPISODE, DOMAIN_POLICY,
                                 DOMAIN_EVALUATION)

#: Components that may never appear in the food key, named so a reader can check the list.
FOOD_KEY_FORBIDDEN_COMPONENTS = (
    "condition", "model_seed", "current weights", "learned metrics", "field-of-view state",
    "candidate action", "policy output")

FOOD_VARIES_PER_EPISODE: bool = True


class SeedDomainError(ValueError):
    """A seed was requested for an unknown domain or a forbidden key component."""


def _part(value: Any) -> str:
    return "" if value is None else str(value)


def seed_key(domain: str, *, role: Optional[str] = None, world_seed: Optional[int] = None,
             layout_id: Optional[str] = None, episode: Optional[int] = None,
             condition: Optional[str] = None, model_seed: Optional[int] = None,
             extra: Optional[str] = None) -> str:
    """The exact string hashed by :func:`derive_seed`, with the dependency rule enforced."""
    if domain not in DOMAINS:
        raise SeedDomainError(f"unknown RNG domain {domain!r}; expected one of {DOMAINS}")
    allowed = DOMAIN_DEPENDENCIES[domain]
    supplied = {"role": role, "world_seed": world_seed, "layout_id": layout_id,
                "episode": episode, "condition": condition, "model_seed": model_seed}
    for name, value in supplied.items():
        if value is not None and name not in allowed:
            raise SeedDomainError(
                f"the {domain!r} domain may not depend on {name!r}; allowed components are "
                f"{allowed}. Adding a dependency changes the physical schedule and must be a "
                "protocol decision, not an accident at a call site.")
    if extra is not None:
        raise SeedDomainError(
            "the revised domains carry no free-form 'extra' component; every key part is "
            "named and checked")
    return "|".join([cfg.DATA_NAMESPACE, domain, _part(role), _part(world_seed),
                     _part(layout_id), _part(episode), _part(condition),
                     _part(model_seed)])


def derive_seed(domain: str, **kw) -> int:
    """Stable unsigned 64-bit seed for one key. Never uses Python's randomized ``hash()``."""
    digest = hashlib.sha256(seed_key(domain, **kw).encode("utf-8")).hexdigest()
    return int(digest[:_UINT64_HEX], 16)


def rng(domain: str, **kw) -> np.random.Generator:
    """A fresh generator seeded by :func:`derive_seed`, so no caller can advance another."""
    return np.random.default_rng(derive_seed(domain, **kw))


def food_key(*, role: str, world_seed: int, layout_id: str, episode: int) -> str:
    """The deterministic food-placement key of one episode (amendment O5).

    Spelled out as its own function so the key can be recorded in the schedule manifest and
    compared across conditions rather than reconstructed by a reader.
    """
    return seed_key(DOMAIN_FOOD, role=role, world_seed=int(world_seed),
                    layout_id=layout_id, episode=int(episode))


def derivation_rule() -> Dict[str, Any]:
    """Machine-readable statement of the rule and the domain dependency table."""
    return {
        "algorithm": ("int(SHA256(data_namespace|domain|role|world_seed|layout_id|episode|"
                      "condition|model_seed)[:16], 16) -> unsigned 64-bit, passed to "
                      "numpy.random.default_rng"),
        "data_namespace": cfg.DATA_NAMESPACE,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "supersedes_namespaces": list(cfg.SUPERSEDED_PROTOCOL_VERSIONS),
        "perception_lineage_namespace": cfg.PERCEPTION_LINEAGE_NAMESPACE,
        "absent_component_encoding": "empty string",
        "python_hash_prohibited": True,
        "domains": {d: {"depends_on": list(DOMAIN_DEPENDENCIES[d]),
                        "independent_of": sorted(
                            {"role", "world_seed", "layout_id", "episode", "condition",
                             "model_seed"} - set(DOMAIN_DEPENDENCIES[d]))}
                    for d in DOMAINS},
        "condition_independent_domains": list(CONDITION_INDEPENDENT_DOMAINS),
        "food_varies_per_episode": FOOD_VARIES_PER_EPISODE,
        "food_key_components": list(DOMAIN_DEPENDENCIES[DOMAIN_FOOD]),
        "food_key_forbidden_components": list(FOOD_KEY_FORBIDDEN_COMPONENTS),
        "consequences": [
            "for a given (role, world_seed, layout, episode) every condition receives the "
            "same physical food placement",
            "the source moves between episode indices, so 'reach food' and 'return to the "
            "one place food always is' are no longer the same behaviour",
            "no agent behaviour, random or learned, can move its own food",
            "the random-walk baseline and every learned condition start each episode from "
            "bit-identical poses",
        ],
        "supersedes": ("the historical food key was the layout id alone, which held one "
                       "source fixed for every episode of a layout"),
    }


def assert_food_key_excludes_condition() -> Dict[str, Any]:
    """Executable proof that no condition or model seed can reach the food key."""
    refused: Dict[str, str] = {}
    for bad in ("condition", "model_seed"):
        try:
            seed_key(DOMAIN_FOOD, role=cfg.ROLE_TRAINING, world_seed=0,
                     layout_id="p3d_layout_000", episode=0, **{bad: 1 if "seed" in bad
                                                               else "x"})
        except SeedDomainError as exc:
            refused[bad] = str(exc)
        else:                                              # pragma: no cover - defect path
            raise SeedDomainError(
                f"the food domain accepted {bad!r}; the placement schedule could then be "
                "influenced by the experimental condition")
    return {"food_key_components": list(DOMAIN_DEPENDENCIES[DOMAIN_FOOD]),
            "refused_components": sorted(refused), "checked": "by attempted construction"}


def assert_domains_disjoint(*, role: str, world_seed: int, layout_ids: Sequence[str],
                            episodes: int, conditions: Sequence[str] = ()) -> Dict[str, Any]:
    """Assert no two domains collide on a seed value for one run shape."""
    seen: Dict[int, str] = {}
    collisions: List[Dict[str, Any]] = []

    def _claim(seed: int, owner: str) -> None:
        if seed in seen:
            collisions.append({"seed": seed, "first": seen[seed], "second": owner})
        else:
            seen[seed] = owner

    for lid in layout_ids:
        for e in range(int(episodes)):
            for domain in (DOMAIN_FOOD, DOMAIN_EPISODE, DOMAIN_POLICY, DOMAIN_EVALUATION):
                _claim(derive_seed(domain, role=role, world_seed=world_seed, layout_id=lid,
                                   episode=e), f"{domain}:{lid}/{e}")
            for cond in conditions:
                _claim(derive_seed(DOMAIN_EXPLORE, role=role, world_seed=world_seed,
                                   layout_id=lid, episode=e, condition=cond),
                       f"{DOMAIN_EXPLORE}:{cond}/{lid}/{e}")
    for cond in conditions:
        _claim(derive_seed(DOMAIN_INIT, condition=cond, model_seed=world_seed),
               f"{DOMAIN_INIT}:{cond}")

    if collisions:
        raise SeedDomainError(f"seed collisions across RNG domains: {collisions}")
    return {"n_seeds": len(seen), "collisions": [], "disjoint": True}


def assert_namespace_is_new() -> Dict[str, Any]:
    """Assert the revised streams cannot coincide with the historical ones."""
    from seed_world import phase3f_seeds as HS

    historical = HS.seed_key(HS.DOMAIN_FOOD, layout_id="p3d_layout_012")
    revised = food_key(role=cfg.ROLE_TRAINING, world_seed=0, layout_id="p3d_layout_012",
                       episode=0)
    if historical == revised:                              # pragma: no cover - defect path
        raise SeedDomainError("the revised food key collided with the historical one")
    return {"historical_namespace": HS.cfg.DATA_NAMESPACE,
            "revised_namespace": cfg.DATA_NAMESPACE,
            "historical_food_key": historical,
            "revised_food_key": revised,
            "distinct": True}


__all__ = [
    "DOMAIN_FOOD", "DOMAIN_EPISODE", "DOMAIN_POLICY", "DOMAIN_EXPLORE", "DOMAIN_INIT",
    "DOMAIN_EVALUATION", "DOMAINS", "DOMAIN_DEPENDENCIES", "CONDITION_INDEPENDENT_DOMAINS",
    "FOOD_KEY_FORBIDDEN_COMPONENTS", "FOOD_VARIES_PER_EPISODE", "SeedDomainError",
    "seed_key", "derive_seed", "rng", "food_key", "derivation_rule",
    "assert_food_key_excludes_condition", "assert_domains_disjoint",
    "assert_namespace_is_new",
]
