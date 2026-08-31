"""Static gates on the Phase 3-F innate-foraging closure Colab notebook.

The notebook is executable infrastructure, so it is tested like the rest of the repository:
schema validity, **real line breaks in every cell**, every Python cell compiling, no committed
outputs or secrets, the correct commit pin, the registered campaign identifiers, and the
operational contract the closure campaign depends on. Nothing here executes the notebook,
Colab, the GPU, the encoder, or any replicate.

The line-break gates exist because a previous generator serialized cell sources with
``text.split("\\n")``, dropping the terminators nbformat requires. Every reader then joined the
lines into one unreadable line (``import osimport json...``) and the notebook would not run.
:func:`test_no_code_cell_is_collapsed_into_one_line` and its neighbours fail if that returns.
"""

from __future__ import annotations

import ast
import json
import pathlib
import re

import pytest

from seed_world import phase3f_innate as INN
from seed_world import phase3f_innate_closure as CL
from seed_world import phase3f_instinct as INST
from seed_world import phase3f_replay as RP
from seed_world import phase3f_energy_config as cfg
from seed_world.encoder_guard import COMMITTED_ENCODER_PARAM_SHA256

ROOT = pathlib.Path(__file__).resolve().parents[2]
NOTEBOOK = ROOT / "notebooks" / "swm_phase3f_innate_foraging_v0_2_colab.ipynb"
BUILDER = ROOT / "notebooks" / "_nb_build_phase3f_closure.py"

#: The commit the notebook must pin: the closure implementation, not the notebook itself.
RUNNER_COMMIT = "11e52559703f82a46c7f9bde8d6878cead570b49"

#: The twelve operational sections, in order.
SECTIONS = (
    "## 1. Campaign contract",
    "## 2. Colab configuration",
    "## 3. Repository checkout",
    "## 4. Frozen-contract verification",
    "## 5. Replicate matrix",
    "## 6. Run / resume organisms",
    "## 7. Validate outputs",
    "## 8. Aggregate campaign",
    "## 9. Registered closure criteria",
    "## 10. Deterministic trajectory preview",
    "## 11. Replay export",
    "## 12. Closure archive",
)


@pytest.fixture(scope="module")
def raw():
    return NOTEBOOK.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def nb(raw):
    return json.loads(raw)


@pytest.fixture(scope="module")
def code_cells(nb):
    return [c for c in nb["cells"] if c["cell_type"] == "code"]


@pytest.fixture(scope="module")
def markdown_cells(nb):
    return [c for c in nb["cells"] if c["cell_type"] == "markdown"]


@pytest.fixture(scope="module")
def code_text(code_cells):
    return "\n".join("".join(c["source"]) for c in code_cells)


@pytest.fixture(scope="module")
def all_text(nb):
    return "\n".join("".join(c["source"]) for c in nb["cells"])


def _python_source(cell):
    """One code cell's source, with Colab form titles, magics and shell lines removed."""
    return "\n".join(l for l in "".join(cell["source"]).splitlines()
                     if not l.strip().startswith(("# @title", "%", "!")))


# ======================================================================
# Schema, serialization and hygiene
# ======================================================================

def test_notebook_exists_and_has_a_valid_schema(raw):
    assert NOTEBOOK.is_file()
    nbformat = pytest.importorskip("nbformat")
    nbformat.validate(nbformat.reads(raw, as_version=4))


def test_every_cell_source_is_a_list_of_newline_terminated_lines(nb):
    """The exact defect that made the previous notebook unexecutable."""
    for i, cell in enumerate(nb["cells"]):
        source = cell["source"]
        assert isinstance(source, list), f"cell {i}: source must be a list of lines"
        for k, line in enumerate(source[:-1]):
            assert line.endswith("\n"), (
                f"cell {i} line {k} has no newline terminator: {line[:60]!r}. "
                "Every reader will join this cell into one unreadable line.")


def test_no_code_cell_is_collapsed_into_one_line(code_cells):
    for i, cell in enumerate(code_cells):
        source = "".join(cell["source"])
        if len(cell["source"]) <= 1:
            continue
        assert "\n" in source, f"code cell {i} collapsed into a single line"
        assert len(source.splitlines()) > 1, f"code cell {i} collapsed into a single line"


def test_no_statements_are_welded_together(all_text):
    """The signature of a lost newline: two statements fused with no separator."""
    for pattern in (r"import \w+import ", r"\bosimport\b", r"from \w+ import \w+import ",
                    r"\)def ", r"\)print\(", r":\s*return \w+import "):
        match = re.search(pattern, all_text)
        assert match is None, f"welded source {pattern!r} -> {match.group(0)!r}"


