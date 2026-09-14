# Authorization — v0.2 online random-walk bridge experiment, **design task** (tracked provenance record)

**Recorded:** 2026-08-01. This document is the verbatim authorization under which
`docs/V0_2_ONLINE_RANDOM_WALK_PROTOCOL_DRAFT.md` and
[`V0_2_ONLINE_RANDOM_WALK_IMPLEMENTATION_PLAN.md`](V0_2_ONLINE_RANDOM_WALK_IMPLEMENTATION_PLAN.md)
were written, and the 2026-08-01 note was appended to
[`V0_2_SCOPE.md`](V0_2_SCOPE.md).

**Path note (added at freeze).** The draft was later promoted by `git mv` to the registered
protocol [`V0_2_ONLINE_RANDOM_WALK_PROTOCOL.md`](V0_2_ONLINE_RANDOM_WALK_PROTOCOL.md) under
[`CLAUDE_CODE_V0_2_ONLINE_RANDOM_WALK_FREEZE_PROMPT.md`](CLAUDE_CODE_V0_2_ONLINE_RANDOM_WALK_FREEZE_PROMPT.md).
The draft path below is retained verbatim as it was written; it no longer exists on disk.

It is a **provenance record**, not a design document. It authorizes **documentation only**:
experimental design, repository inspection, and writing. It authorized **no** change to
executable code, training behaviour, configurations, manifests, datasets, checkpoints, or
completed result artifacts, and **no** execution of a smoke test, a local experiment, or any
Google Colab notebook.

It does not modify — and must not be read as modifying — the earlier frozen execution prompts
([Stage B](CLAUDE_CODE_STAGE_B_EXECUTION_PROMPT.md),
[Stage B v2](CLAUDE_CODE_STAGE_B_FIRST_LOOK_V2_EXECUTION_PROMPT.md),
[adaptation-efficiency docs](CLAUDE_CODE_V0_2_ADAPTATION_EFFICIENCY_DOCS.md)), each of which
was recorded for its own task.

Placed in `docs/` to follow the repository's established convention for `CLAUDE_CODE_*`
provenance prompts.

---

Prepare the next Seed Model experimental phase: a prospective, repository-grounded protocol for an online-generated random-walk comparison between the v0.1-derived system and the current v0.2 primary binocular system.

Execute this documentation-only task in the current local repository.

Do not open, generate, modify, or execute any Google Colab notebook. Google Colab will be used only in a later, separately authorized task for the formal experimental runs.

This task authorizes experimental design, repository inspection, and documentation only. Do not modify executable code, training behavior, configurations, manifests, datasets, checkpoints, or completed result artifacts. Do not run a smoke test, local experiment, or Colab experiment yet.

The outputs must be a draft protocol and an implementation plan ready for human review. Do not describe the protocol as frozen, implemented, or execution-authorized.

## 1. Scientific objective

Design the first experiment after `stage_b_first_look_v2`.

The experiment will evaluate a v0.1-derived arm and the current v0.2 primary binocular arm under an online-generated random-walk movement regime, with matched exposure accounting wherever technically and scientifically meaningful.

The central question is:

> Under a common prospective online random-walk regime, how do the v0.1-derived and current v0.2 systems differ in adaptation dynamics, absolute predictive difficulty, action-information use, generalization, and the spatial organization of prediction error?

This is the bridge experiment between the completed replay-based work and later movement regimes.

The sequence has already been decided:

1. Begin with online random walk for continuity with v0.1.
2. Compare the v0.1-derived and v0.2 systems prospectively under that regime.
3. Add other movement policies only in later, separately authorized protocols.

Do not replace random walk with curiosity, novelty seeking, obstacle avoidance, motivated behavior, reward, need, mortality, planning, or a learned action policy.

Keep the world static. Do not introduce independently moving objects, other agents, or environmental dynamics.

This is not a historical reproduction of the completed v0.1 run. It is a new prospective bridge experiment that preserves the authoritative architecture, morphology, perception, collision, prediction, and loss semantics of each version wherever possible while changing the supply of training experience to an explicitly defined online regime.

