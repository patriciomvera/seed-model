"""The formal job and the ten-job campaign — refusals, ordering, durability, recovery.

Engineering gates only. Nothing here runs the real encoder, a GPU smoke test, or a formal
training run: the heavy internals are replaced by test doubles so the *contract* is what gets
exercised — the order of operations, the refusals, the artifact schema, and the recovery
rules.

``ImpersonatingEncoder`` deliberately claims the frozen encoder's two identifying properties
so the happy path can be reached in-process. That is exactly what
``assert_reference_encoder`` cannot defend against and does not claim to: its job is to stop a
*stub* being substituted by accident, and ``test_formal_refuses_a_fake_encoder`` pins that.
"""

from __future__ import annotations

import json
import os

import pytest

from seed_world import online_campaign as CAMP
from seed_world import online_config as cfg
from seed_world import online_formal as FML
from seed_world import online_records as REC
from seed_world import online_run as ORUN
from seed_world import online_seeds as S
from seed_world.encoder_guard import COMMITTED_ENCODER_PARAM_SHA256
from tests.fake_encoder import FakeEncoder

TOKEN = cfg.FORMAL_CONFIRMATION_TOKEN


def frozen_sha() -> str:
    return ORUN.registered_protocol_sha256()


class ImpersonatingEncoder(FakeEncoder):
    """A double that claims the frozen encoder's identity. Test-only, never reachable from
    the CLI, which constructs ``DINOv2Encoder`` and nothing else."""

    is_reference_geometry = True

    def __init__(self):
        super().__init__()
        self.param_sha256 = COMMITTED_ENCODER_PARAM_SHA256

    def runtime_provenance(self):
        return {"model_id": "facebook/dinov2-small", "device": "cpu", "double": True}


# ======================================================================
# Formal runner — refusals happen before any effect
# ======================================================================

def _formal(tmp_path, name="out", **kw):
    kw.setdefault("arm_id", cfg.ARM_V01_DERIVED)
    kw.setdefault("replicate", 0)
    kw.setdefault("out_dir", str(tmp_path / name))
    kw.setdefault("confirm", TOKEN)
    kw.setdefault("protocol_sha256", frozen_sha())
    kw.setdefault("encoder", ImpersonatingEncoder())
    return FML.run_formal_job(**kw)


def test_formal_refuses_without_confirmation(tmp_path):
    with pytest.raises(ORUN.FormalRunRefused):
        _formal(tmp_path, confirm=None)
    assert not os.path.exists(tmp_path / "out"), "no effect before the guard"


def test_formal_refuses_a_wrong_protocol_hash(tmp_path):
    with pytest.raises(ORUN.FormalRunRefused):
        _formal(tmp_path, protocol_sha256="0" * 64)
    assert not os.path.exists(tmp_path / "out")


def test_formal_refuses_an_invalid_arm(tmp_path):
    with pytest.raises(FML.FormalJobError, match="unknown arm"):
        _formal(tmp_path, arm_id="v03_tentacles")
    assert not os.path.exists(tmp_path / "out")


@pytest.mark.parametrize("bad", [5, -1, 99, "two", None])
def test_formal_refuses_an_invalid_replicate(tmp_path, bad):
    with pytest.raises(FML.FormalJobError):
        _formal(tmp_path, replicate=bad)
    assert not os.path.exists(tmp_path / "out")


def test_formal_refuses_a_non_empty_output_directory(tmp_path):
    d = tmp_path / "used"
    d.mkdir()
    (d / "previous.json").write_text("{}", encoding="utf-8")
    with pytest.raises(FML.FormalJobError, match="never overwritten or reused"):
        _formal(tmp_path, out_dir=str(d))
    assert (d / "previous.json").exists(), "an earlier attempt is never destroyed"


def test_formal_refuses_a_fake_encoder(tmp_path):
    with pytest.raises(FML.FormalJobError, match="not the reference encoder"):
        _formal(tmp_path, encoder=FakeEncoder())
    with pytest.raises(FML.FormalJobError, match="does not match the committed"):
        class WrongHash(FakeEncoder):
            is_reference_geometry = True
            param_sha256 = "f" * 64
        _formal(tmp_path, encoder=WrongHash())


