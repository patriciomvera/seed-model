# EXP-002 prospective protocol — 2026-10-12 (America/Santiago)

Prepared after inspection of the corrected eight-bundle pilot and V04-OBS-001,
before executing any seeds in this evaluation. Authority is the handoff at
`bac387bcfa4b969dab087475213937bf0413b06a`. v0.4 remains open after this comparison.

## Frozen comparison and stopping rule

44 independent fresh bundles, A1/A2/B/C, 176 worlds and 264 organism lives, each
1,024 transitions. Complete all cells regardless of effects, significance,
survival or precision. Pilots are not pooled. The full configuration is
`config.json`; only experiment metadata, cohort size, seeds and observer settings
change from the corrected pilot. Resources and simulator/controller inputs are
unchanged, and all 23 historical reference modules remain intact. Reuse the
corrected runner's scene construction, sampling, initial states and life function.
No controller redesign, migration, sweep or social rule is installed.

Fresh domains: `v04/exp002/formal/evaluation`, root 202610120402;
`v04/exp002/formal/engineering` for fixtures; `v04/exp002/formal/analysis` for
bootstrap, seed 202610120499. Analysis RNG is derived by SHA-256 of domain/seed,
first 16 hexadecimal digits, NumPy default_rng. The manifest fixes starts,
reflection, role assignment, phases, private controller seeds and allocation seed.
World execution order/worker scheduling cannot enter those streams.

## Precision planning and inference

Recompute sample SD of the eight corrected pilot case C-minus-B values.
Choose the smallest N with t(.975,N-1)*s/sqrt(N) <= .05. `planning.json` records
the calculation: s=.16287140557029836, N=44; 1.25s and 1.5s give 67 and 95,
sensitivity calculations only. This small-pilot SD is uncertain. The .05 target
is a chosen resolution, not a biological threshold or equivalence margin;
t planning does not guarantee realized bootstrap precision or power.

Sole primary endpoint: full-horizon sum of post-transition energy divided by
1,024, with zero tails after exhaustion. For each case average B roles, average
C roles, then D=C-B. Mean D receives a paired whole-case percentile bootstrap
95% interval, 20,000 resamples, linear 2.5/97.5 percentiles. Reuse the same
case-index draws across complete paired contrasts. Report achieved half-width.
An interval spanning zero is unresolved, not equivalence. B-minus-matched-A and
C-minus-matched-A are secondary descriptive contrasts. Nominal secondary and
exploratory intervals are not simultaneous family-wide guarantees. No composite
success criterion or spatial rescue of reserve inference.

## Secondary spatial and exploratory movement definitions

Fixed early window: post-transition 1..128 inclusive. Mean center separation
in body lengths per B/C case, then C-B, with equal case weight and whole-case
bootstrap. Check every organism is alive and retains at least .25 reserve at
128. Diagnose violations; never insert zero separation or shorten this window.
Retain distinct D3 common B/C prefix, ending before the first post-transition
terminal record among all four organisms. Report each prefix, contributing
cases and coverage counts at every timestamp. Cases, not frames, receive equal
weight. Condition-specific longer joint-alive traces are supplementary.

Observer-only dyadic measures: separation; cos(theta1-theta2); each actual
displacement from successive positions, using manifest positions at t=0.
Both moving means both norms exceed 1e-6*L. Realized direction alignment is
the normalized dot product only then; stationary directions are null, not zero
or carried forward. Eligible timestamps require both bodies alive at the
post-transition timestamp. The matched A1/A2 overlay is a descriptive
independent-path reference, not a causal null or a cross-case pseudo-pair.

Summarize early eligible frames both with all recorded pair contacts and after
excluding pair-contact rejection frames. Each summary reports eligible,
both-moving, stationary and contact-excluded denominators; contact-free
conditioning is descriptive, not causal isolation. Cohort means give eligible
cases equal weight; all-null cases remain missing with explicit counts.
Per-case traces include feeding, reserve, authority, companion exposure and
contact. Exposure counts are the existing final-bin depth reductions versus
the companion-absent scene, not food-visibility reconstruction. Contact records
pair collision rejection, not all wall obstruction. No no-food-visible or
lagged-turning analysis is added. Additional inspection-selected analyses must
be marked post hoc. Common resources, geometry, occlusion and obstruction remain
unresolved explanations; similarity is not recognition, cooperation or benefit.
Report nominal C-minus-B intervals for case-level both-moving fraction, heading
cosine and moving alignment under each filter; undefined pairs remain missing.
Report cases with nonpositive early realized alignment as counterexamples to
pervasive positive alignment, not as a new coordination hypothesis test.

## Integrity, views and execution identity

Commit this protocol, configuration, manifest, planning and runtime source
hashes before evaluation, then seal once against that actual committed tree.
Runtime identity records Python, NumPy and SciPy versions. Keep that seal at
later results commits. Atomic complete-world gzip checkpoints carry input and
executable identity plus integrity; reuse valid cells, reject mismatches or
corruption. Collection requires 4N worlds and 6N lives. Analysis/rendering never
simulate missing records. Invalid energies/poses, incorrect zero tails or
reserve endpoints reject collection. Missing spatial/alignment values retain
explicit nulls, coverage and contributing-case counts, never zero imputation.
Report execution failures, if any, without substituting favorable cells.

Views: all-case atlas; per-case synchronized A1/A2/B/C playback, matched-A
overlay and dyadic traces; detailed cases ranked by D then case ID at ranks
0, floor(N/2), N-1. Readable time, prey, energy, feed/contact markers and action
authority. Additional interesting examples, if selected, are labeled post hoc.
Both inherited embodiment adaptations remain explicit: common angular support
broadens silhouettes; conservative polygon rollback replaces disc sliding.
Terminal bodies are excluded from proximity, even though observer records persist.

## Commands from repository root

```powershell
python v0_4/experiments/exp_002_shared_world_evaluation/run.py --prepare
python -m pytest v0_4/tests -q --basetemp=C:/seed-world-model/v0_4/.test-tmp-exp002-01
# Commit scoped snapshot, then seal once.
python v0_4/experiments/exp_002_shared_world_evaluation/run.py --seal
python v0_4/experiments/exp_002_shared_world_evaluation/run.py --evaluate --workers 4
python v0_4/experiments/exp_002_shared_world_evaluation/run.py --validate --analyze --render
```

At the completed results commit skip preparation/sealing and retain the committed
execution record. `--evaluate` resumes without rerunning compatible worlds;
`--max-worlds N` bounds newly collected worlds, not scientific stopping. Results
go exclusively to this experiment's `results/<input_identity>/`. Report actual
runtime/storage, completed counts, individual failures and limits after execution.
