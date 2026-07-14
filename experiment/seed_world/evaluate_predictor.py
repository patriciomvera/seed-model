"""LOCKED final test-split evaluation for the v0.1 predictor.

This module implements — but does NOT auto-run — the confirmatory test evaluation. It refuses
to open the test split unless every guard passes: the preregistration is FROZEN, the committed
manifest hashes match, the predictor-experiment manifest and its train-only `E_copy_floor`
exist, all five checkpoints exist, no prior test-result artifact exists (unless `--overwrite`),
the working tree is clean, and the current code commit is recorded. It then emits the
preregistered mechanical H1 verdict and the final test artifacts.

Run ONLY after human review of the five-seed validation:

    python -m seed_world.evaluate_predictor \\
        --checkpoint-manifest predictor_checkpoints.json \\
        --split test --confirm-frozen-preregistration
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
import torch

from seed_world import predictor as P
from seed_world import predictor_config as cfg
from seed_world import predictor_data as D
from seed_world import train_predictor as TP


# ---------------------------------------------------------------------------
# Guards (each raises with a clear message; individually unit-tested).
# ---------------------------------------------------------------------------

class TestLockError(RuntimeError):
    """Raised when a pre-test-evaluation guard refuses to open the test split."""


def guard_frozen_preregistration(prereg_path: str) -> None:
    text = open(prereg_path, "r", encoding="utf-8").read()
    status = next((l for l in text.splitlines() if l.startswith("**Status:**")), "")
    if "FROZEN" not in status or "NOT YET FROZEN" in status:
        raise TestLockError("preregistration is not FROZEN; test evaluation is forbidden")


def guard_manifest_hash(manifest: Dict, expected_sha256: str, name: str) -> None:
    from seed_world.confirmatory import sha256_of
    got = sha256_of(manifest["content"])
    if got != expected_sha256 or manifest.get("manifest_sha256") != expected_sha256:
        raise TestLockError(f"{name} SHA-256 mismatch (expected {expected_sha256}, got {got})")


def guard_experiment_manifest(experiment_manifest: Dict) -> float:
    c = experiment_manifest.get("content", {})
    floor = c.get("e_copy_floor", {})
    val = floor.get("value")
    if val is None or not (isinstance(val, (int, float)) and val > 0.0):
        raise TestLockError("predictor_experiment_manifest missing a numeric E_copy_floor")
    if not floor.get("train_only", False):
        raise TestLockError("E_copy_floor is not marked train-only")
    return float(val)


def guard_checkpoints(checkpoints_manifest: Dict, run_dir: str,
                      expected_seeds: Sequence[int] = cfg.TRAINING_SEEDS) -> List[Dict]:
    ckpts = checkpoints_manifest.get("content", {}).get("checkpoints", [])
    seeds = sorted(c["seed"] for c in ckpts)
    if seeds != sorted(expected_seeds):
        raise TestLockError(f"expected checkpoints for seeds {sorted(expected_seeds)}, got {seeds}")
    for c in ckpts:
        if not os.path.exists(os.path.join(run_dir, c["path"])):
            raise TestLockError(f"missing checkpoint file: {c['path']}")
    return ckpts


def guard_no_existing_result(run_dir: str, overwrite: bool) -> None:
    existing = [f for f in ("final_test_results.json", "final_h1_verdict.json")
                if os.path.exists(os.path.join(run_dir, f))]
    if existing and not overwrite:
        raise TestLockError(f"test-result artifact(s) already exist: {existing}; "
                            "pass --overwrite to replace")


def _refuse_if_dirty(porcelain: str, allow_dirty: bool) -> None:
    """Raise unless the tree is clean (or the override is set). Pure, unit-testable."""
    if porcelain.strip() and not allow_dirty:
        raise TestLockError("working tree is dirty; commit or pass --allow-dirty")


def guard_clean_tree(allow_dirty: bool = False) -> str:
    try:
        dirty = subprocess.check_output(["git", "status", "--porcelain"]).decode()
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"]).decode().strip()
    except Exception as exc:  # pragma: no cover
        raise TestLockError(f"cannot verify git state: {exc}")
    _refuse_if_dirty(dirty, allow_dirty)
    return commit


# ---------------------------------------------------------------------------
# Hierarchical bootstrap over (seed, layout) for a regime PSS gap.
# ---------------------------------------------------------------------------

def hierarchical_bootstrap_gap(per_seed_layout: Dict[int, Dict[str, float]], *,
                               n_boot: int = cfg.N_BOOTSTRAP, ci_level: float = cfg.CI_LEVEL,
                               seed: int = 0) -> Tuple[float, float]:
    """Point estimate + CI-lower of a per-(seed,layout) gap via a hierarchical bootstrap.

    ``per_seed_layout[seed][layout_id] = gap``. Resamples seeds with replacement, then the
    layouts within each resampled seed with replacement, and recomputes the grand mean gap.
    Returns ``(point_estimate, ci_lower)``.
    """
    seeds = list(per_seed_layout)
    all_gaps = [g for s in seeds for g in per_seed_layout[s].values()]
    point = float(np.mean(all_gaps)) if all_gaps else float("nan")
    if len(seeds) < 1:
        return point, float("nan")
    rng = np.random.default_rng(seed)
    boots = np.empty(n_boot, dtype=float)
    seed_layouts = {s: list(per_seed_layout[s].items()) for s in seeds}
    for b in range(n_boot):
        rs = rng.choice(len(seeds), size=len(seeds), replace=True)
        vals = []
        for si in rs:
            s = seeds[si]
            items = seed_layouts[s]
            if not items:
                continue
            rl = rng.choice(len(items), size=len(items), replace=True)
            vals.extend(items[j][1] for j in rl)
        boots[b] = np.mean(vals) if vals else np.nan
    lo_q = 100.0 * (1.0 - ci_level) / 2.0
    ci_lower = float(np.nanpercentile(boots, lo_q))
    return point, ci_lower


# ---------------------------------------------------------------------------
# Per-seed / per-layout action-balanced regime PSS.
# ---------------------------------------------------------------------------

def _regime_pss_by_layout(model, enc: D.EncodedTransitions, *, action_shuffle_seed: int
                          ) -> Dict[str, Dict[str, float]]:
    """action-balanced regime PSS for each layout in an encoded split."""
    model.eval()
    with torch.no_grad():
        pred = model(torch.as_tensor(enc.z_t.astype(np.float32)),
                     torch.as_tensor(enc.actions.astype(np.float32))).cpu().numpy()
    e_model = P.model_error(pred, enc.z_next)
    e_copy = P.copy_last_error(enc.z_t, enc.z_next)
    out: Dict[str, Dict[str, float]] = {}
    for lid in sorted(set(enc.layout_ids.tolist())):
        m = enc.layout_ids == lid
        cells = P.cell_metrics(e_model[m], e_copy[m], enc.source_regimes[m], enc.action_bins[m])
        out[lid] = cells["action_balanced_regime_pss"]
    return out


def _ordering_holds(regime_pss: Dict[str, float]) -> bool:
    i, n, b = (regime_pss.get("interior"), regime_pss.get("near_surface"),
               regime_pss.get("border"))
    return all(v is not None and np.isfinite(v) for v in (i, n, b)) and (i > n > b)


# ---------------------------------------------------------------------------
# Gates + verdict on the test split.
# ---------------------------------------------------------------------------

def evaluate_gates_and_verdict(per_seed_metrics: List[Dict], per_seed_layout_regime: Dict,
                               *, e_copy_floor: float, validation_pss_mean: float,
                               all_seeds_plateaued: bool, encoder_frozen: bool,
                               provenance_ok: bool, boot_seed: int = 0) -> Dict:
    """Admissibility gates + the mechanical H1 verdict (PREREG §9.5-§9.11, §11)."""
    pss_vals = [m["PSS"] for m in per_seed_metrics]
    adi_vals = [m["ADI"] for m in per_seed_metrics]
    ecopy_vals = [m["E_copy"] for m in per_seed_metrics]
    shuffle_ratios = [m["action_shuffle_ratio"] for m in per_seed_metrics]
    PSS_test = float(np.nanmean(pss_vals))
    ADI_test = float(np.nanmean(adi_vals))
    E_copy_test = float(np.nanmean(ecopy_vals))
    shuffle_ratio = float(np.nanmean(shuffle_ratios))

    gates = {
        "frozen_encoder": bool(encoder_frozen),
        "ecopy_dynamic_range": bool(E_copy_test >= e_copy_floor),
        "global_pss": bool(PSS_test >= cfg.PSS_GLOBAL_MIN),
        "action_conditioning": bool(shuffle_ratio >= cfg.ACTION_SHUFFLE_MIN_RATIO
                                    and ADI_test >= cfg.ADI_MIN),
        "generalization": bool(PSS_test >= validation_pss_mean - cfg.GENERALIZATION_MAX_DROP),
        "adequate_training": bool(all_seeds_plateaued),
        "provenance": bool(provenance_ok),
    }
    gates_all_pass = all(gates.values())

    # per-(seed,layout) adjacent gaps
    gap_in = {s: {} for s in per_seed_layout_regime}
    gap_nb = {s: {} for s in per_seed_layout_regime}
    seed_ordering = {}
    for s, by_layout in per_seed_layout_regime.items():
        # per-seed ordering uses the seed's mean-over-layout regime PSS
        mean_reg = {r: float(np.nanmean([by_layout[l][r] for l in by_layout]))
                    for r in cfg.REGIME_ORDER}
        seed_ordering[s] = _ordering_holds(mean_reg)
        for lid, reg in by_layout.items():
            gap_in[s][lid] = reg["interior"] - reg["near_surface"]
            gap_nb[s][lid] = reg["near_surface"] - reg["border"]

    p_in, ci_in = hierarchical_bootstrap_gap(gap_in, seed=boot_seed)
    p_nb, ci_nb = hierarchical_bootstrap_gap(gap_nb, seed=boot_seed + 1)
    n_hold = int(sum(1 for v in seed_ordering.values() if v))

    verdict = P.h1_verdict(
        gates_all_pass=gates_all_pass,
        interior_vs_near=P.RegimeContrast("interior_vs_near_surface", p_in, ci_in),
        near_vs_border=P.RegimeContrast("near_surface_vs_border", p_nb, ci_nb),
        n_seeds_ordering_holds=n_hold, n_seeds_total=len(per_seed_layout_regime))

    return {
        "PSS_test": PSS_test, "ADI_test": ADI_test, "E_copy_test": E_copy_test,
        "action_shuffle_ratio": shuffle_ratio, "e_copy_floor": e_copy_floor,
        "validation_pss_mean": validation_pss_mean,
        "gates": gates, "gates_all_pass": gates_all_pass,
        "per_seed_ordering_holds": seed_ordering, "n_seeds_ordering_holds": n_hold,
        "verdict": verdict,
    }


# ---------------------------------------------------------------------------
# Orchestration (only reached after all guards pass).
# ---------------------------------------------------------------------------

def run_test_evaluation(*, run_dir: str, manifest_dir: str, prereg_path: str,
                        encoder, overwrite: bool = False, allow_dirty: bool = False,
                        make_plots: bool = True) -> Dict:
    layout_manifest = D.load_manifest(os.path.join(manifest_dir, "layout_manifest.json"))
    eval_manifest = D.load_manifest(
        os.path.join(manifest_dir, "evaluation_transition_manifest.json"))
    exp_manifest = D.load_manifest(os.path.join(run_dir, "predictor_experiment_manifest.json"))
    ckpt_manifest = D.load_manifest(os.path.join(run_dir, "predictor_checkpoints.json"))
    val_results = D.load_manifest(os.path.join(run_dir, "validation_results.json"))

    # --- guards ---
    guard_frozen_preregistration(prereg_path)
    guard_manifest_hash(layout_manifest,
                        "a9774754e856961bc839c949403eda8f669690a62becb3febb73fd0355a7822a",
                        "layout_manifest")
    guard_manifest_hash(eval_manifest,
                        "e2b735379c1d8a59002f271b426d01f23d054aa63011a61373827c3de840afb5",
                        "evaluation_transition_manifest")
    e_copy_floor = guard_experiment_manifest(exp_manifest)
    ckpts = guard_checkpoints(ckpt_manifest, run_dir)
    guard_no_existing_result(run_dir, overwrite)
    commit = guard_clean_tree(allow_dirty)
    enc_frozen = P.assert_encoder_frozen(encoder)

    # --- encode the TEST split and evaluate every checkpoint ---
    test_tx = D.load_eval_transitions(eval_manifest, "test")
    enc = D.encode_transitions(test_tx, encoder)
    per_seed_metrics = []
    per_seed_layout_regime = {}
    for c in ckpts:
        model = P.build_model(c["seed"], latent_dim=enc.z_t.shape[1])
        model.load_state_dict(torch.load(os.path.join(run_dir, c["path"])))
        per_seed_metrics.append(TP.evaluate_encoded(model, enc, action_shuffle_seed=12345))
        per_seed_layout_regime[c["seed"]] = _regime_pss_by_layout(model, enc,
                                                                  action_shuffle_seed=12345)

    all_plateaued = all(s["run_status"] == "ok" for s in val_results["content"]["seeds"])
    val_pss_mean = val_results["content"]["aggregate"]["PSS_mean"]
    result = evaluate_gates_and_verdict(
        per_seed_metrics, per_seed_layout_regime, e_copy_floor=e_copy_floor,
        validation_pss_mean=val_pss_mean, all_seeds_plateaued=all_plateaued,
        encoder_frozen=(enc_frozen["trainable_params"] == 0), provenance_ok=True)

    prov = {"repo_commit": commit, "encoder": enc_frozen,
            "layout_manifest_sha256": layout_manifest["manifest_sha256"],
            "evaluation_transition_manifest_sha256": eval_manifest["manifest_sha256"]}
    final = {"content": {"kind": "final_test_results", "split": "test",
                         "metrics": result, "per_seed_metrics": per_seed_metrics,
                         "provenance": prov}}
    verdict_doc = {"content": {"kind": "final_h1_verdict",
                               "verdict": result["verdict"]["verdict"],
                               "detail": result["verdict"], "gates": result["gates"],
                               "provenance": prov}}
    TP._write(os.path.join(run_dir, "final_test_results.json"), final)
    TP._write(os.path.join(run_dir, "final_h1_verdict.json"), verdict_doc)
    print("FINAL H1 VERDICT:", result["verdict"]["verdict"])
    return final


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Locked final test-split evaluation (v0.1).")
    ap.add_argument("--checkpoint-manifest", required=True)
    ap.add_argument("--split", required=True, choices=["test"])
    ap.add_argument("--confirm-frozen-preregistration", action="store_true", required=False)
    ap.add_argument("--run-dir", default=".")
    ap.add_argument("--manifest-dir", default="experiment/manifests")
    ap.add_argument("--prereg", default="PREREGISTRATION.md")
    ap.add_argument("--overwrite", action="store_true")
    ap.add_argument("--allow-dirty", action="store_true")
    args = ap.parse_args(argv)

    if args.split != "test":
        raise SystemExit("this command evaluates only the test split")
    if not args.confirm_frozen_preregistration:
        raise SystemExit("refusing: pass --confirm-frozen-preregistration to open the test split")

    try:
        from seed_world.perception import DINOv2Encoder
        encoder = DINOv2Encoder()   # real frozen geometry on Colab
    except Exception as exc:
        raise SystemExit(f"real DINOv2 encoder required for test evaluation: {exc}")

    run_test_evaluation(run_dir=args.run_dir, manifest_dir=args.manifest_dir,
                        prereg_path=args.prereg, encoder=encoder,
                        overwrite=args.overwrite, allow_dirty=args.allow_dirty)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