def test_markdown_keeps_its_line_structure(markdown_cells):
    for i, cell in enumerate(markdown_cells):
        text = "".join(cell["source"])
        if len(cell["source"]) > 1:
            assert "\n" in text, f"markdown cell {i} collapsed into a single line"


def test_every_python_cell_compiles(code_cells):
    for i, cell in enumerate(code_cells):
        try:
            ast.parse(_python_source(cell), filename=f"<cell {i}>")
        except SyntaxError as exc:            # pragma: no cover - failure path
            pytest.fail(f"code cell {i} does not parse: {exc}")


def test_no_outputs_execution_counts_or_widget_state(nb, code_cells):
    assert not any(c.get("outputs") for c in code_cells)
    assert not any(c.get("execution_count") is not None for c in code_cells)
    assert "widgets" not in nb["metadata"]
    assert set(nb["metadata"]) == {"accelerator", "colab", "kernelspec", "language_info"}
    assert nb["metadata"]["accelerator"] == "GPU"


def test_the_builder_uses_nbformat_and_not_string_splitting():
    source = BUILDER.read_text(encoding="utf-8")
    assert "import nbformat" in source
    assert "nbformat.write(" in source
    assert 'split("\\n")' not in source.split('"""', 2)[2], \
        "cell sources must never be built by splitting on newlines without terminators"


def test_no_secrets_or_credentials(all_text, code_text):
    for needle in ("ghp_", "github_pat_", "PRIVATE KEY", "AKIA"):
        assert needle not in all_text
    for leak in ("print(_token", "print(GITHUB_TOKEN", "print(_auth_url"):
        assert leak not in code_text
    assert 'set-url", "origin", REPO_PUBLIC_URL' in code_text, "token scrubbed from the remote"


# ======================================================================
# Structure and readability
# ======================================================================

def test_the_title_names_the_phase_and_the_closure(markdown_cells):
    first = "".join(markdown_cells[0]["source"]).lstrip()
    assert first.startswith("# Seed Model v0.2 — Phase 3F Innate Foraging Closure")
    assert "operational wrapper" in first


def test_the_twelve_sections_are_present_and_in_order(all_text):
    positions = []
    for heading in SECTIONS:
        assert heading in all_text, f"missing section heading: {heading}"
        positions.append(all_text.index(heading))
    assert positions == sorted(positions), "sections are out of order"


def test_the_notebook_declares_itself_a_thin_wrapper(all_text):
    assert "phase3f_innate_closure.py" in all_text
    flat = " ".join(all_text.lower().split())
    assert "nothing scientific is defined, computed or configurable here" in flat


# ======================================================================
# The frozen contract
# ======================================================================

def test_pins_the_implementation_commit(code_text):
    assert f'REQUIRED_RUN_COMMIT = "{RUNNER_COMMIT}"' in code_text


def test_the_frozen_constants_match_the_repository(code_text):
    """Every duplicated value must be the authoritative one, spelled exactly."""
    expected = {
        "CAMPAIGN_ID": CL.CLOSURE_CAMPAIGN_ID,
        "SPECIFICATION_SHA256": CL.specification_sha256(),
        "SEED_REGISTRY_SHA256": CL.seed_registry_sha256(),
        "FROZEN_CONFIG_SHA256": CL.frozen_configuration_sha256(),
        "INSTINCT_MANIFEST_SHA256": INST.manifest_hash(),
        "SETTINGS_SHA256": cfg.settings_sha256(),
        "EXPECTED_ENCODER_PARAM_SHA256": COMMITTED_ENCODER_PARAM_SHA256,
        "REPLAY_SCHEMA_VERSION": RP.REPLAY_SCHEMA_VERSION,
        "INSTINCT_POLICY_SOURCE": INST.POLICY_SOURCE,
        "ENCODER_IDENTITY": CL.specification_record()["content"]["encoder"],
    }
    for name, value in expected.items():
        assert f'{name} = "{value}"' in code_text, f"{name} must be {value!r}"
    for name, value in (("N_REPLICATES", CL.N_REPLICATES),
                        ("BOUTS_PER_REPLICATE", CL.BOUTS_PER_REPLICATE),
                        ("TOTAL_LIVES", CL.TOTAL_BOUTS),
                        ("MIN_ORGANISMS_MEETING_ALL_CRITERIA",
                         CL.MIN_REPLICATES_MEETING_CLOSURE)):
        assert f"{name} = {value}" in code_text, f"{name} must be {value}"


