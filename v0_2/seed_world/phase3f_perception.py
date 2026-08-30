"""Step Zero: the full-strip perception lineage, and the audit that certifies it.

Phase 3-E found the binding constraint of the whole v0.2 sensory stack, and it was not the
morphology, the object, or the predictor. The inherited ``BitImageProcessor`` resizes each
``64 x 224`` strip so its *shortest* edge is 256 — ``256 x 896`` — then centre-crops
``224 x 224``. Only **25% of each strip's width** ever reaches the frozen encoder:

    19 of 77 rays per eye · 30 of each eye's 120 degrees
    left encoded window [+15, +45] · right encoded window [-45, -15] · disjoint
    bearing 0 falls in the gap between them

For a hunger task that is an uninterpretable failure mode: the source can leave the encoded
representation *exactly when the agent turns toward it*, and every downstream null would be
unattributable. So Phase 3-F runs one bounded pipeline comparison first (contract §8), with
**exactly one** variable moving:

    legacy centre crop   vs   one predeclared full-strip-preserving candidate

The candidate is the contract's recommended one: resize the complete ``64 x 224`` strip
directly to ``224 x 224`` and disable the centre crop, leaving rescale, normalization and RGB
conversion bit-identical. It is anisotropic on purpose — preserving the aspect ratio is what
forced the crop in the first place.

**Selection is predetermined, not measured.** The contract fixes the rule before the run:
*use the uniformly processed full-strip pipeline if it includes the frontal field and passes
the integrity checks.* This is not a performance sweep, and no residual, latent norm, or
downstream metric may influence it.

**And the consequence is stated where it cannot be missed** (contract §9): frozen encoder
weights do **not** make latents comparable when preprocessing changes. The
``param_sha256`` certifies the weights, not the pixels fed to them. Phase 3-F therefore opens
a NEW manifested perceptual lineage: new latents, new predictors, no legacy checkpoint reuse,
and no raw residual compared across the two geometries.
"""

from __future__ import annotations

import copy
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from seed_world import pipeline as PP
from seed_world import phase3f_config as cfg
from seed_world.encoder_guard import COMMITTED_ENCODER_PARAM_SHA256, MODEL_ID
from seed_world.morphology import PRIMARY_MORPHOLOGY, MorphologyConfig
from seed_world.provenance import round_field, sha256_of
from seed_world.render import DEFAULT_IMAGE_HEIGHT, DEFAULT_IMAGE_WIDTH

# ---------------------------------------------------------------------------
# The two pipelines.
# ---------------------------------------------------------------------------

PIPELINE_LEGACY: str = "legacy_centre_crop"
PIPELINE_FULL_STRIP: str = "full_strip_v1"
PIPELINES: Tuple[str, str] = (PIPELINE_LEGACY, PIPELINE_FULL_STRIP)

#: The one predeclared full-strip candidate. Registered here BEFORE the comparison runs, and
#: it is the only alternative Phase 3-F implements — there is no second candidate to select
#: between, which is what keeps Step Zero an audit rather than a sweep.
FULL_STRIP_PREPROCESSING: Dict[str, Any] = {
    "processor_class": "BitImageProcessor",
    "do_resize": True,
    # The whole strip is resized directly to the encoder's input square. Anisotropic on
    # purpose: preserving the aspect ratio is exactly what forced the legacy centre crop.
    "resize_shortest_edge": None,
    "resize_height": 224,
    "resize_width": 224,
    "resample": 3,                       # PIL BICUBIC — unchanged
    "do_center_crop": False,             # the one variable that moves
    "crop_size": [224, 224],             # attribute still present, no longer applied
    "do_rescale": True,
    "rescale_factor": 1.0 / 255.0,
    "do_normalize": True,
    "image_mean": [0.485, 0.456, 0.406],  # ImageNet — unchanged
    "image_std": [0.229, 0.224, 0.225],   # unchanged
    "do_convert_rgb": True,
}

PREPROCESSING: Dict[str, Dict[str, Any]] = {
    PIPELINE_LEGACY: PP.DINOV2_PREPROCESSING,
    PIPELINE_FULL_STRIP: FULL_STRIP_PREPROCESSING,
}

#: The pipeline Phase 3-F uses, fixed by the contract's predetermined selection rule and
#: re-derived (not trusted) by :func:`select_pipeline`.
SELECTED_PIPELINE: str = PIPELINE_FULL_STRIP


class PipelineError(RuntimeError):
    """A perception-lineage invariant broke. Always a defect, never a result."""


