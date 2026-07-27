"""Stage B — freeze and execution of the first look (contract §7, §8, §9, §10).

Two entry points, deliberately separate so the freeze cannot reference its own results:

* :func:`freeze` writes ``stage_b_split_manifest.json`` and
  ``stage_b_experiment_manifest.json`` from verified Stage A state alone. It produces no
  training or validation metric.
* :func:`run` re-verifies everything, loads the frozen manifests, trains the six models
  (2 conditions x 3 paired seeds), evaluates the two discovery-validation layouts, and emits
  the metrics artifact, checkpoints, logs, artifact registry, and report inputs.

Everything the model sees is ``(z_L_t, z_R_t, action_t)``. Layout ids, poses, trajectory
ids, pair keys, and morphology metadata are carried alongside for integrity enforcement only
and never reach a tensor that enters the network (contract §9.8).

Memory note: v0.1 retained every periodic checkpoint in memory and argmin-ed at the end.
Stage B keeps only the best-so-far state under the identical strict-improvement rule
(``err < best - 1e-15``, ties -> earliest), which selects the same checkpoint while holding
one state dict instead of up to a hundred.
"""

from __future__ import annotations

import json
import os
import platform
import sys
import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import torch

from seed_world import stage_b_config as cfg
from seed_world import stage_b_data as D
from seed_world import stage_b_model as M
from seed_world.provenance import sha256_of

_V0_2_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_REPO_ROOT = os.path.dirname(_V0_2_ROOT)
DEFAULT_OUT_DIR = os.path.join(_V0_2_ROOT, "experiments", cfg.EXPERIMENT_ID)
DEFAULT_CONTRACT = os.path.join(_REPO_ROOT, "docs", "V0_2_STAGE_B_CONTRACT.md")

SPLIT_MANIFEST_NAME = "stage_b_split_manifest.json"
EXPERIMENT_MANIFEST_NAME = "stage_b_experiment_manifest.json"
METRICS_NAME = "stage_b_metrics.json"
REGISTRY_NAME = "stage_b_artifact_registry.json"


# ---------------------------------------------------------------------------
# Environment + IO helpers.
# ---------------------------------------------------------------------------

def environment_record() -> Dict[str, Any]:
    """Software / hardware environment (contract §10)."""
    return {
        "python_version": sys.version.split()[0],
        "torch_version": torch.__version__,
        "numpy_version": np.__version__,
        "platform": platform.platform(),
        "processor": platform.processor(),
        "machine": platform.machine(),
        "cpu_count": os.cpu_count(),
        "torch_num_threads": torch.get_num_threads(),
        "cuda_available": bool(torch.cuda.is_available()),
        "device": "cpu",
    }


def deterministic_settings() -> Dict[str, Any]:
    """The deterministic-execution settings this run pins (contract §10, §9.12)."""
    return {
        "parameter_init": "torch.manual_seed(seed) immediately before model construction",
        "batch_sampling": ("torch.randint with a torch.Generator seeded by the training "
                           "seed; identical stream for both arms at the same seed"),
        "action_shuffle": cfg.ACTION_SHUFFLE_ALGORITHM,
        "split": cfg.SPLIT_ALGORITHM,
        "torch_num_threads_pinned": cfg.TORCH_NUM_THREADS,
        "device": "cpu",
        "cudnn": "not applicable (CPU)",
        "reproducibility_tolerance": cfg.REPRODUCIBILITY_TOLERANCE,
    }


def _write_json(path: str, obj: Any) -> str:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=1)
    return path


def _tensor(x) -> torch.Tensor:
    return torch.as_tensor(np.asarray(x, dtype=np.float32))


def _pin_threads() -> None:
    torch.set_num_threads(cfg.TORCH_NUM_THREADS)


# ---------------------------------------------------------------------------
# Freeze (no training, no validation metric).
# ---------------------------------------------------------------------------

