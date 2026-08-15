# V0.2 — Phase 3-E (online accommodation): **closing record**

## 1. Status and date

**Status:** closing record for a completed **exploratory** run. It records what the run
produced, what was verified, what may be said, and what may not. It is append-only with
respect to every document above it: it amends no frozen text, re-opens no resolved decision,
and creates no new metric, threshold, or hypothesis.

**Date:** 2026-08-15 · **Experiment id:** `phase_3e_online_accommodation_v1` ·
**Protocol version:** `swm-p3e-0.1-exploratory` · **Arm:** `v02_binocular`

**What this document is not.** Not a preregistration, not a confirmation, not a Phase 3-C
screen. The configuration is an `exploratory_candidate` throughout: reversible, manifested and
hashed, but not approved. The sealed confirmatory split was never opened, calibration layouts
were never opened, and Phase 3-D was not reopened.

| Document | Role here |
|---|---|
| [`V0_2_PHASE_3E_ONLINE_ACCOMMODATION.md`](V0_2_PHASE_3E_ONLINE_ACCOMMODATION.md) | The protocol this run executed, and the full results narrative |
| [`V0_2_PHASE_3D_DISCOVERY_PROTOCOL_DRAFT.md`](V0_2_PHASE_3D_DISCOVERY_PROTOCOL_DRAFT.md) | The infrastructure reused: layouts, RNG domains, resets, pairing, checkpoints |
| [`V0_2_ONLINE_BRIDGE_CLOSING.md`](V0_2_ONLINE_BRIDGE_CLOSING.md) | Where the five formal `f_self` checkpoints come from, and their right-censoring |
| [`V0_2_STAGE_B_CONTRACT.md`](V0_2_STAGE_B_CONTRACT.md) §14 | The authoritative metric contract, unchanged: training loss `cos + 0.10·MSE`, reporting cosine only |

## 2. The derived object configuration

| | Value |
|---|---|
| object radius | **1.702477** |
| object speed per transition | **0.600** (exactly at the Phase 3-D `speed_max_hard` bound) |
| ladder rung | 15 of 24 |
| shape / law | opaque circle, constant velocity with specular reflection, released at transition 64 |
| guard status | `PASS_AT_RECORDED_BOUND`, `guard_sha256 = eae63780fce15e458359e9d00095c0f72d5674a3849778f2a06e5e66eda71616` |

Derived, not chosen. The seed reference distance is the median finite ray range over 202,048
object-free rays (**2.774**); rung `k` then follows in closed form from the ray resolution,
`radius_k = d·sin(N_k·ρ/4)` and `speed_k = min(d·tan(M_k·ρ)/sin(π/4), 0.60)`, with each rung's
reference re-read from the object distance the previous rung actually produced. Radius and
speed move together; the rung index is the only knob. Frozen into `phase3e_manifest.json`
before any predictor was loaded.

## 3. Perceptual measurements

Over co-visible moving transitions, from a fixed viewpoint so the agent's own motion
contributes nothing:

| Quantity | Value | Target | Met |
|---|---|---|---|
| median occupancy, both eyes | **13 rays** of 154 (Phase 3-D: 4) | ≥ 8 | ✅ |
| median occupancy, left / right eye | 9 / 4 rays | — | — |
| median world-caused retinal displacement | **2.032 ray bins** | ≥ 2.0 | ✅ |
| rendered-strip change rate | **100.0%** | ≥ 75% | ✅ |
| encoded-latent change rate | **67.7%** | ≥ 75% | ❌ |
| co-visible fraction of moving transitions | 18.6% | — | — |
| jointly visible in both eyes | 33.7% of co-visible | — | — |
| non-zero binocular disparity when jointly visible | **96.9%**, median 3.5 ray bins | — | — |

### 3.1 The finding: the encoder's aperture

The unmet target is the latent one, and the cause is structural. The frozen
`BitImageProcessor` resizes each `64 × 224` strip so its shortest edge is 256 — `256 × 896` —
then centre-crops `224 × 224`. Only **25% of the strip's width** reaches the model, from the
middle. The renderer lays rays linearly across columns, so that is the eye's central 25% of
field of view: **30° of its 120°, centred on its visual axis**.

| Quantity | Value |
|---|---|
| retained strip columns | 84 … 140 of 224 |
| retained ray indices | 29 … 47 of 77 (19 rays per eye) |
| left / right encoded window | `[+15°, +45°]` / `[−45°, −15°]` — **disjoint** |
| encoded share of the 180° panorama | **1/3** |
| binocular overlap surviving encoding | **none** |

Two consequences, both properties of the inherited v0.1 pipeline rather than choices of this
phase: an object **straight ahead is invisible to the encoder** with both eyes' rays full of
it, and **no encoded binocular disparity exists** for the predictor to use whatever the rays
measure. Derived from `pipeline.DINOV2_PREPROCESSING`; validated against the frozen encoder by
bearing sweep (the latent moves near ±30°, not at 0° or ±75°). Within the guard's sample the
aperture predicts the encoder's behaviour **96.9%** of the time.

