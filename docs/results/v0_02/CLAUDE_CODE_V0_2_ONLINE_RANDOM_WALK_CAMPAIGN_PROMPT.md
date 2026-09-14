# Authorization — fix the formal runner and automate the Colab campaign (tracked provenance record)

**Recorded:** 2026-08-01. This document is the verbatim authorization under which:

1. the **formal-execution blocker was removed** — `seed_world/online_formal.py` implements the
   real single-job path and the `formal` subcommand now runs exactly one arm and one
   replicate;
2. `seed_world/online_campaign.py` and the `campaign` subcommand were added — a resumable
   ten-job orchestrator;
3. [`../notebooks/swm_online_random_walk_bridge_v1_colab.ipynb`](../notebooks/swm_online_random_walk_bridge_v1_colab.ipynb)
   was redesigned so one `Run all` drives the whole campaign, with `ARM` and `REPLICATE_ID`
   removed from the user configuration;
4. §14 of [`V0_2_ONLINE_RANDOM_WALK_IMPLEMENTATION_PLAN.md`](V0_2_ONLINE_RANDOM_WALK_IMPLEMENTATION_PLAN.md)
   was rewritten.

**The operational decision changed here, and only the operational one.** The restriction that
prevented launching all ten formal runs was revoked by the researcher. Every scientific
invariant — the protocol `swm-orw-1.0` and its hash, geometry, bodies, eyes, encoder,
predictor, losses, 1,000 updates, 256 streams, batch 256, 32 training layouts, 8 streams per
layout, 256,000 fresh transitions, zero replay, validation every 25 steps, the nine 500–700
checkpoints, selection and tie-breaking, registered seeds, command pairing, the confirmatory
firewall, and the absence of a shared competence coordinate — is untouched.

**No formal run, no GPU smoke test, no real-encoder execution and no Colab session took place
while producing this.** No confirmatory content was opened.

Two defects were found and fixed at their real cause rather than reported again:
`assert_formal_index_clean` read `kind`/`mode` at the wrong nesting level, and `run_campaign`
created directories before checking authorization. Both are recorded in implementation plan
§14.4.

Commit split, to avoid a notebook pinning the commit that contains itself:

* **`RUNNER_COMMIT = 08f47632b1129cbb864012d847f4da37881d3151`** — executable implementation
  and tests;
* the notebook commit — pins `RUNNER_COMMIT` and carries the documentation.

It does not modify — and must not be read as modifying — the earlier frozen execution prompts
([Stage B](CLAUDE_CODE_STAGE_B_EXECUTION_PROMPT.md),
[Stage B v2](CLAUDE_CODE_STAGE_B_FIRST_LOOK_V2_EXECUTION_PROMPT.md),
[adaptation-efficiency docs](CLAUDE_CODE_V0_2_ADAPTATION_EFFICIENCY_DOCS.md),
[bridge design](CLAUDE_CODE_V0_2_ONLINE_RANDOM_WALK_DESIGN_PROMPT.md),
[bridge freeze + implementation](CLAUDE_CODE_V0_2_ONLINE_RANDOM_WALK_FREEZE_PROMPT.md),
[Colab notebook](CLAUDE_CODE_V0_2_ONLINE_RANDOM_WALK_COLAB_NOTEBOOK_PROMPT.md)).

Placed in `docs/` to follow the repository's established convention for `CLAUDE_CODE_*`
provenance prompts.

---

We need to definitively fix the formal runner and redesign the Colab notebook to minimize manual intervention during a campaign that may consume many hours of GPU time.

The operational decision has explicitly changed:

> The previous restriction that prevented automatically launching all ten formal runs is hereby revoked. The notebook must be able to execute the complete campaign without requiring the user to select `ARM` and `REPLICATE_ID` manually for each run.

This task authorizes implementing that capability, testing it locally with test doubles, and updating the notebook. It does not authorize running the real GPU smoke test or any formal run at this time.

## 1. Final objective