Any unavoidable deviation from an authentic version must be identified and justified. Do not silently describe a modified arm as an exact reproduction.

## 2. Meaning of “online-generated movement”

Define “online” precisely and operationally.

The random-walk policy must generate attempted actions during trajectory production rather than consume a fixed, previously generated replay corpus.

The protocol must distinguish:

* pre-generated movement-conditioned transitions;
* fixed replay corpora;
* online random-walk trajectory generation;
* fresh transition generation;
* training directly from fresh transitions;
* training through a replay buffer, if any;
* closed temporal trajectory generation;
* learned closed-loop action selection;
* independent world or object motion.

Do not claim that the agent learns how to move.

In this phase:

* actions are generated by a frozen and auditable random-walk policy;
* the policy is not optimized;
* the predictor learns from the transitions produced by that policy;
* the predictor’s outputs do not select or modify the actions;
* the environment remains static;
* only the agent’s attempted and realized motion changes its observations.

Reuse the authoritative v0.1 random-walk distribution, including momentum correlation, action probabilities, and any relevant internal policy state, wherever committed artifacts permit exact reconstruction.

If the distribution cannot be reconstructed exactly:

1. identify the missing information;
2. describe what can be recovered;
3. propose the narrowest prospective definition;
4. label the resulting policy as a prospective reconstruction rather than exact historical parity.

Do not silently invent parity.

Audit whether the random-walk command generator depends only on its seed, previous attempted command, or other exogenous policy state, or whether it reacts to realized pose, collision, or environment state.

The primary matched-command design requires an exogenous command stream that can remain identical across bodies. If the authoritative policy reacts to collision or realized pose, surface this explicitly because the point and disc bodies will then cause the command streams themselves to diverge.

## 3. Repository authority and safety

Before drafting:

1. Read every applicable `AGENTS.md`, contribution instruction, and repository-local operating rule.
2. Inspect the current branch, `git status`, remotes, and recent commits.
3. Fetch `origin`.
4. Confirm that local `main` can be synchronized safely with `origin/main`.
5. Preserve all unrelated user changes.
6. Do not reset, discard, overwrite, stash, or absorb unrelated work.
7. Do not force-push.
8. Stop and report any unsafe divergence or overlapping uncommitted change.

Read completely before editing:

* `docs/results/v0_02/V0_2_SCOPE.md`
* `docs/results/v0_02/V0_2_ADAPTATION_EFFICIENCY_NOTE.md`
* `docs/results/v0_02/V0_2_STAGE_B_CONTRACT.md`
* the registered Stage B v1 and v2 protocols;
* the Stage B v1 and v2 reports, summaries, learning curves, manifests, and active result indexes;
* the v0.1 closing report;
* committed v0.1 configuration and exposure artifacts;
* current v0.1 and v0.2 random-walk, trajectory, collision, pose, perception, predictor, training, evaluation, manifest, logging, and visualization code;
* current active v0.2 status and roadmap documents;
* existing Claude Code execution prompts, to follow repository provenance conventions.

Read the historical root `README.md` and `PREREGISTRATION.md` only for provenance.

These are frozen historical documents, contain formulations superseded by later work, and are not current scientific authority. Leave them byte-for-byte unchanged.

Do not reintroduce the obsolete Lexical Consensus tier-transfer hypothesis as the live v0.1 claim.

The live v0.1 geometric-continuity finding concerns approximately:

`interior < near-surface < border/occlusion`

Do not inspect sealed confirmatory held-out payloads.

## 3.1 Known v0.1 artifact gap — document it, but do not re-litigate it

A prior repository-grounded documentation task already established the following. Treat these findings as settled unless direct committed evidence contradicts them. Do not spend substantial effort rediscovering the same absence.

Recovered from committed artifacts:

* v0.1 used 40 layouts: 28 training, 6 validation, and 6 test layouts.
* v0.1 contained 280,000 distinct training transitions:
  `N_PER_LAYOUT = 10,000 × 28`.
