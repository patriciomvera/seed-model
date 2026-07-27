"""Stage B first look, version 2 — finer validation cadence, nothing else.

`stage_b_first_look_v1` validated every 1,000 steps, so step 1,000 was the FIRST eligible
trained checkpoint and was selected in 6/6 runs. The v1 minimum is therefore left-censored.
v2 re-runs the identical protocol on a finer registered validation grid to locate the
minimum. See ``docs/V0_2_STAGE_B_V2_PROTOCOL.md``.

**The only authorized change is the validation schedule.** Corpus, split, held-out exclusion,
conditions, seeds, initialization, architecture, parameter count, input representation,
residual convention, composite loss, optimizer, batch size, batch order, the 20,000-step
budget, the checkpoint metric and tie-break, every reported metric, aggregation, determinism
settings, and all admissibility checks are inherited from v1 unchanged.

Because validation consumes no randomness and never touches the batch generator or the
optimizer, the denser grid cannot perturb training. That is asserted rather than assumed:
:func:`parity_against_v1` checks the v2 validation error at all 20 shared steps against the
frozen v1 metrics, and checks the SHA-256 of the v2 weights at step 1,000 against v1's
committed checkpoint hash. A mismatch is an implementation defect, never a result.

Plateau note (protocol §5): the inherited rule counts *evaluations*, not steps, so it is
cadence-dependent. v2 therefore trains the full registered 20,000-step budget and applies the
plateau function to the v1-cadence subsequence -- reproducing v1's determination exactly --
while reporting the full-grid plateau as a labelled diagnostic only.
"""

from __future__ import annotations

import json
import os
import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import torch

from seed_world import stage_b_config as cfg
from seed_world import stage_b_data as D
from seed_world import stage_b_model as M
from seed_world import stage_b_run as SB
from seed_world.provenance import sha256_of

EXPERIMENT_ID: str = "stage_b_first_look_v2"
PARENT_EXPERIMENT_ID: str = cfg.EXPERIMENT_ID          # "stage_b_first_look_v1"

_V0_2_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_REPO_ROOT = os.path.dirname(_V0_2_ROOT)
DEFAULT_OUT_DIR = os.path.join(_V0_2_ROOT, "experiments", EXPERIMENT_ID)
V1_DIR = os.path.join(_V0_2_ROOT, "experiments", PARENT_EXPERIMENT_ID)
DEFAULT_PROTOCOL = os.path.join(_REPO_ROOT, "docs", "V0_2_STAGE_B_V2_PROTOCOL.md")
DEFAULT_AUTHORIZATION = os.path.join(
    _REPO_ROOT, "docs", "CLAUDE_CODE_STAGE_B_FIRST_LOOK_V2_EXECUTION_PROMPT.md")

EXPERIMENT_MANIFEST_NAME = "stage_b_v2_experiment_manifest.json"
METRICS_NAME = "stage_b_v2_metrics.json"
REGISTRY_NAME = "stage_b_v2_artifact_registry.json"

#: Total optimizer steps -- inherited from v1, NOT changed.
TOTAL_TRAINING_STEPS: int = 20_000


# ---------------------------------------------------------------------------
# The registered validation schedule (protocol §2.1).
# ---------------------------------------------------------------------------

def validation_schedule() -> Tuple[int, ...]:
    """The exact registered v2 schedule: 0, 100..2000 by 100, 3000..20000 by 1000."""
    return (0,) + tuple(range(100, 2001, 100)) + tuple(range(3000, 20001, 1000))


def trained_validation_steps() -> Tuple[int, ...]:
    """Schedule steps eligible for checkpoint selection -- everything except step 0."""
    return tuple(s for s in validation_schedule() if s > 0)


def shared_steps_with_v1() -> Tuple[int, ...]:
    """Steps validated by BOTH v1 and v2 -- the parity grid (all 20 v1 evaluations)."""
    v1 = set(range(cfg.VALIDATION_INTERVAL_STEPS,
                   TOTAL_TRAINING_STEPS + 1, cfg.VALIDATION_INTERVAL_STEPS))
    return tuple(sorted(v1 & set(trained_validation_steps())))