def freeze(out_dir: str = DEFAULT_OUT_DIR, *, contract_path: str = DEFAULT_CONTRACT,
           source_commit: str = "UNRECORDED", timestamp: str = "UNRECORDED",
           dataset_dir: str = D.DEFAULT_DATASET_DIR) -> Dict[str, Any]:
    """Write the split and experiment manifests. Produces no training/validation metric."""
    _pin_threads()
    verification = D.verify_stage_a(dataset_dir=dataset_dir)
    split_manifest = D.build_split_manifest(verification)
    split = split_manifest["content"]["split"]

    # Capacity/architecture facts are structural, not results: safe to record pre-run.
    probe = M.build_model(0)
    n_params = M.parameter_count(probe)

    content = {
        "schema": "stage_b_experiment_manifest",
        "schema_version": "stage-b-experiment-1.0",
        "experiment_id": cfg.EXPERIMENT_ID,
        "contract": {
            "path": "docs/V0_2_STAGE_B_CONTRACT.md",
            "sha256": D.file_sha256(contract_path),
        },
        "source_commit": source_commit,
        "stage_a": verification,
        "split": {
            "split_manifest_sha256": split_manifest["manifest_sha256"],
            "algorithm": split["algorithm"],
            "train_layout_ids": split["train_layout_ids"],
            "validation_layout_ids": split["validation_layout_ids"],
            "held_out_layout_ids": verification["held_out_layout_ids"],
            "held_out_opened": False,
        },
        "conditions": [
            {"condition_id": cid, "stage_a_arm_name": arm,
             "morphology_manifest_sha256": verification["arms"][cid][
                 "morphology_manifest_sha256"]}
            for cid, arm in cfg.CONDITIONS
        ],
        "inherited_from_executable_v0_1": cfg.inherited_settings(),
        "authorized_adaptation": {
            "latent_width": f"{cfg.LATENT_DIM_PER_EYE} -> {cfg.BINOCULAR_LATENT_DIM}",
            "residual_width": f"{cfg.LATENT_DIM_PER_EYE} -> {cfg.BINOCULAR_LATENT_DIM}",
            "action_width": "unchanged (2)",
            "input_order": "[z_L_t ; z_R_t ; a_t]",
            "fusion_mechanism": ("the first learned affine layer over the ordered "
                                 "concatenation; nothing else"),
            "hidden_topology": "inherited unchanged",
        },
        "loss": cfg.loss_definition(),
        "metrics": {
            "E_model": "equal-eye mean cosine distance to the actual next latent",
            "E_copy": "equal-eye mean cosine distance from z_t to z_t1 (copy-last)",
            "E_shuffle": "E_model recomputed with deterministically permuted action rows",
            "PSS": "1 - E_model / E_copy",
            "ADI": "1 - E_model / E_shuffle  (executed v0.1 definition)",
            "secondary": "per-eye and equal-eye mean latent MSE",
        },
        "seeds": list(cfg.STAGE_B_SEEDS),
        "parameter_count_per_model": n_params,
        "capacity_matched": True,
        "deterministic_settings": deterministic_settings(),
        "environment": environment_record(),
        "freeze_timestamp": timestamp,
    }
    experiment_manifest = {"content": content, "manifest_sha256": sha256_of(content)}

    os.makedirs(out_dir, exist_ok=True)
    _write_json(os.path.join(out_dir, SPLIT_MANIFEST_NAME), split_manifest)
    _write_json(os.path.join(out_dir, EXPERIMENT_MANIFEST_NAME), experiment_manifest)
    return {"split_manifest": split_manifest, "experiment_manifest": experiment_manifest}


# ---------------------------------------------------------------------------
# Training.
# ---------------------------------------------------------------------------

def _validation_cosine(model: M.BinocularResidualActionForwardModel,
                       z_lr_t: torch.Tensor, action: torch.Tensor,
                       z_lr_t1: torch.Tensor) -> float:
    """Equal-eye mean validation COSINE error -- the selection/plateau metric (§7.4)."""
    model.eval()
    with torch.no_grad():
        pred = model(z_lr_t, action)
        err = float(M.binocular_cosine_error(pred, z_lr_t1).item())
    model.train()
    return err