The user must be able to open the notebook in Colab, select a GPU runtime, mount Drive, authorize the campaign once, and execute `Run all`.

From that point onward, the notebook must:

1. prepare and verify the environment;
2. execute a single GPU smoke test covering both arms;
3. verify the smoke test automatically;
4. if it passes, execute all pending formal combinations;
5. process them in replicate pairs;
6. save each run independently to Google Drive;
7. continue automatically after each successful run;
8. recover campaign state after a Colab disconnection;
9. avoid repeating complete and valid runs;
10. never silently resume an incomplete formal run;
11. generate a final summary of completeness, provenance, and artifacts.

The exact formal matrix is:

```text
replicate 0: v01_derived, v02_binocular
replicate 1: v01_derived, v02_binocular
replicate 2: v01_derived, v02_binocular
replicate 3: v01_derived, v02_binocular
replicate 4: v01_derived, v02_binocular
```

This produces ten formal jobs. There must be no pause or manual confirmation between successful jobs.

## 2. Known current state

The repository was synchronized on `main`, and the current notebook is:

```text
notebooks/swm_online_random_walk_bridge_v1_colab.ipynb
```

The current notebook:

* pins the old commit `66f4e15e2deb636f9a2f5008b4e9fbb7a0f1ae5a`;
* correctly executes a smoke test covering both arms;
* exposes `ARM` and `REPLICATE_ID` even though they do not affect the smoke test;
* conceptually permits only one formal run;
* does not automate the ten-job matrix;
* calls the formal subcommand without `--arm`, `--replicate`, or `--out-dir`;
* contains an explicit warning about the formal execution blocker;
* cannot start formal training because the runner rejects execution unconditionally after `guard_formal` succeeds.

You must remove this blocker by implementing the actual formal execution path. Do not merely report it again.

## 3. Authorities to inspect

Before modifying any code, inspect the current state of `origin/main` and, at minimum:

* `docs/results/v0_02/V0_2_ONLINE_RANDOM_WALK_PROTOCOL.md`
* `v0_2/experiments/online_random_walk_bridge_v1/online_protocol_registry.json`
* `docs/results/v0_02/V0_2_ONLINE_RANDOM_WALK_IMPLEMENTATION_PLAN.md`
* `docs/results/v0_02/V0_2_SCOPE.md`
* `tools/run_online_bridge.py`
* all `online_*.py` modules;
* `online_run.py`
* `online_records.py`
* configurations, schemas, manifests, and seed derivation;
* tests for the runner, formal guard, artifacts, and selection;
* the complete current notebook.

Known frozen authorities:

```text
protocol_version = swm-orw-1.0
protocol_sha256 = 44f83b0f39f0284501b2f8aebbc7d8f3436958d36204035dd3f70f836f5f5f21
encoder_param_sha256 = 00d67c46744d443a117fb5fd8ddbd2fef3b9430862a1b6ddb4f65bb5952409a4
```

Verify these values against the repository. Do not treat the old v0.1 `PREREGISTRATION.md` or `README.md` files as authorities.

## 4. Fix the formal entry point

Implement a real formal interface equivalent to:

```text
python tools/run_online_bridge.py formal \
  --arm v01_derived \
  --replicate 0 \
  --out-dir <new-directory> \
  --confirm <formal-token> \
  --protocol-sha256 <frozen-sha>
```

The `formal` subcommand must execute exactly one arm and one replicate.

Requirements:

* `--arm` must accept only registered arms.
* `--replicate` must accept only the five registered replicate indices.
* The replicate index must resolve its seeds from the registry; it must not be treated as an arbitrary seed.
* Do not expose flags that can change steps, batch size, streams, layouts, replay, validation, selection, geometry, loss, or predictor.
* `--out-dir` must be new and non-reusable.
* `guard_formal` must execute before any material formal effect.
* It must verify the protocol, protocol hash, registry, and registered configuration.
* It must use the real, frozen, verified encoder.
* It must call the canonical `run_one` path exactly once.
* It must emit logs, curves, metrics, the selected checkpoint, selection record, figures, hashes, timings, and exposure accounting.
* It must execute the existing validators before returning exit code 0.
* It must write an unambiguous completion marker only after all validation succeeds.
* It must not open confirmatory content.
* It must not consume smoke-test artifacts as scientific data.
* It must not produce aggregate comparisons between versions.

