# Authorization — freeze and implement the v0.2 online random-walk bridge (tracked provenance record)

**Recorded:** 2026-08-01. This document is the verbatim authorization under which:

1. [`V0_2_ONLINE_RANDOM_WALK_PROTOCOL.md`](V0_2_ONLINE_RANDOM_WALK_PROTOCOL.md) was amended and
   **frozen** (promoted by `git mv` from `V0_2_ONLINE_RANDOM_WALK_PROTOCOL_DRAFT.md`, commit
   `21492e0`);
2. the pre-implementation test baseline was restored;
3. the online experience, accounting, artifact, and visualization infrastructure was
   implemented;
4. a local **non-scientific engineering smoke test** was executed;
5. the work was committed and pushed to `origin/main`.

It is a **provenance record**, not a design document. It authorized **no** formal experimental
run, **no** Google Colab use, **no** inspection of sealed confirmatory held-out data, and **no**
scientific interpretation of smoke-test values.

It does not modify — and must not be read as modifying — the earlier frozen execution prompts
([Stage B](CLAUDE_CODE_STAGE_B_EXECUTION_PROMPT.md),
[Stage B v2](CLAUDE_CODE_STAGE_B_FIRST_LOOK_V2_EXECUTION_PROMPT.md),
[adaptation-efficiency docs](CLAUDE_CODE_V0_2_ADAPTATION_EFFICIENCY_DOCS.md),
[bridge design](CLAUDE_CODE_V0_2_ONLINE_RANDOM_WALK_DESIGN_PROMPT.md)), each of which was
recorded for its own task.

Placed in `docs/` to follow the repository's established convention for `CLAUDE_CODE_*`
provenance prompts.

---

# Seed Model v0.2 — Freeze and implement the online random-walk bridge

Work directly in the current Seed Model repository.

This is a single staged authorization to:

1. amend and freeze the v0.2 online random-walk bridge protocol using the human decisions below;
2. restore the pre-implementation test baseline;
3. implement the online experience, accounting, artifact, and visualization infrastructure;
4. execute only a local non-scientific smoke test;
5. commit and push the completed work to `origin/main`.

Do not execute the formal experiment, use Colab, inspect confirmatory held-out data, or interpret smoke-test values scientifically.

The expected repository history includes documentation commit `21492e0`. Verify that it is an ancestor of the current `main`. Do not reset the repository to that commit if newer legitimate commits exist.

## 1. Hard boundaries

The following are not authorized:

* no formal 1,000-step experimental runs;
* no ten-run comparison;
* no Google Colab execution, modification, generation, or inspection;
* no opening, rendering, evaluating, summarizing, or visualizing sealed confirmatory held-out payloads;
* no historical v0.1 rerun;
* no recovery of the archived Drive directory;
* no independent object or world motion;
* no learned, reactive, goal-directed, curiosity-driven, or active-sensing policy;
* no monocularized v0.2 arm;
* no duplicated-channel Stage B arm;
* no change to the scientific package of either comparison arm;
* no change to frozen encoders, morphology, perception, collision semantics, predictor architecture, objectives, losses, or baselines merely to make the arms more similar;
* no scientific interpretation of smoke-test metrics;
* no force-push;
* no destructive Git operations;
* no reset, checkout, deletion, stash, or overwrite of unrelated user work.

If a scientifically material contradiction is found between this authorization and committed executable authority, stop at the narrowest safe boundary and report it. Do not silently resolve it by changing the experiment.

## 2. Repository preflight

Before editing:

1. Record:

   * current branch;
   * `git status --short`;
   * current HEAD;
   * `origin/main`;
   * ahead/behind state.
2. Fetch the remote.
3. Work directly on `main`, following the repository’s established direct-to-main workflow.
4. Fast-forward safely if required and possible.
5. Confirm that commit `21492e0` is present in history.
6. Preserve unrelated changes.
7. If uncommitted changes overlap the authorized files, stop and report the overlap.
8. If local and remote history cannot be reconciled with a safe fast-forward, stop.
9. Hash the frozen historical `README.md` and `PREREGISTRATION.md` files at their actual current repository paths so their byte-for-byte preservation can be verified at the end.

Do not assume those two historical documents remain at the repository root. Locate their committed canonical paths without modifying them.

## 3. Read authoritative material completely

