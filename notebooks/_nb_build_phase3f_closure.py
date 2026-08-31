"""Build the Phase 3-F innate-foraging closure Colab notebook.

Kept as a script so the notebook is generated deterministically, with no execution outputs
and no execution counts, and so a reviewer can read the cell sources as ordinary Python
rather than as escaped JSON. Run it from the repository root:

    python notebooks/_nb_build_phase3f_closure.py

It writes ``notebooks/swm_phase3f_innate_foraging_v0_2_colab.ipynb`` and nothing else.

**Serialization.** The notebook is written with :mod:`nbformat`, which stores every cell
source as a list of lines *each terminated by a newline*. An earlier version of this script
built the list with ``text.split("\\n")``, which drops those terminators; every reader then
joined the lines into a single unreadable line (``import osimport json...``) and the notebook
would not execute. :func:`_lines` restores the terminators and
``tests/test_phase3f_closure_notebook.py`` fails if a collapsed cell ever reappears.

**Scientific content.** None. Every constant below is a *copy* of a value that the repository
owns, carried here only so the notebook can display the contract before it has a clone. Each
one is asserted against the pinned clone in section 4, and the notebook raises on any
mismatch. Nothing here defines a seed, a threshold, a metric or a criterion.
"""

from __future__ import annotations

import os
from typing import List

import nbformat
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

# --------------------------------------------------------------------------------------
# Frozen authorities. Copies of repository values, verified against the clone in section 4.
# --------------------------------------------------------------------------------------

REQUIRED_RUN_COMMIT = "11e52559703f82a46c7f9bde8d6878cead570b49"
CAMPAIGN_ID = "swm-p3f-0.4-innate-foraging-colab-closure-v1"
SPECIFICATION_SHA256 = "4473409d444d2d8776fdb0632f3760291456c73d142e3aa24ab1fbef4113fc41"
SEED_REGISTRY_SHA256 = "c0d60f865ab8cb7f7b7145fc6dc73e8da155d4e309af96fe6300e71c9bd1d48f"
FROZEN_CONFIG_SHA256 = "bea1c7b7f8197084d421e8570d901ed4460ac7e5717867210f7167505c4f062e"
INSTINCT_MANIFEST_SHA256 = "903942e9c7c833d3d5b8404e5b81fb074da3fe3d182f3db4e18ae28d67d394ec"
SETTINGS_SHA256 = "5c4275b15f591d77843f4d7cd385e592d85c9c3a61e7ca995fafdf0ce9177c97"
ENCODER_PARAM_SHA256 = "00d67c46744d443a117fb5fd8ddbd2fef3b9430862a1b6ddb4f65bb5952409a4"
REPLAY_SCHEMA_VERSION = "swm-p3f-replay-1.0"
INSTINCT_POLICY_SOURCE = "phase3f_instinct.survival_rom_v0_2"
ENCODER_IDENTITY = "real frozen DINOv2-small via the guarded Phase3FEncoder"
N_REPLICATES = 5
BOUTS_PER_REPLICATE = 8
TOTAL_LIVES = 40
MIN_ORGANISMS_MEETING_ALL_CRITERIA = 3
DRIVE_ROOT = "/content/drive/MyDrive/SeedModel/phase3f_innate_foraging_v0_2"

CELLS: List = []


def _lines(text: str) -> str:
    """The cell source, with real line breaks. nbformat re-splits it keeping terminators."""
    return text.strip("\n") + "\n"


def md(text: str) -> None:
    CELLS.append(new_markdown_cell(_lines(text), id=f"md{len(CELLS):02d}"))


def code(text: str) -> None:
    CELLS.append(new_code_cell(_lines(text), id=f"cd{len(CELLS):02d}"))


def sub(text: str, **values: str) -> str:
    """Substitute ``@@NAME@@`` placeholders, so cell bodies never need brace escaping."""
    for key, value in values.items():
        text = text.replace(f"@@{key}@@", str(value))
    return text


def _frozen_block() -> str:
    """The read-only contract constants, emitted as ordinary Python assignments."""
    return "\n".join([
        "# ===== FROZEN CAMPAIGN CONTRACT — READ ONLY =====================================",
        "# Every value here is a copy of one the repository owns. Section 4 asserts each of",
        "# them against the pinned clone and the notebook STOPS on any mismatch. Editing a",
        "# value here does not change the experiment; it only makes section 4 refuse.",
        f'CAMPAIGN_ID = "{CAMPAIGN_ID}"',
        f'REQUIRED_RUN_COMMIT = "{REQUIRED_RUN_COMMIT}"',
        f"N_REPLICATES = {N_REPLICATES}",
        f"BOUTS_PER_REPLICATE = {BOUTS_PER_REPLICATE}",
        f"TOTAL_LIVES = {TOTAL_LIVES}",
        f"MIN_ORGANISMS_MEETING_ALL_CRITERIA = {MIN_ORGANISMS_MEETING_ALL_CRITERIA}",
        f'SPECIFICATION_SHA256 = "{SPECIFICATION_SHA256}"',
        f'SEED_REGISTRY_SHA256 = "{SEED_REGISTRY_SHA256}"',
        f'FROZEN_CONFIG_SHA256 = "{FROZEN_CONFIG_SHA256}"',
        f'INSTINCT_MANIFEST_SHA256 = "{INSTINCT_MANIFEST_SHA256}"',
        f'SETTINGS_SHA256 = "{SETTINGS_SHA256}"',
        f'EXPECTED_ENCODER_PARAM_SHA256 = "{ENCODER_PARAM_SHA256}"',
        f'REPLAY_SCHEMA_VERSION = "{REPLAY_SCHEMA_VERSION}"',
        f'INSTINCT_POLICY_SOURCE = "{INSTINCT_POLICY_SOURCE}"',
        f'ENCODER_IDENTITY = "{ENCODER_IDENTITY}"',
        'BEHAVIOURAL_FOOD_MEMORY = "disabled — the module never constructs the memory learner"',
        'MOTOR_AUTHORITY = "survival ROM only; no learned value may replace the chosen action"',
        'AGGREGATION_RULE = ("at least 3 of the 5 organisms must satisfy all 5 registered '
        'closure criteria")',
        "# ===== END FROZEN CAMPAIGN CONTRACT ============================================",
    ])


