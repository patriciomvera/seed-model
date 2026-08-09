"""The four-cell factorial instrument: raw cells first, contrasts second.

``V0_2_SCOPE.md`` (2026-07-20) fixes the Phase-3 instrument as a causal factorial —
correct/shuffled action x static/moving object — from which **three quantities are measured
and reported separately, never collapsed into one ratio**. This module is that instrument.

The order is load-bearing. :func:`evaluate_cells` computes and persists the four raw cells

    E_SC = E(static, correct)      E_SS = E(static, shuffled)
    E_MC = E(moving, correct)      E_MS = E(moving, shuffled)

and only then does :func:`contrasts` derive

    Delta_self  = E_SS - E_SC
    Delta_world = E_MC - E_SC
    I           = (E_MS - E_MC) - (E_SS - E_SC)

Raw cells go to ``factorial_cells.json``; contrasts go to ``factorial_metrics.json``. A
reader who distrusts a contrast can always recompute it from the cells, which is the point.

**``E`` is not redefined here.** It is the authoritative Stage B / online-bridge metric: the
per-transition **equal-eye mean cosine distance** between the predicted and the observed next
ordered binocular latent, aggregated with the v0.1 ``nanmean``. That is exactly the
``E_model`` of ``online_records.evaluate_arm``, computed by the same
``stage_b_model.per_eye_cosine``. This module imports those functions rather than restating
them, so the two cannot drift.

**Matching.** Every cell is computed from the same matched transition set, in the same order,
identified by the branch-independent ``pair_id``. The static and moving branches of a pair
share one permutation, and the shuffle consumes none of the policy, reset, or world
randomness — so switching from the correct to the shuffled cell cannot move the agent or the
object.

**What is *not* claimed.** A large ``I`` is not a refutation of the self/world boundary; it
may be evidence that this sensory body makes the two causes' local perceptual effects
inseparable, which is a finding about the Umwelt. No direction is preregistered here, and
Phase 3-D confirms nothing.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from seed_world import phase3d_config as cfg
from seed_world import phase3d_seeds as S
from seed_world import stage_b_model as M
from seed_world.phase3d_checkpoints import FrozenPredictor
from seed_world.phase3d_rollout import ModelBatch
from seed_world.provenance import sha256_of

#: The two admissible shuffle constructions. Exactly one is named by the protocol; both are
#: implemented so the choice stays a documented decision rather than an implementation habit.
SHUFFLE_FROM_SEED: str = "manifested_seed_permutation"
SHUFFLE_FROM_TRANSITION_IDS: str = "deterministic_mapping_from_immutable_transition_ids"
SHUFFLE_CONSTRUCTIONS: Tuple[str, str] = (SHUFFLE_FROM_SEED, SHUFFLE_FROM_TRANSITION_IDS)

#: Algorithm tag hashed into every permutation record, so a permutation from a different
#: algorithm version can never be mistaken for this one.
SHUFFLE_ALGORITHM: str = "phase3d_action_shuffle_v1"


class FactorialError(RuntimeError):
    """A factorial invariant broke — mismatched cells, or an unusable permutation."""


# ---------------------------------------------------------------------------
# Deterministic action shuffling (evaluation only).
# ---------------------------------------------------------------------------

def _permutation_sha256(perm: np.ndarray) -> str:
    return hashlib.sha256(np.asarray(perm, dtype=np.int64).tobytes()).hexdigest()


def permutation_from_seed(n: int, *, split: str, layout_id: str,
                          block: Optional[Any] = None,
                          allow_identity: bool = False) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Deterministic permutation of ``n`` action rows, from the ``shuffle`` domain.

    The seed comes from :mod:`seed_world.phase3d_seeds`, whose ``shuffle`` domain is disjoint
    from ``policy``, ``reset`` and ``world`` — and a *fresh* generator is constructed here, so
    drawing this permutation cannot advance any trajectory-producing stream.

    ``block`` defaults to ``None`` so every checkpoint block shares one permutation: the
    blocks are then compared on identical shuffled inputs, which is what makes
    checkpoint-by-condition variation attributable to the checkpoint.

    There is deliberately no ``branch`` parameter. The static and moving halves of a matched
    pair call this with identical arguments and therefore receive the identical permutation.
    """
    seed = S.derive_seed(cfg.DOMAIN_SHUFFLE, split=split, layout_id=layout_id, block=block)
    rng = np.random.Generator(np.random.PCG64(seed))
    perm = rng.permutation(int(n))

    is_identity = bool(n > 0 and np.array_equal(perm, np.arange(int(n))))
    rotated = False
    if is_identity and not allow_identity:
        if int(n) < 2:
            raise FactorialError(
                f"an identity permutation is unavoidable for n={n}; a shuffled cell over "
                "fewer than two transitions carries no information and is refused rather "
                "than silently reported")
        perm = np.roll(perm, -1)
        rotated = True

    record = {
        "construction": SHUFFLE_FROM_SEED,
        "algorithm": SHUFFLE_ALGORITHM,
        "rng_domain": cfg.DOMAIN_SHUFFLE,
        "seed_key": S.seed_key(cfg.DOMAIN_SHUFFLE, split=split, layout_id=layout_id,
                               block=block),
        "seed": int(seed),
        "bit_generator": "PCG64",
        "n": int(n),
        "split": split,
        "layout_id": layout_id,
        "block": block,
        "branch_dependent": False,
        "block_dependent": block is not None,
        "drawn_identity": is_identity,
        "identity_permitted": bool(allow_identity),
        "identity_rotation_applied": rotated,
        "permutation_sha256": _permutation_sha256(perm),
        "consumes_policy_reset_or_world_rng": False,
    }
    return perm, record