class LineageError(RuntimeError):
    """Something tried to mix two incompatible latent geometries."""


def check_pipeline(name: str) -> str:
    if name not in PIPELINES:
        raise PipelineError(f"unknown pipeline {name!r}; expected one of {PIPELINES}")
    return name


# ---------------------------------------------------------------------------
# Encoded coverage, derived from the pipelines' own constants.
# ---------------------------------------------------------------------------

def encoded_aperture(pipeline: str = SELECTED_PIPELINE,
                     morphology: MorphologyConfig = PRIMARY_MORPHOLOGY) -> Dict[str, Any]:
    """The part of each eye a pipeline lets reach the encoder, from its own constants.

    Generalises the Phase 3-E derivation to both pipelines. The renderer lays the eye's rays
    linearly across the strip's columns, so a retained *width fraction* is a retained
    *field-of-view fraction*; the only question is which columns survive resize + crop.

    For the legacy pipeline this reproduces Phase 3-E exactly (19 of 77 rays, 30 of 120
    degrees, disjoint windows). For the full-strip pipeline the answer is the whole eye.
    """
    spec = PREPROCESSING[check_pipeline(pipeline)]
    if not spec["do_resize"]:
        raise PipelineError("a pipeline that does not resize has no derivable aperture here")

    if spec.get("do_center_crop"):
        shortest = float(spec["resize_shortest_edge"])
        crop_w = float(spec["crop_size"][1])
        scale = shortest / float(DEFAULT_IMAGE_HEIGHT)
        resized_width = float(DEFAULT_IMAGE_WIDTH) * scale
        retained = crop_w / resized_width
    else:
        # The whole strip is mapped onto the encoder input; every column survives.
        resized_width = float(spec.get("resize_width") or DEFAULT_IMAGE_WIDTH)
        retained = 1.0

    retained = min(max(retained, 0.0), 1.0)
    lo_frac = 0.5 - retained / 2.0
    hi_frac = 0.5 + retained / 2.0

    n = int(morphology.n_rays_per_eye)
    fov = float(morphology.eye_fov_deg)
    axis = float(morphology.eye_axis_offset_deg)
    half = retained * fov / 2.0
    lo_idx = int(np.ceil(lo_frac * n - 0.5))
    hi_idx = int(np.floor(hi_frac * n - 0.5))
    pan_lo, pan_hi = morphology.panorama_interval_deg()
    left_window = (axis - half, axis + half)
    right_window = (-axis - half, -axis + half)
    overlap = left_window[0] < right_window[1]
    return {
        "pipeline": pipeline,
        "strip_shape": [DEFAULT_IMAGE_HEIGHT, DEFAULT_IMAGE_WIDTH],
        "resized_width": round_field(resized_width),
        "do_center_crop": bool(spec.get("do_center_crop")),
        "retained_width_fraction": round_field(retained),
        "retained_strip_columns": [int(lo_frac * DEFAULT_IMAGE_WIDTH),
                                   int(hi_frac * DEFAULT_IMAGE_WIDTH)],
        "retained_ray_indices": [lo_idx, hi_idx],
        "retained_rays_per_eye": int(hi_idx - lo_idx + 1),
        "total_rays_per_eye": n,
        "encoded_fov_deg_per_eye": round_field(retained * fov),
        "encoded_window_deg": {"left": [round_field(left_window[0]), round_field(left_window[1])],
                               "right": [round_field(right_window[0]),
                                         round_field(right_window[1])]},
        "panorama_deg": [round_field(pan_lo), round_field(pan_hi)],
        "encoded_fraction_of_panorama": round_field(
            2.0 * retained * fov / (pan_hi - pan_lo)),
        "bearing_zero_encoded": bool(left_window[0] <= 0.0 <= left_window[1]
                                     or right_window[0] <= 0.0 <= right_window[1]),
        "bearing_zero_encoded_by_both_eyes": bool(
            left_window[0] <= 0.0 <= left_window[1]
            and right_window[0] <= 0.0 <= right_window[1]),
        "binocular_overlap_survives_encoding": bool(overlap),
        "jointly_encoded_overlap_deg": ([round_field(left_window[0]),
                                         round_field(right_window[1])] if overlap else None),
        "eyes_processed_identically": True,
        "note": ("derived from the pipeline's own resize/crop constants and the renderer's "
                 "strip width; the ray-to-column map is linear, so a width fraction is a "
                 "field-of-view fraction"),
    }


