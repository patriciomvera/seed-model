"""Build the Phase 3-F innate-foraging closure Colab notebook.

Kept as a script so the notebook is generated deterministically, with no execution outputs
and no execution counts, and so a reviewer can read the cell sources as ordinary Python
rather than as escaped JSON. Run it from the repository root:

    python notebooks/_nb_build_phase3f_closure.py

It writes ``notebooks/swm_phase3f_innate_foraging_v0_2_colab.ipynb`` and nothing else.
"""

from __future__ import annotations

import json
import os

REQUIRED_RUN_COMMIT = "11e52559703f82a46c7f9bde8d6878cead570b49"
CAMPAIGN_ID = "swm-p3f-0.4-innate-foraging-colab-closure-v1"
SPECIFICATION_SHA256 = "4473409d444d2d8776fdb0632f3760291456c73d142e3aa24ab1fbef4113fc41"
SEED_REGISTRY_SHA256 = "c0d60f865ab8cb7f7b7145fc6dc73e8da155d4e309af96fe6300e71c9bd1d48f"
FROZEN_CONFIG_SHA256 = "bea1c7b7f8197084d421e8570d901ed4460ac7e5717867210f7167505c4f062e"
INSTINCT_MANIFEST_SHA256 = "903942e9c7c833d3d5b8404e5b81fb074da3fe3d182f3db4e18ae28d67d394ec"
SETTINGS_SHA256 = "5c4275b15f591d77843f4d7cd385e592d85c9c3a61e7ca995fafdf0ce9177c97"
ENCODER_PARAM_SHA256 = "00d67c46744d443a117fb5fd8ddbd2fef3b9430862a1b6ddb4f65bb5952409a4"
REPLAY_SCHEMA_VERSION = "swm-p3f-replay-1.0"
DRIVE_ROOT = "/content/drive/MyDrive/SeedModel/phase3f_innate_foraging_v0_2"

CELLS: list = []


def md(text: str) -> None:
    CELLS.append({"cell_type": "markdown", "metadata": {},
                  "source": text.strip("\n").split("\n")})


def code(text: str) -> None:
    CELLS.append({"cell_type": "code", "metadata": {}, "execution_count": None,
                  "outputs": [], "source": text.strip("\n").split("\n")})


# --------------------------------------------------------------------------- 1
md(f"""
# Seed Model v0.2 — Phase 3-F innate-foraging **closure campaign** (Colab runner)

Campaign `{CAMPAIGN_ID}` · specification `{SPECIFICATION_SHA256[:16]}…`
Pinned commit `{REQUIRED_RUN_COMMIT}`

This notebook is a **thin operational wrapper**. It mounts Drive, clones the repository at one
pinned commit, requires a GPU, verifies identities, and then calls the repository's runner.
Every scientific decision — the seed matrix, the eight bouts per replicate, the closure
criteria, the three-of-five support threshold, the metrics, the replay construction and the
aggregation — lives in `seed_world/phase3f_innate_closure.py` and
`seed_world/phase3f_replay.py`. **Nothing scientific is configurable here.**

## The campaign matrix

| | |
|---|---|
| Replicates | `0, 1, 2, 3, 4` — five, registered in advance |
| Bouts per replicate | 8 |
| Total bouts | 40 |
| Process isolation | one process per replicate |
| Encoder | the real frozen DINOv2-small, hash-guarded at load |
| Organism | the existing innate-foraging organism |
| Food contract | the existing continuing-life contract (`HORIZON` or `STARVED`) |

Replicate 0 reuses the registered local bundle, so it reproduces the committed local probe's
behaviour and the campaign carries its own reproduction check. Replicates 1–4 are derived from
a namespaced SHA-256 of the campaign identity, fixed and committed before execution. There is
**no seed flag anywhere in this notebook or in the runner** — the runner takes a replicate
*index* and reads the seed from the committed registry.

## Instinct is not learning

Every directed behaviour this campaign can produce — exploring, investigating a compact
discontinuity, orienting toward it, turning away from an extended surface, briefly persisting
after it disappears — is **hard-coded instinct**, declared in `INSTINCT_MANIFEST` and entered
in the Emergence Ledger as **not claimable**. The predictor and integrator keep learning
perceptual dynamics, and **no learned value, predictor score or memory may replace the action
the survival ROM chose**. The one-slot food-memory condition is **not** enabled.

## Observer data is not agent input

The replay files carry world coordinates, true source positions and true distances so a
browser can draw the scene. Every one of those is labelled `observer_only`, is recorded
*after* each transition has fully resolved, and cannot reach the organism: its decision
function accepts only `rng`, `energy`, `ray_profiles` and `state`, and there is no fifth
parameter. A test in the repository proves that recording changes neither behaviour nor
learner state, bit for bit.

## What may be concluded

> The registered survival ROM did or did not produce persistent and coherent food-seeking
> behavior across the five predeclared organisms under the Phase 3-F closure campaign.

**Not** claimed: learned food recognition, general foraging competence, cognition,
understanding, AGI, or any population-level statement beyond these five organisms.

## How to run

1. Runtime → Change runtime type → **GPU**.
2. Add `GITHUB_TOKEN` under Colab **Secrets** (key icon), with notebook access enabled.
3. `Run all`. The default mode **verifies and prepares only** — it runs no campaign.
4. To execute the campaign, set `RUN_MODE = "closure_campaign"` **and**
   `CLOSURE_CAMPAIGN_AUTHORIZED = True` in cell 2, then `Run all` again.

If the runtime disconnects, just `Run all` again: completed replicates are revalidated and
skipped, and the campaign continues from the first incomplete one. That is a technical
resumption, not a new scientific draw.

Contract: `docs/V0_2_PHASE_3F_INNATE_FORAGING_COLAB_CLOSURE.md`. This notebook never commits,
never pushes, and never modifies `simbionte.org`.
""")

