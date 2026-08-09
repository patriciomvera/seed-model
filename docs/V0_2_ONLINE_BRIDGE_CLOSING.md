# V0.2 — Online random-walk bridge: **closing record**

## 1. Status and date

**Status:** **CLOSING RECORD for a completed registered experiment.** It records what the
campaign produced, what was verified, what may be said, and what may not. It is
**append-only** with respect to every document above it: it amends no frozen text, re-opens no
resolved decision, and creates no new metric, threshold, or hypothesis.

**Date:** 2026-08-09

**Campaign closed:** 2026-08-08

**Experiment id:** `online_random_walk_bridge_v1`

**Protocol version:** `swm-orw-1.0` — frozen 2026-08-01, unchanged by this document.

**What this document is not.** It is not a preregistration, not a confirmatory result, not a
Phase 2 self-gate verdict, and not a Phase 3 screen. Engineering milestones are not scientific
Phases ([`V0_2_STAGE_B_CONTRACT.md`](V0_2_STAGE_B_CONTRACT.md) §0.1). The registered protocol
already forbids a cross-version competence coordinate (§10.5), and nothing here invents one.

### 1.1 Governing documents

| Document | Role here |
|---|---|
| [`V0_2_SCOPE.md`](V0_2_SCOPE.md) | The v0.2 boundary, the phase ordering, and the prospective authority for what comes next |
| [`V0_2_ONLINE_RANDOM_WALK_PROTOCOL.md`](V0_2_ONLINE_RANDOM_WALK_PROTOCOL.md) | The frozen protocol this campaign executed; its §10.5, §11.3, §16.2 and §17 bind every sentence below |
| [`V0_2_ONLINE_RANDOM_WALK_IMPLEMENTATION_PLAN.md`](V0_2_ONLINE_RANDOM_WALK_IMPLEMENTATION_PLAN.md) | The delivered implementation (§13) and the campaign runner (§14) |
| [`V0_2_STAGE_B_CONTRACT.md`](V0_2_STAGE_B_CONTRACT.md) §14 | The authoritative metric contract: loss = `cos + 0.10·MSE`; selection and reporting = **cosine only**; `PSS = 1 − E_model/E_copy`; `ADI = 1 − E_model/E_shuffle` |
| [`V0_2_ADAPTATION_EFFICIENCY_NOTE.md`](V0_2_ADAPTATION_EFFICIENCY_NOTE.md) | The Stage B v2 early-window record, which §7 below shows did **not** transfer |
| [`V0_2_PHASE_3D_DISCOVERY_PROTOCOL_DRAFT.md`](V0_2_PHASE_3D_DISCOVERY_PROTOCOL_DRAFT.md) | The **draft** successor phase this document licenses work toward — and does not authorize |

`docs/PREREGISTRATION.md` and the repository-root `README.md` are **frozen historical v0.1
documents**. They are read for provenance only, are not prospective authority for anything
after v0.1, and in particular the obsolete lexical tier-transfer hypothesis is **not**
reintroduced here or anywhere downstream.

---

## 2. Factual campaign closure

The registered campaign completed on **2026-08-08**. Stated as facts, without interpretation:

| Item | Value |
|---|---|
| Registered jobs | 10 — 5 paired replicates × 2 arms (`v01_derived`, `v02_binocular`) |
| Complete runs | **10 / 10** |
| Paired replicates | **5**, ids `[0,1,2,3,4]`, arms paired within each replicate |
| Attempts per job | **exactly one valid attempt**; no failed attempt, no substituted attempt, no retry |
| Fresh transitions generated per run | **256,000** |
| Replay | **none** — generated = distinct = presented = 256,000, each presented exactly once |
| Optimizer updates per run | exactly 1,000, the registered allocation |
| Command pairing | paired attempted commands and paired initial poses within each replicate |
| Physical divergence between arms | **recorded, not removed** |

Every run reached `run_status = complete` under the registered shape. No run was resumed from
a partial checkpoint, repaired, reset, or reinterpreted as early-stopped. The zero-failure
record is a fact about this execution, not a claim about the robustness of the apparatus.

