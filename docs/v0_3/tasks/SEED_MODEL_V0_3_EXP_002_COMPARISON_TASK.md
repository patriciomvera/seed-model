# Task: Seed Model v0.3 — EXP-002 prospective S0 representation comparison

Prepared: 2026-09-15.

Known starting reference: `cc16b5329310025f260a7ca2684ef9e991ac62c7` in `patriciomvera/seed-world-model`.

Suggested task location: `docs/v0_3/tasks/SEED_MODEL_V0_3_EXP_002_COMPARISON_TASK.md`.

## Authorization and objective

Implement, verify, freeze, locally execute, analyze, and report one bounded exploratory experiment comparing the two implemented associative representations with a matched memory-disabled control. Complete the declared experiment; do not stop after producing a protocol or runner. Earlier engineering-only stopping points do not apply to this new task.

Work directly on `main`, follow applicable `AGENTS.md` instructions, and use English for all project content and commits. Inspect actual local/remote state, preserve unrelated changes and compatible newer work, and do not reset to the reference SHA. Preserve all historical versions and frozen EXP-001 files. Use small commits and normal pushes.

Question: under the same static uniform-food S0 condition, does candidate-local representation improve maintenance of the organism's energy reserve relative to scene-conditioned representation, and how do acquisition, retrieval, and actual action influence differ? The memory-disabled arm supplies the contemporary innate reference.

This is a prospective follow-up informed by EXP-001, not a powered confirmatory study, a search for the best parameters, or an evaluation across different ecologies. Benefit, no observed benefit, harm, and sparse mechanism use are all valid outcomes.

## 1. Preserve the current organism and declare three arms

Read the canonical v0.3 design, experience contract, scenario comparison plan, EXP-001 protocol/configuration/report and erratum, and the current memory, controller, S0, and experiment tests.

Use the existing implementation through the normal integrated transition:

| Arm ID | Controller configuration |
|---|---|
| `memory_disabled` | `enabled=False`, `representation="scene_context_v1"` |
| `scene_memory` | `enabled=True`, `representation="scene_context_v1"` |
| `local_memory` | `enabled=True`, `representation="candidate_local_v1"` |

All arms use the same controller machinery, body, sensors, physics, energy, ROM, and reset rules. Memory may rank visible compact candidates only during approach. Avoid, persist, and explore retain their current authority and behavior.

Freeze the complete existing memory configuration, differing only as specified above:

- Capacity 16; trace horizon 3; trace decay 0.5; learning rate 0.5; retention maximum age 12.
- Four pools per eye; distance maximum 20; distance bins 8; bearing bins 12; width bins 8; energy/forward bins 4.
- Existing exact matching, quantization, zero initialization, ranking/ties, delayed energy credit, expiry, and deterministic eviction.

Keep the present metabolism, energy-derived hunger, weakening, and urgency rule unchanged. Do not add a time-since-meal input, circadian cycle, sleep, reproduction, aging, a trust multiplier, new senses, predictor/integrator work, or new memory costs. Record the full circadian model as deferred work.

The disabled reference can be shared because both disabled representations should produce identical behavior. Verify this on the separate smoke cases below, comparing actions, body/energy/food trajectories, ROM state, and RNG state. Representation metadata and key dimensions may differ. If valid neutral behavior differs, resolve the engineering defect before freezing; do not silently substitute a fourth scientific arm.

## 2. Keep the S0 world fixed

Reuse EXP-001's declared geometry, resource rules, and initial-state distribution, with fresh random draws:

- World width 12 and height 10.
- Food centers `(5.0, 3.5)` and `(6.0, 6.5)`.
- Each source: radius 0.4, energy yield 0.25, initially available, fixed-site reappearance delay 8 under the existing resolver convention.
- Inert equilateral triangle: center `(4.0, 5.0)`, circumradius 0.45, orientation 0 radians.
- Existing morphology, binocular rays, and visual-only food surfaces; food remains absent from collision geometry.
- Metabolic decrement `1/256`; initial energy 0.75; empty acquired memory and newborn ROM working state.
- Independent initial draws: x uniform on `[1.8, 2.2]`, y uniform on `[4.8, 5.2]`, heading uniform on `[-10, 10]` degrees.
- Assign reflection by case-index parity. Reflect geometry and pose about the horizontal midline, including heading sign. Sample every case independently before applying reflection; reflected twins of one draw are not independent cases.