# --------------------------------------------------------------------------------- title
md("""
# Seed Model v0.2 — Phase 3F Innate Foraging Closure

**This notebook is an operational wrapper.** It mounts Drive, clones the repository at one
pinned commit, requires a GPU, verifies every frozen identity, and then calls the
repository's runner. Every scientific decision — the seed matrix, the eight bouts per
replicate, the five closure criteria, the three-of-five support rule, the metrics, the replay
construction and the aggregation — lives in `seed_world/phase3f_innate_closure.py`,
`seed_world/phase3f_innate.py` and `seed_world/phase3f_replay.py`. **Nothing scientific is
defined, computed or configurable here.**

Contract: [`docs/V0_2_PHASE_3F_INNATE_FORAGING_COLAB_CLOSURE.md`](
https://github.com/patriciomvera/seed-world-model/blob/main/docs/V0_2_PHASE_3F_INNATE_FORAGING_COLAB_CLOSURE.md)

## What runs

Five independent organisms, eight bouts each, forty lives in total. Replicate 0 reproduces
the registered local probe; replicates 1–4 use their already registered derived seeds. Each
replicate runs in its own process. Behavioural food memory is disabled. The survival ROM is
the sole motor authority: the predictor and integrator keep learning perceptual dynamics and
may never choose an action. God-view information is observer-only and cannot reach the
organism's decision function.

Statistical interpretation is **replicate- and bout-based, never transition-as-replicate**.

## Sections

| | section | what it does |
|---|---|---|
| 1 | Campaign contract | verifies (read-only display) |
| 2 | Colab configuration | configures |
| 3 | Repository checkout | verifies |
| 4 | Frozen-contract verification | verifies (+ one discarded engineering preflight) |
| 5 | Replicate matrix | summarizes, **before** anything runs |
| 6 | Run / resume organisms | executes |
| 7 | Validate outputs | verifies |
| 8 | Aggregate campaign | summarizes |
| 9 | Registered closure criteria | summarizes |
| 10 | Deterministic trajectory preview | summarizes |
| 11 | Replay export | exports |
| 12 | Closure archive | exports |

## How to run

1. Runtime → Change runtime type → **GPU**.
2. If the repository is private, add `GITHUB_TOKEN` under Colab **Secrets** (key icon) with
   notebook access enabled. A public clone is attempted when no secret is present.
3. `Run all`. The default mode **verifies and prepares only** — it runs no campaign.
4. To execute the campaign, set `RUN_MODE = "closure_campaign"` **and**
   `CLOSURE_CAMPAIGN_AUTHORIZED = True` in section 2, then `Run all` again.

If the runtime disconnects, `Run all` again: completed replicates are revalidated and reused,
and the campaign continues from the first incomplete one. That is a technical resumption, not
a new scientific draw.

**This notebook never commits, never pushes, never tags, and never modifies
`simbionte.org`.** It produces results and artifacts only; interpretation and source-control
actions happen separately, afterwards, by hand.
""")

# ----------------------------------------------------------------------------- section 1
md("""
## 1. Campaign contract

*Verifies — read-only.* These are the frozen values this campaign is committed to. They are
displayed here, before any path, clone or runtime exists, so the contract is on the page
before anything can be produced. Every one of them is re-read from the pinned clone and
asserted in **section 4**; a mismatch raises and stops the notebook.
""")

code(_frozen_block() + """


def show_table(rows, headers=None, title=None):
    \"\"\"Render a small table. Uses pandas when available, plain aligned text otherwise.\"\"\"
    if title:
        print(title)
    if not rows:
        print("  (no rows)")
        return
    if headers is None:
        headers = list(rows[0].keys())
    try:
        import pandas as pd
        from IPython.display import display
        frame = pd.DataFrame([[r.get(h, "") for h in headers] for r in rows],
                             columns=list(headers))
        with pd.option_context("display.max_colwidth", None,
                               "display.max_rows", None,
                               "display.width", None):
            display(frame)
        return
    except Exception:
        pass
    widths = [max([len(str(h))] + [len(str(r.get(h, ""))) for r in rows]) for h in headers]
    line = "  ".join(str(h).ljust(w) for h, w in zip(headers, widths))
    print(line)
    print("-" * len(line))
    for r in rows:
        print("  ".join(str(r.get(h, "")).ljust(w) for h, w in zip(headers, widths)))


ARCHIVE_NAME = (CAMPAIGN_ID + "_" + SPECIFICATION_SHA256[:8] + "_"
                + REQUIRED_RUN_COMMIT[:7] + ".zip")

CONTRACT_ROWS = [
    {"item": "campaign ID", "frozen value": CAMPAIGN_ID},
    {"item": "pinned git SHA", "frozen value": REQUIRED_RUN_COMMIT},
    {"item": "replicates (organisms)", "frozen value": N_REPLICATES},
    {"item": "bouts per replicate", "frozen value": BOUTS_PER_REPLICATE},
    {"item": "total lives", "frozen value": TOTAL_LIVES},
    {"item": "encoder identity", "frozen value": ENCODER_IDENTITY},
    {"item": "encoder param_sha256", "frozen value": EXPECTED_ENCODER_PARAM_SHA256},
    {"item": "behavioural food memory", "frozen value": BEHAVIOURAL_FOOD_MEMORY},
    {"item": "motor authority", "frozen value": MOTOR_AUTHORITY},
    {"item": "instinct policy source", "frozen value": INSTINCT_POLICY_SOURCE},
    {"item": "aggregation rule", "frozen value": AGGREGATION_RULE},
    {"item": "replay schema", "frozen value": REPLAY_SCHEMA_VERSION},
    {"item": "specification sha256", "frozen value": SPECIFICATION_SHA256},
    {"item": "seed registry sha256", "frozen value": SEED_REGISTRY_SHA256},
    {"item": "frozen configuration sha256", "frozen value": FROZEN_CONFIG_SHA256},
    {"item": "instinct manifest sha256", "frozen value": INSTINCT_MANIFEST_SHA256},
    {"item": "settings sha256", "frozen value": SETTINGS_SHA256},
    {"item": "archive destination", "frozen value": "<DRIVE_ROOT>/archives/" + ARCHIVE_NAME},
]

show_table(CONTRACT_ROWS, headers=["item", "frozen value"],
           title="Frozen campaign contract (verified against the clone in section 4):")
print("\\nNo seed, threshold, metric or criterion is defined in this notebook.")
""")


# ----------------------------------------------------------------------------- section 2
md("""
## 2. Colab configuration

*Configures.* The **only** editable cell in this notebook, and it holds operational settings
only: where Drive is mounted, whether to mount it at all, and whether the campaign is
authorized to start. There is deliberately no seed, replicate, bout, horizon, epsilon,
condition, layout or memory field here — those are not the notebook's to choose.

The campaign directory is **stable and reopenable**; that is what makes the campaign
resumable. Per-runtime environment records and session logs go to a separate directory so
they can never be mistaken for scientific artifacts.
""")

code(sub("""
# @title Operational configuration { display-mode: "form" }
# Operational settings only. Scientific parameters are frozen and live in the repository.

DRIVE_ROOT = "@@DRIVE_ROOT@@"  # @param {type:"string"}
MOUNT_DRIVE = True  # @param {type:"boolean"}
RUN_MODE = "verify_only"  # @param ["verify_only", "closure_campaign"]
CLOSURE_CAMPAIGN_AUTHORIZED = False  # @param {type:"boolean"}

REPO_DIR = "/content/seed-world-model"
REPO_PUBLIC_URL = "https://github.com/patriciomvera/seed-world-model.git"
REPO_SLUG = "patriciomvera/seed-world-model"
V0_2_DIR = REPO_DIR + "/v0_2"
RUNNER = "tools/run_phase_3f_innate_closure.py"

VALID_MODES = ("verify_only", "closure_campaign")
if RUN_MODE not in VALID_MODES:
    raise ValueError("RUN_MODE must be one of " + repr(VALID_MODES)
                     + ", got " + repr(RUN_MODE))

# Set by the preflight cell, in THIS runtime. The campaign refuses without it.
PREFLIGHT_OK = False

print("mode                :", RUN_MODE)
print("campaign authorized :", CLOSURE_CAMPAIGN_AUTHORIZED)
print("drive root          :", DRIVE_ROOT)
print("mount drive         :", MOUNT_DRIVE)
if RUN_MODE == "closure_campaign" and not CLOSURE_CAMPAIGN_AUTHORIZED:
    print("\\nNOTE: RUN_MODE is 'closure_campaign' but CLOSURE_CAMPAIGN_AUTHORIZED is False"
          "\\n      -> section 6 will refuse. This is the intended default.")
""", DRIVE_ROOT=DRIVE_ROOT))