def schedule_record() -> Dict[str, Any]:
    """Serializable description of the registered schedule."""
    sched = validation_schedule()
    trained = trained_validation_steps()
    return {
        "schedule": list(sched),
        "n_evaluations": len(sched),
        "step_0": "untrained diagnostic only; never eligible for checkpoint selection",
        "eligible_steps": list(trained),
        "n_eligible": len(trained),
        "eligibility_begins_at": min(trained),
        "segments": [
            {"from": 0, "to": 0, "every": None, "role": "untrained diagnostic"},
            {"from": 100, "to": 2000, "every": 100, "role": "fine early grid"},
            {"from": 3000, "to": 20000, "every": 1000, "role": "coarse tail (v1 cadence)"},
        ],
        "shared_steps_with_v1": list(shared_steps_with_v1()),
        "n_shared_with_v1": len(shared_steps_with_v1()),
        "selection_rule": ("lowest equal-eye mean validation cosine distance; ties -> "
                           "earliest step (v0.1 select_checkpoint semantics), unchanged "
                           "from v1"),
        "total_training_steps": TOTAL_TRAINING_STEPS,
        "stopping": ("registered step budget; the cadence-dependent plateau rule does not "
                     "stop a v2 run (protocol §5)"),
    }


# ---------------------------------------------------------------------------
# v1 reference (read-only).
# ---------------------------------------------------------------------------

def load_v1(v1_dir: str = V1_DIR) -> Dict[str, Any]:
    """Load and verify the frozen v1 artifacts that v2 inherits from and compares against."""
    exp_path = os.path.join(v1_dir, "stage_b_experiment_manifest.json")
    split_path = os.path.join(v1_dir, "stage_b_split_manifest.json")
    metrics_path = os.path.join(v1_dir, "stage_b_metrics.json")
    for p in (exp_path, split_path, metrics_path):
        if not os.path.isfile(p):
            raise D.StageBIntegrityError(f"frozen v1 artifact missing: {p}")
    with open(exp_path, encoding="utf-8") as fh:
        exp = json.load(fh)
    with open(split_path, encoding="utf-8") as fh:
        split = json.load(fh)
    with open(metrics_path, encoding="utf-8") as fh:
        metrics = json.load(fh)
    for name, m in (("v1 experiment", exp), ("v1 split", split)):
        actual = sha256_of(m["content"])
        if actual != m["manifest_sha256"]:
            raise D.StageBIntegrityError(f"{name} manifest hash mismatch: {actual}")
    return {
        "experiment_manifest": exp,
        "split_manifest": split,
        "metrics": metrics,
        "experiment_manifest_sha256": exp["manifest_sha256"],
        "split_manifest_sha256": split["manifest_sha256"],
        "metrics_file_sha256": D.file_sha256(metrics_path),
        "report_file_sha256": D.file_sha256(
            os.path.join(v1_dir, "STAGE_B_FIRST_LOOK.md")),
    }


def inherited_settings_fingerprint(v1_exp_content: Dict[str, Any]) -> Dict[str, Any]:
    """The v1 settings v2 must inherit unchanged, plus a hash over them.

    Any drift in an inherited scientific or training setting changes this fingerprint and
    makes the v2 manifest fail verification (``verify_inheritance``).
    """
    inh = v1_exp_content["inherited_from_executable_v0_1"]
    fp = {
        "architecture": inh["architecture"],
        "optimization": inh["optimization"],
        "loss": inh["loss"],
        "action_support": inh["action_support"],
        "authorized_adaptation": v1_exp_content["authorized_adaptation"],
        "metrics": v1_exp_content["metrics"],
        "seeds": v1_exp_content["seeds"],
        "parameter_count_per_model": v1_exp_content["parameter_count_per_model"],
        "conditions": v1_exp_content["conditions"],
        "split": {k: v1_exp_content["split"][k] for k in
                  ("algorithm", "train_layout_ids", "validation_layout_ids",
                   "held_out_layout_ids", "split_manifest_sha256")},
        "total_training_steps": TOTAL_TRAINING_STEPS,
    }
    return {"settings": fp, "fingerprint_sha256": sha256_of(fp)}


