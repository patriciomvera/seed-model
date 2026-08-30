"""The Phase 3-F innate-foraging closure campaign, and its website-replay export.

Engineering tests only. Everything here uses the labelled fixture encoder and temporary
directories; nothing here runs the real encoder, writes a committed artifact, or is a
scientific result.

The load-bearing test in this file is
:func:`test_recording_a_replay_changes_nothing_at_all` — a deterministic A/B run of the same
bout with and without the website-replay recorder attached, requiring bit-identical behaviour
*and* bit-identical learner state. Everything the website needs is recorded by a component
that this test proves cannot influence the organism.
"""

from __future__ import annotations

import copy
import json
import math
import os
import subprocess
import sys

import numpy as np
import pytest
import torch

from tests.fake_encoder import FakeEncoder
from seed_world import phase3f_energy_agent as AG
from seed_world import phase3f_energy_config as cfg
from seed_world import phase3f_energy_episodes as EP
from seed_world import phase3f_energy_seeds as S
from seed_world import phase3f_innate as INN
from seed_world import phase3f_innate_closure as CL
from seed_world import phase3f_instinct as INST
from seed_world import phase3f_replay as RP
from seed_world import phase3f_roles as RL
from seed_world.pipeline import renderer_for_world

REPO_V0_2 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(scope="module")
def bank():
    return [b for b in RL.build_bank() if b.role == cfg.ROLE_TRAINING][:2]


@pytest.fixture(scope="module")
def env(bank):
    return EP.build_environment(bank[0].world, bank[0].layout_id,
                                world_seed=INN.INNATE_SEED)


@pytest.fixture(scope="module")
def renderers():
    cache = {}

    def _for(world):
        if id(world) not in cache:
            cache[id(world)] = renderer_for_world(world)
        return cache[id(world)]
    return _for


@pytest.fixture(scope="module")
def fixture_campaign(tmp_path_factory, bank):
    """One complete fixture replicate, reused by every test that needs a finished job."""
    root = str(tmp_path_factory.mktemp("closure"))
    CL.write_registry(root)
    CL.run_replicate(encoder=FakeEncoder(), campaign_dir=root, replicate=0, bank=bank)
    return root


# ---------------------------------------------------------------------------
# The matrix and the seed registry.
# ---------------------------------------------------------------------------

def test_the_matrix_is_exactly_five_replicates_of_eight_bouts():
    assert CL.N_REPLICATES == 5
    assert CL.REPLICATES == (0, 1, 2, 3, 4)
    assert CL.BOUTS_PER_REPLICATE == INN.INNATE_EPISODES == 8
    assert CL.TOTAL_BOUTS == 40
    jobs = CL.job_matrix()
    assert [j.job_id for j in jobs] == [f"replicate_{i:02d}" for i in range(5)]
    assert [j.replicate for j in jobs] == [0, 1, 2, 3, 4]


def test_replicate_zero_preserves_the_local_seed_bundle():
    """The reference replicate is declared, not derived, so it stays recognizable."""
    b = CL.bundle_for(0)
    assert b.world_seed == b.model_seed == INN.INNATE_SEED == cfg.PROBE_SEED == 0
    assert b.origin == CL.REFERENCE_ORIGIN
    assert b.world_seed_key is None and b.model_seed_key is None

    # And it therefore reproduces the local probe's exact source schedule.
    from seed_world import phase3f_energy_food as FOOD
    bank = [x for x in RL.build_bank() if x.role == cfg.ROLE_TRAINING][:2]
    e = EP.build_environment(bank[0].world, bank[0].layout_id, world_seed=b.world_seed)
    pose = e.start_pose(role=INN.INNATE_ROLE, episode=0)
    seq = FOOD.predeclare_sequence(
        e.base_world, role=INN.INNATE_ROLE, world_seed=b.world_seed,
        layout_id=e.layout_id, episode=0, count=INN.INNATE_SOURCES_PER_EPISODE,
        start_pose=(pose.x, pose.y))
    committed = json.load(open(os.path.join(
        REPO_V0_2, "experiments", "phase_3f_energy_foraging_v1", "_innate_foraging_probe",
        INN.INNATE_PROTOCOL_VERSION, INN.SOURCE_SCHEDULE_FILE), encoding="utf-8"))
    placements = committed["content"]["placements"][f"{e.layout_id}#episode0"]
    assert [p["food_position"] for p in placements] == \
        [[round(s.center[0], 9), round(s.center[1], 9)] for s in seq]