# --------------------------------------------------------------------------- 2
md("## 1. Run configuration")

code(f'''
# @title Run configuration {{ display-mode: "form" }}

RUN_MODE = "verify_only"  # @param ["verify_only", "closure_campaign"]
CLOSURE_CAMPAIGN_AUTHORIZED = False  # @param {{type:"boolean"}}
DRIVE_ROOT = "{DRIVE_ROOT}"  # @param {{type:"string"}}

# --- Frozen authorities. Do not edit: every one is checked against the clone. --------
CAMPAIGN_ID = "{CAMPAIGN_ID}"
SPECIFICATION_SHA256 = "{SPECIFICATION_SHA256}"
SEED_REGISTRY_SHA256 = "{SEED_REGISTRY_SHA256}"
FROZEN_CONFIG_SHA256 = "{FROZEN_CONFIG_SHA256}"
INSTINCT_MANIFEST_SHA256 = "{INSTINCT_MANIFEST_SHA256}"
SETTINGS_SHA256 = "{SETTINGS_SHA256}"
EXPECTED_ENCODER_PARAM_SHA256 = "{ENCODER_PARAM_SHA256}"
REPLAY_SCHEMA_VERSION = "{REPLAY_SCHEMA_VERSION}"
REQUIRED_RUN_COMMIT = "{REQUIRED_RUN_COMMIT}"

REPO_DIR = "/content/seed-world-model"
REPO_PUBLIC_URL = "https://github.com/patriciomvera/seed-world-model.git"
V0_2_DIR = REPO_DIR + "/v0_2"
RUNNER = "tools/run_phase_3f_innate_closure.py"

VALID_MODES = ("verify_only", "closure_campaign")
if RUN_MODE not in VALID_MODES:
    raise ValueError(f"RUN_MODE must be one of {{VALID_MODES}}, got {{RUN_MODE!r}}")

# There is deliberately no seed, organism, food, physics or behavioural parameter here.
# Set by the preflight cell, in THIS runtime. The campaign refuses without it.
PREFLIGHT_OK = False

print("mode                :", RUN_MODE)
print("campaign authorized :", CLOSURE_CAMPAIGN_AUTHORIZED)
print("campaign            :", CAMPAIGN_ID)
print("specification       :", SPECIFICATION_SHA256[:16] + "...")
print("pinned commit       :", REQUIRED_RUN_COMMIT)
print("drive root          :", DRIVE_ROOT)
if RUN_MODE == "closure_campaign" and not CLOSURE_CAMPAIGN_AUTHORIZED:
    print("\\nNOTE: RUN_MODE is 'closure_campaign' but CLOSURE_CAMPAIGN_AUTHORIZED is False"
          "\\n      -> the campaign cell will refuse. This is the intended default.")
''')

# --------------------------------------------------------------------------- 3
md("""
## 2. Google Drive

The campaign directory is **stable and reopenable** — that is what makes the campaign
resumable. Environment records and session logs are written to a per-runtime directory kept
**separate from the scientific artifacts**.
""")

