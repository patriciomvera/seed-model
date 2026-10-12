# Codex handoff — formal shared-world evaluation and exploratory joint movement

Date: 2026-10-12 (America/Santiago).
Status: implementation and execution brief; no new evaluation has run.
Reviewed repository baseline: `fd546389f123eb2dbb8b29f94eda31f47c77a145`.

## Objective and authority

Implement, prospectively freeze, run, analyze, and render a fresh formal A/B/C
evaluation using the corrected EXP-001 organism and unchanged resources. Add
planned exploratory analysis of joint movement motivated by V04-OBS-001.
Complete the work on `main`, commit scoped changes, and push normally.
Preparation and execution are included in this task; do not stop after a plan
or an implementation-only handoff.

This brief records the author's decision to retain resources and proceed with
the reserve comparison. It chooses 128 transitions as the fixed early spatial
window and introduces the numerical precision target below as a planning
decision. These choices follow inspection of the exploratory pilot and precede
the new evaluation cohort. Do not describe them as preceding the pilot.

Read applicable `AGENTS.md` instructions. Write project content in English.
Preserve unrelated local changes; do not reset, broadly stage, or stash them.
Work directly on `main`; do not create a review branch or force-push. Reconcile
the remote safely if it has advanced since the reviewed baseline.

## Sources and continuity

Read these repository sources before editing:

- [Canonical D3 design and dated amendments](README.md), especially sections 3–9.
- [V04-OBS-001](V04_OBS_001_JOINT_MOVEMENT.md).
- [Project evolution](../PROJECT_EVOLUTION.md); migration is a later horizon.
- [Corrected pilot provenance](../../v0_4/experiments/exp_001_shared_world_pilot/corrected/README.md),
  [configuration](../../v0_4/experiments/exp_001_shared_world_pilot/corrected/config.json),
  [results](../../v0_4/experiments/exp_001_shared_world_pilot/corrected/RESULTS.md),
  and its runner, analysis, tests, execution record, and checkpoints.

The authoritative pilot is the corrected eight-bundle cohort, executed from
`db46a6bf96c5d7dcd8a5d443090247a11b0cbd37`, with input identity
`2cf823311e90e44f625fdca58d631f8eaac5ce91ebedca7d5fa6749f9f7a4077`.
The original simplified pilot is separate historical evidence.

Keep both pilots, frozen v0.3 records, the 23 historical reference modules, and
the corrected execution record intact. Do not reseal the pilot or put new
results under its identity. Use a separate experiment directory:
`v0_4/experiments/exp_002_shared_world_evaluation/`.
Reuse the corrected implementation without replacing the inherited controller
or refactoring frozen execution inputs merely for convenience.

## Experimental conditions and unchanged mechanisms

Each independent case bundle contains four worlds and six lives:

- A1 and A2: separate solitary counterparts of the two paired roles.
- B: two organisms sharing resources and contact, without companion visibility.
- C: the same paired setup, with companion bodies in ordinary visual geometry.

Preserve the corrected sampling and matching of initial poses, prey phases,
controller seeds, role assignment, and allocation randomness. Preserve separate
organism state, memory, energy, and RNG streams. Use fresh evaluation seed
domains disjoint from both pilots and engineering runs.

Retain the complete corrected physical and controller configuration. In
particular: horizon 1,024; initial reserve 0.75; reserve cap 1; metabolism 1/256;
food yield 0.25; two prey; eight fully unavailable replenishment transitions;
the same arena, prey motion, morphology, capture, memory, and terminal-body
semantics. Resources are not doubled for pairs.

Keep both embodiment adaptations explicit and unchanged: common angular
subsampling/support broadens silhouettes, and conservative polygon contact
rollback replaces historical disc sliding. Contact can impede movement.
C−B estimates the total visibility intervention, including geometric responses,
occlusion, and ensuing partner behavior; it does not isolate recognition or
reciprocal responsiveness.

No resource tuning, controller redesign, social reward, flocking rule,
live-versus-replay arm, migration, new medium, larger population, or parameter
sweep belongs to this evaluation. DINOv2 and the learned latent predictor are
not active components of this reference controller.

## Primary endpoint and precision-based sample size

For each organism, use the inherited full-horizon restricted mean reserve:

`R = sum(E_post[t] for t = 1..1024) / 1024`.

Terminal exhaustion contributes zero thereafter; it is an outcome, not missing
data. This endpoint is neither final energy alone nor a survivor-only average.
Within each case, average the two organisms in B and separately in C, then
compute `D = R_C_pair - R_B_pair`. The primary estimand is the mean of these
paired case differences.

Planning target: an approximate two-sided 95% interval half-width of 0.05
normalized reserve units, five percentage points of full reserve. This is a
chosen estimation resolution, not an equivalence margin or an established
biological threshold.

Recompute the sample standard deviation from the eight corrected pilot
`case_summaries[*].C_minus_B` values. Expected `s = 0.16287140557029836`.
Use the smallest integer N satisfying
`t_(0.975, N-1) * s / sqrt(N) <= 0.05`.
This gives **44 fresh bundles: 176 worlds and 264 lives**. Verify the calculation
and freeze N before any evaluation execution. Do not pool the eight pilot
bundles into the formal cohort.

Document the uncertainty of this small-pilot planning estimate. At 1.25s and
1.5s the same calculation gives 67 and 95 bundles, respectively; report these
as sensitivity calculations, not additional runs. The working choice is N=44.
The t approximation plans precision; it does not guarantee the realized
bootstrap interval width or power. Report achieved precision even if worse
than planned. Do not extend or stop the cohort based on observed effects,
significance, survival, or interval width.

