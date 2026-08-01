"""Artifact schemas, evaluation, and the durable selection record (protocol §10.3, §11, §14).

Three things live here, in the order the protocol needs them.

**Evaluation.** :func:`evaluate_arm` computes, on the frozen validation bank, the exact
measurements the protocol lists in §11.2 — ``E_model``, ``E_copy``, ``E_shuffle``,
``E_no_action``, ``PSS``, ``ADI``, ``action_shuffle_ratio`` and MSE — using each arm's own
authoritative baselines and the executed v0.1 definitions from ``stage_b_model``. The three
families the protocol insists stay separate stay separate here too: the model-facing
**training loss** never appears, the **selection metric** is cosine only, and the
**reporting metrics** are the table above. No cross-version aggregate score is created
anywhere; nothing normalizes one arm by another arm's denominator.

**Selection.** :func:`select_checkpoint` runs *after* a complete run over the eligible grid
only (step 0 is an initialization diagnostic and is never eligible), lowest error wins, and
an exact tie resolves to the **earliest** eligible step — the v0.1 ``select_checkpoint``
semantics, ``err < best - 1e-15``. A run whose selected step is the final registered step is
flagged ``selection_boundary_censored``; that flag is a description of where the observed
minimum fell, never a competence or timing claim.

**Retention.** :func:`build_selection_record` emits the small, plain-JSON record that closes
the historical v0.1 artifact gap: the complete validation curve at every registered point,
the exposure at every checkpoint, the fixed-exposure metrics, the selected step, the
criterion and tie-break actually used, the completion or invalidation reason, the
boundary-censoring flag, the checkpoint SHA-256, every deterministic seed, and the arm
pairing metadata. It is designed to be tracked in Git and never to live only in an ignored
log. Smoke records carry ``kind = "non_scientific_smoke"`` and the conspicuous marker, and
are refused by :func:`assert_formal_index_clean`.
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional, Sequence

import numpy as np
import torch

from seed_world import online_arms as A
from seed_world import online_config as cfg
from seed_world import stage_b_model as M
from seed_world.provenance import sha256_of

# ---------------------------------------------------------------------------
# Evaluation on the frozen validation bank.
# ---------------------------------------------------------------------------

def to_tensor(x) -> torch.Tensor:
    """float32 tensor conversion — the single conversion point, as in v0.1/Stage B."""
    return torch.as_tensor(np.asarray(x, dtype=np.float32))


_t = to_tensor


def validation_error(arm: A.OnlineArm, model: torch.nn.Module,
                     z_t: np.ndarray, action: np.ndarray, z_t1: np.ndarray) -> float:
    """The arm's authoritative SELECTION metric: cosine only, never the training loss."""
    model.eval()
    with torch.no_grad():
        pred = model(_t(z_t), _t(action))
        err = arm.selection_error(pred, _t(z_t1))
    model.train()
    return float(err)


def evaluate_arm(arm: A.OnlineArm, model: torch.nn.Module, bank: Dict[str, Any], *,
                 replicate: int, layout_ids: Optional[Sequence[str]] = None
                 ) -> List[Dict[str, Any]]:
    """Per-validation-layout measurements for one (arm, replicate) at one checkpoint."""
    z_t, action, z_t1 = bank["z_t"], bank["action"], bank["z_t1"]
    layouts = np.asarray(bank["layout_id"])
    ids = list(layout_ids) if layout_ids is not None else sorted(set(layouts.tolist()))

    model.eval()
    cells: List[Dict[str, Any]] = []
    for lid in ids:
        mask = layouts == lid
        n = int(mask.sum())
        if n == 0:
            continue
        zt, ac, zn = z_t[mask], action[mask], z_t1[mask]
        perm, perm_record = M.action_shuffle_permutation(arm.arm_id, replicate, lid, n)
        with torch.no_grad():
            pred = model(_t(zt), _t(ac)).cpu().numpy()
            pred_shuf = model(_t(zt), _t(np.asarray(ac)[perm])).cpu().numpy()
            pred_none = model(_t(zt), torch.zeros((n, 2))).cpu().numpy()

        e_model = M.nanmean(arm.cosine_error_np(pred, zn))
        e_copy = M.nanmean(arm.cosine_error_np(zt, zn))
        e_shuffle = M.nanmean(arm.cosine_error_np(pred_shuf, zn))
        e_none = M.nanmean(arm.cosine_error_np(pred_none, zn))
        cells.append({
            "arm": arm.arm_id, "replicate": int(replicate), "layout_id": lid,
            "n_transitions": n,
            "E_model": e_model, "E_copy": e_copy, "E_shuffle": e_shuffle,
            "E_no_action": e_none,
            "PSS": M.pss(e_model, e_copy),
            "ADI": M.adi(e_model, e_shuffle),
            "action_shuffle_ratio": (e_shuffle / e_model) if e_model > 0 else float("nan"),
            "MSE": M.nanmean(arm.mse_np(pred, zn)),
            "action_shuffle": perm_record,
            "all_finite": bool(np.isfinite(pred).all() and np.isfinite(pred_shuf).all()
                               and np.isfinite(pred_none).all()),
        })
    model.train()
    return cells