code('''
import datetime
import json
import os

from google.colab import drive

drive.mount("/content/drive")


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


RUNTIME_ID = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H%M%SZ")

# Identity + specification prefix + pinned-commit prefix: a campaign directory can never be
# silently reused across a different specification or a different runner commit.
CAMPAIGN_DIR = os.path.join(
    DRIVE_ROOT, "closure_campaign",
    f"{CAMPAIGN_ID}_{SPECIFICATION_SHA256[:8]}_{REQUIRED_RUN_COMMIT[:7]}",
)
ENV_DIR = os.path.join(DRIVE_ROOT, "environment", RUNTIME_ID)

os.makedirs(CAMPAIGN_DIR, exist_ok=True)      # stable and reopenable, by design
os.makedirs(ENV_DIR, exist_ok=False)          # this runtime's records: always fresh


def write_json(path, obj):
    """Deterministic, LF-terminated JSON straight to Drive."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\\n") as fh:
        json.dump(obj, fh, indent=1, sort_keys=True)
        fh.write("\\n")
    return path


SESSION_LOG = os.path.join(ENV_DIR, "session.log")


def session_note(**fields):
    fields.setdefault("at", utc_now())
    with open(SESSION_LOG, "a", encoding="utf-8", newline="\\n") as fh:
        fh.write(json.dumps(fields, sort_keys=True) + "\\n")


session_note(stage="drive_mounted", runtime_id=RUNTIME_ID, mode=RUN_MODE)

print("campaign dir :", CAMPAIGN_DIR, "(stable; resumed across runtimes)")
print("environment  :", ENV_DIR, "(this runtime only; not a scientific artifact)")
''')

# --------------------------------------------------------------------------- 4
md("""
## 3. Repository, pinned at the implementation commit

The token is read from Colab Secrets, is **never printed and never written to Drive**, and is
removed from the remote URL immediately after the clone or fetch. The checkout is **detached**
at `REQUIRED_RUN_COMMIT`; the notebook depends on no branch name and never commits or pushes.
""")

code('''
import subprocess
import sys

from google.colab import userdata


def git(*args, cwd=REPO_DIR, check=True):
    """Run a git command and return stripped stdout. Never echoes credentials."""
    res = subprocess.run(["git", *args], cwd=cwd, text=True,
                         capture_output=True, check=False)
    if check and res.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed:\\n{res.stderr.strip()}")
    return res.stdout.strip()


_token = userdata.get("GITHUB_TOKEN")
if not _token:
    raise RuntimeError("GITHUB_TOKEN not found in Colab secrets (Secrets -> GITHUB_TOKEN).")
_auth_url = f"https://patriciomvera:{_token}@github.com/patriciomvera/seed-world-model.git"

try:
    if os.path.isdir(os.path.join(REPO_DIR, ".git")):
        existing = git("remote", "get-url", "origin")
        if "patriciomvera/seed-world-model" not in existing:
            raise RuntimeError(
                f"{REPO_DIR} exists but is not this repository (remote={existing!r}). "
                "Refusing to touch it. Remove or rename it manually and re-run.")
        print("Reusing the existing clone; fetching the pinned commit...")
        git("remote", "set-url", "origin", _auth_url)
        git("fetch", "origin", REQUIRED_RUN_COMMIT)
    elif os.path.exists(REPO_DIR):
        raise RuntimeError(
            f"{REPO_DIR} exists and is not a git repository. Refusing to delete it. "
            "Remove or rename it manually and re-run.")
    else:
        print("Cloning repository...")
        res = subprocess.run(["git", "clone", "--no-checkout", _auth_url, REPO_DIR],
                             text=True, capture_output=True, check=False)
        if res.returncode != 0:
            raise RuntimeError("git clone failed (stderr suppressed to protect the token).")
        git("fetch", "origin", REQUIRED_RUN_COMMIT)
finally:
    if os.path.isdir(os.path.join(REPO_DIR, ".git")):
        git("remote", "set-url", "origin", REPO_PUBLIC_URL, check=False)
    del _token, _auth_url

git("checkout", "--detach", REQUIRED_RUN_COMMIT)

head = git("rev-parse", "HEAD")
if head != REQUIRED_RUN_COMMIT:
    raise RuntimeError(f"HEAD is {head}, expected {REQUIRED_RUN_COMMIT}")
dirty = git("status", "--porcelain")
if dirty:
    raise RuntimeError(f"working tree is not clean after checkout:\\n{dirty}")
remote_now = git("remote", "get-url", "origin")
if "@" in remote_now:
    raise RuntimeError("the remote still carries credentials; refusing to continue.")

GIT_RECORD = {"repo_dir": REPO_DIR, "remote": remote_now, "head_commit": head,
              "required_run_commit": REQUIRED_RUN_COMMIT,
              "head_matches_pin": head == REQUIRED_RUN_COMMIT,
              "working_tree_clean": not dirty, "detached_head": True,
              "depends_on_branch_name": False,
              "checked_out_at": utc_now(),
              "note": "read-only checkout; this notebook never commits or pushes"}
write_json(os.path.join(ENV_DIR, "git_record.json"), GIT_RECORD)

if V0_2_DIR not in sys.path:
    sys.path.insert(0, V0_2_DIR)
for _m in [m for m in list(sys.modules) if m == "seed_world" or m.startswith("seed_world.")]:
    del sys.modules[_m]

print("remote :", remote_now)
print("HEAD   :", head, "(detached, clean)")
session_note(stage="repository_pinned", head_commit=head)
''')

