"""Online random-walk bridge — arms, metrics, selection records, figures, and the guard.

Continues the registered engineering invariants of ``docs/V0_2_ONLINE_RANDOM_WALK_PROTOCOL.md``
§16.3. Like its sibling module these are gates, not measurements: nothing here interprets a
number, and the formal-run guard is asserted to refuse in exactly the ways the protocol
requires.

``test_v01_derived_arm_matches_executable_v0_1`` re-reads ``experiment/seed_world`` and
asserts the inherited values value-for-value, following the pattern of
``test_stage_b_inheritance.py``. It is what keeps Arm A "v0.1-derived" as the two trees
evolve.
"""

from __future__ import annotations

import json
import os
import pathlib
import re

import numpy as np
import pytest
import torch

from seed_world import online_arms as A
from seed_world import online_config as cfg
from seed_world import online_figures as FIG
from seed_world import online_records as REC
from seed_world import online_run as R
from seed_world import online_streams as ST
from seed_world import stage_b_model as M

from tests.fake_encoder import FakeEncoder      # noqa: E402  (shared deterministic fake)

_V0_1 = pathlib.Path(__file__).resolve().parents[2] / "experiment" / "seed_world"


def _v01_source(name: str) -> str:
    return (_V0_1 / name).read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def tiny():
    config = R.smoke_config(total_steps=4, validation_interval=2,
                            val_transitions_per_stream=2)
    ctx = R.build_layout_context(config)
    return config, ctx, FakeEncoder()


# ======================================================================
# Arm A really is v0.1-derived (protocol §6.1)
# ======================================================================

def test_v01_derived_arm_matches_executable_v0_1():
    world_src = _v01_source("world.py")
    cfg_src = _v01_source("predictor_config.py")
    pred_src = _v01_source("predictor.py")
    train_src = _v01_source("train_predictor.py")

    assert re.search(r"DEFAULT_FOV_DEG:\s*float\s*=\s*100\.0", world_src)
    assert re.search(r"DEFAULT_N_RAYS:\s*int\s*=\s*64", world_src)
    assert re.search(r"_CONTACT_EPS:\s*float\s*=\s*1\.0e-6", world_src)
    assert re.search(r"_MAX_SLIDE_ITERS:\s*int\s*=\s*8", world_src)
    assert re.search(r"LATENT_DIM:\s*int\s*=\s*384", cfg_src)
    assert re.search(r"LOSS_MSE_WEIGHT:\s*float\s*=\s*0\.10", cfg_src)
    # the loss audit the protocol requires before freeze
    assert "cosine_distance(pred, target).mean() + cfg.LOSS_MSE_WEIGHT" in pred_src
    assert "def _val_cosine_error" in train_src and "cosine_distance" in train_src

    arm = A.V01DerivedArm()
    assert arm.fov_deg == 100.0 and arm.n_rays == 64
    assert arm.latent_dim == 384
    assert A.POINT_CONTACT_EPS == 1.0e-6 and A.POINT_MAX_SLIDE_ITERS == 8
    model = arm.build_model(0)                      # asserts the parameter count internally
    assert M.parameter_count(model) == 676_352


def test_v02_arm_is_the_unchanged_primary_package():
    arm = A.V02BinocularArm()
    assert arm.morphology.is_primary
    assert arm.latent_dim == 768
    assert M.parameter_count(arm.build_model(0)) == 1_069_952
    assert arm.morphology.radius == 0.5 and arm.morphology.n_rays_per_eye == 77


def test_both_entry_points_build(tiny):
    for arm_id in cfg.ARMS:
        arm = A.build_arm(arm_id)
        assert arm.arm_id == arm_id and arm.record()["arm_id"] == arm_id
    with pytest.raises(ValueError):
        A.build_arm("nonexistent_arm")


def test_ray_offsets_match_the_v0_1_bin_center_convention():
    off = A.v01_ray_offsets()
    assert off.shape == (64,)
    assert np.isclose(off[0], -np.radians(100.0) / 2 + 0.5 * np.radians(100.0) / 64)
    assert np.allclose(off, -off[::-1])


# ======================================================================
# Predictor forward/backward and finiteness
# ======================================================================

