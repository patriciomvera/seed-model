"""Stage B end-to-end pipeline test — freeze, run, report, registry, on a tiny budget.

Uses the real committed Stage A corpus (read-only) but a deliberately tiny optimizer budget,
and writes exclusively into pytest's ``tmp_path``. This exercises the plumbing; it is not the
experimental run, and its synthetic-budget metrics are not a Stage B result.
"""

import json
import os

import pytest

pytest.importorskip("torch")

from seed_world import stage_b_config as cfg  # noqa: E402
from seed_world import stage_b_data as D  # noqa: E402
from seed_world import stage_b_report as R  # noqa: E402
from seed_world import stage_b_run as SB  # noqa: E402
from seed_world.provenance import sha256_of  # noqa: E402

_V0_2 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_CONTRACT = os.path.join(os.path.dirname(_V0_2), "docs", "V0_2_STAGE_B_CONTRACT.md")


@pytest.fixture(scope="module")
def tiny_run(tmp_path_factory):
    if not os.path.isfile(_CONTRACT):
        pytest.skip("Stage B contract not present")
    out = str(tmp_path_factory.mktemp("stage_b"))
    SB.freeze(out, contract_path=_CONTRACT, source_commit="TEST", timestamp="TEST")
    metrics = SB.run(out, contract_path=_CONTRACT, freeze_commit="TEST", timestamp="TEST",
                     max_steps=60, val_interval=20, seeds=(0,), repro_check=False)
    return out, metrics


def test_freeze_emits_verifying_manifests_and_no_metric(tiny_run):
    out, _ = tiny_run
    for name in (SB.SPLIT_MANIFEST_NAME, SB.EXPERIMENT_MANIFEST_NAME):
        m = json.load(open(os.path.join(out, name), encoding="utf-8"))
        assert sha256_of(m["content"]) == m["manifest_sha256"]
    exp = json.load(open(os.path.join(out, SB.EXPERIMENT_MANIFEST_NAME),
                         encoding="utf-8"))["content"]
    # The freeze records metric *definitions* and structure, never a measured result:
    # no result container may appear anywhere in the frozen content.
    def keys(obj):
        if isinstance(obj, dict):
            for k, v in obj.items():
                yield k
                yield from keys(v)
        elif isinstance(obj, list):
            for v in obj:
                yield from keys(v)
    present = set(keys(exp))
    for forbidden in ("runs", "cells", "aggregates", "val_history", "train_loss_history",
                      "checkpoint_sha256", "paired_contrasts", "stage_b_status"):
        assert forbidden not in present, forbidden
    assert exp["split"]["held_out_opened"] is False
    assert exp["parameter_count_per_model"] > 0
    assert exp["contract"]["sha256"] == D.file_sha256(_CONTRACT)


def test_run_produces_the_expected_grid_and_artifacts(tiny_run):
    out, m = tiny_run
    assert len(m["runs"]) == 2                       # 2 conditions x 1 seed (tiny)
    assert len(m["cells"]) == 4                      # x 2 validation layouts
    assert {c["condition_id"] for c in m["cells"]} == {"primary", "duplicated"}
    assert {c["layout_id"] for c in m["cells"]} == set(m["validation_layout_ids"])
    assert all(c["n_transitions"] == 400 for c in m["cells"])
    for r in m["runs"]:
        assert os.path.isfile(os.path.join(out, r["checkpoint_path"]))
        assert os.path.isfile(os.path.join(out, r["log_path"]))
    assert os.path.isfile(os.path.join(out, SB.METRICS_NAME))


def test_run_holds_capacity_and_initialization_constant_across_arms(tiny_run):
    _, m = tiny_run
    assert len(set(m["parameter_counts"].values())) == 1
    assert m["admissibility_checks"]["same_seed_initialization_identical"]
    by = {r["condition_id"]: r for r in m["runs"]}
    assert by["primary"]["initial_state_sha256"] == by["duplicated"]["initial_state_sha256"]
    # ... but the two arms really did train on different data
    assert by["primary"]["checkpoint_sha256"] != by["duplicated"]["checkpoint_sha256"]