code("""
import datetime
import json
import os

if MOUNT_DRIVE:
    from google.colab import drive
    drive.mount("/content/drive")
else:
    print("Drive not mounted; DRIVE_ROOT is used as a plain local path.")


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


RUNTIME_ID = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H%M%SZ")

# Identity + specification prefix + pinned-commit prefix: a campaign directory can never be
# silently reused across a different specification or a different runner commit.
CAMPAIGN_DIR = os.path.join(
    DRIVE_ROOT, "closure_campaign",
    CAMPAIGN_ID + "_" + SPECIFICATION_SHA256[:8] + "_" + REQUIRED_RUN_COMMIT[:7])
ENV_DIR = os.path.join(DRIVE_ROOT, "environment", RUNTIME_ID)
ARCHIVE_PATH = os.path.join(DRIVE_ROOT, "archives", ARCHIVE_NAME)

os.makedirs(CAMPAIGN_DIR, exist_ok=True)   # stable and reopenable, by design
os.makedirs(ENV_DIR, exist_ok=True)        # this runtime's records only


def write_json(path, obj):
    \"\"\"Deterministic, LF-terminated JSON straight to Drive.\"\"\"
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\\n") as fh:
        json.dump(obj, fh, indent=1, sort_keys=True, default=str)
        fh.write("\\n")
    return path


SESSION_LOG = os.path.join(ENV_DIR, "session.log")


def session_note(**fields):
    fields.setdefault("at", utc_now())
    with open(SESSION_LOG, "a", encoding="utf-8", newline="\\n") as fh:
        fh.write(json.dumps(fields, sort_keys=True, default=str) + "\\n")


session_note(stage="configured", runtime_id=RUNTIME_ID, mode=RUN_MODE)

print("campaign dir :", CAMPAIGN_DIR, "(stable; resumed across runtimes)")
print("environment  :", ENV_DIR, "(this runtime only; not a scientific artifact)")
print("archive path :", ARCHIVE_PATH)
""")

# ----------------------------------------------------------------------------- section 3
md("""
## 3. Repository checkout

*Verifies.* Clones or reuses the repository, checks out the pinned commit **detached**, and
proves HEAD is exactly that commit with a clean tree. A token, if one is present in Colab
Secrets, is never printed, never written to Drive, and is scrubbed from the remote URL
immediately.

The `git()` helper **refuses** every history-writing subcommand — `commit`, `push`, `tag`,
`merge`, `rebase`, `reset`, `branch`, `am`, `cherry-pick`, `revert` and the rest. That is
enforcement, not a promise: this notebook is operationally incapable of changing the
scientific repository.
""")

code("""
import subprocess
import sys

#: Refused outright. The closure run produces results only; source control is manual, later.
GIT_FORBIDDEN = (
    "commit", "push", "tag", "merge", "rebase", "reset", "am", "cherry-pick", "revert",
    "branch", "stash", "add", "rm", "mv", "apply", "restore", "clean", "notes", "replace",
    "update-ref", "filter-branch", "gc", "prune", "config", "send-email", "format-patch",
)


def git(*args, cwd=None, check=True):
    \"\"\"Run a read-only git command and return stripped stdout. Never echoes credentials.\"\"\"
    if args and args[0] in GIT_FORBIDDEN:
        raise PermissionError(
            "git " + args[0] + " is refused: this notebook may not modify source control. "
            "The closure run produces results and artifacts only.")
    res = subprocess.run(["git", *args], cwd=cwd or REPO_DIR, text=True,
                         capture_output=True, check=False)
    if check and res.returncode != 0:
        raise RuntimeError("git " + " ".join(args) + " failed:\\n" + res.stderr.strip())
    return res.stdout.strip()


if subprocess.run(["git", "--version"], capture_output=True, text=True).returncode != 0:
    raise RuntimeError("git is not available in this runtime.")

_token = None
try:
    from google.colab import userdata
    _token = userdata.get("GITHUB_TOKEN")
except Exception:
    _token = None                      # public clone: no secret configured, or not in Colab
_auth_url = (("https://" + REPO_SLUG.split("/")[0] + ":" + _token + "@github.com/"
              + REPO_SLUG + ".git") if _token else REPO_PUBLIC_URL)
print("clone credentials :", "Colab secret GITHUB_TOKEN" if _token else "none (public URL)")

try:
    if os.path.isdir(os.path.join(REPO_DIR, ".git")):
        existing = git("remote", "get-url", "origin")
        if REPO_SLUG not in existing:
            raise RuntimeError(
                REPO_DIR + " exists but is not this repository (remote=" + repr(existing)
                + "). Refusing to touch it. Remove or rename it manually and re-run.")
        print("Reusing the existing clone; fetching the pinned commit...")
        subprocess.run(["git", "remote", "set-url", "origin", _auth_url], cwd=REPO_DIR,
                       capture_output=True, text=True, check=False)
        git("fetch", "--quiet", "origin", REQUIRED_RUN_COMMIT)
    elif os.path.exists(REPO_DIR):
        raise RuntimeError(
            REPO_DIR + " exists and is not a git repository. Refusing to delete it. "
            "Remove or rename it manually and re-run.")
    else:
        print("Cloning repository...")
        res = subprocess.run(["git", "clone", "--no-checkout", _auth_url, REPO_DIR],
                             text=True, capture_output=True, check=False)
        if res.returncode != 0:
            raise RuntimeError(
                "git clone failed (stderr suppressed to protect any token). If the "
                "repository is private, add GITHUB_TOKEN under Colab Secrets and enable "
                "notebook access for it.")
        git("fetch", "--quiet", "origin", REQUIRED_RUN_COMMIT)
finally:
    if os.path.isdir(os.path.join(REPO_DIR, ".git")):
        subprocess.run(["git", "remote", "set-url", "origin", REPO_PUBLIC_URL], cwd=REPO_DIR,
                       capture_output=True, text=True, check=False)
    del _token, _auth_url

git("checkout", "--detach", "--quiet", REQUIRED_RUN_COMMIT)

HEAD_COMMIT = git("rev-parse", "HEAD")
if HEAD_COMMIT != REQUIRED_RUN_COMMIT:
    raise RuntimeError("HEAD is " + HEAD_COMMIT + ", expected " + REQUIRED_RUN_COMMIT)
DIRTY = git("status", "--porcelain")
if DIRTY:
    raise RuntimeError("working tree is not clean after checkout:\\n" + DIRTY)
REMOTE_NOW = git("remote", "get-url", "origin")
if "@" in REMOTE_NOW:
    raise RuntimeError("the remote still carries credentials; refusing to continue.")

GIT_RECORD = {"repo_dir": REPO_DIR, "remote": REMOTE_NOW, "head_commit": HEAD_COMMIT,
              "required_run_commit": REQUIRED_RUN_COMMIT,
              "head_matches_pin": HEAD_COMMIT == REQUIRED_RUN_COMMIT,
              "working_tree_clean": not DIRTY, "detached_head": True,
              "depends_on_branch_name": False,
              "history_writing_subcommands_refused": list(GIT_FORBIDDEN),
              "checked_out_at": utc_now(),
              "note": "read-only checkout; this notebook never commits, pushes or tags"}
write_json(os.path.join(ENV_DIR, "git_record.json"), GIT_RECORD)

if V0_2_DIR not in sys.path:
    sys.path.insert(0, V0_2_DIR)
for _m in [m for m in list(sys.modules) if m == "seed_world" or m.startswith("seed_world.")]:
    del sys.modules[_m]

print("remote :", REMOTE_NOW)
print("HEAD   :", HEAD_COMMIT, "(detached, clean)")
session_note(stage="repository_pinned", head_commit=HEAD_COMMIT)
""")