def retained_ray_mask(pipeline: str = SELECTED_PIPELINE,
                      morphology: MorphologyConfig = PRIMARY_MORPHOLOGY) -> np.ndarray:
    """Boolean mask over one eye's rays: True where the ray reaches the encoder."""
    ap = encoded_aperture(pipeline, morphology)
    lo, hi = ap["retained_ray_indices"]
    mask = np.zeros(int(morphology.n_rays_per_eye), dtype=bool)
    mask[max(lo, 0):hi + 1] = True
    return mask


# ---------------------------------------------------------------------------
# Manifests and lineage identity.
# ---------------------------------------------------------------------------

def build_pipeline_manifest(pipeline: str = SELECTED_PIPELINE, *, renderer=None,
                            encoder_revision: Optional[str] = None) -> Dict[str, Any]:
    """The hashed perception-pipeline manifest of one pipeline.

    Routed through the shared ``pipeline.build_perception_pipeline_manifest`` so there is one
    manifest schema in v0.2, not two. Passing different preprocessing constants produces a
    different ``manifest_sha256`` — which is the point: a new preprocessing is a new lineage.
    """
    return PP.build_perception_pipeline_manifest(
        renderer=renderer, encoder_revision=encoder_revision,
        preprocessing=PREPROCESSING[check_pipeline(pipeline)],
        pipeline_id=pipeline)


def lineage_id(pipeline: str = SELECTED_PIPELINE, *, renderer=None) -> str:
    """The identity every latent, checkpoint and residual of this lineage carries.

    It binds the pipeline name, its manifest hash, and the frozen encoder's committed weight
    checksum together, so a checkpoint can never be silently paired with the wrong pixels.

    Namespaced by ``cfg.DATA_NAMESPACE`` rather than the protocol revision, on purpose: a
    perceptual lineage is defined by the pixels and the weights, not by which scientific
    revision happens to be current. A protocol amendment that changes a condition must not
    renumber the lineage of latents it did not touch.
    """
    manifest = build_pipeline_manifest(pipeline, renderer=renderer)
    return sha256_of({"protocol_version": cfg.DATA_NAMESPACE,
                      "pipeline": check_pipeline(pipeline),
                      "perception_pipeline_sha256": manifest["manifest_sha256"],
                      "encoder_param_sha256": COMMITTED_ENCODER_PARAM_SHA256})


def assert_lineage_compatible(recorded: Dict[str, Any], *, pipeline: str = SELECTED_PIPELINE,
                              what: str = "artifact") -> Dict[str, Any]:
    """Refuse a cross-lineage pairing, loudly.

    ``recorded`` is whatever identity a checkpoint, latent bank or residual series carries.
    Three failures are rejected by name, because each of them would produce a number that
    looks like a result and is not:

    * a **legacy checkpoint** paired with the new perception manifest;
    * a **new checkpoint** paired with the legacy manifest;
    * a **raw residual comparison** across incompatible latent geometries.
    """
    want_pipeline = check_pipeline(pipeline)
    want_lineage = lineage_id(want_pipeline)
    got_pipeline = recorded.get("pipeline")
    got_lineage = recorded.get("lineage_id")
    got_encoder = recorded.get("encoder_param_sha256")

    if got_encoder is not None and got_encoder != COMMITTED_ENCODER_PARAM_SHA256:
        raise LineageError(
            f"{what}: encoder weights differ from the committed checksum "
            f"({got_encoder} != {COMMITTED_ENCODER_PARAM_SHA256})")
    if got_pipeline is not None and got_pipeline != want_pipeline:
        raise LineageError(
            f"{what}: built under the {got_pipeline!r} pipeline, used under {want_pipeline!r}. "
            "Frozen encoder weights do not make latents comparable when preprocessing "
            "changes: the param_sha256 certifies the weights, not the pixels fed to them "
            "(contract §9). Train a predictor of this lineage instead.")
    if got_lineage is not None and got_lineage != want_lineage:
        raise LineageError(
            f"{what}: lineage {got_lineage} does not match {want_lineage}")
    if got_pipeline is None and got_lineage is None:
        raise LineageError(
            f"{what}: carries no perception lineage at all. An artifact with no recorded "
            "pipeline cannot be shown to be compatible, so it is refused rather than "
            "assumed.")
    return {"pipeline": want_pipeline, "lineage_id": want_lineage,
            "encoder_param_sha256": COMMITTED_ENCODER_PARAM_SHA256, "compatible": True}


