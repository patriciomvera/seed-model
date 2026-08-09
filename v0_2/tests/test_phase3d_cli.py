"""The Phase 3-D CLI: safe defaults, no scientific parameter in a flag, and a shut door.

The entry point is the surface a hurried operator actually touches, so what it does by
default — and what it refuses — matters as much as the library beneath it.
"""

from __future__ import annotations

import json
import os
import sys

import pytest

from seed_world import phase3d_artifacts as ART
from seed_world import phase3d_config as cfg

_TOOLS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools")
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)

import run_phase_3d as CLI      # noqa: E402


def test_the_default_command_is_the_smoke_not_a_discovery_run(tmp_path, monkeypatch):
    """Protects the safe default: an operator who types nothing cannot start a campaign."""
    assert cfg.DEFAULT_MODE == cfg.MODE_SMOKE
    called = {}

    def spy(args):
        called["command"] = args.command
        return 0

    monkeypatch.setattr(CLI, "cmd_smoke", spy)
    monkeypatch.setattr(CLI, "cmd_discovery",
                        lambda a: pytest.fail("the default must never be discovery"))
    assert CLI.main([]) == 0
    assert called["command"] == cfg.MODE_SMOKE


def test_verify_reports_every_discovery_blocker(capsys):
    """Protects the operator's first look: the blockers must be visible without a run."""
    assert CLI.main(["verify"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["discovery_runnable"] is False
    assert report["protocol_status"] == "DRAFT_NOT_FROZEN"
    assert len(report["discovery_blockers"]) >= 1 + len(cfg.DECISION_KEYS)
    assert report["right_censoring"]["n_at_ceiling"] == 3
    assert report["prior_bank_disjointness"]["disjoint"] is True
    assert report["layout_bank"] == cfg.CANDIDATE_SPLIT_SIZES


def test_discovery_refuses_and_returns_a_nonzero_status(capsys):
    """Protects the shut door, through the path an operator would actually take."""
    assert CLI.main(["discovery"]) == 2
    out = capsys.readouterr().out
    assert out.startswith("REFUSED:")
    assert "DRAFT_NOT_FROZEN" in out
    assert "confirmation token" in out


def test_discovery_still_refuses_when_a_confirmation_token_is_supplied(capsys, tmp_path):
    """Protects against a token alone being mistaken for authorization."""
    approvals = tmp_path / "approvals.json"
    approvals.write_text(json.dumps(
        {k: {"status": cfg.APPROVAL_APPROVED, "approved_by": "Pato",
             "approved_on": "2026-08-09", "value": cfg.candidate(k)}
         for k in cfg.DECISION_KEYS}), encoding="utf-8")
    assert CLI.main(["discovery", "--confirm", cfg.DISCOVERY_CONFIRMATION_TOKEN,
                     "--approvals", str(approvals)]) == 2
    out = capsys.readouterr().out
    assert "REFUSED" in out
    assert "checkpoint provenance incomplete" in out


def test_no_flag_can_set_a_scientific_parameter():
    """Protects the rule that scientific values come from hashed configuration, not argv.

    The shape flags exist so the non-scientific smoke can be small. None of them names the
    movement law, the velocity distribution, the boundary rule, the object geometry, the
    exposure, the layout counts, the checkpoint set, or the shuffle construction.
    """
    import argparse
    parser_flags = set()

    original = argparse.ArgumentParser.add_argument

    def spy(self, *args, **kw):
        for a in args:
            if isinstance(a, str) and a.startswith("--"):
                parser_flags.add(a)
        return original(self, *args, **kw)

    argparse.ArgumentParser.add_argument = spy
    try:
        with pytest.raises(SystemExit):
            CLI.main(["--help"])
    finally:
        argparse.ArgumentParser.add_argument = original

    forbidden = {"--movement-law", "--speed-min", "--speed-max", "--boundary",
                 "--object-side", "--velocity", "--exposure", "--n-transitions-per-layout",
                 "--checkpoint-set", "--shuffle-construction", "--allow-identity-permutation",
                 "--n-confirmatory-layouts"}
    assert parser_flags.isdisjoint(forbidden), parser_flags & forbidden


def test_the_smoke_command_runs_validates_and_marks_its_output(tmp_path, capsys):
    """Protects the canonical local path end to end, through the CLI rather than the library."""
    out_dir = str(tmp_path / "smoke")
    rc = CLI.main(["smoke", "--out-dir", out_dir, "--encoder", "fixture",
                   "--session-id", "session-cli00001", "--n-layouts", "1",
                   "--streams-per-layout", "1", "--transitions-per-stream", "6",
                   "--reset-interval", "3", "--n-checkpoint-blocks", "1"])
    assert rc == 0
    out = capsys.readouterr().out
    assert cfg.SMOKE_MARKER in out
    assert "ENCODER SUBSTITUTE" in out
    assert "right-censored=" in out
    assert "campaign validation: ok=True" in out
    for cell in cfg.CELLS:
        assert f"{cell}=" in out
    assert ART.validate_campaign(out_dir, strict=False)["ok"] is True


def test_the_smoke_command_can_package_and_the_result_reconstructs(tmp_path):
    """Protects the export path from the CLI, including the one-command validator."""
    out_dir = str(tmp_path / "smoke")
    assert CLI.main(["smoke", "--out-dir", out_dir, "--encoder", "fixture",
                     "--session-id", "session-cli00002", "--n-layouts", "1",
                     "--streams-per-layout", "1", "--transitions-per-stream", "6",
                     "--reset-interval", "3", "--n-checkpoint-blocks", "1",
                     "--package"]) == 0
    export = os.path.join(out_dir, ART.EXPORT_DIR)
    assert os.path.isfile(os.path.join(export, "audit_bundle.zip"))
    dest = str(tmp_path / "rebuilt")
    assert CLI.main(["validate", "--export-dir", export, "--dest", dest]) == 0


def test_coverage_audit_runs_calibration_only_and_returns_an_advisory(tmp_path, capsys):
    """Protects the diagnostic path: calibration only, advisory only, approval still pending."""
    out_dir = str(tmp_path / "audit")
    assert CLI.main(["coverage-audit", "--intervals", "8", "--transitions", "20",
                     "--streams-per-layout", "1", "--out-dir", out_dir]) == 0
    out = capsys.readouterr().out
    assert "ADVISORY ONLY" in out
    assert cfg.DECISION_RESET_INTERVAL in out
    with open(os.path.join(out_dir, "coverage_audit.json"), encoding="utf-8") as fh:
        record = json.load(fh)["content"]
    assert record["split"] == cfg.SPLIT_CALIBRATION
    assert record["uses_encoder"] is False and record["uses_predictor"] is False
    assert record["approval_status"] == cfg.APPROVAL_PENDING
    assert record["recommendation_is_advisory"] is True


def test_validate_requires_a_target():
    """Protects against a validator that silently validates nothing."""
    with pytest.raises(SystemExit):
        CLI.main(["validate"])


def test_the_fixture_encoder_is_recorded_as_a_substitute(tmp_path):
    """Protects against a substitute encoder's provenance overstating what it is."""
    out_dir = str(tmp_path / "smoke")
    CLI.main(["smoke", "--out-dir", out_dir, "--encoder", "fixture",
              "--session-id", "session-cli00003", "--n-layouts", "1",
              "--streams-per-layout", "1", "--transitions-per-stream", "6",
              "--reset-interval", "3", "--n-checkpoint-blocks", "1"])
    with open(os.path.join(out_dir, ART.PROVENANCE_DIR, "encoder", "encoder.json"),
              encoding="utf-8") as fh:
        record = json.load(fh)
    assert record["is_reference_geometry"] is False
    assert "NOT the frozen encoder" in record["note"]
    assert record["committed_encoder_param_sha256"]
