# Task — Freeze, implement, and run the v0.2 Stage B first look

## Objective

Produce the first Stage B predictor data now.

This is an execution task, not another design review. Make the four surgical pre-freeze
corrections below, implement the fixed contract, freeze it, and run the complete basic
exploratory experiment.

The governing principle is:

> Run the fixed two-eye system once, measure it honestly, and let the result guide the next
> decision.

Do not propose, implement, or compare additional morphologies, FOVs, fusion mechanisms,
architectures, losses, split schemes, cross-validation schemes, or held-out-bank sizes.
Do not begin Phase 2 or Phase 3 work.

## Current repository state

Work from the current `origin/main`, at or after documentation commit `10271a6`.

Stage A is complete:

- `datasets/discovery_small_v1` is immutable.
- It contains 3,200 primary-binocular transitions and 3,200 duplicated-channel transitions.
- The eight discovery layouts are paired across both arms.
- Four registered held-out layouts remain sealed.
- Verified layout manifest SHA-256:
  `51cddac6d6a3f733776856d5b301350530b7782f5307560cd73aa8d699f17067`
- Primary morphology manifest SHA-256:
  `2746ea7a6f309124a12275f6633e74170973dc4854e6cd53335b09576278a366`

The duplicated arm is the **duplicated-channel capacity control**. Its immutable legacy
identifier may remain `colocated`. It is implemented through two independent coincident
raycasts, not through a copied cast.

Use the supplied `V0_2_STAGE_B_CONTRACT.md` as the Stage B draft to finalize and freeze.

## Authorities

For v0.2 scientific scope and morphology, use the current `main` versions of:

- `V0_2_SCOPE.md`
- `V0_2_BINOCULAR_CONTRACT.md`
- the verified Stage A manifests, payload headers, and provenance
- `V0_2_STAGE_B_CONTRACT.md`, after the surgical corrections required below

For inherited predictor mechanics, optimization, metric definitions, and executable
defaults, inspect the final committed v0.1 implementation and configuration. Executable
v0.1 code is authoritative over older narrative descriptions.

The root v0.1 `PREREGISTRATION.md` and `README.md` are frozen historical documents. Do not
edit them and do not reintroduce the obsolete lexical-tier framing.

## Repository safety

Before editing:

1. Inspect the branch, working tree, and divergence from `origin/main`.
2. Work directly on `main`; this repository uses a direct-to-main workflow.
3. Fast-forward only if local `main` is merely behind.
4. Stop if local and remote `main` have diverged.
5. Preserve unrelated user changes. Do not discard, overwrite, stage, or commit them.
6. Stop if existing changes overlap files required by this task.
7. Record the tracked state and hashes under `datasets/discovery_small_v1/` so byte
   immutability can be verified after implementation and after the run.

## Part 1 — Four surgical pre-freeze corrections

Inspect the current executable v0.1 predictor, trainer, evaluator, and config. Report the
source paths and symbols that establish each inherited choice. Then make only these four
corrections to the Stage B draft.

### 1. Preserve the executable v0.1 ADI definition

Use the same ADI name and exact normalization that produced the final v0.1 result. Do not
silently reuse the older planned formula if the executed formula differs.

The expected executed definition is:

\[
PSS_{\mathrm{true}}
=
1-\frac{E_{\mathrm{model}}}{E_{\mathrm{copy}}},
\]

\[
PSS_{\mathrm{shuffle}}
=
1-\frac{E_{\mathrm{shuffle}}}{E_{\mathrm{copy}}},
\]

\[
ADI
=
PSS_{\mathrm{true}}-PSS_{\mathrm{shuffle}}
=
\frac{E_{\mathrm{shuffle}}-E_{\mathrm{model}}}{E_{\mathrm{copy}}}.
\]

Confirm this against the final executable v0.1 code. If the code that produced the reported
v0.1 result uses a different formula, preserve that executed formula instead and document
the evidence. Do not create a new ADI variant.

### 2. Inherit the executable v0.1 loss and error family

Verify the final executable v0.1:

- training loss family and reduction;
- validation/checkpoint metric;
- error family used in `E_model`, `E_copy`, PSS, and ADI;
- preprocessing or normalization applied before those calculations.