def train_one(condition_id: str, seed: int, train: D.ConditionData, val: D.ConditionData,
              *, max_steps: int = cfg.MAX_OPTIMIZER_STEPS,
              val_interval: int = cfg.VALIDATION_INTERVAL_STEPS,
              batch_size: int = cfg.BATCH_SIZE,
              validation_steps: Optional[Sequence[int]] = None,
              stop_on_plateau: bool = True,
              state_hash_steps: Sequence[int] = ()) -> Dict[str, Any]:
    """Train one (condition, seed) run under the frozen protocol.

    The three optional parameters exist for `stage_b_first_look_v2`, whose ONLY authorized
    change is the validation cadence. Their defaults reproduce the v1 path exactly:

    ``validation_steps``
        Explicit set of steps at which to validate. ``None`` (default) keeps v1's
        ``step % val_interval == 0``. Step 0 is never in this set: it is the pre-loop
        untrained diagnostic and is not eligible for trained-checkpoint selection.
    ``stop_on_plateau``
        ``True`` (default) applies the inherited plateau rule to the running validation
        history and breaks, exactly as v1. ``False`` runs the full ``max_steps`` budget and
        leaves the plateau determination to the caller -- required by v2, because the
        inherited rule counts *evaluations* rather than steps and is therefore
        cadence-dependent (see ``docs/V0_2_STAGE_B_V2_PROTOCOL.md`` §5).
    ``state_hash_steps``
        Steps at which to record ``state_dict_sha256``, enabling bit-level weight-trajectory
        parity checks against v1. Purely observational.

    None of these consume randomness or touch the optimizer, so the training trajectory is
    identical for any choice of them.
    """
    _pin_threads()
    t0 = time.time()
    model = M.build_model(seed)
    init_sha = M.state_dict_sha256(model.state_dict())
    opt = torch.optim.AdamW(model.parameters(), lr=cfg.LEARNING_RATE,
                            weight_decay=cfg.WEIGHT_DECAY)

    zt = _tensor(train.z_lr_t); zn = _tensor(train.z_lr_t1); ac = _tensor(train.action)
    vzt = _tensor(val.z_lr_t); vzn = _tensor(val.z_lr_t1); vac = _tensor(val.action)
    n = zt.shape[0]

    # Untrained residual diagnostic (contract pre-freeze correction 4): where the model
    # actually starts relative to copy-last, before any optimizer step.
    untrained_err = _validation_cosine(model, vzt, vac, vzn)
    with torch.no_grad():
        delta0 = model.trunk(torch.cat(
            [vzt[:1], model.action_encoder(M.normalize_action(vac[:1]))], dim=-1))
    untrained = {
        "validation_cosine_error_untrained": untrained_err,
        "initial_delta_abs_mean": float(delta0.abs().mean().item()),
        "initial_delta_rms": float((delta0 ** 2).mean().sqrt().item()),
        "z_t_abs_mean": float(vzt[:1].abs().mean().item()),
    }

    gen = torch.Generator().manual_seed(int(seed))
    batch_hasher_rows: List[np.ndarray] = []
    val_steps = None if validation_steps is None else frozenset(int(s) for s in validation_steps)
    hash_steps = frozenset(int(s) for s in state_hash_steps)
    state_hashes: Dict[str, str] = {}

    val_history: List[Tuple[int, float]] = []
    train_loss_history: List[Tuple[int, float]] = []
    best_state: Optional[Dict[str, torch.Tensor]] = None
    best_err = float("inf")
    best_step = 0
    plateaued = False
    step = 0
    last_loss = float("nan")

    while step < max_steps:
        idx = torch.randint(0, n, (batch_size,), generator=gen)
        if len(batch_hasher_rows) < 100:
            batch_hasher_rows.append(idx.numpy().astype(np.int64))
        pred = model(zt[idx], ac[idx])
        loss = M.binocular_loss(pred, zn[idx])
        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), cfg.GRAD_CLIP_NORM)
        opt.step()
        step += 1
        last_loss = float(loss.detach().item())
        if step in hash_steps:
            state_hashes[str(step)] = M.state_dict_sha256(model.state_dict())
        do_validate = (step % val_interval == 0) if val_steps is None else (step in val_steps)
        if do_validate:
            err = _validation_cosine(model, vzt, vac, vzn)
            val_history.append((step, err))
            train_loss_history.append((step, last_loss))
            if err < best_err - 1e-15:          # v0.1 select_checkpoint, ties -> earliest
                best_err = err
                best_step = step
                best_state = {k: v.detach().clone() for k, v in model.state_dict().items()}
            if stop_on_plateau and M.is_plateaued([e for _, e in val_history]):
                plateaued = True
                break

    if best_state is None:                      # (tiny-config safety) always keep one
        err = _validation_cosine(model, vzt, vac, vzn)
        val_history.append((step, err))
        train_loss_history.append((step, last_loss))
        best_err, best_step = err, step
        best_state = {k: v.detach().clone() for k, v in model.state_dict().items()}

    import hashlib
    batch_sha = hashlib.sha256(
        np.concatenate(batch_hasher_rows).tobytes()).hexdigest() if batch_hasher_rows else ""

    run_status = "ok" if plateaued else "optimization_unresolved"
    return {
        "condition_id": condition_id,
        "seed": int(seed),
        "run_status": run_status,
        "stopping_reason": ("plateau_rule_satisfied" if plateaued
                            else "max_optimizer_steps_reached_without_plateau"),
        "plateaued": bool(plateaued),
        "total_steps": int(step),
        "selected_step": int(best_step),
        "best_validation_cosine_error": float(best_err),
        "val_history": [[int(s), float(e)] for s, e in val_history],
        "train_loss_history": [[int(s), float(e)] for s, e in train_loss_history],
        "initial_state_sha256": init_sha,
        "checkpoint_sha256": M.state_dict_sha256(best_state),
        "batch_order_sha256_first_100": batch_sha,
        "state_hashes": state_hashes,
        "untrained_residual_diagnostic": untrained,
        "wall_clock_seconds": round(time.time() - t0, 3),
        "best_state": best_state,
    }