The single-job interface must remain available because it is the campaign’s executable and testable unit.

## 5. Implement a campaign orchestrator

Implement the orchestrator as tested repository code, preferably as a module and a runner subcommand. The notebook must remain a thin wrapper and must not contain the full recovery implementation.

The interface may be equivalent to:

```text
python tools/run_online_bridge.py campaign \
  --campaign-dir <stable-directory-on-drive> \
  --confirm <formal-token> \
  --protocol-sha256 <frozen-sha>
```

Use the final names that best fit the existing architecture, while preserving all properties below.

The orchestrator must:

* derive the two arms and five replicates from the registered configuration;
* verify that the resolved matrix contains exactly ten unique jobs;
* use the deterministic paired order specified above;
* execute each job through the same canonical formal path;
* continue automatically after each valid job;
* stop only on a failure, integrity violation, or interruption;
* request no confirmation between runs;
* never modify scientific parameters based on partial results;
* never apply early stopping to the campaign;
* never open or analyze confirmatory results.

Do not create a scientific campaign aggregate. The general campaign index may contain only:

* status;
* arm;
* replicate;
* attempt;
* paths;
* hashes;
* duration;
* memory usage;
* selected checkpoint;
* completeness validation;
* provenance.

It must not contain a shared score, shared loss, or v0.1-versus-v0.2 conclusion.

## 6. Durability and recovery

The campaign must use a stable directory derived from the protocol and the new executable commit. For example:

```text
{DRIVE_ROOT}/formal_campaign/
  swm-orw-1.0_{short-protocol-sha}_{short-runner-commit}/
```

It must contain a structure equivalent to:

```text
campaign_manifest.json
campaign_status.json
environment/
engineering_smoke/
  <runtime-id>/
formal/
  replicate-0/
    v01_derived/
      attempt-001_<timestamp>/
    v02_binocular/
      attempt-001_<timestamp>/
  replicate-1/
  ...
```

Recovery rules:

* The campaign directory must be reopenable.
* Individual attempt directories must never be overwritten or reused.
* A job is complete only if its `RUN_COMPLETE.json`, hashes, and artifacts pass the validators again.
* The existence of a directory alone is not sufficient.
* An incomplete, corrupted, or interrupted run must be preserved.
* When the campaign is reopened, that attempt must be marked `invalid_or_incomplete`.
* A new attempt must use a different directory and the same registered seed.
* Do not resume from a partial checkpoint.
* Complete and valid jobs must be skipped automatically.
* If all ten jobs are complete, the notebook must display the summary and perform no additional training.
* Running `Run all` again must not accidentally create a second campaign.
* Use atomic writes for manifests and status files.
* Implement a lock or lease with a heartbeat to prevent two concurrent processes from operating on the same campaign directory.
* A stale lock left by a disconnection must be detected and handled safely without deleting evidence.
* If a formal job fails, preserve all artifacts, update the campaign status, and stop all subsequent jobs. Do not adapt the experiment automatically to make it pass.

Do not implement mechanisms intended to circumvent Colab session limits. Recovery must rely on durable state, not session-persistence tricks.

## 7. Redesign the notebook

Update:

```text
notebooks/swm_online_random_walk_bridge_v1_colab.ipynb
```

Reduce the visible configuration to something equivalent to:

```python
RUN_MODE = "smoke_only"  # smoke_only | formal_campaign
FORMAL_CAMPAIGN_AUTHORIZED = False
DRIVE_ROOT = "/content/drive/MyDrive/SeedModel/online_random_walk_bridge_v1"
```

Remove the following from the ordinary user configuration:

```text
ARM
REPLICATE_ID
```

These do not belong to the smoke test and must not be selected manually for the campaign.

### `smoke_only` mode

It must:

* execute the real smoke test once;
* cover both arms;
* save it under a directory labeled with something equivalent to `both-arms`;
* display a summary for both arms;
* preserve the following label in all smoke-test artifacts:

```text
NON-SCIENTIFIC ENGINEERING SMOKE TEST — DO NOT AGGREGATE
```

It must not create directories falsely labeled with an arm or replicate.

### `formal_campaign` mode

Within a single `Run all`, it must automatically execute:

1. configuration;
2. Drive mounting;
3. repository cloning and checkout of the newly pinned commit;
4. dependency installation;
5. environment recording;
6. preflight verification;
7. a fresh smoke test covering both arms on the current GPU runtime;
8. smoke-test validation;
9. execution of all pending formal jobs;
10. individual validation after each job;
11. campaign summary.

Requirements:

* It must require `FORMAL_CAMPAIGN_AUTHORIZED is True`.
* It must require CUDA and must never silently fall back to CPU.
* The smoke test must run automatically before the campaign without asking the user to change modes or rerun cells.
* `GPU_SMOKE_OK` must be established internally.
* If the smoke test fails, no formal run may begin.
* It must not require any cell edits between replicates or arms.
* It must display stdout live while simultaneously writing it to Drive.
* It must update durable state immediately after each run.
* It must release resources between processes without altering scientific parameters.
* If Colab disconnects, a complete rerun of the notebook must discover the existing campaign and continue from the first incomplete job.
* It must revalidate apparently complete jobs before skipping them.
* It must use an independent process for every formal run to isolate memory and failures.
* The final cell must display a table containing all ten jobs and their statuses.

The notebook must remain:

* free of outputs;
* free of execution counts;
* free of widget state;
* limited to minimal Colab metadata;
* configured for GPU;
* free of credentials;
* free of `shell=True`;
* free of duplicated scientific logic;
* free of confirmatory-data access;
* free of the old formal-blocker text;
* free of the old commit pin;
* free of warnings claiming that it can execute only one arm and replicate.

## 8. Separation between smoke and formal execution

The automation must not mix the semantics of the two execution types.

| Aspect               | Smoke                        | Formal                                   |
| -------------------- | ---------------------------- | ---------------------------------------- |
| Manual arm selection | No                           | No; the campaign derives the matrix      |
| Replicate            | Non-scientific               | Registered replicates 0–4                |
| Arms                 | Both internally              | One job per arm                          |
| Aggregable data      | No                           | Only within the authorized framework     |
| Directory            | `engineering_smoke`          | `formal/replicate-N/arm/attempt-N`       |
| Reuse                | Never as a scientific result | Skipped only when complete and validated |
| Purpose              | Engineering                  | Experiment                               |

The smoke test must never appear as replicate 0 or inside the formal index.

## 9. Scientific invariants

Do not modify:

* protocol `swm-orw-1.0`;
* protocol SHA;
* geometry;
* bodies;
* eyes;
* encoder;
* predictor;
* losses;
* 1,000 optimizer updates;
* 256 streams;
* batch size 256;
* 32 training layouts;
* 8 streams per layout;
* 256,000 fresh transitions per run;
* zero replay;
* validation every 25 steps;
* the nine eligible checkpoints from steps 500–700;
* selection and tie-breaking rules;
* registered seeds;
* pairing of attempted commands;
* the confirmatory firewall;
* the absence of a shared competence coordinate.

This automation changes operations, not the experiment.

If you find a new scientific contradiction that prevents exact execution of the frozen protocol, stop and report it. Do not treat the current absence of a formal execution interface as a blocker: this task explicitly authorizes implementing that interface.

## 10. Mandatory tests

Add tests demonstrating, at minimum, the following.

### Formal runner