Stage B must inherit those mechanics exactly, adapted only by taking an equal-weight mean
over the two eyes. There is no loss comparison.

- If v0.1 uses cosine distance, retain cosine as the Stage B primary family and MSE as
  secondary.
- If v0.1 uses MSE as the primary executable family, use MSE consistently for the Stage B
  loss, `E_model`, `E_copy`, PSS, and ADI, and keep cosine only as secondary.
- If training loss and reported error intentionally differ in executable v0.1, preserve
  that exact distinction and state it explicitly.
- If v0.1 uses a fixed composite loss, inherit the complete executable loss rather than
  silently dropping or adding a term.

Update all affected Stage B sections consistently before freeze. State whether Stage B PSS
and ADI are numerically comparable to v0.1 at the metric-definition level. Even when the
metric definition is identical, do not treat the scores as a controlled scientific
comparison across different corpora and morphologies.

This verification is mechanical. Resolve it from code and proceed; do not open a design
discussion.

### 3. Distinguish engineering Stages from scientific Phases

Add one concise note or table:

- **Stages A/B/C** are engineering and artifact milestones.
- **Phases 1/2/3-D/3-C** are scientific milestones defined by `V0_2_SCOPE.md`.
- Stage B is the present exploratory predictor milestone within the initial v0.2
  characterization.
- Stage B does not by itself pass a Phase 2 self-gate or any Phase 3 screen.
- The two vocabularies do not map one-to-one.

Do not renumber existing documents.

### 4. Clarify residual initialization

Inspect the inherited initialization. If the residual head starts near zero, add one sentence
explaining that the untrained model begins approximately at copy-last because
`\hat z_{t+1}=z_t+\Delta` with `\Delta≈0`.

Record an untrained-model error relative to copy-last as a diagnostic. Do not turn it into a
new gate or metric. If the executable initialization does not support the approximation,
document the actual behavior instead.

Do not make any other scientific or statistical redesign.

## Part 2 — Implement the fixed Stage B runner

Implement the smallest repository-native Stage B pipeline required by the corrected
contract.

It must:

1. Verify all Stage A dataset, payload, provenance, encoder, layout, and morphology hashes
   before loading examples.
2. Consume only stored latents; do not invoke DINOv2, raycasting, or rasterization.
3. Resolve the eight discovery layout IDs from the verified manifest.
4. Reject every held-out transition or layout reference before it can enter a loader.
5. Create the deterministic 6-train/2-validation layout split exactly as specified in the
   contract.
6. Use the same split for both conditions and all seeds.
7. Preserve one-to-one cross-arm pairing and deterministic paired minibatch order.
8. Adapt `ResidualActionForwardModel` only from 384 to the ordered 768-dimensional
   `[left; right]` latent.
9. Use ordered concatenation and the first ordinary learned affine layer as the only fusion
   mechanism.
10. Train separate, capacity-identical models for:
    - `primary binocular`
    - `duplicated-channel capacity control`
11. Use exactly the paired seeds `[0, 1, 2]`.
12. Keep identical initialization, optimizer, budget, validation cadence, and stopping rule
    within each same-seed arm pair.
13. Keep all pose, layout, morphology, entity, hit, and provenance metadata outside the
    model input.
14. Compute deterministic action-shuffle diagnostics within condition and validation layout.
15. Emit the machine-readable metrics, checkpoints, logs, report, and SHA-256 registry
    required by the contract outside `datasets/discovery_small_v1/`.
16. Provide one canonical command that executes the complete first look reproducibly.

Follow existing repository structure and conventions. Do not perform unrelated refactors.

## Part 3 — Tests and pre-run validation

Add focused tests for:

- manifest and source-hash verification;
- deterministic 6/2 split and split hash;
- layout-level disjointness and exhaustiveness;
- held-out rejection;
- paired primary/duplicated transition integrity;
- left/right input order and 768-dimensional adaptation;
- absence of forbidden metadata in model inputs;
- equal parameter count across arms;
- identical same-seed initialization;
- inherited loss and reduction;
- copy-last, PSS, executed v0.1 ADI, and MSE/cosine secondary metric formulas;
- deterministic non-identity action shuffle;
- deterministic batching;
- checkpoint selection and stopping;
- artifact paths outside the immutable Stage A corpus;
- Stage A byte immutability.

