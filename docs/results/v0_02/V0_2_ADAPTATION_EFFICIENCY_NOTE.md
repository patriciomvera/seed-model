# V0.2 — Adaptation-efficiency note: the early learning window and the movement refocus

## 1. Status and date

**Status:** Active v0.2 decision record. Prospective and operational. This is **not** a
pre-registration, **not** a confirmatory result, and **not** a scientific gate.

**Date:** 2026-07-27

**Scope:** Records one empirical observation from the completed `stage_b_first_look_v2`, one
operational budget decision for the next registered phase, and one *exploratory* hypothesis.
It changes no frozen document, no executable default, no manifest, and no emitted artifact.

**Authority.** [`V0_2_STAGE_B_CONTRACT.md`](V0_2_STAGE_B_CONTRACT.md) governs Stage B and is
binding for documentation mutability. [`V0_2_SCOPE.md`](V0_2_SCOPE.md) holds the v0.2 boundary
and carries a dated pointer to this note. The root `README.md` and root
`PREREGISTRATION.md` are **historical frozen documents**; they are unchanged by this note and
their contents are not current authority.

## 2. Provenance

| Item | Reference |
|---|---|
| Governing contract | [`V0_2_STAGE_B_CONTRACT.md`](V0_2_STAGE_B_CONTRACT.md) |
| v2 protocol (frozen pre-run) | [`V0_2_STAGE_B_V2_PROTOCOL.md`](V0_2_STAGE_B_V2_PROTOCOL.md) |
| v2 authorization (provenance) | [`CLAUDE_CODE_STAGE_B_FIRST_LOOK_V2_EXECUTION_PROMPT.md`](CLAUDE_CODE_STAGE_B_FIRST_LOOK_V2_EXECUTION_PROMPT.md) |
| v2 report | [`../v0_2/experiments/stage_b_first_look_v2/STAGE_B_FIRST_LOOK_V2.md`](../../../v0_2/experiments/stage_b_first_look_v2/STAGE_B_FIRST_LOOK_V2.md) |
| v2 machine-readable metrics | [`../v0_2/experiments/stage_b_first_look_v2/stage_b_v2_metrics.json`](../../../v0_2/experiments/stage_b_first_look_v2/stage_b_v2_metrics.json) |
| v2 frozen manifest | [`../v0_2/experiments/stage_b_first_look_v2/stage_b_v2_experiment_manifest.json`](../../../v0_2/experiments/stage_b_first_look_v2/stage_b_v2_experiment_manifest.json) |
| v1 report (parity reference) | [`../v0_2/experiments/stage_b_first_look_v1/STAGE_B_FIRST_LOOK.md`](../../../v0_2/experiments/stage_b_first_look_v1/STAGE_B_FIRST_LOOK.md) |
| v1 machine-readable metrics | [`../v0_2/experiments/stage_b_first_look_v1/stage_b_metrics.json`](../../../v0_2/experiments/stage_b_first_look_v1/stage_b_metrics.json) |
| v0.1 closing report | [`V0_1_CLOSING.md`](../../V0_1_CLOSING.md) |
| Binocular morphology contract | [`V0_2_BINOCULAR_CONTRACT.md`](V0_2_BINOCULAR_CONTRACT.md) |
| This note's authorization | [`CLAUDE_CODE_V0_2_ADAPTATION_EFFICIENCY_DOCS.md`](CLAUDE_CODE_V0_2_ADAPTATION_EFFICIENCY_DOCS.md) |

Relevant commits: `34ffa8c` (v2 implementation), `814ae61` (v2 freeze), `44e3a3c` (v2
results); `a476b4c` / `a5dc764` / `60457d4` for the corresponding v1 milestones.

Numerical claims below are authoritative from the committed result artifacts, not from
narrative text.

## 3. Empirical Stage B v2 record

Six of six registered `stage_b_first_look_v2` runs completed the full 20,000-step budget.
**All six selected validation checkpoints occurred before step 1,000.**

| Condition | Seed | Selected checkpoint |
|---|---:|---:|
| primary binocular | 0 | step 600 |
| primary binocular | 1 | step 700 |
| primary binocular | 2 | step 700 |
| duplicated-channel control | 0 | step 600 |
| duplicated-channel control | 1 | step 600 |
| duplicated-channel control | 2 | step 500 |

- The selected checkpoints span **steps 500–700**.
- **No run selected step 100**, the earliest eligible point on the registered grid.
- The minimum was therefore **bracketed on both sides** within the registered grid, resolving
  the left-censoring of the earlier Stage B v1 observation, in which step 1,000 was the first
  eligible checkpoint and was selected in 6/6 runs.