# ----------------------------------------------------------------------------- section 4
md("""
## 4. Frozen-contract verification

*Verifies.* Nothing may run until the clone proves it is the registered experiment. Three
cells: the runtime and its environment record, then every frozen identity, then one small
engineering preflight whose output is discarded.

**Any failure raises.** There is no warn-and-continue path.
""")

md("""
### 4.1 Runtime, dependencies and environment record

A GPU is **required**. This notebook never silently falls back to CPU: the campaign takes
long enough that a silent fallback would look like a hang, and a run that quietly changed its
compute substrate is not the run that was registered.
""")

code("""
import importlib
import platform

for _mod, _pkg in (("transformers", "transformers"), ("PIL", "pillow"),
                   ("matplotlib", "matplotlib"), ("numpy", "numpy"), ("torch", "torch")):
    try:
        importlib.import_module(_mod)
    except ImportError:
        print("installing missing dependency:", _pkg)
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
    "gpu_capability": str(_props.major) + "." + str(_props.minor),
    "numpy_version": np.__version__, "transformers_version": transformers.__version__,
    "git_commit": GIT_RECORD["head_commit"], "runtime_id": RUNTIME_ID,
    "campaign_id": CAMPAIGN_ID, "recorded_at": utc_now(),
}
write_json(os.path.join(ENV_DIR, "environment.json"), ENVIRONMENT)

print("GPU     :", ENVIRONMENT["gpu_name"],
      "(" + str(round(_props.total_memory / 1e9, 1)) + " GB)")
print("torch   :", torch.__version__, "| CUDA", torch.version.cuda)
print("numpy   :", np.__version__, "| transformers", transformers.__version__)
session_note(stage="environment_recorded", gpu=ENVIRONMENT["gpu_name"])
""")

md("""
### 4.2 Frozen identities

Checked against the pinned clone, before anything runs: the commit, the working tree, the
specification hash, the seed-registry hash, the frozen-configuration hash, the settings hash,
the instinct manifest, the instinct policy source, the replay schema version, the 5 x 8 = 40
matrix, the three-of-five aggregation rule, the five registered criterion names, the disabled
behavioural food memory, the motor-authority boundary, the absence of parameter drift, and
the frozen encoder's committed `param_sha256` — which the encoder itself re-verifies against
the real weights at load, before any inference.
""")

code("""
import shlex
import time

from seed_world import phase3f_artifacts as ART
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
    "instinct_policy_source": INST.POLICY_SOURCE == INSTINCT_POLICY_SOURCE,
    "replay_schema_version": RP.REPLAY_SCHEMA_VERSION == REPLAY_SCHEMA_VERSION,
    "n_replicates": CL.N_REPLICATES == N_REPLICATES,
    "bouts_per_replicate": CL.BOUTS_PER_REPLICATE == BOUTS_PER_REPLICATE,
    "total_lives": CL.TOTAL_BOUTS == TOTAL_LIVES,
    "aggregation_rule":
        CL.MIN_REPLICATES_MEETING_CLOSURE == MIN_ORGANISMS_MEETING_ALL_CRITERIA,
    "five_registered_closure_criteria": len(CL.CLOSURE_CRITERIA) == 5,
    "encoder_identity":
        CL.specification_record()["content"]["encoder"] == ENCODER_IDENTITY,
    "behavioural_food_memory_disabled":
        CL.frozen_configuration()["food_memory_condition_enabled"] is False,
    "learned_selector_may_not_replace_instinct":
        CL.frozen_configuration()["learned_selector_may_replace_instinct"] is False,
    "no_parameter_drift":
        CL.assert_no_parameter_drift(CL.frozen_configuration())["drift"] is False,
    "seed_registry_is_the_registered_matrix":
        [b.replicate for b in CL.SEED_REGISTRY] == list(range(N_REPLICATES)),
}

# No unregistered configuration override can reach the experiment: the runner's own CLI
# surface is enumerated from its parser (not grepped from --help) and must expose no
# scientific flag. The scientific package reads no environment variable at all.
import importlib.util as _ilu

_spec = _ilu.spec_from_file_location("_p3f_closure_runner", os.path.join(V0_2_DIR, RUNNER))
_runner_mod = _ilu.module_from_spec(_spec)
_spec.loader.exec_module(_runner_mod)
RUNNER_FLAGS = _runner_mod.option_strings()
SCIENTIFIC_FLAGS = {"--seed", "--seeds", "--bouts", "--episodes", "--horizon", "--epsilon",
                    "--condition", "--layouts", "--memory", "--token", "--replicates",
                    "--threshold", "--criteria", "--tune"}
CHECKS["no_scientific_cli_flag"] = not (RUNNER_FLAGS & SCIENTIFIC_FLAGS)
CHECKS["runner_takes_a_replicate_index_only"] = "--replicate" in RUNNER_FLAGS

# The frozen encoder verifies its own committed param_sha256 at load, before any inference.
from seed_world.encoder import COMMITTED_ENCODER_PARAM_SHA256, DINOv2Encoder
from seed_world.phase3f_perception import Phase3FEncoder

CHECKS["encoder_committed_hash_matches_contract"] = \\
    COMMITTED_ENCODER_PARAM_SHA256 == EXPECTED_ENCODER_PARAM_SHA256
_enc = Phase3FEncoder(DINOv2Encoder())
CHECKS["encoder_loaded_and_weight_hash_verified"] = True

FAILED = sorted(k for k, v in CHECKS.items() if not v)
VERIFICATION = {"checks": CHECKS, "failed": FAILED, "all_passed": not FAILED,
                "encoder_param_sha256": COMMITTED_ENCODER_PARAM_SHA256,
                "seed_bundles": [b.as_record() for b in CL.SEED_REGISTRY],
                "closure_criteria": list(CL.CLOSURE_CRITERIA),
                "min_replicates_meeting_closure": CL.MIN_REPLICATES_MEETING_CLOSURE,
                "verified_at": utc_now()}
write_json(os.path.join(ENV_DIR, "verification.json"), VERIFICATION)

show_table([{"check": k, "result": "OK" if v else "FAIL"} for k, v in CHECKS.items()],
           headers=["check", "result"], title="Frozen-contract verification:")
if FAILED:
    raise RuntimeError(
        "frozen-contract verification FAILED: " + repr(FAILED) + ". The clone does not "
        "match the registered campaign contract; nothing will be run.")
print("\\nall", len(CHECKS), "checks passed")
session_note(stage="verified", all_passed=True)
""")

md("""
### 4.3 Engineering preflight

*Executes, then discards.* One bout on the labelled **fixture** encoder, in a throwaway
directory. It is deliberately not a scientific organism: it catches a broken runtime before a
long campaign starts, and its output is never a result.
""")

