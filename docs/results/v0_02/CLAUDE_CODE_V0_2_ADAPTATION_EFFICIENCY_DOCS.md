# Authorization — v0.2 adaptation-efficiency documentation update (tracked provenance record)

**Recorded:** 2026-07-27. This document is the verbatim authorization under which
[`V0_2_ADAPTATION_EFFICIENCY_NOTE.md`](V0_2_ADAPTATION_EFFICIENCY_NOTE.md) was created and the
2026-07-27 project note was appended to [`V0_2_SCOPE.md`](V0_2_SCOPE.md).

It is a **provenance record**, not a design document, and it post-dates the
`stage_b_first_look_v2` results. It does not modify — and must not be read as modifying — the
earlier frozen execution prompts
([Stage B](CLAUDE_CODE_STAGE_B_EXECUTION_PROMPT.md),
[Stage B v2](CLAUDE_CODE_STAGE_B_FIRST_LOOK_V2_EXECUTION_PROMPT.md)), which were frozen before
their respective runs and contain no part of this interpretation.

Placed in `docs/` to follow the repository's established convention for
`CLAUDE_CODE_*` provenance prompts rather than introducing a second location.

---

Update the Seed Model repository documentation to record the completed `stage_b_first_look_v2` result, the preliminary cross-version observation, and the operational decision for the next agent-generated movement phase.

This is a documentation-only task. The scientific interpretation and experimental direction stated below have already been decided. Implement them faithfully without replacing them with a different experimental priority.

Do not modify executable code, datasets, manifests, checkpoints, frozen configurations, completed result artifacts, or historical frozen documents. Do not run a new experiment or inspect sealed held-out payloads.

## 1. Objective

Document the following project decision:

* In all six registered Stage B v2 runs, the best observed validation checkpoint occurred between steps 500 and 700.
* This is a surprisingly early useful learning window in optimizer-step coordinates.
* Future v0.2 runs in the next agent-generated movement phase will use 1,000 training steps as the maximum default budget, unless a separately versioned protocol registered before execution authorizes a different budget.
* The 1,000-step ceiling provides a prudent margin beyond the latest Stage B v2 minimum.
* It is not a performance target, success criterion, mandatory stopping point, or universal constant.
* The project is not optimizing metrics for their own sake. Metrics are diagnostic instruments used to determine whether the agent adapts, uses action information, generalizes, and preserves predictive coherence in increasingly variable or chaotic environments.
* Compute no longer spent repeating optimization over the same small corpus should be redirected toward more varied experience: live trajectories, actions, layouts, perturbations, and environmental variation.
* The early v0.2 learning window motivates an exploratory hypothesis about perceptual organization and adaptation efficiency.
* It does not establish that binocular separation, disparity, or greater perceptual diversity caused the acceleration.
* The next project step remains agent-generated/live movement and a comparison with v0.1 under an appropriately matched movement protocol.
* A monocular experiment remains a reserved future morphology control. It is not the primary route and must not replace, delay, or redefine the planned v0.1/v0.2 movement comparison.

## 2. Repository safety and authority

Before editing:

1. Read every applicable `AGENTS.md` and repository contribution instruction.
2. Inspect the current branch, `git status`, remotes, and recent commits.
3. Fetch `origin` and confirm that local `main` can be synchronized safely with `origin/main`.
4. Preserve all unrelated user changes.
5. Do not reset, discard, overwrite, or absorb unrelated modifications.
6. Do not force-push.
7. If overlapping uncommitted changes or an unsafe divergence prevent the authorized documentation update, stop and report the specific blocker.

Read completely before editing:

* `V0_2_STAGE_B_CONTRACT.md`
* `V0_2_SCOPE.md`
* The registered `stage_b_first_look_v2` protocol or amendment
* The final Stage B v2 report
* The Stage B v2 machine-readable result summary and learning curves
* The corresponding Stage B v1 protocol and results needed to establish parity
* The v0.1 closing report and any committed artifacts needed for the cross-version exposure comparison
* Active v0.2 status or roadmap documents
* Historical root `README.md` and `PREREGISTRATION.md` only to understand provenance and frozen status

Executable results and frozen experiment artifacts are authoritative for numerical claims.

`V0_2_STAGE_B_CONTRACT.md` is binding for documentation mutability. The root `README.md` and root `PREREGISTRATION.md` are historical frozen documents. Leave them byte-for-byte unchanged even if their framing is now obsolete.

Do not “correct,” append to, annotate, or add notices to those two root files in this task. Their historical contents must not be presented as current authority elsewhere.

## 3. Required files

Make the result available through the active v0.2 documentation.

