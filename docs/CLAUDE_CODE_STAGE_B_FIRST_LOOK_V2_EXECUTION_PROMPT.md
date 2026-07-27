# Authorization — `stage_b_first_look_v2` (tracked provenance record)

**Recorded:** 2026-07-27. This document is the verbatim authorization under which
`stage_b_first_look_v2` was implemented, frozen, and executed. It is a provenance record, not
a design document: the normative protocol is `docs/V0_2_STAGE_B_V2_PROTOCOL.md`, and the
governing contract remains `docs/V0_2_STAGE_B_CONTRACT.md`.

---

Proceed with `stage_b_first_look_v2`.

This is an implementation-and-run task. The priority is to obtain the missing early-training data without reopening the scientific design.

## Objective

Determine where the validation minimum actually occurs before and around step 1,000.

The v1 result is left-censored because step 1,000 was the first eligible validation point and was selected in all 6/6 runs. Version v2 must change only the validation cadence. It is not a new architecture, morphology, dataset, split, optimization, or hypothesis study.

## Authoritative inputs

Read completely before making changes:

* `docs/V0_2_STAGE_B_CONTRACT.md`
* `docs/CLAUDE_CODE_STAGE_B_EXECUTION_PROMPT.md`
* `v0_2/experiments/stage_b_first_look_v1/STAGE_B_FIRST_LOOK.md`
* The executable Stage B implementation and configuration under `v0_2/seed_world/`
* The frozen v1 manifests and result artifacts

Executable code remains authoritative where historical narrative documentation disagrees with it.

Do not modify the frozen v1 contract, manifests, results, or artifacts.

## Only authorized protocol change

Create a separately versioned experiment named:

`stage_b_first_look_v2`

Preserve exactly from v1:

* `discovery_small_v1`
* The frozen 6/2 train-validation split
* All held-out exclusions
* Primary binocular and duplicated-channel control conditions
* Seeds
* Same-seed paired initialization
* Model architecture and parameter count
* Input representation and ordered concatenation
* Residual prediction
* Composite training loss
* Optimizer and all optimizer parameters
* Batch size and batch order
* Total training steps: 20,000
* Plateau computation
* Checkpoint-selection metric
* Copy-last, action-shuffle, PSS, ADI and secondary metrics
* Metric aggregation and equal-eye averaging
* Determinism settings
* All integrity and admissibility checks

Change only the validation schedule.

Use this exact schedule:

* Step 0: untrained diagnostic evaluation only; not eligible for trained-checkpoint selection.
* Steps 100, 200, 300, …, 2,000.
* Steps 3,000, 4,000, …, 20,000.

Checkpoint selection must use the same validation cosine error and tie-breaking rule as v1, considering eligible checkpoints from step 100 onward.

If the best observed checkpoint is step 100, report that the minimum remains left-censored at the new boundary. Do not automatically create another experiment.

## Evaluation purity

Additional validation calls must not alter training.

Ensure that evaluation:

* Uses inference/no-gradient mode.
* Restores the model’s training state afterward.
* Does not change weights, optimizer state, scheduler state, data ordering, batch ordering, or training RNG state.
* Does not consume randomness that changes the subsequent training trajectory.

At validation steps shared with v1, the v2 training state and validation metrics must reproduce v1 exactly, subject only to the project’s existing deterministic tolerance. Prefer exact equality where v1 was already bit-deterministic.

A mismatch at shared steps means the change was not limited to observation cadence. Diagnose and correct the v2 implementation before accepting results. Do not reinterpret a mismatch as a scientific result.

## Versioning and freeze

Before running any real Stage B v2 training:

1. Save this authorization as a tracked provenance document, for example:
   `docs/CLAUDE_CODE_STAGE_B_FIRST_LOOK_V2_EXECUTION_PROMPT.md`
2. Create a short v2 protocol/amendment documenting:

   * The question being answered.
   * The exact validation schedule.
   * That validation cadence is the only authorized change.
   * The v1 elements inherited unchanged.
   * The non-claims and held-out firewall.