def test_the_campaign_is_five_organisms_eight_bouts_forty_lives():
    assert (CL.N_REPLICATES, CL.BOUTS_PER_REPLICATE, CL.TOTAL_BOUTS) == (5, 8, 40)
    assert CL.MIN_REPLICATES_MEETING_CLOSURE == 3
    assert len(CL.CLOSURE_CRITERIA) == 5
    assert CL.BOUTS_PER_REPLICATE == INN.INNATE_EPISODES


def test_every_frozen_constant_is_asserted_against_the_clone(code_text):
    for check in ("head_is_pinned_commit", "campaign_id", "specification_sha256",
                  "seed_registry_sha256", "frozen_configuration_sha256", "settings_sha256",
                  "instinct_manifest_sha256", "instinct_policy_source",
                  "replay_schema_version", "n_replicates", "bouts_per_replicate",
                  "total_lives", "aggregation_rule", "five_registered_closure_criteria",
                  "encoder_identity", "behavioural_food_memory_disabled",
                  "learned_selector_may_not_replace_instinct", "no_parameter_drift",
                  "working_tree_clean", "encoder_committed_hash_matches_contract"):
        assert f'"{check}"' in code_text, f"verification is missing the {check!r} check"
    assert "raise RuntimeError(" in code_text
    assert "frozen-contract verification FAILED" in code_text, "it must fail loudly"


def test_verification_stops_rather_than_warning(code_cells, code_text):
    """No verification failure may be downgraded to a printed warning."""
    assert 'if FAILED:' in code_text
    verify = next(s for s in ("".join(c["source"]) for c in code_cells)
                  if "FAILED = sorted(" in s)
    tail = verify.split("if FAILED:", 1)[1]
    assert "raise RuntimeError(" in tail.split("\n\n", 1)[0]


# ======================================================================
# The notebook owns no science
# ======================================================================

def test_no_seed_is_written_in_the_notebook(all_text):
    for bundle in CL.SEED_REGISTRY:
        if bundle.origin == CL.REFERENCE_ORIGIN:
            continue
        assert str(bundle.world_seed) not in all_text, "seeds come from the registry only"
        assert str(bundle.model_seed) not in all_text


def test_no_seed_replicate_or_science_flag_is_selected(code_cells, code_text):
    assert not re.search(r"^\s*(WORLD_SEED|MODEL_SEED|SEED)\s*=", code_text, re.M)
    command = next(s for s in ("".join(c["source"]) for c in code_cells)
                   if "CAMPAIGN_CMD = [" in s)
    built = command.split("CAMPAIGN_CMD = [", 1)[1].split("]", 1)[0]
    for banned in ("--seed", "--bouts", "--horizon", "--epsilon", "--condition",
                   "--layouts", "--memory", "--threshold", "--replicate"):
        assert banned not in built, f"{banned} must never be passed to the runner"
    assert "SCIENTIFIC_FLAGS = {" in code_text, "the CLI surface is checked, not assumed"


def test_the_notebook_does_not_reimplement_the_experiment(code_text):
    for owned_by_the_repository in ("def run_replicate", "def run_campaign",
                                    "def summarize_campaign", "def validate_campaign",
                                    "def functional_closure", "def replicate_summary",
                                    "def archive_campaign", "def export_web",
                                    "def assert_job_validity", "def derive_seed"):
        assert owned_by_the_repository not in code_text, \
            f"{owned_by_the_repository} belongs to the repository, not the notebook"
    for authoritative in ("CL.run_campaign", "CL.campaign_status", "CL.validate_campaign",
                          "CL.summarize_campaign", "CL.export_web", "CL.archive_campaign",
                          "CL.job_matrix", "CL.CLOSURE_CRITERIA"):
        assert authoritative in code_text or authoritative.replace("CL.run_campaign",
                                                                  '"campaign"') in code_text


def test_closure_pass_fail_is_read_and_never_recomputed(code_text):
    assert '_rec["closure_criteria"][_c]' in code_text, "pass/fail is read from the summary"
    assert '_by_rep[_r]["closure_criteria"][_c]' in code_text
    assert '_closure["campaign_level_support"]' in code_text
    assert '_closure["n_replicates_meeting_all"]' in code_text
    assert "NEVER decides pass/fail" in code_text
    for invented in ("if median_cue_offset", "> 0.5", "threshold =", "THRESHOLD ="):
        assert invented not in code_text, f"the notebook must not encode {invented!r}"