### 2.1 Physical divergence was measured, never conditioned away

The v0.1-derived arm is a **point** body; the v0.2 arm is a **disc** of radius `0.5D` with
swept-disc collision and tangential sliding. Under identical attempted commands from identical
valid starting poses the two bodies generally realize **different positions** (protocol §12.2).
That divergence is a measured consequence of morphology. It was recorded per stream and
included in every primary aggregate; the primary comparison was **not** restricted to
collision-free transitions, because such a restriction would select on a consequence of the
very morphology under comparison and would not restore trajectory equivalence in any case
(protocol §12.3).

---

## 3. Integrity status

| Check | Outcome |
|---|---|
| Frozen protocol SHA-256 against its external integrity record | verified before execution |
| Encoder identity (`param_sha256` of the frozen DINOv2-small weights) | verified before any inference, every run |
| Code identity (runner commit pinned into the campaign directory key) | verified; an incompatible commit is refused rather than merged |
| Artifact hashes and per-run artifact registries | verified |
| Registered exposure invariants (`examples == generated == distinct == 256·s`, `replay_ratio = 0`, `observed_reuse = 0`) | asserted at every optimizer step |
| Pairing asserts (identical attempted commands, identical heading sequences, identical starting poses across arms) | held |
| Post-run validators, re-run at job completion | passed for all ten jobs |
| Sealed confirmatory layouts | **never opened** — registered by identifier, role, seed and geometry hash for exclusion only |
| Provenance records (environment, encoder, morphology, layouts, seeds, selection records) | complete |

A job counted as complete only when its marker parsed **and** the validators passed again; a
directory, or even a marker, was never sufficient (implementation plan §14.3).

### 3.1 Artifact custody, stated plainly

The campaign's **heavy artifacts — the `f_self` model checkpoints and the raw per-transition
god's-eye sidecars — are not present in this repository.** They live in the durable campaign
directory produced by the Colab/Drive runner. This repository carries the protocol, the
protocol integrity record, the implementation, and the smoke artifacts under
`v0_2/experiments/online_random_walk_bridge_v1/_smoke/`. The consequence for the next phase is
recorded as a blocker in
[`V0_2_PHASE_3D_IMPLEMENTATION_PLAN.md`](V0_2_PHASE_3D_IMPLEMENTATION_PLAN.md) §13: no
Phase 3-D discovery run can load a real `f_self` until those artifacts are brought under
verified provenance, and no unverified weights are substituted in the meantime.

---

## 4. The fixed-exposure finding

Reported at the registered fixed-exposure checkpoints, on the frozen validation bank, using the
authoritative metric contract of [`V0_2_STAGE_B_CONTRACT.md`](V0_2_STAGE_B_CONTRACT.md) §14 —
cosine-only reporting, `ADI = 1 − E_model/E_shuffle`, `PSS = 1 − E_model/E_copy`, equal-eye
averaged for the binocular arm.

| Exposure | Quantity | `v01_derived` | `v02_binocular` |
|---|---|---:|---:|
| 250 optimizer updates (64,000 transitions) | `ADI` | **≈ 0.012** | **≈ 0.528** |
| 1,000 optimizer updates (256,000 transitions) | `ADI` | **≈ 0.342** | **≈ 0.682** |
| 1,000 optimizer updates (256,000 transitions) | `PSS` | **≈ 0.431** | **≈ 0.668** |

The descriptive ordering (`v02_binocular` above `v01_derived` on these indices at these
exposures) held in **5 of 5** replicate pairs and in **40 of 40** replicate-by-layout pairs
(5 replicates × 8 validation layouts). The consistency is reported as emitted; it is a
descriptive ordering, not a significance result, and no p-value, transition-level test, or
binary "version X wins" verdict was computed (protocol §11.6).

### 4.1 What the numbers are, and what they are normalized by

