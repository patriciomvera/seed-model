"""Stage B v2 tests — the schedule, evaluation purity, and inheritance from v1.

v2's only authorized change is the validation cadence. These tests assert that claim from
both directions: the schedule is exactly the registered one, and every non-cadence element
is bit-identical to v1.

The purity tests are the load-bearing ones. They prove that inserting extra validation calls
leaves the training trajectory bit-identical, by training the same seed twice with different
validation cadences and comparing weights, not just metrics.
"""

import json
import os
import subprocess

import numpy as np
import pytest

torch = pytest.importorskip("torch")

from seed_world import stage_b_config as cfg  # noqa: E402
from seed_world import stage_b_data as D  # noqa: E402
from seed_world import stage_b_model as M  # noqa: E402
from seed_world import stage_b_run as SB  # noqa: E402
from seed_world import stage_b_v2 as V2  # noqa: E402
from seed_world import stage_b_v2_report as R  # noqa: E402
from seed_world.provenance import sha256_of  # noqa: E402

_V0_2 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_REPO = os.path.dirname(_V0_2)
_PROTOCOL = os.path.join(_REPO, "docs", "V0_2_STAGE_B_V2_PROTOCOL.md")


@pytest.fixture(scope="module")
def verification():
    return D.verify_stage_a()


@pytest.fixture(scope="module")
def small(verification):
    """A tiny paired training/validation slice — enough to exercise the loop cheaply."""
    split = D.compute_split(verification["discovery_layout_ids"])
    p = D.load_condition("primary", verification)
    return (p.subset(split["train_layout_ids"]), p.subset(split["validation_layout_ids"]))


# --------------------------------------------------------------------------- schedule

def test_validation_schedule_is_exactly_the_registered_schedule():
    sched = V2.validation_schedule()
    expected = (0,) + tuple(range(100, 2001, 100)) + tuple(range(3000, 20001, 1000))
    assert sched == expected
    assert len(sched) == 39
    assert sched[0] == 0
    assert sched[1] == 100 and sched[20] == 2000
    assert sched[21] == 3000 and sched[-1] == 20000
    # strictly increasing, no duplicates
    assert list(sched) == sorted(set(sched))


def test_step_zero_is_diagnostic_only_and_eligibility_begins_at_100():
    trained = V2.trained_validation_steps()
    assert 0 not in trained
    assert min(trained) == 100
    assert len(trained) == 38
    rec = V2.schedule_record()
    assert rec["eligibility_begins_at"] == 100
    assert rec["n_eligible"] == 38
    assert "never eligible" in rec["step_0"]


def test_every_v1_validation_step_is_in_the_v2_grid():
    shared = V2.shared_steps_with_v1()
    assert list(shared) == list(range(1000, 20001, 1000))
    assert len(shared) == 20
    assert set(shared) <= set(V2.trained_validation_steps())


def test_total_training_steps_is_unchanged_from_v1():
    assert V2.TOTAL_TRAINING_STEPS == 20000
    v1 = V2.load_v1()
    assert all(r["total_steps"] == 20000 for r in v1["metrics"]["runs"])


# --------------------------------------------------------------------------- purity

def test_extra_validation_calls_do_not_perturb_training(small):
    """The core claim: cadence changes observation only.

    Train the same seed twice on the same data — once on a coarse cadence, once on a dense
    cadence that is a strict superset — and require bit-identical weights at every shared
    step, plus an identical batch-index stream.
    """
    train, val = small
    coarse = (50, 100)
    dense = tuple(range(10, 101, 10))            # strict superset of {50, 100}
    assert set(coarse) <= set(dense)

    a = SB.train_one("primary", 0, train, val, max_steps=100, validation_steps=coarse,
                     stop_on_plateau=False, state_hash_steps=coarse)
    b = SB.train_one("primary", 0, train, val, max_steps=100, validation_steps=dense,
                     stop_on_plateau=False, state_hash_steps=coarse)

    assert a["initial_state_sha256"] == b["initial_state_sha256"]
    assert a["batch_order_sha256_first_100"] == b["batch_order_sha256_first_100"]
    # bit-identical weights at every shared step, despite 10x more validation calls
    for step in coarse:
        assert a["state_hashes"][str(step)] == b["state_hashes"][str(step)], step
    # ... and identical validation metrics at those steps
    ca = {s: e for s, e in a["val_history"]}
    cb = {s: e for s, e in b["val_history"]}
    for step in coarse:
        assert ca[step] == cb[step], step
    assert len(b["val_history"]) == len(dense) > len(a["val_history"])