# --------------------------------------------------------------------------- 5
md("""
## 4. Dependencies, GPU, and the environment record

A GPU is **required**. This notebook never silently falls back to CPU: the campaign takes
long enough that a silent CPU fallback would look like a hang, and a run that quietly changed
its compute substrate is not the run that was registered.
""")

code('''
import importlib
import platform

for _mod, _pkg in (("transformers", "transformers"), ("PIL", "pillow"),
                   ("matplotlib", "matplotlib")):
    try:
        importlib.import_module(_mod)
    except ImportError:
        print(f"installing missing dependency: {_pkg}")
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", _pkg], check=True)

import numpy as np
import torch
import transformers

if not torch.cuda.is_available():
    session_note(stage="gpu_check", state="invalid_or_incomplete",
                 error="torch.cuda.is_available() is False")
    raise RuntimeError(
        "No GPU available. Runtime -> Change runtime type -> GPU. "
        "This notebook must not fall back to CPU.")

_props = torch.cuda.get_device_properties(0)
_nvsmi = subprocess.run(["nvidia-smi"], text=True, capture_output=True, check=False).stdout
_freeze = subprocess.run([sys.executable, "-m", "pip", "freeze"], text=True,
                         capture_output=True, check=False).stdout
for _name, _text in (("pip_freeze.txt", _freeze), ("nvidia_smi.txt", _nvsmi)):
    with open(os.path.join(ENV_DIR, _name), "w", encoding="utf-8", newline="\\n") as fh:
        fh.write(_text)

ENVIRONMENT = {
    "python_version": sys.version.split()[0], "platform": platform.platform(),
    "machine": platform.machine(), "cpu_count": os.cpu_count(),
    "torch_version": torch.__version__, "torch_cuda_version": torch.version.cuda,
    "cudnn_version": torch.backends.cudnn.version(), "cuda_available": True,
    "gpu_name": torch.cuda.get_device_name(0),
    "gpu_total_memory_bytes": int(_props.total_memory),
    "gpu_capability": f"{_props.major}.{_props.minor}",
    "numpy_version": np.__version__, "transformers_version": transformers.__version__,
    "git_commit": GIT_RECORD["head_commit"], "runtime_id": RUNTIME_ID,
    "campaign_id": CAMPAIGN_ID, "recorded_at": utc_now(),
}
write_json(os.path.join(ENV_DIR, "environment.json"), ENVIRONMENT)

print("GPU     :", ENVIRONMENT["gpu_name"], f"({_props.total_memory / 1e9:.1f} GB)")
print("torch   :", torch.__version__, "| CUDA", torch.version.cuda)
print("numpy   :", np.__version__, "| transformers", transformers.__version__)
session_note(stage="environment_recorded", gpu=ENVIRONMENT["gpu_name"])
''')

# --------------------------------------------------------------------------- 6
md("""
## 5. Verification — identities, seed registry, and the encoder

Everything the campaign depends on is checked **before** anything runs: the pinned commit, a
clean tree, the specification hash, the seed registry hash, the frozen configuration hash, the
settings hash, the instinct manifest, the replay schema version, and the frozen encoder's
committed `param_sha256`.
""")