* v0.1 used batch size 256.
* v0.1 had a 100,000-optimizer-step maximum budget.
* v0.1 validated every 1,000 optimizer steps.
* v0.1 used 5 model seeds.
* v0.1 trained from pre-generated random-walk rollouts.
* Stage B v2 used 2,400 distinct training transitions per arm and 800 validation transitions.
* Stage B v2 used batch size 256.
* Stage B v2 had a 20,000-step maximum budget.
* All six Stage B v2 runs selected their best observed validation checkpoint between steps 500 and 700.
* Stage B v2 used a 39-point validation grid and 3 model seeds per arm.

Not recoverable from committed v0.1 artifacts:

* the selected optimizer step for each v0.1 seed;
* the actual number of examples presented before selection;
* the effective number of passes through the fixed corpus;
* the complete committed per-seed validation-selection record.

Reason:

* `experiment/logs/` was git-ignored;
* no authoritative v0.1 `validation_results.json`, experiment manifest, or per-seed checkpoint-selection record was committed;
* the Colab notebook retains some per-seed validation PSS values in stored outputs but does not preserve the missing selected-step record.

Do not estimate, interpolate, reverse-engineer, or infer these missing values.

State the consequence precisely:

> The missing v0.1 selection artifacts prevent a retrospective calculation of the adaptation timing of the historical v0.1 run.

They do not automatically block the new prospective bridge experiment.

The new experiment can measure adaptation dynamics prospectively because both arms will be trained again under the newly frozen protocol, with their full validation curves, exposure counts, selected checkpoints, and stopping reasons recorded from the beginning.

However, a strong cross-version claim such as “v0.2 adapts faster than v0.1” is permitted only if the new protocol defines a scientifically defensible common competence coordinate or threshold before execution.

If losses, targets, baselines, or normalized metrics prevent a clean common competence definition, the protocol must limit itself to:

* within-version learning dynamics;
* within-version time to its own registered adequacy criterion;
* fixed-exposure package-level comparisons;
* descriptive cross-version curve comparison;
* no claim that one system learned faster in a shared scientific sense.

Recovery of the archived historical v0.1 Drive directory may be listed as a separate provenance-repair opportunity, but it is not a prerequisite for drafting or freezing this prospective protocol.

Do not propose rerunning the old 100,000-step v0.1 experiment merely to unblock the new experiment. The v0.1-derived arm in the new bridge experiment is itself a prospective run under the new online protocol and the common 1,000-step ceiling.

## 4. Status of the preliminary evidence

Record the completed Stage B observation accurately:

* All six Stage B v2 runs selected their best observed validation checkpoint between steps 500 and 700.
* This motivated reducing the maximum default budget for the next movement phase from 20,000 to 1,000 optimizer steps.
* The reduction from 20,000 to 1,000 is a 95% reduction in the prospective maximum budget.
* It is not evidence that the agent “learned 95% faster.”
* It does not establish binocular superiority.
* It does not establish that binocular separation, disparity, parallax, or perceptual diversity caused the early window.
* The duplicated-channel control also reached an early validation minimum.
* The observation came from fixed replay-based Stage B data and may not transfer unchanged to online-generated experience.
* Any v0.1/v0.2 comparison remains a package-level comparison unless the design genuinely isolates a component.
* The finding motivates a prospective adaptation-efficiency hypothesis; it does not confirm it.

The wider working hypothesis may be stated as:

> Perceptual systems that organize action-relevant structure more effectively may reduce the experience required for adaptation.

A prospective version of this hypothesis may be tested only if competence, exposure, censoring, and comparison rules are defined before new results are inspected.

## 5. Comparison arms and the meaning of “matched”

The primary arms are:

### Arm A — v0.1-derived online arm

Preserve the authoritative v0.1:

* point-agent morphology;
* perception;
* encoder and latent target;
* action representation;
* collision and movement semantics;
* predictor architecture;
* objective and loss;
* baselines and action-information logic;

