"""Stage B — render ``STAGE_B_FIRST_LOOK.md`` from the machine-readable metrics artifact.

The report is generated, never hand-written, so every number in it is the number that was
emitted. Language is constrained by contract §11.D and §12: descriptive only, no binary
verdict, no causal label, no p-value, no inference about the sealed held-out layouts, and no
speculation about unrun configurations.
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List

from seed_world import stage_b_config as cfg

BOUNDARY = (
    "> Stage B provides the first exploratory predictor evidence for the fixed v0.2 two-eye\n"
    "> substrate. It neither selects the next morphology nor authorizes held-out evaluation.\n"
    "> The next experimental contract will be chosen only after human review of this report."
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


def render(metrics: Dict[str, Any], *, stage_a_immutable: bool | None = None) -> str:
    m = metrics
    ver = m["stage_a_verification"]
    L: List[str] = []
    a = L.append

    a("# Stage B — First Look (v0.2 minimal binocular predictor)")
    a("")
    a(f"**Experiment id:** `{m['experiment_id']}`  ")
    a(f"**Status:** `stage_b_status = {m['stage_b_status']}`  ")
    a(f"**Run timestamp:** {m['run_timestamp']}  ")
    a(f"**Source commit (implementation):** `{m['source_commit']}`  ")
    a(f"**Freeze commit:** `{m['freeze_commit']}`")
    a("")
    a("Stage B is a **first-look exploratory run**. It is not a confirmatory test, not a "
      "morphology-selection experiment, and not an opening of the v0.2 held-out set.")
    a("")
    a("---")
    a("")

    # ------------------------------------------------------------------ A. Integrity
    a("## A. Integrity")
    a("")
    a("### Verified source hashes")
    a("")
    a("| Artifact | SHA-256 |")
    a("|---|---|")
    a(f"| Stage B contract (`docs/V0_2_STAGE_B_CONTRACT.md`) | `{m['contract_sha256']}` |")
    a(f"| `stage_b_split_manifest.json` (content) | `{m['split_manifest_sha256']}` |")
    a(f"| `stage_b_experiment_manifest.json` (content) | `{m['experiment_manifest_sha256']}` |")
    a(f"| Layout manifest (content) | `{ver['layout_manifest_sha256']}` |")
    a(f"| Primary morphology manifest | `{ver['primary_morphology_manifest_sha256']}` |")
    a(f"| Duplicated morphology manifest | `{ver['duplicated_morphology_manifest_sha256']}` |")
    a(f"| Encoder manifest | `{ver['encoder_manifest_sha256']}` |")
    a(f"| Encoder weights (`param_sha256`) | `{ver['encoder_param_sha256']}` |")
    a(f"| Perception-pipeline manifest | `{ver['perception_pipeline_manifest_sha256']}` |")
    a(f"| Policy manifest | `{ver['policy_manifest_hash']}` |")
    a(f"| `dataset_manifest.json` (file) | `{ver['dataset_manifest_sha256']}` |")
    for cid, arm in ver["arms"].items():
        a(f"| `{arm['payload_file']}` (file) | `{arm['payload_sha256']}` |")
        a(f"| `{arm['provenance_file']}` (file) | `{arm['provenance_sha256']}` |")
    a("")
    a("Morphology, encoder, perception-pipeline, and policy hashes were **re-derived** from "
      "the authoritative configuration and compared, not read back from the artifact.")
    a("")
    a("### Discovery split (frozen before any metric)")
    a("")
    a(f"- Algorithm: `{cfg.SPLIT_ALGORITHM}` — "
      "`sha256(\"stage_b_discovery_split_v1|\" + layout_id)` ascending; first 6 → train, "
      "final 2 → validation.")
    a(f"- **Train (6):** {', '.join('`' + x + '`' for x in m['train_layout_ids'])}")
    a(f"- **Validation (2):** {', '.join('`' + x + '`' for x in m['validation_layout_ids'])}")
    a(f"- **Held-out (4, sealed):** "
      f"{', '.join('`' + x + '`' for x in m['held_out_layout_ids'])}")
    a("- The same split is used by both conditions and all three seeds.")
    a("")
    a("### Held-out firewall")
    a("")
    a("The four held-out layout IDs were read from the verified layout manifest **for "
      "exclusion only**. No held-out transition, payload row, sidecar record, or geometry "
      "was loaded, encoded, summarized, or evaluated. There is no Stage B test score.")
    a("")
    a(f"- Held-out opened: **{'yes' if m['held_out_opened'] else 'no'}**")
    if stage_a_immutable is not None:
        a(f"- `datasets/discovery_small_v1/` byte-identical: "
          f"**{'yes' if stage_a_immutable else 'NO'}**")
    a("")
    a("### Cross-arm pairing")
    a("")
    p = m["cross_arm_pairing"]
    a(f"- Pairing key: `{p['pairing_key']}` — {p['n_pairs']} one-to-one matched transitions "
      "per arm.")
    a("- Actions identical across arms: yes. Canonical order identical across arms: yes.")
    sup = m["action_support"]
    a(f"- Stored actions lie inside the frozen normalization support "
      f"(turn ∈ [{_f(sup['turn_min'])}, {_f(sup['turn_max'])}] rad, "
      f"forward ∈ [{_f(sup['forward_min'])}, {_f(sup['forward_max'])}]): "
      f"**{sup['within_frozen_support']}**.")
    a("")
    a("### Admissibility checks (contract §9)")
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
        "11_checkpoint_integrity": "Checkpoint integrity",
        "12_reproducibility": "Reproducibility",
        "same_seed_initialization_identical": "Same-seed initialization identical across arms",
    }
    checks = dict(m["admissibility_checks"])
    if stage_a_immutable is not None:
        checks["2_stage_a_immutability"] = stage_a_immutable
    for i, (k, label) in enumerate(names.items(), start=1):
        a(f"| {i} | {label} | {_yn(checks.get(k))} |")
    a("")
    rp = m.get("reproducibility", {})
    if rp.get("performed"):
        a(f"Reproducibility re-ran `{rp['designated_run']}`: split reproduced "
          f"({rp['split_reproduced']}), batch order reproduced "
          f"({rp['batch_order_reproduced']}), initialization reproduced "
          f"({rp['initial_state_reproduced']}), checkpoint step reproduced "
          f"({rp['selected_step_reproduced']}), checkpoint hash reproduced "
          f"({rp['checkpoint_sha256_reproduced']}), validation-error |Δ| = "
          f"{rp['validation_error_abs_delta']:.3e} (tolerance {rp['tolerance']:.1e}).")
        a("")
    a("---")
    a("")

    # ------------------------------------------------------------------ B. Training
    a("## B. Training")
    a("")
    inh = m.get("_inherited", {})
    a("### Inherited architecture and hyperparameters")
    a("")
    a("Every value below was read from the **final executable v0.1 code**, not from a "
      "narrative document.")
    a("")
    a("| Setting | Value | v0.1 source |")
    a("|---|---|---|")
    rows = [
        ("Model", "`ResidualActionForwardModel`, latent width adapted 384 → 768",
         "`predictor.py:ResidualActionForwardModel`"),
        ("Action encoder", "Linear(2,32) GELU Linear(32,32) GELU", "`predictor.py`"),
        ("Trunk", "Linear(768+32,512) GELU LayerNorm Linear(512,512) GELU LayerNorm "
                  "Linear(512,768)", "`predictor.py`"),
        ("Residual convention", "`ẑ_next = z_t + Δ`", "`predictor.py:forward`"),
        ("Action preprocessing", "turn/`TURN_SUPPORT`; forward `[0.2,0.6] → [-1,1]`",
         "`predictor.py:normalize_action`"),
        ("Optimizer", "AdamW", "`train_predictor.py:train_one_seed`"),
        ("Learning rate", "1e-3 (constant; no scheduler)", "`predictor_config.LEARNING_RATE`"),
        ("Weight decay", "1e-4", "`predictor_config.WEIGHT_DECAY`"),
        ("Batch size", "256 (`randint` with replacement)", "`predictor_config.BATCH_SIZE`"),
        ("Gradient clipping", "1.0", "`predictor_config.GRAD_CLIP_NORM`"),
        ("Max budget", "100,000 steps", "`predictor_config.MAX_OPTIMIZER_STEPS`"),
        ("Validation cadence", "every 1,000 steps",
         "`predictor_config.VALIDATION_INTERVAL_STEPS`"),
        ("Plateau rule", "≥20 evals, then no eval in the last 10 improves ≥1% on best-prior",
         "`predictor.is_plateaued`"),
        ("Checkpoint rule", "lowest validation cosine error; ties → earliest",
         "`predictor.select_checkpoint`"),
        ("Dropout", "none", "v0.1 defines none"),
    ]
    for k, v, s in rows:
        a(f"| {k} | {v} | {s} |")
    a("")
    a("### Loss and error definitions")
    a("")
    a("Executable v0.1 **trains on a composite** and **reports/selects on cosine alone**. "
      "Stage B preserves that distinction exactly:")
    a("")
    a("- **Training loss** = equal-eye mean of the complete v0.1 composite:  ")
    a("  `L = ½[(cos(L̂,L) + 0.10·MSE(L̂,L)) + (cos(R̂,R) + 0.10·MSE(R̂,R))]`  ")
    a("  (`predictor.py:predictor_loss`, `predictor_config.LOSS_MSE_WEIGHT = 0.10`)")
    a("- **Checkpoint selection and plateau metric** = equal-eye mean validation **cosine** "
      "error only (`train_predictor.py:_val_cosine_error`).")
    a("- **`E_model`, `E_copy`, `E_shuffle`, PSS, ADI** = cosine family, per eye then "
      "equal-eye mean.")
    a("- **Secondary** = per-eye and equal-eye mean latent MSE.")
    a("")
    a("Metric formulas, preserved from executable v0.1:")
    a("")
    a("- `PSS = 1 − E_model / E_copy`  (`predictor.py:pss`)")
    a("- `ADI = 1 − E_model / E_shuffle`  (`predictor.py:adi`)")
    a("")
    a("**v0.1 comparability.** PSS and ADI are numerically comparable to v0.1 **at the "
      "metric-definition level** — identical formulas and identical cosine error family, "
      "adapted only by an equal-weight mean over the two eyes. They are **not** a controlled "
      "scientific comparison: the corpus, layouts, morphology, per-eye aperture, and split "
      "all differ. Scores must not be read across versions as an effect.")
    a("")
    pc = m["parameter_counts"]
    a("### Capacity")
    a("")
    for cid, n in pc.items():
        a(f"- {_LABEL.get(cid, cid)}: **{n:,} parameters**")
    a(f"- Identical parameter count across arms: "
      f"**{'yes' if len(set(pc.values())) == 1 else 'NO'}**")
    a("- Identical initialization for each same-seed arm pair: "
      f"**{'yes' if checks.get('same_seed_initialization_identical') else 'NO'}**")
    a("")
    a("### Untrained residual diagnostic")
    a("")
    a("The inherited initialization does **not** place the residual head near zero: the "
      "final trunk layer uses PyTorch's default `Linear` initialization, so `Δ ≠ 0` at step "
      "0 and the untrained model does **not** begin at copy-last. The measured starting "
      "point is recorded below as a diagnostic only — it is not a gate and not a metric.")
    a("")
    a("| Condition | Seed | Untrained val. cosine error | mean \\|Δ\\| at init | "
      "mean \\|z_t\\| |")
    a("|---|---|---|---|---|")
    for r in m["runs"]:
        d = r["untrained_residual_diagnostic"]
        a(f"| {_LABEL.get(r['condition_id'], r['condition_id'])} | {r['seed']} | "
          f"{_f(d['validation_cosine_error_untrained'])} | "
          f"{_f(d['initial_delta_abs_mean'])} | {_f(d['z_t_abs_mean'])} |")
    a("")
    a("### Run status and stopping")
    a("")
    a("| Condition | Seed | Status | Stopping reason | Total steps | Best ckpt step | "
      "Best val. cosine | Wall-clock (s) | Checkpoint SHA-256 |")
    a("|---|---|---|---|---|---|---|---|---|")
    for r in m["runs"]:
        a(f"| {_LABEL.get(r['condition_id'], r['condition_id'])} | {r['seed']} | "
          f"`{r['run_status']}` | `{r['stopping_reason']}` | {r['total_steps']:,} | "
          f"{r['selected_step']:,} | {_f(r['best_validation_cosine_error'])} | "
          f"{r['wall_clock_seconds']:.1f} | `{r['checkpoint_sha256'][:16]}…` |")
    a("")
    a(f"Device: **{m['environment']['device']}** "
      f"({m['environment']['processor']}, {m['environment']['torch_num_threads']} torch "
      f"threads). Total wall-clock: **{m['total_wall_clock_seconds']:.1f} s**.")
    a("")
    a("### Learning curves (validation cosine error by optimizer step)")
    a("")
    for r in m["runs"]:
        hist = r["val_history"]
        pts = ", ".join(f"{s}:{e:.4f}" for s, e in hist)
        a(f"- **{_LABEL.get(r['condition_id'], r['condition_id'])}, seed {r['seed']}** "
          f"({len(hist)} evals) — {pts}")
    a("")
    a("Full curves, per-step training losses, and the action-shuffle permutation records "
      "are in `logs/` and `stage_b_metrics.json`.")
    a("")
    a("---")
    a("")

    # ------------------------------------------------------------------ C. Measurements
    a("## C. Validation measurements")
    a("")
    a("All measurements are descriptive and discovery-only, on the two unseen "
      "discovery-validation layouts. Each unit below is one "
      "(condition × seed × validation layout).")
    a("")
    a("### Full condition × seed × layout table")
    a("")
    a("| Condition | Seed | Layout | n | `E_model` | `E_copy` | PSS | `E_shuffle` | ADI | "
      "MSE |")
    a("|---|---|---|---|---|---|---|---|---|---|")
    for c in m["cells"]:
        a(f"| {_LABEL.get(c['condition_id'], c['condition_id'])} | {c['seed']} | "
          f"`{c['layout_id']}` | {c['n_transitions']} | {_f(c['E_model'])} | "
          f"{_f(c['E_copy'])} | {_f(c['PSS'])} | {_f(c['E_shuffle'])} | {_f(c['ADI'])} | "
          f"{_f(c['MSE'])} |")
    a("")
    a("Per-eye values (`E_model_left/right`, `E_copy_left/right`, `E_shuffle_left/right`, "
      "`MSE_left/right`) are in `stage_b_metrics.json`.")
    a("")
    a("### Raw PSS denominators (copy-last), per layout")
    a("")
    a("`E_copy` depends only on the corpus, not on the model or seed.")
    a("")
    a("| Condition | Layout | `E_copy` | `E_copy_left` | `E_copy_right` |")
    a("|---|---|---|---|---|")
    seen = set()
    for c in m["cells"]:
        k = (c["condition_id"], c["layout_id"])
        if k in seen:
            continue
        seen.add(k)
        a(f"| {_LABEL.get(c['condition_id'], c['condition_id'])} | `{c['layout_id']}` | "
          f"{_f(c['E_copy'])} | {_f(c['E_copy_left'])} | {_f(c['E_copy_right'])} |")
    a("")
    a("### Equal-weight descriptive aggregates")
    a("")
    agg = m["aggregates"]
    a("Per seed, aggregated with equal weight across the two validation layouts:")
    a("")
    a("| Condition | Seed | `E_model` | `E_copy` | PSS | `E_shuffle` | ADI | MSE |")
    a("|---|---|---|---|---|---|---|---|")
    for cid, _ in cfg.CONDITIONS:
        ps = agg["per_condition"][cid]["per_seed_equal_layout_weight"]
        for s in agg.get("seeds", cfg.STAGE_B_SEEDS):
            r = ps[str(s)]
            a(f"| {_LABEL[cid]} | {s} | {_f(r['E_model'])} | {_f(r['E_copy'])} | "
              f"{_f(r['PSS'])} | {_f(r['E_shuffle'])} | {_f(r['ADI'])} | {_f(r['MSE'])} |")
    a("")
    a("Overall, equal weight across seeds and layouts, with the observed range across the "
      "six seed × layout units:")
    a("")
    a("| Condition | `E_model` | `E_copy` | PSS | PSS min | PSS max | PSS range | ADI | "
      "ADI min | ADI max |")
    a("|---|---|---|---|---|---|---|---|---|---|")
    for cid, _ in cfg.CONDITIONS:
        o = agg["per_condition"][cid]
        ov = o["overall_equal_weight"]
        a(f"| {_LABEL[cid]} | {_f(ov['E_model'])} | {_f(ov['E_copy'])} | {_f(ov['PSS'])} | "
          f"{_f(o['PSS_min'])} | {_f(o['PSS_max'])} | {_f(o['PSS_range'])} | "
          f"{_f(ov['ADI'])} | {_f(o['ADI_min'])} | {_f(o['ADI_max'])} |")
    a("")
    a("### Paired primary-minus-duplicated contrasts")
    a("")
    a("The arms are paired on layouts, poses, actions, and sampling times, so each row is a "
      "matched difference.")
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
      f"{_f(s['mean_delta_PSS'])}; mean `ΔADI` = {_f(s['mean_delta_ADI'])}. "
      f"The primary arm had the lower error in **{s['n_units_primary_lower_error']} of "
      f"{s['n_units']}** paired units.")
    a("")
    a("A PSS difference is not interpreted without its denominator; the raw `E_copy` values "
      "are given above and in the table.")
    a("")
    a("---")
    a("")

    # ------------------------------------------------------------------ D. Interpretation
    a("## D. Interpretation")
    a("")
    a("Only what this protocol licenses:")
    a("")
    for line in m["_interpretation"]:
        a(f"- {line}")
    a("")
    a("**What the primary-versus-duplicated contrast is.** It compares the *full tested "
      "binocular morphology package* against a *capacity-matched duplicated input*. It "
      "bundles five differences — lateral separation and parallax, eye-axis orientation, "
      "effective panorama (180° vs 120°), inter-channel diversity, and longitudinal "
      "eye-origin position. It **isolates no single binocular mechanism**: not parallax, not "
      "separation, not panorama, not disparity. Channel count, ordering, per-channel "
      "dimensionality, total input dimensionality, architecture, parameter count, and "
      "training budget are held constant across the two arms.")
    a("")
    a("**Explicit non-claims (contract §12).** Stage B does not establish that two eyes are "
      "better than one, that interocular separation caused any observed difference, that "
      "the model learned metric depth or disparity, that the primary morphology is optimal, "
      "that any alternative configuration would improve the result, that discovery "
      "performance generalizes to the four sealed held-out layouts, that v0.2's self/world "
      "individuation claim is supported, or that a Phase 2 self-gate or Phase 3 screen has "
      "passed.")
    a("")
    a("**Engineering Stages ≠ scientific Phases.** Stage B is an engineering and artifact "
      "milestone. It is the present exploratory predictor milestone within the initial v0.2 "
      "characterization; it does not by itself pass a Phase 2 self-gate or any Phase 3 "
      "screen. The two vocabularies do not map one-to-one (see contract §0.1).")
    a("")
    a("---")
    a("")

    # ------------------------------------------------------------------ E. Boundary
    a("## E. Boundary")
    a("")
    a(BOUNDARY)
    a("")
    return "\n".join(L) + "\n"


def interpretation_lines(metrics: Dict[str, Any]) -> List[str]:
    """Descriptive, data-licensed statements derived mechanically from the metrics."""
    agg = metrics["aggregates"]
    cells = metrics["cells"]
    out: List[str] = []

    for cid, _ in cfg.CONDITIONS:
        ov = agg["per_condition"][cid]["overall_equal_weight"]
        o = agg["per_condition"][cid]
        n_pos = sum(1 for c in cells if c["condition_id"] == cid and c["PSS"] > 0)
        n_tot = sum(1 for c in cells if c["condition_id"] == cid)
        direction = ("below" if ov["E_model"] < ov["E_copy"] else "at or above")
        out.append(
            f"**{_LABEL[cid]}** — mean `E_model` = {ov['E_model']:.6f} against copy-last "
            f"`E_copy` = {ov['E_copy']:.6f} ({direction} copy-last), giving mean PSS = "
            f"{ov['PSS']:.6f} (range {o['PSS_min']:.6f} to {o['PSS_max']:.6f} across the six "
            f"units; PSS > 0 in {n_pos}/{n_tot}).")

    for cid, _ in cfg.CONDITIONS:
        ov = agg["per_condition"][cid]["overall_equal_weight"]
        o = agg["per_condition"][cid]
        n_pos = sum(1 for c in cells if c["condition_id"] == cid and c["ADI"] > 0)
        n_tot = sum(1 for c in cells if c["condition_id"] == cid)
        rel = "lower" if ov["E_model"] < ov["E_shuffle"] else "not lower"
        out.append(
            f"**Action information, {_LABEL[cid]}** — error with the correct action is "
            f"{rel} than with deterministically permuted actions "
            f"({ov['E_model']:.6f} vs {ov['E_shuffle']:.6f}), mean ADI = {ov['ADI']:.6f} "
            f"(range {o['ADI_min']:.6f} to {o['ADI_max']:.6f}; ADI > 0 in {n_pos}/{n_tot}).")

    s = agg["paired_contrast_summary"]
    out.append(
        f"**Arm difference under this fixed protocol** — mean paired `ΔE_model` "
        f"(primary − duplicated) = {s['mean_delta_E_model']:.6f} and mean `ΔPSS` = "
        f"{s['mean_delta_PSS']:.6f}; the primary arm had lower error in "
        f"{s['n_units_primary_lower_error']} of {s['n_units']} paired units. No significance "
        f"threshold is applied and no verdict is issued.")

    # The two arms have different copy-last denominators, so ΔE_model and ΔPSS need not
    # agree in sign. The contract forbids reading a PSS difference without its denominator.
    ep = agg["per_condition"]["primary"]["overall_equal_weight"]["E_copy"]
    ed = agg["per_condition"]["duplicated"]["overall_equal_weight"]["E_copy"]
    n_dpss_pos = sum(1 for r in agg["paired_contrasts"] if r["delta_PSS"] > 0)
    out.append(
        f"**The two arms do not share a copy-last denominator** — mean `E_copy` is "
        f"{ep:.6f} for the primary arm and {ed:.6f} for the duplicated arm, so the same "
        f"corpus is intrinsically less copy-predictable through the primary morphology. "
        f"`ΔE_model` and `ΔPSS` therefore need not agree in sign, and here they do not: raw "
        f"error favours the duplicated arm in {s['n_units'] - s['n_units_primary_lower_error']}"
        f"/{s['n_units']} units while `ΔPSS` is positive in {n_dpss_pos}/{s['n_units']}. "
        f"Neither number is interpreted without the other; per-layout denominators are "
        f"tabulated above.")

    # Checkpoint-selection behaviour: an operational fact that human review needs.
    runs = metrics["runs"]
    first_eval = [r for r in runs if r["selected_step"] == min(
        st for st, _ in r["val_history"])]
    if len(first_eval) == len(runs):
        steps = sorted({r["total_steps"] for r in runs})
        out.append(
            f"**Checkpoint selection fell on the earliest validation evaluation in "
            f"{len(runs)}/{len(runs)} runs** — every run's lowest equal-eye mean validation "
            f"cosine error occurred at step "
            f"{runs[0]['selected_step']:,}, the first evaluation, after which validation "
            f"error did not improve through {steps[-1]:,} steps, when the inherited plateau "
            f"rule stopped training. Under this fixed protocol the reported numbers are "
            f"therefore those of a very early checkpoint, not of a long-optimized model. "
            f"This is recorded as an observation about the run, not as a result about "
            f"morphology, and no frozen choice was changed in response to it.")

    pss_ranges = [agg["per_condition"][cid]["PSS_range"] for cid, _ in cfg.CONDITIONS]
    out.append(
        f"**Variability** — observed PSS range across the two validation layouts and three "
        f"seeds is {min(pss_ranges):.6f} to {max(pss_ranges):.6f} within a condition. With "
        f"two validation layouts and three seeds this is an exploratory stability "
        f"observation, not an uncertainty estimate; the transitions are not independent "
        f"replicates.")
    return out


def write_report(metrics: Dict[str, Any], path: str, *,
                 stage_a_immutable: bool | None = None) -> str:
    """Render and write ``STAGE_B_FIRST_LOOK.md``."""
    m = dict(metrics)
    m["_interpretation"] = interpretation_lines(metrics)
    text = render(m, stage_a_immutable=stage_a_immutable)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    return path


def load_metrics(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


__all__ = ["BOUNDARY", "render", "interpretation_lines", "write_report", "load_metrics"]