def test_guard_runs_before_the_encoder_is_even_touched(tmp_path):
    """A refused run must not construct an encoder, so no weights are ever loaded."""
    built = []

    def factory():
        built.append(1)
        return ImpersonatingEncoder()

    with pytest.raises(ORUN.FormalRunRefused):
        FML.run_formal_job(arm_id=cfg.ARM_V01_DERIVED, replicate=0,
                           out_dir=str(tmp_path / "out"), confirm="wrong",
                           protocol_sha256=frozen_sha(), encoder=None,
                           encoder_factory=factory)
    assert built == [], "the encoder factory must not run before the guard passes"


def test_the_formal_cli_exposes_no_scientific_knob():
    """The real contract: argparse must offer only arm, replicate, out-dir and authorization."""
    import argparse
    import runpy
    import sys
    mod = runpy.run_path(os.path.join(ORUN._V0_2_ROOT, "tools", "run_online_bridge.py"),
                         run_name="__not_main__")
    captured = {}
    real_parse = argparse.ArgumentParser.parse_args

    def fake_parse(self, *a, **k):
        for act in self._subparsers._group_actions[0].choices.items():
            captured[act[0]] = [o for A in act[1]._actions for o in A.option_strings]
        raise SystemExit(0)

    argparse.ArgumentParser.parse_args = fake_parse
    try:
        try:
            mod["main"]([])
        except SystemExit:
            pass
    finally:
        argparse.ArgumentParser.parse_args = real_parse

    allowed = {"-h", "--help", "--arm", "--replicate", "--out-dir", "--confirm",
               "--protocol-sha256", "--no-batch-encoding"}
    assert set(captured["formal"]) <= allowed, f"formal exposes {set(captured['formal'])}"
    for forbidden in ("--total-steps", "--batch-size", "--n-train-layouts",
                      "--streams-per-train-layout", "--validation-interval",
                      "--val-streams-per-layout", "--val-transitions-per-stream"):
        assert forbidden not in captured["formal"]
        assert forbidden not in captured["campaign"]


# ======================================================================
# Formal runner — the happy path, with the heavy internals doubled
# ======================================================================

@pytest.fixture
def doubled(monkeypatch):
    """Replace layout/validation/freeze/figures/run_one so only the contract is exercised."""
    calls = {"run_one": [], "val_bank": []}

    monkeypatch.setattr(ORUN, "build_layout_context",
                        lambda config: {"bank": [], "train_layout_ids": ["orw_layout_000"],
                                        "validation_layout_ids": ["orw_layout_004"],
                                        "sealed_layout_ids": [],
                                        "disjoint_from_stage_a": {"disjoint": True}})

    def fake_bank(arm, ctx, config, encoder, **kw):
        calls["val_bank"].append(arm.arm_id)
        return {"z_t": [], "action": [], "z_t1": [], "layout_id": [],
                "paired_command_id": [], "n_transitions": cfg.VAL_N_TRANSITIONS,
                "layout_ids": ctx["validation_layout_ids"], "streams": [],
                "movement": {}, "identity_sha256": "deadbeef"}
    monkeypatch.setattr(ORUN, "build_validation_bank", fake_bank)
    monkeypatch.setattr(ORUN, "freeze", lambda out_dir, config, ctx, **kw: {
        "experiment_manifest": {"manifest_sha256": "manifest0"},
        "layout_manifest": {"manifest_sha256": "layout0"}, "seed_mapping": {}})

    def fake_figs(runs, out_dir, **kw):
        os.makedirs(out_dir, exist_ok=True)
        p = os.path.join(out_dir, "learning_dynamics.png")
        with open(p, "wb") as fh:
            fh.write(b"\x89PNG\r\n\x1a\n")
        return [p]
    monkeypatch.setattr("seed_world.online_figures.generate_all", fake_figs)

    def fake_run_one(arm_id, replicate, ctx, config, encoder, val_bank, out_dir, **kw):
        calls["run_one"].append((arm_id, replicate))
        total = cfg.FORMAL_TOTAL_STEPS
        gen = cfg.FORMAL_GENERATED_TRANSITIONS
        content = {
            "kind": "formal", "arm": arm_id, "replicate": replicate,
            "run_status": cfg.RUN_STATUS_COMPLETE, "status_reason": "ok",
            "validation_curve": [[s, 0.5] for s in cfg.validation_schedule()],
            "selection": {"selected_step": 500, "step_0_eligible": False,
                          "selection_boundary_censored": False},
            "checkpoint_sha256": "ckpt0",
            "fixed_exposure_metrics": {str(s): {} for s in cfg.FIXED_EXPOSURE_STEPS},
            "exposure": {"optimizer_step": total, "examples_presented": gen,
                         "generated_transitions": gen, "distinct_transitions": gen,
                         "replay_ratio": 0, "observed_reuse": 0, "resets_performed": 0,
                         "n_active_streams": cfg.FORMAL_N_STREAMS, "wall_clock_seconds": 1.0},
            "hashes": kw.get("hashes", {}),
        }
        return {"record": {"content": content, "record_sha256": "rec0"},
                "figure_data": [], "world": ([], [])}
    return calls, fake_run_one