@pytest.mark.parametrize("arm_id", list(cfg.ARMS))
def test_predictor_forward_and_backward_are_finite(arm_id, tiny):
    config, ctx, enc = tiny
    arm = A.build_arm(arm_id)
    specs = ST.training_stream_specs(ctx["train_layout_ids"], 0,
                                     streams_per_layout=config.streams_per_train_layout)
    bank = ST.StreamBank(arm, specs, ctx["bank"], enc, allow_batch_encoding=False,
                         encode_chunk=8)
    batch = bank.step()
    model = arm.build_model(0)
    pred = model(REC.to_tensor(batch.z_t), REC.to_tensor(batch.action))
    assert pred.shape == (len(batch), arm.latent_dim)
    loss = arm.training_loss(pred, REC.to_tensor(batch.z_t1))
    assert torch.isfinite(loss)
    loss.backward()
    grads = [p.grad for p in model.parameters() if p.grad is not None]
    assert grads and all(torch.isfinite(g).all() for g in grads)


# ======================================================================
# Selection (protocol §10.3, §10.4)
# ======================================================================

def test_selection_excludes_step_zero_and_breaks_ties_to_the_earliest():
    eligible = [25, 50, 75, 100]
    curve = [[0, 0.001], [25, 0.5], [50, 0.2], [75, 0.2], [100, 0.9]]
    sel = REC.select_checkpoint(curve, eligible, final_step=100)
    assert sel["selected_step"] == 50, "exact tie resolves to the earliest eligible step"
    assert sel["step_0_eligible"] is False
    assert sel["selection_boundary_censored"] is False
    # step 0 is never selected even when it is numerically the smallest
    assert sel["selected_error"] == 0.2


def test_boundary_censoring_flag_fires_at_the_final_step():
    eligible = [25, 50, 75, 100]
    curve = [[0, 9.0], [25, 0.5], [50, 0.4], [75, 0.3], [100, 0.2]]
    sel = REC.select_checkpoint(curve, eligible, final_step=100)
    assert sel["selected_step"] == 100
    assert sel["selection_boundary_censored"] is True


# ======================================================================
# The god's-eye boundary (protocol §13.1, §15.4)
# ======================================================================

def test_model_facing_arrays_carry_no_gods_eye_field(tiny):
    config, ctx, enc = tiny
    arm = A.build_arm(cfg.ARM_V01_DERIVED)
    specs = ST.training_stream_specs(ctx["train_layout_ids"], 0,
                                     streams_per_layout=config.streams_per_train_layout)
    batch = ST.StreamBank(arm, specs, ctx["bank"], enc, allow_batch_encoding=False,
                          encode_chunk=8).step()
    # exactly three model-facing arrays, all numeric, none carrying provenance
    assert set(REC.MODEL_FACING_FIELDS) == {"z_t", "action", "z_t1"}
    for a in (batch.z_t, batch.action, batch.z_t1):
        assert isinstance(a, np.ndarray) and np.issubdtype(a.dtype, np.floating)
    assert batch.z_t.shape[1] == arm.latent_dim and batch.action.shape[1] == 2
    # every god's-eye field lives in the sidecar instead
    for field in ("pose_t", "layout_id", "collision", "sliding", "stream_id"):
        assert field in batch.diagnostics[0]
        assert field in REC.GODS_EYE_FIELDS


def test_sidecar_round_trips_and_refuses_model_facing_fields(tmp_path, tiny):
    config, ctx, enc = tiny
    arm = A.build_arm(cfg.ARM_V01_DERIVED)
    specs = ST.training_stream_specs(ctx["train_layout_ids"], 0,
                                     streams_per_layout=config.streams_per_train_layout)
    diags = ST.StreamBank(arm, specs, ctx["bank"], enc, allow_batch_encoding=False,
                          encode_chunk=8).step().diagnostics
    p = str(tmp_path / "sidecar.npz")
    REC.write_sidecar(p, diags)
    loaded = REC.load_sidecar(p)
    assert "pose_t" in loaded and "collision" in loaded
    for k in REC.MODEL_FACING_FIELDS:
        assert k not in loaded
    with pytest.raises(RuntimeError):
        REC.write_sidecar(str(tmp_path / "bad.npz"),
                          [{**diags[0], "z_t": [0.0]}])


def test_policy_and_predictor_never_see_a_diagnostic_field():
    import inspect
    from seed_world import policy
    assert "diagnostic" not in inspect.getsource(policy)
    src = inspect.getsource(ST.StreamBank.step)
    # the command is drawn BEFORE the body moves and from the rng alone
    assert "random_walk_action(st.rng)" in src


# ======================================================================
# Determinism of artifacts and figures (protocol §15)
# ======================================================================

def test_json_serialization_is_deterministic(tmp_path):
    obj = {"b": 1, "a": {"z": [3, 2, 1], "y": 0.5}}
    p1, p2 = str(tmp_path / "a.json"), str(tmp_path / "b.json")
    REC.write_json(p1, obj)
    REC.write_json(p2, dict(reversed(list(obj.items()))))
    assert REC.file_sha256(p1) == REC.file_sha256(p2)
    with open(p1, "rb") as fh:
        assert b"\r\n" not in fh.read()