### A. Update `V0_2_SCOPE.md`

Add a concise, dated, prospective, append-only project note in the appropriate active section.

The note must record:

* Completion of `stage_b_first_look_v2`.
* Localization of the useful validation window to steps 500–700.
* Adoption of 1,000 steps as the maximum default budget for the next registered agent-generated movement phase.
* The purpose of that ceiling: redirect compute from repeated exposure toward more diverse experience.
* The preliminary cross-version observation.
* The exploratory perceptual-organization hypothesis.
* The fact that the next step remains agent-generated movement plus comparison with v0.1.
* The monocular control is reserved for future morphology work and is not the current priority.
* A link to the detailed adaptation-efficiency note created below.

Preserve any append-only or frozen-history policy in `V0_2_SCOPE.md`. Do not rewrite earlier decisions as if the current observation had been preregistered.

### B. Create the detailed note

Create:

`docs/results/v0_02/V0_2_ADAPTATION_EFFICIENCY_NOTE.md`

If the repository has a clearly established canonical path for this kind of active v0.2 decision record, use that location instead and avoid duplicates.

The note must include:

1. Status and date.
2. Provenance.
3. Empirical Stage B v2 record.
4. Operational 1,000-step decision.
5. Cross-version interpretation.
6. Exploratory perceptual-organization hypothesis.
7. Alternative explanations and explicit non-claims.
8. Next agent-generated movement phase.
9. Planned v0.1/v0.2 comparison.
10. Exposure accounting.
11. Future reserved monocular control.
12. Plateau-rule lesson.
13. Concise decision record.

Use links to the actual registered protocols, reports, summaries, and relevant commits wherever the repository permits stable internal references.

### C. Authorization provenance

Save this instruction as a tracked provenance prompt following the repository’s existing convention.

If there is already a canonical prompt file for this documentation task, update or use it without creating a duplicate. Otherwise use a clear location such as:

`prompts/CLAUDE_CODE_V0_2_ADAPTATION_EFFICIENCY_DOCS.md`

Do not modify an older frozen execution prompt to make it appear that this interpretation existed before the Stage B v2 results.

## 4. Empirical record

Record the following facts accurately:

* Six of six Stage B v2 runs completed.
* All six selected validation checkpoints occurred before step 1,000.
* Primary binocular selected checkpoints:

  * seed 0: step 600
  * seed 1: step 700
  * seed 2: step 700
* Duplicated-channel control selected checkpoints:

  * seed 0: step 600
  * seed 1: step 600
  * seed 2: step 500
* The selected checkpoints span steps 500–700.
* No run selected step 100.
* The minimum was therefore bracketed on both sides within the registered grid, resolving the left-censoring of the earlier Stage B v1 observation.
* Shared-step parity between Stage B v1 and v2 was exact:

  * maximum absolute validation difference: `0.0`
  * step-1,000 weight hashes matched the corresponding committed v1 checkpoints
* The denser validation schedule changed checkpoint observation and localization, not the training trajectory.
* Validation worsened after the early minimum under continued exposure to the same finite corpus.

Use this exact factual interpretation of the paired checkpoint timing:

> The duplicated control reached its minimum earlier in 2 of 3 paired seeds and at the same step in 1 of 3; never later within the observed grid.

Do not write that the duplicated control learned earlier in 3/3 seeds.

Do not write that this pattern “runs opposite to the direction the hypothesis would predict.” The duplicated arm has a narrower effective panorama, redundant channels, different target dynamics, and a simpler predictive task. Its earlier or tied minimum is therefore ambiguous with respect to the broader perceptual-organization hypothesis.

Do not describe the post-minimum period as “pure overfitting.” Use a careful formulation such as:

> Validation degraded after the early observed minimum under continued exposure to the same finite corpus.

A U-shaped validation curve is compatible with overfitting, but it does not isolate data scarcity, capacity, regularization, or optimization as the sole cause.

Remove and do not reproduce any argumentative comparison based on `PSS 0.578 vs 0.61`. It is not needed for the adaptation-efficiency interpretation, and PSS values with different perceptual dynamics and denominators are not a clean measure of cross-version learning speed.

Raw Stage B v2 metrics may be linked through the completed report, but do not duplicate unnecessary metric comparisons in this focused note.

## 5. Binding cross-version interpretation

Insert the following section verbatim under the heading `## Cross-version interpretation` in `docs/results/v0_02/V0_2_ADAPTATION_EFFICIENCY_NOTE.md`.

Do not weaken it, strengthen it, replace it with a prohibition, or add a contradictory “binding constraint” elsewhere.