def verify_inheritance(manifest_content: Dict[str, Any],
                       v1_exp_content: Dict[str, Any]) -> None:
    """Fail loudly if any inherited setting drifted from v1 (protocol §3)."""
    expected = inherited_settings_fingerprint(v1_exp_content)
    recorded = manifest_content["inherited_from_v1"]
    if recorded["fingerprint_sha256"] != expected["fingerprint_sha256"]:
        raise D.StageBIntegrityError(
            "inherited-settings fingerprint changed: v2 recorded "
            f"{recorded['fingerprint_sha256']}, v1 implies "
            f"{expected['fingerprint_sha256']}. The only authorized v2 change is the "
            "validation cadence.")
    if recorded["settings"] != expected["settings"]:
        raise D.StageBIntegrityError("inherited settings differ from v1 field-by-field")
    if manifest_content["validation_schedule"]["schedule"] != list(validation_schedule()):
        raise D.StageBIntegrityError("registered validation schedule changed")


# ---------------------------------------------------------------------------
# Freeze.
# ---------------------------------------------------------------------------

def freeze(out_dir: str = DEFAULT_OUT_DIR, *, protocol_path: str = DEFAULT_PROTOCOL,
           authorization_path: str = DEFAULT_AUTHORIZATION,
           source_commit: str = "UNRECORDED", timestamp: str = "UNRECORDED",
           dataset_dir: str = D.DEFAULT_DATASET_DIR,
           v1_dir: str = V1_DIR) -> Dict[str, Any]:
    """Write the v2 experiment manifest. Produces no training or validation metric."""
    SB._pin_threads()
    verification = D.verify_stage_a(dataset_dir=dataset_dir)
    v1 = load_v1(v1_dir)
    v1_exp = v1["experiment_manifest"]["content"]

    # v2 creates no new split: it reuses v1's, by reference and by hash.
    recomputed = D.compute_split(verification["discovery_layout_ids"])
    if recomputed["train_layout_ids"] != v1_exp["split"]["train_layout_ids"] or \
            recomputed["validation_layout_ids"] != v1_exp["split"]["validation_layout_ids"]:
        raise D.StageBIntegrityError("recomputed split disagrees with the frozen v1 split")

    probe = M.build_model(0)
    n_params = M.parameter_count(probe)
    if n_params != v1_exp["parameter_count_per_model"]:
        raise D.StageBIntegrityError(
            f"parameter count changed: {n_params} != {v1_exp['parameter_count_per_model']}")

    content = {
        "schema": "stage_b_v2_experiment_manifest",
        "schema_version": "stage-b-v2-experiment-1.0",
        "experiment_id": EXPERIMENT_ID,
        "parent_experiment_id": PARENT_EXPERIMENT_ID,
        "question": ("where the validation minimum actually occurs before and around step "
                     "1,000; the v1 minimum is left-censored at its first eligible "
                     "validation point"),
        "only_authorized_change": "the validation schedule",
        "protocol": {
            "path": "docs/V0_2_STAGE_B_V2_PROTOCOL.md",
            "sha256": D.file_sha256(protocol_path),
        },
        "authorization": {
            "path": "docs/CLAUDE_CODE_STAGE_B_FIRST_LOOK_V2_EXECUTION_PROMPT.md",
            "sha256": D.file_sha256(authorization_path),
        },
        "governing_contract": v1_exp["contract"],
        "source_commit": source_commit,
        "validation_schedule": schedule_record(),
        "inherited_from_v1": inherited_settings_fingerprint(v1_exp),
        "v1_reference": {
            "experiment_manifest_sha256": v1["experiment_manifest_sha256"],
            "split_manifest_sha256": v1["split_manifest_sha256"],
            "metrics_file_sha256": v1["metrics_file_sha256"],
            "report_file_sha256": v1["report_file_sha256"],
            "v1_selected_steps": {f"{r['condition_id']}/seed{r['seed']}": r["selected_step"]
                                  for r in v1["metrics"]["runs"]},
            "v1_checkpoint_sha256": {f"{r['condition_id']}/seed{r['seed']}":
                                     r["checkpoint_sha256"] for r in v1["metrics"]["runs"]},
        },
        "stage_a": verification,
        "split": {
            "reused_from": PARENT_EXPERIMENT_ID,
            "split_manifest_sha256": v1["split_manifest_sha256"],
            "train_layout_ids": v1_exp["split"]["train_layout_ids"],
            "validation_layout_ids": v1_exp["split"]["validation_layout_ids"],
            "held_out_layout_ids": verification["held_out_layout_ids"],
            "held_out_opened": False,
        },
        "conditions": v1_exp["conditions"],
        "seeds": v1_exp["seeds"],
        "parameter_count_per_model": n_params,
        "capacity_matched": True,
        "plateau_handling": {
            "stopping": "registered 20,000-step budget; plateau does not stop a v2 run",
            "run_status_source": ("inherited is_plateaued applied to the v1-cadence "
                                  "subsequence (steps 1000..20000), reproducing v1"),
            "full_grid_plateau": "computed and reported as a labelled diagnostic only",
            "reason": ("the inherited rule counts evaluations, not steps, so it is "
                       "cadence-dependent by construction (protocol §5)"),
        },
        "parity_requirement": {
            "shared_steps": list(shared_steps_with_v1()),
            "metric_parity": "v2 validation cosine == frozen v1 value at every shared step",
            "weight_parity": ("sha256(v2 state @ step 1000) == frozen v1 checkpoint_sha256 "
                              "(v1 selected step 1000 in all six runs)"),
            "expected_tolerance": 0.0,
            "fallback_tolerance": cfg.REPRODUCIBILITY_TOLERANCE,
            "on_mismatch": "implementation defect; diagnose and correct, never reinterpret",
        },
        "deterministic_settings": SB.deterministic_settings(),
        "environment": SB.environment_record(),
        "freeze_timestamp": timestamp,
    }
    verify_inheritance(content, v1_exp)
    manifest = {"content": content, "manifest_sha256": sha256_of(content)}

    os.makedirs(out_dir, exist_ok=True)
    SB._write_json(os.path.join(out_dir, EXPERIMENT_MANIFEST_NAME), manifest)
    return {"experiment_manifest": manifest}