def test_run_never_touches_held_out_and_uses_only_discovery_layouts(tiny_run):
    _, m = tiny_run
    held = set(m["held_out_layout_ids"])
    assert len(held) == cfg.EXPECTED_HELD_OUT_LAYOUTS
    assert m["held_out_opened"] is False
    assert not held & set(m["train_layout_ids"])
    assert not held & set(m["validation_layout_ids"])
    assert not held & {c["layout_id"] for c in m["cells"]}
    assert m["admissibility_checks"]["5_held_out_exclusion"]
    assert m["admissibility_checks"]["3_discovery_only"]
    assert m["admissibility_checks"]["4_layout_separation"]


def test_metrics_are_finite_and_carry_raw_denominators(tiny_run):
    import math
    _, m = tiny_run
    for c in m["cells"]:
        for k in ("E_model", "E_copy", "E_shuffle", "MSE"):
            assert math.isfinite(c[k]), (c["condition_id"], c["layout_id"], k)
        assert c["E_copy"] > 0                      # PSS denominator is reported and usable
        assert c["PSS"] == pytest.approx(1.0 - c["E_model"] / c["E_copy"])
        assert c["ADI"] == pytest.approx(1.0 - c["E_model"] / c["E_shuffle"])
        assert c["all_finite"]


def test_report_and_registry_render_without_leaking_held_out_or_verdicts(tiny_run):
    out, m = tiny_run
    path = R.write_report(m, os.path.join(out, "STAGE_B_FIRST_LOOK.md"),
                          stage_a_immutable=True)
    text = open(path, encoding="utf-8").read()
    assert R.BOUNDARY.strip() in text
    for section in ("## A. Integrity", "## B. Training", "## C. Validation measurements",
                    "## D. Interpretation", "## E. Boundary"):
        assert section in text
    # held-out IDs appear only as the sealed list, never as a measured unit
    for held in m["held_out_layout_ids"]:
        assert text.count(held) == 1
    for banned in ("binocular wins", "p-value", "parallax effect", "we recommend",
                   "next experiment should"):
        assert banned.lower() not in text.lower()
    reg = SB.build_registry(out)
    assert reg["n_artifacts"] >= 6
    assert all(len(e["sha256"]) == 64 for e in reg["artifacts"])
    assert any(e["path"].endswith("STAGE_B_FIRST_LOOK.md") for e in reg["artifacts"])


def test_run_writes_nothing_into_the_stage_a_corpus(tiny_run):
    """Every emitted artifact lives under the Stage B output directory."""
    out, _ = tiny_run
    ds = os.path.abspath(os.path.join(_V0_2, "datasets", "discovery_small_v1"))
    for root, _d, files in os.walk(out):
        for fn in files:
            assert not os.path.abspath(os.path.join(root, fn)).startswith(ds + os.sep)


def test_run_refuses_to_start_without_a_freeze(tmp_path):
    with pytest.raises(D.StageBIntegrityError, match="freeze artifacts missing"):
        SB.run(str(tmp_path), contract_path=_CONTRACT, max_steps=10, val_interval=5,
               seeds=(0,), repro_check=False)


def test_run_refuses_if_the_contract_changed_after_freeze(tmp_path):
    out = str(tmp_path / "sb")
    SB.freeze(out, contract_path=_CONTRACT, source_commit="TEST", timestamp="TEST")
    other = tmp_path / "changed_contract.md"
    other.write_text("not the frozen contract\n", encoding="utf-8")
    with pytest.raises(D.StageBIntegrityError, match="contract file changed"):
        SB.run(out, contract_path=str(other), max_steps=10, val_interval=5, seeds=(0,),
               repro_check=False)