- **Shared-step parity between v1 and v2 was exact:** maximum absolute validation difference
  `0.0`, and the step-1,000 weight hashes matched the corresponding committed v1 checkpoints.
- The denser validation schedule therefore changed **checkpoint observation and
  localization**, not the training trajectory.
- **Validation degraded after the early observed minimum under continued exposure to the same
  finite corpus.**

On the paired checkpoint timing, the accurate statement is:

> The duplicated control reached its minimum earlier in 2 of 3 paired seeds and at the same
> step in 1 of 3; never later within the observed grid.

A U-shaped validation curve is compatible with overfitting, but it does **not** isolate data
scarcity, model capacity, regularization, or optimization as the sole cause. No single cause is
asserted here for the post-minimum degradation.

Full per-run learning curves, per-eye values, raw numerators and denominators, and the
admissibility results are in the linked v2 report and metrics artifact. They are not
duplicated here.

## 4. Operational decision — the 1,000-step maximum default budget

**`1,000 steps` is the maximum default training budget for the next registered v0.2
agent-generated movement phase**, unless a separately versioned protocol, frozen before
execution, authorizes a different budget.

What the ceiling is:

- a **prudent margin** beyond the latest Stage B v2 minimum (step 700);
- a way to **redirect compute** away from repeated optimization over the same small corpus and
  toward more varied experience — live trajectories, actions, layouts, perturbations, and
  environmental variation.

What the ceiling is **not**:

- **not** a performance target the optimizer must reach;
- **not** a scientific success criterion or threshold;
- **not** a mandatory stopping point — a valid pre-registered stopping rule may stop earlier;
- **not** a universal constant, and **not** automatically transferable to later versions or to
  different learning regimes.

Operating conditions:

- Early validation must remain **dense enough to observe the learning window**. A budget this
  small is only interpretable with a validation grid fine enough to locate the minimum inside
  it.
- If validation is **still improving at step 1,000**, the result is reported as
  **right-censored at the registered boundary**.
- **Do not increase the budget after inspecting that result.** Any extension requires a
  separately versioned protocol frozen before rerunning.
- This note changes **no executable default, manifest, configuration, or training code**. The
  Stage B executable budget remains as frozen; the 1,000-step ceiling applies to the *next*
  registered phase and must be recorded in that phase's own frozen protocol.

## Cross-version interpretation

Record the following as a preliminary cross-version observation, not as an established
causal finding:

> Under the executed Stage B v2 protocol, the current v0.2 system reached its best
> validation checkpoints between steps 500 and 700. This is substantially earlier in
> optimizer-step coordinates than the useful training regime previously observed in v0.1.

Do not yet equate this observation with proven sample-efficient adaptation. Corpus size,
batch size, repeated exposure, morphology, aperture, target complexity, and validation
schedules differ between versions. Where committed artifacts permit, report training
exposure in optimizer steps, examples presented, distinct transitions, and epochs.

The observation motivates, but does not prove, the working hypothesis:

> Perceptual systems that organize action-relevant structure more effectively may reduce
> the experience required for adaptation.

The duplicated-channel arm selected the same checkpoint as the primary arm for seed 0 and
an earlier checkpoint for seeds 1 and 2. This cautions against attributing the early
learning window specifically to binocular separation or greater perceptual diversity. It
does not by itself refute the broader perceptual-organization hypothesis because the two
arms differ in panorama, inter-channel diversity, target dynamics, and predictive
difficulty.

The next agent-generated movement phase should preserve the planned v0.1/v0.2 comparison
under matched exposure accounting wherever technically meaningful. The reserved monocular
arm remains a future morphology control and must not replace or delay that project-level
comparison without separate authorization.

## 6. Exploratory perceptual-organization hypothesis

Stated as three separable things, so they are never conflated:

**Observation.**

> Under the registered Stage B v2 regime, all six runs selected their best observed validation
> checkpoint between steps 500 and 700.

**Operational decision.**

> The next agent-generated movement protocol will use 1,000 training steps as its maximum
> default budget, preserving a margin beyond the latest Stage B v2 minimum while redirecting
> compute toward more diverse experience.

**Exploratory hypothesis.**

> Perceptual systems that organize action-relevant structure more effectively may reduce the
> experience required for adaptation.

The wider biological motivation, stated carefully:

> In natural organisms, perceptual morphology helps structure which regularities are
> accessible, ambiguous, or salient to learning. Seed Model therefore treats perception not as
> a neutral input pipe, but as part of the machinery that can shape adaptation.

The finding is meaningful because v0.2 found a useful predictive regime **surprisingly early
in optimizer-step coordinates**. Its causal explanation remains open. Methodological caution
qualifies that observation; it does not erase it.