def test_replicates_one_to_four_are_deterministically_derived():
    """Same key, same seed, every time and in every process. No ambient RNG, no hash()."""
    for r in (1, 2, 3, 4):
        b = CL.bundle_for(r)
        assert b.origin == CL.DERIVED_ORIGIN
        assert b.world_seed == CL.derive_seed(CL.SEED_DOMAIN_WORLD, replicate=r)
        assert b.model_seed == CL.derive_seed(CL.SEED_DOMAIN_MODEL, replicate=r)
        assert b.world_seed_key == f"{CL.CLOSURE_CAMPAIGN_ID}|{CL.SEED_DOMAIN_WORLD}|{r}"
        assert 0 < b.world_seed < 2 ** 64 and 0 < b.model_seed < 2 ** 64
    # Rebuilding the registry is a pure function of the campaign identity.
    assert CL.build_seed_registry() == CL.SEED_REGISTRY
    # Replicate 0 deliberately uses ONE registered seed for both roles, exactly as the
    # committed local probe did. Every derived seed is distinct from every other and from it,
    # so no two replicates share a world or a model stream.
    assert CL.bundle_for(0).world_seed == CL.bundle_for(0).model_seed == INN.INNATE_SEED
    derived = [b.world_seed for b in CL.SEED_REGISTRY[1:]] + \
              [b.model_seed for b in CL.SEED_REGISTRY[1:]]
    assert len(set(derived)) == len(derived) == 8
    assert INN.INNATE_SEED not in derived
    assert len({b.world_seed for b in CL.SEED_REGISTRY}) == CL.N_REPLICATES