# ---------------------------------------------------------------------------
# Evaluation.
# ---------------------------------------------------------------------------

def evaluate_layout(model: M.BinocularResidualActionForwardModel, data: D.ConditionData,
                    condition_id: str, seed: int, layout_id: str) -> Dict[str, Any]:
    """All Stage B measurements for one (condition, seed, validation layout)."""
    sub = data.subset([layout_id])
    n = len(sub)
    zt = _tensor(sub.z_lr_t); ac = _tensor(sub.action)
    perm, perm_record = M.action_shuffle_permutation(condition_id, seed, layout_id, n)
    ac_shuf = _tensor(np.asarray(sub.action)[perm])

    model.eval()
    with torch.no_grad():
        pred = model(zt, ac).cpu().numpy()
        pred_shuf = model(zt, ac_shuf).cpu().numpy()

    cl, cr = M.per_eye_cosine(pred, sub.z_lr_t1)
    sl, sr = M.per_eye_cosine(pred_shuf, sub.z_lr_t1)
    kl, kr = M.per_eye_cosine(sub.z_lr_t, sub.z_lr_t1)          # copy-last
    ml, mr = M.per_eye_mse(pred, sub.z_lr_t1)

    e_model_l, e_model_r = M.nanmean(cl), M.nanmean(cr)
    e_copy_l, e_copy_r = M.nanmean(kl), M.nanmean(kr)
    e_shuf_l, e_shuf_r = M.nanmean(sl), M.nanmean(sr)
    e_model = 0.5 * (e_model_l + e_model_r)
    e_copy = 0.5 * (e_copy_l + e_copy_r)
    e_shuffle = 0.5 * (e_shuf_l + e_shuf_r)

    return {
        "condition_id": condition_id,
        "seed": int(seed),
        "layout_id": layout_id,
        "n_transitions": int(n),
        "E_model": e_model,
        "E_model_left": e_model_l,
        "E_model_right": e_model_r,
        "E_copy": e_copy,
        "E_copy_left": e_copy_l,
        "E_copy_right": e_copy_r,
        "PSS": M.pss(e_model, e_copy),
        "E_shuffle": e_shuffle,
        "E_shuffle_left": e_shuf_l,
        "E_shuffle_right": e_shuf_r,
        "ADI": M.adi(e_model, e_shuffle),
        "MSE": 0.5 * (M.nanmean(ml) + M.nanmean(mr)),
        "MSE_left": M.nanmean(ml),
        "MSE_right": M.nanmean(mr),
        "action_shuffle": perm_record,
        "all_finite": bool(np.all(np.isfinite(pred)) and np.all(np.isfinite(pred_shuf))),
    }