def test_a_valid_formal_job_calls_run_one_exactly_once(tmp_path, doubled):
    calls, fake_run_one = doubled
    out = _formal(tmp_path, run_one=fake_run_one)
    assert calls["run_one"] == [(cfg.ARM_V01_DERIVED, 0)], "exactly one job, once"
    assert calls["val_bank"] == [cfg.ARM_V01_DERIVED], "only this arm's bank is built"
    assert out["validation"]["valid"] is True
    assert os.path.isfile(os.path.join(out["out_dir"], FML.RUN_COMPLETE_NAME))


@pytest.mark.parametrize("replicate", list(cfg.REPLICATES))
def test_replicate_resolves_the_registered_seeds(tmp_path, doubled, replicate):
    calls, fake_run_one = doubled
    out = _formal(tmp_path, name=f"r{replicate}", replicate=replicate, run_one=fake_run_one)
    job = json.load(open(os.path.join(out["out_dir"], FML.JOB_RECORD_NAME), encoding="utf-8"))
    assert job["seeds"]["replicate_index"] == replicate
    assert job["seeds"]["model_seed"] == S.derive_seed(S.ROLE_MODEL_INIT, replicate=replicate)
    assert job["seeds"]["registered_replicates"] == list(cfg.REPLICATES)


def test_no_other_arm_or_replicate_runs(tmp_path, doubled):
    calls, fake_run_one = doubled
    _formal(tmp_path, arm_id=cfg.ARM_V02_BINOCULAR, replicate=3, run_one=fake_run_one)
    assert calls["run_one"] == [(cfg.ARM_V02_BINOCULAR, 3)]
    assert calls["val_bank"] == [cfg.ARM_V02_BINOCULAR]


def test_formal_artifacts_carry_no_smoke_record(tmp_path, doubled):
    _calls, fake_run_one = doubled
    out = _formal(tmp_path, run_one=fake_run_one)
    index = json.load(open(os.path.join(out["out_dir"], ORUN.SELECTION_RECORDS_NAME),
                           encoding="utf-8"))
    assert index["kind"] == "formal" and index["mode"] == cfg.MODE_FORMAL
    assert cfg.SMOKE_MARKER not in json.dumps(index)
    assert cfg.SMOKE_RECORD_KIND not in json.dumps(index)
    REC.assert_formal_index_clean(index)          # would raise on any smoke record


def test_formal_job_opens_no_confirmatory_content(tmp_path, doubled):
    import inspect
    _calls, fake_run_one = doubled
    out = _formal(tmp_path, run_one=fake_run_one)
    blob = json.dumps(json.load(open(os.path.join(out["out_dir"], FML.RUN_COMPLETE_NAME),
                                     encoding="utf-8")))
    assert '"confirmatory_payload_opened": false' in blob.lower()
    src = inspect.getsource(FML)
    assert cfg.ROLE_CONFIRMATORY not in src.replace("ROLE_CONFIRMATORY", "")


