"""Focused persistence checks for the bounded EXP-005 runner."""
import importlib.util
import json
from pathlib import Path

import pytest


RUNNER = Path(__file__).parents[1] / "experiments" / "exp_005_visual_prey_pursuit" / "run.py"
SPEC = importlib.util.spec_from_file_location("exp005_run", RUNNER)
run = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(run)


def test_manifests_have_declared_coverage_and_disjoint_controller_seeds():
    config = run.cfg()
    evaluation = json.loads((run.HERE / "evaluation_manifest.json").read_text())
    smoke = json.loads((run.HERE / "smoke_manifest.json").read_text())
    assert len(evaluation["cases"]) * len(evaluation["conditions"]) * len(evaluation["arms"]) == 384
    assert len(smoke["cases"]) * len(smoke["conditions"]) * len(smoke["arms"]) == 12
    assert {case["controller_seed"] for case in evaluation["cases"]}.isdisjoint(
        {case["controller_seed"] for case in smoke["cases"]})
    assert evaluation["config_hash"] == run.sha(config) == smoke["config_hash"]


def test_scene_uses_configured_prey_radius_and_complete_reflection():
    config = run.cfg()
    case = run.make_case(config, 1, "smoke")
    reflected = run.scene(config, case, "moving_slow")
    original = run.scene(config, {**case, "reflection": False}, "moving_slow")
    assert all(item.prey_radius == config["prey"]["radius"] for item in reflected.prey)
    for original_item, reflected_item in zip(original.prey, reflected.prey):
        for step in (0, 1, 17):
            x, y = original_item.position(step)
            rx, ry = reflected_item.position(step)
            assert rx == pytest.approx(x)
            assert ry == pytest.approx(config["world"]["height"] - y)


def test_atomic_records_resume_reject_corruption_and_ignore_orphan_temp(tmp_path):
    config = run.cfg()
    manifest = run.manifest(config, "smoke", 2)
    root = tmp_path / "checkpoints"
    first = run.run(config, manifest, 2, root, "smoke", max_lifetimes=1)
    assert len(first) == 1
    (root / "orphan.tmp").parent.mkdir(parents=True, exist_ok=True)
    (root / "orphan.tmp").write_text("incomplete")
    resumed = run.run(config, manifest, 2, root, "smoke")
    records, _identity, _hashes = run.collect(config, manifest, 2, root, "smoke")
    assert len(resumed) == 12 and len(records) == 12
    assert records[0] == first[0]
    corrupt = next(root.glob("*.json"))
    damaged = json.loads(corrupt.read_text())
    damaged["record_integrity"] = "not-a-hash"
    corrupt.write_text(json.dumps(damaged))
    with pytest.raises(RuntimeError, match="corrupted checkpoint"):
        run.run(config, manifest, 2, root, "smoke")