def permutation_from_transition_ids(pair_ids: Sequence[str], *, split: str, layout_id: str,
                                    block: Optional[Any] = None,
                                    allow_identity: bool = False
                                    ) -> Tuple[np.ndarray, Dict[str, Any]]:
    """The alternative construction: a deterministic mapping from immutable transition ids.

    Each pair id is hashed with a salt derived from the same ``shuffle`` key, and the rows are
    reordered by that hash. It consumes no generator at all, and it is reconstructible from
    the sidecar's pair ids alone.

    Note the one permitted exception to data separation: the *immutable transition identity*
    may enter the permutation, and nothing else god's-eye may. Pair ids are branch-independent
    by construction (:func:`phase3d_rollout.pair_id`), so the static and moving branches again
    receive the identical permutation.
    """
    salt = S.seed_key(cfg.DOMAIN_SHUFFLE, split=split, layout_id=layout_id, block=block)
    keys = [hashlib.sha256(f"{salt}|{SHUFFLE_ALGORITHM}|{pid}".encode("utf-8")).hexdigest()
            for pid in pair_ids]
    perm = np.asarray(sorted(range(len(keys)), key=lambda i: keys[i]), dtype=np.int64)

    n = len(pair_ids)
    is_identity = bool(n > 0 and np.array_equal(perm, np.arange(n)))
    rotated = False
    if is_identity and not allow_identity:
        if n < 2:
            raise FactorialError(
                f"an identity permutation is unavoidable for n={n}; refused rather than "
                "silently reported")
        perm = np.roll(perm, -1)
        rotated = True

    record = {
        "construction": SHUFFLE_FROM_TRANSITION_IDS,
        "algorithm": SHUFFLE_ALGORITHM,
        "rng_domain": cfg.DOMAIN_SHUFFLE,
        "salt_key": salt,
        "n": int(n),
        "split": split,
        "layout_id": layout_id,
        "block": block,
        "branch_dependent": False,
        "block_dependent": block is not None,
        "drawn_identity": is_identity,
        "identity_permitted": bool(allow_identity),
        "identity_rotation_applied": rotated,
        "permutation_sha256": _permutation_sha256(perm),
        "pair_id_set_sha256": sha256_of(list(pair_ids)),
        "consumes_policy_reset_or_world_rng": False,
        "permitted_godseye_input": "immutable transition identity only",
    }
    return perm, record


