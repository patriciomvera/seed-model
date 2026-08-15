"""Focused Phase 3-E tests: the causal order, the freezing, and the firewalls.

These tests exist to make the *claims* checkable, not to re-cover Phase 3-D. Each one
corresponds to a sentence the final report is allowed to say:

* the loop predicts, scores, and only then updates;
* no update leaks into the transition it was scored on;
* the encoder and ``f_anchor`` do not move; ``f_online`` does;
* every stream starts from a fresh model and a fresh optimizer;
* the anchor and the online model live through the identical experience;
* the sensory guard decides without ever seeing a predictor residual;
* the sealed confirmatory split stays sealed;
* the action-shuffle probe evaluates without training;
* the whole thing replays bit-identically from fixed seeds.

They run on the deterministic fixture encoder and signed fixture checkpoints, on short
streams. Nothing here claims a scientific result.
"""

from __future__ import annotations

import copy
import hashlib
import os

import numpy as np
import pytest
import torch

from seed_world import phase3d_checkpoints as CK
from seed_world import phase3d_config as p3d
from seed_world import phase3d_factorial as FA
from seed_world import phase3d_layouts as PL
from seed_world import phase3d_seeds as S
from seed_world import phase3e_config as cfg
from seed_world import phase3e_online as ON
from seed_world import phase3e_report as REP
from seed_world import phase3e_run as RUN
from seed_world import phase3e_sensory as SG
from seed_world import phase3e_world as W
from seed_world import stage_b_config as sbcfg
from seed_world import stage_b_model as M
from tests.fake_encoder import FakeEncoder

#: Short streams keep the tests fast. The *semantics* under test — the ordering, the
#: freezing, the seeding — do not depend on the stream length.
N_TRANSITIONS = 24
ONSET = 8
RESET_INTERVAL = 10


# ---------------------------------------------------------------------------
# Fixtures.
# ---------------------------------------------------------------------------

class ParameterisedFakeEncoder(FakeEncoder):
    """A fake encoder whose weights can be hashed, so "frozen" is measurable."""

    def param_sha256(self) -> str:
        return hashlib.sha256(np.ascontiguousarray(self._w).tobytes()).hexdigest()


@pytest.fixture(scope="module")
def bank():
    return PL.build_bank()


@pytest.fixture(scope="module")
def encoder():
    return ParameterisedFakeEncoder()


@pytest.fixture(scope="module")
def anchor(tmp_path_factory):
    path = str(tmp_path_factory.mktemp("p3e") / "fixture.pt")
    info = CK.write_fixture_checkpoint(path, seed=11)
    entry = CK.CheckpointEntry(
        block_index=0, formal_replicate=0, selected_update=975, relative_path=path,
        checkpoint_sha256=info["checkpoint_sha256"], file_sha256=info["file_sha256"],
        availability=CK.AVAILABILITY_FIXTURE)
    return CK.load_checkpoint(entry, root=".")


def _stream(bank, encoder, *, layout_index: int = 0, stream_id: int = 0,
            radius: float = 0.7, speed: float = 0.5) -> W.AccommodationStream:
    selection = W.select_layouts(bank, n_discovery=2, n_validation=0)
    layout = W.open_phase3e_layout(bank, selection.layout_ids[layout_index])
    return W.build_stream(
        layout, stream_id=stream_id, encoder=encoder,
        dynamics_factory=W.build_dynamics_factory(radius=radius, speed=speed,
                                                  onset_step=ONSET),
        n_transitions=N_TRANSITIONS, onset_step=ONSET, reset_interval=RESET_INTERVAL)


# ---------------------------------------------------------------------------
# 1. The causal order.
# ---------------------------------------------------------------------------

def test_predict_score_update_order_is_enforced(anchor):
    module = ON.build_online_copy(anchor)
    loop = ON.OnlineAccommodator(module, ON.build_optimizer(module))
    z = np.zeros(anchor.entry.latent_dim, dtype=np.float32)
    a = np.zeros(2, dtype=np.float32)

    # Scoring before predicting is refused.
    with pytest.raises(ON.CausalOrderViolation):
        loop.score_and_update(z)

    loop.predict(z, a)
    # Predicting twice without scoring/updating in between is refused.
    with pytest.raises(ON.CausalOrderViolation):
        loop.predict(z, a)

    loop.score_and_update(z)
    # Scoring twice is refused.
    with pytest.raises(ON.CausalOrderViolation):
        loop.score_and_update(z)