def test_the_criteria_display_refuses_if_the_registered_criteria_change(code_text):
    assert "set(CRITERION_EVIDENCE) != set(CL.CLOSURE_CRITERIA)" in code_text
    assert "the registered closure criteria changed" in code_text
    for criterion in CL.CLOSURE_CRITERIA:
        assert criterion in code_text, f"{criterion} must appear in the display map"


def test_organism_and_campaign_closure_are_never_conflated(all_text, code_text):
    assert "criteria_passed = " in code_text
    assert "organisms_passing_all_criteria = " in code_text
    assert "SUPPORTED" in code_text and "NOT SUPPORTED" in code_text
    lowered = all_text.lower()
    for editorial in ("almost supported", "promising", "nearly supported", "trending",
                      "encouraging result"):
        assert editorial not in lowered, f"outcome-neutral reporting only: {editorial!r}"


# ======================================================================
# The operational contract
# ======================================================================

def test_the_only_editable_cell_holds_operational_settings_only(code_cells):
    form = next(s for s in ("".join(c["source"]) for c in code_cells) if "@param" in s)
    assert form.count("@param") == 4
    for operational in ("DRIVE_ROOT", "MOUNT_DRIVE", "RUN_MODE",
                        "CLOSURE_CAMPAIGN_AUTHORIZED"):
        assert operational in form
    for scientific in ("SEED", "BOUTS", "EPISODES", "HORIZON", "EPSILON", "CONDITION",
                       "LAYOUT", "MEMORY", "THRESHOLD", "REPLICATE"):
        assert f"{scientific} =" not in form, f"{scientific} must not be a Colab form field"
    assert sum(1 for c in code_cells if "@param" in "".join(c["source"])) == 1


def test_defaults_are_verify_only_and_unauthorized(code_text):
    assert 'RUN_MODE = "verify_only"' in code_text
    assert "CLOSURE_CAMPAIGN_AUTHORIZED = False" in code_text
    assert 'VALID_MODES = ("verify_only", "closure_campaign")' in code_text


def test_the_campaign_requires_authorization_and_a_passing_preflight(code_text):
    assert 'CAMPAIGN_REFUSALS.append("CLOSURE_CAMPAIGN_AUTHORIZED is False")' in code_text
    assert 'if not globals().get("PREFLIGHT_OK", False):' in code_text
    assert "if CAMPAIGN_REFUSALS:" in code_text


def test_the_notebook_cannot_write_to_source_control(code_text):
    assert "GIT_FORBIDDEN = (" in code_text
    for forbidden in ("commit", "push", "tag", "merge", "rebase", "reset", "branch"):
        assert f'"{forbidden}"' in code_text, f"{forbidden} must be refused by the guard"
    assert "args[0] in GIT_FORBIDDEN" in code_text
    assert "raise PermissionError(" in code_text
    for write in ('git("commit"', 'git("push"', 'git("tag"', 'git("merge"', 'git("reset"'):
        assert write not in code_text
    assert "shell=True" not in code_text
    assert "no change to" in code_text and "simbionte.org" in code_text


def test_the_matrix_is_shown_before_the_campaign_runs(code_cells):
    sources = ["".join(c["source"]) for c in code_cells]
    matrix = next(i for i, s in enumerate(sources) if "MATRIX_ROWS = []" in s)
    resume = next(i for i, s in enumerate(sources) if "def resume_plan(" in s)
    run = next(i for i, s in enumerate(sources) if "CAMPAIGN_REFUSALS = []" in s)
    assert matrix < resume < run, "the committed matrix must be displayed before execution"


def test_the_matrix_lists_all_five_registered_organisms(code_text):
    assert "for _job in CL.job_matrix():" in code_text
    assert "local-probe reproduction" in code_text
    assert "independent replicate" in code_text
    assert "CL.REFERENCE_ORIGIN" in code_text


def test_resume_reuses_valid_results_and_reruns_only_the_missing(code_text):
    assert "CL.campaign_status(campaign_dir)" in code_text
    assert "validated existing result - reused" in code_text
    assert "missing - running" in code_text
    assert "incomplete - running" in code_text
    assert 'STATUS_BEFORE["n_pending"] == 0' in code_text, "a complete campaign reruns nothing"