`ADI` and `PSS` are **self-normalized within a package**. The two arms have different
denominators (`E_shuffle` and `E_copy` differ between a 384-d monocular target space and a
768-d ordered binocular one), different targets, different apertures, different bodies,
different parameter counts, and different realized trajectories. Protocol §11.3 therefore
permits comparison **at the metric-definition level only** and requires the raw numerators and
denominators beside any ratio. They are numerically the same formulas; they are not a
controlled scientific comparison.

### 4.2 The permitted interpretation

Exactly one interpretive sentence is licensed by this campaign:

> Under paired, fresh online experience, the v0.2 binocular package makes the perceptual
> consequences of ego-motion legible to the predictor much earlier.

Note what this sentence contains and what it omits. It is about **legibility to the predictor
under a fixed budget of fresh paired experience**. It names the **package**, not a mechanism.
It says **earlier**, not **better**. It does not extend past the observed budget.

---

## 5. The Stage B `500–700` window did not transfer

Stage B v2 selected all six of its runs' best observed validation checkpoints between **steps
500 and 700** (primary binocular 600, 700, 700; duplicated-channel capacity control 600, 600,
500), on a **fixed replay corpus of 2,400 distinct training transitions per arm** traversed
many times. That observation motivated the 1,000-step maximum default allocation recorded in
the [2026-07-27 project note](V0_2_SCOPE.md) — a prospective *resource* decision, explicitly
"not a performance target, success criterion, mandatory stopping point, or universal constant."

In the fresh online regime it did not reproduce.

| Arm | Selected update, by replicate `[0,1,2,3,4]` |
|---|---|
| `v01_derived` | 950, 975, 1000, 975, 975 |
| `v02_binocular` | 975, 1000, 975, 1000, 1000 |

**Ten of ten selected checkpoints lie at or above update 950. None lies in the `500–700`
window.** The regimes differ in exactly the way that matters: Stage B repeatedly optimized over
a small finite corpus and its validation degraded after an early observed minimum; the bridge
presented **256,000 distinct transitions exactly once each, with zero reuse**, so the
degradation mechanism that produced the early Stage B minimum was not present.

> **`500–700` must not be reused as an expected window.** It was an observation about repeated
> optimization over a small fixed corpus. It is not a property of these predictors, of this
> morphology, or of online experience, and it may not be carried into any later phase as a prior.

> **Stage B may not be used to justify a new horizon.** The 2026-07-27 note authorized a
> maximum *allocation*, and the bridge's outcome is evidence that the allocation was, in this
> regime, binding. An allocation that turned out to bind is not an argument that it was the
> right size — in either direction.

---

## 6. Observed right-censoring

**Three of the five selected `v02_binocular` checkpoints lie exactly at the 1,000-update
ceiling** (replicates 1, 3 and 4). Under protocol §10.4 those runs carry
`selection_boundary_censored = true`: the best observed checkpoint sits at the registered
boundary, so the validation curve could not be bracketed on its right within this allocation.
The remaining two binocular runs, and all five `v01_derived` runs, selected at 950 or 975 —
one or two grid points below the ceiling, which brackets them only barely and by the grid's
own resolution.

Boundary-censored runs were reported, plotted, and included in every fixed-exposure comparison.
They were **never** excluded, and the allocation was **never** raised in response.

The computed censoring record is emitted by `phase3d_config.bridge_right_censoring()`, which
reads `BRIDGE_SELECTED_UPDATES` and `BRIDGE_TOTAL_UPDATE_CEILING` and returns
`n_at_ceiling = 3`, `right_censored = true`,
`convergence_established_within_budget = false`, and
`stage_b_window_500_700_transferred = false`. The facts are computed from the recorded
checkpoints, never narrated into a document by hand.

### 6.1 Between updates 700 and 1,000

Descriptively, and within each package's own scale: over updates 700–1,000 the
`v02_binocular` indices were already **flattening**, while `v01_derived` continued **rising**.

Three consequences, each stated as a limit rather than a prediction:

1. The observed gap at 1,000 updates is the **narrowest** observed gap in the reported range,
   not the widest.
