# V0.2 — Stage B first look, version 2: validation-cadence protocol

**Status:** Pre-run protocol amendment for a separately versioned exploratory experiment.

**Experiment id:** `stage_b_first_look_v2`

**Date:** 2026-07-27

**Relationship to the governing documents.** `docs/results/v0_02/V0_2_STAGE_B_CONTRACT.md` remains the
governing Stage B contract and is **not** amended in place by this document. Contract §7.5
and §13 require that any change to a frozen choice create a *new, explicitly versioned*
Stage B experiment rather than a continuation of `stage_b_first_look_v1`. This document is
that version record. `stage_b_first_look_v1` remains frozen, reproducible, and is never
overwritten. The authorization is preserved verbatim at
`docs/CLAUDE_CODE_STAGE_B_FIRST_LOOK_V2_EXECUTION_PROMPT.md`.

---

## 1. The question

`stage_b_first_look_v1` validated every 1,000 optimizer steps. Step 1,000 was therefore the
**first eligible** trained checkpoint, and it was the selected checkpoint in **6 of 6** runs.
The reported v1 minimum is consequently **left-censored**: the data cannot distinguish
"step 1,000 is the minimum" from "the minimum lies at or before step 1,000, and the grid was
too coarse to see it."

v2 asks exactly one question:

> On a finer registered validation grid, where does the validation minimum actually occur
> before and around step 1,000, and does localizing the checkpoint materially change the
> descriptive Stage B metrics?

This is a question about **observation cadence and early optimization behaviour**. It is not
a new architecture, morphology, dataset, split, optimization, or hypothesis study, and it
re-opens no scientific choice.

---

## 2. The only authorized change: the validation schedule

### 2.1 Registered schedule

| Segment | Steps | Count | Eligible for checkpoint selection |
|---|---|---:|---|
| Untrained diagnostic | `0` | 1 | **No** — diagnostic only |
| Fine early grid | `100, 200, 300, …, 2000` (every 100) | 20 | Yes |
| Coarse tail | `3000, 4000, …, 20000` (every 1,000) | 18 | Yes |
| **Total** | | **39** | **38 eligible** |

- Checkpoint eligibility begins at **step 100**. Step 0 is measured and reported as the
  untrained diagnostic (contract §6.2/§8.4) and can never be selected as a trained
  checkpoint.
- Every one of v1's 20 validation steps (`1000, 2000, …, 20000`) is contained in the v2 grid.
  These are the **shared steps** used for the v1/v2 parity check (§4).

### 2.2 Selection rule — unchanged

Checkpoint selection uses the **same** metric and the **same** tie-breaking rule as v1:
lowest equal-eye mean validation **cosine** distance, ties resolved to the **earliest** step
(`err < best - 1e-15`, v0.1 `select_checkpoint` semantics). Only the set of candidate steps
differs.

### 2.3 Left-censoring at the new boundary

If the selected checkpoint is **step 100**, the minimum remains left-censored at the new
boundary. v2 reports that fact plainly and stops. No further experiment is created, proposed,
or launched by this protocol.

---

## 3. Inherited unchanged from v1

Every element below is inherited **bit-for-bit** from `stage_b_first_look_v1` and is asserted
by the v2 manifest and by `tests/test_stage_b_v2.py`:

| Element | Inherited value |
|---|---|
| Corpus | `discovery_small_v1`, read-only; DINOv2 never invoked |
| Split | the frozen 6/2 discovery split (`stage_b_discovery_split_v1`) |
| Held-out | `layout_000/002/007/009` excluded; IDs read for exclusion only |
| Conditions | `primary` binocular, `duplicated` capacity control |
| Seeds | `[0, 1, 2]`, same-seed paired initialization |
| Architecture | `BinocularResidualActionForwardModel`, 1,069,952 parameters |
| Input | ordered `[z_L; z_R; a]`, residual `ẑ = z + Δ` |
| Training loss | equal-eye mean of `cos + 0.10·MSE` |
| Optimizer | AdamW, lr 1e-3, weight decay 1e-4, grad clip 1.0 |
| Batch | size 256, `randint` with replacement, same seeded generator → **identical batch order** |
| Total training steps | **20,000** |
| Checkpoint metric | equal-eye mean validation cosine, ties → earliest |
| Metrics | `E_copy`, `E_shuffle`, PSS, ADI, per-eye and equal-eye MSE — all unchanged |
| Aggregation | equal-eye averaging, equal layout weight, equal seed weight |
| Determinism | pinned torch threads, seeded generators, tolerance 1e-12 |
| Admissibility | all contract §9 checks |

No hyperparameter is tuned. No baseline, layout, morphology, or condition is added.

---

## 4. Evaluation purity and the v1/v2 parity requirement

Extra validation calls must not alter training. The implementation guarantees this
structurally:

- validation runs under `torch.no_grad()` in `eval()` mode and **restores `train()` mode**
  afterwards;
- the model contains no dropout or batch normalization, so `eval()`/`train()` mode is
  numerically identical in any case;
- validation consumes **no randomness** — the forward pass is deterministic;
- the batch-index stream comes from a **dedicated** `torch.Generator` seeded by the training
  seed, which validation never touches;