def aggregate_cells(cells: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """Equal-weight descriptive aggregate over validation layouts (protocol §11.6).

    Within one arm only. No p-values, no significance threshold, no cross-arm score.
    """
    keys = ("E_model", "E_copy", "E_shuffle", "E_no_action", "PSS", "ADI", "MSE",
            "action_shuffle_ratio")
    if not cells:
        return {k: float("nan") for k in keys}
    out = {k: M.nanmean([c[k] for c in cells]) for k in keys}
    pss = [c["PSS"] for c in cells]
    out.update({"n_units": len(cells),
                "PSS_min": float(np.nanmin(pss)), "PSS_max": float(np.nanmax(pss)),
                "PSS_range": float(np.nanmax(pss) - np.nanmin(pss)),
                "note": ("equal weight across validation layouts; descriptive only; never "
                         "compared across arms as if commensurable (protocol §11.3)")})
    return out


# ---------------------------------------------------------------------------
# Selection (after the complete run).
# ---------------------------------------------------------------------------

def select_checkpoint(curve: Sequence[Sequence[float]], eligible: Sequence[int],
                      *, final_step: int) -> Dict[str, Any]:
    """Select from the ELIGIBLE grid only; ties -> earliest; flag boundary censoring."""
    points = [(int(s), float(e)) for s, e in curve if int(s) in set(eligible)]
    if not points:
        raise ValueError("no eligible validation points to select from")
    best_step, best_err = points[0]
    for step, err in points:
        if err < best_err - cfg.SELECTION_TIE_EPS:
            best_step, best_err = step, err
    return {
        "selected_step": int(best_step),
        "selected_error": float(best_err),
        "criterion": cfg.SELECTION_RULE,
        "tie_break": "earliest eligible step",
        "tie_epsilon": cfg.SELECTION_TIE_EPS,
        "eligible_steps": list(eligible),
        "step_0_eligible": False,
        "step_0_role": cfg.STEP0_ROLE,
        "selection_boundary_censored": bool(int(best_step) == int(final_step)),
        "boundary_step": int(final_step),
        "boundary_note": ("the best observed checkpoint lies at the registered boundary, so "
                          "the curve could not be bracketed on its right within this "
                          "allocation; this is NOT a competence or timing claim (§10.4)"),
    }


# ---------------------------------------------------------------------------
# The durable selection record (protocol §14).
# ---------------------------------------------------------------------------

SELECTION_RECORD_SCHEMA: str = "online_selection_record"
SELECTION_RECORD_VERSION: str = "online-selection-record-1.0"


def build_selection_record(*, arm: A.OnlineArm, replicate: int, mode: str,
                           validation_curve: Sequence[Sequence[float]],
                           exposure_at_checkpoint: Dict[str, Dict[str, Any]],
                           fixed_exposure_metrics: Dict[str, Any],
                           selection: Dict[str, Any],
                           run_status: str, status_reason: str,
                           checkpoint_sha256: str,
                           initial_state_sha256: str,
                           seeds: Dict[str, Any],
                           pairing: Dict[str, Any],
                           hashes: Dict[str, Any],
                           exposure_report: Dict[str, Any],
                           timings: Dict[str, Any]) -> Dict[str, Any]:
    """Assemble the small authoritative record that establishes model selection."""
    is_smoke = mode != cfg.MODE_FORMAL
    content: Dict[str, Any] = {
        "schema": SELECTION_RECORD_SCHEMA,
        "schema_version": SELECTION_RECORD_VERSION,
        "kind": cfg.SMOKE_RECORD_KIND if is_smoke else "formal",
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "mode": mode,
        "arm": arm.arm_id,
        "arm_record": arm.record(),
        "replicate": int(replicate),
        "model_seed": int(replicate),
        "validation_curve": [[int(s), float(e)] for s, e in validation_curve],
        "n_validation_points": len(validation_curve),
        "exposure_at_checkpoint": exposure_at_checkpoint,
        "fixed_exposure_metrics": fixed_exposure_metrics,
        "selection": selection,
        "selected_step": selection["selected_step"],
        "selection_boundary_censored": selection["selection_boundary_censored"],
        "run_status": run_status,
        "status_reason": status_reason,
        "early_stopping": "none — the protocol defines no early, plateau, or success stop",
        "checkpoint_sha256": checkpoint_sha256,
        "initial_state_sha256": initial_state_sha256,
        "seeds": seeds,
        "pairing": pairing,
        "hashes": hashes,
        "exposure": exposure_report,
        "timings": timings,
    }
    if is_smoke:
        content["marker"] = cfg.SMOKE_MARKER
        content["warning"] = ("engineering validation only; these values have no scientific "
                              "meaning and must never be aggregated or compared across arms")
    return {"content": content, "record_sha256": sha256_of(content)}


def assert_formal_index_clean(index: Dict[str, Any]) -> None:
    """Refuse a formal result index that contains any smoke record.

    A run entry emitted by :func:`build_selection_record` nests its fields under ``content``;
    a bare mapping is also accepted so a hand-built index can be checked. Both shapes are
    read, because reading only the outer level would silently pass every real record.
    """
    for entry in index.get("runs", []):
        fields = entry.get("content", entry) if isinstance(entry, dict) else {}
        kind = fields.get("kind")
        mode = fields.get("mode", index.get("mode"))
        if kind == cfg.SMOKE_RECORD_KIND or kind != "formal" or mode != cfg.MODE_FORMAL:
            raise RuntimeError(
                f"smoke or non-formal record {fields.get('arm')}/{fields.get('replicate')} "
                f"(kind={kind!r}, mode={mode!r}) found in a formal result index; "
                "smoke results are never aggregated")


# ---------------------------------------------------------------------------
# Deterministic serialization.
# ---------------------------------------------------------------------------

def write_json(path: str, obj: Any) -> str:
    """Write deterministically: sorted keys, LF newlines, stable float repr."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(obj, fh, indent=1, sort_keys=True)
        fh.write("\n")
    return path


def file_sha256(path: str) -> str:
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def build_artifact_registry(out_dir: str, *, root_label: str,
                            skip: Sequence[str] = ()) -> Dict[str, Any]:
    """SHA-256 registry of every emitted artifact (the Stage B idiom)."""
    entries = []
    for root, _dirs, files in os.walk(out_dir):
        for fn in sorted(files):
            if fn in skip:
                continue
            p = os.path.join(root, fn)
            entries.append({"path": os.path.relpath(p, out_dir).replace("\\", "/"),
                            "sha256": file_sha256(p), "bytes": os.path.getsize(p)})
    entries.sort(key=lambda e: e["path"])
    return {"schema": "online_artifact_registry",
            "schema_version": "online-artifact-registry-1.0",
            "experiment_id": cfg.EXPERIMENT_ID, "root": root_label,
            "artifacts": entries, "n_artifacts": len(entries)}


# ---------------------------------------------------------------------------
# The god's-eye sidecar (never model-facing).
# ---------------------------------------------------------------------------

MODEL_FACING_FIELDS = ("z_t", "action", "z_t1")

#: Fields that must NEVER appear in a model-facing array or tensor (protocol §13.1).
GODS_EYE_FIELDS = (
    "pose_t", "pose_t1", "heading_t", "heading_t1", "layout_id", "layout_role",
    "stream_id", "stream_timestep", "collision", "sliding",
    "realized_translation", "realized_rotation", "attempted_translation",
    "attempted_rotation", "cumulative_attempted_distance", "cumulative_realized_distance",
    "paired_command_id", "realized_transition_id", "namespace", "replicate", "arm",
)


def write_sidecar(path: str, diagnostics: Sequence[Dict[str, Any]]) -> str:
    """Write the god's-eye diagnostic sidecar as compressed float32/str arrays.

    A separate file by construction: the training path never opens it, and
    :func:`load_sidecar` returns plain dicts with no model-facing array in them.
    """
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    if not diagnostics:
        np.savez_compressed(path)
        return path
    cols: Dict[str, Any] = {}
    for key in diagnostics[0]:
        vals = [d[key] for d in diagnostics]
        if key in ("pose_t", "pose_t1"):
            cols[key] = np.asarray(vals, dtype=np.float64)
        elif isinstance(vals[0], bool):
            cols[key] = np.asarray(vals, dtype=bool)
        elif isinstance(vals[0], (int, float)) and not isinstance(vals[0], bool):
            cols[key] = np.asarray(vals, dtype=np.float64)
        else:
            cols[key] = np.asarray([("" if v is None else str(v)) for v in vals])
    for k in MODEL_FACING_FIELDS:
        if k in cols:
            raise RuntimeError(f"model-facing field {k!r} must not enter the sidecar")
    np.savez_compressed(path, **cols)
    return path


def load_sidecar(path: str) -> Dict[str, np.ndarray]:
    """Load a sidecar. Deliberately returns no model-facing array and no model API."""
    with np.load(path, allow_pickle=False) as z:
        data = {k: z[k] for k in z.files}
    for k in MODEL_FACING_FIELDS:
        if k in data:
            raise RuntimeError(f"sidecar unexpectedly contains model-facing field {k!r}")
    return data


__all__ = [
    "to_tensor", "validation_error", "evaluate_arm", "aggregate_cells", "select_checkpoint",
    "SELECTION_RECORD_SCHEMA", "SELECTION_RECORD_VERSION", "build_selection_record",
    "assert_formal_index_clean", "write_json", "file_sha256", "build_artifact_registry",
    "MODEL_FACING_FIELDS", "GODS_EYE_FIELDS", "write_sidecar", "load_sidecar",
]