2. Extrapolating either curve past 1,000 updates is not supported by any measurement in this
   campaign, in either direction. A flattening curve is not evidence of an asymptote reached,
   and a rising curve is not evidence of an asymptote to be reached later.
3. Whatever the two curves would do after 1,000 updates is simply **unobserved**. It is not
   estimated, interpolated, or inferred anywhere in this document.

---

## 7. Convergence was **not** established within the budget

Stated without hedging:

> **Convergence was not established within the observed budget.** The location of the eventual
> optimum of either arm is unknown. No run in this campaign demonstrated a bracketed validation
> minimum with a right-hand shoulder.

Three explicit prohibitions follow.

> **The 1,000-update ceiling must not be inherited as a justified future training budget.** It
> was a prospective resource allocation motivated by a regime that did not transfer (§5), and
> the outcome shows it binding rather than generous. Reusing it because "that is what the last
> experiment used" would convert an unexamined resource decision into a scientific constant.
> `phase3d_config` states this as an executable rule: *no Phase 3-D module may inherit 1,000
> updates as a training budget*, and Phase 3-D counts its budget in **evaluated transitions**,
> not optimizer updates.

> **The selected checkpoints must not be silently described as fully converged predictors.**
> They are *the best observed eligible checkpoints under a right-censored 1,000-update
> allocation, selected on cosine-only validation error with earliest-wins tie-breaking.* That
> full description, or an explicit reference to it, accompanies every use of the phrase
> "selected checkpoint" downstream. Checkpoint identity — arm, replicate, selected update, and
> checkpoint SHA-256 — stays visible in every derived metric, CSV row, figure, and report.

> **Any future extension of the allocation requires a separately versioned protocol frozen
> before rerunning.** The frozen protocol (§8.1) forbids raising the allocation after
> inspecting results, and this document does not raise it.

---

## 8. What this limits — asymptotic interpretation

Right-censoring is a limit on a specific family of claims. Listed so the limit cannot be
quietly forgotten:

| Claim family | Status under this campaign |
|---|---|
| Absolute residual magnitude of either arm at convergence | **Unknown.** Not measured |
| Location of either arm's true validation optimum | **Unknown.** Not bracketed |
| Whether the observed ordering would persist at larger budgets | **Unknown.** Not measured, in either direction |
| Whether the flattening of `v02_binocular` reflects an asymptote or a plateau on the way to further improvement | **Unknown.** Not distinguishable from the data collected |
| Whether the small final `v02_binocular` spread reflects an intrinsic property | **Unknown.** Spread at a censored boundary is not a stability measurement |
| Adaptive efficiency within the observed budget | **This is what was measured** (§4, §9) |

---

## 9. Adaptive efficiency is not final quality

The distinction is load-bearing and is stated once, plainly:

> **This result concerns adaptive efficiency within the observed budget. It says nothing about
> eventual quality.**

"Adaptive efficiency within the observed budget" means: given the same number of paired, fresh,
online transitions, drawn under the same exogenous command stream from the same starting poses
in the same layouts, one package's predictor exhibited action-information use and
copy-baseline improvement — on its own denominators — at an earlier point in that budget than
the other did on its own denominators.

"Eventual quality" would mean: which package, given as much experience as it needs, ends up
predicting better. **That question was not asked, not measured, and cannot be answered from a
right-censored 1,000-update allocation with no common competence coordinate.** The two are
different questions, and a document that blurs them is making a claim this campaign did not
license.

---

## 10. Spatial sampling: the walk was dominated by the boundary

Two measured properties of the realized experience:

| Property | Observed |
|---|---|
| Transitions carrying contact | **approximately 81–83%** |
| Realized distance as a fraction of intended distance | **approximately 48%** |

The protocol registered **no resets** (§18-H): each of the 256 persistent streams ran its full
1,000-transition lifetime from one starting pose. In a bounded world under an unbiased random
walk with no reset, the trajectory distribution concentrates on the boundary: once a body is in
contact, sliding keeps it in contact, and the disc's free space is the world eroded by `0.5`
world units at every surface.

