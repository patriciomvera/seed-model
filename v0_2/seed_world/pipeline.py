"""Perception pipeline: binocular percept -> ordered binocular latent (v0.2).

Bridges Stage A perception to the frozen latent space: each eye's raw distance horizon is
rasterized (``render``) and encoded (``encoder``) INDEPENDENTLY, producing an ordered
``BinocularLatent = (z_L, z_R)``, each 384-D. There is NO fusion, NO disparity, NO depth,
and NO concatenated-and-collapsed representation in this stack — combining the two latents
is the learned forward model's job, downstream of Stage B (contract §8; SCOPE method note).

This module also builds the **perception-pipeline manifest** (§8): the hashed record that
closes the gap the morphology / encoder / layout hashes leave open — rasterization,
preprocessing, and latent extraction. The DINOv2 preprocessing constants are inherited from
v0.1's ``BitImageProcessor`` for ``facebook/dinov2-small`` and pinned here; a runtime
verifier asserts the live processor still matches them, so preprocessing drift (which would
move the latents while every weight hash stayed green) fails loudly.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple

import numpy as np

from seed_world.binocular import BinocularPercept, sample_binocular
from seed_world.encoder import EMBEDDING_DIM, EMBEDDING_TYPE
from seed_world.encoder_guard import MODEL_ID
from seed_world.geometry import World
from seed_world.morphology import MorphologyConfig
from seed_world.pose import BodyPose
from seed_world.provenance import round_field, sha256_of
from seed_world.render import (
    DEFAULT_EDGE_SOFTNESS,
    DEFAULT_IMAGE_HEIGHT,
    DEFAULT_IMAGE_WIDTH,
    DEFAULT_KNEE_FRAC,
    DEFAULT_MAPPING,
    DEFAULT_MIN_OPACITY,
    DEFAULT_MIN_THICKNESS,
    HorizonRenderer,
)

# ---------------------------------------------------------------------------
# Inherited DINOv2-small preprocessing constants (v0.1 BitImageProcessor), pinned.
# Verified against the live processor by ``verify_processor``.
# ---------------------------------------------------------------------------

DINOV2_PREPROCESSING: Dict[str, Any] = {
    "processor_class": "BitImageProcessor",
    "do_resize": True,
    "resize_shortest_edge": 256,
    "resample": 3,                       # PIL BICUBIC
    "do_center_crop": True,
    "crop_size": [224, 224],
    "do_rescale": True,
    "rescale_factor": 1.0 / 255.0,
    "do_normalize": True,
    "image_mean": [0.485, 0.456, 0.406],  # ImageNet
    "image_std": [0.229, 0.224, 0.225],
    "do_convert_rgb": True,
}


# ---------------------------------------------------------------------------
# The ordered binocular latent (no fusion).
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class BinocularLatent:
    """Ordered binocular latent ``(z_L, z_R)`` — two independent 384-D CLS embeddings.

    ``z_L`` and ``z_R`` are the left and right eye latents, in that fixed order. No fused,
    disparity, or depth representation is stored — this is exactly the two per-eye latents.
    """

    z_L: np.ndarray
    z_R: np.ndarray

    def ordered(self) -> Tuple[np.ndarray, np.ndarray]:
        """The two latents in the fixed ``(left, right)`` order."""
        return (self.z_L, self.z_R)


def encode_binocular(percept: BinocularPercept, renderer: HorizonRenderer, encoder
                     ) -> BinocularLatent:
    """Render and encode each eye INDEPENDENTLY into an ordered ``BinocularLatent``.

    Left then right, same renderer and same shared encoder weights, no cross-eye computation.
    """
    z_L = encoder.encode(renderer.render(percept.left.distances))
    z_R = encoder.encode(renderer.render(percept.right.distances))
    return BinocularLatent(z_L=z_L, z_R=z_R)


def perceive_latent(world: World, pose: BodyPose, morphology: MorphologyConfig,
                    renderer: HorizonRenderer, encoder) -> BinocularLatent:
    """Full bridge: sample the synchronized binocular percept, then encode each eye."""
    percept = sample_binocular(world, pose, morphology)
    return encode_binocular(percept, renderer, encoder)


def renderer_for_world(world: World, *, height: int = DEFAULT_IMAGE_HEIGHT,
                       width: int = DEFAULT_IMAGE_WIDTH, mapping: str = DEFAULT_MAPPING,
                       knee_frac: float = DEFAULT_KNEE_FRAC) -> HorizonRenderer:
    """Build the renderer with ``render_range`` = the world diagonal (the v0.1 rule)."""
    diagonal = float(np.hypot(world.width, world.height))
    return HorizonRenderer(height=height, width=width, mapping=mapping,
                           render_range=diagonal, knee_frac=knee_frac)


# ---------------------------------------------------------------------------
# Perception-pipeline manifest (contract §8) + live processor drift check.
# ---------------------------------------------------------------------------

def build_perception_pipeline_manifest(
        *, renderer: Optional[HorizonRenderer] = None,
        render_range_rule: str = "world_diagonal",
        latent_storage_dtype: str = "float32",
        encoder_revision: Optional[str] = None,
        preprocessing: Optional[Dict[str, Any]] = None,
        pipeline_id: Optional[str] = None) -> Dict[str, Any]:
    """The hashed perception-pipeline manifest (contract §8).

    Records the complete distances -> strip -> preprocessing -> latent path: rasterization
    convention and constants, image dimensions/channels, distance clipping/scaling, the
    inherited DINOv2 resize/crop/normalize constants, encoder identity + token rule, latent
    dimension/dtype, and the deterministic-execution settings. ``render_range`` is per-world
    (the world-diagonal rule), so the rule is recorded rather than a single value; the
    renderer's fixed constants are recorded when a renderer is given.

    ``preprocessing`` and ``pipeline_id`` are ADDITIVE (Phase 3-F, contract §8): passing a
    different preprocessing constant set produces a manifest with a different
    ``manifest_sha256``, which is exactly the point — a new preprocessing is a new perceptual
    lineage, not a variant of the old one. Both default to the inherited legacy values, so an
    existing call site produces a byte-identical manifest and an unchanged hash.
    """
    r = renderer if renderer is not None else HorizonRenderer()
    content = {
        "schema": "perception_pipeline_manifest",
        "schema_version": "perception-pipeline-1.0",
        "strip_rasterization": {
            "renderer": "v0.1 HorizonRenderer (inherited verbatim)",
            "mapping": r.mapping,
            "knee_frac": round_field(r.knee_frac),
            "min_thickness": round_field(DEFAULT_MIN_THICKNESS),
            "min_opacity": round_field(DEFAULT_MIN_OPACITY),
            "edge_softness": round_field(DEFAULT_EDGE_SOFTNESS),
            "ray_order_in": "right/clockwise -> left/counter-clockwise (agent-facing contract)",
            "column_layout": "reversed to agent-left -> right, then linear np.interp across width",
        },
        "image": {
            "height": int(r.height),
            "width": int(r.width),
            "rendered_channels": 1,
            "rendered_dtype": "float32",
            "encoder_input_channels": 3,
            "encoder_input_dtype": "uint8",
            "grayscale_to_rgb": "channel replication (x3), scaled to [0,255]",
        },
        "distance": {
            "clip": [0.0, "render_range"],
            "render_range_rule": render_range_rule,
            "nearness_mapping": r.mapping,
        },
        "encoder_preprocessing": (DINOV2_PREPROCESSING if preprocessing is None
                                  else dict(preprocessing)),
        "encoder": {
            "model_id": MODEL_ID,
            "revision": encoder_revision,
            "embedding_type": EMBEDDING_TYPE,
            "token_rule": "last_hidden_state[:, 0, :]  (CLS token)",
            "embedding_dim": EMBEDDING_DIM,
            "applied": "separately per eye, shared frozen weights, no fusion",
        },
        "latent": {
            "dim": EMBEDDING_DIM,
            "encoder_output_dtype": "float32",
            "storage_dtype": latent_storage_dtype,
        },
        "determinism": {
            "inference_mode": True,
            "no_grad": True,
            "model_eval": True,
            "note": "bit-identical reproduction is guaranteed only within a pinned software "
                    "stack, device class, and backend configuration (recorded in the run "
                    "provenance sidecar); cross-device identity is not claimed.",
        },
    }
    if pipeline_id is not None:
        content["pipeline_id"] = str(pipeline_id)
    return {"content": content, "manifest_sha256": sha256_of(content)}


def verify_processor(processor, manifest: Optional[Dict[str, Any]] = None) -> None:
    """Assert the live DINOv2 processor matches the inherited preprocessing constants.

    Guards the drift the encoder ``param_sha256`` cannot see (resize, interpolation,
    normalization, rgb conversion). Fails loudly (``AssertionError``) on any mismatch. If a
    ``manifest`` is given its recorded constants are used; otherwise the module's pinned
    ``DINOV2_PREPROCESSING`` is used.
    """
    expected = (manifest["content"]["encoder_preprocessing"] if manifest is not None
                else DINOV2_PREPROCESSING)

    def _get(name, default=None):
        return getattr(processor, name, default)

    size = _get("size") or {}
    crop = _get("crop_size") or {}
    shortest = size.get("shortest_edge") if hasattr(size, "get") else getattr(size, "shortest_edge", None)
    crop_h = crop.get("height") if hasattr(crop, "get") else getattr(crop, "height", None)
    crop_w = crop.get("width") if hasattr(crop, "get") else getattr(crop, "width", None)

    checks = {
        "do_resize": _get("do_resize"),
        "resize_shortest_edge": shortest,
        "resample": _get("resample"),
        # Additive (Phase 3-F): a pipeline that resizes to an explicit height x width instead
        # of a shortest edge declares these two keys. A legacy manifest declares neither, and
        # the loop below skips any key the expected constants do not carry, so the legacy
        # check is byte-for-byte what it always was.
        "resize_height": (size.get("height") if hasattr(size, "get")
                          else getattr(size, "height", None)),
        "resize_width": (size.get("width") if hasattr(size, "get")
                         else getattr(size, "width", None)),
        "do_center_crop": _get("do_center_crop"),
        "crop_size": [crop_h, crop_w],
        "do_rescale": _get("do_rescale"),
        "rescale_factor": _get("rescale_factor"),
        "do_normalize": _get("do_normalize"),
        "image_mean": list(_get("image_mean") or []),
        "image_std": list(_get("image_std") or []),
        "do_convert_rgb": _get("do_convert_rgb"),
    }
    for key, live in checks.items():
        if key not in expected:
            continue
        want = expected[key]
        if want is None:
            assert live is None, f"processor drift: {key} = {live!r}, expected None"
            continue
        if isinstance(want, float):
            assert abs(float(live) - want) < 1e-12, \
                f"processor drift: {key} = {live!r}, expected {want!r}"
        elif isinstance(want, list) and want and isinstance(want[0], float):
            assert [round(float(v), 12) for v in live] == [round(float(v), 12) for v in want], \
                f"processor drift: {key} = {live!r}, expected {want!r}"
        else:
            assert list(live) == list(want) if isinstance(want, list) else live == want, \
                f"processor drift: {key} = {live!r}, expected {want!r}"


__all__ = [
    "DINOV2_PREPROCESSING", "BinocularLatent", "encode_binocular", "perceive_latent",
    "renderer_for_world", "build_perception_pipeline_manifest", "verify_processor",
]