**The project is not optimizing metrics for their own sake.** Metrics are diagnostic
instruments used to determine whether the agent adapts, uses action information, generalizes,
and preserves predictive coherence in increasingly variable or chaotic environments. Lower
error and higher PSS are not the objective.

## 7. Alternative explanations and explicit non-claims

The early window is compatible with several explanations this note cannot separate:

- a **small finite corpus** (2,400 distinct training transitions per arm) that is traversed
  many times, so a useful regime is reached in few optimizer steps and later exposure adds
  little new information;
- **model capacity** relative to that corpus;
- **absence of regularization or a learning-rate schedule** in the inherited optimizer;
- **target dynamics** — the difficulty and predictability of the next-latent target;
- **perceptual organization** — the hypothesis above;
- ordinary **optimization dynamics** under AdamW at the inherited learning rate.

This note does **not** claim:

- proven binocular superiority;
- a causal effect of disparity or binocular separation;
- proven sample efficiency relative to v0.1;
- universal superiority of v0.2;
- that the duplicated arm refutes the broader perceptual-organization hypothesis;
- that Stage B isolated perception from all other cross-version changes;
- that data quantity is proven to be the only limitation;
- that the validation layouts used for checkpoint selection are sealed confirmatory held-out
  layouts — **they are not**. Stage B validation used two *discovery* layouts. The four
  registered held-out layouts (`layout_000`, `layout_002`, `layout_007`, `layout_009`) remain
  **sealed** and were never opened in v1 or v2; there is no Stage B test score;
- that a final scientific gate has been passed. As in contract §0.1, engineering **Stages** are
  not scientific **Phases**: Stage B passes no Phase 2 self-gate and runs no Phase 3 screen.

The primary-versus-duplicated contrast remains what
[`V0_2_BINOCULAR_CONTRACT.md`](V0_2_BINOCULAR_CONTRACT.md) §17 defines: the full tested
binocular morphology package against a capacity-matched duplicated input, bundling five
differences and isolating no single mechanism.

## 8. Next agent-generated movement phase

The active route is the **next agent-generated movement phase**. In order:

1. Introduce **agent-generated / live movement**.
2. Evaluate adaptation under that movement regime.
3. Compare v0.2 with v0.1 under a **matched movement protocol** wherever technically
   meaningful.
4. Report **both optimizer-step timing and exposure accounting**.

**Terminology — what has and has not happened.** The agent has moved; the claim "the agent has
never moved" would be inaccurate. The distinctions that matter:

| Term | Status in the project |
|---|---|
| **Replayed / pre-generated movement-conditioned transitions** | **Used so far.** Stage A generated random-walk trajectories once per (layout, trajectory), morphology-free, then replayed them through both arms. Stage B consumed those stored transitions only. v0.1 likewise trained on pre-generated random-walk rollouts. |
| **Agent-generated / live movement** | **The next phase.** Movement produced during the run rather than replayed from a stored corpus. |
| **Closed-loop trajectory generation** | Not yet introduced; the policy is unbiased and consumes no percept, so no perception→action loop exists. |
| **Independent object or world motion** | Not yet introduced. Autonomous world dynamics are the Phase 3 novelty in [`V0_2_SCOPE.md`](V0_2_SCOPE.md); the Stage A/B world is static. |

The full next protocol is **not** invented or executed here.

## 9. Planned v0.1 / v0.2 comparison

The comparison is a **prospective measurement requirement**, not authorization to run it now.
Where technically meaningful, the next phase should align:

- experience budget;
- seeds;
- layouts and split roles;
- action schedule or trajectory-generation policy;
- validation grid;
- checkpoint-selection rule;
- exposure accounting;
- competence criterion.

Where alignment is not technically meaningful, the difference must be named rather than
silently absorbed into the comparison.

## 10. Exposure accounting

Values below are recovered from committed artifacts only. Anything not recoverable is marked
as such, with what would be needed to recover it.