def test_figures_regenerate_byte_identically(tmp_path, tiny):
    config, ctx, enc = tiny
    runs = []
    for arm_id in cfg.ARMS:
        runs.append(R.run_one(arm_id, 0, ctx, config, enc,
                              R.build_validation_bank(A.build_arm(arm_id), ctx, config, enc,
                                                      allow_batch=False),
                              str(tmp_path / "run"), allow_batch_encoding=False))
    a = FIG.generate_all(runs, str(tmp_path / "fig_a"), mode=cfg.MODE_SMOKE,
                         total_steps=config.total_steps)
    b = FIG.generate_all(runs, str(tmp_path / "fig_b"), mode=cfg.MODE_SMOKE,
                         total_steps=config.total_steps)
    ha, hb = FIG.figure_hashes(a), FIG.figure_hashes(b)
    assert ha == hb and len(ha) >= 3


# ======================================================================
# Selection-record completeness and the formal index (protocol §14)
# ======================================================================

def test_selection_record_is_complete_and_marked_non_scientific(tmp_path, tiny):
    config, ctx, enc = tiny
    arm_id = cfg.ARM_V02_BINOCULAR
    res = R.run_one(arm_id, 0, ctx, config, enc,
                    R.build_validation_bank(A.build_arm(arm_id), ctx, config, enc,
                                            allow_batch=False),
                    str(tmp_path / "run"), allow_batch_encoding=False)
    c = res["record"]["content"]
    assert c["run_status"] == cfg.RUN_STATUS_COMPLETE
    for key in ("validation_curve", "exposure_at_checkpoint", "fixed_exposure_metrics",
                "selection", "selected_step", "selection_boundary_censored", "run_status",
                "status_reason", "checkpoint_sha256", "initial_state_sha256", "seeds",
                "pairing", "hashes", "exposure", "timings", "arm_record"):
        assert key in c, f"selection record missing {key}"
    assert c["kind"] == cfg.SMOKE_RECORD_KIND and c["marker"] == cfg.SMOKE_MARKER
    assert c["early_stopping"].startswith("none")
    # the curve covers the registered schedule including the step-0 diagnostic
    steps = [s for s, _ in c["validation_curve"]]
    assert steps[0] == 0 and steps == list(config.validation_schedule())
    assert set(c["exposure_at_checkpoint"]) == {str(s) for s in steps}
    assert c["exposure_at_checkpoint"]["0"]["examples_presented"] == 0
    assert res["record"]["record_sha256"]


def test_fixed_exposure_steps_are_the_registered_list_for_a_formal_shape():
    assert R.RunConfig().fixed_exposure_steps() == (100, 250, 500, 600, 700, 1000)
    # a smoke grid has none of those steps, so it falls back to its own eligible steps and
    # still exercises the metric path — it never substitutes a list into a formal run
    smoke = R.smoke_config(total_steps=8, validation_interval=4)
    assert smoke.fixed_exposure_steps() == smoke.eligible_steps()
    assert smoke.is_registered_formal_shape() is False


def test_fixed_exposure_metrics_are_recorded_with_full_measurements(tmp_path, tiny):
    config, ctx, enc = tiny
    arm_id = cfg.ARM_V01_DERIVED
    res = R.run_one(arm_id, 0, ctx, config, enc,
                    R.build_validation_bank(A.build_arm(arm_id), ctx, config, enc,
                                            allow_batch=False),
                    str(tmp_path / "run"), allow_batch_encoding=False)
    fx = res["record"]["content"]["fixed_exposure_metrics"]
    assert fx, "the fixed-exposure metric path must be exercised"
    assert set(fx) == {str(s) for s in config.fixed_exposure_steps()}
    for step, payload in fx.items():
        assert payload["cells"] and payload["aggregate"] and payload["exposure"]
        for cell in payload["cells"]:
            for key in ("E_model", "E_copy", "E_shuffle", "E_no_action", "PSS", "ADI",
                        "action_shuffle_ratio", "MSE", "action_shuffle", "n_transitions"):
                assert key in cell, f"missing {key} at step {step}"
            assert cell["all_finite"] is True
            assert cell["layout_id"] in ctx["validation_layout_ids"]


def test_formal_index_refuses_smoke_records():
    idx = {"runs": [{"arm": "x", "replicate": 0, "kind": cfg.SMOKE_RECORD_KIND,
                     "mode": cfg.MODE_SMOKE}]}
    with pytest.raises(RuntimeError):
        REC.assert_formal_index_clean(idx)