Before changing documentation or code, read:

* `docs/results/v0_02/V0_2_SCOPE.md`;
* `docs/results/v0_02/V0_2_ADAPTATION_EFFICIENCY_NOTE.md`;
* `docs/results/v0_02/V0_2_STAGE_B_CONTRACT.md`;
* `docs/V0_2_ONLINE_RANDOM_WALK_PROTOCOL_DRAFT.md`;
* `docs/results/v0_02/V0_2_ONLINE_RANDOM_WALK_IMPLEMENTATION_PLAN.md`;
* `docs/results/v0_02/CLAUDE_CODE_V0_2_ONLINE_RANDOM_WALK_DESIGN_PROMPT.md`;
* registered Stage B v1 and v2 protocols;
* Stage B v1 and v2 reports, summaries, learning curves, manifests, and active indexes;
* the v0.1 closing report;
* committed v0.1 configuration and exposure artifacts;
* active v0.2 status and roadmap documents;
* current v0.1 and v0.2 morphology, pose, geometry, collision, random-walk, trajectory, perception, encoder, predictor, loss, training, evaluation, manifest, logging, and visualization code;
* relevant test suites;
* existing Claude Code execution prompts and repository provenance conventions.

Read the historical `README.md` and `PREREGISTRATION.md` only for provenance. They are frozen historical documents and are not current scientific authority.

Do not reintroduce Lexical Consensus tier transfer as the live v0.1 hypothesis. The live v0.1 geometric-continuity result is approximately:

`interior < near-surface < border/occlusion`

## 4. Phase I — Amend and freeze the protocol

The twelve decisions previously listed as A–L are now resolved by the human researcher. They must no longer appear as unresolved decisions.

### 4.1 Mandatory corrections

Correct all of the following:

1. Validation every 25 steps from 25 through 1,000 produces 40 eligible checkpoints.

2. The inclusive 500–700 window contains nine checkpoints:

   `500, 525, 550, 575, 600, 625, 650, 675, 700`

3. Record step 0 as a diagnostic initialization measurement. It is not eligible for checkpoint selection.

4. Where active documentation says eleven A–L decisions remain, correct it to twelve and then record them as resolved.

5. Remove the proposed early-stopping rule.

6. Remove or correct any claim that the stopping rule is cadence-independent.

7. Remove any test requiring two different validation cadences to produce the same stopping step.

8. Remove the contradiction between stopping early and requiring a trained model at step 1,000.

9. Correct the active scope statement:

   > “The moving world, faced through two eyes, is next.”

   Replace it with language stating that the immediate phase is online self-movement in a static world, while independent world or object motion remains a later phase.

10. Preserve the historical v0.1 artifact-gap statement exactly in scientific meaning:

    * selected per-seed v0.1 optimizer steps are unrecoverable;
    * actual examples presented before historical selection are unrecoverable;
    * effective historical corpus passes are unrecoverable;
    * the complete historical per-seed selection record is unrecoverable;
    * these values must not be estimated;
    * this blocks retrospective adaptation timing, not prospective measurement.

### 4.2 Binding experimental decisions

#### A. Layout bank

Use a new common bank of 48 layouts:

* 32 training layouts;
* 8 validation layouts;
* 8 sealed confirmatory test layouts.

The same layout definitions and roles must be used wherever geometrically valid for both packages.

Do not expose or evaluate the eight confirmatory layouts during this task. If the repository has an established sealing mechanism, it may generate immutable identifiers and hashes without printing or inspecting payload content. Otherwise commit only the registered generation and split specification and leave confirmatory materialization to a later authorization.

#### B. Training layout distribution

Use 256 persistent training streams:

* exactly 8 streams per training layout;
* batch size 256;
* one fresh sequential transition from each stream per optimizer update;
* no replay;
* no scheduled resets;
* 1,000 updates;
* 256,000 generated training transitions per valid formal run;
* 256,000 distinct transition identities;
* 256,000 examples presented;
* exactly one presentation of every generated training transition.

State explicitly:

* 256,000 is 24,000 fewer than historical v0.1’s 280,000 transitions;
* it is 91.43% of that historical count;
* the shortfall is 8.57%;
* the quantities are similar in magnitude but not identical.

#### C. Validation bank

Use 3,200 fixed validation transitions per arm:

* 8 validation layouts;
* 4 persistent validation streams per layout;
* 100 sequential transitions per stream.

Validation must:

* use validation-only layouts and seeds;
* be generated deterministically;
* use paired attempted-command streams across arms;
* be generated once and frozen;
* be reused unchanged at every checkpoint;
* remain separate from training exposure accounting;
* permit latent caching because the encoder is frozen;
* remain identical across model seeds within an arm.

#### D. Replicates

The later formal experiment will use five paired replicates:

`[0, 1, 2, 3, 4]`

Each replicate must have:

* a distinct model seed;
* a distinct training policy/trajectory seed namespace;
* a distinct deterministic training experience;
* paired policy, layout, stream, action, and initial-pose identities across the two arms.

Do not use Python’s process-dependent `hash()` for seed derivation. Use an explicit stable namespaced derivation based on protocol version, role, replicate ID, layout ID, and stream ID. Commit the derivation rule and resolved seed mapping.

The validation bank remains fixed across the five model replicates.

#### E. Training duration and selection

Every valid formal run is specified to complete exactly 1,000 optimizer updates.

There is:

* no scientific early stopping;
* no plateau-based stopping;
* no success-based stopping;
* no extension beyond 1,000 after inspecting results.

The 1,000-step boundary is a fixed prospective resource allocation, not a success criterion.

A run that fails because of a software error, invalid pose, corrupted stream, non-finite value, or broken invariant is invalid. It must not be silently resumed, reset, repaired, or counted as an early-stopped run.

Checkpoint selection happens after the complete run, using the authoritative validation-selection metric for that arm. On an exact numerical tie, select the earliest eligible checkpoint.

Flag a run as selection-boundary-censored when its selected checkpoint is step 1,000, because the best observed checkpoint lies at the registered boundary.

Do not convert this into a cross-package time-to-competence claim.

#### F. Common competence coordinate

No common cross-version competence or adequacy threshold is authorized.

Do not invent one.

PSS, ADI, raw loss, cosine error, MSE, copy-baseline improvement, or any other normalized value must not be treated as automatically commensurable across versions when targets, dimensionality, denominators, losses, baselines, or experienced trajectories differ.

Allowed claims include:

* within-package learning dynamics;
* within-package action-information utility;
* within-package improvement relative to its own baselines;
* package-level results at equal registered exposure;
* selected checkpoint within each package;
* descriptive comparison of aligned curves;
* paired differences where the measured quantity is genuinely comparable;
* differences in realized movement, collision, and sliding exposure.

Prohibited claims include:

* “v0.2 learned faster than v0.1”;
* “v0.2 is 95% faster”;
* “binocular vision caused faster adaptation”;
* “both packages reached the same competence sooner or later”;
* any ranking based on incomparable raw or normalized errors.

The wider adaptation-efficiency idea remains motivation, not a confirmed result of this bridge.

#### G. Comparison arms

Use exactly two arms.

Arm A is the v0.1-derived online package, preserving the committed authoritative v0.1:

* point-agent morphology;
* perception and ray geometry;
* frozen encoder and latent target;
* action representation;
* collision and movement semantics;
* predictor architecture;
* loss;
* checkpoint-selection metric;
* baselines;
* action-information logic.

Arm B is the current v0.2 primary binocular package, preserving its:

* disc morphology with `r = 0.5D`;
* interocular geometry;
* eye orientations and ray geometry;
* perception and encoder pipeline;
* latent targets;
* action representation;
* swept-disc collision and tangential sliding;
* predictor architecture;
* loss;
* checkpoint-selection metric;
* baselines;
* action-information logic.

Do not add a monocular or duplicated-channel arm.

Audit and cite the exact executable source for the v0.1 loss. Current evidence indicates training uses cosine plus `0.10 × MSE`, with cosine used for selection. If executable committed authority contradicts this, stop before freezing and report the contradiction. Do not change the loss or conceal it as an online-adapter detail.

#### H. Stream resets

There are no scheduled resets during the 1,000-transition lifetime of a formal training stream.

Collisions do not terminate a stream.

Every initial pose must be valid for both bodies. Any later invalid pose, unexpected reset, corrupted state, or non-finite value invalidates the run.

#### I. Fixed-exposure reporting

Report formal results at:

`100, 250, 500, 600, 700, 1000`

These are reporting checkpoints in addition to the full 25-step validation grid.

Step 0 is initialization-only and is not an eligible checkpoint.

#### J. Artifact storage

Track in Git:

* protocols;
* configurations;
* manifests;
* hashes;
* seed mappings;
* complete validation curves;
* fixed-exposure metrics;
* selected checkpoint records;
* stopping or invalidation reasons;
* boundary-censoring status;
* checkpoint identities and integrity hashes;
* compact tables;
* deterministic figures;
* result indexes;
* retrieval metadata for large external artifacts.

Do not place large checkpoints or raw sidecars in Git if that violates established repository policy. Store them through the repository’s existing durable provenance mechanism and commit their immutable identifiers, sizes, SHA-256 hashes, and retrieval metadata.

No formal run is complete until its small authoritative model-selection record is durable, tracked, and linked from the result index and report.

#### K. Historical Drive recovery

Record archived v0.1 Drive recovery as a separate provenance-repair opportunity. It does not block this experiment and is not part of this task.

#### L. Experience across replicates

Each formal replicate receives a different deterministic training experience.

Within one replicate, both arms receive the same:

* layout roles;
* stream identities;
* starting centers and headings;
* attempted-action sequence;
* policy seed namespace.

The experience must be reproducible exactly from committed seeds, but a different replicate must not merely regenerate the same command and trajectory streams.

### 4.3 Meaning of matched movement

The authorized matching rule remains:

> Match exogenous attempted motor commands, not realized trajectories.

Verify mechanically that the authoritative random-walk command generator is exogenous: it must consume only its deterministic RNG state and must not react to pose, percept, collision, sliding, or world state.

Both arms must begin each paired stream at the same center and heading, sampled from the intersection of poses valid for both bodies.

The paired attempted command sequence remains identical after trajectories diverge.

Expected divergence:

* v0.1 is a point body;
* v0.2 is a disc;
* v0.2 may collide and slide where the v0.1 point passes;
* realized centers therefore diverge;
* observations, collision exposure, sliding exposure, and traveled distance diverge.

If executable authority confirms rotation is never blocked in either package, paired commands must produce identical heading sequences even after positional divergence. Add a test for this. If that assumption is false, correct the protocol before freezing and report the executable evidence; do not falsely claim identical headings.

The primary analysis uses complete divergent trajectories.

A paired prefix before the first realized-position divergence may be reported only as a secondary diagnostic.

Do not condition the primary comparison on collision-free transitions.

### 4.4 Protocol freeze

After applying the decisions and completing an internal consistency audit:

1. Follow the repository’s established registered-protocol naming and hashing convention.
2. Rename or promote the draft to the canonical frozen protocol path without creating competing active definitions.
3. Preserve draft history through Git.
4. Mark the protocol as registered/frozen with date `2026-08-01`.
5. Update all internal links.
6. Update the implementation plan to reference the frozen protocol.
7. Update the active v0.2 scope/status document.
8. Save a tracked copy of this authorization prompt using the existing Claude Code prompt convention.
9. Generate the protocol integrity record using the repository’s existing method.
10. Do not create a circular self-hash.

Once frozen, do not alter scientific decisions during implementation. If implementation exposes a material conflict, stop and report it. A scientific change would require a newly versioned protocol.

Create a focused commit for this phase, for example:

`docs: freeze online random-walk bridge protocol`

Push it only after the documentation checks pass.

## 5. Phase II — Restore the test baseline

Before implementing new functionality, reproduce the previously observed baseline failures.

Known candidates are:

* documentation tests that still look for `PREREGISTRATION.md` at the repository root after its move to `docs/`;
* confirmatory-manifest tests with the same stale path assumption;
* a perception-layer test asserting that the rendering layer must not import `torch`.

Audit the real causes. Do not assume the summaries are perfectly current.

Apply the narrowest correct repairs:

* update stale tests or path-resolution helpers to the current canonical historical-document location;
* preserve the historical document unchanged;
* restore the render/geometry boundary so rendering does not import `torch` if that is the intended architecture;
* move tensor conversion or encoder-specific functionality to the proper layer instead of weakening the test;
* do not skip, delete, relax, or rewrite tests merely to make the suite green;
* do not change scientific outputs.