code('''
import shlex
import time

from seed_world import phase3f_energy_config as CFG
from seed_world import phase3f_innate as INN
from seed_world import phase3f_innate_closure as CL
from seed_world import phase3f_instinct as INST
from seed_world import phase3f_replay as RP

CHECKS = {
    "head_is_pinned_commit": GIT_RECORD["head_commit"] == REQUIRED_RUN_COMMIT,
    "working_tree_clean": GIT_RECORD["working_tree_clean"],
    "campaign_id": CL.CLOSURE_CAMPAIGN_ID == CAMPAIGN_ID,
    "specification_sha256": CL.specification_sha256() == SPECIFICATION_SHA256,
    "seed_registry_sha256": CL.seed_registry_sha256() == SEED_REGISTRY_SHA256,
    "frozen_configuration_sha256":
        CL.frozen_configuration_sha256() == FROZEN_CONFIG_SHA256,
    "settings_sha256": CFG.settings_sha256() == SETTINGS_SHA256,
    "instinct_manifest_sha256": INST.manifest_hash() == INSTINCT_MANIFEST_SHA256,
    "instinct_policy_source":
        INST.POLICY_SOURCE == "phase3f_instinct.survival_rom_v0_2",
    "replay_schema_version": RP.REPLAY_SCHEMA_VERSION == REPLAY_SCHEMA_VERSION,
    "matrix_is_five_by_eight":
        (CL.N_REPLICATES, CL.BOUTS_PER_REPLICATE, CL.TOTAL_BOUTS) == (5, 8, 40),
    "food_memory_condition_disabled":
        CL.frozen_configuration()["food_memory_condition_enabled"] is False,
    "no_parameter_drift":
        CL.assert_no_parameter_drift(CL.frozen_configuration())["drift"] is False,
}

# The frozen encoder verifies its own committed param_sha256 at load, before any inference.
from seed_world.encoder import COMMITTED_ENCODER_PARAM_SHA256, DINOv2Encoder
from seed_world.phase3f_perception import Phase3FEncoder

CHECKS["encoder_committed_hash_matches_notebook"] = \\
    COMMITTED_ENCODER_PARAM_SHA256 == EXPECTED_ENCODER_PARAM_SHA256
_enc = Phase3FEncoder(DINOv2Encoder())
CHECKS["encoder_loaded_and_verified"] = True

FAILED = sorted(k for k, v in CHECKS.items() if not v)
VERIFICATION = {"checks": CHECKS, "failed": FAILED, "all_passed": not FAILED,
                "encoder_param_sha256": COMMITTED_ENCODER_PARAM_SHA256,
                "seed_bundles": [b.as_record() for b in CL.SEED_REGISTRY],
                "closure_criteria": list(CL.CLOSURE_CRITERIA),
                "min_replicates_meeting_closure": CL.MIN_REPLICATES_MEETING_CLOSURE,
                "verified_at": utc_now()}
write_json(os.path.join(ENV_DIR, "verification.json"), VERIFICATION)

for _k, _v in CHECKS.items():
    print(f"  {'OK  ' if _v else 'FAIL'} {_k}")
if FAILED:
    raise RuntimeError(f"verification failed: {FAILED}")

print("\\nseed matrix (from the committed registry; the notebook selects nothing):")
for _b in CL.SEED_REGISTRY:
    print(f"  replicate {_b.replicate}: world={_b.world_seed} model={_b.model_seed} "
          f"({_b.origin})")
session_note(stage="verified", all_passed=True)
''')

# --------------------------------------------------------------------------- 7
md("""
## 6. Engineering preflight

A small plumbing check on the **fixture** encoder, in a throwaway directory. It is
deliberately *not* a separate scientific organism: it uses the labelled fixture encoder, runs
one bout, and its output is discarded. It exists to catch a broken runtime before a
long campaign starts, not to produce a result.
""")

code('''
from seed_world import phase3f_energy_agent as AG
from seed_world import phase3f_energy_episodes as EP
from seed_world import phase3f_roles as RL
from seed_world.pipeline import renderer_for_world

sys.path.insert(0, os.path.join(V0_2_DIR, "tests"))
from fake_encoder import FakeEncoder  # labelled substitute; never a scientific result

_bank = [b for b in RL.build_bank() if b.role == CFG.ROLE_TRAINING][:1]
_env = EP.build_environment(_bank[0].world, _bank[0].layout_id,
                            world_seed=CL.bundle_for(0).world_seed)
_cache = {}


def _renderer_for(world):
    if id(world) not in _cache:
        _cache[id(world)] = renderer_for_world(world)
    return _cache[id(world)]


_rec = RP.ReplayRecorder(replicate=0, bout=0, campaign_id=CAMPAIGN_ID)
_agent = AG.build_agent(INN.INNATE_CONDITION, CL.bundle_for(0).model_seed)
_t0 = time.time()
_trace = INN.run_innate_episode(_agent, _env, encoder=FakeEncoder(),
                                renderer_for=_renderer_for, role=INN.INNATE_ROLE,
                                episode=0, learning=True, record_kind="test",
                                recorder=_rec)
_movement = _rec.movement_record(provenance={"preflight": True})
_report = RP.validate_movement(_movement, expect_transitions=_trace.n_transitions)

PREFLIGHT = {"engineering_only": True, "encoder": "fixture substitute, NOT the frozen one",
             "not_a_scientific_organism": True, "discarded": True,
             "n_transitions": _trace.n_transitions, "outcome": _trace.outcome,
             "modes": dict(_trace.mode_counts),
             "replay_steps": _report["n_steps"], "replay_browser_safe": True,
             "seconds": round(time.time() - _t0, 2)}
write_json(os.path.join(ENV_DIR, "preflight.json"), PREFLIGHT)
PREFLIGHT_OK = True

print(json.dumps(PREFLIGHT, indent=1, sort_keys=True))
print("\\nPreflight is engineering only. Its output is discarded and is never a result.")
session_note(stage="preflight_ok", seconds=PREFLIGHT["seconds"])
''')

