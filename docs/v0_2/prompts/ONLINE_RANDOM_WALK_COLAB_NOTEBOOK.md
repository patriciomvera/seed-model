# Colab runner for the online random-walk bridge

**English reading edition · Historical authorization of 1 August 2026**

[Version index](README.md) · [Original authorization at a fixed revision](https://github.com/patriciomvera/seed-world-model/blob/631184a57cc6569309986cb3901582689aff86fb/docs/results/v0_02/CLAUDE_CODE_V0_2_ONLINE_RANDOM_WALK_COLAB_NOTEBOOK_PROMPT.md) · [Notebook](../../../notebooks/swm_online_random_walk_bridge_v1_colab.ipynb) · [Implementation plan](../../results/v0_02/V0_2_ONLINE_RANDOM_WALK_IMPLEMENTATION_PLAN.md)

This translation preserves the scope of the original request. The signed-off task covered
creating, statically checking and committing the notebook and adding section 14 to the
implementation plan. It did not authorize execution. No one opened Colab, ran the notebook,
started a formal run, inspected confirmatory data or changed a scientific decision under
this authorization.

Two findings from that work matter when reading the instructions below.

1. The supplied reference digest (`515fb03b…e3701`) did not match any committed version
   of `experiment/colab/swm_v01_predictor.ipynb` at the time. The file at the then-current
   revision had SHA-256 `5e19c406…ac196`. Only the operational patterns listed in the
   request served as examples.
2. The original pinned runner refused every formal run after the guard and accepted neither
   `--arm` nor `--replicate`. See section 14.4 of the implementation plan. The
   [later campaign record](../../results/v0_02/CLAUDE_CODE_V0_2_ONLINE_RANDOM_WALK_CAMPAIGN_PROMPT.md)
   documents the subsequent runner and its own permissions.

The original belongs to the `CLAUDE_CODE_*` provenance series. The earlier instructions for
[Stage B](../../results/v0_02/CLAUDE_CODE_STAGE_B_EXECUTION_PROMPT.md),
[Stage B v2](../../results/v0_02/CLAUDE_CODE_STAGE_B_FIRST_LOOK_V2_EXECUTION_PROMPT.md),
[adaptation efficiency](../../results/v0_02/CLAUDE_CODE_V0_2_ADAPTATION_EFFICIENCY_DOCS.md),
[bridge design](../../results/v0_02/CLAUDE_CODE_V0_2_ONLINE_RANDOM_WALK_DESIGN_PROMPT.md)
and [bridge freeze and implementation](../../results/v0_02/CLAUDE_CODE_V0_2_ONLINE_RANDOM_WALK_FREEZE_PROMPT.md)
remain frozen. The paths, access instructions and proposed run modes below
describe the August request. They do not authorize a new run.

The SHA-256 digest of the original file is `ebf50f86e1b70beebcd926734883711795b1428008656c53ebf6f23134ed62a4`.

---

## Translated request

Create a Google Colab notebook for the formal online bridge experiment comparing the
v0.1-derived and v0.2-binocular arms. Use the attached `swm_v01_predictor.ipynb` as an
operational reference for the following tasks.

- Authenticate with `GITHUB_TOKEN` stored in Colab secrets.
- Clone the repository securely and remove the token from the remote URL after cloning.
- Prepare dependencies and mount Google Drive.
- Create dated directories without overwriting previous work.
- Check Git, manifests, hashes and the encoder.
- Produce a final inventory of artifacts.

Verify the expected reference notebook SHA-256 before using it as a starting point.

`515fb03b6b766ca5a754a3aa2719d5ffe3f70912ec664c09e8bfe49de26e3701`

## 1. Scope

Build a clean, executable Colab notebook that can do the following.

1. Run the GPU engineering smoke test first.
2. Verify its technical results.
3. Allow a subsequent individual formal run for one arm and one replicate.
4. Write all results and records directly to Google Drive.
5. Prevent ordinary execution from accidentally starting all ten formal runs.
6. Keep confirmatory data closed and unevaluated.

Do not execute the notebook or any formal run during this task. Create the notebook,
check it statically, commit it and push it to `origin/main`.

## 2. Scientific and executable sources of authority

Before writing the notebook, inspect at least these sources.

- `docs/results/v0_02/V0_2_ONLINE_RANDOM_WALK_PROTOCOL.md`
- `v0_2/experiments/online_random_walk_bridge_v1/online_protocol_registry.json`
- The current implementation plan
- `docs/results/v0_02/V0_2_SCOPE.md`
- `tools/run_online_bridge.py`
- The `online_*.py` modules
- Bridge configurations and schemas
- Tests covering the runner, formal guard, artifacts, seeds, selection and smoke test
- The attached notebook

The known reference values are as follows.

| Item | Value |
| --- | --- |
| Protocol | `swm-orw-1.0` |
| Protocol SHA-256 | `44f83b0f39f0284501b2f8aebbc7d8f3436958d36204035dd3f70f836f5f5f21` |
| Validated implementation | Commit starting with `66f4e15` |
| Expected DINOv2-small `param_sha256` | `00d67c46744d443a117fb5fd8ddbd2fef3b9430862a1b6ddb4f65bb5952409a4` |

Resolve and record the full SHA for `66f4e15`. Confirm that it contains the runner and
frozen protocol. Clone and run exactly that commit. If executable evidence shows that
a later commit is needed to correct a material defect, stop and report it before
changing the pin.

Use existing interfaces and commands. Run `python tools/run_online_bridge.py --help`
and inspect the tests to determine the actual arguments. Do not invent flags or
duplicate the runner's logic in the notebook.

## 3. Reuse of the earlier notebook

Reuse these operational ideas.

- `REPO_DIR = "/content/seed-world-model"`
- Repository `https://github.com/patriciomvera/seed-world-model.git`
- The `GITHUB_TOKEN` secret
- Cloning without printing the token and then restoring the public remote URL
- Execution from the repository root
- A Drive mount at `/content/drive`
- A unique folder per run
- Explicit integrity checks and a final inventory of artifacts

Leave the earlier scientific logic out of this notebook. In particular, do not carry over
any of the following.

- The 280,000-transition replay or `N_PER_LAYOUT = 10000`
- Training for 100,000 steps, plateau detection or early stopping
- Historical manifests `a977...` and `e2b...`, or `freeze_commit="5b0961b"`
- The notebook's own DINOv2 class
- Historical training and validation generation or `TP.run_training`
- The locked v0.1 evaluation or visualization on a test layout
- `prediction_error_sequence.json`
- Any access to the test or confirmatory split

The earlier notebook serves only as an infrastructure reference.

## 4. File to create

Follow the repository's notebook directory convention. In the absence of a convention,
create `notebooks/swm_online_random_walk_bridge_v1_colab.ipynb`.

Commit a GPU notebook with minimal Colab metadata, short cells in execution order,
and enough headings and explanation to prevent human error. Remove outputs, execution
counts and inherited widget state. Keep secrets, tokens, credentials and authenticated
URLs out of all outputs and artifacts.

## 5. Notebook structure

### A. Introduction and limits

Explain that the experiment studies online self-motion in a static world. The two losses
are incommensurable. The arms share no common competence coordinate, so the notebook
must not aggregate their scores. Smoke data have no scientific standing. Confirmatory
content stays sealed. Never silently resume or repair a failed formal run.

### B. Central configuration

Use a single configuration cell, preferably with Colab parameters.

| Setting | Requirement |
| --- | --- |
| `RUN_MODE` | Default `"gpu_smoke"`. Allow only `"gpu_smoke"` and `"formal"`. |
| `FORMAL_AUTHORIZED` | Default `False` |
| `ARM` | `v01_derived` or `v02_binocular` |
| `REPLICATE_ID` | One of `[0,1,2,3,4]` |
| `PROTOCOL_VERSION` | `"swm-orw-1.0"` |
| `PROTOCOL_SHA256` | Frozen hash |
| `REQUIRED_RUN_COMMIT` | Full validated SHA |
| `DRIVE_ROOT` | Default `/content/drive/MyDrive/SeedModel/online_random_walk_bridge_v1` |

Each formal execution covers one arm and one replicate. Do not provide a button or cell
that automatically launches all five seeds for both arms.

### C. Google Drive

Mount Drive and create a unique directory with a structure equivalent to
`{DRIVE_ROOT}/{smoke|formal}/{timestamp}_{arm}_replicate-{id}_{short-commit}/`.

Use `exist_ok=False`. Never overwrite or reuse an earlier folder. Write all runner
outputs directly there, including logs, resolved configurations, manifests, complete
curves, fixed-exposure metrics, selection records, authorized checkpoints, hashes,
figures, timings, memory records and the final status or invalidation record.
Hugging Face caches may stay in `/content` as they are outside the scientific results.

### D. Cloning and Git integrity

Follow the earlier notebook's credential-handling procedure.

1. Retrieve `GITHUB_TOKEN` from `google.colab.userdata` without printing it.
2. Clone the repository, then immediately remove the token from the remote.
3. Fetch and check out the exact pinned formal commit with a detached HEAD.
4. Verify the full SHA and a clean working tree.
5. Record the commit, public remote and timestamp.

If `REPO_DIR` exists, first verify that it is the correct repository. Preserve local
work. Stop with a clear message on unexpected state. Do not commit or push from Colab.

### E. Dependencies and GPU

Use the repository's declared dependencies. Install only what Colab needs. Avoid
arbitrary upgrades of Torch, CUDA or Transformers. Record the Python version, platform,
`pip freeze`, Torch, CUDA, GPU name, `nvidia-smi`, GPU memory, NumPy, Transformers
and Git commit on Drive.

Stop if `torch.cuda.is_available()` is false. Do not fall back silently to the CPU.

### F. Preflight checks

Before a smoke test or formal run, verify the exact commit, protocol and SHA-256,
protocol registry, resolved configuration, real encoder, encoder `param_sha256`,
frozen parameters, batch encoder equivalence on the current GPU stack, active CUDA,
fresh output directory, availability of the formal guard and sealed confirmatory data.

Call the existing verification functions. Do not build parallel validators inside
the notebook.

### G. GPU smoke test

Default to `gpu_smoke`. Run the real DINOv2 smoke test through the existing entry point.
Write artifacts to `RUN_DIR/smoke/`.

Check the real encoder and its hash, GPU batch equivalence, finite losses and gradients,
both entry points, persistent streams, matched attempted commands, point-versus-disc
divergence, accounting without replay, selection, figures, timings and memory.

Keep this label on all smoke output.

`NON-SCIENTIFIC ENGINEERING SMOKE TEST — DO NOT AGGREGATE`

A passing check should set a session variable such as `GPU_SMOKE_OK = True`. The formal
cell must refuse execution unless the smoke test passed in the current runtime.
Do not compare predictive performance between arms using smoke data.

### H. Formal run

Require all of the following at the same time.

- `RUN_MODE == "formal"` and `FORMAL_AUTHORIZED is True`
- A passing GPU smoke test in this runtime
- A valid arm and replicate
- The correct commit and protocol hash
- The runner's explicit formal flag
- The frozen hash supplied to the formal guard

Build the command from an argument list and execute it with `subprocess` without
`shell=True`. Stream stdout live and log it to Drive simultaneously. Also save a
sanitized copy of the command without credentials.

Only the arm and replicate may be selected in the notebook. The frozen configuration
supplies all other settings. Preserve 1,000 optimizer updates, 256 streams, a batch
size of 256, 32 training layouts, eight streams per layout, 256,000 fresh transitions,
zero replay, validation every 25 steps, post-run selection, tie-breaking rules, arm
configuration and registered seeds.

### I. Failures and durability

Write `run_status.json` with status `running` at startup.

On failure, record the timestamp, exit code, stage, error, traceback or log, and status
`invalid_or_incomplete`. Do not create `RUN_COMPLETE.json`, resume the run, reset
streams or reuse the directory. A new attempt requires a new `RUN_DIR`.

After the run, use the existing validators to check artifacts, hashes, exposure and
the selection record. Only then create `RUN_COMPLETE.json`.

### J. Final summary

Display the exact Drive path, arm, replicate, mode, commit, protocol and hash, encoder
hash, status, optimizer steps, examples presented, generated and distinct transitions,
replay ratio, selected checkpoint, boundary censoring, duration, peak host and GPU
memory, and the list of figures and artifacts.

The final cell may show runner-generated figures and metrics for that arm. Do not
construct a shared loss curve or an aggregate v0.1/v0.2 score. Explicitly confirm
that no confirmatory payload was opened.

## 6. Preserve the scientific infrastructure

Keep the protocol, arms, geometry, movement, encoder, predictor, loss, metrics,
selection, seed derivation, layouts, streams, validation and formal guard unchanged.

If the notebook reveals a material contradiction between the protocol, configuration
and runner, stop and report it. Do not repair it or change a scientific decision as
part of this notebook task.

## 7. Local validation

Before committing, inspect the full notebook, validate its schema with `nbformat` and
compile or statically validate every Python cell. Check that the notebook meets all
of these conditions.

- It contains no outputs, execution counts or secrets.
- Historical v0.1 hashes do not serve as authority.
- It contains no replay, plateau or early-stopping logic.
- It leaves test and confirmatory data closed.
- Smoke mode is the default. Formal mode requires explicit authorization.
- No ordinary cell can launch all ten runs.

Run the focused tests for the online runner, formal guard, hashes and artifacts.
Run `git diff --check`. Do not execute Colab, the GPU smoke test or formal training
during this task.

## 8. Documentation, commit and push

Save a copy of this request under the existing `CLAUDE_CODE_*` convention. Update
only the index or minimal documentation needed to locate the notebook. Keep the
protocol closed and avoid starting a new design phase.

An example of a focused commit message is `feat: add Colab runner for online bridge`.
Push directly to `origin/main` without force.

## 9. Final report

Report the initial state, authoritative files inspected, reference notebook SHA,
new notebook path and SHA-256, pinned execution commit, verified protocol and hash,
expected encoder hash, Drive path, exact cell structure, actual smoke and formal
commands, safeguards against accidental execution, failure handling, artifacts
destined for Drive, validations, tests and results, files created or changed,
commit, push and final Git state.

Explicitly confirm that no formal run or notebook was executed, no confirmatory
data were opened and no scientific decision was changed. Then stop.