Run the full relevant v0.1 and v0.2 test suites.

Do not begin Phase III until the baseline is green, except for repository-authorized environment-specific skips.

Create a separate focused commit, for example:

`fix: restore Seed Model test baseline`

Push after validation.

## 6. Phase III — Implement the online bridge infrastructure

Implement the frozen protocol without running the formal experiment.

Prefer existing modules and interfaces. Avoid parallel implementations of geometry, perception, encoding, collision, predictors, losses, or metrics.

### 6.1 Required architecture

Implement a common orchestration layer with arm-specific adapters.

The common layer must own:

* protocol/config loading;
* stable seed derivation;
* layout-role assignment;
* paired stream identities;
* paired exogenous command generation;
* exposure accounting;
* validation scheduling;
* artifact schemas;
* model-selection records;
* deterministic visualization entry points;
* run-state and failure handling.

Each arm adapter must own only its authoritative:

* body and pose validity;
* movement realization;
* collision and sliding;
* perception generation;
* encoder input and latent targets;
* action representation;
* predictor;
* loss;
* evaluation baselines and metrics.

Do not normalize away scientific differences between arms.

### 6.2 Persistent training streams

The formal configuration must support:

* 256 persistent streams;
* 32 training layouts;
* 8 streams per layout;
* one sequential transition per stream per update;
* batch size 256;
* no replay buffer;
* no sampling from past transitions;
* no scheduled reset;
* per-stream world, pose, heading, RNG, policy, and timestep state retained between updates.

For each update:

1. obtain current perception and latent;
2. generate the next exogenous attempted command;
3. apply the command using the arm’s own movement semantics;
4. obtain the next perception and latent;
5. form one transition;
6. execute the optimizer update;
7. retain `z_(t+1)` as the exact next `z_t` because the encoder is frozen;
8. advance the stream state once.

Current/next latent caching must be tested against uncached encoding for exact or repository-authorized numerical equivalence.

Do not call a transition “fresh” merely because it was recomputed. Its identity must not have appeared earlier in the same run.

At optimizer step `s`, formal no-replay accounting must satisfy:

* `examples_presented = 256 × s`;
* `generated_transitions = 256 × s`;
* `distinct_transitions = 256 × s`;
* `replay_ratio = 0`;
* `observed_reuse = 0`.

Use both:

* a common paired-command transition identity shared across arms;
* an arm-specific transition identity for the realized transition.

### 6.3 Performance boundary

Batch encoder work wherever possible without changing perceptual content.

Preserve exact preprocessing semantics. If replacing per-image preprocessing with a batched equivalent, prove equivalence with tests before using it.

Measure, during the smoke test where possible:

* simulation time;
* preprocessing time;
* encoder time;
* predictor forward/backward time;
* artifact-writing time;
* peak host memory;
* peak GPU memory if a GPU is available.

Do not optimize by changing image resolution, ray count, encoder, target, or model.

### 6.4 Validation

Implement the fixed 3,200-transition validation bank.

Validation must:

* remain isolated from training layouts and seeds;
* use frozen observations or cached frozen latents;
* be identical at every checkpoint;
* be excluded from training exposure totals;
* run at step 0 and every 25 steps through 1,000;
* mark step 0 as non-eligible;
* provide complete per-seed curves;
* support reporting at steps 100, 250, 500, 600, 700, and 1,000.

The formal runner must never substitute fresh validation samples at later checkpoints.

### 6.5 Metrics and checkpoint selection

Recover and reuse the authoritative definitions of:

* absolute validation prediction error;
* copy-last baseline;
* action-shuffle or no-action baseline;
* PSS;
* ADI;
* per-arm selection metric.

Keep model-facing loss, model-selection metric, and reporting metrics explicitly separate.

Do not place incomparable losses on a shared y-axis.

Do not create a cross-version aggregate score.

Implement:

* complete validation-curve retention;
* selected checkpoint;
* exact-tie earliest-step rule;
* selection-boundary-censored flag when step 1,000 is selected;
* fixed-exposure metrics;
* per-seed pairing metadata;
* software-invalidation status.

### 6.6 Logging boundary

At minimum, support:

* run ID;
* arm;
* protocol path and hash;
* Git commit;
* experiment-manifest hash;
* encoder hash;
* model/configuration hash;
* policy version/hash;
* model seed;
* policy seed;
* layout seed and role;
* stream ID;
* paired-command transition ID;
* arm-specific transition ID;
* stream timestep;
* optimizer step;
* examples presented;
* generated transitions;
* distinct transitions;
* attempted translation and rotation;
* realized translation and rotation;
* collision;
* sliding;
* center pose;
* heading;
* cumulative realized distance;
* current/next percept references;
* per-transition prediction error;
* copy-baseline error;
* action-shuffle/no-action results;
* checkpoint step;
* selected checkpoint;
* checkpoint SHA-256;
* invalidation reason;
* boundary-censoring indicator;
* wall-clock timings.

Separate fields into:

1. model-facing tensors;
2. training-control metadata;
3. diagnostic/god’s-eye sidecars.

God’s-eye fields must never be available to the predictor or command generator.

Add automated leakage tests.

### 6.7 Selection artifacts

Implement the durable selection-record schema and canonical path.

For every future formal arm and seed, it must contain:

* every registered validation checkpoint;
* examples presented at each checkpoint;
* generated and distinct transition counts;
* fixed-exposure metrics;
* selected checkpoint;
* selection criterion;
* tie-breaking rule;
* boundary-censoring status;
* run completion or invalidation reason;
* checkpoint identity and SHA-256;
* all deterministic seeds;
* arm pairing metadata;
* protocol/configuration/manifest hashes.

Smoke-test selection records must be clearly marked `non_scientific_smoke` and must never enter a formal result index.

### 6.8 Deterministic visualizations

Implement automatic generation of:

#### A. Learning dynamics

* every seed when formal results exist;
* aggregate tendency and variability;
* step-0 diagnostic;
* all registered checkpoints;
* selected checkpoints;
* highlighted 500–700 reference window;
* step-1,000 boundary;
* boundary-censored runs;
* aligned panels;
* explicit units;
* no shared axis implying loss commensurability.

#### B. Spatial trajectory and error

For each arm:

* world geometry;
* agent center trajectory;
* start and end;
* readable heading/direction;
* prediction error by color;
* collisions;
* sliding;
* geometric regimes;
* occlusion transitions when available;
* identical spatial scales;
* error-color scales shared only when the quantity is commensurable.

Paired panels must visibly communicate that matched commands do not imply matched realized trajectories.

#### C. Compact temporal diagnostic

Relate:

* attempted actions;
* realized translation and rotation;
* collisions;
* sliding;
* perceptual change;
* prediction error.

Figures must be generated deterministically from raw records without manual editing.

Record this rule in active documentation:

> Visualizations may reveal implementation failures and generate new hypotheses, but they may not retroactively change preregistered criteria or interpretation rules for the run that produced them.

## 7. Formal-execution guard

Provide a clear separation between smoke and formal execution.

The default runner mode must be smoke or dry-run, never formal.

Formal execution must require an explicit flag and the frozen protocol/configuration hash. Do not invoke that flag during this task.

Confirm that no ordinary test command can accidentally start:

* 1,000-step formal training;
* all five seeds;
* both complete arms;
* confirmatory evaluation;
* Colab execution.

## 8. Required tests

Add focused tests for:

* stable seed derivation;
* different training experience across replicates;
* identical paired attempted commands across arms;
* command-generator independence from pose, collision, percept, and world state;
* persistent stream continuity;
* jointly valid initial poses;
* deterministic initial-pose sampling;
* expected point-versus-disc realized divergence;
* identical heading sequences if confirmed by executable authority;
* pose validity after every movement;
* collision handling;
* tangential sliding;
* no scheduled resets;
* unique transition identities;
* paired and arm-specific transition identities;
* exact fresh-transition accounting;
* zero replay;
* exact formal arithmetic at steps 1 and 1,000;
* fixed validation reuse;
* training/validation seed isolation;
* latent-cache equivalence;
* predictor forward pass;
* predictor backward pass;
* finite losses and gradients;
* model-facing/diagnostic separation;
* no god’s-eye leakage;
* selection-record completeness;
* exact-tie checkpoint selection;
* step-0 exclusion;
* boundary-censoring flag;
* deterministic artifact serialization;
* deterministic figure regeneration;
* formal-run guard;
* v0.1-derived and v0.2 entry points.

## 9. Non-scientific smoke test