What this implies, stated as a property of the **instrument**, not of either package:

1. **The sampled state distribution was not the interior of the world.** Roughly four in five
   transitions were contact transitions, and the agent realized under half the distance it
   attempted.
2. **Every metric in §4 is conditioned on that distribution.** Protocol §16.5(9) already
   records that results are conditioned on the unbiased random-walk policy; this adds that they
   are further conditioned on a wall-dominated realization of it.
3. **The v0.1 geometric regimes were estimated at natural random-walk frequency**, not under
   v0.1's action-balanced estimator (protocol §6.1 A4), and that natural frequency is now known
   to be heavily weighted toward `near_surface` and `border`.
4. **This is a design consequence to fix prospectively, not a defect to condition away
   retrospectively.** The bridge is closed; its numbers are not reweighted, restratified, or
   recomputed on a contact-free subset after the fact.

The direct consequence for the next phase is that Phase 3-D carries a **periodic reset policy**
as a preregistered sampling intervention, with its interval informed by a calibration-only
coverage audit and never chosen by inspecting residual outcomes
([`V0_2_PHASE_3D_DISCOVERY_PROTOCOL_DRAFT.md`](V0_2_PHASE_3D_DISCOVERY_PROTOCOL_DRAFT.md) §9;
`phase3d_resets.ResetPolicy`). A reset is an experimenter's sampling decision. It is **not**
curiosity, planning, wall avoidance, or a motivated agent policy, and v0.2's agent still has no
interior motivation.

---

## 11. Why right-censoring does **not** invalidate the paired `Δ_world` contrast

This is the one place where a censored checkpoint is *not* a problem, and the reason is
structural rather than statistical.

Phase 3-D evaluates a **frozen** `f_self` on **matched** static and moving transitions produced
by a bit-identical agent trajectory, and forms

```
Δ_world = E_MC − E_SC
```

where `E_SC` is that same frozen predictor's error on the static branch of the same matched
pairs. Each checkpoint is therefore **its own control**: whatever residual error a checkpoint
carries because it was stopped at update 975 or 1,000 rather than at its unobserved optimum
appears in `E_SC` and in `E_MC` alike, and is subtracted.

What right-censoring *does* limit, and what it does not:

| Quantity | Affected by right-censoring? |
|---|---|
| Absolute `E_SC`, `E_MC`, `E_SS`, `E_MS` | **Yes.** Each is the error of a predictor stopped at an unknown distance from its optimum |
| The paired within-checkpoint contrast `Δ_world = E_MC − E_SC` | **Not invalidated.** The static error of the same frozen predictor on the same matched pairs is subtracted |
| The paired within-checkpoint contrast `Δ_self = E_SS − E_SC` | Same structure, same argument |
| The interaction `I = (E_MS − E_MC) − (E_SS − E_SC)` | Same structure, same argument |
| The *magnitude* of any contrast as an estimate of what a converged predictor would show | **Yes.** A differently trained predictor could yield a different magnitude |
| Comparability of contrasts across checkpoints | **Yes.** Checkpoints differ in training exposure and are not interchangeable |

Two obligations follow, and they are not optional:

> **Checkpoint identity stays visible in every derived metric and report.** Arm, replicate,
> selected update, ceiling flag, and checkpoint SHA-256 accompany every cell, every contrast,
> every CSV row, and every figure. A contrast reported without its checkpoint identity is not a
> reportable result.

> **Checkpoint-by-condition variation is reported, never averaged away first.** If the five
> checkpoints disagree, the disagreement is the finding. Phase 3-D treats the checkpoint as the
> **replicate unit** precisely so that this is visible
> (`phase3d_config.DECISION_REPLICATE_ORGANISATION`, candidate: `f_self checkpoint block`,
> five blocks — pending approval).

---

## 12. Prohibited claims

None of the following is established by this campaign, and no artifact, report, figure, commit
message, or downstream document may state or imply any of them.