# ======================================================================
# Validation bank (protocol §10.1)
# ======================================================================

def test_validation_bank_is_frozen_paired_and_reused(tiny):
    config, ctx, enc = tiny
    banks = {a: R.build_validation_bank(A.build_arm(a), ctx, config, enc, allow_batch=False)
             for a in cfg.ARMS}
    for a, b in banks.items():
        assert b["n_transitions"] == config.n_validation_transitions
        assert set(b["layout_ids"]) == set(ctx["validation_layout_ids"])
        assert not set(b["layout_ids"]) & set(ctx["train_layout_ids"])
    ids = [b["identity_sha256"] for b in banks.values()]
    assert len(set(ids)) == 1, "the two arms must share the attempted-command identity"
    man = R.validation_manifest(banks, config)["content"]
    assert man["paired_across_arms"] is True
    assert man["reused_unchanged_at_every_checkpoint"] is True
    assert man["excluded_from_training_exposure"] is True
    # rebuilding from the same seeds reproduces it exactly
    again = R.build_validation_bank(A.build_arm(cfg.ARMS[0]), ctx, config, enc,
                                    allow_batch=False)
    assert np.array_equal(again["z_t"], banks[cfg.ARMS[0]]["z_t"])
    assert again["identity_sha256"] == banks[cfg.ARMS[0]]["identity_sha256"]


def test_validation_bank_is_identical_across_replicates(tiny):
    config, ctx, enc = tiny
    specs0 = ST.validation_stream_specs(ctx["validation_layout_ids"],
                                        streams_per_layout=config.val_streams_per_layout)
    assert all(s.replicate is None for s in specs0)
    assert [s.policy_seed for s in specs0] == [
        __import__("seed_world.online_seeds", fromlist=["x"]).derive_seed(
            "validation_policy", layout_id=s.layout_id,
            stream_id=i % config.val_streams_per_layout)
        for i, s in enumerate(specs0)]


# ======================================================================
# The formal-execution guard (authorization §7)
# ======================================================================

def test_default_mode_is_never_formal():
    assert cfg.DEFAULT_MODE in (cfg.MODE_SMOKE, cfg.MODE_DRY_RUN)
    assert cfg.DEFAULT_MODE != cfg.MODE_FORMAL
    assert R.RunConfig().mode == cfg.DEFAULT_MODE


def test_formal_guard_refuses_without_token_or_hash():
    formal = R.RunConfig(mode=cfg.MODE_FORMAL)
    with pytest.raises(R.FormalRunRefused):
        R.guard_formal(formal, confirm=None, protocol_sha256="x")
    with pytest.raises(R.FormalRunRefused):
        R.guard_formal(formal, confirm="wrong-token", protocol_sha256="x")
    with pytest.raises(R.FormalRunRefused):
        R.guard_formal(formal, confirm=cfg.FORMAL_CONFIRMATION_TOKEN, protocol_sha256=None)
    with pytest.raises(R.FormalRunRefused):
        R.guard_formal(formal, confirm=cfg.FORMAL_CONFIRMATION_TOKEN,
                       protocol_sha256="0" * 64)


def test_formal_guard_refuses_a_non_registered_shape():
    real = R.registered_protocol_sha256()
    bad = R.RunConfig(mode=cfg.MODE_FORMAL, total_steps=10)
    with pytest.raises(R.FormalRunRefused):
        R.guard_formal(bad, confirm=cfg.FORMAL_CONFIRMATION_TOKEN, protocol_sha256=real)


def test_smoke_and_dry_run_pass_the_guard_untouched():
    assert R.guard_formal(R.RunConfig(mode=cfg.MODE_SMOKE), confirm=None,
                          protocol_sha256=None)["formal"] is False
    assert R.guard_formal(R.RunConfig(mode=cfg.MODE_DRY_RUN), confirm=None,
                          protocol_sha256=None)["formal"] is False


def test_smoke_config_is_not_the_registered_formal_shape():
    assert R.smoke_config().is_registered_formal_shape() is False
    assert R.RunConfig().is_registered_formal_shape() is True


def test_protocol_matches_its_frozen_integrity_record():
    assert R.verify_protocol()["matches"] is True


def test_tool_never_defaults_to_formal():
    src = (pathlib.Path(__file__).resolve().parents[1] / "tools"
           / "run_online_bridge.py").read_text(encoding="utf-8")
    assert 'ap.set_defaults(command=cfg.DEFAULT_MODE)' in src
    assert "FORMAL_CONFIRMATION_TOKEN" not in src.split("def cmd_formal")[0], \
        "the token must never appear in a non-formal code path"