# --------------------------------------------------------------------------- 8
md("""
## 7. The closure campaign — every pending registered replicate, no pauses

The runner derives the five-job matrix from the committed registry, launches **one process per
replicate**, revalidates and skips completed jobs, preserves failed ones, and stops at the
first invalid job. **The notebook selects no seed and no replicate.**

If this cell is interrupted, run the notebook again: completed replicates are skipped and the
campaign continues from the first incomplete one, retrying it under the identical registered
seed in a new append-only attempt directory.
""")

code('''
CAMPAIGN_REFUSALS = []
if RUN_MODE != "closure_campaign":
    CAMPAIGN_REFUSALS.append(f"RUN_MODE is {RUN_MODE!r}, not 'closure_campaign'")
if not CLOSURE_CAMPAIGN_AUTHORIZED:
    CAMPAIGN_REFUSALS.append("CLOSURE_CAMPAIGN_AUTHORIZED is False")
if not globals().get("PREFLIGHT_OK", False):
    CAMPAIGN_REFUSALS.append("the engineering preflight did not pass in this runtime")
if GIT_RECORD["head_commit"] != REQUIRED_RUN_COMMIT:
    CAMPAIGN_REFUSALS.append("HEAD is not the pinned implementation commit")
if CL.specification_sha256() != SPECIFICATION_SHA256:
    CAMPAIGN_REFUSALS.append("the registered specification hash differs from the frozen one")

CAMPAIGN_EXIT = None
if CAMPAIGN_REFUSALS:
    print("CLOSURE CAMPAIGN NOT STARTED:")
    for _r in CAMPAIGN_REFUSALS:
        print("  -", _r)
    print("\\nThis is the intended default in verify_only mode. Nothing was executed.")
    print("\\nCurrent status of the registered matrix:")
    print(json.dumps(CL.campaign_status(CAMPAIGN_DIR), indent=1, sort_keys=True))
else:
    CAMPAIGN_CMD = [sys.executable, RUNNER, "campaign",
                    "--campaign-dir", CAMPAIGN_DIR, "--encoder", "real"]
    CAMPAIGN_LOG = os.path.join(ENV_DIR, "campaign_stdout.log")
    write_json(os.path.join(ENV_DIR, "campaign_command.json"),
               {"argv": CAMPAIGN_CMD, "cwd": V0_2_DIR,
                "sanitized": " ".join(shlex.quote(a) for a in CAMPAIGN_CMD),
                "contains_credentials": False,
                "note": ("the runner derives the five-job matrix from the committed seed "
                         "registry; the notebook selects no seed and no replicate")})

    print("$", " ".join(shlex.quote(a) for a in CAMPAIGN_CMD))
    print("cwd:", V0_2_DIR, "\\n")
    session_note(stage="campaign_started", campaign_dir=CAMPAIGN_DIR)

    _t0 = time.time()
    with open(CAMPAIGN_LOG, "w", encoding="utf-8", newline="\\n") as _log:
        _proc = subprocess.Popen(CAMPAIGN_CMD, cwd=V0_2_DIR, stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, text=True, bufsize=1)
        for _line in _proc.stdout:
            print(_line, end="")
            _log.write(_line)
            _log.flush()
        _proc.wait()
    CAMPAIGN_EXIT = _proc.returncode
    CAMPAIGN_SECONDS = round(time.time() - _t0, 2)
    print(f"\\ncampaign exit code {CAMPAIGN_EXIT} after {CAMPAIGN_SECONDS}s")
    session_note(stage="campaign_finished", exit_code=CAMPAIGN_EXIT,
                 seconds=CAMPAIGN_SECONDS)
    if CAMPAIGN_EXIT != 0:
        print("\\nThe campaign stopped. Every artifact is preserved; nothing was resumed,")
        print("reset, or repaired. Re-running this notebook will revalidate the completed")
        print("replicates, skip them, and retry the first incomplete one in a NEW attempt")
        print("directory under the same registered seed.")
''')

# --------------------------------------------------------------------------- 9
md("""
## 8. Validate the complete campaign

Revalidates all five completed attempts: every artifact hash, every recorded seed against the
registry, the specification hash, the frozen configuration, and every hard validity
requirement. This refuses while any registered replicate is still incomplete.
""")

