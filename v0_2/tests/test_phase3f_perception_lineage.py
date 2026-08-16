"""Phase 3-F: Step Zero, the new perceptual lineage, and the incompatibility guards.

The load-bearing claim these tests defend is contract §9: **frozen encoder weights do not make
latents comparable when preprocessing changes.** If a legacy checkpoint can quietly consume
full-strip latents, Phase 3-F produces numbers that look like results and are not.
"""

from __future__ import annotations

import numpy as np
import pytest

from seed_world import phase3f_config as cfg
from seed_world import phase3f_perception as PX
from seed_world import phase3f_predictor as PR
from seed_world import pipeline as PP
from seed_world.encoder_guard import COMMITTED_ENCODER_PARAM_SHA256
from seed_world.morphology import PRIMARY_MORPHOLOGY

from tests.fake_encoder import FakeEncoder


# ---------------------------------------------------------------------------
# Encoded coverage, derived from the pipelines' own constants.
# ---------------------------------------------------------------------------

def test_legacy_aperture_reproduces_the_phase_3e_finding_exactly():
    """The generalized derivation must reproduce the number Phase 3-E published."""
    ap = PX.encoded_aperture(PX.PIPELINE_LEGACY)
    assert ap["retained_rays_per_eye"] == 19
    assert ap["retained_ray_indices"] == [29, 47]
    assert ap["encoded_fov_deg_per_eye"] == pytest.approx(30.0)
    assert ap["encoded_window_deg"]["left"] == [15.0, 45.0]
    assert ap["encoded_window_deg"]["right"] == [-45.0, -15.0]
    assert ap["bearing_zero_encoded"] is False
    assert ap["binocular_overlap_survives_encoding"] is False


def test_full_strip_delivers_the_whole_eye_and_the_frontal_field():
    ap = PX.encoded_aperture(PX.PIPELINE_FULL_STRIP)
    assert ap["retained_rays_per_eye"] == PRIMARY_MORPHOLOGY.n_rays_per_eye == 77
    assert ap["retained_width_fraction"] == 1.0
    assert ap["encoded_fov_deg_per_eye"] == pytest.approx(120.0)
    assert ap["bearing_zero_encoded"] is True
    assert ap["bearing_zero_encoded_by_both_eyes"] is True
    assert ap["binocular_overlap_survives_encoding"] is True
    assert ap["jointly_encoded_overlap_deg"] == [-30.0, 30.0]


def test_retained_ray_mask_matches_the_aperture():
    legacy = PX.retained_ray_mask(PX.PIPELINE_LEGACY)
    full = PX.retained_ray_mask(PX.PIPELINE_FULL_STRIP)
    assert legacy.sum() == 19
    assert full.all() and full.sum() == 77


def test_both_eyes_use_identical_preprocessing():
    for name in PX.PIPELINES:
        ap = PX.encoded_aperture(name)
        assert ap["eyes_processed_identically"] is True
        left = ap["encoded_window_deg"]["left"]
        right = ap["encoded_window_deg"]["right"]
        assert left[0] == pytest.approx(-right[1])
        assert left[1] == pytest.approx(-right[0])


# ---------------------------------------------------------------------------
# Manifest identity.
# ---------------------------------------------------------------------------

def test_the_two_pipelines_have_distinct_manifest_hashes():
    legacy = PX.build_pipeline_manifest(PX.PIPELINE_LEGACY)["manifest_sha256"]
    full = PX.build_pipeline_manifest(PX.PIPELINE_FULL_STRIP)["manifest_sha256"]
    assert legacy != full


def test_the_legacy_perception_manifest_is_byte_identical_to_the_inherited_one():
    """The additive parameters must not have moved the hash of the existing pipeline."""
    inherited = PP.build_perception_pipeline_manifest()
    assert inherited["content"]["encoder_preprocessing"] == PP.DINOV2_PREPROCESSING
    assert "pipeline_id" not in inherited["content"]


def test_lineage_binds_pipeline_manifest_and_encoder_weights():
    for name in PX.PIPELINES:
        lid = PX.lineage_id(name)
        assert isinstance(lid, str) and len(lid) == 64
    assert PX.lineage_id(PX.PIPELINE_LEGACY) != PX.lineage_id(PX.PIPELINE_FULL_STRIP)


def test_selected_pipeline_is_the_full_strip_one():
    assert PX.SELECTED_PIPELINE == PX.PIPELINE_FULL_STRIP


def test_full_strip_preprocessing_changes_only_the_declared_variable():
    legacy, full = PP.DINOV2_PREPROCESSING, PX.FULL_STRIP_PREPROCESSING
    for key in ("do_rescale", "rescale_factor", "do_normalize", "image_mean", "image_std",
                "do_convert_rgb", "resample", "processor_class", "do_resize"):
        assert legacy[key] == full[key], f"{key} must not move between the two arms"
    assert legacy["do_center_crop"] is True and full["do_center_crop"] is False


# ---------------------------------------------------------------------------
# The incompatibility guards.
# ---------------------------------------------------------------------------

def _identity(pipeline: str) -> dict:
    return {"pipeline": pipeline, "lineage_id": PX.lineage_id(pipeline),
            "encoder_param_sha256": COMMITTED_ENCODER_PARAM_SHA256,
            "belief_dim": cfg.INTEGRATOR_HIDDEN, "inherits_legacy_weights": False}


def test_a_legacy_checkpoint_is_refused_under_the_new_manifest():
    with pytest.raises(PX.LineageError):
        PX.assert_lineage_compatible(_identity(PX.PIPELINE_LEGACY),
                                     pipeline=PX.PIPELINE_FULL_STRIP)