while introducing only the explicitly preregistered online experience-supply mechanism, exposure logging, validation schedule, artifact retention, and deterministic visualization required by this new protocol.

Audit and document every change needed to make v0.1 consume online-generated transitions.

Do not call the result an exact rerun of historical v0.1.

### Arm B — current v0.2 primary binocular arm

Use the current authoritative v0.2 primary binocular package, preserving its:

* disc morphology;
* eye geometry;
* perception pipeline;
* encoder and latent targets;
* action representation;
* swept-disc collision and sliding behavior;
* predictor architecture;
* objective and loss;
* baselines and action-information logic;

while introducing the same class of explicitly defined online experience supply, exposure logging, validation schedule, artifact retention, and deterministic visualization.

Do not construct a new monocularized v0.2 arm.

The reserved monocular morphology control remains future work and must not replace or delay this project-level bridge comparison.

Do not automatically add the Stage B duplicated-channel arm. Include it only if an active binding contract requires it or if the repository audit demonstrates that it is necessary for interpreting this experiment. Otherwise keep this first bridge comparison focused on the v0.1-derived and v0.2 primary binocular packages.

### 5.1 Authorized matching decision

The primary matching decision has already been made:

> Match exogenous attempted motor commands, not realized trajectories.

“Matched” means:

* matched layouts and layout roles wherever the same layouts are valid for both packages;
* matched policy seeds;
* matched trajectory-stream identities;
* matched exogenous attempted-action sequences;
* matched optimizer-step and exposure ceilings;
* jointly valid starting center positions and headings;
* paired model seeds where meaningful;
* common registered validation coordinates;
* identical accounting definitions.

It does not mean:

* identical realized trajectories;
* identical observations;
* identical collision exposure;
* identical sliding exposure;
* identical traveled distance;
* identical perceptual dimensionality;
* identical losses or target spaces;
* identical internal prediction difficulty.

Name the concrete cause of trajectory divergence:

* v0.1 uses a point agent;
* v0.2 uses a disc with radius `r = 0.5D`;
* v0.2 uses swept-disc collision handling and tangential sliding.

Under an identical attempted action from an identical valid center pose, the v0.2 disc can collide and slide where the v0.1 point passes freely.

Therefore, after the first differential collision or movement constraint, the two bodies generally realize different trajectories. This is expected and can be typical rather than exceptional.

Do not “fix” this divergence by giving v0.1 the v0.2 disc body, collision geometry, or sensor placement. That would create a new morphology control, not preserve the v0.1-derived package.

Use starting poses sampled from the intersection of poses valid for both bodies. Record the resulting restriction of the initial-state distribution.

The attempted command sequence should remain paired even after realized trajectories diverge, provided the audited policy can remain exogenous to collision and realized pose.

If the authoritative random-walk policy reacts to collision or realized pose, the protocol must identify the conflict and place the narrowest resolution under `Human decisions required before freeze`. Do not falsely claim paired attempted commands if the command generator itself becomes state-dependent.

For every transition, log separately:

* attempted translation;
* attempted rotation;
* realized translation;
* realized rotation;
* collision;
* sliding;
* pose;
* heading;
* cumulative traveled distance.

Use the complete divergent trajectories for the primary package-level comparison.

Do not restrict the primary analysis to transitions where neither arm reports a collision. Such conditioning would select on a consequence of morphology and would not restore trajectory equivalence after earlier divergence.

A secondary diagnostic may examine the geometrically paired prefix before the first realized-pose divergence or differential collision. Label it secondary and diagnostic, not the primary result.

The protocol must state which quantities remain meaningfully comparable after trajectory divergence and which must be interpreted only within each package.

## 6. Exposure design

The maximum default training budget is:

`1,000 optimizer steps per run`

State unambiguously:

* It is a ceiling, not a target.
* It is not a success criterion.
* It is a prospective resource boundary motivated by Stage B v2.
* A preregistered cadence-independent stopping rule may stop earlier.
* Early validation must be dense enough to observe a possible window near 500–700 steps.
* If validation is still improving at step 1,000, the run is right-censored at the registered boundary.
* Do not increase the budget after inspecting that result.
* Any extension requires a separately versioned protocol frozen before rerunning.
* Right-censoring is an interpretable outcome, not an implementation failure.

Audit this candidate design:

> With batch size 256 and 1,000 optimizer updates, a no-replay design that presents one newly generated transition per batch element per update would present 256,000 fresh transitions per run. This is close to the 280,000 distinct training transitions recorded for historical v0.1.

Verify every value from committed artifacts before using it.

Quantify the exact difference between 256,000 and 280,000 rather than describing them as identical.

Determine whether a vectorized bank of online random-walk trajectory streams can generate one fresh transition per batch element per optimizer update while preserving temporal continuity within each stream.

The preferred candidate is:

* 256 persistent trajectory streams;
* one fresh sequential transition from each stream per optimizer update;
* batch size 256;
* no transition replay;
* 1,000 updates;
* 256,000 generated training transitions;
* per-stream policy state and environment state retained across updates;
* paired policy seeds and stream identities across arms.

This is a candidate, not an already authorized implementation.

Audit:

* whether one stream per batch element is technically feasible;
* whether it changes the intended temporal semantics;
* whether the encoder can process the required observations within memory;
* whether current/next latent caching is possible and valid;
* whether v0.1 and v0.2 can use the same stream accounting;
* whether trajectory termination or reset changes distinct-transition accounting;
* whether layouts can be assigned without introducing uncontrolled imbalance;
* whether parallel streams remain deterministic;
* whether the number of active streams should equal the batch size.

If feasible, treat the fresh-transition design as preferred because it redirects compute from repeated passes over a small fixed corpus toward varied experience.

If it is not feasible, do not silently substitute another design. Document:

* the blocker;
* the narrowest alternative;
* replay or buffering behavior;
* fresh transitions generated;
* examples presented;
* replay ratio;
* expected transition reuse;
* temporal consequences;
* cross-version interpretation consequences;
* any new human decision required.

For every arm, require reporting of:

* optimizer steps;
* batch size;
* examples presented;
* generated transitions;
* distinct transition identities;
* number of active trajectory streams;
* trajectory length and reset policy;
* replay-buffer size and sampling policy, if any;
* expected and observed reuse;
* layouts and layout roles;
* policy, model, layout, and stream seeds;
* validation cadence;
* checkpoint-selection rule;
* stopping reason;
* movement-generation method;
* attempted distance;
* realized distance;
* collision and sliding counts;
* wall-clock time.

Define validation experience separately from training experience.

The protocol must determine whether validation will use:

* fixed, preregistered random-walk streams reused at each checkpoint;
* fresh but deterministically generated validation streams;
* or another repository-supported design.

Checkpoint selection must not be confounded by an uncontrolled change in validation samples between steps. Validation layouts and policy seeds must remain isolated from training.

Do not inspect sealed confirmatory test payloads during design or implementation.

Estimate:

* local smoke-test requirements;
* formal Colab GPU time;
* GPU memory;
* CPU requirements for world simulation;
* storage;
* artifact size;
* latent-encoding cost;
* figure-generation cost.

Do not execute Colab during this task.

## 7. Metrics and decision rules

Keep separate the two axes revealed by v0.1:

1. Absolute predictive difficulty.
2. Utility of action information.

At minimum, design reporting for:

* absolute validation prediction error;
* copy-last baseline error;
* action-shuffle or no-action degradation;
* the current authoritative normalized action-information metric;
* fixed-exposure results at preregistered checkpoints;
* selected validation checkpoint;
* paired seed differences where valid;
* generalization across layouts;
* exposure required to reach a preregistered competence or adequacy criterion;
* right-censoring at 1,000 steps;
* realized movement and collision exposure.

Audit the authoritative definitions of PSS and ADI before using them.