code("""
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
""")

# ----------------------------------------------------------------------------- section 5
md("""
## 5. Replicate matrix

*Summarizes — before anything runs.* The five organisms this campaign is committed to, read
from the committed seed registry in `seed_world/phase3f_innate_closure.py`. The notebook
selects nothing: the runner takes a replicate **index** and looks the seed up itself, and
there is no seed flag anywhere in the CLI.

The matrix is displayed here, before any expensive execution, so the campaign is visibly
committed before a single result exists.
""")

code("""
MATRIX_ROWS = []
for _job in CL.job_matrix():
    _b = _job.bundle
    MATRIX_ROWS.append({
        "replicate": "r" + str(_b.replicate),
        "world_seed": _b.world_seed,
        "model_seed": _b.model_seed,
        "bouts": CL.BOUTS_PER_REPLICATE,
        "role/status": ("local-probe reproduction"
                        if _b.origin == CL.REFERENCE_ORIGIN else "independent replicate"),
        "seed origin": _b.origin,
    })

show_table(MATRIX_ROWS,
           headers=["replicate", "world_seed", "model_seed", "bouts", "role/status",
                    "seed origin"],
           title="Registered replicate matrix (from the committed seed registry):")
print()
print("organisms          :", CL.N_REPLICATES)
print("bouts per organism :", CL.BOUTS_PER_REPLICATE)
print("total lives        :", CL.TOTAL_BOUTS)
print("seed registry sha  :", CL.seed_registry_sha256())
print("derivation         : int(SHA256(campaign_id|domain|replicate)[:16], 16); r0 reuses")
print("                     the registered local INNATE_SEED bundle")
write_json(os.path.join(ENV_DIR, "replicate_matrix.json"),
           {"jobs": [j.as_record() for j in CL.job_matrix()],
            "seed_registry_sha256": CL.seed_registry_sha256(),
            "displayed_before_execution": True, "displayed_at": utc_now()})
session_note(stage="matrix_displayed", n_jobs=len(MATRIX_ROWS))
""")


# ----------------------------------------------------------------------------- section 6
md("""
## 6. Run / resume organisms

*Executes.* First the **resume decision** for every registered organism, taken before
anything is launched: an existing attempt that both claims completion and revalidates is
reused, and only missing or incomplete organisms are run. A completed valid result is never
overwritten; a retry always opens a new append-only `attempt_NNN` directory under the
identical registered seed.

Then the repository runner is invoked once. It derives the five-job matrix from the committed
registry, gives **each replicate its own process**, and stops at the first invalid job. The
notebook selects no seed and no replicate, and it never iterates the jobs itself.

A Colab disconnection is a technical interruption, not a new scientific draw: re-run the
notebook and the completed organisms are reused.
""")

code("""
def resume_plan(campaign_dir):
    \"\"\"The reuse/run decision per organism, read from the repository's own status.

    `campaign_status` accepts an attempt as complete only if its record says so AND every
    recorded artifact hash revalidates; a corrupted 'complete' attempt raises instead of
    being silently skipped.
    \"\"\"
    status = CL.campaign_status(campaign_dir)
    rows = []
    for job in status["jobs"]:
        rows.append({
            "replicate": "r" + str(job["replicate"]),
            "attempts on disk": job["n_attempts"],
            "decision": ("validated existing result - reused" if job["complete"]
                         else ("incomplete - running" if job["n_attempts"]
                               else "missing - running")),
            "attempt dir": job["attempt_dir"] or "-",
        })
    return status, rows


STATUS_BEFORE, RESUME_ROWS = resume_plan(CAMPAIGN_DIR)
show_table(RESUME_ROWS,
           headers=["replicate", "attempts on disk", "decision", "attempt dir"],
           title="Resume decisions (taken before anything is launched):")
for _r in RESUME_ROWS:
    print(_r["replicate"] + ": " + _r["decision"])
print()
print("complete :", STATUS_BEFORE["n_complete"], "/", CL.N_REPLICATES)
print("pending  :", STATUS_BEFORE["n_pending"], "/", CL.N_REPLICATES)
write_json(os.path.join(ENV_DIR, "resume_plan.json"),
           {"status_before": STATUS_BEFORE, "decisions": RESUME_ROWS, "at": utc_now()})
session_note(stage="resume_plan", n_complete=STATUS_BEFORE["n_complete"])
""")

code("""
CAMPAIGN_REFUSALS = []
if RUN_MODE != "closure_campaign":
    CAMPAIGN_REFUSALS.append("RUN_MODE is " + repr(RUN_MODE) + ", not 'closure_campaign'")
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
elif STATUS_BEFORE["n_pending"] == 0:
    print("All", CL.N_REPLICATES, "registered organisms are already complete and "
          "revalidated; nothing to run.")
    CAMPAIGN_EXIT = 0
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
    print("\\ncampaign exit code", CAMPAIGN_EXIT, "after", CAMPAIGN_SECONDS, "s")
    session_note(stage="campaign_finished", exit_code=CAMPAIGN_EXIT,
                 seconds=CAMPAIGN_SECONDS)
    if CAMPAIGN_EXIT != 0:
        print("\\nThe campaign stopped. Every artifact is preserved; nothing was resumed,")
        print("reset, or repaired. Re-running this notebook revalidates the completed")
        print("organisms, reuses them, and retries the first incomplete one in a NEW")
        print("attempt directory under the same registered seed.")

STATUS_AFTER, RESUME_ROWS_AFTER = resume_plan(CAMPAIGN_DIR)
show_table(RESUME_ROWS_AFTER,
           headers=["replicate", "attempts on disk", "decision", "attempt dir"],
           title="\\nOrganism status now:")
print("organisms complete :", STATUS_AFTER["n_complete"], "/", CL.N_REPLICATES)
""")

# ----------------------------------------------------------------------------- section 7
md("""
## 7. Validate outputs

*Verifies.* Revalidates all five completed attempts: every artifact hash, every recorded seed
against the registry, the specification hash, the frozen configuration, every replay file,
and every hard validity requirement. It refuses while any registered organism is still
incomplete.
""")

code("""
VALIDATION = None
if STATUS_AFTER["n_complete"] != CL.N_REPLICATES:
    print(STATUS_AFTER["n_pending"], "registered organism(s) still pending; validation and")
    print("aggregation are deferred until all five are complete and valid.")
else:
    VALIDATION = CL.validate_campaign(CAMPAIGN_DIR)
    print("validation sha256 :", VALIDATION["manifest_sha256"])
    print("all valid         :", VALIDATION["content"]["all_valid"])
    show_table([{"replicate": "r" + str(r["replicate"]),
                 "attempt": r["attempt"],
                 "seed registered": r["seed_bundle_registered"],
                 "specification matches": r["specification_matches"],
                 "no parameter drift": r["no_parameter_drift"],
                 "artifacts revalidated": r["artifacts_revalidated"],
                 "replay bouts": r["n_replay_bouts"]}
                for r in VALIDATION["content"]["jobs"]],
               title="\\nPer-organism validation:")
    show_table([dict({"replicate": "r" + str(r["replicate"])}, **r["validity_checks"])
                for r in VALIDATION["content"]["jobs"]],
               title="\\nHard validity requirements (all must hold, every organism):")
    session_note(stage="validated", sha256=VALIDATION["manifest_sha256"])
""")