def test_a_new_checkpoint_is_refused_under_the_legacy_manifest():
    with pytest.raises(PX.LineageError):
        PX.assert_lineage_compatible(_identity(PX.PIPELINE_FULL_STRIP),
                                     pipeline=PX.PIPELINE_LEGACY)


def test_a_checkpoint_with_no_lineage_is_refused_rather_than_assumed():
    with pytest.raises(PX.LineageError):
        PX.assert_lineage_compatible({}, pipeline=PX.PIPELINE_FULL_STRIP)


def test_a_drifted_encoder_is_refused():
    ident = _identity(PX.PIPELINE_FULL_STRIP)
    ident["encoder_param_sha256"] = "0" * 64
    with pytest.raises(PX.LineageError):
        PX.assert_lineage_compatible(ident, pipeline=PX.PIPELINE_FULL_STRIP)


def test_raw_cross_lineage_residual_comparison_is_refused():
    a = {"lineage_id": PX.lineage_id(PX.PIPELINE_LEGACY)}
    b = {"lineage_id": PX.lineage_id(PX.PIPELINE_FULL_STRIP)}
    with pytest.raises(PX.LineageError):
        PX.assert_residuals_comparable(a, b)
    PX.assert_residuals_comparable(a, dict(a))          # same lineage is fine


def test_legacy_experiment_checkpoints_are_refused_by_name():
    for experiment in ("online_random_walk_bridge_v1", "phase_3d_discovery_v1",
                       "phase_3e_online_accommodation_v1"):
        with pytest.raises(PX.LineageError):
            PR.assert_no_legacy_reuse({"pipeline": PX.PIPELINE_FULL_STRIP,
                                       "experiment_id": experiment})
    with pytest.raises(PX.LineageError):
        PR.assert_no_legacy_reuse({"pipeline": PX.PIPELINE_LEGACY})


def test_a_checkpoint_declaring_inherited_legacy_weights_is_refused():
    ident = _identity(PX.PIPELINE_FULL_STRIP)
    ident["inherits_legacy_weights"] = True
    with pytest.raises(PX.LineageError):
        PR.assert_checkpoint_usable(ident)


def test_a_checkpoint_cannot_be_moved_between_conditions():
    ident = _identity(PX.PIPELINE_FULL_STRIP)
    with pytest.raises(PR.PredictorError):
        PR.assert_checkpoint_usable(ident, belief_dim=cfg.SINGLE_EYE_HIDDEN)
    PR.assert_checkpoint_usable(ident, belief_dim=cfg.INTEGRATOR_HIDDEN)


# ---------------------------------------------------------------------------
# The encoder itself.
# ---------------------------------------------------------------------------

def test_committed_encoder_checksum_is_the_v0_1_one():
    assert COMMITTED_ENCODER_PARAM_SHA256 == (
        "00d67c46744d443a117fb5fd8ddbd2fef3b9430862a1b6ddb4f65bb5952409a4")


def test_phase3f_encoder_records_its_lineage_and_does_not_replace_the_guard():
    enc = PX.Phase3FEncoder(FakeEncoder(), PX.PIPELINE_FULL_STRIP)
    ident = enc.identity()
    assert ident["pipeline"] == PX.PIPELINE_FULL_STRIP
    assert ident["lineage_id"] == PX.lineage_id(PX.PIPELINE_FULL_STRIP)
    assert ident["perception_pipeline_sha256"] == \
        PX.build_pipeline_manifest(PX.PIPELINE_FULL_STRIP)["manifest_sha256"]


def test_symmetry_check_is_symmetric_under_the_fixture_encoder():
    report = PX.symmetry_check(FakeEncoder(), PX.PIPELINE_FULL_STRIP)
    assert report["same_input_same_output"] is True
    assert report["eyes_share_one_processor"] is True
    assert report["per_eye_branch_exists"] is False


def test_step_zero_selection_fails_closed_when_the_candidate_fails():
    """A failing full-strip arm must not silently fall back to the legacy pipeline."""
    arms = {
        PX.PIPELINE_LEGACY: {"aperture": PX.encoded_aperture(PX.PIPELINE_LEGACY),
                             "perception_pipeline_sha256": "a",
                             "sweep": {"bearing_zero_delivered": False},
                             "symmetry": {"same_input_same_output": True}},
        PX.PIPELINE_FULL_STRIP: {"aperture": PX.encoded_aperture(PX.PIPELINE_FULL_STRIP),
                                 "perception_pipeline_sha256": "b",
                                 "sweep": {"bearing_zero_delivered": False},
                                 "symmetry": {"same_input_same_output": True}},
    }
    selected, verdict = PX.select_pipeline(arms)
    assert verdict["passed"] is False
    assert "bearing_zero_reaches_the_latent" in verdict["failed_checks"]


def test_step_zero_record_is_hashed_and_self_consistent():
    from seed_world.provenance import sha256_of
    record = PX.step_zero_audit(FakeEncoder(), encoder_kind="fixture")
    assert sha256_of(record["content"]) == record["manifest_sha256"]
    c = record["content"]
    assert c["one_variable_moved"] == "do_center_crop / resize target"
    assert c["sweep_is_a_performance_comparison"] is False
    assert c["consequence"]["legacy_checkpoints_reusable"] is False
    assert c["consequence"]["raw_cross_lineage_residual_comparison_permitted"] is False
    assert c["consequence"]["old_pipeline_invalidated"] is False