Do not compare cross-version PSS, ADI, cosine loss, or MSE values as if they were equivalent when their:

* losses;
* prediction targets;
* target dimensionality;
* denominators;
* baselines;
* or evaluation distributions

differ.

If a clean common cross-version metric is possible, define it explicitly and justify why its unit and denominator are comparable.

Potential common coordinates may be evaluated, but not assumed, including:

* improvement relative to each package’s copy-last baseline;
* fraction of a preregistered within-package asymptotic improvement;
* a common normalized action-utility measure;
* exposure to a common adequacy threshold;
* fixed-exposure comparison at registered steps.

Do not adopt any of these merely because it produces a convenient ranking.

If a scientifically defensible common competence coordinate is not available, separate:

* within-version action utility;
* within-version learning dynamics;
* package-level fixed-exposure results;
* package-level selected checkpoints;
* descriptive cross-version comparison.

In that case, prohibit claims that one version “learned faster” than the other.

Propose a cadence-independent time-to-competence or adequacy rule.

Do not define a plateau solely as a number of validation evaluations because changing validation cadence would change the rule. Express it in optimizer steps, examples presented, generated transitions, or another cadence-independent exposure coordinate.

Any unresolved threshold that cannot be recovered or derived from active authority must appear under:

`Human decisions required before freeze`

Do not choose an arbitrary threshold and present it as previously authorized.

The protocol must include a decision table covering at least:

* both arms reach competence before 1,000;
* only the v0.2 arm reaches competence;
* only the v0.1-derived arm reaches competence;
* neither arm reaches competence;
* one or both arms remain right-censored;
* action information is useful in both;
* action information is useful in only one;
* neither arm uses action information;
* one package has lower absolute error but no defensible timing advantage;
* results reverse across layouts or seeds;
* the common metric proves invalid after implementation audit but before execution;
* a software defect invalidates a run.

## 8. Mandatory visual observability

Visual analysis is a required part of every new Seed Model experiment.

The protocol must require at least these automatically generated figures.

### A. Learning dynamics

A comparable training and validation figure showing:

* every seed;
* aggregate tendency and variability;
* fixed registered validation steps;
* selected checkpoints;
* the 500–700 reference window;
* the 1,000-step ceiling;
* right-censored runs;
* identical axes and scales across comparison panels wherever the underlying units are meaningfully comparable.

If the primary losses are not commensurable, do not place them on a shared axis that implies equivalence. Use aligned panels with explicit units and add a common normalized panel only if justified.

### B. Spatial trajectory and error

A map for each arm and selected diagnostic seed showing:

* world geometry;
* agent center trajectory;
* start and end;
* heading or direction where readable;
* prediction error encoded by color;
* collisions;
* sliding events;
* relevant geometric regimes;
* occlusion transitions where available;
* identical spatial scales;
* identical color scales only when the error quantity is commensurable.

Paired panels must make clear that matched commands do not imply matched realized paths.

### C. Compact temporal diagnostic

Specify a compact diagnostic relating:

* attempted actions;
* realized translation and rotation;
* collisions;
* sliding;
* perceptual change;
* prediction error.

An animation may be proposed as an additional exploratory artifact, but it does not replace the required static figures.

All figures must:

* be generated deterministically from raw logged results;
* require no manual editing;
* use only post-hoc god’s-eye information;
* never expose global position, layout identity, regime labels, future observations, collision maps, or error maps to the model;
* be saved with the run artifacts;
* be referenced by the report;
* preserve the boundary between preregistered and exploratory interpretation.

Record this rule explicitly:

> Visualizations may reveal implementation failures and generate new hypotheses, but they may not retroactively change preregistered criteria or interpretation rules for the run that produced them.

If a visualization reveals a software defect:

1. preserve the original run as diagnostic evidence;
2. document the defect;
3. fix it under a new version;
4. rerun under an explicitly versioned authorization.

If it reveals a scientific pattern:

1. label the observation exploratory;
2. preserve the original registered interpretation;
3. carry the hypothesis prospectively into a later protocol.