Run the full existing test suite plus the new Stage B tests. Synthetic unit-test metrics do
not count as opening the experimental run.

Do not run the real Stage B training before the freeze commit.

## Part 4 — Commit the implementation, then freeze the experiment

Avoid a circular source-commit reference by using two pre-run commits.

### Commit 1 — implementation

Commit and push the predictor, loader, metrics, runner, and tests without running the real
experiment.

Suggested message:

`feat(v0.2): implement stage b first-look runner`

### Commit 2 — freeze

Using Commit 1 as the exact source commit:

1. finalize the surgically corrected `V0_2_STAGE_B_CONTRACT.md`;
2. create `stage_b_split_manifest.json`;
3. create `stage_b_experiment_manifest.json`;
4. record the contract hash, source commit, exact train/validation IDs, verified Stage A
   hashes, inherited executable settings, metric formulas, seeds, deterministic settings,
   and current software/hardware environment;
5. verify every hash;
6. commit these three freeze artifacts together;
7. push the freeze commit to `origin/main`.

Suggested message:

`experiment(v0.2): freeze stage b first look`

No real training or validation metric may be produced before this freeze commit exists and
has been pushed.

If `origin/main` changes and rejects either push, do not force-push. Stop and report the
exact condition.

## Part 5 — Execute the full first look

After the freeze is pushed, run the canonical Stage B command to completion:

- 2 conditions;
- 3 paired seeds;
- 6 training layouts;
- 2 discovery-validation layouts;
- 0 held-out layouts;
- 6 trained models total.

This is one execution, not a tuning loop.

Do not change any frozen choice because of an intermediate result. Do not discard a seed.
Do not grant one condition a different budget. If a run is technically invalid or reaches
the frozen optimization limit, record the prescribed status and continue wherever the
contract permits. Do not repair an outcome by changing the protocol.

Use available compute and wait for the run to finish. A lack of a GPU is not permission to
change the model or protocol. If execution is genuinely impossible in the available
environment, leave the implementation and freeze intact and report the exact operational
blocker and canonical command; do not substitute simulated data.

## Part 6 — Verify, report, and commit the results

Generate `STAGE_B_FIRST_LOOK.md` and the required machine-readable artifacts.

The report must include:

- source and freeze commit hashes;
- verified source-artifact hashes;
- exact train/validation layout IDs;
- confirmation that held-out remained unopened;
- confirmation that `datasets/discovery_small_v1/` is byte-identical;
- final loss/error/ADI definitions and v0.1 comparability statement;
- inherited architecture and hyperparameters;
- untrained residual diagnostic;
- parameter count and capacity-match check;
- status and stopping reason for all six runs;
- the full condition × seed × validation-layout table;
- raw `E_model`, `E_copy`, `E_shuffle`, PSS, ADI, and secondary errors;
- equal-layout/equal-seed descriptive aggregates;
- paired primary-minus-duplicated contrasts;
- raw PSS denominators;
- learning curves, checkpoint steps, wall-clock time, and device;
- all admissibility checks;
- artifact registry and SHA-256 values.

Do not:

- compute transition-level p-values;
- treat transitions as independent replicates;
- issue a binary “binocular wins” verdict;
- call the contrast a parallax effect;
- claim superiority to one eye;
- infer anything about the sealed held-out layouts;
- speculate about the next experiment or recommend new configurations.

End the report with the exact boundary required by the contract.

Review the complete diff, run `git diff --check`, rerun appropriate tests, and verify Stage A
immutability once more.

Commit and push the results and only the authorized Stage B artifacts.

Suggested message:

`results(v0.2): record stage b first look`

Do not force-push.

## Final reply

Return:

1. the four pre-freeze findings and exact corrections;
2. implementation files and tests added;
3. implementation, freeze, and results commit hashes;
4. exact split IDs and all verified hashes;
5. execution status of each of the six runs;
6. concise descriptive results, with the full table linked or quoted;
7. confirmation that held-out was never opened and Stage A remained byte-identical;
8. confirmation that all commits were pushed to `origin/main`.

Stop there. Do not propose the next experiment. The next decision belongs after human review
of the data.