# ---------------------------------------------------------------------------
# Parity.
# ---------------------------------------------------------------------------

def parity_against_v1(run: Dict[str, Any], v1_metrics: Dict[str, Any]) -> Dict[str, Any]:
    """Compare one v2 run against the frozen v1 run at every shared step."""
    key = (run["condition_id"], run["seed"])
    v1_run = next((r for r in v1_metrics["runs"]
                   if (r["condition_id"], r["seed"]) == key), None)
    if v1_run is None:
        return {"available": False, "reason": "no matching v1 run"}

    v1_curve = {int(s): float(e) for s, e in v1_run["val_history"]}
    v2_curve = {int(s): float(e) for s, e in run["val_history"]}
    shared = [s for s in shared_steps_with_v1() if s in v1_curve and s in v2_curve]
    deltas = {str(s): abs(v2_curve[s] - v1_curve[s]) for s in shared}
    max_delta = max(deltas.values()) if deltas else float("nan")

    v1_ckpt_step = int(v1_run["selected_step"])
    v2_state_at_v1_step = run.get("state_hashes", {}).get(str(v1_ckpt_step))
    weight_match = (v2_state_at_v1_step == v1_run["checkpoint_sha256"]
                    if v2_state_at_v1_step else None)

    return {
        "available": True,
        "n_shared_steps": len(shared),
        "shared_steps_covered": len(shared) == len(shared_steps_with_v1()),
        "max_abs_delta": max_delta,
        "exact_match_all_shared_steps": all(d == 0.0 for d in deltas.values()),
        "within_tolerance": bool(max_delta <= cfg.REPRODUCIBILITY_TOLERANCE),
        "per_step_abs_delta": deltas,
        "initial_state_reproduced":
            run["initial_state_sha256"] == v1_run["initial_state_sha256"],
        "batch_order_reproduced":
            run["batch_order_sha256_first_100"] == v1_run["batch_order_sha256_first_100"],
        "v1_selected_step": v1_ckpt_step,
        "v1_checkpoint_sha256": v1_run["checkpoint_sha256"],
        "v2_state_sha256_at_v1_selected_step": v2_state_at_v1_step,
        "weight_trajectory_bit_identical": weight_match,
        "v1_best_validation_cosine_error": float(v1_run["best_validation_cosine_error"]),
    }