## 9. Logging and reproducibility requirements

Specify the minimum model-facing and diagnostic logging needed to regenerate figures, audit exposure, and reconstruct model selection.

Include, where applicable:

* run ID;
* arm;
* git commit;
* protocol path and hash;
* experiment manifest hash;
* encoder hash;
* model and configuration hashes;
* policy version or hash;
* policy seed;
* model seed;
* layout seed;
* trajectory-stream ID;
* transition identity;
* optimizer step;
* examples presented;
* generated-transition count;
* distinct-transition count;
* pose and heading;
* attempted action;
* realized translation and rotation;
* collision indicator;
* sliding indicator;
* cumulative realized distance;
* current and next percept references;
* per-transition prediction error;
* copy-baseline error;
* action-shuffle or no-action results;
* validation checkpoint step;
* selected checkpoint step;
* stopping reason;
* right-censoring indicator;
* wall-clock timing.

Preserve the researcher-agent boundary.

Diagnostic and god’s-eye fields must remain in sidecars unavailable to the predictor and action policy.

Document which fields are model-facing, which are training-control fields, and which are diagnostic sidecars.

## 9.1 Mandatory selection-artifact retention

Apply the lesson from the historical v0.1 artifact gap.

For every formal arm and every seed, the artifacts that establish model selection must be committed to the repository and never exist only inside git-ignored logs.

At minimum, commit:

* the complete validation curve at all registered validation steps;
* the selected checkpoint step;
* fixed-checkpoint metrics;
* the selection criterion;
* the per-seed stopping reason;
* the right-censoring status;
* examples presented at every registered checkpoint;
* generated and distinct transition counts;
* the experiment manifest;
* relevant configuration and protocol hashes;
* the selected checkpoint’s identity and integrity hash;
* deterministic seeds and pairing metadata.

Do not require every large binary checkpoint or every raw per-transition log to be stored directly in Git if that conflicts with established artifact-size policy. However, the small authoritative records needed to reconstruct and audit selection must be tracked in the repository.

If large artifacts are stored elsewhere under the repository’s established provenance system, their immutable identifiers, hashes, and retrieval metadata must be committed.

No formal run is complete until its selection record is durable, tracked, and internally linked from the report or result index.

This requirement applies equally to the v0.1-derived and v0.2 arms.

## 10. Required documentation outputs

Create, following established repository naming conventions:

1. A draft protocol, preferably:

   `docs/V0_2_ONLINE_RANDOM_WALK_PROTOCOL_DRAFT.md`

2. A repository-grounded implementation and smoke-test plan, preferably:

   `docs/results/v0_02/V0_2_ONLINE_RANDOM_WALK_IMPLEMENTATION_PLAN.md`

3. A tracked copy of this authorization prompt using the existing Claude Code prompt convention.

If canonical paths already exist, update them rather than creating duplicates.

The protocol draft must include:

* status and date;
* provenance;
* scientific question;
* observations motivating the phase;
* historical v0.1 artifact gap;
* distinction between historical reconstruction and prospective comparison;
* hypotheses and non-claims;
* exact comparison arms;
* online random-walk definition;
* authorized attempted-command matching rule;
* expected point-versus-disc trajectory divergence;
* exposure accounting;
* training and validation layout roles;
* seeds and pairing;
* validation design;
* metrics;
* competence and censoring rules;
* visualizations;
* logging;
* artifact retention;
* controls;
* decision table;
* known confounds;
* failure handling;
* human decisions required before freeze;
* explicit boundary against later movement policies and independent world motion.

The implementation plan must identify:

* existing modules to reuse;
* likely files requiring later modification;
* adapters required for the v0.1-derived online arm;
* adapters required for v0.2 online experience;
* new modules or entry points, if necessary;
* persistent trajectory-stream design;
* paired command-stream design;
* exposure-accounting implementation;
* selection-artifact paths;
* tests required before execution;
* deterministic figure-generation paths;
* a minimal non-scientific smoke test;
* the later Colab execution path;
* estimated resource requirements;
* implementation risks;
* unresolved technical and scientific questions.