def test_every_prediction_is_made_before_its_own_update(anchor, bank, encoder):
    result = ON.run_stream_unit(anchor, _stream(bank, encoder))
    proof = result.ordering
    assert proof["n_predictions"] == N_TRANSITIONS
    assert proof["n_updates"] == N_TRANSITIONS
    assert proof["one_update_per_transition"]
    assert proof["updates_at_prediction_head"][:4] == [0, 1, 2, 3]
    assert proof["updates_at_prediction_tail"][-1] == N_TRANSITIONS - 1
    assert proof["parameters_moved_between_every_consecutive_prediction"]


def test_ordering_proof_catches_a_leaked_update(anchor):
    """A deliberately mis-ordered loop must be caught, not merely discouraged."""
    module = ON.build_online_copy(anchor)
    loop = ON.OnlineAccommodator(module, ON.build_optimizer(module))
    z = np.zeros(anchor.entry.latent_dim, dtype=np.float32)
    a = np.zeros(2, dtype=np.float32)
    loop.predict(z, a)
    loop.score_and_update(z)
    # Forge exactly the corruption the proof exists to detect: a prediction recorded as
    # having been made after one more update than it really was.
    loop.updates_at_prediction[0] = 1
    with pytest.raises(ON.CausalOrderViolation):
        loop.ordering_proof()


def test_no_update_leaks_into_the_scored_transition(anchor, bank, encoder):
    """The scored residual must be reproducible from the PRE-update parameters exactly."""
    stream = _stream(bank, encoder)
    z_t, z_t1 = stream.batch.z_t(), stream.batch.z_t1()
    actions = np.asarray(stream.batch.action_t)

    module = ON.build_online_copy(anchor)
    loop = ON.OnlineAccommodator(module, ON.build_optimizer(module))

    for i in range(6):
        before = copy.deepcopy(module.state_dict())
        loop.predict(z_t[i], actions[i])
        scored = loop.score_and_update(z_t1[i])

        replay = M.BinocularResidualActionForwardModel(latent_dim=anchor.entry.latent_dim)
        replay.load_state_dict(before)
        replay.eval()
        with torch.no_grad():
            pred = replay(torch.as_tensor(z_t[i]).reshape(1, -1),
                          torch.as_tensor(actions[i].astype(np.float32)).reshape(1, -1))
        expected = float(FA.per_transition_error(pred.numpy(), z_t1[i].reshape(1, -1))[0])
        assert scored["residual"] == pytest.approx(expected, abs=1e-12)

        # And the post-update parameters are genuinely different, so the score above could
        # not have been produced by them.
        after = module.state_dict()
        assert M.state_dict_sha256(before) != M.state_dict_sha256(after)


# ---------------------------------------------------------------------------
# 2. What may move, and what may not.
# ---------------------------------------------------------------------------

def test_anchor_is_frozen_and_online_changes(anchor, bank, encoder):
    before = M.state_dict_sha256(anchor.module.state_dict())
    result = ON.run_stream_unit(anchor, _stream(bank, encoder))
    integrity = result.integrity

    assert integrity["anchor"]["unchanged"]
    assert integrity["anchor"]["state_sha256_initial"] == before
    assert integrity["anchor"]["state_sha256_final"] == before
    assert integrity["anchor"]["requires_grad_parameters"] == 0
    assert integrity["anchor"]["in_evaluation_mode"]

    assert integrity["online"]["changed"]
    assert integrity["online"]["state_sha256_initial"] == before
    assert integrity["online"]["state_sha256_final"] != before
    assert integrity["online"]["distance_from_initialisation"]["l2_distance"] > 0.0
    assert integrity["online"]["distance_from_anchor"]["changed"]


def test_encoder_weights_do_not_move_during_a_run(anchor, bank, encoder):
    before = encoder.param_sha256()
    stream = _stream(bank, encoder)
    latents_before = stream.batch.z_t().copy()
    ON.run_stream_unit(anchor, stream)
    assert encoder.param_sha256() == before
    # The latents the predictor consumed are also untouched by the run.
    assert np.array_equal(stream.batch.z_t(), latents_before)


def test_the_accommodation_loop_never_receives_the_encoder():
    """Perception is frozen upstream: the loop is handed latents, never an encoder."""
    import inspect
    for fn in (ON.run_stream_unit, ON.OnlineAccommodator.predict,
               ON.OnlineAccommodator.score_and_update, ON.evaluate_probe):
        assert "encoder" not in inspect.signature(fn).parameters