def test_the_campaign_directory_is_stable_and_keyed_by_identity(code_text):
    assert 'CAMPAIGN_ID + "_" + SPECIFICATION_SHA256[:8] + "_" + REQUIRED_RUN_COMMIT[:7]' \
        in code_text
    assert "os.makedirs(CAMPAIGN_DIR, exist_ok=True)" in code_text, "reopenable by design"


def test_the_campaign_invokes_the_repository_runner(code_text):
    assert 'RUNNER, "campaign"' in code_text
    assert '"--campaign-dir", CAMPAIGN_DIR' in code_text
    assert '"--encoder", "real"' in code_text
    assert "tools/run_phase_3f_innate_closure.py" in code_text


def test_the_runner_cli_exposes_no_scientific_flag():
    """The check the notebook performs, performed here too, against the real parser."""
    import importlib.util

    path = ROOT / "v0_2" / "tools" / "run_phase_3f_innate_closure.py"
    spec = importlib.util.spec_from_file_location("_p3f_closure_runner_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    flags = module.option_strings()
    assert not (flags & {"--seed", "--bouts", "--horizon", "--epsilon", "--condition",
                         "--layouts", "--memory", "--token", "--threshold"})
    assert "--replicate" in flags


def test_gpu_is_required_and_never_silently_bypassed(code_text):
    assert "torch.cuda.is_available()" in code_text
    assert "must not fall back to CPU" in code_text


def test_no_manual_pause_or_hand_iteration_of_jobs(code_text):
    for interactive in ("input(", "getpass", "time.sleep("):
        assert interactive not in code_text
    assert not re.search(r"^\s*for\s+\w*replicate\w*\s+in", code_text, re.M), \
        "the runner iterates the registered jobs, not the notebook"


# ======================================================================
# Preview, evidence and archive
# ======================================================================

def test_the_preview_is_one_predeclared_bout_per_organism(code_text, all_text):
    assert "PREVIEW_SELECTION_RULE = (" in code_text
    assert "one predeclared bout from each organism" in code_text
    assert "FIRST_BOUT = min(" in code_text
    assert "for _job in CL.job_matrix():" in code_text
    assert "[:4]" not in code_text, "the old first-four-bouts-of-one-organism preview is gone"
    lowered = all_text.lower()
    assert "never chosen after seeing a result" in lowered
    rule_at = all_text.index("PREVIEW_SELECTION_RULE")
    heading_at = all_text.index("## 10. Deterministic trajectory preview")
    assert heading_at < rule_at, "the selection rule is stated before the trajectories"


def test_raw_evidence_is_indexed_at_the_right_unit(code_text):
    assert "EVIDENCE_ROWS = [" in code_text
    for artifact in ("CL.REGISTRY_FILE", "CL.VALIDATION_FILE", "CL.SUMMARY_FILE",
                     "CL.REPLAY_INDEX_FILE", "CL.REPLAY_MANIFEST_FILE",
                     "CL.JOB_RECORD_FILE", "INN.RESULT_FILE"):
        assert artifact in code_text, f"{artifact} must be reachable from the notebook"
    assert '"unit": "campaign"' in code_text and '"unit": "replicate"' in code_text


def test_the_archive_uses_the_repository_schema_and_is_verified(code_text):
    assert "CL.archive_campaign(CAMPAIGN_DIR, out_path=ARCHIVE_PATH)" in code_text
    assert "zipfile.ZipFile(" in code_text and ".testzip()" in code_text
    assert "hashlib.sha256()" in code_text
    assert "archive SHA-256 mismatch" in code_text
    for line in ("Campaign  ", "Pinned commit", "Replicates complete", "Lives complete",
                 "Organisms satisfying all registered criteria",
                 "Registered campaign outcome", "Archive  ", "SHA-256  "):
        assert line in code_text, f"the closure artifact block is missing {line!r}"


def test_the_archive_requires_every_registered_job_and_life(code_text):
    assert "len(_job_records) < CL.N_REPLICATES" in code_text
    assert "len(_movements) < CL.TOTAL_BOUTS" in code_text


def test_the_prohibited_claims_are_not_made(all_text):
    lowered = all_text.lower()
    for claim in ("learned food recognition", "general foraging competence",
                  "artificial general intelligence", "the agent understands"):
        if claim in lowered:
            index = lowered.index(claim)
            window = lowered[max(0, index - 240):index + 120]
            assert any(neg in window for neg in ("not", "never", "no ", "prohibit")), \
                f"{claim!r} appears without its prohibition context"