The ladder cannot climb out: the latent rate peaks at ~68% around radius 1.70 and falls again,
because a larger object becomes visible from farther away and drifts back out of the two
windows. The guard recorded the shortfall as **0.073** and lowered no target.

This also gives Phase 3-D's null `Δ_world` a mechanical explanation that has nothing to do with
predictors.

## 4. The online predictor

| Setting | Value | Source |
|---|---|---|
| optimizer | `AdamW` | Stage B / online-bridge convention |
| **online learning rate** | **`1e-4`** = `0.1 ×` the `1e-3` offline base | this phase, fixed; derived in code, not typed |
| weight decay / grad clip | `1e-4` / global norm `1.0` | inherited |
| batch size | 1 transition per update | — |
| scheduler / sweep | none / none | — |
| loss | equal-eye `cosine + 0.10·MSE` | inherited |

## 5. Proof of causal update ordering

A state machine (`OnlineAccommodator`) refuses score-before-predict, double-predict and
double-score. Per unit, `updates_at_prediction` is verified elementwise to be `0, 1, …, 319`:
320 predictions, 320 updates, and the parameters moved between all 319 consecutive prediction
pairs. The scored prediction and the trained-on prediction are the **same tensor**, computed
before that transition's gradient existed.

Two tests make this falsifiable rather than declarative: one forges the exact corruption the
proof exists to detect (a prediction recorded one update late) and asserts it is caught; the
other replays every scored transition from a deep copy of the pre-update weights and matches
the residual to `1e-12`.

## 6. Proof that `f_online` changed and `f_anchor` did not

