"""Five-seed training + validation orchestration for the v0.1 predictor.

Trains the one fixed `ResidualActionForwardModel` on the random-walk TRAIN replay, selects
checkpoints and stops by VALIDATION cosine error only, evaluates the validation split
(PSS / ADI / action-shuffle / no-action ablation / per-regime / per-bin / action-balanced),
derives the train-only `E_copy_floor`, and writes every validation artifact. It NEVER touches
the test split. All fixed numbers come from `predictor_config` (the frozen preregistration).
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
import torch

from seed_world import predictor as P
from seed_world import predictor_config as cfg
from seed_world.predictor_data import EncodedTransitions

INFRA_COMMIT: str = "532136c"


@dataclass
class TrainConfig:
    """Training controls (defaults = frozen preregistration; overridable ONLY for tests)."""
    max_steps: int = cfg.MAX_OPTIMIZER_STEPS
    val_interval: int = cfg.VALIDATION_INTERVAL_STEPS
    min_val_evals: int = cfg.MIN_VALIDATION_EVALS
    plateau_window: int = cfg.PLATEAU_WINDOW
    batch_size: int = cfg.BATCH_SIZE
    learning_rate: float = cfg.LEARNING_RATE
    weight_decay: float = cfg.WEIGHT_DECAY
    grad_clip: float = cfg.GRAD_CLIP_NORM
    seeds: Sequence[int] = field(default_factory=lambda: tuple(cfg.TRAINING_SEEDS))
    action_shuffle_seed: int = 12345


def _tensor(x) -> torch.Tensor:
    return torch.as_tensor(np.asarray(x, dtype=np.float32))


def _checkpoint_sha256(state: Dict[str, torch.Tensor]) -> str:
    h = hashlib.sha256()
    for k in sorted(state):
        h.update(k.encode("utf-8"))
        h.update(state[k].detach().cpu().numpy().tobytes())
    return h.hexdigest()


def _val_cosine_error(model: P.ResidualActionForwardModel, val: EncodedTransitions) -> float:
    model.eval()
    with torch.no_grad():
        pred = model(_tensor(val.z_t), _tensor(val.actions))
        err = float(P.cosine_distance(pred, _tensor(val.z_next)).mean().item())
    model.train()
    return err


def train_one_seed(seed: int, train: EncodedTransitions, val: EncodedTransitions,
                   tc: TrainConfig) -> Dict:
    """Train one seed; select the best checkpoint by validation cosine error; stop on plateau.

    Returns the best checkpoint state, the validation history, the selected step, and whether
    the plateau criterion was met (else run_status=inconclusive/inadequate_training).
    """
    model = P.build_model(seed, latent_dim=train.z_t.shape[1])
    opt = torch.optim.AdamW(model.parameters(), lr=tc.learning_rate,
                            weight_decay=tc.weight_decay)
    zt = _tensor(train.z_t); zn = _tensor(train.z_next); ac = _tensor(train.actions)
    n = zt.shape[0]
    gen = torch.Generator().manual_seed(seed)

    val_history: List[Tuple[int, float]] = []
    checkpoints: List[Dict[str, torch.Tensor]] = []
    plateaued = False
    step = 0
    while step < tc.max_steps:
        idx = torch.randint(0, n, (tc.batch_size,), generator=gen)
        pred = model(zt[idx], ac[idx])
        loss = P.predictor_loss(pred, zn[idx])
        opt.zero_grad(); loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), tc.grad_clip)
        opt.step()
        step += 1
        if step % tc.val_interval == 0:
            err = _val_cosine_error(model, val)
            val_history.append((step, err))
            checkpoints.append({k: v.detach().clone() for k, v in model.state_dict().items()})
            errs = [e for _, e in val_history]
            if P.is_plateaued(errs):
                plateaued = True
                break

    if not val_history:                      # (tiny-config safety) always keep one checkpoint
        err = _val_cosine_error(model, val)
        val_history.append((step, err))
        checkpoints.append({k: v.detach().clone() for k, v in model.state_dict().items()})

    best_i = P.select_checkpoint(val_history)
    best_state = checkpoints[best_i]
    run_status = "ok" if plateaued else "inconclusive"
    return {
        "seed": int(seed),
        "val_history": [[int(s), float(e)] for s, e in val_history],
        "selected_index": int(best_i),
        "selected_step": int(val_history[best_i][0]),
        "best_val_cosine_error": float(val_history[best_i][1]),
        "plateaued": bool(plateaued),
        "run_status": run_status,
        "reason": None if plateaued else "inadequate_training",
        "best_state": best_state,
        "checkpoint_sha256": _checkpoint_sha256(best_state),
    }


def evaluate_encoded(model: P.ResidualActionForwardModel, enc: EncodedTransitions,
                     *, action_shuffle_seed: int) -> Dict:
    """All predictor metrics on an encoded split (no test-specific logic)."""
    model.eval()
    with torch.no_grad():
        pred = model(_tensor(enc.z_t), _tensor(enc.actions)).cpu().numpy()
        shuffled = P.shuffle_actions(enc.actions, action_shuffle_seed)
        pred_shuf = model(_tensor(enc.z_t), _tensor(shuffled)).cpu().numpy()
        neutral = P.neutral_normalized_action(len(enc))     # already normalized -> pass raw 0s
        pred_neutral = model(_tensor(enc.z_t),
                             torch.zeros((len(enc), cfg.ACTION_DIM))).cpu().numpy()
    e_model = P.model_error(pred, enc.z_next)
    e_copy = P.copy_last_error(enc.z_t, enc.z_next)
    e_shuf = P.model_error(pred_shuf, enc.z_next)
    e_neutral = P.model_error(pred_neutral, enc.z_next)

    E_model = float(np.nanmean(e_model)); E_copy = float(np.nanmean(e_copy))
    E_shuf = float(np.nanmean(e_shuf)); E_neutral = float(np.nanmean(e_neutral))
    cells = P.cell_metrics(e_model, e_copy, enc.source_regimes, enc.action_bins)
    return {
        "E_model": E_model, "E_copy": E_copy,
        "PSS": P.pss(E_model, E_copy),
        "latent_mse": float(np.mean(((pred - enc.z_next) ** 2))),
        "E_action_shuffle": E_shuf,
        "ADI": P.adi(E_model, E_shuf),
        "action_shuffle_ratio": (E_shuf / E_model) if E_model > 0 else float("nan"),
        "no_action_ablation": {"E_no_action": E_neutral,
                               "PSS_no_action": P.pss(E_neutral, E_copy),
                               "note": "descriptive only; NOT the action-shuffle gate"},
        "action_balanced_regime_pss": cells["action_balanced_regime_pss"],
        "natural_frequency_regime_pss": cells["natural_frequency_regime_pss"],
        "cells": cells["cells"],
    }


def _provenance(*, repo_commit: str, freeze_commit: str, layout_manifest_sha256: str,
                eval_manifest_sha256: str, encoder_prov: Dict, train_data_sha256: str,
                timestamp: str) -> Dict:
    from seed_world.instinct import INSTINCT_MANIFEST, manifest_hash
    from seed_world.world import DEFAULT_SENSOR
    return {
        "repo_commit": repo_commit,
        "freeze_commit": freeze_commit,
        "infrastructure_commit": INFRA_COMMIT,
        "layout_manifest_sha256": layout_manifest_sha256,
        "evaluation_transition_manifest_sha256": eval_manifest_sha256,
        "encoder": encoder_prov,
        "sensor": {"fov_deg": DEFAULT_SENSOR.fov_deg, "n_rays": DEFAULT_SENSOR.n_rays},
        "instinct_manifest": INSTINCT_MANIFEST,
        "instinct_manifest_hash": manifest_hash(),
        "train_data_sha256": train_data_sha256,
        "thresholds": {
            "pss_global_min": cfg.PSS_GLOBAL_MIN, "adi_min": cfg.ADI_MIN,
            "action_shuffle_min_ratio": cfg.ACTION_SHUFFLE_MIN_RATIO,
            "generalization_max_drop": cfg.GENERALIZATION_MAX_DROP,
            "adjacent_pss_min": cfg.ADJACENT_PSS_MIN,
            "seed_consistency_min": cfg.SEED_CONSISTENCY_MIN,
        },
        "creation_timestamp": timestamp,
    }


def run_training(train: EncodedTransitions, val: EncodedTransitions, *, out_dir: str,
                 encoder_prov: Dict, layout_manifest_sha256: str, eval_manifest_sha256: str,
                 train_data_sha256: str, repo_commit: str = "UNRECORDED",
                 freeze_commit: str = "UNRECORDED", timestamp: str = "UNRECORDED",
                 tc: Optional[TrainConfig] = None, make_plots: bool = True) -> Dict:
    """Train all seeds, evaluate validation, derive the train-only E_copy floor, write artifacts.

    Never opens the test split. Returns the aggregated validation results dict.
    """
    tc = tc or TrainConfig()
    os.makedirs(out_dir, exist_ok=True)
    prov = _provenance(repo_commit=repo_commit, freeze_commit=freeze_commit,
                       layout_manifest_sha256=layout_manifest_sha256,
                       eval_manifest_sha256=eval_manifest_sha256,
                       encoder_prov=encoder_prov, train_data_sha256=train_data_sha256,
                       timestamp=timestamp)

    # Train-only E_copy floor (mechanical; before any test evaluation).
    train_copy = P.copy_last_error(train.z_t, train.z_next)
    median_train_copy = float(np.nanmedian(train_copy))
    e_copy_floor = cfg.ecopy_floor(median_train_copy)

    seed_results = []
    checkpoints_record = []
    assert_frozen = P.assert_encoder_frozen  # (encoder verified by caller; recorded in prov)
    for seed in tc.seeds:
        r = train_one_seed(int(seed), train, val, tc)
        model = P.build_model(int(seed), latent_dim=train.z_t.shape[1])
        model.load_state_dict(r["best_state"])
        val_metrics = evaluate_encoded(model, val, action_shuffle_seed=tc.action_shuffle_seed)
        ckpt_path = os.path.join(out_dir, f"checkpoint_seed{seed}.pt")
        torch.save(r["best_state"], ckpt_path)
        checkpoints_record.append({
            "seed": int(seed), "path": os.path.basename(ckpt_path),
            "checkpoint_sha256": r["checkpoint_sha256"],
            "selected_step": r["selected_step"],
            "best_val_cosine_error": r["best_val_cosine_error"],
            "run_status": r["run_status"], "reason": r["reason"],
        })
        seed_results.append({
            "seed": int(seed),
            "val_history": r["val_history"], "selected_step": r["selected_step"],
            "best_val_cosine_error": r["best_val_cosine_error"],
            "plateaued": r["plateaued"], "run_status": r["run_status"],
            "checkpoint_sha256": r["checkpoint_sha256"],
            "validation_metrics": val_metrics,
        })

    # aggregate
    agg = {
        "PSS_mean": float(np.nanmean([s["validation_metrics"]["PSS"] for s in seed_results])),
        "ADI_mean": float(np.nanmean([s["validation_metrics"]["ADI"] for s in seed_results])),
        "per_seed_PSS": {s["seed"]: s["validation_metrics"]["PSS"] for s in seed_results},
        "per_seed_ADI": {s["seed"]: s["validation_metrics"]["ADI"] for s in seed_results},
    }

    experiment_manifest = {
        "content": {
            "kind": "predictor_experiment_manifest",
            "e_copy_floor": {"formula": "max(1e-4, 0.10 * median_train_copy_error)",
                             "median_train_copy_error": median_train_copy,
                             "value": e_copy_floor,
                             "train_only": True},
            "train_layout_ids": sorted(set(train.layout_ids.tolist())),
            "training_config": {"max_steps": tc.max_steps, "val_interval": tc.val_interval,
                                "batch_size": tc.batch_size, "learning_rate": tc.learning_rate,
                                "weight_decay": tc.weight_decay, "seeds": list(tc.seeds)},
            "provenance": prov,
        },
    }
    validation_results = {
        "content": {
            "kind": "validation_results",
            "e_copy_floor": e_copy_floor,
            "seeds": seed_results,
            "aggregate": agg,
            "provenance": prov,
        },
    }
    checkpoints_manifest = {
        "content": {"kind": "predictor_checkpoints", "checkpoints": checkpoints_record,
                    "provenance": prov},
    }

    _write(os.path.join(out_dir, "predictor_experiment_manifest.json"), experiment_manifest)
    _write(os.path.join(out_dir, "validation_results.json"), validation_results)
    _write(os.path.join(out_dir, "predictor_checkpoints.json"), checkpoints_manifest)

    if make_plots:
        try:
            _write_validation_plots(out_dir, seed_results)
        except Exception as exc:  # plotting is non-load-bearing
            print("[plots skipped]", type(exc).__name__, exc)

    print(f"Validation complete. E_copy_floor={e_copy_floor:.6g} "
          f"(train median copy err={median_train_copy:.6g}). Test split remains unopened.")
    return validation_results


def _write(path: str, obj: Dict) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=1)


def _write_validation_plots(out_dir: str, seed_results: List[Dict]) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    # learning curves
    fig, ax = plt.subplots(figsize=(8, 5))
    for s in seed_results:
        hist = np.asarray(s["val_history"], dtype=float)
        if hist.size:
            ax.plot(hist[:, 0], hist[:, 1], marker=".", label=f"seed {s['seed']}")
    ax.set_xlabel("optimizer step"); ax.set_ylabel("validation cosine error")
    ax.set_title("Validation learning curves"); ax.legend(fontsize=8); ax.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(os.path.join(out_dir, "validation_learning_curves.png"), dpi=110)
    plt.close(fig)

    # PSS by seed
    seeds = [s["seed"] for s in seed_results]
    pss_v = [s["validation_metrics"]["PSS"] for s in seed_results]
    fig, ax = plt.subplots(figsize=(7, 5))
    ax.bar([str(x) for x in seeds], pss_v, color="#3182bd")
    ax.axhline(cfg.PSS_GLOBAL_MIN, color="#333", ls="--", label=f"PSS gate {cfg.PSS_GLOBAL_MIN}")
    ax.set_xlabel("seed"); ax.set_ylabel("validation PSS"); ax.set_title("Validation PSS by seed")
    ax.legend(); fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "validation_pss_by_seed.png"), dpi=110); plt.close(fig)

    # action shuffle
    fig, ax = plt.subplots(figsize=(7, 5))
    em = [s["validation_metrics"]["E_model"] for s in seed_results]
    es = [s["validation_metrics"]["E_action_shuffle"] for s in seed_results]
    x = np.arange(len(seeds))
    ax.bar(x - 0.2, em, 0.4, label="E_true_action", color="#31a354")
    ax.bar(x + 0.2, es, 0.4, label="E_action_shuffle", color="#e6550d")
    ax.set_xticks(x); ax.set_xticklabels([str(s) for s in seeds])
    ax.set_xlabel("seed"); ax.set_ylabel("cosine error")
    ax.set_title("Action-shuffle control (shuffled must be worse)"); ax.legend()
    fig.tight_layout(); fig.savefig(os.path.join(out_dir, "validation_action_shuffle.png"), dpi=110)
    plt.close(fig)

    # regime metrics (action-balanced), mean across seeds
    fig, ax = plt.subplots(figsize=(7, 5))
    regimes = list(cfg.REGIME_ORDER)
    means = [np.nanmean([s["validation_metrics"]["action_balanced_regime_pss"][r]
                         for s in seed_results]) for r in regimes]
    ax.plot(regimes, means, "o-", color="#756bb1")
    ax.set_ylabel("action-balanced PSS (mean across seeds)")
    ax.set_title("Validation PSS by geometric regime (should fall interior→border)")
    ax.grid(alpha=0.3); fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "validation_regime_metrics.png"), dpi=110); plt.close(fig)