code('''
CAMPAIGN_STATUS = CL.campaign_status(CAMPAIGN_DIR)
print(json.dumps(CAMPAIGN_STATUS, indent=1, sort_keys=True))

VALIDATION = None
if CAMPAIGN_STATUS["n_complete"] != CL.N_REPLICATES:
    print(f"\\n{CAMPAIGN_STATUS['n_pending']} registered replicate(s) still pending; "
          "validation and aggregation are deferred until all five are complete and valid.")
else:
    VALIDATION = CL.validate_campaign(CAMPAIGN_DIR)
    print("\\nvalidation sha256 :", VALIDATION["manifest_sha256"])
    print("all valid         :", VALIDATION["content"]["all_valid"])
    for _row in VALIDATION["content"]["jobs"]:
        print(f"  {_row['job_id']}: attempt {_row['attempt']:03d}, "
              f"seed registered={_row['seed_bundle_registered']}, "
              f"artifacts revalidated={_row['artifacts_revalidated']}, "
              f"replay bouts={_row['n_replay_bouts']}")
    session_note(stage="validated", sha256=VALIDATION["manifest_sha256"])
''')

# --------------------------------------------------------------------------- 10
md("""
## 9. Aggregate — replicate and bout units, never transitions

Support requires **at least three of five** replicates to satisfy **all five** registered
closure criteria. Repeated feeding, starvation, collisions and avoidance are reported as
descriptive outcomes and are **not** gates.
""")

code('''
SUMMARY = None
if VALIDATION is not None:
    SUMMARY = CL.summarize_campaign(CAMPAIGN_DIR)
    _c = SUMMARY["content"]
    print("summary sha256 :", SUMMARY["manifest_sha256"])
    print("unit           :", _c["unit_of_analysis"])
    print("\\ntotals:", json.dumps(_c["totals"], indent=1, sort_keys=True))
    print("\\nclosure:", json.dumps(_c["closure"], indent=1, sort_keys=True))
    print("\\ndescriptive only (NOT gates):",
          json.dumps(_c["descriptive_only"], indent=1, sort_keys=True))
    print("\\nreplicate 0 reproduces the committed local run:",
          _c["reference_replicate"].get("reproduces_committed_local_run"))
    print("\\nCONCLUSION:", _c["conclusion_this_run"])
    print("\\nLIMIT     :", _c["interpretation_limit"])
    session_note(stage="summarized", sha256=SUMMARY["manifest_sha256"])
else:
    print("Aggregation is deferred until all five registered replicates are complete.")
''')

# --------------------------------------------------------------------------- 11
md("""
## 10. Website-replay package

Builds the browser-readable index and schema manifest, then revalidates every exported bout:
plain JSON, finite scalars, chronology, pose and energy continuity, feeding events matching
real contacts, and no latent, tensor, weight, image or credential anywhere.
""")

code('''
WEB = None
if VALIDATION is not None:
    WEB = CL.export_web(CAMPAIGN_DIR)
    print("web dir       :", WEB["web_dir"])
    print("replicates    :", WEB["n_replicates"], "| bouts:", WEB["n_bouts"])
    print("index sha256  :", WEB["index"]["replay_sha256"])
    print("manifest sha  :", WEB["manifest"]["replay_sha256"])
    print("schema        :", RP.REPLAY_SCHEMA_VERSION)

    _checked = 0
    for _row in WEB["index"]["content"]["bouts"]:
        _m = RP.read_replay(os.path.join(CAMPAIGN_DIR, _row["movement_path"]), verify=True)
        RP.validate_movement(_m, expect_transitions=_row["n_steps"])
        if _row["sensory_path"]:
            _s = RP.read_replay(os.path.join(CAMPAIGN_DIR, _row["sensory_path"]),
                                verify=True)
            RP.validate_sensory(_s, expect_steps=_row["n_steps"])
        _checked += 1
    print(f"\\nrevalidated {_checked} replay bout(s): every one browser-safe and consistent.")
    print("observer-only fields are labelled and never reached the organism's decision.")
    session_note(stage="web_exported", n_bouts=WEB["n_bouts"])
else:
    print("The replay package is built once the campaign is complete and valid.")
''')

# --------------------------------------------------------------------------- 12
md("""
## 11. Result table and trajectory previews

Both are derived from the **replay data**, not recomputed: the table from the campaign
summary, the previews from the movement files a browser would read.
""")