| Dimension | v0.1 (predictor phase) | v0.2 Stage B (v1 and v2) |
|---|---|---|
| Corpus | 40 layouts: 28 train / 6 validation / 6 test | `discovery_small_v1`: 12 registered layouts — 8 discovery / 4 held-out (sealed); 3,200 transitions per arm |
| Distinct training transitions | **280,000** (28 train layouts × 10,000; `N_PER_LAYOUT = 10000` in the committed Colab notebook) | **2,400 per arm** (6 train layouts × 400) |
| Distinct validation transitions | 5,400 stratified evaluation transitions (6 layouts × 900); test 5,400 | **800 per arm** (2 discovery-validation layouts × 400) |
| Batch size | 256 | 256 |
| Optimizer steps — registered budget | 100,000 max | 20,000 (fixed; both v1 and v2) |
| Optimizer steps — at selected checkpoint | *not recoverable from committed artifacts* | **500–700** (v2); 1,000 in v1, where it was the first eligible point |
| Examples presented — budget-implied maximum | 25,600,000 | 5,120,000 |
| Examples presented — at selected checkpoint | *not recoverable from committed artifacts* | **128,000–179,200** (v2) |
| Repeated passes — budget-implied maximum | ≈ 91.4 over 280,000 | ≈ 2,133 over 2,400 |
| Repeated passes — at selected checkpoint | *not recoverable from committed artifacts* | **≈ 53–75** over 2,400 (v2) |
| Validation cadence | every 1,000 steps | v1: every 1,000 steps. v2: step 0 (diagnostic) then 100–2,000 every 100 and 3,000–20,000 every 1,000 — 39 evaluations, 38 eligible |
| Checkpoint-selection rule | lowest validation cosine error; ties → earliest | identical rule, on the equal-eye mean validation cosine |
| Movement-generation method | pre-generated random-walk rollouts (`instinct.random_walk_action`) | pre-generated random-walk trajectories, built morphology-free and replayed through both arms |
| Seeds | 5 (`0–4`) | 3 (`0, 1, 2`) |
| Layout roles | train / validation / **test opened once** | train / discovery-validation / **held-out never opened** |

**Not recoverable, and what would be needed.** v0.1's per-seed selected optimizer step, its
actual examples presented, and its actual repeated passes are not recoverable from committed
artifacts: `experiment/logs/` is git-ignored and no `validation_results.json`,
`predictor_experiment_manifest.json`, or `predictor_checkpoints.json` was committed for v0.1.
The committed Colab notebook retains per-seed validation PSS in its stored outputs but not the
selected steps. Recovering them would require the archived v0.1 run directory (the Drive
results folder recorded in the notebook output) or a re-run under the frozen v0.1
configuration — neither is undertaken here.

**This table exists to make the early v0.2 window interpretable, not to block or retract the
observation.** The two versions differ by roughly two orders of magnitude in distinct training
transitions, in opposite directions for corpus size and repeated passes, which is exactly why
optimizer-step counts alone cannot settle the sample-efficiency question.

## 11. Future reserved monocular control

> A reserved future morphology control that may help isolate perceptual factors after the
> planned project-level movement comparison.

It is **not** the primary route, **not** the required next experiment, and **not** a
prerequisite that blocks movement. It must not replace, delay, or redefine the planned
v0.1/v0.2 movement comparison. Its geometry and control status are already fixed by
[`V0_2_BINOCULAR_CONTRACT.md`](V0_2_BINOCULAR_CONTRACT.md) §9; nothing here changes them.

## 12. Plateau-rule lesson

An operational lesson from the v1 → v2 cadence change, recorded so it is not relearned:

- A plateau rule expressed as **a number of evaluations** is coupled to the **validation
  cadence**.
- Changing validation frequency can therefore change **when such a rule activates**, even when
  the underlying training trajectory is **identical** — as the exact v1/v2 shared-step parity
  demonstrates.
- Future stopping or adequacy rules should use **training steps, optimizer updates,
  transitions/examples presented, or another cadence-independent exposure unit**.
- **Validation cadence should remain an observation schedule** and must not silently redefine
  the stopping rule.
- Stage B v1 and v2 calculations are **not retroactively altered**. Both remain as emitted and
  reproducible; the v2 protocol §5 records how the inherited rule was handled at the time.

## 13. Decision record

| # | Decision | Status |
|---|---|---|
| 1 | `stage_b_first_look_v2` is **complete**; 6/6 runs finished the registered budget | Recorded |
| 2 | The useful validation window is localized to **steps 500–700**, bracketed on both sides | Recorded |
| 3 | v1/v2 shared-step parity was **exact**; cadence changed observation, not training | Recorded |
| 4 | **1,000 steps** is the maximum default budget for the next registered agent-generated movement phase | Adopted, prospective |
| 5 | Compute is redirected from repeated exposure toward **more varied experience** | Adopted, prospective |
| 6 | The cross-version timing observation is **preliminary**, not proven sample efficiency | Recorded |
| 7 | Perceptual organization → adaptation efficiency is an **exploratory hypothesis** | Open |
| 8 | The next step is **agent-generated movement + the v0.1/v0.2 comparison** | Active route |
| 9 | The monocular arm is a **reserved future morphology control** | Deferred |
| 10 | Stopping/adequacy rules should use **cadence-independent exposure units** | Adopted, prospective |

*This note records an observation, a budget decision, and a hypothesis — in that order, and
without collapsing them into one another. The causal explanation of the early window remains
open, and the next measurement is movement.*