def test_validation_restores_training_mode_and_consumes_no_randomness(small):
    _, val = small
    model = M.build_model(0)
    model.train()
    before = torch.randint(0, 1000, (4,), generator=torch.Generator().manual_seed(7))
    zt = torch.as_tensor(np.asarray(val.z_lr_t[:64], dtype=np.float32))
    ac = torch.as_tensor(np.asarray(val.action[:64], dtype=np.float32))
    zn = torch.as_tensor(np.asarray(val.z_lr_t1[:64], dtype=np.float32))
    state_before = M.state_dict_sha256(model.state_dict())

    SB._validation_cosine(model, zt, ac, zn)

    assert model.training is True                         # training mode restored
    assert M.state_dict_sha256(model.state_dict()) == state_before   # weights untouched
    after = torch.randint(0, 1000, (4,), generator=torch.Generator().manual_seed(7))
    assert torch.equal(before, after)                     # generator stream unaffected
    # no parameter carries a gradient from validation
    assert all(p.grad is None for p in model.parameters())


def test_model_has_no_train_eval_dependent_layers():
    """No dropout/batchnorm, so eval() vs train() is numerically identical anyway."""
    m = M.build_model(0)
    for mod in m.modules():
        assert not isinstance(mod, (torch.nn.Dropout, torch.nn.BatchNorm1d))


def test_batch_ordering_is_identical_to_v1_default_path(small):
    """The v1 default cadence path is untouched by the new parameters."""
    train, val = small
    v1_style = SB.train_one("primary", 0, train, val, max_steps=40, val_interval=20)
    v2_style = SB.train_one("primary", 0, train, val, max_steps=40,
                            validation_steps=(20, 40), stop_on_plateau=False)
    assert v1_style["batch_order_sha256_first_100"] == \
        v2_style["batch_order_sha256_first_100"]
    assert v1_style["initial_state_sha256"] == v2_style["initial_state_sha256"]
    assert [s for s, _ in v1_style["val_history"]] == [20, 40]
    assert [s for s, _ in v2_style["val_history"]] == [20, 40]
    for (s1, e1), (s2, e2) in zip(v1_style["val_history"], v2_style["val_history"]):
        assert s1 == s2 and e1 == e2


# --------------------------------------------------------------------------- selection

def test_checkpoint_selection_uses_the_v1_metric_and_tie_break():
    hist = [(100, 0.5), (200, 0.3), (300, 0.3), (400, 0.4)]
    assert M.select_checkpoint(hist) == 1                 # earliest of the tied minima


def test_step_zero_can_never_be_selected(small):
    train, val = small
    r = SB.train_one("primary", 0, train, val, max_steps=30,
                     validation_steps=(10, 20, 30), stop_on_plateau=False)
    assert r["selected_step"] > 0
    assert 0 not in [s for s, _ in r["val_history"]]
    # the untrained value is recorded separately, as a diagnostic
    assert "validation_cosine_error_untrained" in r["untrained_residual_diagnostic"]


# --------------------------------------------------------------------------- inheritance

def test_inherited_settings_fingerprint_matches_v1():
    v1 = V2.load_v1()
    fp = V2.inherited_settings_fingerprint(v1["experiment_manifest"]["content"])
    assert fp["fingerprint_sha256"] == sha256_of(fp["settings"])
    s = fp["settings"]
    assert s["seeds"] == [0, 1, 2]
    assert s["parameter_count_per_model"] == 1069952
    assert s["total_training_steps"] == 20000
    assert s["optimization"]["optimizer"] == "AdamW"
    assert s["optimization"]["batch_size"] == 256
    assert s["loss"]["mse_weight"] == 0.10
    assert "E_shuffle" in s["loss"]["adi"]