# ----------------------------------------------------------------------------- section 8
md("""
## 8. Aggregate campaign

*Summarizes.* The unit of analysis is the **replicate**, and secondarily the **bout** — never
the transition. 1536 transitions from one organism are not 1536 observations. Repeated
feeding, starvation, collisions and avoidance are descriptive outcomes and are **not** gates.

Everything below is read from `campaign_summary.json`, which the repository produced. The
notebook recomputes nothing.
""")

code("""
SUMMARY = None
SUMMARY_CONTENT = None
if VALIDATION is not None:
    SUMMARY = CL.summarize_campaign(CAMPAIGN_DIR)
    SUMMARY_CONTENT = SUMMARY["content"]
    print("summary sha256 :", SUMMARY["manifest_sha256"])
    print("unit           :", SUMMARY_CONTENT["unit_of_analysis"])
    print("organisms      :", SUMMARY_CONTENT["n_replicates"])
    print("lives          :", SUMMARY_CONTENT["n_bouts"])

    show_table([{"replicate": "r" + str(r["replicate"]),
                 "bouts": r["n_bouts"],
                 "bouts fed": r["n_bouts_with_a_feeding"],
                 "feedings": r["n_natural_feedings"],
                 "repeat-fed bouts": r["n_bouts_with_repeated_feeding"],
                 "HORIZON": r["outcomes"].get("HORIZON", 0),
                 "STARVED": r["outcomes"].get("STARVED", 0),
                 "collisions": r["n_collisions"],
                 "collision rate": r["collision_rate"],
                 "avoid fraction": r["avoidance_proportion"],
                 "replaced actions": r["n_action_replacements"],
                 "privileged violations": r["n_privileged_input_violations"],
                 "criteria passed": (str(sum(1 for c in CL.CLOSURE_CRITERIA
                                             if r["closure_criteria"][c])) + "/5")}
                for r in SUMMARY_CONTENT["per_replicate"]],
               title="\\nPer-organism summary (the experimental unit):")

    show_table([{"replicate": "r" + str(r["replicate"]), "bout": b["bout"],
                 "layout": b["layout_id"], "outcome": b["outcome"],
                 "transitions": b["n_transitions"], "feedings": b["n_feedings"],
                 "repeated": b["repeated_feeding"], "collisions": b["n_collisions"],
                 "time to 1st food": b["capped_time_to_first_food"],
                 "final energy": b["final_energy"]}
                for r in SUMMARY_CONTENT["per_replicate"] for b in r["bouts"]],
               title="\\nPer-bout summary (" + str(SUMMARY_CONTENT["n_bouts"]) + " lives):")

    print("\\ncampaign totals:")
    print(json.dumps(SUMMARY_CONTENT["totals"], indent=1, sort_keys=True))
    print("\\ndescriptive only (NOT gates):")
    print(json.dumps(SUMMARY_CONTENT["descriptive_only"], indent=1, sort_keys=True))
    print("\\nreplicate 0 reproduces the committed local run:",
          SUMMARY_CONTENT["reference_replicate"].get("reproduces_committed_local_run"))
    print("mismatched summary fields:",
          SUMMARY_CONTENT["reference_replicate"].get("summary_field_mismatches"))
    print("mismatched bout indices  :",
          SUMMARY_CONTENT["reference_replicate"].get("bout_index_mismatches"))
    session_note(stage="summarized", sha256=SUMMARY["manifest_sha256"])
else:
    print("Aggregation is deferred until all five registered organisms are complete.")
""")


# ----------------------------------------------------------------------------- section 9
md("""
## 9. Registered closure criteria

*Summarizes.* The five registered criteria, recovered verbatim from the committed local
artifact's `functional_closure.checks` and frozen in
`seed_world.phase3f_innate_closure.CLOSURE_CRITERIA`.

**Every pass/fail below is read from the repository's own campaign summary.** The notebook
implements no closure evaluator, defines no threshold, and recomputes nothing. The evidence
column beside each tick is a *display* of an already-computed summary field; it never decides
anything, and the cell refuses to render if the registered criterion names ever change.

Two different quantities, deliberately never merged into one `5/5`:

* **Per organism** — `criteria_passed = k/5`: how many of the five registered criteria that
  one organism satisfied.
* **Campaign** — `organisms_passing_all_criteria = N/5`: how many of the five organisms
  satisfied *all* five. The registered rule needs at least three.
""")

code("""
# Display only. Which already-computed summary field is shown beside each registered
# criterion. This NEVER decides pass/fail: every tick comes from `closure_criteria` in the
# repository's campaign summary.
def _fmt(value):
    return "-" if value is None else str(value)


CRITERION_EVIDENCE = {
    "at_least_one_repeated_feeding_in_one_organism":
        lambda r: _fmt(r["n_bouts_with_repeated_feeding"]) + " bout(s) repeat-fed",
    "median_cue_offset_decreases_during_visible_pursuit":
        lambda r: (_fmt(r["approach_bout_cue_offset"]["first_half_rad"]) + " -> "
                   + _fmt(r["approach_bout_cue_offset"]["last_half_rad"]) + " rad"),
    "median_post_hoc_food_distance_decreases_during_visible_pursuit":
        lambda r: (_fmt(r["observer_only_true_distance"]["first_half"]) + " -> "
                   + _fmt(r["observer_only_true_distance"]["last_half"])
                   + " (observer-only)"),
    "feeding_restores_energy_and_search_resumes":
        lambda r: ("energy restored=" + _fmt(r["energy_restored_on_every_feeding"])
                   + ", lived after last meal="
                   + _fmt(r["mean_transitions_lived_after_last_feeding"])),
    "zero_privileged_input_or_action_authority_violations":
        lambda r: (_fmt(r["n_privileged_input_violations"]) + " privileged, "
                   + _fmt(r["n_action_replacements"]) + " replaced"),
}

if SUMMARY_CONTENT is None:
    print("The registered closure criteria are reported once the campaign is aggregated.")
    print("Registered criteria (names are frozen in the repository):")
    for _i, _c in enumerate(CL.CLOSURE_CRITERIA, start=1):
        print("  C" + str(_i) + " " + _c)
else:
    if set(CRITERION_EVIDENCE) != set(CL.CLOSURE_CRITERIA):
        raise RuntimeError(
            "the registered closure criteria changed; this display no longer matches the "
            "repository. Registered: " + repr(list(CL.CLOSURE_CRITERIA)))

    _closure = SUMMARY_CONTENT["closure"]
    _by_rep = {r["replicate"]: r for r in SUMMARY_CONTENT["per_replicate"]}
    _reps = sorted(_by_rep)

    CRITERIA_ROWS = []
    for _i, _c in enumerate(CL.CLOSURE_CRITERIA, start=1):
        _row = {"criterion": "C" + str(_i) + " " + _c,
                "registered requirement": "the registered predicate holds (True)",
                "organisms meeting": (str(_closure["n_replicates_per_criterion"][_c]) + "/"
                                      + str(SUMMARY_CONTENT["n_replicates"]))}
        for _r in _reps:
            _rec = _by_rep[_r]
            _ok = bool(_rec["closure_criteria"][_c])
            _row["r" + str(_r)] = ("PASS " if _ok else "FAIL ") + CRITERION_EVIDENCE[_c](_rec)
        CRITERIA_ROWS.append(_row)

    show_table(CRITERIA_ROWS,
               headers=(["criterion", "registered requirement"]
                        + ["r" + str(r) for r in _reps] + ["organisms meeting"]),
               title="Registered closure criteria (pass/fail read from the repository):")

    print("\\n### Per organism")
    for _r in _reps:
        _n = sum(1 for _c in CL.CLOSURE_CRITERIA if _by_rep[_r]["closure_criteria"][_c])
        print("  r" + str(_r) + ": criteria_passed = " + str(_n) + "/"
              + str(len(CL.CLOSURE_CRITERIA))
              + ("  (all registered criteria satisfied)"
                 if _by_rep[_r]["meets_all_closure_criteria"] else ""))

    print("\\n### Campaign")
    print("  organisms_passing_all_criteria = "
          + str(_closure["n_replicates_meeting_all"]) + "/"
          + str(SUMMARY_CONTENT["n_replicates"]))
    print("  organisms passing               :",
          ["r" + str(r) for r in _closure["replicates_meeting_all"]])
    print("  registered rule                 : at least "
          + str(_closure["threshold"]) + " of " + str(SUMMARY_CONTENT["n_replicates"])
          + " organisms must satisfy all "
          + str(len(CL.CLOSURE_CRITERIA)) + " registered criteria")
    print("  threshold fixed before execution:", _closure["threshold_fixed_before_execution"])
    print("\\n  REGISTERED CAMPAIGN OUTCOME     :",
          "SUPPORTED" if _closure["campaign_level_support"] else "NOT SUPPORTED")
    print("\\n  registered conclusion:", SUMMARY_CONTENT["conclusion_this_run"])
    print("  interpretation limit :", SUMMARY_CONTENT["interpretation_limit"])
    session_note(stage="closure_reported",
                 organisms_passing_all=_closure["n_replicates_meeting_all"],
                 supported=_closure["campaign_level_support"])
""")