3. Implement the configurable schedule and tests.
4. Generate and verify a new versioned experiment manifest.
5. Record hashes for the protocol, implementation/configuration, split, data, morphology, encoder, policy and inherited Stage B components.
6. Freeze and commit these materials before generating real v2 metrics.

Follow the existing three-milestone discipline:

1. Implementation, protocol and tests.
2. Freeze before real metrics.
3. Results and report.

Do not rewrite or amend v1 in place.

## Required tests

Add focused tests proving:

* The validation schedule is exactly the registered schedule.
* Step 0 is diagnostic-only.
* Checkpoint eligibility begins at step 100.
* Every non-cadence scientific and training parameter matches v1.
* Same-seed initialization remains bit-identical between arms.
* Batch ordering remains identical to v1.
* Additional evaluation calls do not perturb RNG or subsequent training.
* No held-out payload, latent, geometry, sidecar record or encoded content is loaded.
* Existing Stage A and Stage B v1 artifacts remain byte-for-byte unchanged.
* The v2 manifest fails verification if an unauthorized inherited setting changes.

Run the complete relevant v0.2 test suite. Record unchanged pre-existing v0.1 failures separately; do not repair unrelated legacy failures as part of this task.

## Execution

After the v2 protocol and manifest are frozen, execute all six paired runs:

* 2 conditions × 3 seeds.
* Complete all runs through step 20,000.
* Do not inspect partial results to modify the registered protocol.
* If interrupted, resume only under the identical frozen configuration.

Held-out must remain completely sealed. Reading held-out identifiers from the verified manifest solely for exclusion is permitted; accessing held-out content is not.

## Required outputs

Create versioned machine-readable artifacts and:

`v0_2/experiments/stage_b_first_look_v2/STAGE_B_FIRST_LOOK_V2.md`

The report must include:

1. Exact commit hashes and artifact hashes.
2. The registered validation schedule.
3. Run status and admissibility checks for all six runs.
4. A full machine-readable learning curve for every condition and seed.
5. For every run:

   * Selected checkpoint step.
   * Validation cosine error at the selected checkpoint.
   * Untrained step-0 error.
   * `E_model`
   * `E_copy`
   * `E_shuffle`
   * PSS
   * ADI
   * Secondary MSE metrics
6. A direct v1/v2 checkpoint comparison.
7. Shared-step parity checks between v1 and v2.
8. A concise answer to:

   * Was step 1,000 the actual minimum on the finer registered grid?
   * If not, where was the earliest observed minimum?
   * Did the finer selection materially change the reported Stage B metrics?
9. Raw numerator and denominator values beside every normalized metric.
10. Confirmation that v1, Stage A and `discovery_small_v1` remained unchanged.
11. Confirmation that held-out remained sealed.

Generate learning-curve plots if the existing reporting system supports them, but retain all underlying values in machine-readable form.

## Interpretation limits

This experiment may describe early optimization behavior and how checkpoint localization affects the v1 descriptive metrics.

It must not:

* Declare either morphology superior.
* Attribute differences to binocular disparity or any single mechanism.
* Add p-values or treat transitions as independent replicates.
* Change the split or add cross-validation.
* Add layouts or open held-out.
* Tune architecture, loss, learning rate, optimizer, batch size or training duration.
* Introduce new baselines or morphology configurations.
* Propose or launch the next experiment.

If the fine grid still fails to bracket the minimum, report that fact and stop. Do not create v3 without separate authorization.

## Completion and push

Commit the results and provenance artifacts after all runs and checks complete. Push the authorized commits directly to `origin/main` without force-pushing.

Finish with a concise execution report containing:

* Corrections or implementation changes made.
* Commit hashes.
* Frozen hashes.
* Test status.
* Six-run completion status.
* Selected checkpoint for each condition and seed.
* Shared-step parity result.
* Main descriptive v2 table.
* Held-out and artifact-integrity confirmation.
* Push confirmation.

Do not end with design suggestions or a question about the next experiment. Return the data and stop.

Stop early only for an explicit integrity, repository-safety, determinism, held-out-firewall, or execution blocker that cannot be safely resolved within this mandate.