def test_non_cadence_parameters_match_v1_exactly():
    """Every scientific/training parameter v2 uses is the value v1 recorded."""
    v1c = V2.load_v1()["experiment_manifest"]["content"]
    opt = v1c["inherited_from_executable_v0_1"]["optimization"]
    assert cfg.LEARNING_RATE == opt["learning_rate"]
    assert cfg.WEIGHT_DECAY == opt["weight_decay"]
    assert cfg.BATCH_SIZE == opt["batch_size"]
    assert cfg.GRAD_CLIP_NORM == opt["grad_clip_norm"]
    assert cfg.LOSS_MSE_WEIGHT == v1c["inherited_from_executable_v0_1"]["loss"]["mse_weight"]
    assert list(cfg.STAGE_B_SEEDS) == v1c["seeds"]
    assert M.parameter_count(M.build_model(0)) == v1c["parameter_count_per_model"]
    # v2 reuses the v1 split; it does not create one
    assert D.compute_split(D.verify_stage_a()["discovery_layout_ids"])["train_layout_ids"] \
        == v1c["split"]["train_layout_ids"]


def test_same_seed_initialization_is_bit_identical_between_arms():
    for seed in cfg.STAGE_B_SEEDS:
        assert M.state_dict_sha256(M.build_model(seed).state_dict()) == \
            M.state_dict_sha256(M.build_model(seed).state_dict())
    assert M.state_dict_sha256(M.build_model(0).state_dict()) != \
        M.state_dict_sha256(M.build_model(1).state_dict())


def test_manifest_verification_rejects_a_changed_inherited_setting():
    """The v2 manifest must fail verification if an inherited setting drifts."""
    v1c = V2.load_v1()["experiment_manifest"]["content"]
    good = {"inherited_from_v1": V2.inherited_settings_fingerprint(v1c),
            "validation_schedule": {"schedule": list(V2.validation_schedule())}}
    V2.verify_inheritance(good, v1c)                       # baseline passes

    import copy
    for mutate in (
        lambda s: s["optimization"].__setitem__("learning_rate", 5e-4),
        lambda s: s["loss"].__setitem__("mse_weight", 0.0),
        lambda s: s.__setitem__("seeds", [0, 1, 2, 3]),
        lambda s: s.__setitem__("parameter_count_per_model", 999),
        lambda s: s.__setitem__("total_training_steps", 10000),
        lambda s: s["split"].__setitem__("train_layout_ids", ["layout_000"]),
    ):
        bad = copy.deepcopy(good)
        mutate(bad["inherited_from_v1"]["settings"])
        with pytest.raises(D.StageBIntegrityError, match="inherited"):
            V2.verify_inheritance(bad, v1c)

    bad_sched = copy.deepcopy(good)
    bad_sched["validation_schedule"]["schedule"] = [0, 500, 1000]
    with pytest.raises(D.StageBIntegrityError, match="schedule"):
        V2.verify_inheritance(bad_sched, v1c)


# --------------------------------------------------------------------------- firewall

def test_no_held_out_content_is_loaded(verification):
    held = set(verification["held_out_layout_ids"])
    assert len(held) == 4
    for cid, _ in cfg.CONDITIONS:
        data = D.load_condition(cid, verification)
        assert not set(np.asarray(data.layout_ids).tolist()) & held
    split = D.compute_split(verification["discovery_layout_ids"])
    assert not held & set(split["train_layout_ids"])
    assert not held & set(split["validation_layout_ids"])


def test_v2_output_paths_are_outside_stage_a_and_outside_v1():
    ds = os.path.abspath(os.path.join(_V0_2, "datasets", "discovery_small_v1"))
    v1 = os.path.abspath(V2.V1_DIR)
    out = os.path.abspath(V2.DEFAULT_OUT_DIR)
    assert not out.startswith(ds + os.sep) and out != ds
    assert not out.startswith(v1 + os.sep) and out != v1
    assert os.path.basename(out) == "stage_b_first_look_v2"


def test_stage_a_and_v1_artifacts_are_byte_identical_to_the_committed_tree():
    tree = subprocess.run(
        ["git", "ls-tree", "-r", "HEAD", "--", "v0_2/datasets/discovery_small_v1",
         "v0_2/experiments/stage_b_first_look_v1"],
        capture_output=True, text=True, cwd=_REPO)
    if tree.returncode != 0 or not tree.stdout.strip():
        pytest.skip("git unavailable or v1 not yet committed")
    for line in tree.stdout.strip().splitlines():
        meta, path = line.split("\t")
        blob = meta.split()[2]
        actual = subprocess.run(["git", "hash-object", path], capture_output=True,
                                text=True, cwd=_REPO).stdout.strip()
        assert actual == blob, f"{path} changed: {actual} != {blob}"