# ---------------------------------------------------------------------------- section 10
md("""
## 10. Deterministic trajectory preview

*Summarizes.* **The selection rule, stated before any trajectory is drawn:**

> One predeclared bout from **each** of the five organisms — the **first registered bout
> index** present in the replay records, for replicates r0, r1, r2, r3, r4, in matrix order.

Five independent organisms, one life each. Nothing is selected for being interesting,
successful, long, efficient or pretty, and no trajectory is chosen after seeing a result. The
data is read back from the same movement files a browser would load, through
`phase3f_replay.read_replay`, with hash verification on.

Trajectories, surfaces and food sources drawn here are **observer-only** drawing data. None
of it ever reached the organism's decision function.
""")

code("""
PREVIEW_SELECTION_RULE = (
    "one predeclared bout from each organism: the first registered bout index present in "
    "the replay records, for replicates 0..4 in matrix order; stated before the "
    "trajectories were drawn and never chosen after seeing a result")

PREVIEW = []
if SUMMARY_CONTENT is not None:
    _records = []
    for _job in CL.job_matrix():
        _dir = CL.completed_attempt(CAMPAIGN_DIR, _job.job_id)
        _rec = ART.read(os.path.join(_dir, CL.JOB_RECORD_FILE), verify=True)["content"]
        _records.append((_job, _dir, _rec))

    FIRST_BOUT = min(int(b["bout"]) for _, _, r in _records for b in r["replay"]["bouts"])
    for _job, _dir, _rec in _records:
        _entry = next((b for b in _rec["replay"]["bouts"]
                       if int(b["bout"]) == FIRST_BOUT), None)
        if _entry is None:
            raise RuntimeError("replicate " + str(_job.replicate)
                               + " has no bout " + str(FIRST_BOUT)
                               + "; the predeclared preview selection cannot be honoured")
        PREVIEW.append({"replicate": int(_rec["replicate"]), "bout": FIRST_BOUT,
                        "path": os.path.join(_dir, _entry["movement_file"]),
                        "outcome": _entry["outcome"], "n_feedings": _entry["n_feedings"],
                        "n_steps": _entry["n_steps"], "layout_id": _entry["layout_id"]})

    print("selection rule :", PREVIEW_SELECTION_RULE)
    print("bout index     :", FIRST_BOUT, "(the first registered bout)")
    show_table([{"replicate": "r" + str(p["replicate"]), "bout": p["bout"],
                 "layout": p["layout_id"], "outcome": p["outcome"],
                 "steps": p["n_steps"], "feedings": p["n_feedings"]} for p in PREVIEW],
               title="\\nPredeclared preview set (one life per organism):")

    import matplotlib.pyplot as plt

    _fig, _axes = plt.subplots(1, len(PREVIEW), figsize=(3.6 * len(PREVIEW), 3.8))
    _axes = np.atleast_1d(_axes)
    for _ax, _p in zip(_axes, PREVIEW):
        _c = RP.read_replay(_p["path"], verify=True)["content"]
        _w = _c["world"]
        _ax.plot([s["pose_before"]["x"] for s in _c["steps"]],
                 [s["pose_before"]["y"] for s in _c["steps"]], lw=0.8, color="#3b6ea5")
        for _surf in _w["surfaces"]:
            _v = _surf["vertices"] + [_surf["vertices"][0]]
            _ax.plot([q[0] for q in _v], [q[1] for q in _v], color="#888", lw=1.0)
        for _src in _w["sources"]:
            _ax.add_patch(plt.Circle(_src["position"], _src["radius"],
                                     color="#c46d3b", alpha=0.30))
        _fed = [(s["pose_after"]["x"], s["pose_after"]["y"])
                for s in _c["steps"] if s["events"]["feeding"]]
        if _fed:
            _ax.scatter([q[0] for q in _fed], [q[1] for q in _fed], s=40,
                        color="#2e7d32", zorder=5, label="feeding")
            _ax.legend(loc="upper right", fontsize=7)
        _ax.set_xlim(0, _w["world_bounds"]["width"])
        _ax.set_ylim(0, _w["world_bounds"]["height"])
        _ax.set_aspect("equal")
        _ax.set_title("r" + str(_p["replicate"]) + " bout " + str(_p["bout"]) + "  "
                      + str(_p["outcome"]) + " (" + str(_p["n_feedings"]) + " fed)",
                      fontsize=9)
    plt.tight_layout()
    plt.show()
    write_json(os.path.join(ENV_DIR, "preview_selection.json"),
               {"rule": PREVIEW_SELECTION_RULE, "bout_index": FIRST_BOUT,
                "selected": PREVIEW, "at": utc_now()})
    print("Observer-only drawing data, read back from the replay files exactly as a browser")
    print("would read them. None of it reached the organism's decision function.")
else:
    print("The predeclared preview is drawn once the campaign is complete and aggregated.")
    print("Selection rule, fixed now:", PREVIEW_SELECTION_RULE)
""")

# ---------------------------------------------------------------------------- section 11
md("""
## 11. Replay export

*Exports.* Builds the browser-readable replay index and schema manifest for the whole
campaign, then revalidates every exported bout: plain JSON, finite scalars, chronology, pose
and energy continuity, feeding events matching real contacts, and no latent, tensor, weight,
image or credential anywhere.

The last table is the **raw-evidence index**: where each artifact lives, at the right
experimental unit. Per-transition data stays in files and is deliberately not printed here.
""")