code('''
if SUMMARY is not None:
    _rows = SUMMARY["content"]["per_replicate"]
    _hdr = (f"{'rep':>3} {'fed bouts':>9} {'feeds':>6} {'repeat':>6} {'HORIZON':>8} "
            f"{'STARVED':>8} {'appr':>6} {'avoid':>6} {'expl':>5} {'pers':>5} "
            f"{'coll':>6} {'closure':>8}")
    print(_hdr)
    print("-" * len(_hdr))
    for _r in _rows:
        _m = _r["mode_counts"]
        print(f"{_r['replicate']:>3} {_r['n_bouts_with_a_feeding']:>9} "
              f"{_r['n_natural_feedings']:>6} {_r['n_bouts_with_repeated_feeding']:>6} "
              f"{_r['outcomes'].get('HORIZON', 0):>8} {_r['outcomes'].get('STARVED', 0):>8} "
              f"{_m.get('approach', 0):>6} {_m.get('avoid', 0):>6} "
              f"{_m.get('explore', 0):>5} {_m.get('persist', 0):>5} "
              f"{_r['collision_rate']:>6.3f} "
              f"{('5/5' if _r['meets_all_closure_criteria'] else 'no'):>8}")

    import matplotlib.pyplot as plt

    _preview = WEB["index"]["content"]["bouts"][:4] if WEB else []
    if _preview:
        _fig, _axes = plt.subplots(1, len(_preview), figsize=(4 * len(_preview), 4))
        _axes = np.atleast_1d(_axes)
        for _ax, _row in zip(_axes, _preview):
            _c = RP.read_replay(os.path.join(CAMPAIGN_DIR, _row["movement_path"]))["content"]
            _w = _c["world"]
            _xs = [s["pose_before"]["x"] for s in _c["steps"]]
            _ys = [s["pose_before"]["y"] for s in _c["steps"]]
            _ax.plot(_xs, _ys, lw=0.8, color="#3b6ea5")
            for _surf in _w["surfaces"]:
                _v = _surf["vertices"] + [_surf["vertices"][0]]
                _ax.plot([p[0] for p in _v], [p[1] for p in _v], color="#888", lw=1.0)
            for _src in _w["sources"]:
                _ax.add_patch(plt.Circle(_src["position"], _src["radius"],
                                         color="#c46d3b", alpha=0.30))
            _fed = [(s["pose_after"]["x"], s["pose_after"]["y"])
                    for s in _c["steps"] if s["events"]["feeding"]]
            if _fed:
                _ax.scatter([p[0] for p in _fed], [p[1] for p in _fed], s=40,
                            color="#2e7d32", zorder=5, label="feeding")
                _ax.legend(loc="upper right", fontsize=7)
            _ax.set_xlim(0, _w["world_bounds"]["width"])
            _ax.set_ylim(0, _w["world_bounds"]["height"])
            _ax.set_aspect("equal")
            _ax.set_title(f"r{_row['replicate']} b{_row['bout']} "
                          f"{_row['outcome']} ({_row['n_feedings']} fed)", fontsize=9)
        plt.tight_layout()
        plt.show()
        print("Trajectories and sources above are observer-only drawing data, read back "
              "from the replay files exactly as a browser would.")
else:
    print("The result table appears once the campaign is complete and aggregated.")
''')

# --------------------------------------------------------------------------- 13
md("""
## 12. Portable archive

One zip of the whole campaign directory on Drive, with its SHA-256. Scientific artifacts,
replay packages and hashes only — no weights, checkpoints, latents, images or credentials.
""")

code('''
if SUMMARY is not None:
    ARCHIVE = CL.archive_campaign(
        CAMPAIGN_DIR,
        out_path=os.path.join(DRIVE_ROOT, "archives",
                              f"{CAMPAIGN_ID}_{SPECIFICATION_SHA256[:8]}_"
                              f"{REQUIRED_RUN_COMMIT[:7]}.zip"))
    write_json(os.path.join(ENV_DIR, "archive_record.json"), ARCHIVE)
    print("archive :", ARCHIVE["archive_path"])
    print("files   :", ARCHIVE["n_files"])
    print("size    :", f"{ARCHIVE['size_bytes'] / 1e6:.1f} MB")
    print("sha256  :", ARCHIVE["sha256"])
    session_note(stage="archived", sha256=ARCHIVE["sha256"])

    print("\\nNext steps, outside this notebook:")
    print("  1. commit the campaign summary and the closing report to the repository;")
    print("  2. only then create the final v0.2 tag.")
    print("\\nThis notebook made no commit, no push, and no change to simbionte.org.")
else:
    print("The archive is created once the campaign is complete and aggregated.")
''')


def main() -> None:
    nb = {
        "cells": CELLS,
        "metadata": {
            "accelerator": "GPU",
            "colab": {"provenance": [], "toc_visible": True},
            "kernelspec": {"display_name": "Python 3", "name": "python3"},
            "language_info": {"name": "python"},
        },
        "nbformat": 4,
        "nbformat_minor": 0,
    }
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "swm_phase3f_innate_foraging_v0_2_colab.ipynb")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(nb, fh, indent=1, ensure_ascii=False)
        fh.write("\n")
    print("wrote", path, f"({len(CELLS)} cells)")


if __name__ == "__main__":
    main()
