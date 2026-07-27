"""Stage B — verified loading, the deterministic 6/2 split, and cross-arm pairing.

Nothing may be loaded before every Stage A hash verifies (contract §9.1). This module is the
single gate: :func:`verify_stage_a` re-derives each manifest hash from committed content --
it never trusts a filename or a directory position -- and :func:`load_condition` refuses to
return an example unless its layout is one of the eight verified discovery layouts.

Held-out firewall (contract §3.3). The four held-out layout IDs are read from the verified
layout manifest for the sole purpose of exclusion. No held-out transition, payload row,
sidecar record, or geometry is ever loaded, encoded, summarized, or evaluated. The rejection
is an assertion on the way in, not a filter on the way out.

Pairing (contract §6.4). The Stage A payload carries no layout identity, so the pairing key
is the provenance triple ``(layout_id, trajectory_id, step_index)``. Both arms are sorted by
that key into one canonical order, so cross-arm rows correspond one-to-one by construction
and a single shared batch-index stream yields paired minibatches.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from seed_world import stage_b_config as cfg
from seed_world.encoder import build_encoder_manifest
from seed_world.manifest import build_morphology_manifest, verify_manifest
from seed_world.morphology import MorphologyConfig
from seed_world.pipeline import build_perception_pipeline_manifest
from seed_world.policy import manifest_hash as policy_manifest_hash
from seed_world.provenance import sha256_of

#: Repository-relative defaults (resolved from this file, so cwd never matters).
_V0_2_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_DATASET_DIR = os.path.join(_V0_2_ROOT, "datasets", "discovery_small_v1")
DEFAULT_MANIFESTS_DIR = os.path.join(_V0_2_ROOT, "manifests")


class StageBIntegrityError(RuntimeError):
    """Raised when any Stage A integrity check fails (contract §9 -> status ``invalid``)."""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise StageBIntegrityError(message)


def file_sha256(path: str) -> str:
    """SHA-256 over the raw file bytes."""
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_json(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


# ---------------------------------------------------------------------------
# Stage A verification (contract §3.1, §9.1).
# ---------------------------------------------------------------------------

def verify_stage_a(dataset_dir: str = DEFAULT_DATASET_DIR,
                   manifests_dir: str = DEFAULT_MANIFESTS_DIR) -> Dict[str, Any]:
    """Verify every Stage A manifest, payload, and provenance hash. Return the record.

    Re-derives, rather than trusts:

    * the layout manifest's own ``manifest_sha256`` from its ``content``;
    * both morphology-manifest hashes, by rebuilding each arm's ``MorphologyConfig``;
    * the encoder, perception-pipeline, and policy manifest hashes, by rebuilding them;
    * the file-level SHA-256 of every payload and provenance artifact.

    Raises :class:`StageBIntegrityError` on the first mismatch.
    """
    dataset_manifest_path = os.path.join(dataset_dir, "dataset_manifest.json")
    layout_manifest_path = os.path.join(dataset_dir, "layout_manifest.json")
    _require(os.path.isfile(dataset_manifest_path), f"missing {dataset_manifest_path}")
    _require(os.path.isfile(layout_manifest_path), f"missing {layout_manifest_path}")

    dm = _load_json(dataset_manifest_path)
    lm = _load_json(layout_manifest_path)

    # --- layout manifest: self-verifying, and the authority for the partition ---------
    layout_sha = sha256_of(lm["content"])
    _require(layout_sha == lm["manifest_sha256"],
             f"layout manifest content hashes to {layout_sha}, records {lm['manifest_sha256']}")
    _require(layout_sha == cfg.LAYOUT_MANIFEST_SHA256,
             f"layout manifest {layout_sha} != frozen {cfg.LAYOUT_MANIFEST_SHA256}")
    _require(dm["manifests"]["layout_manifest_sha256"] == layout_sha,
             "dataset manifest references a different layout manifest")

    layouts = lm["content"]["layouts"]
    discovery_ids = sorted(L["layout_id"] for L in layouts if L["split"] == "discovery")
    held_out_ids = sorted(L["layout_id"] for L in layouts if L["split"] == "held_out")
    _require(len(layouts) == cfg.EXPECTED_TOTAL_LAYOUTS,
             f"expected {cfg.EXPECTED_TOTAL_LAYOUTS} registered layouts, got {len(layouts)}")
    _require(len(discovery_ids) == cfg.EXPECTED_DISCOVERY_LAYOUTS,
             f"expected {cfg.EXPECTED_DISCOVERY_LAYOUTS} discovery layouts")
    _require(len(held_out_ids) == cfg.EXPECTED_HELD_OUT_LAYOUTS,
             f"expected {cfg.EXPECTED_HELD_OUT_LAYOUTS} held-out layouts")
    _require(not (set(discovery_ids) & set(held_out_ids)), "layout partitions overlap")
    _require(discovery_ids == sorted(dm["discovery_layout_ids"]),
             "dataset manifest discovery ids disagree with the verified layout manifest")
    _require(held_out_ids == sorted(dm["held_out_layout_ids"]),
             "dataset manifest held-out ids disagree with the verified layout manifest")

    # --- morphology manifests: rebuilt from the authoritative config, not read back ----
    rebuilt = {
        "primary": build_morphology_manifest(MorphologyConfig(interocular_ratio=0.5)),
        "duplicated": build_morphology_manifest(
            MorphologyConfig(interocular_ratio=0.0, eye_placement="colocated")),
    }
    for k, m in rebuilt.items():
        verify_manifest(m)
    _require(rebuilt["primary"]["manifest_sha256"] == cfg.PRIMARY_MORPHOLOGY_MANIFEST_SHA256,
             "rebuilt primary morphology manifest hash != frozen value")
    _require(
        rebuilt["duplicated"]["manifest_sha256"] == cfg.DUPLICATED_MORPHOLOGY_MANIFEST_SHA256,
        "rebuilt duplicated morphology manifest hash != frozen value")

    committed = _load_json(os.path.join(manifests_dir, "morphology_manifest.json"))
    verify_manifest(committed)
    _require(committed["manifest_sha256"] == cfg.PRIMARY_MORPHOLOGY_MANIFEST_SHA256,
             "committed morphology_manifest.json is not the frozen primary morphology")

    # --- encoder / pipeline / policy manifests: rebuilt and compared -------------------
    enc_manifest = build_encoder_manifest(revision=dm["environment"].get("revision"))
    pipe_manifest = build_perception_pipeline_manifest(
        latent_storage_dtype=dm["config"]["latent_dtype"])
    _require(enc_manifest["manifest_sha256"] == dm["manifests"]["encoder_manifest_sha256"],
             "rebuilt encoder manifest hash != recorded value")
    _require(pipe_manifest["manifest_sha256"]
             == dm["manifests"]["perception_pipeline_manifest_sha256"],
             "rebuilt perception-pipeline manifest hash != recorded value")
    _require(policy_manifest_hash() == dm["manifests"]["policy_manifest_hash"],
             "rebuilt policy manifest hash != recorded value")

    # --- per-arm payload / provenance artifacts ---------------------------------------
    arms_by_name = {a["name"]: a for a in dm["arms"]}
    _require(set(arms_by_name) == {arm for _, arm in cfg.CONDITIONS},
             f"unexpected arm set in dataset manifest: {sorted(arms_by_name)}")

    artifacts: Dict[str, Any] = {}
    for condition_id, arm_name in cfg.CONDITIONS:
        arm = arms_by_name[arm_name]
        payload_path = os.path.join(dataset_dir, arm["payload"])
        prov_path = os.path.join(dataset_dir, arm["provenance"])
        _require(os.path.isfile(payload_path), f"missing {payload_path}")
        _require(os.path.isfile(prov_path), f"missing {prov_path}")
        prov = _load_json(prov_path)
        _require(prov["arm"] == arm_name, "provenance arm name mismatch")
        _require(prov["n_transitions"] == cfg.EXPECTED_TRANSITIONS_PER_ARM,
                 f"{arm_name}: expected {cfg.EXPECTED_TRANSITIONS_PER_ARM} transitions")
        _require(len(prov["transitions"]) == cfg.EXPECTED_TRANSITIONS_PER_ARM,
                 f"{arm_name}: provenance record count mismatch")
        expected_morph = (cfg.PRIMARY_MORPHOLOGY_MANIFEST_SHA256 if condition_id == "primary"
                          else cfg.DUPLICATED_MORPHOLOGY_MANIFEST_SHA256)
        _require(prov["morphology_manifest_sha256"] == expected_morph,
                 f"{arm_name}: provenance morphology hash mismatch")
        _require(arm["morphology_manifest_sha256"] == expected_morph,
                 f"{arm_name}: dataset-manifest morphology hash mismatch")

        seen_layouts = {t["layout_id"] for t in prov["transitions"]}
        # The held-out check is first so a firewall breach is named as one, rather than
        # being reported under the broader non-discovery message.
        _require(not (seen_layouts & set(held_out_ids)),
                 f"{arm_name}: a HELD-OUT layout appears in emitted provenance")
        _require(seen_layouts <= set(discovery_ids),
                 f"{arm_name}: a non-discovery layout appears in emitted provenance")
        for t in prov["transitions"]:
            _require(t["layout_manifest_sha256"] == layout_sha,
                     f"{arm_name}: a transition references a different layout manifest")

        artifacts[condition_id] = {
            "arm_name": arm_name,
            "payload_file": arm["payload"],
            "payload_sha256": file_sha256(payload_path),
            "provenance_file": arm["provenance"],
            "provenance_sha256": file_sha256(prov_path),
            "morphology_manifest_sha256": expected_morph,
            "n_transitions": int(prov["n_transitions"]),
        }

    return {
        "dataset_dir": os.path.relpath(dataset_dir, os.path.dirname(_V0_2_ROOT)).replace("\\", "/"),
        "dataset_manifest_sha256": file_sha256(dataset_manifest_path),
        "layout_manifest_sha256": layout_sha,
        "layout_manifest_file_sha256": file_sha256(layout_manifest_path),
        "discovery_layout_ids": discovery_ids,
        "held_out_layout_ids": held_out_ids,
        "encoder_manifest_sha256": enc_manifest["manifest_sha256"],
        "encoder_param_sha256": dm["manifests"]["encoder_param_sha256"],
        "perception_pipeline_manifest_sha256": pipe_manifest["manifest_sha256"],
        "policy_manifest_hash": policy_manifest_hash(),
        "primary_morphology_manifest_sha256": cfg.PRIMARY_MORPHOLOGY_MANIFEST_SHA256,
        "duplicated_morphology_manifest_sha256": cfg.DUPLICATED_MORPHOLOGY_MANIFEST_SHA256,
        "arms": artifacts,
        "stage_a_source_commit": dm["provenance"]["source_commit"],
        "cross_arm_pairing_field": "provenance (layout_id, trajectory_id, step_index)",
    }


# ---------------------------------------------------------------------------
# Deterministic 6/2 discovery split (contract §5.2).
# ---------------------------------------------------------------------------

def split_digest(layout_id: str) -> str:
    """``SHA256("stage_b_discovery_split_v1|" + layout_id)``, lowercase hexadecimal."""
    return hashlib.sha256(
        f"{cfg.SPLIT_ALGORITHM}|{layout_id}".encode("utf-8")).hexdigest()


def compute_split(discovery_ids: Sequence[str]) -> Dict[str, Any]:
    """Assign 6 training and 2 validation layouts by ascending split digest (§5.2).

    Ties (impossible for SHA-256) break by ascending ``layout_id``. The split depends only on
    the layout IDs, so it is fixed before any metric exists and is shared by both arms and
    all seeds.
    """
    ids = list(discovery_ids)
    _require(len(ids) == cfg.EXPECTED_DISCOVERY_LAYOUTS,
             f"expected {cfg.EXPECTED_DISCOVERY_LAYOUTS} discovery ids, got {len(ids)}")
    ranked = sorted(((split_digest(lid), lid) for lid in ids), key=lambda r: (r[0], r[1]))
    train = [lid for _, lid in ranked[:cfg.SPLIT_N_TRAIN]]
    validation = [lid for _, lid in ranked[cfg.SPLIT_N_TRAIN:]]
    _require(len(validation) == cfg.SPLIT_N_VALIDATION, "validation partition size mismatch")
    _require(not (set(train) & set(validation)), "split partitions overlap")
    _require(sorted(train + validation) == sorted(ids), "split is not exhaustive")
    return {
        "algorithm": cfg.SPLIT_ALGORITHM,
        "rule": ("sha256('" + cfg.SPLIT_ALGORITHM + "|' + layout_id), ascending; "
                 "first 6 -> train, final 2 -> validation; ties by ascending layout_id"),
        "ranking": [{"rank": i, "layout_id": lid, "digest": d,
                     "assignment": "train" if i < cfg.SPLIT_N_TRAIN else "validation"}
                    for i, (d, lid) in enumerate(ranked)],
        "train_layout_ids": train,
        "validation_layout_ids": validation,
        "held_out_layout_ids_excluded": True,
    }


def build_split_manifest(verification: Dict[str, Any]) -> Dict[str, Any]:
    """Assemble the canonical ``stage_b_split_manifest.json`` object (``{content, sha}``)."""
    split = compute_split(verification["discovery_layout_ids"])
    content = {
        "schema": "stage_b_split_manifest",
        "schema_version": "stage-b-split-1.0",
        "experiment_id": cfg.EXPERIMENT_ID,
        "source_layout_manifest_sha256": verification["layout_manifest_sha256"],
        "discovery_layout_ids": verification["discovery_layout_ids"],
        "held_out_layout_ids": verification["held_out_layout_ids"],
        "held_out_use": "read for exclusion only; never loaded, encoded, or evaluated",
        "split": split,
        "shared_by": "both conditions and all training seeds",
    }
    return {"content": content, "manifest_sha256": sha256_of(content)}


# ---------------------------------------------------------------------------
# Loading (discovery only, canonical paired order).
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ConditionData:
    """One condition's discovery transitions in canonical paired order.

    ``z_lr_t`` / ``z_lr_t1`` are the ordered ``[left; right]`` concatenations -- the only
    model-facing arrays besides ``action``. ``layout_ids`` and ``pair_keys`` live outside the
    model path and exist solely to enforce layout separation and cross-arm pairing.
    """
    condition_id: str
    arm_name: str
    transition_id: np.ndarray
    z_lr_t: np.ndarray
    z_lr_t1: np.ndarray
    action: np.ndarray
    layout_ids: np.ndarray
    pair_keys: Tuple[Tuple[str, str, int], ...]

    def __len__(self) -> int:
        return int(self.z_lr_t.shape[0])

    def subset(self, layout_ids: Sequence[str]) -> "ConditionData":
        """Rows whose layout is in ``layout_ids`` (order preserved)."""
        wanted = set(layout_ids)
        mask = np.array([lid in wanted for lid in self.layout_ids], dtype=bool)
        idx = np.flatnonzero(mask)
        return ConditionData(
            condition_id=self.condition_id, arm_name=self.arm_name,
            transition_id=self.transition_id[idx],
            z_lr_t=self.z_lr_t[idx], z_lr_t1=self.z_lr_t1[idx], action=self.action[idx],
            layout_ids=self.layout_ids[idx],
            pair_keys=tuple(self.pair_keys[i] for i in idx),
        )


def load_condition(condition_id: str, verification: Dict[str, Any],
                   dataset_dir: str = DEFAULT_DATASET_DIR) -> ConditionData:
    """Load one condition's discovery transitions, in canonical paired order.

    Every row is checked against the verified discovery set BEFORE it enters the returned
    arrays; a held-out reference raises rather than being filtered away.
    """
    arm = verification["arms"][condition_id]
    discovery = set(verification["discovery_layout_ids"])
    held_out = set(verification["held_out_layout_ids"])

    prov = _load_json(os.path.join(dataset_dir, arm["provenance_file"]))["transitions"]
    with np.load(os.path.join(dataset_dir, arm["payload_file"]), allow_pickle=False) as z:
        payload = {k: z[k] for k in z.files}

    _require(set(payload) == {"transition_id", "z_L_t", "z_R_t", "action", "z_L_t1", "z_R_t1"},
             f"{condition_id}: payload carries unexpected fields {sorted(payload)}")
    _require(len(prov) == payload["transition_id"].shape[0],
             f"{condition_id}: provenance/payload row-count mismatch")

    pids = payload["transition_id"].tolist()
    _require([t["transition_id"] for t in prov] == pids,
             f"{condition_id}: provenance and payload transition ids are not order-exact")

    for t in prov:
        lid = t["layout_id"]
        _require(lid not in held_out,
                 f"{condition_id}: HELD-OUT layout {lid} reached the loader")
        _require(lid in discovery,
                 f"{condition_id}: non-discovery layout {lid} reached the loader")

    keys = [(t["layout_id"], t["trajectory_id"], int(t["step_index"])) for t in prov]
    _require(len(set(keys)) == len(keys), f"{condition_id}: duplicate pairing keys")
    order = sorted(range(len(keys)), key=lambda i: keys[i])
    idx = np.asarray(order, dtype=np.int64)

    z_lr_t = np.concatenate([payload["z_L_t"][idx], payload["z_R_t"][idx]], axis=1)
    z_lr_t1 = np.concatenate([payload["z_L_t1"][idx], payload["z_R_t1"][idx]], axis=1)
    _require(z_lr_t.shape[1] == cfg.BINOCULAR_LATENT_DIM,
             f"{condition_id}: concatenated width {z_lr_t.shape[1]} != "
             f"{cfg.BINOCULAR_LATENT_DIM}")

    return ConditionData(
        condition_id=condition_id, arm_name=arm["arm_name"],
        transition_id=payload["transition_id"][idx],
        z_lr_t=z_lr_t, z_lr_t1=z_lr_t1, action=payload["action"][idx],
        layout_ids=np.asarray([keys[i][0] for i in order], dtype=object),
        pair_keys=tuple(keys[i] for i in order),
    )


def assert_paired(a: ConditionData, b: ConditionData) -> Dict[str, Any]:
    """Assert two conditions are one-to-one matched and identically ordered (§9.6)."""
    _require(len(a) == len(b), "paired arms differ in transition count")
    _require(a.pair_keys == b.pair_keys, "paired arms differ in canonical pairing order")
    _require(np.array_equal(a.action, b.action), "paired arms differ in the action sequence")
    _require(np.array_equal(np.asarray(a.layout_ids), np.asarray(b.layout_ids)),
             "paired arms differ in layout assignment")
    return {"n_pairs": len(a), "pairing_key": "(layout_id, trajectory_id, step_index)",
            "actions_identical": True, "order_identical": True}


def verify_action_support(action: np.ndarray) -> Dict[str, Any]:
    """Confirm every stored action lies inside the frozen normalization support."""
    turn, fwd = np.asarray(action)[:, 0], np.asarray(action)[:, 1]
    ok = bool(np.all(np.abs(turn) <= cfg.TURN_SUPPORT + 1e-12)
              and np.all((fwd >= cfg.FORWARD_MIN - 1e-12) & (fwd <= cfg.FORWARD_MAX + 1e-12)))
    _require(ok, "a stored action lies outside the frozen normalization support")
    return {"turn_min": float(turn.min()), "turn_max": float(turn.max()),
            "forward_min": float(fwd.min()), "forward_max": float(fwd.max()),
            "within_frozen_support": ok}


def batch_index_stream(n: int, seed: int, n_steps: int, batch_size: int = cfg.BATCH_SIZE):
    """The v0.1 batch-index stream: ``randint`` with replacement from a seeded generator.

    Ported from v0.1 ``train_one_seed``. Because both arms share ``n`` and ``seed``, the two
    same-seed runs consume an identical index sequence -- deterministic paired minibatches.
    """
    import torch
    gen = torch.Generator().manual_seed(int(seed))
    for _ in range(int(n_steps)):
        yield torch.randint(0, int(n), (int(batch_size),), generator=gen)


__all__ = [
    "StageBIntegrityError", "DEFAULT_DATASET_DIR", "DEFAULT_MANIFESTS_DIR",
    "file_sha256", "verify_stage_a", "split_digest", "compute_split",
    "build_split_manifest", "ConditionData", "load_condition", "assert_paired",
    "verify_action_support", "batch_index_stream",
]
