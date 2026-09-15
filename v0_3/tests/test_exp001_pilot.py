"""Focused structural checks for the frozen EXP-001 runner and analysis inputs."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
RUNNER = ROOT / "v0_3" / "experiments" / "exp_001_s0_memory_pilot" / "run.py"


def _runner():
    spec = importlib.util.spec_from_file_location("exp001_runner", RUNNER)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_exp001_manifest_has_independent_paired_starts_and_structural_opportunity():
    runner = _runner()
    config = runner.read_config()
    # The frozen runner's prepare path writes the frozen manifest. Read the committed artifact
    # for this structural check so normal engineering tests cannot rewrite historical bytes.
    manifest = json.loads((RUNNER.parent / "frozen_manifest.json").read_text(encoding="utf-8"))
    assert manifest["config_hash"] == runner.canonical_hash(config)
    assert len(manifest["cases"]) == 32
    assert sum(case["reflection"] for case in manifest["cases"]) == 16
    assert len({case["controller_seed"] for case in manifest["cases"]}) == 32
    assert all(item["opportunity"] and item["body_clear"] for item in manifest["validation"])


def test_exp001_horizon_accounting_is_restricted_to_completed_transitions():
    runner = _runner()
    config = runner.read_config()
    manifest = json.loads((RUNNER.parent / "frozen_manifest.json").read_text(encoding="utf-8"))
    record = runner.run_life(config, manifest["cases"][0], enabled=False, horizon=1)
    assert record["T"] == 1
    assert record["horizon_survivor"] is True