def test_marker_is_written_only_after_validation(tmp_path, monkeypatch, doubled):
    calls, fake_run_one = doubled
    monkeypatch.setattr(FML, "validate_formal_artifacts",
                        lambda *a, **k: {"valid": False, "reason": "forced", "checks": {}})
    with pytest.raises(FML.FormalJobError, match="failed validation"):
        _formal(tmp_path, run_one=fake_run_one)
    assert not os.path.exists(tmp_path / "out" / FML.RUN_COMPLETE_NAME)
    assert os.path.isdir(tmp_path / "out"), "the failed attempt is preserved as evidence"


# ======================================================================
# Campaign — the matrix
# ======================================================================

def test_matrix_is_exactly_ten_unique_jobs_in_paired_order():
    jobs = CAMP.build_matrix()
    assert len(jobs) == 10
    assert len({j.key for j in jobs}) == 10
    assert [(j.replicate, j.arm) for j in jobs] == [
        (r, a) for r in cfg.REPLICATES for a in cfg.ARMS]
    for i in range(0, 10, 2):
        assert jobs[i].replicate == jobs[i + 1].replicate, "arms are paired per replicate"
        assert jobs[i].arm != jobs[i + 1].arm


def test_matrix_rejects_a_duplicated_configuration():
    with pytest.raises(CAMP.CampaignError, match="duplicate"):
        CAMP.build_matrix(replicates=(0, 0), arms=cfg.ARMS)


# ======================================================================
# Campaign — completeness, recovery, and evidence
# ======================================================================

def _write_complete_attempt(path, arm, replicate, *, corrupt_marker=False,
                            omit_marker=False, bad_exposure=False):
    """Fabricate an attempt directory that the validators should accept (or not)."""
    os.makedirs(os.path.join(path, "figures"), exist_ok=True)
    with open(os.path.join(path, "figures", "f.png"), "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n")
    total, gen = cfg.FORMAL_TOTAL_STEPS, cfg.FORMAL_GENERATED_TRANSITIONS
    exposure = {"optimizer_step": total, "examples_presented": gen,
                "generated_transitions": gen, "distinct_transitions": gen,
                "replay_ratio": 0, "observed_reuse": 0, "resets_performed": 0,
                "n_active_streams": cfg.FORMAL_N_STREAMS, "wall_clock_seconds": 2.0}
    if bad_exposure:
        exposure["replay_ratio"] = 0.5
    content = {"kind": "formal", "arm": arm, "replicate": replicate,
               "run_status": cfg.RUN_STATUS_COMPLETE,
               "validation_curve": [[s, 0.5] for s in cfg.validation_schedule()],
               "selection": {"selected_step": 500, "step_0_eligible": False,
                             "selection_boundary_censored": False},
               "checkpoint_sha256": "ckpt", "exposure": exposure,
               "fixed_exposure_metrics": {str(s): {} for s in cfg.FIXED_EXPOSURE_STEPS}}
    REC.write_json(os.path.join(path, ORUN.SELECTION_RECORDS_NAME),
                   {"kind": "formal", "mode": cfg.MODE_FORMAL,
                    "runs": [{"content": content}]})
    REC.write_json(os.path.join(path, ORUN.REGISTRY_NAME), {"artifacts": []})
    if omit_marker:
        return
    marker = {"completed_at": "t", "arm": arm, "replicate": replicate,
              "protocol_version": cfg.PROTOCOL_VERSION,
              "protocol_sha256": ORUN.registered_protocol_sha256(),
              "encoder_param_sha256": COMMITTED_ENCODER_PARAM_SHA256,
              "runner_commit": "abc1234", "selected_step": 500}
    if corrupt_marker:
        with open(os.path.join(path, FML.RUN_COMPLETE_NAME), "w", encoding="utf-8") as fh:
            fh.write("{ this is not json")
        return
    REC.write_json(os.path.join(path, FML.RUN_COMPLETE_NAME), marker)