| # | Prohibited claim | Why |
|---|---|---|
| 1 | That **binocular vision in isolation** is the cause of the observed difference | The comparison is package-level (§13) |
| 2 | That **absolute errors from different latent spaces are directly comparable** | 384-d single-latent vs 768-d ordered binocular targets; different denominators, different targets, different difficulty (protocol §11.3) |
| 3 | That **v0.2 necessarily has greater asymptotic quality** | Convergence was not established; the asymptote is unobserved (§7, §8) |
| 4 | That the **small final v0.2 variance proves intrinsic stability** | Spread measured at a censored boundary is not a stability measurement |
| 5 | That **v0.2 is universally superior** | One policy, one world (static), one budget, one layout bank, one metric family |
| 6 | That the experiment **established a universal convergence rate** | No convergence was established at all; no rate is estimated |
| 7 | That either package **"learned faster"**, **"adapted sooner"**, or is **"N% faster"** | Protocol §10.5: no common cross-version competence coordinate is authorized |
| 8 | That the agent **learned how to move** | The policy is frozen, exogenous, and unlearnable (protocol §7.2) |
| 9 | That results **generalize to a moving world** | The bridge world was **static**. Independent object motion begins only in Phase 3-D |
| 10 | That a **Phase 2 self-gate or Phase 3 screen has passed** | Engineering milestones are not scientific Phases |

The result is about **adaptive efficiency within the observed budget**, and about nothing else.

---

## 13. Why the result cannot be attributed to binocular vision alone

Two distinct bundling facts apply, and conflating them would itself be an error.

**(a) Within the morphological comparison, the binocular package bundles five differences.**
The [`V0_2_SCOPE.md`](V0_2_SCOPE.md) **2026-07-25 amendment** records that the primary
binocular morphology differs from its capacity-matched **duplicated-channel capacity control**
in exactly five ways: (1) interocular separation and the resulting parallax; (2) eye-axis
orientation (±30° vs 0°); (3) effective union panorama (180° vs 120°); (4) inter-channel
diversity (distinct vs identical observations); and (5) eye-origin longitudinal position (the
duplicated origins sit at `f = r = 0.5D` rather than `f_primary = (√3/4)D ≈ 0.4330127D`,
approximately `0.0669873D` farther forward). Channel capacity is explicitly **not** a sixth
difference — channel count, left/right ordering, per-channel dimensionality (384-d), and total
model-facing input dimensionality are held constant. The amendment's inferential scope is
binding:

> Any primary-over-duplicated advantage is evidence for a benefit of the tested full binocular
> morphology package relative to the duplicated-channel capacity control. It is not evidence
> for a causal effect of interocular separation alone.

The **co-located divergent control** — the only condition that would isolate lateral
sensor-origin separation under otherwise matched geometry — remains **reserved and was never
generated**.

**(b) The bridge's arm contrast bundles more than those five.** This campaign did not compare
primary binocular against the duplicated-channel control. It compared a **v0.1-derived
package** against the **v0.2 primary binocular package**, and those differ simultaneously in
body (point vs disc), aperture (100° vs 180° union), channel count (1 vs 2), latent
dimensionality (384 vs 768), target space, collision semantics, parameter count (676,352 vs
1,069,952), realized trajectories, and prediction difficulty (protocol §6.4). It **isolates no
single mechanism**. No result may be attributed to binocularity, separation, parallax,
panorama, capacity, or morphology alone.

The reserved **monocular** morphology control ([`V0_2_BINOCULAR_CONTRACT.md`](V0_2_BINOCULAR_CONTRACT.md)
§9) remains future work and was not run.

---

## 14. A separate, earlier result — preserved, and **not** merged

Recorded here so it is neither lost nor absorbed into the online finding.

> In **Stage B**, the **duplicated-channel capacity control** reached its selected checkpoints
> **earlier** than the binocular arm — earlier in 2 of 3 paired seeds and at the same step in
> 1 of 3, never later within the observed grid (primary binocular 600, 700, 700; duplicated
> 600, 600, 500).