Do not change scarcity, food quality, geometry, horizon, or instinct in response to EXP-001's survival ceiling. This experiment isolates the representation contrast in the existing world. The two reflections are strata within one ecology.

Check structural validity before evaluation: valid initial body placement, no initial food contact, accessible food geometry, and candidate/action opportunities. Count distinct actual directed commands separately from quantized action encodings. Record candidate counts and distinct keys for both representations. Candidate-local aliasing is part of the intervention, not a reason to reject a start or change geometry. Preserve every planned draw; fail clearly on an actual structural configuration error rather than silently resampling.

## 3. Fix independent cases, pairing, and execution budget

Create `v0_3/experiments/exp_002_s0_representation_comparison/` using existing repository conventions. Keep the runner and analysis small and experiment-specific. Reuse suitable code by explicit provenance; do not modify EXP-001's runner or extract a shared framework that requires historical edits.

The scientific budget is fixed:

- 64 independently sampled cases: 32 base and 32 reflected.
- All three arms in every case: 192 evaluation lifetimes.
- Each lifetime ends on terminal exhaustion or after 512 completed transitions.
- No favorable-result stopping, extra evaluation cases, post-hoc exclusions, or parameter selection.

Use root seed `2026091502` and analysis seed `202609150201`. Derive separate initial-state and controller seeds with explicit experiment/phase namespaces, for example:

- `exp002/evaluation/initial` and `exp002/evaluation/controller`.
- `exp002/smoke/initial` and `exp002/smoke/controller`.

Include the case index in derivation. Do not include the arm name in a case's controller seed: the three arms must start from identical controller RNG states, with independently owned generators and organism/environment state.

Store the concrete seed values, poses, reflection assignments, arm order, and full configuration in separate evaluation and smoke manifests before evaluation. Qualify case identity by experiment and phase; a numeric suffix such as `000` alone is not globally unique. Preserve large integer seeds exactly in JSON; never round-trip them through floating-point numbers.

Use two independent smoke cases, one in each reflection stratum, capped at 32 transitions each. Run the three declared arms and the candidate-local disabled variant on each smoke case solely for engineering checks. On one of those same smoke cases, the three declared arms may also be run without instrumentation to verify observer neutrality. These are at most 11 short smoke executions, excluded from evaluation.

The smoke generator must actually use its distinct namespaces. Tests must compare generated initial/controller seeds and concrete case records; different labels on reused evaluation cases are insufficient. Check uniqueness within evaluation and disjointness from smoke and EXP-001 cases/seeds. Do not obtain smoke cases by slicing the evaluation manifest.

All evaluation lives begin with empty memory and learn only through their own executed transitions. No injected values, tutorial actions, synthetic rewards, pretraining, transferred memories, teleports, or within-life resets are allowed. Consumption-dependent reappearance schedules may diverge between arms after actions diverge; this is an endogenous consequence of the intervention.

## 4. Predeclare the primary endpoint and analysis

Primary per-lifetime endpoint: restricted mean energy reserve over the fixed horizon.

Let `H = 512`, let `E_t` be the reserve after completed transition `t`, and let `E_max = 1`:

```text
R = sum(E_t for t = 1..H) / (H * E_max)
```

For an exhausted organism, use zero for the unobserved remainder of the horizon in this endpoint's accounting. Do not execute post-terminal transitions or fabricate trace rows. Exclude initial reserve `E_0` from the sum. Always divide by the fixed `H`, not by the number of survived transitions. `R` lies in `[0, 1]` and describes reserve maintenance under the declared horizon; it is not general biological fitness.

The primary contrast is, for each case:

```text
delta_R = R_local_memory - R_scene_memory
```

Report its mean over all 64 cases and a descriptive 95% percentile bootstrap interval from 10,000 resamples. Resample whole three-arm case blocks within the two reflection strata, retaining their planned equal weights. Use the frozen analysis seed and declare the quantile method. Never treat transitions, meals, or arms as independent replicates.