# ---------------------------------------------------------------------------
# 3. Fresh state per stream, and identical experience.
# ---------------------------------------------------------------------------

def test_fresh_model_and_optimizer_state_per_stream(anchor, bank, encoder):
    first = ON.run_stream_unit(anchor, _stream(bank, encoder, stream_id=0))
    second = ON.run_stream_unit(anchor, _stream(bank, encoder, stream_id=1))

    start = M.state_dict_sha256(anchor.module.state_dict())
    for result in (first, second):
        assert result.integrity["online"]["state_sha256_initial"] == start
        assert result.integrity["online"]["initialised_from_the_same_checkpoint"]
        assert result.integrity["optimizer"]["state_reset_for_this_stream"]
    # The second stream did not inherit the first stream's learned weights.
    assert (second.integrity["online"]["state_sha256_initial"]
            != first.integrity["online"]["state_sha256_final"])


def test_optimizer_state_is_not_shared_between_streams(anchor):
    module_a = ON.build_online_copy(anchor)
    opt_a = ON.build_optimizer(module_a)
    module_b = ON.build_online_copy(anchor)
    opt_b = ON.build_optimizer(module_b)
    assert opt_a is not opt_b
    assert len(opt_b.state) == 0
    z = np.zeros(anchor.entry.latent_dim, dtype=np.float32)
    loop = ON.OnlineAccommodator(module_a, opt_a)
    loop.predict(z, np.zeros(2, dtype=np.float32))
    loop.score_and_update(z)
    assert len(opt_a.state) > 0
    assert len(opt_b.state) == 0


def test_anchor_and_online_receive_identical_experience(anchor, bank, encoder):
    """Same observations, same actions, same targets — verified against the raw batch."""
    stream = _stream(bank, encoder)
    result = ON.run_stream_unit(anchor, stream)

    z_t, z_t1 = stream.batch.z_t(), stream.batch.z_t1()
    actions = np.asarray(stream.batch.action_t)

    # The anchor's recorded residuals reproduce an independent frozen evaluation of the very
    # same transitions, in the same order. The tolerance is float32 kernel noise: the run
    # evaluates one row at a time and this replay evaluates the whole batch, which selects a
    # different GEMM path. The claim under test is "same inputs", not "same kernel".
    independent = FA.per_transition_error(anchor.predict(z_t, actions), z_t1)
    assert np.allclose(result.residual_anchor, independent, rtol=1e-5, atol=1e-7)

    # Before any update, the online copy IS the anchor, so transition 0 must score the same.
    assert result.residual_online[0] == pytest.approx(float(independent[0]), abs=1e-6)
    assert result.integrity["identical_experience"]["same_z_t"]


# ---------------------------------------------------------------------------
# 4. The probes evaluate; they never train.
# ---------------------------------------------------------------------------

def test_action_shuffle_probe_does_not_update_the_model(anchor, bank, encoder):
    stream = _stream(bank, encoder)
    state = copy.deepcopy(anchor.module.state_dict())
    before = M.state_dict_sha256(state)
    probe = ON.evaluate_probe(
        state, anchor.entry.latent_dim, z_t=stream.batch.z_t(),
        action=np.asarray(stream.batch.action_t), z_t1=stream.batch.z_t1(),
        split=stream.split, layout_id=stream.layout_id, block="p3e-probe|test|all")
    assert probe["learning_disabled"]
    assert probe["state_hash_unchanged"]
    assert probe["state_sha256"] == before
    assert M.state_dict_sha256(state) == before
    assert probe["n_transitions"] == N_TRANSITIONS
    assert np.isfinite(probe["E_correct"]) and np.isfinite(probe["E_shuffled"])


def test_probes_run_at_onset_and_at_the_end_without_moving_the_online_model(anchor, bank,
                                                                           encoder):
    result = ON.run_stream_unit(anchor, _stream(bank, encoder))
    for label in ("pre_accommodation", "post_accommodation"):
        for window in ("static_world", "moving_world"):
            assert result.probes[label][window]["state_hash_unchanged"]
    # The two snapshots are genuinely different models.
    assert (result.probes["pre_accommodation"]["moving_world"]["state_sha256"]
            != result.probes["post_accommodation"]["moving_world"]["state_sha256"])


# ---------------------------------------------------------------------------
# 5. The sensory guard.
# ---------------------------------------------------------------------------

def test_sensory_guard_names_no_predictor_symbol():
    report = SG.assert_predictor_free()
    assert report["referenced"] is False
    assert "stage_b_model" in report["forbidden_symbols"]