def _parity_passed(p: Dict[str, Any]) -> bool:
    if not p.get("available"):
        return False
    return bool(p["shared_steps_covered"] and p["within_tolerance"]
                and p["initial_state_reproduced"] and p["batch_order_reproduced"]
                and p["weight_trajectory_bit_identical"])


# ---------------------------------------------------------------------------
# The full v2 run.
# ---------------------------------------------------------------------------

def run(out_dir: str = DEFAULT_OUT_DIR, *, protocol_path: str = DEFAULT_PROTOCOL,
        freeze_commit: str = "UNRECORDED", timestamp: str = "UNRECORDED",
        dataset_dir: str = D.DEFAULT_DATASET_DIR, v1_dir: str = V1_DIR,
        total_steps: int = TOTAL_TRAINING_STEPS,
        seeds: Optional[Sequence[int]] = None,
        schedule: Optional[Sequence[int]] = None) -> Dict[str, Any]:
    """Execute the complete v2 first look and write every result artifact."""
    SB._pin_threads()
    t_start = time.time()
    seeds = tuple(cfg.STAGE_B_SEEDS if seeds is None else seeds)
    sched = tuple(validation_schedule() if schedule is None else schedule)
    trained_steps = tuple(s for s in sched if s > 0)

    verification = D.verify_stage_a(dataset_dir=dataset_dir)
    v1 = load_v1(v1_dir)
    v1_exp = v1["experiment_manifest"]["content"]

    exp_path = os.path.join(out_dir, EXPERIMENT_MANIFEST_NAME)
    if not os.path.isfile(exp_path):
        raise D.StageBIntegrityError(
            "v2 freeze artifact missing; run the freeze step before the run step")
    with open(exp_path, encoding="utf-8") as fh:
        experiment_manifest = json.load(fh)
    if sha256_of(experiment_manifest["content"]) != experiment_manifest["manifest_sha256"]:
        raise D.StageBIntegrityError("v2 experiment manifest hash mismatch")
    if experiment_manifest["content"]["protocol"]["sha256"] != D.file_sha256(protocol_path):
        raise D.StageBIntegrityError("protocol file changed after freeze")
    verify_inheritance(experiment_manifest["content"], v1_exp)

    # The frozen manifest is BINDING on the run: the registered schedule and step budget are
    # read back from it, so a runtime argument cannot silently execute a different protocol.
    frozen_sched = experiment_manifest["content"]["validation_schedule"]
    registered_steps = tuple(frozen_sched["eligible_steps"])
    registered_budget = int(frozen_sched["total_training_steps"])
    if tuple(trained_steps) != registered_steps:
        raise D.StageBIntegrityError(
            "runtime validation schedule differs from the frozen registered schedule")
    if int(total_steps) != registered_budget:
        raise D.StageBIntegrityError(
            f"runtime step budget {total_steps} != registered {registered_budget}")

    train_ids = list(experiment_manifest["content"]["split"]["train_layout_ids"])
    val_ids = list(experiment_manifest["content"]["split"]["validation_layout_ids"])
    held_out = set(verification["held_out_layout_ids"])
    if (set(train_ids) | set(val_ids)) & held_out:
        raise D.StageBIntegrityError("a held-out layout appears in the v2 split")

    conditions = {cid: D.load_condition(cid, verification, dataset_dir=dataset_dir)
                  for cid, _ in cfg.CONDITIONS}
    pairing = D.assert_paired(conditions["primary"], conditions["duplicated"])
    action_support = D.verify_action_support(conditions["primary"].action)
    parts = {cid: {"train": c.subset(train_ids), "validation": c.subset(val_ids)}
             for cid, c in conditions.items()}

    os.makedirs(os.path.join(out_dir, "checkpoints"), exist_ok=True)
    os.makedirs(os.path.join(out_dir, "logs"), exist_ok=True)

    runs: List[Dict[str, Any]] = []
    cells: List[Dict[str, Any]] = []
    param_counts: Dict[str, int] = {}
    init_hashes: Dict[Tuple[str, int], str] = {}
    v1_shared = shared_steps_with_v1()

    for seed in seeds:
        for cid, _ in cfg.CONDITIONS:
            print(f"[stage-b-v2] training condition={cid} seed={seed} ...", flush=True)
            r = SB.train_one(cid, int(seed), parts[cid]["train"], parts[cid]["validation"],
                             max_steps=total_steps,
                             validation_steps=trained_steps,
                             stop_on_plateau=False,
                             state_hash_steps=v1_shared)
            # Plateau: inherited function on the v1-cadence subsequence (protocol §5).
            curve = {int(s): float(e) for s, e in r["val_history"]}
            v1_sub = [curve[s] for s in v1_shared if s in curve]
            r["plateau_v1_cadence_subsequence"] = bool(M.is_plateaued(v1_sub))
            r["plateau_full_v2_grid_diagnostic"] = bool(
                M.is_plateaued([e for _, e in r["val_history"]]))
            r["run_status"] = "ok" if r["plateau_v1_cadence_subsequence"] \
                else "optimization_unresolved"
            r["stopping_reason"] = "registered_step_budget_completed"
            r["plateaued"] = r["plateau_v1_cadence_subsequence"]
            r["parity_vs_v1"] = parity_against_v1(r, v1["metrics"])
            r["validation_schedule_followed"] = (
                [s for s, _ in r["val_history"]] == list(trained_steps))

            model = M.build_model(int(seed))
            model.load_state_dict(r["best_state"])
            param_counts[cid] = M.parameter_count(model)
            init_hashes[(cid, int(seed))] = r["initial_state_sha256"]

            ckpt_rel = os.path.join("checkpoints", f"{cid}_seed{seed}.pt")
            torch.save(r["best_state"], os.path.join(out_dir, ckpt_rel))
            r.pop("best_state")

            for lid in val_ids:
                cells.append(SB.evaluate_layout(model, parts[cid]["validation"],
                                                cid, int(seed), lid))
            r["checkpoint_path"] = ckpt_rel.replace("\\", "/")
            log_rel = os.path.join("logs", f"{cid}_seed{seed}_training_log.json")
            SB._write_json(os.path.join(out_dir, log_rel), r)
            r["log_path"] = log_rel.replace("\\", "/")
            runs.append(r)
            p = r["parity_vs_v1"]
            print(f"[stage-b-v2]   sel_step={r['selected_step']} "
                  f"val_cos={r['best_validation_cosine_error']:.6f} "
                  f"parity(max|d|={p.get('max_abs_delta')}, weights="
                  f"{p.get('weight_trajectory_bit_identical')}) "
                  f"({r['wall_clock_seconds']:.1f}s)", flush=True)

    parity_all = all(_parity_passed(r["parity_vs_v1"]) for r in runs)
    same_seed_init_identical = all(
        init_hashes[("primary", int(s))] == init_hashes[("duplicated", int(s))]
        for s in seeds)

    checks = {
        "1_corpus_integrity": True,
        "2_stage_a_immutability": None,
        "3_discovery_only": all(
            c["layout_id"] in verification["discovery_layout_ids"] for c in cells),
        "4_layout_separation": (not set(train_ids) & set(val_ids)
                                and sorted(train_ids + val_ids)
                                == sorted(verification["discovery_layout_ids"])),
        "5_held_out_exclusion": not (set(train_ids) | set(val_ids)
                                     | {c["layout_id"] for c in cells}) & held_out,
        "6_cross_arm_pairing": pairing["order_identical"] and pairing["actions_identical"],
        "7_frozen_encoder": True,
        "8_model_facing_locality": True,
        "9_capacity_match": len(set(param_counts.values())) == 1,
        "10_finite_computation": all(c["all_finite"] for c in cells) and all(
            np.isfinite([c["E_model"], c["E_copy"], c["E_shuffle"]]).all() for c in cells),
        "11_checkpoint_integrity": all(
            r["selected_step"] in trained_steps for r in runs),
        "12_reproducibility": parity_all,
        "same_seed_initialization_identical": same_seed_init_identical,
        # These four compare against the FROZEN manifest, not the runtime arguments.
        "v2_13_schedule_followed": all(
            [s for s, _ in r["val_history"]] == list(registered_steps) for r in runs),
        "v2_14_step_0_not_selected": all(
            r["selected_step"] > 0 and r["selected_step"] in registered_steps
            for r in runs),
        "v2_15_shared_step_parity_vs_v1": parity_all,
        "v2_16_inherited_settings_unchanged": True,
        "v2_17_all_runs_completed_budget": all(
            r["total_steps"] == registered_budget for r in runs),
    }
    hard = [k for k, v in checks.items() if v is False]
    if hard:
        status = "invalid"
    elif any(r["run_status"] == "optimization_unresolved" for r in runs):
        status = "complete_with_optimization_limit"
    else:
        status = "complete_exploratory"

    metrics = {
        "schema": "stage_b_v2_metrics",
        "schema_version": "stage-b-v2-metrics-1.0",
        "experiment_id": EXPERIMENT_ID,
        "parent_experiment_id": PARENT_EXPERIMENT_ID,
        "stage_b_status": status,
        "failed_checks": hard,
        "freeze_commit": freeze_commit,
        "source_commit": experiment_manifest["content"]["source_commit"],
        "protocol_sha256": experiment_manifest["content"]["protocol"]["sha256"],
        "authorization_sha256": experiment_manifest["content"]["authorization"]["sha256"],
        "experiment_manifest_sha256": experiment_manifest["manifest_sha256"],
        "validation_schedule": schedule_record(),
        "stage_a_verification": verification,
        "v1_reference": experiment_manifest["content"]["v1_reference"],
        "train_layout_ids": train_ids,
        "validation_layout_ids": val_ids,
        "held_out_layout_ids": sorted(held_out),
        "held_out_opened": False,
        "cross_arm_pairing": pairing,
        "action_support": action_support,
        "parameter_counts": param_counts,
        "runs": runs,
        "cells": cells,
        "aggregates": SB.aggregate(cells),
        "v1_v2_comparison": compare_with_v1(runs, cells, v1["metrics"]),
        "admissibility_checks": checks,
        "parity_all_runs_passed": parity_all,
        "environment": SB.environment_record(),
        "deterministic_settings": SB.deterministic_settings(),
        "total_wall_clock_seconds": round(time.time() - t_start, 3),
        "run_timestamp": timestamp,
    }
    SB._write_json(os.path.join(out_dir, METRICS_NAME), metrics)
    return metrics