This is a **different experiment, different comparators, and a different learning regime**:
a fixed replay corpus of 2,400 distinct transitions per arm traversed many times, three seeds
per arm, a 20,000-step budget with a 39-point validation grid, and a comparison of *primary
binocular against its own capacity-matched control* rather than against a v0.1-derived package.

It is recorded as distinct. It is **not** erased, **not** combined with the online result,
**not** reconciled with it, and **not** cited as either supporting or contradicting it. Two
observations from two regimes with two sets of comparators do not average. The Stage B
observation retains exactly the reading given in the
[2026-07-27 project note](V0_2_SCOPE.md): it *cautions against attributing an early window to
binocular separation or perceptual diversity*, and it refutes nothing.

---

## 15. What must not be inherited — the consolidated list

Restated as one list, because these are the specific ways a closed experiment silently becomes
a bad prior for the next one.

1. **`500–700` is not an expected window** for anything (§5).
2. **1,000 updates is not a justified future training budget** (§7).
3. **Selected checkpoints are not "converged predictors"** and may not be described as such
   without their full censoring qualification (§7).
4. **Stage B does not justify a new horizon** — neither longer nor shorter (§5).
5. **The no-reset regime is not the right sampling design** for a phase that needs interior
   transitions (§10).
6. **The wall-dominated state distribution is not the world's distribution**; anything computed
   on it is conditioned on it (§10).
7. **Absolute error magnitudes do not travel** between latent spaces, arms, or phases (§12.2).
8. **Optimizer updates are not the right exposure unit** for a phase that evaluates frozen
   predictors; Phase 3-D counts **evaluated transitions** (§7, and `phase3d_config`).

---

## 16. Decision: advance to Phase 3-D

On the evidence recorded above, the project **advances to Phase 3-D — full dynamic-world
discovery** as defined in [`V0_2_SCOPE.md`](V0_2_SCOPE.md) (2026-07-20 phased workflow).

What advancing does and does not mean:

| Statement | Status |
|---|---|
| A frozen `f_self` trained in the static binocular world exists, is identified, and its selection record is durable | **Yes**, from this campaign — subject to the artifact-custody blocker of §3.1 |
| The next scientific question is what appears in that predictor's residual when part of the world moves on its own | **Yes** — this is the Phase 3-D question |
| Phase 3-D is **discovery, not confirmation** | **Yes**, and it is stated repeatedly in its draft protocol |
| A Phase 3-D discovery run is authorized by this document | **No.** The Phase 3-D protocol is a **draft**, every scientific parameter is a candidate awaiting Pato's approval, and the discovery entry point refuses to start |
| The `WORLD_DYNAMICS_MANIFEST` requirement is satisfied | **No.** It must be frozen *before any first dynamic-world observation*, and it is not frozen |
| `f_dynamic` is trained in Phase 3-D | **No.** It is a clearly separated future extension under a separately frozen protocol |
| The sealed confirmatory split may be opened | **No.** It stays sealed until Phase 3-C, under a frozen `V0_2_PREREGISTRATION.md` that does not yet exist |

Phase 3-D determines which axis and stratification, if any, are fit to become a confirmatory
claim. **It cannot confirm that claim**, and no quantity it produces may be converted into a
verdict.

---

## 17. Change discipline

This document is closed as of **2026-08-09**. The campaign it records is closed as of
2026-08-08 and is never rerun under `swm-orw-1.0`; any change to its arms, data, layout bank or
roles, model, loss, optimizer, seeds, stream design, exposure allocation, validation bank or
schedule, selection rule, or metric creates a new, explicitly versioned experiment.

Its numbers are not recomputed, reweighted, restratified, or reinterpreted after the fact. If a
later analysis of these artifacts produces an observation not recorded here, that observation is
labelled **exploratory**, carries the date it was made, and does not amend this record.

*The bridge measured adaptive efficiency within one budget of fresh paired experience, in a
static world, under one unbiased policy, with the world's boundary dominating the sampled
states. It established no convergence, no asymptote, no mechanism, and no universal rate. The
world has not moved yet.*