Use a paired case bootstrap with 20,000 resamples and a fixed, separately
declared analysis seed; report a two-sided percentile 95% interval for mean D.
Resample whole bundles. Organisms, transitions, and captures are not independent
replicates. Report B−matched-A and C−matched-A as secondary descriptive contrasts.
Report individual outcomes and within-pair imbalance alongside pair means.

Reserve is the sole primary inferential endpoint. Spatial and joint-movement
analyses below have their stated secondary/exploratory status. Their intervals
are nominal, not simultaneous family-wide guarantees. Do not create a composite
success criterion or let a spatial pattern rescue an unresolved reserve result.
An interval spanning zero is unresolved, not evidence of equivalence.

## Fixed early spatial window and retained D3 summary

Add a planned secondary mean body-center separation, in body lengths, over
post-transition timestamps **1 through 128 inclusive**. Compute each condition's
case mean, then C−B, and summarize over independent cases with paired
case-bootstrap uncertainty.

The window is chosen before new outcomes. With the unchanged energy rules,
an unfed organism retains 0.25 reserve after 128 transitions, so metabolic
exhaustion should not truncate this window. Verify that invariant. If a record
violates it, diagnose the discrepancy; never insert zero separation or silently
select a shorter interval. Missing or invalid observations must be reported.

Also retain the original D3 summary over the common prefix during which all
four B/C organisms remain alive at the same post-transition timestamps. Keep
its definition distinct from the fixed 128-transition metric. Report per-case
prefix lengths, contributing cases, and coverage over time. Give cases equal
weight in cohort means; longer surviving cases must not silently receive more
weight through pooled timestamps. Terminal bodies are excluded from behavioral
proximity summaries.

## Planned exploratory view of joint movement

Describe this as dyadic movement organization; two organisms do not establish
herd or shoal behavior. Derive observer-only measures from existing records
where possible, without changing actions or dynamics:

- Separation over synchronized time and relative bodily heading, using
  `cos(theta_1 - theta_2)`.
- Actual displacement for each organism from consecutive positions, using the
  manifest pose at t=0. Report the fraction of eligible transitions in which
  both displacements exceed `1e-6 * body_length`.
- Alignment of realized movement directions, as the normalized dot product of
  displacement vectors, only when both exceed that threshold. Stationary
  directions are undefined, not zero or carried forward.
- Recorded pair-contact rejection, companion visual exposure, feeding events,
  energy, and action authority alongside these traces.

Compute planned summaries for the fixed early window. Longer joint-alive views
remain supplementary with their own visible coverage. Show movement summaries
with and without recorded pair-contact transitions, and always report their
denominators. Contact-free filtering is descriptive conditioning on an outcome
of the simulation, not a causal isolation of visibility. Recorded contact marks
pair collision rejection; it does not enumerate all wall obstruction.

Use matched A1/A2 trajectory overlays as a descriptive independent-path
reference. They lack shared depletion and contact and are not a pure causal
null. Do not construct arbitrary cross-case pseudo-pairs or claim significance
from frame-level similarity.

Discuss common resources, geometric attraction/avoidance, occlusion, and
mechanical obstruction as unresolved explanations. A no-food-visible slice
would require reconstructing actual sensory visibility; absence of capture or
global prey availability is not a valid substitute. That reconstruction and
lagged-turning or perceptual-category probes are optional later analyses, not
prerequisites here. Label any additional analysis chosen after inspection as
post hoc. Visual similarity alone does not establish recognition, cooperation,
intentional following, learning, or adaptive benefit.

## Prospective record, execution, and useful outputs

Before running evaluation seeds, commit a compact dated protocol and executable
snapshot containing the above decisions, full configuration, manifest, source
identity, seed domains, stopping rule, analysis settings, missingness rules, and
trajectory-selection rule. Append a dated pointer in the canonical v0.4 record;
preserve its prior text and distinguish this cohort from pilot evidence.

Adapt collection counts to N: four worlds and six lives per complete bundle.
The pilot collector hard-codes 32 worlds and 48 lives; do not accidentally retain
those limits or modify its frozen runner. Separate simulation, validation,
analysis, and rendering. Use atomic compatible checkpoints, reject mismatched
identity or corruption, and resume interruptions without rerunning valid worlds.
Analysis must not silently simulate missing records. Seal the new experiment
against its actual committed runtime inputs, not a later results commit.

Use focused tests for reserve averaging and zero tails, 128-step indexing,
pairing, missingness, stationary-direction handling, bootstrap units, dynamic
cohort counts, checkpoint compatibility, and resume. Run applicable existing
v0.4 checks. Engineering fixtures must use separate seeds, not evaluation cases.
Preserve numerical simulator behavior when adding observer analysis.

Complete the declared cohort and produce:

- Machine-readable case and individual outcomes, uncertainty and coverage;
  explicit achieved counts, energy-ledger checks, and any failed executions.
- A report separating primary reserve inference, planned spatial results, and
  exploratory joint-movement interpretation, including counterexamples and
  both embodiment limitations.
- An all-case trajectory overview and synchronized playback of A1, A2, B, C,
  with readable paths, prey, time, energy, feeding, contact, and authority.
  Keep the player's controls and panels usable without overlap.
- Detailed minimum, upper-median, and maximum cases ranked by C−B reserve,
  breaking ties by case ID. For N cases use zero-based ranks 0, floor(N/2),
  N−1. Label additional interesting examples as post hoc.
- Exact reproduction/resume commands, execution and results commit references,
  and a brief account of runtime and storage requirements.

Verify the views and relevant tests, commit scoped artifacts, and push to
`origin/main` normally. Report what actually completed; if interrupted, retain
compatible checkpoints and state the remaining work. No favorable outcome is
required, and completion of this comparison does not itself close v0.4.