def build_permutation(construction: str, n: int, *, pair_ids: Sequence[str] = (),
                      **kw) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Dispatch to the named construction. An unknown name is an error, not a fallback."""
    if construction == SHUFFLE_FROM_SEED:
        return permutation_from_seed(n, **kw)
    if construction == SHUFFLE_FROM_TRANSITION_IDS:
        if len(pair_ids) != n:
            raise FactorialError(
                f"the transition-id construction needs exactly {n} pair ids, got "
                f"{len(pair_ids)}")
        return permutation_from_transition_ids(pair_ids, **kw)
    raise FactorialError(
        f"unknown shuffle construction {construction!r}; expected one of "
        f"{SHUFFLE_CONSTRUCTIONS}")


def reconstruct_permutation(record: Dict[str, Any],
                            pair_ids: Sequence[str] = ()) -> np.ndarray:
    """Rebuild the exact permutation from its recorded manifest and verify its hash.

    This is what makes the shuffle auditable rather than merely deterministic: a reader with
    the record alone can regenerate the permutation and check the hash they were given.
    """
    perm, fresh = build_permutation(
        record["construction"], int(record["n"]), pair_ids=pair_ids,
        split=record["split"], layout_id=record["layout_id"], block=record.get("block"),
        allow_identity=bool(record.get("identity_permitted", False)))
    if fresh["permutation_sha256"] != record["permutation_sha256"]:
        raise FactorialError(
            f"reconstructed permutation hash {fresh['permutation_sha256']} != recorded "
            f"{record['permutation_sha256']}")
    return perm


# ---------------------------------------------------------------------------
# The metric ``E`` — imported, never redefined.
# ---------------------------------------------------------------------------

def per_transition_error(pred_lr: np.ndarray, target_lr: np.ndarray) -> np.ndarray:
    """Per-transition ``E``: the equal-eye mean cosine distance (Stage B contract §14).

    Identical to ``V02BinocularArm.cosine_error_np`` and to the ``E_model`` of
    ``online_records.evaluate_arm``. Both eyes carry equal weight regardless of morphology.
    """
    cl, cr = M.per_eye_cosine(pred_lr, target_lr)
    return 0.5 * (cl + cr)


METRIC_DEFINITION: Dict[str, Any] = {
    "name": "E",
    "definition": ("per-transition equal-eye mean cosine distance between the predicted and "
                   "the observed next ordered binocular latent, aggregated with the v0.1 "
                   "nanmean"),
    "source_symbols": ["stage_b_model.per_eye_cosine", "stage_b_model.nanmean"],
    "identical_to": ["online_records.evaluate_arm E_model",
                     "online_arms.V02BinocularArm.cosine_error_np"],
    "contract": "docs/V0_2_STAGE_B_CONTRACT.md §14 (selection/reporting metric is cosine only)",
    "training_loss_excluded": "the cos + 0.10*MSE composite is a TRAINING loss and is never E",
    "redefined_in_phase_3d": False,
}


# ---------------------------------------------------------------------------
# Matching.
# ---------------------------------------------------------------------------

def assert_matched(static: ModelBatch, moving: ModelBatch, pair_ids: Sequence[str],
                   *, atol: float = 0.0) -> Dict[str, Any]:
    """Assert the two branch batches are the same matched transition set, in the same order.

    The action arrays must be **exactly** equal, not close: they come from one branch-
    independent policy stream, so any difference is a defect. ``atol`` exists only so a
    caller can state a tolerance explicitly and have it recorded; it defaults to exact.
    """
    n = len(static)
    if len(moving) != n or len(pair_ids) != n:
        raise FactorialError(
            f"cell sizes differ: static {len(static)}, moving {len(moving)}, pair ids "
            f"{len(pair_ids)}; contrasts may only be computed from matched transition sets")
    if len(set(pair_ids)) != n:
        raise FactorialError("duplicate pair ids within one cell set")
    delta = float(np.max(np.abs(static.action_t - moving.action_t))) if n else 0.0
    if delta > atol:
        raise FactorialError(
            f"branch action arrays differ by {delta} (tolerance {atol}); the two branches "
            "must receive the identical action sequence")
    return {"n_transitions": n, "identical_actions": True, "max_action_delta": delta,
            "action_comparison": "exact equality" if atol == 0.0 else f"atol={atol}",
            "pair_id_set_sha256": sha256_of(list(pair_ids)),
            "matched_transition_sets": True}


# ---------------------------------------------------------------------------
# The four raw cells.
# ---------------------------------------------------------------------------

@dataclass
class FactorialCells:
    """The four raw cells for one (checkpoint block, layout) unit, plus their provenance."""

    checkpoint_identity: Dict[str, Any]
    split: str
    layout_id: str
    pair_ids: List[str]
    cell_means: Dict[str, float]
    per_transition: Dict[str, np.ndarray] = field(repr=False, default_factory=dict)
    permutation_record: Dict[str, Any] = field(default_factory=dict)
    matching: Dict[str, Any] = field(default_factory=dict)
    all_finite: bool = True

    @property
    def n_transitions(self) -> int:
        return len(self.pair_ids)

    def as_record(self, *, include_per_transition: bool = False) -> Dict[str, Any]:
        """The RAW cell record. Persisted before any derived contrast is computed."""
        rec: Dict[str, Any] = {
            "schema": "phase3d_factorial_cells",
            "schema_version": cfg.SCHEMA_FACTORIAL_CELLS,
            "experiment_id": cfg.EXPERIMENT_ID,
            "protocol_version": cfg.PROTOCOL_VERSION,
            "checkpoint_identity": self.checkpoint_identity,
            "split": self.split,
            "layout_id": self.layout_id,
            "n_transitions": self.n_transitions,
            "cell_definition": {k: list(v) for k, v in cfg.CELL_DEFINITION.items()},
            "metric": METRIC_DEFINITION,
            "cells": {k: float(self.cell_means[k]) for k in cfg.CELLS},
            "action_shuffle": self.permutation_record,
            "matching": self.matching,
            "all_finite": bool(self.all_finite),
            "pair_id_set_sha256": sha256_of(self.pair_ids),
            "note": ("raw cells only; Delta_self, Delta_world and I are derived elsewhere and "
                     "are never collapsed into a single score"),
        }
        if include_per_transition:
            rec["per_transition"] = {k: [float(v) for v in self.per_transition[k]]
                                     for k in cfg.CELLS}
        return rec


def evaluate_cells(predictor: FrozenPredictor, *, static: ModelBatch, moving: ModelBatch,
                   pair_ids: Sequence[str], split: str, layout_id: str,
                   construction: str = SHUFFLE_FROM_SEED,
                   block: Optional[Any] = None,
                   allow_identity: bool = False) -> FactorialCells:
    """Compute the four raw cells for one checkpoint block on one matched transition set.

    The predictor's fingerprint is captured before and re-asserted after, so a cell that was
    computed while the model changed cannot be reported as if it had not been.
    """
    matching = assert_matched(static, moving, pair_ids)
    n = len(pair_ids)
    perm, perm_record = build_permutation(
        construction, n, pair_ids=list(pair_ids), split=split, layout_id=layout_id,
        block=block, allow_identity=allow_identity)

    before = predictor.fingerprint()

    z_s, y_s = static.z_t(), static.z_t1()
    z_m, y_m = moving.z_t(), moving.z_t1()
    a = static.action_t
    a_shuf = np.asarray(a)[perm]

    per_transition = {
        cfg.CELL_SC: per_transition_error(predictor.predict(z_s, a), y_s),
        cfg.CELL_SS: per_transition_error(predictor.predict(z_s, a_shuf), y_s),
        cfg.CELL_MC: per_transition_error(predictor.predict(z_m, a), y_m),
        cfg.CELL_MS: per_transition_error(predictor.predict(z_m, a_shuf), y_m),
    }
    predictor.assert_unchanged(since=before)

    means = {k: M.nanmean(v) for k, v in per_transition.items()}
    finite = all(bool(np.isfinite(v).all()) for v in per_transition.values())

    return FactorialCells(
        checkpoint_identity=predictor.identity(), split=split, layout_id=layout_id,
        pair_ids=list(pair_ids), cell_means=means, per_transition=per_transition,
        permutation_record=perm_record, matching=matching, all_finite=finite)


# ---------------------------------------------------------------------------
# The three derived contrasts.
# ---------------------------------------------------------------------------

def contrasts(cell_means: Dict[str, float]) -> Dict[str, float]:
    """The three contrasts, from the four raw cells. Never collapsed into one score.

    Written as the literal formulas so the code and the protocol read the same.
    """
    missing = [k for k in cfg.CELLS if k not in cell_means]
    if missing:
        raise FactorialError(f"cannot derive contrasts; missing raw cells {missing}")
    e_sc = float(cell_means[cfg.CELL_SC])
    e_ss = float(cell_means[cfg.CELL_SS])
    e_mc = float(cell_means[cfg.CELL_MC])
    e_ms = float(cell_means[cfg.CELL_MS])
    return {
        cfg.CONTRAST_DELTA_SELF: e_ss - e_sc,
        cfg.CONTRAST_DELTA_WORLD: e_mc - e_sc,
        cfg.CONTRAST_INTERACTION: (e_ms - e_mc) - (e_ss - e_sc),
    }


def build_metrics_record(cells: Sequence[FactorialCells]) -> Dict[str, Any]:
    """The DERIVED record: per-unit contrasts plus a descriptive per-block aggregate.

    Aggregation is equal weight across layouts **within one checkpoint block**, and stops
    there. No cross-block score, no p-value, no significance threshold — Phase 3-D is
    discovery, and a single summary number is exactly what ``V0_2_SCOPE.md`` forbids for this
    instrument.
    """
    units: List[Dict[str, Any]] = []
    by_block: Dict[str, List[Dict[str, Any]]] = {}
    for c in cells:
        row = {
            "checkpoint_identity": c.checkpoint_identity,
            "split": c.split,
            "layout_id": c.layout_id,
            "n_transitions": c.n_transitions,
            "cells": {k: float(c.cell_means[k]) for k in cfg.CELLS},
            "contrasts": contrasts(c.cell_means),
            "permutation_sha256": c.permutation_record.get("permutation_sha256"),
            "matched_transition_sets": bool(c.matching.get("matched_transition_sets")),
        }
        units.append(row)
        by_block.setdefault(c.checkpoint_identity.get("block_id", "block-??"), []).append(row)

    checkpoint_by_condition: Dict[str, Any] = {}
    for block_id, rows in sorted(by_block.items()):
        checkpoint_by_condition[block_id] = {
            "checkpoint_identity": rows[0]["checkpoint_identity"],
            "n_units": len(rows),
            "cells": {k: M.nanmean([r["cells"][k] for r in rows]) for k in cfg.CELLS},
            "contrasts": {k: M.nanmean([r["contrasts"][k] for r in rows])
                          for k in cfg.CONTRASTS},
        }

    return {
        "schema": "phase3d_factorial_metrics",
        "schema_version": cfg.SCHEMA_FACTORIAL_METRICS,
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "protocol_status": cfg.PROTOCOL_STATUS,
        "phase": "discovery (NOT confirmation)",
        "metric": METRIC_DEFINITION,
        "contrast_formulas": dict(cfg.CONTRAST_FORMULAS),
        "n_units": len(units),
        "units": units,
        "checkpoint_by_condition": checkpoint_by_condition,
        "aggregation": ("equal weight across layouts within one checkpoint block; no "
                        "cross-block score, no p-value, no significance threshold"),
        "right_censoring": cfg.bridge_right_censoring(),
        "interpretation_limits": [
            "Phase 3-D is discovery; it confirms nothing and preregisters no direction",
            "a large I is not a refutation of the self/world boundary — it may be evidence "
            "that this sensory body makes the two causes' local perceptual effects "
            "inseparable, which is a finding about the Umwelt",
            "the autonomous process is independent of the action in WORLD coordinates; its "
            "perceptual effect legitimately depends on pose, distance, occlusion, disparity "
            "and view direction, and perceptual action-invariance is NOT required",
            "checkpoint identity is carried on every unit because three of the five selected "
            "binocular checkpoints are right-censored at the 1,000-update ceiling",
            "an f_self residual on matched dynamic pairs is DETECTION of non-self change; it "
            "is not a measure of accommodated regularity, and f_dynamic is not trained here",
        ],
    }


def assert_all_units_matched(cells: Sequence[FactorialCells]) -> Dict[str, Any]:
    """Assert every checkpoint block saw the identical matched transition set per layout.

    Different blocks are allowed to differ from one another only in *which weights* were
    applied, never in *which transitions* were evaluated — otherwise a checkpoint-by-condition
    comparison would confound the checkpoint with its sample.
    """
    by_layout: Dict[Tuple[str, str], Dict[str, str]] = {}
    for c in cells:
        key = (c.split, c.layout_id)
        digest = sha256_of(c.pair_ids)
        block = c.checkpoint_identity.get("block_id", "block-??")
        seen = by_layout.setdefault(key, {})
        seen[block] = digest
    for key, blocks in by_layout.items():
        digests = set(blocks.values())
        if len(digests) > 1:
            raise FactorialError(
                f"checkpoint blocks were evaluated on different transition sets for {key}: "
                f"{blocks}")
    return {"n_layout_units": len(by_layout), "identical_transition_sets_across_blocks": True,
            "n_blocks": len({b for blocks in by_layout.values() for b in blocks})}


__all__ = [
    "SHUFFLE_FROM_SEED", "SHUFFLE_FROM_TRANSITION_IDS", "SHUFFLE_CONSTRUCTIONS",
    "SHUFFLE_ALGORITHM", "FactorialError", "permutation_from_seed",
    "permutation_from_transition_ids", "build_permutation", "reconstruct_permutation",
    "per_transition_error", "METRIC_DEFINITION", "assert_matched", "FactorialCells",
    "evaluate_cells", "contrasts", "build_metrics_record", "assert_all_units_matched",
]