> Record the following as a preliminary cross-version observation, not as an established
> causal finding:
>
> > Under the executed Stage B v2 protocol, the current v0.2 system reached its best
> > validation checkpoints between steps 500 and 700. This is substantially earlier in
> > optimizer-step coordinates than the useful training regime previously observed in v0.1.
>
> Do not yet equate this observation with proven sample-efficient adaptation. Corpus size,
> batch size, repeated exposure, morphology, aperture, target complexity, and validation
> schedules differ between versions. Where committed artifacts permit, report training
> exposure in optimizer steps, examples presented, distinct transitions, and epochs.
>
> The observation motivates, but does not prove, the working hypothesis:
>
> > Perceptual systems that organize action-relevant structure more effectively may reduce
> > the experience required for adaptation.
>
> The duplicated-channel arm selected the same checkpoint as the primary arm for seed 0 and
> an earlier checkpoint for seeds 1 and 2. This cautions against attributing the early
> learning window specifically to binocular separation or greater perceptual diversity. It
> does not by itself refute the broader perceptual-organization hypothesis because the two
> arms differ in panorama, inter-channel diversity, target dynamics, and predictive
> difficulty.
>
> The next agent-generated movement phase should preserve the planned v0.1/v0.2 comparison
> under matched exposure accounting wherever technically meaningful. The reserved monocular
> arm remains a future morphology control and must not replace or delay that project-level
> comparison without separate authorization.

This is the complete replacement for any earlier section titled or described as:

`Cross-version claim — BINDING CONSTRAINT`

Do not retain the old constraint elsewhere under another name.

## 6. Scientific framing

The note should make the distinction between observation, operational decision, and hypothesis explicit.

### Observation

> Under the registered Stage B v2 regime, all six runs selected their best observed validation checkpoint between steps 500 and 700.

### Operational decision

> The next agent-generated movement protocol will use 1,000 training steps as its maximum default budget, preserving a margin beyond the latest Stage B v2 minimum while redirecting compute toward more diverse experience.

### Exploratory hypothesis

> Perceptual systems that organize action-relevant structure more effectively may reduce the experience required for adaptation.

The wider biological motivation may be stated carefully:

> In natural organisms, perceptual morphology helps structure which regularities are accessible, ambiguous, or salient to learning. Seed Model therefore treats perception not as a neutral input pipe, but as part of the machinery that can shape adaptation.

Do not claim:

* Proven binocular superiority.
* A causal effect of disparity or binocular separation.
* Proven sample efficiency relative to v0.1.
* Universal superiority of v0.2.
* That the duplicated arm refutes the broader perceptual-organization hypothesis.
* That Stage B isolated perception from all other cross-version changes.
* That data quantity is proven to be the only limitation.
* That validation layouts used for checkpoint selection are sealed confirmatory held-out layouts.
* That a final scientific gate has been passed.
* That lower error or higher PSS is the project’s primary objective.

The finding is meaningful because v0.2 found a useful predictive regime surprisingly early in optimizer-step coordinates. Its causal explanation remains open.

Documenting that observation is required. Methodological caution must qualify it, not erase it.

## 7. The 1,000-step policy

State unambiguously:

* `1,000 steps` is the maximum default budget for the next registered v0.2 agent-generated movement phase.
* It provides a margin beyond the Stage B v2 minima at steps 500–700.
* It is not a target the optimizer must reach.
* It is not a scientific success threshold.
* A valid preregistered stopping rule may stop earlier.
* It is not automatically transferable to later versions or different learning regimes.
* Early validation must remain dense enough to observe the learning window.
* If validation is still improving at step 1,000, report the result as right-censored at the registered boundary.
* Do not increase the budget after inspecting that result.
* Any extension requires a separately versioned protocol frozen before rerunning.
* Do not change executable defaults, manifests, or training code in this documentation task.

## 8. Next experimental direction

Preserve the project’s chosen next step.

The active route is:

1. Introduce agent-generated/live movement using the repository’s actual terminology.
2. Evaluate adaptation under that movement regime.
3. Compare v0.2 with v0.1 under a matched movement protocol wherever technically meaningful.
4. Report both optimizer-step timing and exposure accounting.

Do not inaccurately claim that the agent has never moved. Distinguish:

* replayed or pre-generated movement-conditioned transitions;
* agent-generated/live movement;
* closed-loop trajectory generation;
* independent object or world motion.

Use the phase name registered in the repository. If it does not yet have a stable formal name, use:

`next agent-generated movement phase`

Do not invent the full next protocol or execute it as part of this task.

The monocular arm must be documented only as:

> A reserved future morphology control that may help isolate perceptual factors after the planned project-level movement comparison.

Do not label it the “primary route,” “required next experiment,” or a prerequisite that blocks movement.

## 9. Exposure accounting

The cross-version comparison must report exposure as well as optimizer steps.

Where committed artifacts permit, create a compact comparison table covering:

* corpus size;
* number of distinct training transitions;
* batch size;
* optimizer steps;
* examples or transitions presented;
* approximate or exact epochs/repeated passes;
* validation cadence;
* checkpoint-selection rule;
* movement-generation method;
* seeds and layout roles.

Do not invent unavailable values.

If a value cannot be recovered from committed artifacts, write `not recoverable from committed artifacts` and identify what would be needed to recover it.

The purpose is to make the early v0.2 window interpretable, not to block or retract the observation.

For the future movement comparison, recommend alignment wherever technically meaningful in:

* experience budget;
* seeds;
* layouts and split roles;
* action schedule or trajectory-generation policy;
* validation grid;
* checkpoint-selection rule;
* exposure accounting;
* competence criterion.

This is a prospective measurement requirement, not authorization to run the comparison now.

## 10. Plateau-rule lesson

Document the following operational lesson:

* A plateau rule expressed as a number of evaluations is coupled to validation cadence.
* Changing validation frequency can therefore change when such a rule activates even if the underlying training trajectory is identical.
* Future stopping or adequacy rules should use training steps, optimizer updates, transitions/examples presented, or another cadence-independent exposure unit.
* Validation cadence should remain an observation schedule and must not silently redefine the stopping rule.
* Do not retroactively alter Stage B v1 or v2 calculations.

## 11. Targeted consistency audit

Search active v0.2 documentation for statements concerning:

* Stage B being pending;
* the v2 minimum still being left-censored;
* 20,000 steps as the future default;
* the next movement phase;
* the 1,000-step policy;
* claims of binocular superiority;
* claims that the regime is proven to be limited only by data;
* the monocular control as the next primary route;
* v0.1/v0.2 adaptation efficiency stated as either proven causality or forbidden from documentation.

Classify relevant matches as:

1. Current and correct.
2. Historical or frozen and intentionally preserved.
3. Stale active documentation requiring correction.

Update only category 3.

Do not perform blind repository-wide replacements.

Historical mentions of the earlier Lexical Consensus tier-transfer framing may remain inside frozen historical documents. They must not be reintroduced as the live v0.1 hypothesis in active documentation.

The live v0.1 hypothesis is geometric continuity, approximately:

`interior < near-surface < border/occlusion`

Tier transfer belongs to a later version.

## 12. Validation

After editing:

* Inspect the complete diff.
* Run `git diff --check`.
* Run the repository’s Markdown lint or documentation checks if present.
* Run internal-link checks if available.
* Run the smallest relevant existing integrity tests.
* Confirm that only authorized documentation files changed.
* Confirm that root `README.md` and root `PREREGISTRATION.md` are byte-for-byte unchanged.
* Confirm that all frozen Stage B v1/v2 protocols, manifests, results, datasets, checkpoints, and reports are unchanged.
* Confirm that no code, configuration, or dataset file changed.
* Confirm that all new internal links resolve.
* Confirm that active v0.2 documentation agrees on:

  * Stage B v2 completion;
  * the steps 500–700 observation;
  * the 1,000-step maximum default;
  * the next agent-generated movement phase;
  * the planned v0.1/v0.2 comparison;
  * the future-only status of the monocular control.

If unrelated inherited checks fail, report them accurately without expanding the task to repair them.

## 13. Commit and push

Create one focused documentation commit, for example:

`docs: record v0.2 early adaptation window and movement refocus`

Before committing, verify that the diff contains only the authorized documentation changes.

Push directly to `origin/main` without force-pushing.

Finish with a concise execution report containing:

* Files created.
* Files modified.
* Empirical wording recorded.
* Exposure values recovered and any unavailable fields.
* Confirmation that the verbatim `Cross-version interpretation` section was inserted.
* Confirmation that the old `Cross-version claim — BINDING CONSTRAINT` was not retained.
* Confirmation that root `README.md` and `PREREGISTRATION.md` were left unchanged.
* Other frozen/historical files intentionally preserved.
* Validation and test results.
* Commit hash.
* Push confirmation.
* Final `git status`.
* Confirmation that local `main` and `origin/main` are synchronized.

Do not execute the next experiment, modify training behavior, open sealed held-out data, replace the movement comparison with a monocular experiment, or finish by proposing a different experimental direction.

Implement the authorized documentation update, commit it, push it, report the completed result, and stop.
