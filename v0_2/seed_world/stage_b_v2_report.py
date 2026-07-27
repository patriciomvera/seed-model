"""Render ``STAGE_B_FIRST_LOOK_V2.md`` from the v2 metrics artifact.

Generated, never hand-written, so every number in the report is the number that was emitted.
Language is constrained by ``docs/V0_2_STAGE_B_V2_PROTOCOL.md`` §7 and contract §12: v2 may
describe early optimization behaviour and how checkpoint localization affects the v1
descriptive metrics, and nothing more.
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List

from seed_world import stage_b_config as cfg
from seed_world import stage_b_v2 as V2

BOUNDARY = (
    "> Stage B v2 refines only the observation cadence of the v1 first look. It neither\n"
    "> selects the next morphology nor authorizes held-out evaluation, and it does not\n"
    "> propose a further experiment. The next experimental contract will be chosen only\n"
    "> after human review of this report."
)

_LABEL = {"primary": "primary binocular",
          "duplicated": "duplicated-channel capacity control"}


def _f(x: Any, n: int = 6) -> str:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return str(x)
    if v != v:
        return "undefined"
    return f"{v:.{n}f}"


def _yn(v: Any) -> str:
    if v is None:
        return "n/a"
    return "PASS" if v else "**FAIL**"


def render(m: Dict[str, Any], *, stage_a_immutable: bool | None = None,
           v1_immutable: bool | None = None) -> str:
    ver = m["stage_a_verification"]
    sch = m["validation_schedule"]
    cmp_ = m["v1_v2_comparison"]
    L: List[str] = []
    a = L.append

    a("# Stage B — First Look v2 (finer validation cadence)")
    a("")
    a(f"**Experiment id:** `{m['experiment_id']}`  ")
    a(f"**Parent:** `{m['parent_experiment_id']}` (frozen, unchanged)  ")
    a(f"**Status:** `stage_b_status = {m['stage_b_status']}`  ")
    a(f"**Run timestamp:** {m['run_timestamp']}  ")
    a(f"**Source commit:** `{m['source_commit']}`  ")
    a(f"**Freeze commit:** `{m['freeze_commit']}`")
    a("")
    a("v2 changes **only the validation schedule**. It answers where the validation minimum "
      "actually lies before and around step 1,000 — v1 validated every 1,000 steps, so step "
      "1,000 was its first eligible checkpoint and was selected in 6/6 runs, leaving the "
      "minimum left-censored.")
    a("")
    a("---")
    a("")

    # ------------------------------------------------------------------ 8. Headline answer
    a("## 1. The question, answered")
    a("")
    steps = [p["v2_selected_step"] for p in cmp_["per_run"]]
    a(f"**Was step 1,000 the actual minimum on the finer grid?** "
      f"**{'Yes' if cmp_['step_1000_was_the_minimum'] else 'No'}** — "
      f"the v2 selected checkpoint moved earlier in "
      f"**{cmp_['n_runs_moved_earlier']} of {cmp_['n_runs']}** runs.")
    a("")
    if not cmp_["step_1000_was_the_minimum"]:
        a(f"**Where is the earliest observed minimum?** Selected steps span "
          f"**{cmp_['v2_selected_step_min']:,} – {cmp_['v2_selected_step_max']:,}**; the "
          f"earliest selected step across the six runs is "
          f"**{min(steps):,}**.")
        a("")
    if cmp_["left_censored_at_new_boundary"]:
        a(f"> **The minimum remains left-censored at the new boundary.** Every run selected "
          f"step {cmp_['earliest_eligible_step']}, the earliest eligible checkpoint on the "
          f"registered grid, so the finer grid still does not bracket the minimum from "
          f"below. This is reported as a fact; no further experiment is created or proposed.")
        a("")
    elif cmp_["any_run_left_censored_at_new_boundary"]:
        n_cens = sum(1 for p in cmp_["per_run"]
                     if p["v2_selected_step"] == cmp_["earliest_eligible_step"])
        a(f"> **Partial left-censoring:** {n_cens} of {cmp_['n_runs']} runs selected step "
          f"{cmp_['earliest_eligible_step']}, the earliest eligible checkpoint, so for those "
          f"runs the minimum is not bracketed from below. Reported as a fact; no further "
          f"experiment is created or proposed.")
        a("")
    else:
        a(f"The minimum is **bracketed on both sides** for all runs: every selected step lies "
          f"strictly inside the registered grid (earliest eligible step is "
          f"{cmp_['earliest_eligible_step']}).")
        a("")

    d_pss = [c["delta_PSS"] for c in cmp_["per_cell"]]
    d_em = [c["delta_E_model"] for c in cmp_["per_cell"]]
    a(f"**Did finer selection materially change the reported metrics?** Across the twelve "
      f"condition × seed × layout units, `E_model` changed by "
      f"{min(d_em):+.6f} to {max(d_em):+.6f} and PSS by {min(d_pss):+.6f} to "
      f"{max(d_pss):+.6f}. `E_copy` is model-independent and is unchanged in "
      f"{sum(1 for c in cmp_['per_cell'] if c['E_copy_unchanged'])}/"
      f"{len(cmp_['per_cell'])} units. Full tables in §6 and §7.")
    a("")
    a("---")
    a("")

    # ------------------------------------------------------------------ 2. Schedule
    a("## 2. The registered validation schedule")
    a("")
    a("| Segment | Steps | Count | Eligible for selection |")
    a("|---|---|---:|---|")
    a("| Untrained diagnostic | `0` | 1 | **No** |")
    a("| Fine early grid | `100, 200, …, 2000` (every 100) | 20 | Yes |")
    a("| Coarse tail | `3000, 4000, …, 20000` (every 1,000) | 18 | Yes |")
    a(f"| **Total** | | **{sch['n_evaluations']}** | **{sch['n_eligible']} eligible** |")
    a("")
    a(f"- Checkpoint eligibility begins at step **{sch['eligibility_begins_at']}**; step 0 is "
      "diagnostic only and can never be selected.")
    a(f"- Selection rule: {sch['selection_rule']}.")
    a(f"- Total training steps: **{sch['total_training_steps']:,}** — unchanged from v1.")
    a(f"- Steps shared with v1 (the parity grid): **{sch['n_shared_with_v1']}** "
      f"(`1000, 2000, …, 20000`).")
    a("")
    a("**Plateau under a changed cadence.** The inherited v0.1 plateau rule counts "
      "*evaluations*, not steps, so it is cadence-dependent by construction: on the v2 grid "
      "its 20-evaluation minimum falls at step 2,000 rather than 20,000. Per protocol §5, "
      "stopping is therefore by the registered 20,000-step budget; the plateau function is "
      "applied to the v1-cadence subsequence (steps 1000…20000), which reproduces v1's "
      "determination exactly and sets `run_status`; and the full-grid plateau is reported "
      "below as a labelled diagnostic only.")
    a("")
    a("---")
    a("")

    # ------------------------------------------------------------------ 3. Integrity
    a("## 3. Integrity and hashes")
    a("")
    a("| Artifact | SHA-256 |")
    a("|---|---|")
    a(f"| v2 protocol (`docs/V0_2_STAGE_B_V2_PROTOCOL.md`) | `{m['protocol_sha256']}` |")
    a(f"| v2 authorization (provenance record) | `{m['authorization_sha256']}` |")
    a(f"| v2 experiment manifest (content) | `{m['experiment_manifest_sha256']}` |")
    a(f"| v1 experiment manifest (content, inherited) | "
      f"`{m['v1_reference']['experiment_manifest_sha256']}` |")
    a(f"| v1 split manifest (content, **reused**) | "
      f"`{m['v1_reference']['split_manifest_sha256']}` |")
    a(f"| v1 metrics (file, comparison source) | "
      f"`{m['v1_reference']['metrics_file_sha256']}` |")
    a(f"| Layout manifest (content) | `{ver['layout_manifest_sha256']}` |")
    a(f"| Primary morphology manifest | `{ver['primary_morphology_manifest_sha256']}` |")
    a(f"| Duplicated morphology manifest | `{ver['duplicated_morphology_manifest_sha256']}` |")
    a(f"| Encoder manifest | `{ver['encoder_manifest_sha256']}` |")
    a(f"| Encoder weights (`param_sha256`) | `{ver['encoder_param_sha256']}` |")
    a(f"| Perception-pipeline manifest | `{ver['perception_pipeline_manifest_sha256']}` |")
    a(f"| Policy manifest | `{ver['policy_manifest_hash']}` |")
    a(f"| `dataset_manifest.json` (file) | `{ver['dataset_manifest_sha256']}` |")
    for arm in ver["arms"].values():
        a(f"| `{arm['payload_file']}` (file) | `{arm['payload_sha256']}` |")
        a(f"| `{arm['provenance_file']}` (file) | `{arm['provenance_sha256']}` |")
    a("")
    a(f"**Split (reused from v1, not recreated).** Train: "
      f"{', '.join('`' + x + '`' for x in m['train_layout_ids'])}. Validation: "
      f"{', '.join('`' + x + '`' for x in m['validation_layout_ids'])}.")
    a("")
    a(f"**Held-out (4, sealed):** "
      f"{', '.join('`' + x + '`' for x in m['held_out_layout_ids'])}. Their IDs were read "
      "from the verified layout manifest **for exclusion only**. No held-out payload, "
      "latent, geometry, sidecar record, or encoded content was loaded, summarized, or "
      "evaluated. There is no Stage B test score.")
    a("")
    a(f"- Held-out opened: **{'yes' if m['held_out_opened'] else 'no'}**")
    if stage_a_immutable is not None:
        a(f"- `datasets/discovery_small_v1/` byte-identical: "
          f"**{'yes' if stage_a_immutable else 'NO'}**")
    if v1_immutable is not None:
        a(f"- `experiments/stage_b_first_look_v1/` byte-identical: "
          f"**{'yes' if v1_immutable else 'NO'}**")
    a("")
    a("### Admissibility checks")
    a("")
    a("| # | Check | Result |")
    a("|---|---|---|")
    names = {
        "1_corpus_integrity": "Corpus integrity — all hashes verify",
        "2_stage_a_immutability": "Stage A immutability — no byte changed",
        "3_discovery_only": "Discovery-only use",
        "4_layout_separation": "Layout separation — disjoint and exhaustive",
        "5_held_out_exclusion": "Held-out exclusion",
        "6_cross_arm_pairing": "Cross-arm pairing",
        "7_frozen_encoder": "Frozen encoder — stored latents only",
        "8_model_facing_locality": "Model-facing locality",
        "9_capacity_match": "Capacity match",
        "10_finite_computation": "Finite computation",
        "11_checkpoint_integrity": "Checkpoint integrity — selected step is on the grid",
        "12_reproducibility": "Reproducibility (v1 parity)",
        "same_seed_initialization_identical": "Same-seed initialization identical across arms",
        "v2_13_schedule_followed": "v2: validation ran exactly the registered schedule",
        "v2_14_step_0_not_selected": "v2: step 0 never selected (diagnostic only)",
        "v2_15_shared_step_parity_vs_v1": "v2: shared-step parity with v1",
        "v2_16_inherited_settings_unchanged": "v2: inherited settings fingerprint unchanged",
        "v2_17_all_runs_completed_budget": "v2: all runs completed the 20,000-step budget",
    }
    checks = dict(m["admissibility_checks"])
    if stage_a_immutable is not None:
        checks["2_stage_a_immutability"] = stage_a_immutable
    for i, (k, label) in enumerate(names.items(), start=1):
        a(f"| {i} | {label} | {_yn(checks.get(k))} |")
    a("")
    a("---")
    a("")

    # ------------------------------------------------------------------ 4. Parity
    a("## 4. Shared-step parity between v1 and v2")
    a("")
    a("Extra validation calls must not alter training. Validation runs under `no_grad` in "
      "`eval()` mode, restores `train()` mode, consumes no randomness, and never touches the "
      "batch generator or optimizer. That is verified, not assumed:")
    a("")
    a("| Condition | Seed | Shared steps | max abs Δ | Exact at all shared steps | "
      "Init hash | Batch order | Weights @ v1 step bit-identical |")
    a("|---|---|---:|---|---|---|---|---|")
    for r in m["runs"]:
        p = r["parity_vs_v1"]
        a(f"| {_LABEL[r['condition_id']]} | {r['seed']} | {p['n_shared_steps']} | "
          f"{p['max_abs_delta']:.3e} | {'yes' if p['exact_match_all_shared_steps'] else 'NO'} "
          f"| {'match' if p['initial_state_reproduced'] else 'MISMATCH'} | "
          f"{'match' if p['batch_order_reproduced'] else 'MISMATCH'} | "
          f"{'yes' if p['weight_trajectory_bit_identical'] else 'NO'} |")
    a("")
    a(f"**Parity result: {'PASS' if m['parity_all_runs_passed'] else 'FAIL'}** — "
      f"all {len(m['runs'])} runs. The weight check compares the SHA-256 of the v2 model "
      "state at step 1,000 against v1's committed checkpoint hash; since v1 selected step "
      "1,000 in every run, this is a bit-level comparison of the weight trajectory, not just "
      "of a scalar metric.")
    a("")
    a("---")
    a("")

    # ------------------------------------------------------------------ 5. Runs
    a("## 5. Run status and per-run results")
    a("")
    a("| Condition | Seed | Status | Stopping | Total steps | Selected step | "
      "Val. cosine @ selected | Untrained step-0 error | Plateau (v1 subgrid) | "
      "Plateau (full grid, diag.) | Wall-clock (s) |")
    a("|---|---|---|---|---|---|---|---|---|---|---|")
    for r in m["runs"]:
        u = r["untrained_residual_diagnostic"]["validation_cosine_error_untrained"]
        a(f"| {_LABEL[r['condition_id']]} | {r['seed']} | `{r['run_status']}` | "
          f"`{r['stopping_reason']}` | {r['total_steps']:,} | **{r['selected_step']:,}** | "
          f"{_f(r['best_validation_cosine_error'])} | {_f(u)} | "
          f"{r['plateau_v1_cadence_subsequence']} | "
          f"{r['plateau_full_v2_grid_diagnostic']} | {r['wall_clock_seconds']:.1f} |")
    a("")
    a(f"Device: **{m['environment']['device']}** ({m['environment']['processor']}, "
      f"{m['environment']['torch_num_threads']} torch threads). Total wall-clock: "
      f"**{m['total_wall_clock_seconds']:.1f} s**. Parameter count per model: "
      f"**{list(m['parameter_counts'].values())[0]:,}**, identical across arms.")
    a("")
    a("---")
    a("")

    # ------------------------------------------------------------------ 6. Curves
    a("## 6. Learning curves")
    a("")
    a("Complete machine-readable curves for every condition and seed are in "
      "`stage_b_v2_metrics.json` (`runs[].val_history`) and in `logs/`. The early segment "
      "is reproduced here because it is the object of this experiment.")
    a("")
    for r in m["runs"]:
        u = r["untrained_residual_diagnostic"]["validation_cosine_error_untrained"]
        early = [(s, e) for s, e in r["val_history"] if s <= 2000]
        a(f"**{_LABEL[r['condition_id']]}, seed {r['seed']}** — step 0 (untrained): "
          f"{u:.6f}")
        a("")
        a("| Step | " + " | ".join(str(s) for s, _ in early) + " |")
        a("|---" * (len(early) + 1) + "|")
        a("| Val. cosine | " + " | ".join(f"{e:.6f}" for _, e in early) + " |")
        a("")
    a("Tail values (steps 3,000–20,000) are in the machine-readable artifacts.")
    a("")
    a("---")
    a("")

    # ------------------------------------------------------------------ 7. Measurements
    a("## 7. Validation measurements at the v2-selected checkpoints")
    a("")
    a("Each unit is one (condition × seed × validation layout). Raw numerators and "
      "denominators accompany every normalized metric.")
    a("")
    a("| Condition | Seed | Layout | n | `E_model` | `E_copy` | PSS | `E_shuffle` | ADI | "
      "MSE | MSE L | MSE R |")
    a("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for c in m["cells"]:
        a(f"| {_LABEL[c['condition_id']]} | {c['seed']} | `{c['layout_id']}` | "
          f"{c['n_transitions']} | {_f(c['E_model'])} | {_f(c['E_copy'])} | "
          f"{_f(c['PSS'])} | {_f(c['E_shuffle'])} | {_f(c['ADI'])} | {_f(c['MSE'])} | "
          f"{_f(c['MSE_left'])} | {_f(c['MSE_right'])} |")
    a("")
    a("`PSS = 1 − E_model/E_copy` and `ADI = 1 − E_model/E_shuffle`; both numerator and "
      "denominator are tabulated above, so no ratio is read without its denominator.")
    a("")
    agg = m["aggregates"]
    a("### Equal-weight descriptive aggregates")
    a("")
    a("| Condition | `E_model` | `E_copy` | PSS | PSS min | PSS max | `E_shuffle` | ADI | "
      "MSE |")
    a("|---|---|---|---|---|---|---|---|---|")
    for cid, _ in cfg.CONDITIONS:
        o = agg["per_condition"][cid]
        ov = o["overall_equal_weight"]
        a(f"| {_LABEL[cid]} | {_f(ov['E_model'])} | {_f(ov['E_copy'])} | {_f(ov['PSS'])} | "
          f"{_f(o['PSS_min'])} | {_f(o['PSS_max'])} | {_f(ov['E_shuffle'])} | "
          f"{_f(ov['ADI'])} | {_f(ov['MSE'])} |")
    a("")
    a("### Paired primary-minus-duplicated contrasts")
    a("")
    a("| Seed | Layout | `ΔE_model` | `ΔPSS` | `ΔADI` | `E_copy` primary | "
      "`E_copy` duplicated |")
    a("|---|---|---|---|---|---|---|")
    for r in agg["paired_contrasts"]:
        a(f"| {r['seed']} | `{r['layout_id']}` | {_f(r['delta_E_model'])} | "
          f"{_f(r['delta_PSS'])} | {_f(r['delta_ADI'])} | {_f(r['E_copy_primary'])} | "
          f"{_f(r['E_copy_duplicated'])} |")
    a("")
    s = agg["paired_contrast_summary"]
    a(f"Mean `ΔE_model` = {_f(s['mean_delta_E_model'])}; mean `ΔPSS` = "
      f"{_f(s['mean_delta_PSS'])}. The primary arm had the lower error in "
      f"**{s['n_units_primary_lower_error']} of {s['n_units']}** paired units. The arms do "
      "not share a copy-last denominator, so `ΔE_model` and `ΔPSS` need not agree in sign; "
      "neither is read without the other. No significance threshold is applied, no p-value "
      "is computed, transitions are not treated as independent replicates, and no verdict is "
      "issued.")
    a("")
    a("---")
    a("")

    # ------------------------------------------------------------------ 8. v1 vs v2
    a("## 8. Direct v1 / v2 comparison")
    a("")
    a("### Checkpoint comparison")
    a("")
    a("| Condition | Seed | v1 step | v2 step | Moved earlier | v1 val. cosine | "
      "v2 val. cosine | Improvement |")
    a("|---|---|---|---|---|---|---|---|")
    for p in cmp_["per_run"]:
        a(f"| {_LABEL[p['condition_id']]} | {p['seed']} | {p['v1_selected_step']:,} | "
          f"**{p['v2_selected_step']:,}** | {'yes' if p['moved_earlier'] else 'no'} | "
          f"{_f(p['v1_best_validation_cosine_error'])} | "
          f"{_f(p['v2_best_validation_cosine_error'])} | "
          f"{_f(p['validation_cosine_improvement'])} |")
    a("")
    a("### Metric comparison, per unit")
    a("")
    a("| Condition | Seed | Layout | v1 `E_model` | v2 `E_model` | `ΔE_model` | `E_copy` "
      "(unchanged) | v1 PSS | v2 PSS | `ΔPSS` | v1 ADI | v2 ADI |")
    a("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for c in cmp_["per_cell"]:
        a(f"| {_LABEL[c['condition_id']]} | {c['seed']} | `{c['layout_id']}` | "
          f"{_f(c['v1_E_model'])} | {_f(c['v2_E_model'])} | {_f(c['delta_E_model'])} | "
          f"{_f(c['E_copy'])} | {_f(c['v1_PSS'])} | {_f(c['v2_PSS'])} | "
          f"{_f(c['delta_PSS'])} | {_f(c['v1_ADI'])} | {_f(c['v2_ADI'])} |")
    a("")
    a("`E_copy` is a property of the corpus, not of the model, and is therefore identical in "
      "v1 and v2 by construction — it is shown to keep every PSS ratio readable with its "
      "denominator.")
    a("")
    a("---")
    a("")

    # ------------------------------------------------------------------ 9. Limits
    a("## 9. Interpretation limits")
    a("")
    a("v2 describes **early optimization behaviour** and **how checkpoint localization "
      "affects the v1 descriptive metrics**. Nothing more.")
    a("")
    a("It does **not** declare either morphology superior; does not attribute any difference "
      "to binocular disparity, parallax, separation, panorama, or any other single "
      "mechanism; adds no p-values and treats no transitions as independent replicates; "
      "changes no split and adds no cross-validation, layouts, or held-out access; tunes no "
      "architecture, loss, learning rate, optimizer, batch size, or training duration; "
      "introduces no new baseline or morphology configuration; and proposes no further "
      "experiment.")
    a("")
    a("The primary-versus-duplicated contrast remains what it was in v1: the full tested "
      "binocular morphology package against a capacity-matched duplicated input, bundling "
      "five differences and isolating no single mechanism. Every non-claim in contract §12 "
      "is inherited without exception. As in contract §0.1, Stage B is an engineering "
      "milestone: v2 passes no Phase 2 self-gate and runs no Phase 3 screen.")
    a("")
    a("---")
    a("")
    a("## 10. Boundary")
    a("")
    a(BOUNDARY)
    a("")
    return "\n".join(L) + "\n"


def write_report(metrics: Dict[str, Any], path: str, *,
                 stage_a_immutable: bool | None = None,
                 v1_immutable: bool | None = None) -> str:
    text = render(metrics, stage_a_immutable=stage_a_immutable, v1_immutable=v1_immutable)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    return path


def load_metrics(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


__all__ = ["BOUNDARY", "render", "write_report", "load_metrics"]