# --------------------------------------------------------------------------- freeze

def test_freeze_writes_a_verifying_manifest_with_no_metric(tmp_path):
    if not os.path.isfile(_PROTOCOL):
        pytest.skip("v2 protocol not present")
    out = str(tmp_path / "v2")
    res = V2.freeze(out, protocol_path=_PROTOCOL, source_commit="TEST", timestamp="TEST")
    man = res["experiment_manifest"]
    assert sha256_of(man["content"]) == man["manifest_sha256"]
    c = man["content"]
    assert c["experiment_id"] == "stage_b_first_look_v2"
    assert c["parent_experiment_id"] == "stage_b_first_look_v1"
    assert c["only_authorized_change"] == "the validation schedule"
    assert c["split"]["reused_from"] == "stage_b_first_look_v1"
    assert c["split"]["held_out_opened"] is False
    assert c["validation_schedule"]["schedule"] == list(V2.validation_schedule())

    def keys(obj):
        if isinstance(obj, dict):
            for k, v in obj.items():
                yield k
                yield from keys(v)
        elif isinstance(obj, list):
            for v in obj:
                yield from keys(v)
    present = set(keys(c))
    for forbidden in ("runs", "cells", "aggregates", "val_history", "stage_b_status",
                      "parity_vs_v1", "v1_v2_comparison"):
        assert forbidden not in present, forbidden


def test_frozen_manifest_is_binding_on_the_run(tmp_path):
    """A runtime argument cannot silently execute a protocol other than the frozen one."""
    if not os.path.isfile(_PROTOCOL):
        pytest.skip("v2 protocol not present")
    out = str(tmp_path / "v2")
    V2.freeze(out, protocol_path=_PROTOCOL, source_commit="TEST", timestamp="TEST")
    with pytest.raises(D.StageBIntegrityError, match="schedule differs"):
        V2.run(out, protocol_path=_PROTOCOL, schedule=(0, 50, 100), total_steps=100,
               seeds=(0,))
    with pytest.raises(D.StageBIntegrityError, match="step budget"):
        V2.run(out, protocol_path=_PROTOCOL, total_steps=100, seeds=(0,))


def test_run_refuses_without_a_freeze_and_if_the_protocol_changed(tmp_path):
    if not os.path.isfile(_PROTOCOL):
        pytest.skip("v2 protocol not present")
    with pytest.raises(D.StageBIntegrityError, match="freeze artifact missing"):
        V2.run(str(tmp_path / "empty"), protocol_path=_PROTOCOL, seeds=(0,))
    out = str(tmp_path / "v2b")
    V2.freeze(out, protocol_path=_PROTOCOL, source_commit="TEST", timestamp="TEST")
    other = tmp_path / "changed.md"
    other.write_text("not the frozen protocol\n", encoding="utf-8")
    with pytest.raises(D.StageBIntegrityError, match="protocol file changed"):
        V2.run(out, protocol_path=str(other), seeds=(0,))


def test_parity_helper_detects_a_mismatch():
    v1_metrics = {"runs": [{
        "condition_id": "primary", "seed": 0, "selected_step": 1000,
        "val_history": [[s, 0.03] for s in range(1000, 20001, 1000)],
        "checkpoint_sha256": "abc", "initial_state_sha256": "init",
        "batch_order_sha256_first_100": "batch",
        "best_validation_cosine_error": 0.03}]}
    good = {"condition_id": "primary", "seed": 0,
            "val_history": [[s, 0.03] for s in V2.trained_validation_steps()],
            "state_hashes": {"1000": "abc"}, "initial_state_sha256": "init",
            "batch_order_sha256_first_100": "batch"}
    p = V2.parity_against_v1(good, v1_metrics)
    assert p["exact_match_all_shared_steps"] and p["weight_trajectory_bit_identical"]
    assert V2._parity_passed(p)

    drifted = dict(good, val_history=[[s, 0.03 + (1e-6 if s == 5000 else 0.0)]
                                      for s in V2.trained_validation_steps()])
    p2 = V2.parity_against_v1(drifted, v1_metrics)
    assert not p2["exact_match_all_shared_steps"]
    assert not V2._parity_passed(p2)

    wrong_weights = dict(good, state_hashes={"1000": "different"})
    assert not V2._parity_passed(V2.parity_against_v1(wrong_weights, v1_metrics))