# ---------------------------------------------------------------------------
# Aggregation.
# ---------------------------------------------------------------------------

def _agg(rows: Sequence[Dict[str, Any]], key: str) -> float:
    return M.nanmean([r[key] for r in rows])


def aggregate(cells: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """Equal-weight descriptive aggregates (contract §8.6). No p-values, no thresholds."""
    out: Dict[str, Any] = {"per_condition": {}, "paired_contrasts": []}
    seeds = sorted({c["seed"] for c in cells})
    out["seeds"] = seeds
    for cid, _ in cfg.CONDITIONS:
        cc = [c for c in cells if c["condition_id"] == cid]
        if not cc:
            continue
        per_seed = {}
        for s in seeds:
            rows = [c for c in cc if c["seed"] == s]
            per_seed[str(s)] = {k: _agg(rows, k) for k in
                                ("E_model", "E_copy", "PSS", "E_shuffle", "ADI", "MSE")}
        overall = {k: M.nanmean([per_seed[str(s)][k] for s in seeds])
                   for k in ("E_model", "E_copy", "PSS", "E_shuffle", "ADI", "MSE")}
        pss_units = [c["PSS"] for c in cc]
        adi_units = [c["ADI"] for c in cc]
        out["per_condition"][cid] = {
            "per_seed_equal_layout_weight": per_seed,
            "overall_equal_weight": overall,
            "PSS_min": float(np.nanmin(pss_units)), "PSS_max": float(np.nanmax(pss_units)),
            "PSS_range": float(np.nanmax(pss_units) - np.nanmin(pss_units)),
            "ADI_min": float(np.nanmin(adi_units)), "ADI_max": float(np.nanmax(adi_units)),
            "ADI_range": float(np.nanmax(adi_units) - np.nanmin(adi_units)),
            "n_units": len(cc),
        }

    by_key = {(c["condition_id"], c["seed"], c["layout_id"]): c for c in cells}
    for s in seeds:
        for lid in sorted({c["layout_id"] for c in cells}):
            p = by_key.get(("primary", s, lid))
            d = by_key.get(("duplicated", s, lid))
            if p and d:
                out["paired_contrasts"].append({
                    "seed": int(s), "layout_id": lid,
                    "delta_E_model": p["E_model"] - d["E_model"],
                    "delta_PSS": p["PSS"] - d["PSS"],
                    "delta_ADI": p["ADI"] - d["ADI"],
                    "E_copy_primary": p["E_copy"], "E_copy_duplicated": d["E_copy"],
                    "E_model_primary": p["E_model"], "E_model_duplicated": d["E_model"],
                })
    dc = out["paired_contrasts"]
    out["paired_contrast_summary"] = {
        "mean_delta_E_model": M.nanmean([r["delta_E_model"] for r in dc]),
        "mean_delta_PSS": M.nanmean([r["delta_PSS"] for r in dc]),
        "mean_delta_ADI": M.nanmean([r["delta_ADI"] for r in dc]),
        "n_units_primary_lower_error": int(sum(1 for r in dc if r["delta_E_model"] < 0)),
        "n_units": len(dc),
        "note": ("descriptive only; the six units are not independent replicates and no "
                 "significance threshold is applied"),
    }
    return out


# ---------------------------------------------------------------------------
# The full run.
# ---------------------------------------------------------------------------

def run(out_dir: str = DEFAULT_OUT_DIR, *, contract_path: str = DEFAULT_CONTRACT,
        freeze_commit: str = "UNRECORDED", timestamp: str = "UNRECORDED",
        dataset_dir: str = D.DEFAULT_DATASET_DIR,
        max_steps: int = cfg.MAX_OPTIMIZER_STEPS,
        val_interval: int = cfg.VALIDATION_INTERVAL_STEPS,
        seeds: Optional[Sequence[int]] = None,
        repro_check: bool = True) -> Dict[str, Any]:
    """Execute the complete Stage B first look and write every result artifact."""
    _pin_threads()
    t_start = time.time()
    seeds = tuple(cfg.STAGE_B_SEEDS if seeds is None else seeds)

    # 1. Re-verify Stage A before anything is loaded.
    verification = D.verify_stage_a(dataset_dir=dataset_dir)

    # 2. Load the frozen manifests and confirm they still verify and still agree.
    split_path = os.path.join(out_dir, SPLIT_MANIFEST_NAME)
    exp_path = os.path.join(out_dir, EXPERIMENT_MANIFEST_NAME)
    if not (os.path.isfile(split_path) and os.path.isfile(exp_path)):
        raise D.StageBIntegrityError(
            "freeze artifacts missing; run the freeze step before the run step")
    with open(split_path, encoding="utf-8") as fh:
        split_manifest = json.load(fh)
    with open(exp_path, encoding="utf-8") as fh:
        experiment_manifest = json.load(fh)
    for name, m in (("split", split_manifest), ("experiment", experiment_manifest)):
        actual = sha256_of(m["content"])
        if actual != m["manifest_sha256"]:
            raise D.StageBIntegrityError(f"{name} manifest hash mismatch: {actual}")
    if experiment_manifest["content"]["contract"]["sha256"] != D.file_sha256(contract_path):
        raise D.StageBIntegrityError("contract file changed after freeze")

    split = split_manifest["content"]["split"]
    train_ids = list(split["train_layout_ids"])
    val_ids = list(split["validation_layout_ids"])
    held_out = set(verification["held_out_layout_ids"])
    if set(train_ids) & held_out or set(val_ids) & held_out:
        raise D.StageBIntegrityError("a held-out layout appears in the Stage B split")
    if D.compute_split(verification["discovery_layout_ids"])["train_layout_ids"] != train_ids:
        raise D.StageBIntegrityError("recomputed split disagrees with the frozen split")

    # 3. Load both conditions and assert pairing.
    conditions = {cid: D.load_condition(cid, verification, dataset_dir=dataset_dir)
                  for cid, _ in cfg.CONDITIONS}
    pairing = D.assert_paired(conditions["primary"], conditions["duplicated"])
    action_support = D.verify_action_support(conditions["primary"].action)

    parts = {cid: {"train": c.subset(train_ids), "validation": c.subset(val_ids)}
             for cid, c in conditions.items()}

    # 4. Train the six models.
    os.makedirs(os.path.join(out_dir, "checkpoints"), exist_ok=True)
    os.makedirs(os.path.join(out_dir, "logs"), exist_ok=True)

    runs: List[Dict[str, Any]] = []
    cells: List[Dict[str, Any]] = []
    param_counts: Dict[str, int] = {}
    init_hashes: Dict[Tuple[str, int], str] = {}

    for seed in seeds:
        for cid, _ in cfg.CONDITIONS:
            print(f"[stage-b] training condition={cid} seed={seed} ...", flush=True)
            r = train_one(cid, int(seed), parts[cid]["train"], parts[cid]["validation"],
                          max_steps=max_steps, val_interval=val_interval)
            model = M.build_model(int(seed))
            model.load_state_dict(r["best_state"])
            param_counts[cid] = M.parameter_count(model)
            init_hashes[(cid, int(seed))] = r["initial_state_sha256"]

            ckpt_rel = os.path.join("checkpoints", f"{cid}_seed{seed}.pt")
            torch.save(r["best_state"], os.path.join(out_dir, ckpt_rel))
            state = r.pop("best_state")
            del state

            for lid in val_ids:
                cells.append(evaluate_layout(model, parts[cid]["validation"],
                                             cid, int(seed), lid))
            r["checkpoint_path"] = ckpt_rel.replace("\\", "/")
            log_rel = os.path.join("logs", f"{cid}_seed{seed}_training_log.json")
            _write_json(os.path.join(out_dir, log_rel), r)
            r["log_path"] = log_rel.replace("\\", "/")
            runs.append(r)
            print(f"[stage-b]   {r['run_status']} step={r['selected_step']} "
                  f"val_cos={r['best_validation_cosine_error']:.6f} "
                  f"({r['wall_clock_seconds']:.1f}s)", flush=True)

    # 5. Reproducibility check (contract §9.12) on one designated run.
    repro: Dict[str, Any] = {"performed": False}
    if repro_check:
        print("[stage-b] reproducibility check: primary seed 0 ...", flush=True)
        ref = next(r for r in runs if r["condition_id"] == "primary" and r["seed"] == 0)
        again = train_one("primary", 0, parts["primary"]["train"],
                          parts["primary"]["validation"],
                          max_steps=max_steps, val_interval=val_interval)
        again.pop("best_state", None)
        tol = cfg.REPRODUCIBILITY_TOLERANCE
        repro = {
            "performed": True,
            "designated_run": "primary/seed0",
            "split_reproduced": (D.compute_split(
                verification["discovery_layout_ids"])["train_layout_ids"] == train_ids),
            "batch_order_reproduced":
                again["batch_order_sha256_first_100"] == ref["batch_order_sha256_first_100"],
            "initial_state_reproduced":
                again["initial_state_sha256"] == ref["initial_state_sha256"],
            "selected_step_reproduced": again["selected_step"] == ref["selected_step"],
            "checkpoint_sha256_reproduced":
                again["checkpoint_sha256"] == ref["checkpoint_sha256"],
            "validation_error_abs_delta": abs(again["best_validation_cosine_error"]
                                              - ref["best_validation_cosine_error"]),
            "tolerance": tol,
        }
        repro["metrics_within_tolerance"] = bool(
            repro["validation_error_abs_delta"] <= tol)
        repro["passed"] = bool(
            repro["split_reproduced"] and repro["batch_order_reproduced"]
            and repro["initial_state_reproduced"] and repro["selected_step_reproduced"]
            and repro["metrics_within_tolerance"])

    # 6. Admissibility checks (contract §9), outcome-neutral.
    same_seed_init_identical = all(
        init_hashes[("primary", int(s))] == init_hashes[("duplicated", int(s))]
        for s in seeds)
    checks = {
        "1_corpus_integrity": True,
        "2_stage_a_immutability": None,          # filled by the caller's git check
        "3_discovery_only": all(
            c["layout_id"] in verification["discovery_layout_ids"] for c in cells),
        "4_layout_separation": (not set(train_ids) & set(val_ids)
                                and sorted(train_ids + val_ids)
                                == sorted(verification["discovery_layout_ids"])),
        "5_held_out_exclusion": not (set(train_ids) | set(val_ids)
                                     | {c["layout_id"] for c in cells}) & held_out,
        "6_cross_arm_pairing": pairing["order_identical"] and pairing["actions_identical"],
        "7_frozen_encoder": True,                # only stored latents are read; no encoder
        "8_model_facing_locality": True,         # inputs are (z_L, z_R, action) by construction
        "9_capacity_match": len(set(param_counts.values())) == 1,
        "10_finite_computation": all(c["all_finite"] for c in cells) and all(
            np.isfinite([c["E_model"], c["E_copy"], c["E_shuffle"]]).all() for c in cells),
        "11_checkpoint_integrity": all(
            r["selected_step"] % val_interval == 0 or r["selected_step"] == r["total_steps"]
            for r in runs),
        "12_reproducibility": repro.get("passed") if repro_check else None,
        "same_seed_initialization_identical": same_seed_init_identical,
    }
    hard = [k for k, v in checks.items() if v is False]
    if hard:
        status = "invalid"
    elif any(r["run_status"] == "optimization_unresolved" for r in runs):
        status = "complete_with_optimization_limit"
    else:
        status = "complete_exploratory"

    metrics = {
        "schema": "stage_b_metrics",
        "schema_version": "stage-b-metrics-1.0",
        "experiment_id": cfg.EXPERIMENT_ID,
        "stage_b_status": status,
        "failed_checks": hard,
        "freeze_commit": freeze_commit,
        "source_commit": experiment_manifest["content"]["source_commit"],
        "contract_sha256": experiment_manifest["content"]["contract"]["sha256"],
        "split_manifest_sha256": split_manifest["manifest_sha256"],
        "experiment_manifest_sha256": experiment_manifest["manifest_sha256"],
        "stage_a_verification": verification,
        "train_layout_ids": train_ids,
        "validation_layout_ids": val_ids,
        "held_out_layout_ids": sorted(held_out),
        "held_out_opened": False,
        "cross_arm_pairing": pairing,
        "action_support": action_support,
        "parameter_counts": param_counts,
        "runs": runs,
        "cells": cells,
        "aggregates": aggregate(cells),
        "admissibility_checks": checks,
        "reproducibility": repro,
        "environment": environment_record(),
        "deterministic_settings": deterministic_settings(),
        "total_wall_clock_seconds": round(time.time() - t_start, 3),
        "run_timestamp": timestamp,
    }
    _write_json(os.path.join(out_dir, METRICS_NAME), metrics)
    return metrics


def build_registry(out_dir: str = DEFAULT_OUT_DIR) -> Dict[str, Any]:
    """SHA-256 registry of every Stage B output artifact (contract §10.7)."""
    entries = []
    for root, _dirs, files in os.walk(out_dir):
        for fn in sorted(files):
            if fn == REGISTRY_NAME:
                continue
            p = os.path.join(root, fn)
            entries.append({
                "path": os.path.relpath(p, out_dir).replace("\\", "/"),
                "sha256": D.file_sha256(p),
                "bytes": os.path.getsize(p),
            })
    entries.sort(key=lambda e: e["path"])
    registry = {
        "schema": "stage_b_artifact_registry",
        "schema_version": "stage-b-registry-1.0",
        "experiment_id": cfg.EXPERIMENT_ID,
        "root": f"v0_2/experiments/{cfg.EXPERIMENT_ID}",
        "artifacts": entries,
        "n_artifacts": len(entries),
    }
    _write_json(os.path.join(out_dir, REGISTRY_NAME), registry)
    return registry


__all__ = [
    "DEFAULT_OUT_DIR", "DEFAULT_CONTRACT", "SPLIT_MANIFEST_NAME",
    "EXPERIMENT_MANIFEST_NAME", "METRICS_NAME", "REGISTRY_NAME",
    "environment_record", "deterministic_settings", "freeze", "train_one",
    "evaluate_layout", "aggregate", "run", "build_registry",
]