Do not implement the plan in this task.

Append a concise dated note to the active v0.2 scope or status document linking to the draft and stating that design has begun.

Do not state that the protocol is frozen, implemented, tested, or execution-authorized.

## 11. Smoke-test boundary

Design, but do not execute, a small smoke test that will later verify:

* online trajectory generation;
* seed determinism;
* persistent stream continuity;
* paired exogenous attempted-action streams;
* jointly valid initial poses;
* expected point-versus-disc realized divergence;
* valid poses;
* collision handling;
* tangential sliding;
* fresh-transition accounting;
* distinct-transition identity;
* predictor forward pass;
* predictor backward pass;
* artifact schema;
* selection-record generation;
* deterministic figure regeneration;
* no god’s-eye leakage;
* v0.1-derived and v0.2 entry points.

The future smoke test is engineering validation only.

Its metrics must never be interpreted scientifically, included in formal aggregate results, or merged with formal experimental runs.

Do not execute the smoke test during this documentation task.

## 12. Targeted consistency audit

Search active documentation for statements concerning:

* Stage B still being pending;
* 20,000 steps as the next default budget;
* the next movement phase;
* replay versus online movement;
* v0.1/v0.2 comparison;
* historical v0.1 timing being recoverable;
* claims of proven binocular superiority;
* claims that v0.2 learned 95% faster;
* monocular control as the primary next step;
* visualizations as optional;
* identical v0.1/v0.2 realized trajectories;
* point-versus-disc morphology;
* independent world motion occurring in this bridge experiment;
* model-selection artifacts being stored only in ignored logs.

Classify every relevant match as:

1. Current and correct.
2. Historical or frozen and intentionally preserved.
3. Stale active documentation requiring correction.

Update only category 3.

Do not perform blind repository-wide replacements.

Do not modify the historical root `README.md` or `PREREGISTRATION.md`.

## 13. Validation, commit, and push

After editing:

* inspect the complete diff;
* run `git diff --check`;
* run available Markdown checks;
* run documentation and internal-link checks;
* run the smallest relevant repository-integrity checks;
* confirm that only authorized documentation changed;
* confirm that frozen code, configurations, datasets, protocols, manifests, checkpoints, and completed reports are unchanged;
* confirm that the historical root `README.md` and `PREREGISTRATION.md` are byte-for-byte unchanged;
* confirm that no sealed held-out artifact was opened;
* confirm that every new internal link resolves;
* confirm that no Google Colab notebook was opened, modified, generated, or executed;
* confirm that no smoke test or experiment was run.

Create one focused documentation commit, for example:

`docs: draft online random-walk comparison protocol`

Push directly to `origin/main` without force-pushing.

If repository state makes a safe direct push impossible, stop and report the blocker rather than resolving it destructively.

## 14. Final report and stopping condition

Finish with a concise report containing:

* files read as authority;
* files created;
* files modified;
* recovered historical v0.1 and Stage B v2 exposure values;
* explicit list of unrecoverable historical v0.1 values;
* confirmation that the historical gap does not block prospective measurement;
* exact proposed comparison arms;
* exact definition of matched random walk;
* treatment of point-versus-disc trajectory divergence;
* feasibility of the 256,000-fresh-transition candidate;
* proposed stream count and temporal semantics;
* validation design;
* common competence metric feasibility;
* unresolved human decisions;
* selection-artifact retention design;
* active-documentation audit results;
* validation results;
* confirmation that no executable code or experiment changed;
* confirmation that no Colab notebook was used;
* commit hash;
* push confirmation;
* final `git status`;
* synchronization status of local `main` and `origin/main`.

Do not implement the experiment, execute the smoke test, open sealed held-out data, freeze the draft, recover the archived Drive directory, rerun historical v0.1, or begin Colab execution.

Commit the design artifacts, push them, report, and stop.