def test_sensory_guard_takes_no_predictor_argument():
    import inspect
    for fn in (SG.run_guard, SG.measure_rung, SG.evaluate_criteria, SG.derive_rung):
        params = set(inspect.signature(fn).parameters)
        assert not params & {"predictor", "predictors", "model", "residual", "anchor"}


def test_ladder_moves_radius_and_speed_together_and_clamps_at_the_recorded_bound():
    rungs = [SG.derive_rung(k, 7.5) for k in range(cfg.LADDER_MAX_RUNGS)]
    radii = [r.radius for r in rungs]
    speeds = [r.speed for r in rungs]
    assert radii == sorted(radii) and radii[0] < radii[-1], "radius must increase"
    assert speeds == sorted(speeds), "speed must not decrease"
    assert max(speeds) <= cfg.SPEED_MAX_HARD
    assert any(r.speed_clamped for r in rungs), "the recorded speed bound must bind"
    # Ray-aligned: the occupancy target is an exact multiple of the ladder step.
    for k, r in enumerate(rungs):
        assert r.occupancy_target_rays == cfg.LADDER_OCCUPANCY_BASE + 2.0 * k


def test_guard_criteria_are_the_fixed_targets():
    measurement = {"median_occupancy_rays": 9.0, "median_displacement_ray_bins": 2.5,
                   "rendered_change_rate": 1.0, "latent_change_rate": 1.0}
    assert SG.evaluate_criteria(measurement)["all_met"]
    measurement["median_occupancy_rays"] = 4.0        # the Phase 3-D value
    verdict = SG.evaluate_criteria(measurement)
    assert not verdict["all_met"]
    assert verdict["unmet"] == ["median_occupancy_rays"]


def test_encoded_aperture_is_derived_from_the_frozen_preprocessing():
    """The encoder sees the middle 25% of each strip, i.e. 30 of each eye's 120 degrees."""
    from seed_world import pipeline as PP
    aperture = SG.encoded_aperture()
    spec = PP.DINOV2_PREPROCESSING
    expected = spec["crop_size"][1] / (224.0 * spec["resize_shortest_edge"] / 64.0)
    assert aperture["retained_width_fraction"] == pytest.approx(expected)
    assert aperture["encoded_fov_deg_per_eye"] == pytest.approx(30.0)
    assert aperture["encoded_window_deg"]["left"] == [15.0, 45.0]
    assert aperture["encoded_window_deg"]["right"] == [-45.0, -15.0]
    # The two encoded windows are disjoint: no world direction is encoded by both eyes.
    assert aperture["encoded_windows_overlap"] is False
    assert aperture["binocular_overlap_survives_encoding"] is False
    assert aperture["encoded_fraction_of_panorama"] == pytest.approx(1.0 / 3.0, rel=1e-6)

    mask = SG.retained_ray_mask()
    assert int(mask.sum()) == 19
    assert not mask[0] and not mask[-1], "the periphery of each eye is never encoded"
    assert mask[38], "the centre of each eye's ray array is encoded"


@pytest.mark.slow
def test_encoded_aperture_predicts_the_real_encoder(tmp_path):
    """Validate the derived aperture against the frozen encoder itself, not against algebra."""
    import math
    from seed_world.binocular import sample_binocular
    from seed_world.encoder import DINOv2Encoder
    from seed_world.geometry import World
    from seed_world.morphology import PRIMARY_MORPHOLOGY
    from seed_world.online_arms import renderer_for
    from seed_world.pose import BodyPose
    from seed_world import phase3d_dynamics as DYN

    enc = DINOv2Encoder()
    empty = World(width=20.0, height=20.0, objects=())
    renderer = renderer_for(empty)
    pose = BodyPose(x=10.0, y=10.0, heading=0.0)
    dyn = DYN.ConstantVelocityReflecting(shape="opaque_circle", radius=0.5,
                                         speed_min=0.0, speed_max=0.0)
    bare = sample_binocular(empty, pose, PRIMARY_MORPHOLOGY)
    baseline = {eye: enc.encode(renderer.render(getattr(bare, eye).distances))
                for eye in ("left", "right")}

    def latent_changed(bearing_deg: float) -> bool:
        b = math.radians(bearing_deg)
        state = DYN.ObjectState(object_id="o", x=pose.x + 6.0 * math.cos(b),
                                y=pose.y + 6.0 * math.sin(b), vx=0.0, vy=0.0)
        world = World(width=20.0, height=20.0, objects=(dyn.polygon(state),))
        percept = sample_binocular(world, pose, PRIMARY_MORPHOLOGY)
        return any(not np.array_equal(
            enc.encode(renderer.render(getattr(percept, eye).distances)), baseline[eye])
            for eye in ("left", "right"))

    # +30 and -30 degrees are the two encoded window centres; 0 and +75 are outside both.
    assert latent_changed(30.0), "an object on the left eye's visual axis must be encoded"
    assert latent_changed(-30.0), "an object on the right eye's visual axis must be encoded"
    assert not latent_changed(0.0), (
        "straight ahead falls between the two centre crops: the rays see it and the encoder "
        "does not")
    assert not latent_changed(75.0), "the monocular periphery is cropped away"