Prespecified secondary contrasts are `scene_memory - memory_disabled` and `local_memory - memory_disabled` on the same endpoint. Use the same case-block resampling to preserve pairing. Label secondary intervals as descriptive, without an adjusted familywise claim or a significance-based search for a winner.

Declare in the protocol that this primary endpoint was selected after EXP-001 revealed a strong restricted-survival ceiling. It is a prospective endpoint for new cases, not a replacement or reinterpretation of EXP-001's primary endpoint. It does not change the learner's reward, which remains the existing experienced energy delta.

Prespecified secondary bodily outcomes:

- Restricted lifetime `T = min(first terminal transition index, H)`, with terminal status and horizon-survival flags separate. Terminal-at-H and alive-at-H are different states even when T is equal.
- Horizon survival count/proportion and paired lifetime differences.
- First feeding occurrence/time, retaining explicit never-fed cases.
- Feeding transitions and food instances consumed, separate for simultaneous contacts.
- Offered and absorbed food energy, metabolic accounting, and final reserve.

Use all planned cases in the primary contrast, regardless of learning, retrieval, feeding, or survival. Report incomplete attempts explicitly; do not shrink denominators, substitute successful cases, or pool results from incompatible runs. More captures or offered energy alone is not necessarily better reserve maintenance because saturation matters.

## 5. Instrument natural memory use without changing decisions

Use a passive observer adapter or existing immutable outputs. Delegate every real controller decision/completion exactly once. Do not call `score` again to inspect a result, refresh a memory, consume extra controller RNG, change ages, or feed observer history into the organism.

Inspect entries and their age at the decision that used them, before the transition's outcome update. Where necessary, recompute only pure local candidate geometry/action preparation from the exact observation delivered to the controller. Do not use a stale observation from before due-food activation.

For each lifetime, record at least:

- Update count, positive/zero/negative experienced outcome counts, and whether positive retained values ever existed.
- Approach decisions, multi-candidate opportunities, and opportunities with distinct actual actions and distinct keys.
- Actual lookup count and retained hits, separating positive, zero, and negative values. Distinguish candidate enumeration from learner queries in the disabled arm.
- Decisions with differing scores, actual issued-action changes from the contemporaneous ROM proposal, and selection labels kept as a separate diagnostic.
- The retrieved status/value of the selected key and the ROM candidate's key when relevant.
- Action changes selecting retained positive evidence; changes selecting retained negative evidence; and changes selecting unavailable/neutral-zero alternatives over negatively valued ROM candidates.
- Peak entries and trace occurrences; representation/key dimensions; existing query and update accounting.

Do not identify a retained zero-valued entry as an unknown association. An unavailable entry can be absent or expired; do not infer its history without an explicit observer record. Mark disabled candidate rows as not queried, not as lookup misses. Different candidates may share keys, and different keys may encode the same actual action.

Save compact per-transition observer records sufficient to recompute these summaries, including energy, terminal flag, ROM/issued actions, candidate keys/scores/retrieval status, selected key, and compact update information as needed. Keep observer data outside the organism's memory budget. Full rendered frames and full ray arrays at every step are unnecessary when deterministic reconstruction is available.

Report rates with explicit denominators and per-lifetime distributions. For example, positive hits divided by real lookup queries and action changes divided by approach decisions. Mark a zero denominator as undefined and report it; do not silently convert it into zero or drop those organisms from bodily-outcome analysis. Show counts alongside rates because trajectories change exposure opportunities.

These diagnostics describe how the mechanism operates. A ROM proposal on an enabled organism's current observation is a local action reference, not an independent control lifetime or a counterfactual survival result. Correlation between retrieval and improved outcomes does not by itself establish mediation by a particular remembered event.

## 6. Engineering checks and the pre-run freeze

Reuse the current 39-test baseline and add focused runner/analysis tests for concrete new risks:

- Three-arm matching, independent ownership, reset, and actual smoke/evaluation seed separation.
- The fixed-horizon energy endpoint on hand-checkable records, including early exhaustion, horizon survival, and terminal-at-horizon. A life ending after energies `[0.5, 0.0]` under `H=4` must have `R=0.125`.
- Complete case/arm coverage, stable pairing, and preservation of whole case blocks in analysis.
- Positive/zero/negative/unavailable lookup classification, including a retained zero, and actual action comparison rather than key/label proxies.
- Instrumented versus uninstrumented behavior on the allowed smoke fixture, including actions, final body/food/memory/ROM state, counters, and RNG state.
- Reading manifests and running tests cannot rewrite frozen EXP-001 artifacts.