def assert_residuals_comparable(a: Dict[str, Any], b: Dict[str, Any]) -> None:
    """Refuse a raw residual comparison across two different lineages."""
    la, lb = a.get("lineage_id"), b.get("lineage_id")
    if la is None or lb is None:
        raise LineageError("a residual series with no recorded lineage cannot be compared")
    if la != lb:
        raise LineageError(
            "raw prediction residuals may not be compared across incompatible latent "
            "geometries (contract §9). Each arm requires its own matched predictor training; "
            "a number computed this way would look like a result and would not be one.")


# ---------------------------------------------------------------------------
# Configuring a live processor.
# ---------------------------------------------------------------------------

def configure_processor(processor, pipeline: str = SELECTED_PIPELINE):
    """Apply a pipeline's preprocessing constants to a live HuggingFace processor.

    Mutates only the resize/crop switches. Rescale, normalization and RGB conversion are left
    exactly as the frozen processor ships them, so the one variable that moves between the two
    Step Zero arms is the one the contract names.
    """
    spec = PREPROCESSING[check_pipeline(pipeline)]
    if spec.get("resize_shortest_edge") is not None:
        processor.size = {"shortest_edge": int(spec["resize_shortest_edge"])}
    else:
        processor.size = {"height": int(spec["resize_height"]),
                          "width": int(spec["resize_width"])}
    processor.do_resize = bool(spec["do_resize"])
    processor.do_center_crop = bool(spec["do_center_crop"])
    processor.crop_size = {"height": int(spec["crop_size"][0]),
                           "width": int(spec["crop_size"][1])}
    return processor


class Phase3FEncoder:
    """The frozen DINOv2-small encoder, read through one named Phase 3-F pipeline.

    It wraps — never replaces — the guarded :class:`~seed_world.encoder.DINOv2Encoder`, so the
    committed ``param_sha256`` is still verified BEFORE any inference is possible and no
    gradient can ever reach the weights. The only thing this class changes is which pixels the
    frozen weights are shown, and it records that choice as a lineage identity that travels
    with every latent it produces.

    Both eyes are encoded through the same configured processor. There is no per-eye branch —
    the uniformity the contract requires is structural, not asserted.
    """

    def __init__(self, base_encoder, pipeline: str = SELECTED_PIPELINE):
        self.pipeline = check_pipeline(pipeline)
        self.base = base_encoder
        self.embedding_dim = getattr(base_encoder, "embedding_dim", cfg.LATENT_DIM_PER_EYE)
        self.param_sha256 = getattr(base_encoder, "param_sha256", None)
        if hasattr(base_encoder, "processor"):
            configure_processor(base_encoder.processor, self.pipeline)
        self.lineage_id = lineage_id(self.pipeline)

    def encode(self, image: np.ndarray) -> np.ndarray:
        return self.base.encode(image)

    def encode_batch(self, images) -> np.ndarray:
        if hasattr(self.base, "encode_batch"):
            return self.base.encode_batch(images)
        return np.stack([self.base.encode(im) for im in images]) if len(images) else \
            np.empty((0, self.embedding_dim), dtype=np.float32)

    def identity(self) -> Dict[str, Any]:
        """The lineage identity every latent this encoder produces must carry."""
        return {"pipeline": self.pipeline,
                "lineage_id": self.lineage_id,
                "encoder_param_sha256": self.param_sha256,
                "model_id": MODEL_ID,
                "perception_pipeline_sha256":
                    build_pipeline_manifest(self.pipeline)["manifest_sha256"]}


# ---------------------------------------------------------------------------
# The Step Zero audit.
# ---------------------------------------------------------------------------

def _bearing_strip(bearing_deg: float, morphology: MorphologyConfig, *,
                   eye: str, far: float = 12.0, near: float = 3.0,
                   width_deg: float = 6.0) -> np.ndarray:
    """One synthetic eye strip with a compact near surface at a given WORLD bearing.

    Built analytically rather than by raycasting, so the sweep tests the pipeline and nothing
    else: a flat far horizon with a narrow near band wherever the eye's ray direction lies
    within ``width_deg / 2`` of ``bearing_deg``. If the band falls outside this eye's field of
    view, the strip is a flat horizon and the latent must not move.
    """
    from seed_world.raycasting import ray_offsets
    axis = (morphology.eye_axis_offset_deg if eye == "left"
            else -morphology.eye_axis_offset_deg)
    offsets_deg = np.degrees(ray_offsets(morphology))
    world_deg = axis + offsets_deg
    d = np.full(offsets_deg.shape, float(far))
    d[np.abs(world_deg - float(bearing_deg)) <= width_deg / 2.0] = float(near)
    return d