def test_guard_measures_only_geometry_strips_and_latents(bank, encoder):
    rung = SG.derive_rung(0, 6.0)
    measurement = SG.measure_rung(
        rung, bank, W.select_layouts(bank, n_discovery=1, n_validation=0).layout_ids,
        n_transitions=N_TRANSITIONS, reset_interval=RESET_INTERVAL, onset_step=ONSET,
        encoder=encoder, latent_sample=8)
    assert measurement["uses_predictor_output"] is False
    assert measurement["n_co_visible"] >= 0
    assert measurement["latent_measurement"]["measured"]
    assert set(measurement["binocular"]) >= {"n_jointly_visible", "median_abs_disparity_ray_bins"}


# ---------------------------------------------------------------------------
# 6. The confirmatory firewall.
# ---------------------------------------------------------------------------

def test_confirmatory_identifiers_remain_blocked(bank):
    assert p3d.SPLIT_CONFIRMATORY not in cfg.OPENABLE_SPLITS
    sealed = PL.split_layout_ids(bank, p3d.SPLIT_CONFIRMATORY)
    assert sealed, "the bank must actually hold a sealed reserve"

    with pytest.raises(PL.SealedLayoutError):
        W.open_phase3e_layout(bank, sealed[0])
    with pytest.raises(PL.SealedLayoutError):
        PL.assert_split_requested_is_openable(p3d.SPLIT_CONFIRMATORY,
                                              allowed=cfg.OPENABLE_SPLITS)
    with pytest.raises(S.SeedDomainError):
        S.resolve_mapping(split=p3d.SPLIT_CONFIRMATORY, layout_ids=sealed[:1],
                          streams_per_layout=1)

    selection = W.select_layouts(bank)
    assert not set(selection.layout_ids) & set(sealed)
    assert set(selection.splits) <= set(cfg.OPENABLE_SPLITS)
    assert selection.record()["confirmatory_opened"] is False


def test_calibration_layouts_are_not_opened_either(bank):
    calibration = set(PL.split_layout_ids(bank, p3d.SPLIT_CALIBRATION))
    selection = W.select_layouts(bank)
    assert not set(selection.layout_ids) & calibration
    with pytest.raises(PL.SplitError):
        W.open_phase3e_layout(bank, sorted(calibration)[0])


# ---------------------------------------------------------------------------
# 7. The world: motion onset is the only intervention.
# ---------------------------------------------------------------------------

def test_motion_onset_is_the_only_intervention(bank, encoder):
    stream = _stream(bank, encoder)
    report = W.onset_report(stream.annotations, onset_step=ONSET)
    assert report["n_static_transitions"] == ONSET
    assert report["n_moving_transitions"] == N_TRANSITIONS - ONSET
    assert report["object_displacement_before_onset_max"] == 0.0
    assert report["object_displacement_after_onset_min"] > 0.0


def test_onset_dynamics_are_pure_and_action_independent():
    import inspect
    from seed_world import phase3d_dynamics as DYN
    source = DYN.ConstantVelocityReflecting(shape="opaque_circle", radius=0.7,
                                            speed_min=0.5, speed_max=0.5)
    dyn = W.MotionOnsetDynamics(source, onset_step=3)
    assert list(inspect.signature(dyn.advance).parameters) == ["state"]

    world = PL.generate_world(0)
    dyn.bind_arena(world)
    state = DYN.ObjectState(object_id="o", x=5.0, y=5.0, vx=0.5, vy=0.0, step=0)
    for _ in range(3):
        nxt = dyn.advance(state)
        assert (nxt.x, nxt.y) == (state.x, state.y), "no motion before the onset"
        state = nxt
    moved = dyn.advance(state)
    assert (moved.x, moved.y) != (state.x, state.y), "motion after the onset"
    # Advancing twice from the same state gives the same answer: no hidden randomness.
    assert dyn.advance(state) == moved


