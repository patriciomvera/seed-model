"""Read-only visual surface geometry for the proposed EXP-006 orientation extension.

This module converts one current, organism-permitted binocular observation into bounded
compact-surface records.  It has no world, pose, prey, identity, temporal state, or motor
dependency.  In particular, it does not track, predict, calibrate, or alter orientation.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence, Tuple

import numpy as np

from .instinct import (EYE_AXIS_OFFSET_DEG, EYE_FOV_DEG, InstinctInputError, Segment,
                       merged_horizon, segment_horizon)
from .morphology import MorphologyConfig
from .orientation import OrientationState
from .raycasting import ray_offsets


@dataclass(frozen=True)
class SurfaceSample:
    """One first-surface ray estimate with its body-relative provenance.

    ``eye`` and ``ray_index`` identify a sample only within this current observation.  They
    are not an object identity.  Locations are estimated visible surface points: different
    rays can hit different parts of a stationary surface.
    """

    eye: str
    ray_index: int
    distance: float
    eye_origin_body: Tuple[float, float]
    ray_bearing_body: float
    surface_body: Tuple[float, float]
    surface_internal: Tuple[float, float]


@dataclass(frozen=True)
class CompactSurfaceObservation:
    """One current inherited compact segment with bounded surface-sample provenance.

    ``ordinal`` is stable only within this observation's compact-segment order.  The
    representative is the arithmetic mean of contributing ray-surface estimates; ``spread``
    is the largest Euclidean distance from that mean.  It is geometric uncertainty from the
    sampled patch, not a reconstructed prey center or object-identity confidence.
    """

    transition_index: int
    ordinal: int
    segment: Segment
    samples: Tuple[SurfaceSample, ...]
    representative_body: Tuple[float, float]
    representative_internal: Tuple[float, float]
    spread: float


def _validate_calibration(morphology: MorphologyConfig) -> None:
    """Require the current inherited ROM sampling calibration without reinterpreting it."""
    if not isinstance(morphology, MorphologyConfig):
        raise TypeError("morphology must be a MorphologyConfig")
    if not math.isclose(morphology.eye_fov_deg, EYE_FOV_DEG, rel_tol=0.0, abs_tol=1e-12):
        raise ValueError("visual orientation requires the inherited ROM eye field of view")
    if not math.isclose(math.degrees(morphology.eye_axis_offset_rad), EYE_AXIS_OFFSET_DEG,
                        rel_tol=0.0, abs_tol=1e-12):
        raise ValueError("visual orientation requires the inherited ROM eye-axis offset")


def _validate_orientation(orientation: OrientationState) -> None:
    if not isinstance(orientation, OrientationState):
        raise TypeError("orientation must be an OrientationState")
    if not all(math.isfinite(float(value))
               for value in (orientation.x, orientation.y, orientation.heading_rad)):
        raise ValueError("orientation coordinates and heading must be finite")


def _source_order(ray_profiles: Sequence[np.ndarray], morphology: MorphologyConfig
                  ) -> tuple[np.ndarray, tuple[tuple[str, int, float, Tuple[float, float], float], ...]]:
    """Return the exact stable merged order plus provenance for each raw sample."""
    # This call is the inherited validation and ordering source for segment boundaries.
    bearings, _distances = merged_horizon(ray_profiles)
    left = np.asarray(ray_profiles[0], dtype=float).reshape(-1)
    right = np.asarray(ray_profiles[1], dtype=float).reshape(-1)
    if np.any(left < 0.0) or np.any(right < 0.0):
        raise InstinctInputError("a ray profile carried a negative distance")
    offsets = ray_offsets(morphology)
    if left.size != offsets.size:
        raise InstinctInputError("ray-profile length does not match morphology sampling")
    specs = morphology.eyes()
    raw: list[tuple[str, int, float, Tuple[float, float], float]] = []
    for profile, spec in zip((left, right), specs):
        origin = (float(spec.forward), float(spec.lateral))
        for index, distance in enumerate(profile):
            raw.append((spec.name, int(index), float(distance), origin,
                        float(spec.axis_offset_rad + offsets[index])))
    raw_bearings = np.array([item[4] for item in raw], dtype=float)
    order = np.argsort(raw_bearings, kind="stable")
    # The equality confirms this provenance ordering is exactly the inherited merge ordering.
    if not np.allclose(raw_bearings[order], bearings, rtol=0.0, atol=1e-14):
        raise RuntimeError("visual-orientation provenance does not match inherited ray ordering")
    return order, tuple(raw[int(index)] for index in order)


def reconstruct_surface_sample(*, morphology: MorphologyConfig, orientation: OrientationState,
                               eye: str, ray_index: int, distance: float) -> SurfaceSample:
    """Reconstruct one finite first-surface sample from permitted local calibration.

    The finite no-hit sentinel is rejected because it is not an observed surface.  This helper
    is also useful to specify a controlled geometric point without admitting a world or pose.
    """
    _validate_calibration(morphology)
    _validate_orientation(orientation)
    if eye not in ("left", "right"):
        raise ValueError("eye must be 'left' or 'right'")
    if isinstance(ray_index, bool) or not isinstance(ray_index, (int, np.integer)):
        raise TypeError("ray_index must be an integer")
    if not 0 <= ray_index < morphology.n_rays_per_eye:
        raise ValueError("ray_index is outside morphology sampling")
    if not math.isfinite(float(distance)) or distance < 0.0:
        raise ValueError("distance must be finite and non-negative")
    if float(distance) == float(morphology.no_hit_value):
        raise ValueError("the no-hit sentinel is not an observed surface")
    spec = next(item for item in morphology.eyes() if item.name == eye)
    origin = (float(spec.forward), float(spec.lateral))
    bearing = float(spec.axis_offset_rad + ray_offsets(morphology)[ray_index])
    body_x = origin[0] + distance * math.cos(bearing)
    body_y = origin[1] + distance * math.sin(bearing)
    c, s = math.cos(orientation.heading_rad), math.sin(orientation.heading_rad)
    internal = (orientation.x + c * body_x - s * body_y,
                orientation.y + s * body_x + c * body_y)
    return SurfaceSample(eye, int(ray_index), float(distance), origin, bearing,
                         (body_x, body_y), internal)


def observe_compact_surfaces(*, ray_profiles: Sequence[np.ndarray], morphology: MorphologyConfig,
                             orientation: OrientationState, transition_index: int
                             ) -> Tuple[CompactSurfaceObservation, ...]:
    """Reconstruct current compact-surface samples in body and newborn-relative frames.

    Segments and their stable order come directly from the inherited ROM merge and segmentation.
    A no-hit sentinel contributes no sample.  This function stores only the current fixed-size
    observation, does not mutate profiles or orientation, and does not integrate movement.
    Internal points already use the supplied orientation frame; later tracking must not rotate
    or translate them again for the organism's own subsequent movement.
    """
    _validate_calibration(morphology)
    _validate_orientation(orientation)
    if isinstance(transition_index, bool) or not isinstance(transition_index, (int, np.integer)):
        raise TypeError("transition_index must be an integer")
    if transition_index < 0:
        raise ValueError("transition_index must be non-negative")
    order, provenance = _source_order(ray_profiles, morphology)
    # Use inherited functions rather than duplicate their thresholds, tie ordering, or cuts.
    bearings, distances = merged_horizon(ray_profiles)
    segments = segment_horizon(bearings, distances)
    no_hit = float(morphology.no_hit_value)
    compact: list[CompactSurfaceObservation] = []
    for segment in segments:
        if not segment.is_compact:
            continue
        samples = []
        for merged_index in range(segment.start_index, segment.end_index + 1):
            record = provenance[merged_index]
            if record[2] == no_hit:
                continue
            samples.append(reconstruct_surface_sample(
                morphology=morphology, orientation=orientation, eye=record[0],
                ray_index=record[1], distance=record[2]))
        if not samples:
            continue
        internal_points = np.asarray([sample.surface_internal for sample in samples], dtype=float)
        body_points = np.asarray([sample.surface_body for sample in samples], dtype=float)
        representative_internal = tuple(float(value) for value in np.mean(internal_points, axis=0))
        representative_body = tuple(float(value) for value in np.mean(body_points, axis=0))
        spread = float(np.max(np.linalg.norm(internal_points - representative_internal, axis=1)))
        compact.append(CompactSurfaceObservation(
            int(transition_index), len(compact), segment, tuple(samples), representative_body,
            representative_internal, spread))
    return tuple(compact)


__all__ = ["SurfaceSample", "CompactSurfaceObservation", "reconstruct_surface_sample",
           "observe_compact_surfaces"]