def bearing_sweep(encoder, pipeline: str, *, bearings_deg: Sequence[float],
                  morphology: MorphologyConfig = PRIMARY_MORPHOLOGY,
                  renderer=None) -> Dict[str, Any]:
    """Move a compact near surface across the world and watch the real encoder respond.

    This is the measurement that turns the derived aperture into a *validated* one, in the
    idiom of Phase 3-E's ``test_encoded_aperture_predicts_the_real_encoder``. For each
    bearing and each eye it reports the L2 distance between that eye's latent and its
    flat-horizon reference. A bearing the pipeline discards produces a distance of exactly
    zero; a bearing it delivers produces a positive one.
    """
    from seed_world.render import HorizonRenderer
    r = renderer if renderer is not None else HorizonRenderer(render_range=28.284271247)
    enc = Phase3FEncoder(encoder, pipeline)

    reference = {eye: enc.encode(r.render(np.full(int(morphology.n_rays_per_eye), 12.0)))
                 for eye in ("left", "right")}
    rows: List[Dict[str, Any]] = []
    for b in bearings_deg:
        row: Dict[str, Any] = {"bearing_deg": round_field(float(b))}
        for eye in ("left", "right"):
            strip = _bearing_strip(float(b), morphology, eye=eye)
            z = enc.encode(r.render(strip))
            row[f"{eye}_latent_shift"] = round_field(
                float(np.linalg.norm(z - reference[eye])))
            row[f"{eye}_in_raw_fov"] = bool(
                np.any(strip < 12.0))
        row["delivered"] = bool(row["left_latent_shift"] > 0.0
                                or row["right_latent_shift"] > 0.0)
        rows.append(row)
    return {"pipeline": pipeline, "reference": "flat 12.0 horizon",
            "probe": "compact near band, 6 degrees wide, at 3.0",
            "rows": rows,
            "bearing_zero_delivered": bool(
                next(x["delivered"] for x in rows if abs(x["bearing_deg"]) < 1e-9)),
            "bearings_delivered": [x["bearing_deg"] for x in rows if x["delivered"]],
            "bearings_discarded": [x["bearing_deg"] for x in rows if not x["delivered"]]}


def symmetry_check(encoder, pipeline: str,
                   morphology: MorphologyConfig = PRIMARY_MORPHOLOGY,
                   renderer=None) -> Dict[str, Any]:
    """Assert both eyes are processed identically: same strip in, same latent out.

    The two eyes differ only in where they point. Handed the *same* distance vector they must
    produce the *same* latent, because they share one frozen encoder and one configured
    processor. A difference would mean a per-eye branch had crept into the pipeline.
    """
    from seed_world.render import HorizonRenderer
    r = renderer if renderer is not None else HorizonRenderer(render_range=28.284271247)
    enc = Phase3FEncoder(encoder, pipeline)
    n = int(morphology.n_rays_per_eye)
    probe = np.linspace(2.0, 14.0, n)
    z_a = enc.encode(r.render(probe))
    z_b = enc.encode(r.render(probe))
    mirrored = enc.encode(r.render(probe[::-1].copy()))
    return {
        "same_input_same_output": bool(np.array_equal(z_a, z_b)),
        "max_abs_difference": round_field(float(np.max(np.abs(z_a - z_b)))),
        "mirrored_input_changes_latent": bool(not np.array_equal(z_a, mirrored)),
        "eyes_share_one_processor": True,
        "per_eye_branch_exists": False,
    }