| | Value |
|---|---|
| anchor `state_sha256` before = after | **all 80 units** (e.g. `fa87740f…`, the campaign's own hash for replicate 0) |
| anchor parameters with `requires_grad` | 0 |
| online initial hash = anchor hash | all 80 units |
| online final hash ≠ initial | all 80 units |
| mean L2 distance from initialisation | **1.366** (relative 2.9%) |
| total online updates | **25,600** |

## 7. Residual metrics

Pre-update residuals, unweighted means over 80 `(checkpoint, layout, stream)` units.

| Window | `f_online` | `f_anchor` |
|---|---|---|
| static baseline | 0.054585 | 0.054435 |
| onset shock | 0.033757 | 0.033113 |
| shock − static | −0.020828 | **−0.021322** |
| early moving | 0.044332 | 0.042176 |
| late moving | 0.052298 | 0.050263 |
| cumulative moving | 0.046091 | 0.044043 |
| early → late recovery | −0.007966 | — |
| recovery fraction | −3.389 (defined in 39 of 80 units) | — |
| late `f_anchor` − `f_online` | **−0.002036** | — |

### 7.1 Restricted to transitions whose change reached the encoder

**9.72%** of moving transitions carry any world change into the encoded latent.

| Window | `f_online` | `f_anchor` |
|---|---|---|
| early moving | 0.12781 | 0.12533 |
| late moving | 0.16121 | 0.16084 |
| cumulative moving | 0.12283 | 0.12139 |
| early → late recovery | −0.04744 | −0.04797 |
| late `f_anchor` − `f_online` | **−0.00036** | — |

## 8. Results by checkpoint and by layout

Unrestricted: conditions 1–4 fail in the same direction in **all 5 checkpoints and all 4
layouts**; 5 of 80 units end below their anchor. Restricted to the delivered subset it becomes
a coin flip: **24 of 80** units, **2 of 5** checkpoints, **2 of 4** layouts positive.

| Unit | early (subset) | late (subset) | late anchor − online |
|---|---|---|---|
| block-00 | 0.1292 | 0.1624 | −0.00211 |
| block-01 | 0.1277 | 0.1601 | −0.00031 |
| block-02 | 0.1272 | 0.1635 | −0.00186 |
| block-03 | 0.1282 | 0.1598 | −0.00048 |
| block-04 | 0.1268 | 0.1602 | **+0.00294** |
| `p3d_layout_002` (discovery) | 0.1203 | 0.1898 | **+0.00576** |
| `p3d_layout_006` (discovery) | 0.1660 | 0.2229 | **+0.00455** |
| `p3d_layout_005` (validation) | 0.1246 | 0.1700 | −0.00612 |
| `p3d_layout_008` (validation) | 0.1035 | 0.1004 | −0.00045 |

## 9. Action sensitivity, and what adaptation cost

Both probes ran with learning disabled, on frozen snapshots whose state hash was verified
unchanged afterwards.

| Probe set | `E_correct` pre → post | sensitivity (shuffled − correct) pre → post | ADI pre → post |
|---|---|---|---|
| moving world | 0.0460 → **0.0380** | 0.0483 → **0.0527** | 0.515 → **0.583** |
| static world | 0.0432 → **0.0493** | 0.0475 → 0.0453 | 0.516 → 0.476 |

Action sensitivity remained positive in **80 of 80** units after adaptation, and strengthened
on moving-world data. Static-world prediction deteriorated in **80 of 80** units. The model
traded a measurable slice of static-world accuracy for fit to data it had just trained on,
without losing the action channel.

## 10. The causal chain

```
world change            ✅  the object moves 0.6 world units per transition
perceptual change       ⚠️  100% of the rendered strip; ~9.7% of moving transitions' latents
prediction surprise     ✅  on the delivered subset: 0.128-0.161 vs a 0.055 static baseline
                        ❌  in the unrestricted window means, where it is diluted away
weight update           ✅  25,600 updates, mean L2 1.366; every anchor bit-identical
future error reduction  ❌  even on the delivered subset, f_online = f_anchor to -0.0004
```

The declared first broken link is `perceptual change`. The dilution was **not** hiding an
effect: on exactly the transitions where the change was delivered, both models drift worse from
early to late by the same amount (−0.047 vs −0.048), which makes that drift a property of the
exposure rather than of learning.

## 11. What may be said, and what may not

**May be said.** With this body, this frozen encoder, this exposure and one fixed online
learning rate of `1e-4`: autonomous world change produced large prediction error wherever it
reached the latent; 320 single-transition updates per stream did not reduce subsequent error
relative to a frozen copy; adaptation degraded static-world prediction in every unit; action
sensitivity survived and strengthened; and the frozen perception pipeline discards three
quarters of each eye before encoding.

**May not be said.** That the agent cannot accommodate to autonomous change — only that it did
not, here, at this rate, with 9.7% delivery. That online learning is harmful in general — one
rate was tested, by design. That the encoder aperture is the *only* reason — it is the first
broken link, not a proven sole cause. Nothing here is confirmatory, no direction was
preregistered, and no threshold in this document is a decision rule for any later phase.

**Limits of the design.** The static window is the stream's first 64 transitions, so "before
motion" and "early in the stream" are confounded; the frozen anchor showing the identical
post-onset drop is what rules out a learning explanation, not the design. The probe sets are
each stream's own transitions, so post-adaptation improvement on moving-world data is partly
memorisation — the pre-update residual series is the clean measure and it shows no improvement.
Per-unit counts in the delivered subset are thin (mean 6.9 late-window hits per unit); the
aggregate over 80 units carries the weight, not any single unit.

## 12. Execution, verification, and artifacts

**Where it ran.** Locally, CPU, `torch.set_num_threads(1)`. Guard ≈ 11 min (24 ladder rungs); formal run ≈ 31 min. **No Colab or external GPU execution was required.**

**Determinism.** The formal run was executed twice from the same seeds. The pre-update residual
series matched **bit for bit across all 80 units** — the replay claim measured at full scale
rather than asserted.

**Tests.** 30 focused Phase 3-E tests (including a real-encoder validation of the aperture
derivation); complete v0.2 suite **550 passed**. v0.1 was not run: the branch diff touches only
`v0_2/` and `docs/`.

| Artifact | Contents |
|---|---|
| `sensory_guard.json` | ladder, measurements, encoded aperture, frozen configuration, hashed |
| `phase3e_manifest.json` | configuration, run shape, frozen object configuration, layouts, checkpoint manifest hash, encoder and environment provenance |
| `run_result.json` | window metrics, per-checkpoint and per-layout summaries, evidence conditions, causal chain |
| `unit_metrics.json` | every unit, with its ordering proof and integrity record |
| `residual_series.json` | pre-update residual time series for both models, plus the reset and aperture flags |
| `RESULT_SUMMARY.json` | the compact machine-readable summary |

Written under `v0_2/experiments/phase_3e_online_accommodation_v1/` for both `_smoke` and
`formal_v1`. Checkpoint binaries and encoder weights stay out of version control, as in Phase
3-D.

**Git.** 13 commits on `feat/phase-3e-online-accommodation`, pushed to `origin`, **not merged
into `main`**.

## 13. The smallest evidence-driven next step

**Deliver the change to the aperture, then re-run this protocol unchanged.** The guard already
computes the retained ray window; constraining the object's initialization and reflection to
the two encoded 30° wedges — or, equivalently, testing one preprocessing variant without the
centre crop against the frozen one — would raise the ~9.7% delivery rate toward 100% without
touching the learning rate, the exposure, or the architecture. That isolates the one question
this run could not answer: with surprise delivered on most transitions instead of one in ten,
does `1e-4` online plasticity still do nothing?

No other parameter should move in the same task.

## 14. The plain-language answer

> **When the world began changing autonomously, did Seed Model notice the error, rewrite its
> predictive model, and improve its subsequent predictions without forgetting the consequences
> of its own actions?**

It noticed, but only rarely, and only because its own eyes are mostly not wired to its brain:
the frozen encoder throws away three quarters of each eye before the predictor ever sees
anything, so nine out of ten moving transitions delivered no change at all. On the one in ten
that did get through, the surprise was unmistakable — two to three times its baseline error.

It rewrote its model: 25,600 real weight updates, every frozen reference untouched.

It did not improve. On exactly the transitions where the world's change reached it, the
rewritten model predicted no better than the frozen one it started from — a difference of
−0.0004, a coin flip across checkpoints and layouts.

And it did forget a little. It kept knowing that its own actions matter — that signal got
*stronger* — but it traded away a measurable slice of its static-world accuracy in all eighty
runs to fit the moving data in front of it.

So: it noticed, it rewrote, it did not yet learn, and it paid a small price for trying.