Use synthetic records for arithmetic/aggregation tests, clearly separated from scientific evidence. Do not assert a desired experimental advantage in a test.

Before any full evaluation lifetime:

1. Finalize the protocol, complete configuration, concrete case manifests, runner, observer fields, endpoint definitions, analysis, and tests.
2. Run the relevant v0.3 suite and the bounded smoke checks. Use smoke only to detect engineering errors, not select parameters or outcomes.
3. Commit and normally push the executable experiment definition and manifests.
4. Capture that full pre-run commit SHA and hashes of the protocol, configurations, manifests, and relevant executable source. The SHA is recorded after the commit; do not create a self-referential commit hash inside its own contents.
5. Verify the executable/configuration inputs match the frozen versions and then execute evaluation.

Routine tests and this setup are authorized. Do not add an extra confirmation step after the definition is ready. Stop only for a real access/environment failure, substantive source conflict, or an error whose resolution would change the declared organism/world or scientific scope.

## 7. Execute once, preserve evidence, and report

Run the 192 declared lifetimes locally, showing concise progress by completed three-arm case. Do not download model weights or launch cloud jobs. Save outputs separately from EXP-001.

Preserve attempt identity, the frozen source SHA, runtime/dependency information, hashes, concrete manifests, per-life records, compressed observer traces, paired analysis, and any failures. No retuning, extra cases, horizon extension, or selective reruns to improve the result are allowed.

If a genuine runner/analysis defect is found, preserve and mark the affected attempt, document the fix, and freeze corrected inputs before a consistent restart of the same declared cohort when needed. Never mix incompatible partial attempts or silently overwrite them. An infrastructure resume may continue only exact frozen inputs with independent per-life seeds and retained attempt history.

Produce an English `REPORT.md`, machine-readable analysis, and reproducible figures showing:

- All 64 primary paired energy-maintenance differences, with the aggregate estimate and interval.
- Mean energy trajectories for all three arms over the common horizon, using the declared zero-after-exhaustion convention for aggregate curves.
- Per-lifetime memory-use summaries separating positive retrieval from actual action influence.

Include a three-arm bodily-outcome table, both secondary contrasts with the neutral reference, survival/censoring counts, memory accounting, reflection-stratified descriptive summaries, and deviations. Explain ceiling effects if they remain. Report storage dimensions separately from measured runtime and simulated energy; no memory-energy cost has been charged.

Compare only the evaluated configurations in this world and start distribution. More retrieval may coexist with harmful aliasing or no bodily improvement. A favorable primary contrast between memories does not establish that either beats the neutral control. An inconclusive interval is not equivalence. Do not claim learned food identity, preference among food qualities, navigation, adaptation to environmental reversal, biological equivalence, or a universally optimal memory.

Keep EXP-001 and its erratum intact. Treat its records as development/history, not additional EXP-002 evaluation cases. Update current README statuses and links to the new report without changing the provisional hypotheses.

## 8. Final verification and stopping point

Validate result completeness against the frozen manifests and recompute summaries from saved records. Reproduce predeclared evaluation case `000` once for all three arms and compare canonical deterministic scientific records, excluding only explicitly identified nondeterministic execution metadata. These replays are checks, not new independent organisms.

Confirm frozen source/configuration and historical artifact hashes remain unchanged. Review the diff, validate changed local Markdown links, and run `git diff --check`. Track this task document, make small result/documentation commits, and push `main` normally.

Deliver the experiment/report paths, exact commands, frozen pre-run SHA, final full result SHA, completion counts, primary and secondary contrasts, uncertainty, memory-use findings, verification/replay results, limitations, and push status. State any actual blocker accurately rather than fabricating results.

Stop after this one prospective comparison and its report. Circadian regulation, revised urgency, calorie/availability interventions, S1–S3, other memory families, and public web/API/MCP infrastructure remain future work.