# ---------------------------------------------------------------------------
# v1 vs v2 comparison.
# ---------------------------------------------------------------------------

def compare_with_v1(runs: Sequence[Dict[str, Any]], cells: Sequence[Dict[str, Any]],
                    v1_metrics: Dict[str, Any]) -> Dict[str, Any]:
    """Direct v1/v2 checkpoint and metric comparison (required report item 6/8)."""
    v1_runs = {(r["condition_id"], r["seed"]): r for r in v1_metrics["runs"]}
    v1_cells = {(c["condition_id"], c["seed"], c["layout_id"]): c
                for c in v1_metrics["cells"]}

    per_run = []
    for r in runs:
        k = (r["condition_id"], r["seed"])
        v1r = v1_runs.get(k)
        if v1r is None:
            continue
        per_run.append({
            "condition_id": r["condition_id"],
            "seed": r["seed"],
            "v1_selected_step": v1r["selected_step"],
            "v2_selected_step": r["selected_step"],
            "moved_earlier": r["selected_step"] < v1r["selected_step"],
            "v1_best_validation_cosine_error": v1r["best_validation_cosine_error"],
            "v2_best_validation_cosine_error": r["best_validation_cosine_error"],
            "validation_cosine_improvement":
                v1r["best_validation_cosine_error"] - r["best_validation_cosine_error"],
            "untrained_step0_error":
                r["untrained_residual_diagnostic"]["validation_cosine_error_untrained"],
        })

    per_cell = []
    for c in cells:
        k = (c["condition_id"], c["seed"], c["layout_id"])
        v1c = v1_cells.get(k)
        if v1c is None:
            continue
        per_cell.append({
            "condition_id": c["condition_id"], "seed": c["seed"],
            "layout_id": c["layout_id"],
            "v1_E_model": v1c["E_model"], "v2_E_model": c["E_model"],
            "delta_E_model": c["E_model"] - v1c["E_model"],
            "E_copy": c["E_copy"], "v1_E_copy": v1c["E_copy"],
            "E_copy_unchanged": abs(c["E_copy"] - v1c["E_copy"]) <= 1e-12,
            "v1_PSS": v1c["PSS"], "v2_PSS": c["PSS"], "delta_PSS": c["PSS"] - v1c["PSS"],
            "v1_ADI": v1c["ADI"], "v2_ADI": c["ADI"], "delta_ADI": c["ADI"] - v1c["ADI"],
            "v1_MSE": v1c["MSE"], "v2_MSE": c["MSE"],
        })

    v1_agg = v1_metrics["aggregates"]["per_condition"]
    steps = [p["v2_selected_step"] for p in per_run]
    earliest_eligible = min(trained_validation_steps())
    return {
        "per_run": per_run,
        "per_cell": per_cell,
        "v1_overall": {cid: v1_agg[cid]["overall_equal_weight"] for cid in v1_agg},
        "n_runs_moved_earlier": sum(1 for p in per_run if p["moved_earlier"]),
        "n_runs": len(per_run),
        "v2_selected_step_min": min(steps) if steps else None,
        "v2_selected_step_max": max(steps) if steps else None,
        "step_1000_was_the_minimum": all(p["v2_selected_step"] == 1000 for p in per_run),
        "left_censored_at_new_boundary": all(
            p["v2_selected_step"] == earliest_eligible for p in per_run),
        "any_run_left_censored_at_new_boundary": any(
            p["v2_selected_step"] == earliest_eligible for p in per_run),
        "earliest_eligible_step": earliest_eligible,
    }