def test_motion_onset_never_coincides_with_a_reset():
    assert cfg.MOTION_ONSET_STEP % cfg.RESET_INTERVAL != 0


# ---------------------------------------------------------------------------
# 8. Determinism.
# ---------------------------------------------------------------------------

def test_deterministic_replay_from_fixed_seeds(anchor, bank, encoder):
    first = _stream(bank, encoder)
    second = _stream(bank, encoder)
    assert [t.pair_id for t in first.rollout.transitions] == \
           [t.pair_id for t in second.rollout.transitions]
    assert np.array_equal(first.batch.z_t(), second.batch.z_t())
    assert np.array_equal(first.batch.action_t, second.batch.action_t)

    a = ON.run_stream_unit(anchor, first)
    b = ON.run_stream_unit(anchor, second)
    assert np.array_equal(a.residual_online, b.residual_online)
    assert np.array_equal(a.residual_anchor, b.residual_anchor)
    assert (a.integrity["online"]["state_sha256_final"]
            == b.integrity["online"]["state_sha256_final"])


# ---------------------------------------------------------------------------
# 9. The registered convention and the reported metrics.
# ---------------------------------------------------------------------------

def test_online_learning_rate_is_one_tenth_of_the_authoritative_offline_base():
    assert cfg.OFFLINE_BASE_LEARNING_RATE == sbcfg.LEARNING_RATE
    assert cfg.ONLINE_LEARNING_RATE == pytest.approx(0.1 * sbcfg.LEARNING_RATE)
    assert cfg.LR_SCHEDULER is None


def test_the_online_optimizer_matches_the_formal_training_convention(anchor):
    module = ON.build_online_copy(anchor)
    opt = ON.build_optimizer(module)
    assert isinstance(opt, torch.optim.AdamW)
    assert cfg.OPTIMIZER == sbcfg.OPTIMIZER
    group = opt.param_groups[0]
    assert group["lr"] == pytest.approx(cfg.ONLINE_LEARNING_RATE)
    assert group["weight_decay"] == pytest.approx(sbcfg.WEIGHT_DECAY)
    assert cfg.GRAD_CLIP_NORM == sbcfg.GRAD_CLIP_NORM
    assert cfg.ONLINE_BATCH_SIZE == 1


def test_recovery_fraction_is_undefined_without_a_motion_induced_excess():
    recovery, fraction = REP._recovery(early=0.20, late=0.12, static=0.10)
    assert recovery == pytest.approx(0.08)
    assert fraction == pytest.approx(0.08 / 0.10)
    _, undefined = REP._recovery(early=0.05, late=0.02, static=0.10)
    assert np.isnan(undefined), "a ratio against a non-positive excess is not a measurement"


def test_unit_metrics_read_the_declared_windows(anchor, bank, encoder):
    result = ON.run_stream_unit(anchor, _stream(bank, encoder))
    # Short test streams do not span the production windows; the metric code must still be
    # window-driven rather than hard-coded, which a synthetic series proves directly.
    n = cfg.TRANSITIONS_PER_STREAM
    series = np.concatenate([np.full(cfg.STATIC_TRANSITIONS, 0.10),
                             np.full(cfg.MOVING_TRANSITIONS, 0.30)])
    result.residual_online = series
    result.residual_anchor = series
    result.post_reset = np.zeros(n, dtype=bool)
    metrics = REP.unit_metrics(result)
    assert metrics["online"]["static_baseline"] == pytest.approx(0.10)
    assert metrics["online"]["shock"] == pytest.approx(0.30)
    assert metrics["online"]["shock_increase_over_static"] == pytest.approx(0.20)
    assert metrics["online"]["early_moving"] == pytest.approx(0.30)
    assert metrics["online"]["late_moving"] == pytest.approx(0.30)
    assert metrics["online"]["early_to_late_recovery"] == pytest.approx(0.0)


def test_run_shapes_differ_only_in_unit_counts():
    smoke = RUN.shape_for(cfg.MODE_SMOKE).record()
    formal = RUN.shape_for(cfg.MODE_FORMAL).record()
    assert smoke["n_units"] == 1
    assert formal["n_units"] == cfg.N_CHECKPOINTS * cfg.N_LAYOUTS * cfg.STREAMS_PER_LAYOUT
    assert smoke["transitions_per_stream"] == formal["transitions_per_stream"]
    assert smoke["identical_configuration_to_the_other_mode"]