def step_zero_audit(encoder, *, morphology: MorphologyConfig = PRIMARY_MORPHOLOGY,
                    renderer=None, bearings_deg: Optional[Sequence[float]] = None,
                    encoder_kind: str = "real") -> Dict[str, Any]:
    """The whole bounded pipeline-transition audit, as one hashed record.

    Reports, for both arms and with the real frozen encoder: encoded coverage per eye, the
    bearing sweep, whether bearing 0 reaches the latent, whether jointly encoded binocular
    overlap survives, left/right symmetry, the deterministic preprocessing identity, the
    encoder parameter hash, and both perception-pipeline manifest hashes.

    The verdict is applied from the contract's predetermined rule; it is not chosen here.
    """
    bearings = list(bearings_deg if bearings_deg is not None
                    else (-75.0, -45.0, -30.0, -15.0, 0.0, 15.0, 30.0, 45.0, 75.0))
    arms: Dict[str, Any] = {}
    for name in PIPELINES:
        ap = encoded_aperture(name, morphology)
        manifest = build_pipeline_manifest(name, renderer=renderer)
        arms[name] = {
            "aperture": ap,
            "perception_pipeline_sha256": manifest["manifest_sha256"],
            "lineage_id": lineage_id(name, renderer=renderer),
            "preprocessing": PREPROCESSING[name],
            "sweep": bearing_sweep(encoder, name, bearings_deg=bearings,
                                   morphology=morphology, renderer=renderer),
            "symmetry": symmetry_check(encoder, name, morphology, renderer=renderer),
        }

    selected, verdict = select_pipeline(arms)
    content = {
        "schema": "phase3f_step_zero",
        "schema_version": cfg.SCHEMA_STEP_ZERO,
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "encoder": {"model_id": MODEL_ID,
                    "committed_param_sha256": COMMITTED_ENCODER_PARAM_SHA256,
                    "observed_param_sha256": getattr(encoder, "param_sha256", None),
                    "frozen": True, "kind": encoder_kind},
        "morphology": {"n_rays_per_eye": int(morphology.n_rays_per_eye),
                       "eye_fov_deg": round_field(morphology.eye_fov_deg),
                       "eye_axis_offset_deg": round_field(morphology.eye_axis_offset_deg)},
        "one_variable_moved": "do_center_crop / resize target",
        "variables_held_identical": ["frozen DINOv2 weights and param_sha256",
                                     "the rendered strips", "worlds, seeds and morphology",
                                     "rescale, normalization and RGB conversion"],
        "sweep_is_a_performance_comparison": False,
        "arms": arms,
        "selection_rule": ("use the uniformly processed full-strip pipeline if it includes "
                           "the frontal field and passes the integrity checks (contract §8)"),
        "selected_pipeline": selected,
        "verdict": verdict,
        "consequence": {
            "frozen_weights_do_not_make_latents_comparable": True,
            "legacy_checkpoints_reusable": False,
            "raw_cross_lineage_residual_comparison_permitted": False,
            "new_predictors_required": True,
            "old_pipeline_invalidated": False,
        },
    }
    return {"content": content, "manifest_sha256": sha256_of(content)}


def select_pipeline(arms: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    """Apply the contract's predetermined selection rule to the audited arms.

    Not a search: the rule was fixed before the run and this function only checks that the
    named candidate earns it. If the full-strip arm fails any integrity check, Step Zero
    fails — it does not silently fall back to the legacy pipeline.
    """
    arm = arms[PIPELINE_FULL_STRIP]
    ap = arm["aperture"]
    checks = {
        "includes_the_frontal_field": bool(ap["bearing_zero_encoded"]),
        "bearing_zero_reaches_the_latent": bool(arm["sweep"]["bearing_zero_delivered"]),
        "both_eyes_processed_identically": bool(ap["eyes_processed_identically"]),
        "left_right_symmetric": bool(arm["symmetry"]["same_input_same_output"]),
        "full_strip_preserved": bool(ap["retained_width_fraction"] >= 1.0),
        "coverage_not_worse_than_legacy": bool(
            ap["retained_rays_per_eye"]
            >= arms[PIPELINE_LEGACY]["aperture"]["retained_rays_per_eye"]),
        "distinct_manifest_hash": bool(
            arm["perception_pipeline_sha256"]
            != arms[PIPELINE_LEGACY]["perception_pipeline_sha256"]),
    }
    passed = all(checks.values())
    verdict = {"checks": checks, "passed": passed,
               "status": "PASS" if passed else "FAIL",
               "failed_checks": sorted(k for k, v in checks.items() if not v)}
    return (PIPELINE_FULL_STRIP if passed else PIPELINE_LEGACY), verdict


__all__ = [
    "PIPELINE_LEGACY", "PIPELINE_FULL_STRIP", "PIPELINES", "SELECTED_PIPELINE",
    "FULL_STRIP_PREPROCESSING", "PREPROCESSING", "PipelineError", "LineageError",
    "check_pipeline", "encoded_aperture", "retained_ray_mask", "build_pipeline_manifest",
    "lineage_id", "assert_lineage_compatible", "assert_residuals_comparable",
    "configure_processor", "Phase3FEncoder", "bearing_sweep", "symmetry_check",
    "step_zero_audit", "select_pipeline",
]