After all unit and integration tests pass, run a minimal local smoke test.

Use dedicated smoke-only layouts, IDs, seeds, configuration, and output directories. Do not use validation or sealed confirmatory layouts.

The smoke test must cover both arms and verify:

* online generation;
* deterministic seeds;
* persistent continuity;
* paired attempted commands;
* jointly valid starts;
* point-versus-disc positional divergence;
* collision and sliding paths;
* fresh-transition accounting;
* predictor forward/backward;
* artifact schemas;
* selection-record generation;
* deterministic figure generation;
* absence of god’s-eye leakage.

Run a small end-to-end smoke configuration first.

Also attempt the narrowest safe 256-stream feasibility check that can establish:

* construction of all 256 persistent streams;
* 8 streams per each of 32 training-role smoke layouts or structurally equivalent smoke fixtures;
* one generated batch;
* at least one predictor forward/backward update;
* memory and timing measurement.

Do not turn the capacity check into a scientific run.

If the real guarded DINOv2 encoder is locally available, use it and verify its hash. If it is unavailable, do not download unpinned weights or silently replace it. Run repository-supported structural tests, mark real-encoder smoke as incomplete, and report the blocker.

Run deterministic figure regeneration twice from the same raw smoke log and compare content hashes.

Smoke artifacts must contain a conspicuous marker:

`NON-SCIENTIFIC ENGINEERING SMOKE TEST — DO NOT AGGREGATE`

Do not report whether one arm performs better.

## 10. Documentation after implementation

Update the implementation plan and active v0.2 status to record only what was actually completed.

State explicitly:

* the protocol is frozen;
* infrastructure implementation status;
* baseline test status;
* smoke-test status;
* any remaining blocker;
* no formal experiment has run;
* no Colab notebook has been used;
* no confirmatory data has been inspected;
* formal execution requires a separate authorization.

The immediate next phase after successful smoke validation is formal online self-movement in a static world.

Independent object/world motion remains later.

Do not claim the scientific hypothesis has been tested.

## 11. Validation

Before committing implementation:

* inspect the complete diff;
* run `git diff --check`;
* run all relevant v0.1 and v0.2 tests;
* run documentation consistency checks;
* run internal-link checks;
* run manifest and hash checks;
* run newly added unit and integration tests;
* run the non-scientific smoke test;
* confirm deterministic smoke reproduction;
* confirm no formal result index contains smoke results;
* confirm no sealed held-out payload was opened;
* confirm no Colab notebook was opened, changed, generated, or executed;
* confirm frozen arm components did not change;
* confirm historical `README.md` and `PREREGISTRATION.md` hashes are unchanged;
* confirm unrelated user work is untouched.

Do not weaken a test to obtain a green result.

Create a focused implementation commit, for example:

`feat: implement online random-walk bridge smoke path`

If a final status-only documentation update is needed, it may be a separate focused commit.

Push directly to `origin/main` without force-pushing.

Because the work is staged, preserve and push each safely completed phase after its validations pass. If a later phase is blocked, do not undo earlier valid commits.

## 12. Final report

Finish with a concise but complete report containing:

* initial repository state;
* authoritative files read;
* protocol corrections made;
* confirmation that all twelve human decisions are now resolved;
* final frozen protocol path and hash;
* files created;
* files modified;
* exact test-baseline repairs;
* exact implementation architecture;
* exact comparison arms;
* exact attempted-command pairing semantics;
* treatment of point-versus-disc divergence;
* seed derivation and five-replicate design;
* 48-layout role design;
* 256-stream implementation;
* fresh-transition accounting;
* validation-bank implementation;
* metric and claim boundaries;
* selection-record design;
* visualization outputs;
* smoke-test configuration;
* smoke-test engineering results;
* 256-stream feasibility result;
* measured timing and memory, if available;
* all test commands and results;
* unresolved blockers or deviations;
* confirmation that no scientific conclusion was drawn from smoke data;
* confirmation that no formal experiment ran;
* confirmation that no confirmatory held-out data was inspected;
* confirmation that no Colab notebook was used;
* historical document before/after hashes;
* commit hashes;
* push confirmation;
* final `git status`;
* local `main` versus `origin/main` synchronization.

Then stop.

Do not begin the formal ten-run experiment or Colab execution.