def test_a_directory_without_a_marker_is_not_complete(tmp_path):
    d = tmp_path / "a"
    _write_complete_attempt(str(d), cfg.ARM_V01_DERIVED, 0, omit_marker=True)
    assert FML.job_is_complete(str(d), cfg.ARM_V01_DERIVED, 0)["complete"] is False


def test_a_corrupted_marker_is_rejected(tmp_path):
    d = tmp_path / "b"
    _write_complete_attempt(str(d), cfg.ARM_V01_DERIVED, 0, corrupt_marker=True)
    v = FML.job_is_complete(str(d), cfg.ARM_V01_DERIVED, 0)
    assert v["complete"] is False and "RUN_COMPLETE" in v["reason"]


def test_a_marker_alone_is_not_enough_the_artifacts_are_revalidated(tmp_path):
    d = tmp_path / "c"
    _write_complete_attempt(str(d), cfg.ARM_V01_DERIVED, 0, bad_exposure=True)
    v = FML.job_is_complete(str(d), cfg.ARM_V01_DERIVED, 0)
    assert v["complete"] is False and "revalidation failed" in v["reason"]


def test_a_valid_attempt_is_complete(tmp_path):
    d = tmp_path / "d"
    _write_complete_attempt(str(d), cfg.ARM_V01_DERIVED, 0)
    assert FML.job_is_complete(str(d), cfg.ARM_V01_DERIVED, 0)["complete"] is True


# ======================================================================
# Campaign — driving, skipping, failing, resuming
# ======================================================================

@pytest.fixture
def campaign(tmp_path):
    return str(tmp_path / "camp"), CAMP.campaign_identity("abc1234def")


def _runner_that_completes(fail_on=None):
    seen = []

    def runner(job, out_dir, confirm, protocol_sha256, **kw):
        seen.append(job.key)
        if fail_on and job.key == fail_on:
            os.makedirs(out_dir, exist_ok=True)
            REC.write_json(os.path.join(out_dir, "partial.json"), {"stage": "interrupted"})
            return {"exit_code": 1, "seconds": 0.1, "argv": [], "log": None}
        _write_complete_attempt(out_dir, job.arm, job.replicate)
        return {"exit_code": 0, "seconds": 0.1, "argv": [], "log": None}

    runner.seen = seen
    return runner


@pytest.mark.parametrize("confirm,sha", [(None, None), ("wrong", None),
                                         (TOKEN, "0" * 64), (None, "0" * 64)])
def test_campaign_refuses_before_creating_anything(campaign, confirm, sha):
    """An unauthorized campaign must not create a directory, manifest, lock, or attempt."""
    d, _ = campaign
    runner = _runner_that_completes()
    with pytest.raises(ORUN.FormalRunRefused):
        CAMP.run_campaign(d, confirm=confirm,
                          protocol_sha256=sha if sha else frozen_sha(),
                          runner_commit="abc1234def", job_runner=runner,
                          on_line=lambda s: None)
    assert runner.seen == [], "no job may be spawned by an unauthorized campaign"
    assert not os.path.exists(d), "no campaign directory may be created"


def test_campaign_runs_all_ten_jobs_in_order_without_pauses(campaign):
    d, ident = campaign
    runner = _runner_that_completes()
    status = CAMP.run_campaign(d, confirm=TOKEN, protocol_sha256=frozen_sha(),
                               runner_commit="abc1234def", job_runner=runner,
                               on_line=lambda s: None)
    assert runner.seen == [j.key for j in CAMP.build_matrix()]
    assert status["campaign_complete"] is True and status["n_complete"] == 10


def test_a_complete_campaign_does_not_run_again(campaign):
    d, _ = campaign
    first = _runner_that_completes()
    CAMP.run_campaign(d, confirm=TOKEN, protocol_sha256=frozen_sha(),
                      runner_commit="abc1234def", job_runner=first, on_line=lambda s: None)
    second = _runner_that_completes()
    status = CAMP.run_campaign(d, confirm=TOKEN, protocol_sha256=frozen_sha(),
                               runner_commit="abc1234def", job_runner=second,
                               on_line=lambda s: None)
    assert second.seen == [], "no job re-executes"
    assert status["campaign_complete"] is True


