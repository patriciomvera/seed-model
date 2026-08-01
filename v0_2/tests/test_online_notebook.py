"""Static gates on the Colab campaign notebook.

The notebook is executable infrastructure, so it is tested like the rest: schema validity,
every Python cell compiling, no committed outputs or secrets, the correct commit pin, and —
most importantly — the *operational* contract the campaign depends on. Nothing here executes
the notebook, Colab, the GPU smoke test, or any formal run.
"""

from __future__ import annotations

import ast
import json
import pathlib
import re

import pytest

from seed_world import online_campaign as CAMP
from seed_world import online_config as cfg

NOTEBOOK = (pathlib.Path(__file__).resolve().parents[2] / "notebooks"
            / "swm_online_random_walk_bridge_v1_colab.ipynb")

#: The commit the notebook must pin: the executable implementation, not itself.
RUNNER_COMMIT = "08f47632b1129cbb864012d847f4da37881d3151"
#: Superseded pin that must never reappear.
OLD_COMMIT = "66f4e15e2deb636f9a2f5008b4e9fbb7a0f1ae5a"


@pytest.fixture(scope="module")
def nb():
    return json.loads(NOTEBOOK.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def code_cells(nb):
    return [c for c in nb["cells"] if c["cell_type"] == "code"]


@pytest.fixture(scope="module")
def code_text(code_cells):
    return "\n".join("".join(c["source"]) for c in code_cells)


@pytest.fixture(scope="module")
def all_text(nb):
    return "\n".join("".join(c["source"]) for c in nb["cells"])


# ======================================================================
# Schema and hygiene
# ======================================================================

def test_notebook_exists_and_has_a_valid_schema():
    assert NOTEBOOK.is_file()
    nbformat = pytest.importorskip("nbformat")
    nbformat.validate(nbformat.reads(NOTEBOOK.read_text(encoding="utf-8"), as_version=4))


def test_every_python_cell_compiles(code_cells):
    for i, cell in enumerate(code_cells):
        src = "\n".join(l for l in "".join(cell["source"]).splitlines()
                        if not l.strip().startswith("# @title"))
        try:
            compile(src, f"<cell {i}>", "exec")
        except SyntaxError as exc:            # pragma: no cover - failure path
            pytest.fail(f"code cell {i} does not compile: {exc}")


def test_no_outputs_execution_counts_or_widget_state(nb, code_cells):
    assert not any(c.get("outputs") for c in code_cells)
    assert not any(c.get("execution_count") is not None for c in code_cells)
    assert "widgets" not in nb["metadata"]
    assert set(nb["metadata"]) == {"accelerator", "colab", "kernelspec", "language_info"}
    assert nb["metadata"]["accelerator"] == "GPU"


def test_no_secrets_or_credentials(all_text, code_text):
    for needle in ("ghp_", "github_pat_", "PRIVATE KEY", "AKIA"):
        assert needle not in all_text
    for leak in ("print(_token", "print(GITHUB_TOKEN", "print(_auth_url"):
        assert leak not in code_text
    assert 'set-url", "origin", REPO_PUBLIC_URL' in code_text, "token scrubbed from the remote"


def test_no_shell_true_and_no_git_writes(code_text):
    assert "shell=True" not in code_text
    assert not re.search(r'"(push|commit|merge|rebase|reset)"\s*,', code_text)


# ======================================================================
# The pin
# ======================================================================

def test_pins_the_runner_commit_and_not_the_old_one(code_text):
    assert f'REQUIRED_RUN_COMMIT = "{RUNNER_COMMIT}"' in code_text
    assert OLD_COMMIT not in code_text, "the superseded pin must not reappear"


def test_pins_the_frozen_protocol_and_encoder(code_text):
    from seed_world import online_run as ORUN
    from seed_world.encoder_guard import COMMITTED_ENCODER_PARAM_SHA256
    assert f'PROTOCOL_VERSION = "{cfg.PROTOCOL_VERSION}"' in code_text
    assert ORUN.registered_protocol_sha256() in code_text
    assert COMMITTED_ENCODER_PARAM_SHA256 in code_text


def test_no_stale_formal_blocker_text(all_text):
    lowered = all_text.lower()
    for stale in ("known blocker", "cannot start a formal run",
                  "this tool does not start one",
                  "one formal run of one arm and one replicate",
                  "refused without a separate authorization"):
        assert stale not in lowered, f"stale blocker wording present: {stale!r}"


# ======================================================================
# Configuration surface
# ======================================================================

def test_user_configuration_has_no_arm_or_replicate(code_cells):
    config_src = "".join(code_cells[0]["source"])
    assert "RUN_MODE" in config_src and "FORMAL_CAMPAIGN_AUTHORIZED" in config_src
    assert "DRIVE_ROOT" in config_src
    for banned in ("ARM =", "ARM=", "REPLICATE_ID"):
        assert banned not in config_src, f"{banned!r} must not be a user input"


def test_no_arm_or_replicate_is_selected_anywhere(code_text):
    assert not re.search(r'^\s*ARM\s*=', code_text, re.M)
    assert not re.search(r'^\s*REPLICATE_ID\s*=', code_text, re.M)
    assert "--arm" not in code_text and "--replicate" not in code_text, \
        "the campaign derives the matrix; the notebook never names a job"


def test_defaults_are_smoke_only_and_unauthorized(code_text):
    assert 'RUN_MODE = "smoke_only"' in code_text
    assert "FORMAL_CAMPAIGN_AUTHORIZED = False" in code_text


def test_modes_are_exactly_the_two_documented(code_text):
    assert 'VALID_MODES = ("smoke_only", "formal_campaign")' in code_text


# ======================================================================
# Smoke / formal separation
# ======================================================================

def test_smoke_runs_once_covering_both_arms_and_is_labelled_both_arms(code_text):
    assert '"smoke", "--out-dir", SMOKE_OUT, "--encoder", "real"' in code_text
    assert 'SMOKE_OUT = os.path.join(SMOKE_DIR, "both-arms")' in code_text
    assert '"engineering_smoke"' in code_text
    assert "both_arms_covered" in code_text
    assert not re.search(r'SMOKE_DIR.*replicate-', code_text), \
        "the smoke test must never be labelled as a replicate"


def test_smoke_keeps_the_non_scientific_marker(code_text, all_text):
    assert "SMOKE_MARKER" in code_text
    assert "NON-SCIENTIFIC ENGINEERING SMOKE TEST — DO NOT AGGREGATE" in all_text


def test_smoke_only_mode_creates_no_formal_job(code_text):
    assert 'if RUN_MODE != "formal_campaign":' in code_text
    assert 'CAMPAIGN_REFUSALS.append(f"RUN_MODE is {RUN_MODE!r}, not \'formal_campaign\'")' \
        in code_text


# ======================================================================
# Campaign automation
# ======================================================================

def test_campaign_requires_authorization_and_a_passing_smoke(code_text):
    assert 'CAMPAIGN_REFUSALS.append("FORMAL_CAMPAIGN_AUTHORIZED is False")' in code_text
    assert 'if not globals().get("GPU_SMOKE_OK", False):' in code_text
    assert 'the GPU smoke test did not pass in this runtime' in code_text
    assert "if CAMPAIGN_REFUSALS:" in code_text


def test_smoke_cell_precedes_the_campaign_cell(code_cells):
    srcs = ["".join(c["source"]) for c in code_cells]
    smoke = next(i for i, s in enumerate(srcs) if "SMOKE_CMD = [" in s)
    verify = next(i for i, s in enumerate(srcs) if "GPU_SMOKE_OK = all(" in s)
    campaign = next(i for i, s in enumerate(srcs) if "CAMPAIGN_CMD = [" in s)
    assert smoke < verify < campaign, "the smoke test must run and be verified first"


def test_campaign_invokes_the_repository_orchestrator(code_text):
    assert 'RUNNER, "campaign"' in code_text
    assert '"--campaign-dir", CAMPAIGN_DIR' in code_text
    assert "OCFG.FORMAL_CONFIRMATION_TOKEN" in code_text
    assert '"--protocol-sha256", PROTOCOL_SHA256' in code_text


def test_notebook_does_not_reimplement_recovery(code_text):
    """Recovery lives in the repository module, not in the notebook."""
    for owned_by_the_module in ("def run_campaign", "def scan_campaign", "class CampaignLock",
                                "RUN_COMPLETE.json\", \"w\"", "def job_is_complete"):
        assert owned_by_the_module not in code_text
    assert "CAMP.scan_campaign(" in code_text, "it reads durable state through the module"


def test_no_manual_pause_between_jobs(code_text):
    for interactive in ("input(", "getpass", "IPython.display.clear_output(wait",
                        "time.sleep(", "confirm between"):
        assert interactive not in code_text
    assert not re.search(r'for\s+\w*(rep|replicate|arm)\w*\s+in', code_text), \
        "the notebook must not iterate jobs itself; the orchestrator does"


def test_campaign_directory_is_stable_and_keyed_by_identity(code_text):
    assert 'f"{PROTOCOL_VERSION}_{PROTOCOL_SHA256[:8]}_{REQUIRED_RUN_COMMIT[:7]}"' in code_text
    assert "os.makedirs(CAMPAIGN_DIR, exist_ok=True)" in code_text, "reopenable by design"
    assert "os.makedirs(SMOKE_DIR, exist_ok=False)" in code_text, "smoke dir always fresh"


def test_gpu_is_required_and_never_silently_bypassed(code_text):
    assert "torch.cuda.is_available()" in code_text
    assert "must not fall back to CPU" in code_text


def test_summary_covers_all_ten_jobs(code_text):
    assert "CAMP.summary_table(STATUS)" in code_text
    assert len(CAMP.build_matrix()) == 10
    table = CAMP.summary_table({"jobs": [{**j.as_record(), "status": "pending",
                                          "n_attempts": 0, "complete_attempt": None}
                                         for j in CAMP.build_matrix()],
                                "n_complete": 0, "n_jobs": 10, "n_pending": 10})
    assert len([l for l in table.splitlines() if "replicate-" in l]) == 10


# ======================================================================
# Scientific boundaries
# ======================================================================

def test_no_confirmatory_access(all_text, code_text):
    assert "confirmatory_sealed" in code_text
    assert "confirmatory_payload_opened" in code_text
    assert "ROLE_CONFIRMATORY" in code_text, "read only to assert the seal holds"
    assert "load_eval_transitions" not in all_text
    assert '"test"' not in code_text


def test_no_cross_version_aggregate_is_built(all_text, code_text):
    lowered = all_text.lower()
    for phrase in ("learned faster", "95% faster", "aggregate score", "combined loss",
                   "shared loss curve", "winner"):
        if phrase in lowered:
            idx = lowered.index(phrase)
            window = lowered[max(0, idx - 220): idx + 120]
            assert any(neg in window for neg in
                       ("prohibit", "never", "no ", "not ")), \
                f"{phrase!r} appears without a prohibition context"
    # The notebook must build no chart or aggregate of its own. It only *displays* figures
    # the runner already produced. ("matplotlib" appears once, in the dependency-install
    # list, because the runner needs it — that is not the notebook plotting.)
    for builder in ("plt.", "pyplot", ".plot(", "np.mean(", "np.average(", "pd.DataFrame",
                    "subplots("):
        assert builder not in code_text, f"the notebook must not build {builder!r}"
    matplotlib_lines = [l for l in code_text.splitlines() if "matplotlib" in l]
    assert all("importlib" in l or '("matplotlib", "matplotlib")' in l
               for l in matplotlib_lines),         f"matplotlib must appear only in the dependency-install list, saw: {matplotlib_lines}"
    assert "display(Image(" in code_text, "figures are displayed, never recomputed"


def test_no_replay_plateau_or_early_stopping_logic(all_text):
    for banned in ("N_PER_LAYOUT", "generate_train_replay", "is_plateaued", "run_training",
                   "TP.run_training", "prediction_error_sequence", "5b0961b"):
        assert banned not in all_text