def build_registry(out_dir: str = DEFAULT_OUT_DIR) -> Dict[str, Any]:
    """SHA-256 registry of every v2 output artifact."""
    entries = []
    for root, _dirs, files in os.walk(out_dir):
        for fn in sorted(files):
            if fn == REGISTRY_NAME:
                continue
            p = os.path.join(root, fn)
            entries.append({"path": os.path.relpath(p, out_dir).replace("\\", "/"),
                            "sha256": D.file_sha256(p), "bytes": os.path.getsize(p)})
    entries.sort(key=lambda e: e["path"])
    registry = {
        "schema": "stage_b_v2_artifact_registry",
        "schema_version": "stage-b-v2-registry-1.0",
        "experiment_id": EXPERIMENT_ID,
        "root": f"v0_2/experiments/{EXPERIMENT_ID}",
        "artifacts": entries, "n_artifacts": len(entries),
    }
    SB._write_json(os.path.join(out_dir, REGISTRY_NAME), registry)
    return registry


__all__ = [
    "EXPERIMENT_ID", "PARENT_EXPERIMENT_ID", "DEFAULT_OUT_DIR", "V1_DIR",
    "DEFAULT_PROTOCOL", "DEFAULT_AUTHORIZATION", "EXPERIMENT_MANIFEST_NAME",
    "METRICS_NAME", "REGISTRY_NAME", "TOTAL_TRAINING_STEPS",
    "validation_schedule", "trained_validation_steps", "shared_steps_with_v1",
    "schedule_record", "load_v1", "inherited_settings_fingerprint", "verify_inheritance",
    "freeze", "parity_against_v1", "run", "compare_with_v1", "build_registry",
]