def test_a_failure_stops_every_subsequent_job_and_preserves_evidence(campaign):
    d, _ = campaign
    runner = _runner_that_completes(fail_on="replicate-1/v01_derived")
    with pytest.raises(CAMP.CampaignError, match="replicate-1/v01_derived failed"):
        CAMP.run_campaign(d, confirm=TOKEN, protocol_sha256=frozen_sha(),
                          runner_commit="abc1234def", job_runner=runner,
                          on_line=lambda s: None)
    assert runner.seen == ["replicate-0/v01_derived", "replicate-0/v02_binocular",
                           "replicate-1/v01_derived"], "nothing after the failure starts"
    status = CAMP.read_json(os.path.join(d, CAMP.CAMPAIGN_STATUS_NAME))
    assert status["campaign_state"] == CAMP.STATUS_FAILED
    job = next(j for j in status["jobs"] if j["key"] == "replicate-1/v01_derived")
    assert job["status"] == CAMP.STATUS_INVALID and job["n_attempts"] == 1
    assert os.path.isfile(os.path.join(job["attempts"][0]["path"], "partial.json"))


def test_a_retry_uses_a_new_attempt_directory_and_preserves_the_old_one(campaign):
    d, _ = campaign
    failing = _runner_that_completes(fail_on="replicate-0/v01_derived")
    with pytest.raises(CAMP.CampaignError):
        CAMP.run_campaign(d, confirm=TOKEN, protocol_sha256=frozen_sha(),
                          runner_commit="abc1234def", job_runner=failing,
                          on_line=lambda s: None)
    job = CAMP.Job(replicate=0, arm=cfg.ARM_V01_DERIVED)
    first = CAMP.existing_attempts(d, job)
    assert len(first) == 1 and CAMP.next_attempt_number(d, job) == 2

    ok = _runner_that_completes()
    CAMP.run_campaign(d, confirm=TOKEN, protocol_sha256=frozen_sha(),
                      runner_commit="abc1234def", job_runner=ok, on_line=lambda s: None)
    after = CAMP.existing_attempts(d, job)
    assert len(after) == 2, "a retry adds a directory"
    assert first[0] in after, "the earlier attempt is preserved, never overwritten"
    assert os.path.isfile(os.path.join(first[0], "partial.json"))
    assert not os.path.isfile(os.path.join(first[0], FML.RUN_COMPLETE_NAME))


def test_campaign_resumes_from_the_first_incomplete_job(campaign):
    d, ident = campaign
    CAMP.open_campaign(d, ident)
    for job in CAMP.build_matrix()[:3]:
        _write_complete_attempt(CAMP.attempt_dir(d, job, 1), job.arm, job.replicate)
    runner = _runner_that_completes()
    CAMP.run_campaign(d, confirm=TOKEN, protocol_sha256=frozen_sha(),
                      runner_commit="abc1234def", job_runner=runner, on_line=lambda s: None)
    assert runner.seen == [j.key for j in CAMP.build_matrix()[3:]]


def test_no_partial_checkpoint_is_ever_resumed(campaign):
    d, ident = campaign
    CAMP.open_campaign(d, ident)
    job = CAMP.build_matrix()[0]
    stale = CAMP.attempt_dir(d, job, 1)
    os.makedirs(stale)
    REC.write_json(os.path.join(stale, "checkpoints.json"), {"step": 617})
    runner = _runner_that_completes()
    CAMP.run_campaign(d, confirm=TOKEN, protocol_sha256=frozen_sha(),
                      runner_commit="abc1234def", job_runner=runner, on_line=lambda s: None)
    assert job.key in runner.seen, "the job re-runs from the start"
    assert os.path.isfile(os.path.join(stale, "checkpoints.json")), "evidence preserved"
    import inspect
    src = inspect.getsource(CAMP)
    assert "resume" not in src.lower().replace("resumable", "").replace(
        "resumes", "").replace("resumed", "")