* rejection without confirmation;
* rejection with an incorrect protocol hash;
* rejection of an invalid arm;
* rejection of an invalid replicate;
* rejection of an existing or non-empty output directory;
* `guard_formal` executes before any effect;
* a valid formal command calls `run_one` exactly once;
* the replicate resolves the correct registered seeds;
* no other arms or replicates execute;
* no confirmatory content is opened;
* a fake encoder is not accepted in formal mode;
* formal artifacts contain no smoke-test records.

### Campaign

* the exact ten-job matrix;
* absence of duplicates;
* deterministic paired ordering;
* a complete and valid job is skipped;
* a directory without `RUN_COMPLETE.json` is not considered complete;
* a corrupted `RUN_COMPLETE.json` is rejected;
* an incomplete attempt is preserved;
* a retry creates a new attempt directory;
* no partial checkpoint is resumed;
* a failure prevents subsequent jobs from starting;
* a complete campaign does not execute again;
* incompatible commit, protocol, or encoder identities are not accepted as the same campaign;
* atomic status updates;
* prevention of two concurrent campaigns.

### Notebook

* valid `nbformat` schema;
* all Python cells compile;
* no outputs or execution counts;
* no secrets;
* no old commit pin;
* no old blocker text;
* no `ARM` or `REPLICATE_ID` user inputs;
* `smoke_only` creates no formal job;
* `formal_campaign` executes the smoke test before formal work;
* formal execution cannot begin without authorization;
* no manual pause exists between jobs;
* the campaign resumes from Drive;
* the summary contains ten jobs;
* no aggregate metrics are produced across versions.

Use test doubles and reduced configurations only inside tests. Do not execute the real encoder, GPU smoke test, or formal training during this task.

Run:

* the new focused tests;
* the existing bridge tests;
* a reasonable complete test suite;
* static notebook validation;
* `git diff --check`.

## 11. Commit strategy and reproducible pin

Avoid the circularity of a notebook attempting to pin the commit that contains the notebook itself.

Create two commits.

### Commit 1: executable implementation

It must contain:

* the fixed formal runner;
* the campaign orchestrator;
* auxiliary modules;
* tests;
* any strictly necessary technical documentation.

Example:

```text
feat: enable resumable formal bridge campaign
```

Record its full SHA as `RUNNER_COMMIT`.

After creating this commit, do not modify executable code again without creating a new `RUNNER_COMMIT`.

### Commit 2: notebook and documentation

Update the notebook with:

```text
REQUIRED_RUN_COMMIT = <full SHA of RUNNER_COMMIT>
```

The notebook opened by the user may belong to commit 2, but it must clone and execute exactly commit 1.

Also include a complete copy of this prompt using the existing `CLAUDE_CODE_*` naming convention and add only the minimal documentation pointer needed to locate the notebook.

Example:

```text
feat: automate Colab bridge campaign
```

Push directly to `origin/main` using a fast-forward push. Do not force-push.

## 12. Final report

Report:

* initial Git state;
* authorities inspected;
* contradictions found and how they were resolved;
* files created or modified;
* exact final formal interface;
* exact final campaign interface;
* resolved job matrix;
* execution-order policy;
* recovery policy;
* final Drive structure;
* behavior when encountering an incomplete run;
* behavior when encountering a complete campaign;
* lock handling;
* notebook cell structure;
* final visible configuration;
* actual smoke command;
* actual campaign command;
* full SHA of `RUNNER_COMMIT`;
* notebook commit SHA;
* SHA-256 of the updated notebook;
* tests executed and results;
* commits and push;
* final Git state.

Explicitly confirm:

* the formal execution blocker was removed;
* `ARM` and `REPLICATE_ID` are no longer configured manually;
* a single smoke test covers both arms;
* one authorization can launch all pending jobs;
* no pause exists between successful runs;
* the campaign can recover after a disconnection;
* complete runs are not repeated;
* partial runs are not silently resumed;
* no GPU smoke test was executed during this task;
* no formal run was executed;
* no confirmatory content was opened;
* no scientific decision was modified.

Then stop.