- weights, optimizer state, and data order are untouched; checkpoint capture is
  `detach().clone()`.

**Parity requirement.** At every shared step, v2 must reproduce v1 **exactly**. Two
independent checks are registered:

1. **Metric parity** — the v2 validation cosine error at each of the 20 shared steps equals
   the value recorded in the frozen v1 metrics artifact. Expected tolerance: **exact
   equality** (v1 was already bit-deterministic; the project tolerance 1e-12 is the fallback
   bound).
2. **Weight parity** — the SHA-256 of the v2 model state at step 1,000 equals the frozen v1
   `checkpoint_sha256` for the same (condition, seed). v1 selected step 1,000 in all six runs,
   so its committed checkpoint *is* the step-1,000 state, making this a bit-level comparison
   of the weight trajectory.

Additionally, `initial_state_sha256` and `batch_order_sha256_first_100` must match v1 exactly.

**A parity mismatch is an implementation defect, not a result.** If any shared-step check
fails, the v2 implementation is diagnosed and corrected before results are accepted. A
mismatch is never reinterpreted as a scientific finding.

---

## 5. The plateau rule under a changed cadence — declared consequence

The inherited v0.1 plateau rule (`is_plateaued`) is defined over **the last N validation
evaluations**, not over optimizer steps: it requires at least
`MIN_VALIDATION_EVALS = 20` evaluations and then inspects a window of
`PLATEAU_WINDOW = 10`. It is therefore **cadence-dependent by construction**.

Under the v2 grid the 20th trained evaluation falls at **step 2,000**, not step 20,000. Using
the rule to *stop* training on the v2 grid would therefore end runs near step 2,000 and would
contradict the registered total of 20,000 steps. The two inherited requirements — "preserve
the plateau computation" and "total training steps: 20,000" — cannot both hold if the rule
drives stopping on a denser grid.

This is resolved in the only self-consistent way, and the resolution is registered here
**before** any v2 metric exists:

1. **Stopping is by the registered step budget.** Every v2 run trains exactly 20,000 steps.
   No run stops early. This preserves the v1 training duration, and therefore the v1 weight
   trajectory, exactly.
2. **The plateau computation is preserved as a function and applied to the v1-cadence
   subsequence** — the evaluations at steps `1000, 2000, …, 20000`. Because these are
   bit-identical to v1's history (§4), this reproduces v1's plateau determination exactly and
   is what sets `run_status` (`ok` when satisfied, `optimization_unresolved` otherwise),
   preserving v1 semantics.
3. **The full-grid plateau is computed and reported as a clearly labelled diagnostic only.**
   It never sets `run_status` and never stops a run.

No other inherited rule is affected by the cadence change.

---

## 6. Artifacts

Written under `v0_2/experiments/stage_b_first_look_v2/`, never inside
`datasets/discovery_small_v1/` and never inside `experiments/stage_b_first_look_v1/`:

**Before training:** `stage_b_v2_experiment_manifest.json` (records the protocol hash, the
registered schedule, the source commit, every inherited Stage A and Stage B v1 hash, and the
environment). The v1 split manifest is reused by reference and by hash — v2 creates no new
split.

**After training:** one checkpoint and training log per condition × seed; a machine-readable
metrics artifact containing every layout-level value and the complete learning curve for every
run; `STAGE_B_FIRST_LOOK_V2.md`; and a SHA-256 artifact registry.

---

## 7. Non-claims and firewall

v2 inherits every non-claim in contract §12 without exception, and adds nothing to what
Stage B may assert. In particular v2 does **not**:

- declare either morphology superior;
- attribute any difference to binocular disparity, parallax, separation, panorama, or any
  other single mechanism;
- compute p-values or treat transitions as independent replicates;
- change the split, add cross-validation, add layouts, or open held-out;
- tune architecture, loss, learning rate, optimizer, batch size, or training duration;
- introduce a new baseline or morphology configuration;
- propose or launch a further experiment.

v2 may describe **early optimization behaviour** and **how checkpoint localization affects the
v1 descriptive metrics**. Nothing more.

**Held-out firewall.** The four registered held-out layouts remain sealed. Their IDs and
partition labels are read from the verified layout manifest **solely to enforce exclusion**.
No held-out payload, latent, geometry, sidecar record, or encoded content is loaded,
summarized, or evaluated. There is no Stage B test score in v1 or v2.

**Stages are not Phases.** As in contract §0.1, v2 is an engineering milestone. It passes no
Phase 2 self-gate and runs no Phase 3 screen.

---

## 8. Change discipline

This protocol, the v2 experiment manifest, and the implementation are frozen in one commit
**before** the first v2 training or validation metric is produced. After that freeze, any
change to data, split, model, loss, optimizer, seed list, step budget, validation schedule, or
metric creates a further explicitly versioned experiment. `stage_b_first_look_v1` and
`stage_b_first_look_v2` both remain reproducible and are never overwritten.

Completion is procedural: v2 closes when the six-run paired execution has emitted either a
valid report or an invalid/limited report with its exact reason. Success is not defined by
where the minimum turns out to be, nor by which arm has the lower error.