# ======================================================================
# Campaign — identity, atomicity, locking
# ======================================================================

@pytest.mark.parametrize("field,value", [
    ("runner_commit", "9999999zzz"),
    ("protocol_sha256", "0" * 64),
    ("encoder_param_sha256", "f" * 64),
])
def test_an_incompatible_identity_is_not_the_same_campaign(campaign, field, value):
    d, ident = campaign
    CAMP.open_campaign(d, ident)
    other = dict(ident)
    other[field] = value
    with pytest.raises(CAMP.CampaignError, match="different campaign"):
        CAMP.open_campaign(d, other)


def test_status_writes_are_atomic(tmp_path):
    p = str(tmp_path / "s.json")
    CAMP.write_json_atomic(p, {"a": 1})
    CAMP.write_json_atomic(p, {"a": 2})
    assert CAMP.read_json(p) == {"a": 2}
    assert [f for f in os.listdir(tmp_path) if ".tmp-" in f] == [], "no temp file left behind"


def test_two_concurrent_campaigns_are_prevented(campaign):
    d, ident = campaign
    CAMP.open_campaign(d, ident)
    first = CAMP.CampaignLock(d)
    first.acquire()
    second = CAMP.CampaignLock(d)
    with pytest.raises(CAMP.CampaignLocked, match="locked by"):
        second.acquire()
    first.release()
    second.acquire()          # released lease is free
    second.release()


def test_a_stale_lease_is_taken_over_without_destroying_evidence(campaign):
    d, ident = campaign
    CAMP.open_campaign(d, ident)
    dead = CAMP.CampaignLock(d, lease_seconds=0, owner="disconnected-runtime")
    dead.acquire()
    fresh = CAMP.CampaignLock(d, lease_seconds=0)
    payload = fresh.acquire()
    assert payload["took_over_from"] == "disconnected-runtime"
    assert payload["previous_lease"]["owner"] == "disconnected-runtime"
    with pytest.raises(CAMP.CampaignLocked):
        CAMP.CampaignLock(d, lease_seconds=10_000).acquire(takeover_stale=False)


def test_campaign_index_carries_no_cross_version_score(campaign):
    d, _ = campaign
    runner = _runner_that_completes()
    status = CAMP.run_campaign(d, confirm=TOKEN, protocol_sha256=frozen_sha(),
                               runner_commit="abc1234def", job_runner=runner,
                               on_line=lambda s: None)
    blob = json.dumps(status).lower()
    for forbidden in ("aggregate_score", "combined_loss", "shared_loss", "v0.1_vs_v0.2",
                      "winner", "faster"):
        assert forbidden not in blob
    table = CAMP.summary_table(status)
    assert "no shared loss, no cross-version score" in table
    assert len([l for l in table.splitlines() if "replicate-" in l]) == 10


def test_campaign_directory_is_keyed_by_protocol_and_commit():
    ident = CAMP.campaign_identity("66f4e15e2deb636f9a2f5008b4e9fbb7a0f1ae5a")
    name = CAMP.campaign_dir_name(ident)
    assert name.startswith(f"{cfg.PROTOCOL_VERSION}_")
    assert ident["protocol_sha256"][:8] in name and "66f4e15" in name


def test_formal_argv_contains_only_arm_replicate_outdir_and_authorization():
    job = CAMP.Job(replicate=2, arm=cfg.ARM_V02_BINOCULAR)
    argv = CAMP.build_formal_argv(job, "/tmp/out", TOKEN, frozen_sha())
    assert "--arm" in argv and cfg.ARM_V02_BINOCULAR in argv
    assert "--replicate" in argv and "2" in argv
    assert "--out-dir" in argv and "--confirm" in argv and "--protocol-sha256" in argv
    for forbidden in ("--total-steps", "--n-train-layouts", "--streams-per-train-layout",
                      "--validation-interval", "--val-streams-per-layout"):
        assert forbidden not in argv