def test_seed_derivation_is_a_separate_process_stable_sha256():
    """Prove it across a process boundary, where Python's hash() would disagree."""
    script = ("from seed_world import phase3f_innate_closure as CL;"
              "import json;"
              "print(json.dumps([[b.world_seed, b.model_seed] for b in CL.SEED_REGISTRY]))")
    out = subprocess.run([sys.executable, "-c", script], cwd=REPO_V0_2,
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert json.loads(out.stdout.strip()) == \
        [[b.world_seed, b.model_seed] for b in CL.SEED_REGISTRY]


def test_an_unregistered_replicate_or_domain_is_refused():
    for bad in (-1, 5, 99):
        with pytest.raises(CL.SeedRegistryError):
            CL.bundle_for(bad)
        with pytest.raises(CL.SeedRegistryError):
            CL.derive_seed(CL.SEED_DOMAIN_WORLD, replicate=bad)
    with pytest.raises(CL.SeedRegistryError):
        CL.derive_seed("some_other_domain", replicate=1)


def test_the_seed_registry_and_specification_are_hashed():
    a = CL.seed_registry_sha256()
    b = CL.specification_sha256()
    assert len(a) == len(b) == 64
    assert CL.seed_registry_record()["content"]["no_seed_search"] is True
    assert CL.seed_registry_record()["content"]["no_seed_cli_flag"] is True
    spec = CL.specification_record()["content"]
    assert spec["seed_registry_sha256"] == a
    assert spec["min_replicates_meeting_closure"] == 3
    assert list(spec["closure_criteria"]) == list(CL.CLOSURE_CRITERIA)


def test_the_five_closure_criteria_are_the_committed_local_ones():
    """Recovered from the artifact, not reconstructed from prose."""
    committed = json.load(open(os.path.join(
        REPO_V0_2, "experiments", "phase_3f_energy_foraging_v1", "_innate_foraging_probe",
        INN.INNATE_PROTOCOL_VERSION, INN.RESULT_FILE), encoding="utf-8"))
    assert set(CL.CLOSURE_CRITERIA) == \
        set(committed["content"]["functional_closure"]["checks"])


# ---------------------------------------------------------------------------
# No exposed scientific knob.
# ---------------------------------------------------------------------------

def test_the_cli_exposes_no_seed_or_parameter_flag():
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "run_closure", os.path.join(REPO_V0_2, "tools", "run_phase_3f_innate_closure.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    flags = module.option_strings()
    assert flags == {"-h", "--help", "--campaign-dir", "--encoder", "--out-dir",
                     "--replicate"}
    for banned in ("--seed", "--world-seed", "--model-seed", "--bouts", "--horizon",
                   "--epsilon", "--condition", "--layouts", "--memory", "--token",
                   "--lr", "--radius", "--episodes", "--tune"):
        assert banned not in flags
    # --replicate takes an INDEX from the registered matrix, never a seed value.
    choices = module.build_parser()._subparsers._group_actions[0].choices
    rep = [a for a in choices["run-replicate"]._actions
           if "--replicate" in a.option_strings][0]
    assert rep.choices == list(CL.REPLICATES)
    assert rep.type is int


def test_the_food_memory_condition_cannot_be_enabled_here():
    src = open(os.path.join(REPO_V0_2, "seed_world", "phase3f_innate_closure.py"),
               encoding="utf-8").read()
    assert "food_memory=True" not in src
    assert "AtomicFoodMemoryLearner" not in src
    assert CL.frozen_configuration()["food_memory_condition_enabled"] is False
    assert CL.frozen_configuration()["learned_selector_may_replace_instinct"] is False


# ---------------------------------------------------------------------------
# Parameter drift.
# ---------------------------------------------------------------------------

def test_no_parameter_drift_passes_on_the_live_configuration():
    live = CL.frozen_configuration()
    assert CL.assert_no_parameter_drift(live)["drift"] is False


def test_a_drifted_parameter_is_refused():
    drifted = copy.deepcopy(CL.frozen_configuration())
    drifted["energy"]["on_feed"] = 0.5
    with pytest.raises(CL.ParameterDriftError):
        CL.assert_no_parameter_drift(drifted)
    drifted2 = copy.deepcopy(CL.frozen_configuration())
    drifted2["instinct"]["manifest_sha256"] = "0" * 64
    with pytest.raises(CL.ParameterDriftError):
        CL.assert_no_parameter_drift(drifted2)


# ---------------------------------------------------------------------------
# Append-only attempts, resume, and refusal to skip a corrupted job.
# ---------------------------------------------------------------------------

def test_attempts_are_append_only(fixture_campaign):
    root = fixture_campaign
    assert CL.existing_attempts(root, "replicate_00") == [0]
    assert CL.next_attempt(root, "replicate_00") == 1
    assert CL.attempt_dir(root, "replicate_00", 1).endswith("attempt_001")
    # The completed attempt directory still exists and was not rewritten.
    done = CL.completed_attempt(root, "replicate_00")
    assert done is not None and done.endswith("attempt_000")


def test_resume_skips_only_complete_and_revalidated_jobs(fixture_campaign):
    status = CL.campaign_status(fixture_campaign)
    assert status["n_complete"] == 1 and status["n_pending"] == 4
    assert status["jobs"][0]["complete"] is True
    assert all(not r["complete"] for r in status["jobs"][1:])


def test_an_incomplete_attempt_is_not_treated_as_complete(tmp_path, bank):
    root = str(tmp_path)
    CL.write_registry(root)
    # A job directory that exists but holds no completed attempt is still pending.
    os.makedirs(CL.attempt_dir(root, "replicate_01", 0), exist_ok=True)
    assert CL.completed_attempt(root, "replicate_01") is None
    assert CL.campaign_status(root)["n_complete"] == 0


def test_an_invalid_completed_artifact_is_not_silently_skipped(fixture_campaign, tmp_path):
    """A completed job whose artifacts moved raises rather than being skipped."""
    import shutil

    root = str(tmp_path / "copy")
    shutil.copytree(fixture_campaign, root)
    result = os.path.join(CL.attempt_dir(root, "replicate_00", 0), INN.RESULT_FILE)
    payload = json.load(open(result, encoding="utf-8"))
    payload["content"]["summary"]["n_natural_feedings"] = 999    # tamper
    with open(result, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(payload, fh, indent=1, sort_keys=True)
    with pytest.raises(Exception):
        CL.completed_attempt(root, "replicate_00")


def test_a_failed_attempt_preserves_its_evidence(tmp_path, bank):
    """An interruption writes a failed record and keeps the directory exactly as it was."""
    root = str(tmp_path)
    CL.write_registry(root)

    class _Exploding:
        embedding_dim = 384
        is_reference_geometry = False
        frozen = True

        def encode(self, image):
            raise RuntimeError("simulated Colab interruption")

    with pytest.raises(RuntimeError):
        CL.run_replicate(encoder=_Exploding(), campaign_dir=root, replicate=1, bank=bank)
    path = CL.attempt_dir(root, "replicate_01", 0)
    assert os.path.isdir(path)
    record = json.load(open(os.path.join(path, CL.JOB_RECORD_FILE), encoding="utf-8"))
    assert record["content"]["status"] == CL.STATUS_FAILED
    assert "simulated Colab interruption" in record["content"]["error"]
    # It is not complete, so a resume retries it in a NEW attempt under the same seed.
    assert CL.completed_attempt(root, "replicate_01") is None
    assert CL.next_attempt(root, "replicate_01") == 1
    assert CL.bundle_for(1).world_seed == \
        record["content"]["seed_bundle"]["world_seed"]


def test_a_campaign_directory_refuses_a_different_specification(fixture_campaign,
                                                                monkeypatch):
    monkeypatch.setattr(CL, "MIN_REPLICATES_MEETING_CLOSURE", 4)
    with pytest.raises(CL.ClosureError):
        CL.write_registry(fixture_campaign)


def test_aggregation_refuses_until_all_five_are_complete(fixture_campaign):
    with pytest.raises(CL.ClosureError):
        CL.summarize_campaign(fixture_campaign)


def test_one_process_per_replicate_is_how_the_campaign_launches():
    src = open(os.path.join(REPO_V0_2, "seed_world", "phase3f_innate_closure.py"),
               encoding="utf-8").read()
    assert "subprocess.run(argv" in src
    assert '"run-replicate"' in src
    assert CL.specification_record()["content"]["one_process_per_replicate"] is True


# ---------------------------------------------------------------------------
# The completed job: validity, summary and reference comparison.
# ---------------------------------------------------------------------------

def test_a_completed_job_passes_every_hard_validity_requirement(fixture_campaign):
    record = json.load(open(os.path.join(
        CL.attempt_dir(fixture_campaign, "replicate_00", 0), CL.JOB_RECORD_FILE),
        encoding="utf-8"))["content"]
    checks = record["validity"]["checks"]
    assert record["validity"]["all_passed"] is True
    for key in ("zero_forced_feeding", "zero_privileged_input_violations",
                "zero_replaced_actions", "energy_restored_on_every_feeding",
                "food_memory_condition_disabled", "no_seed_search", "no_tuning",
                "learned_selector_not_consulted",
                "all_feeding_contacts_physically_valid"):
        assert checks[key] is True, key


def test_the_summary_uses_replicate_and_bout_units(fixture_campaign):
    record = json.load(open(os.path.join(
        CL.attempt_dir(fixture_campaign, "replicate_00", 0), CL.JOB_RECORD_FILE),
        encoding="utf-8"))["content"]
    s = record["replicate_summary"]
    assert s["n_bouts"] == CL.BOUTS_PER_REPLICATE == len(s["bouts"])
    for key in ("n_bouts_with_a_feeding", "n_natural_feedings",
                "n_bouts_with_repeated_feeding", "outcomes", "mode_counts",
                "mode_fractions", "avoidance_proportion", "approach_bout_cue_offset",
                "observer_only_true_distance", "energy_restored_on_every_feeding",
                "mean_transitions_lived_after_last_feeding", "capped_time_to_first_food",
                "n_collisions", "collision_rate", "n_action_replacements",
                "n_privileged_input_violations", "closure_criteria"):
        assert key in s, key
    assert set(s["closure_criteria"]) == set(CL.CLOSURE_CRITERIA)
    for bout in s["bouts"]:
        assert bout["outcome"] in INN.INNATE_OUTCOMES
        assert bout["n_transitions"] <= cfg.MAX_TRANSITIONS
    assert s["observer_only_true_distance"]["observer_only"] is True


def test_replicate_zero_reproduces_the_committed_local_behaviour(fixture_campaign):
    """The predeclared behavioural fields match exactly, under a DIFFERENT encoder.

    That is the strongest available demonstration of the portability argument: the fixture
    encoder shares nothing numerically with the frozen DINOv2 weights, and the trajectory,
    feeding times, mode counts and energies are still identical, because no encoder output
    ever reaches the instinct's decision.
    """
    cmp = CL.compare_reference_replicate(fixture_campaign)
    assert cmp["compared"] is True
    assert cmp["summary_field_mismatches"] == []
    assert cmp["bout_index_mismatches"] == []
    assert cmp["reproduces_committed_local_run"] is True
    nb = cmp["non_behavioural_fields_reported_separately"]
    assert nb["committed_mean_residual"] != nb["campaign_mean_residual"], \
        "a different encoder must move the residuals, and they are reported separately"
    assert nb["committed_state_hashes"] != nb["campaign_state_hashes"]


def test_campaign_support_needs_three_of_five_replicates():
    assert CL.MIN_REPLICATES_MEETING_CLOSURE == 3
    spec = CL.specification_record()["content"]
    assert spec["min_replicates_meeting_closure"] == 3
    assert set(CL.DESCRIPTIVE_OUTCOMES) == {
        "repeated feeding rate", "starvation rate", "collision rate",
        "avoidance proportion"}


# ---------------------------------------------------------------------------
# The website-replay export.
# ---------------------------------------------------------------------------

def _movement(campaign_dir, bout=0):
    return RP.read_replay(os.path.join(
        CL.attempt_dir(campaign_dir, "replicate_00", 0), "replay",
        f"bout_{bout:02d}_movement.json"), verify=True)


def test_the_replay_timeline_length_matches_the_bout(fixture_campaign):
    record = json.load(open(os.path.join(
        CL.attempt_dir(fixture_campaign, "replicate_00", 0), CL.JOB_RECORD_FILE),
        encoding="utf-8"))["content"]
    for entry in record["replay"]["bouts"]:
        movement = RP.read_replay(os.path.join(
            CL.attempt_dir(fixture_campaign, "replicate_00", 0), entry["movement_file"]))
        report = RP.validate_movement(movement, expect_transitions=entry["n_steps"])
        assert report["n_steps"] == entry["n_steps"]
        assert report["n_feedings"] == entry["n_feedings"]


def test_pose_action_and_event_chronology_is_internally_consistent(fixture_campaign):
    movement = _movement(fixture_campaign)
    steps = movement["content"]["steps"]
    assert [s["step"] for s in steps] == list(range(len(steps)))
    for i, s in enumerate(steps[:-1]):
        assert s["pose_after"] == steps[i + 1]["pose_before"]
        assert s["energy_after"] == steps[i + 1]["energy_before"]
    # Movement is physically consistent with the executed action.
    for s in steps:
        dx = s["pose_after"]["x"] - s["pose_before"]["x"]
        dy = s["pose_after"]["y"] - s["pose_before"]["y"]
        assert math.hypot(dx, dy) == pytest.approx(
            s["executed"]["realized_translation"], abs=2e-6)
        assert s["executed"]["realized_translation"] <= s["executed"]["forward"] + 1e-9


def test_feeding_events_coincide_with_valid_physical_contacts(fixture_campaign):
    movement = _movement(fixture_campaign, bout=0)
    content = movement["content"]
    by_id = {s["source_id"]: s for s in content["world"]["sources"]}
    body_r = content["world"]["body"]["radius"]
    food_r = content["world"]["food"]["radius"]
    n = 0
    for s in content["steps"]:
        if not s["events"]["feeding"]:
            continue
        n += 1
        src = by_id[s["events"]["source_consumed"]]
        d = math.hypot(s["pose_after"]["x"] - src["position"][0],
                       s["pose_after"]["y"] - src["position"][1])
        assert d <= body_r + food_r + 1e-6, "a feeding was recorded without real contact"
        assert s["energy_after"] == pytest.approx(float(cfg.ENERGY_ON_FEED))
        assert s["events"]["energy_restored"] is True
    assert n >= 1


def test_energy_restoration_is_represented_correctly(fixture_campaign):
    for bout in range(CL.BOUTS_PER_REPLICATE):
        content = _movement(fixture_campaign, bout)["content"]
        for s in content["steps"]:
            if s["events"]["feeding"]:
                assert s["energy_after"] == pytest.approx(float(cfg.ENERGY_ON_FEED))
                assert s["energy_after"] > s["energy_before"]
            else:
                assert s["energy_after"] <= s["energy_before"]
                assert s["events"]["energy_restored"] is False


def test_observer_only_data_never_enters_decide(fixture_campaign):
    """Structural on both sides: the fields are labelled, and decide() cannot take them."""
    import inspect

    content = _movement(fixture_campaign)["content"]
    assert set(content["observer_only_fields"]) == set(RP.OBSERVER_ONLY_FIELDS)
    assert content["world"]["observer_only"] is True
    for s in content["steps"]:
        assert set(s["observer_only"]) == {"active_source_position",
                                           "true_distance_to_active_source"}
    assert set(inspect.signature(INST.decide).parameters) == set(INST.LOCAL_INPUTS)
    for banned in ("x", "y", "heading", "food", "source", "distance", "position",
                   "observer"):
        assert banned not in INST.LOCAL_INPUTS
    # The instinct module cannot even import the replay module.
    src = open(os.path.join(REPO_V0_2, "seed_world", "phase3f_instinct.py"),
               encoding="utf-8").read()
    assert "phase3f_replay" not in src


def test_scalar_and_finite_serialization(fixture_campaign):
    content = _movement(fixture_campaign)["content"]
    n = RP.assert_browser_safe(content)
    assert n > 1000
    blob = json.dumps(content)
    assert "NaN" not in blob and "Infinity" not in blob


def test_latents_tensors_and_weights_are_rejected():
    for bad in ({"latent": [0.1, 0.2]}, {"model_weights": [1]}, {"state_dict": {}},
                {"optimizer": {}}, {"hidden_state": [0.0]}, {"belief": [0.0]},
                {"image_frame": "..."}, {"gradient": 1.0}, {"checkpoint": "x"},
                {"github_token": "x"}):
        with pytest.raises(RP.ReplayError):
            RP.assert_browser_safe(bad)
    with pytest.raises(RP.ReplayError):
        RP.assert_browser_safe({"ok": float("nan")})
    with pytest.raises(RP.ReplayError):
        RP.assert_browser_safe({"ok": np.zeros(3)})
    with pytest.raises(RP.ReplayError):
        RP.assert_browser_safe({"ok": torch.zeros(3)})


def test_credentials_and_machine_identifiers_are_absent(fixture_campaign):
    for bad in ({"p": "C:\\Users\\someone\\secret"}, {"p": "/home/someone/x"},
                {"p": "/Users/someone/x"}, {"t": "ghp_abcdefghijklmnop"},
                {"t": "github_pat_abcdefghijklmnop"}):
        with pytest.raises(RP.ReplayError):
            RP.assert_browser_safe(bad)
    attempt = CL.attempt_dir(fixture_campaign, "replicate_00", 0)
    for base, _dirs, files in os.walk(attempt):
        for name in files:
            if not name.endswith(".json"):
                continue
            blob = open(os.path.join(base, name), encoding="utf-8").read()
            for banned in ("ghp_", "github_pat_", "AppData", "Downloads"):
                assert banned not in blob, f"{name} carries {banned!r}"


def test_replay_hashes_are_deterministic(fixture_campaign):
    a = _movement(fixture_campaign)
    b = _movement(fixture_campaign)
    assert a["replay_sha256"] == b["replay_sha256"]
    assert RP.replay_hash(a["content"]) == a["replay_sha256"]
    tweaked = copy.deepcopy(a["content"])
    tweaked["steps"][0]["pose_before"]["x"] += 0.000001
    assert RP.replay_hash(tweaked) != a["replay_sha256"]


def test_the_replay_is_browser_readable_json(fixture_campaign):
    """Plain JSON, LF-terminated, loadable without importing the scientific package."""
    path = os.path.join(CL.attempt_dir(fixture_campaign, "replicate_00", 0), "replay",
                        "bout_00_movement.json")
    raw = open(path, "rb").read()
    assert raw.endswith(b"\n") and b"\r\n" not in raw
    parsed = json.loads(raw.decode("utf-8"))
    assert parsed["content"]["schema_version"] == RP.REPLAY_SCHEMA_VERSION
    # A renderer needs the static scene and the timeline, and nothing else.
    world = parsed["content"]["world"]
    assert world["world_bounds"]["width"] > 0 and world["world_bounds"]["height"] > 0
    assert world["body"]["radius"] > 0
    assert world["eyes"]["n_rays_per_eye"] == 77
    assert len(world["sources"]) == INN.INNATE_SOURCES_PER_EPISODE
    assert all("vertices" in s and "position" in s for s in world["sources"])


def test_the_sensory_file_is_separate_and_holds_only_ray_distances(fixture_campaign):
    attempt = CL.attempt_dir(fixture_campaign, "replicate_00", 0)
    movement = os.path.join(attempt, "replay", "bout_00_movement.json")
    sensory = os.path.join(attempt, "replay", "bout_00_sensory.json")
    assert os.path.exists(movement) and os.path.exists(sensory)
    m = RP.read_replay(movement)
    assert "rays_left" not in json.dumps(m["content"]), \
        "the lightweight movement file must not carry the sensory trace"
    s = RP.read_replay(sensory)
    report = RP.validate_sensory(s, expect_steps=m["content"]["n_steps"])
    assert report["n_rays_per_eye"] == 77
    assert all(math.isfinite(v) for v in s["content"]["rays_left"][0])


# ---------------------------------------------------------------------------
# THE passivity proof.
# ---------------------------------------------------------------------------

def _one_bout(env, renderers, *, recorder=None, episode=0):
    agent = AG.build_agent(INN.INNATE_CONDITION, INN.INNATE_SEED)
    trace = INN.run_innate_episode(
        agent, env, encoder=FakeEncoder(), renderer_for=renderers,
        role=INN.INNATE_ROLE, episode=episode, learning=True, record_kind="test",
        recorder=recorder)
    return trace, agent.state_hashes()


def test_recording_a_replay_changes_nothing_at_all(env, renderers):
    """Deterministic A/B: the same bout, with and without the recorder, must be identical.

    Not "close" — identical, in every behavioural field and in every learner state hash. The
    recorder consumes no RNG draw and returns nothing the loop reads, so any difference at all
    would mean it is not passive.
    """
    without, hashes_without = _one_bout(env, renderers, recorder=None)
    rec = RP.ReplayRecorder(replicate=0, bout=0, campaign_id=CL.CLOSURE_CAMPAIGN_ID)
    with_rec, hashes_with = _one_bout(env, renderers, recorder=rec)

    proof = RP.assert_recording_is_passive(
        without, with_rec, hashes_without=hashes_without, hashes_with=hashes_with)
    assert proof["behaviour_identical"] is True
    assert proof["learner_state_identical"] is True
    assert proof["rng_draws_taken_by_recorder"] == 0
    assert proof["n_steps_compared"] == without.n_transitions

    # And spelled out field by field, so a reader does not have to trust the helper.
    assert without.outcome == with_rec.outcome
    assert without.mode_counts == with_rec.mode_counts
    assert without.n_collisions == with_rec.n_collisions
    assert without.final_energy == with_rec.final_energy
    assert [f.as_record() for f in without.feedings] == \
        [f.as_record() for f in with_rec.feedings]
    assert [s.as_record() for s in without.steps] == \
        [s.as_record() for s in with_rec.steps]
    assert [s.as_record() for s in without.sidecar] == \
        [s.as_record() for s in with_rec.sidecar]
    assert hashes_without == hashes_with
    # The recorder did capture the bout it was watching.
    assert len(rec.steps) == with_rec.n_transitions


def test_the_passivity_helper_detects_a_planted_difference(env, renderers):
    """A guard nobody can fail is not a guard: plant a difference and require a raise."""
    without, hashes = _one_bout(env, renderers, recorder=None)
    tampered = copy.deepcopy(without)
    tampered.n_collisions += 1
    with pytest.raises(RP.ReplayPassivityViolation):
        RP.assert_recording_is_passive(without, tampered,
                                       hashes_without=hashes, hashes_with=hashes)
    with pytest.raises(RP.ReplayPassivityViolation):
        RP.assert_recording_is_passive(
            without, without, hashes_without=hashes,
            hashes_with=dict(hashes, value="0" * 64))


def test_the_recorder_is_told_and_never_asked():
    """Structurally: it exposes no method the loop calls for a value."""
    import inspect

    src = inspect.getsource(INN.run_innate_episode)
    for call in ("recorder.begin_bout(", "recorder.note_step(", "recorder.end_bout("):
        assert call in src
    # Every recorder call in the loop is a bare statement, never used in an expression.
    for line in src.split("\n"):
        stripped = line.strip()
        if "recorder." in stripped and not stripped.startswith("#"):
            assert not stripped.startswith(("if ", "while ", "return ", "assert ")), stripped
            assert "= recorder." not in stripped, stripped
    assert "recorder" not in inspect.signature(INST.decide).parameters


# ---------------------------------------------------------------------------
# export-web.
# ---------------------------------------------------------------------------

def test_export_web_refuses_an_incomplete_campaign(fixture_campaign):
    with pytest.raises(CL.ClosureError):
        CL.export_web(fixture_campaign)


def test_the_campaign_index_is_built_from_replicate_and_bout_units(fixture_campaign,
                                                                   monkeypatch):
    """Aggregate on a one-replicate matrix, so the shape can be checked without 40 bouts."""
    only_zero = (CL.job_matrix()[0],)
    monkeypatch.setattr(CL, "job_matrix", lambda: only_zero)
    out = CL.export_web(fixture_campaign)
    index = RP.read_replay(os.path.join(out["web_dir"], CL.REPLAY_INDEX_FILE), verify=True)
    c = index["content"]
    assert c["kind"] == RP.INDEX_KIND
    assert c["n_replicates"] == 1 and c["n_bouts"] == CL.BOUTS_PER_REPLICATE
    assert c["instinct_policy_source"] == INST.POLICY_SOURCE
    for row in c["bouts"]:
        assert {"replicate", "bout", "movement_path", "movement_sha256"} <= set(row)
        assert os.path.exists(os.path.join(fixture_campaign, row["movement_path"]))
        if row["sensory_path"]:
            assert os.path.exists(os.path.join(fixture_campaign, row["sensory_path"]))
    manifest = RP.read_replay(os.path.join(out["web_dir"], CL.REPLAY_MANIFEST_FILE),
                              verify=True)
    mc = manifest["content"]
    assert set(mc["observer_only_fields"]) == set(RP.OBSERVER_ONLY_FIELDS)
    assert mc["angles"].startswith("radians")
    assert mc["precision"]["position_decimals"] == RP.POSITION_DECIMALS


def test_the_summary_aggregates_in_replicate_units(fixture_campaign, monkeypatch):
    only_zero = (CL.job_matrix()[0],)
    monkeypatch.setattr(CL, "job_matrix", lambda: only_zero)
    record = CL.summarize_campaign(fixture_campaign)
    c = record["content"]
    assert c["unit_of_analysis"].startswith("replicate")
    assert c["n_replicates"] == 1
    assert c["n_bouts"] == CL.BOUTS_PER_REPLICATE
    assert set(c["closure"]["criteria"]) == set(CL.CLOSURE_CRITERIA)
    assert c["closure"]["threshold"] == CL.MIN_REPLICATES_MEETING_CLOSURE
    assert c["closure"]["threshold_fixed_before_execution"] is True
    assert c["verdict"] is None and c["scientific"] is False
    assert "descriptive_only" in c and c["descriptive_only"]["fields"]
    assert c["permitted_conclusion"] == CL.PERMITTED_CONCLUSION
    for banned in ("food recognition", "general foraging competence", "cognition", "AGI"):
        assert banned in " ".join(c["prohibited_claims"]) or banned == "AGI"


def test_the_archive_is_portable_and_hashed(fixture_campaign, tmp_path):
    out = CL.archive_campaign(fixture_campaign,
                              out_path=str(tmp_path / "campaign.zip"))
    assert os.path.exists(out["archive_path"])
    assert out["n_files"] > 0 and out["size_bytes"] > 0
    assert len(out["sha256"]) == 64
    import zipfile
    with zipfile.ZipFile(out["archive_path"]) as zf:
        names = zf.namelist()
    assert any(n.endswith("_movement.json") for n in names)
    assert not any(n.endswith((".pt", ".pth", ".ckpt", ".npy", ".png")) for n in names)