code("""
WEB = None
if SUMMARY_CONTENT is not None:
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
    print("\\nrevalidated", _checked, "replay bout(s): every one browser-safe and consistent.")
    print("observer-only fields are labelled and never reached the organism's decision.")

    EVIDENCE_ROWS = [
        {"evidence": "campaign registry + seed matrix", "unit": "campaign",
         "path": os.path.join(CAMPAIGN_DIR, CL.REGISTRY_FILE)},
        {"evidence": "campaign validation", "unit": "campaign",
         "path": os.path.join(CAMPAIGN_DIR, CL.VALIDATION_FILE)},
        {"evidence": "campaign summary (aggregate + closure criteria)", "unit": "campaign",
         "path": os.path.join(CAMPAIGN_DIR, CL.SUMMARY_FILE)},
        {"evidence": "replay index (browser entry point)", "unit": "campaign",
         "path": os.path.join(WEB["web_dir"], CL.REPLAY_INDEX_FILE)},
        {"evidence": "replay schema manifest", "unit": "campaign",
         "path": os.path.join(WEB["web_dir"], CL.REPLAY_MANIFEST_FILE)},
    ]
    for _job in CL.job_matrix():
        _dir = CL.completed_attempt(CAMPAIGN_DIR, _job.job_id)
        EVIDENCE_ROWS.append({"evidence": "job record + provenance (r"
                                          + str(_job.replicate) + ")",
                              "unit": "replicate",
                              "path": os.path.join(_dir, CL.JOB_RECORD_FILE)})
        EVIDENCE_ROWS.append({"evidence": "result artifact (r" + str(_job.replicate) + ")",
                              "unit": "replicate + bout",
                              "path": os.path.join(_dir, INN.RESULT_FILE)})
        EVIDENCE_ROWS.append({"evidence": "replay movement/sensory files (r"
                                          + str(_job.replicate) + ")",
                              "unit": "bout + transition",
                              "path": os.path.join(_dir, "replay")})
    show_table(EVIDENCE_ROWS, headers=["evidence", "unit", "path"],
               title="\\nRaw-evidence index:")
    session_note(stage="web_exported", n_bouts=WEB["n_bouts"])
else:
    print("The replay package is built once the campaign is complete and valid.")
""")

# ---------------------------------------------------------------------------- section 12
md("""
## 12. Closure archive

*Exports.* One portable zip of the whole campaign directory — replicate outputs, per-bout
summaries, the aggregate summary, the replay/browser payloads, the manifests and provenance,
the frozen configuration references and every hash. The archive schema is the repository's
own (`phase3f_innate_closure.archive_campaign`); the notebook invents none.

The archive is then opened and validated, its SHA-256 is recomputed independently of the
value the runner reported, and both must agree.
""")

code("""
import hashlib
import zipfile

ARCHIVE = None
if SUMMARY_CONTENT is not None:
    ARCHIVE = CL.archive_campaign(CAMPAIGN_DIR, out_path=ARCHIVE_PATH)

    with zipfile.ZipFile(ARCHIVE["archive_path"]) as _zf:
        _bad = _zf.testzip()
        if _bad is not None:
            raise RuntimeError("archive is corrupt at member " + str(_bad))
        _names = set(_zf.namelist())
    _required = [CL.REGISTRY_FILE, CL.VALIDATION_FILE, CL.SUMMARY_FILE,
                 "web_replay/" + CL.REPLAY_INDEX_FILE,
                 "web_replay/" + CL.REPLAY_MANIFEST_FILE]
    _missing = [n for n in _required if n not in _names]
    _job_records = [n for n in _names if n.endswith("/" + CL.JOB_RECORD_FILE)]
    _movements = [n for n in _names if n.endswith("_movement.json")]
    if _missing:
        raise RuntimeError("archive is missing required members: " + repr(_missing))
    if len(_job_records) < CL.N_REPLICATES:
        raise RuntimeError("archive holds " + str(len(_job_records)) + " job records; "
                           "expected at least " + str(CL.N_REPLICATES))
    if len(_movements) < CL.TOTAL_BOUTS:
        raise RuntimeError("archive holds " + str(len(_movements)) + " replay movement "
                           "files; expected at least " + str(CL.TOTAL_BOUTS))

    _digest = hashlib.sha256()
    with open(ARCHIVE["archive_path"], "rb") as _fh:
        for _chunk in iter(lambda: _fh.read(1 << 20), b""):
            _digest.update(_chunk)
    ARCHIVE_SHA256 = _digest.hexdigest()
    if ARCHIVE_SHA256 != ARCHIVE["sha256"]:
        raise RuntimeError("archive SHA-256 mismatch: recomputed " + ARCHIVE_SHA256
                           + ", runner reported " + ARCHIVE["sha256"])

    ARCHIVE_RECORD = dict(ARCHIVE, sha256_recomputed=ARCHIVE_SHA256,
                          n_job_records=len(_job_records), n_movement_files=len(_movements),
                          validated=True, created_at=utc_now())
    write_json(os.path.join(ENV_DIR, "archive_record.json"), ARCHIVE_RECORD)

    _closure = SUMMARY_CONTENT["closure"]
    print("## Closure artifact\\n")
    print("Campaign                                :", CL.CLOSURE_CAMPAIGN_ID)
    print("Pinned commit                           :", REQUIRED_RUN_COMMIT)
    print("Specification SHA-256                   :", SUMMARY_CONTENT["specification_sha256"])
    print("Replicates complete                     :",
          str(SUMMARY_CONTENT["n_replicates"]) + "/" + str(CL.N_REPLICATES))
    print("Lives complete                          :",
          str(SUMMARY_CONTENT["n_bouts"]) + "/" + str(CL.TOTAL_BOUTS))
    print("Organisms satisfying all registered criteria:",
          str(_closure["n_replicates_meeting_all"]) + "/" + str(CL.N_REPLICATES))
    print("Registered campaign outcome             :",
          "SUPPORTED" if _closure["campaign_level_support"] else "NOT SUPPORTED")
    print("Campaign summary SHA-256                :", SUMMARY["manifest_sha256"])
    print("Archive                                 :", ARCHIVE["archive_path"])
    print("Archive files                           :", ARCHIVE["n_files"])
    print("Archive size                            :",
          str(round(ARCHIVE["size_bytes"] / 1e6, 2)) + " MB ("
          + str(ARCHIVE["size_bytes"]) + " bytes)")
    print("SHA-256                                 :", ARCHIVE_SHA256)
    session_note(stage="archived", sha256=ARCHIVE_SHA256)

    print("\\nNothing above is interpreted beyond the registered rule. Scientific reading,")
    print("the closing report and any source-control action happen separately, by hand,")
    print("after this run. This notebook made no commit, no push, no tag, and no change to")
    print("simbionte.org.")
else:
    print("The closure archive is created once the campaign is complete and aggregated.")
""")


def main() -> None:
    nb = new_notebook(cells=CELLS, metadata={
        "accelerator": "GPU",
        "colab": {"provenance": [], "toc_visible": True},
        "kernelspec": {"display_name": "Python 3", "name": "python3"},
        "language_info": {"name": "python"},
    })
    nbformat.validate(nb)
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "swm_phase3f_innate_foraging_v0_2_colab.ipynb")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        nbformat.write(nb, fh)
    print("wrote", path, "(" + str(len(CELLS)) + " cells)")


if __name__ == "__main__":
    main()
