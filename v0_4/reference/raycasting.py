"""Per-eye raycasting for the v0.2 binocular body (contract §7).

Casts from an ARBITRARY eye origin along an ARBITRARY eye axis against the shared static
surface geometry (:class:`~seed_model.geometry.World`). Both eyes use the identical
convention: bin-center sampling over an exact ``eye_fov_deg`` FOV, a shared ``max_range``
and ``no_hit_value``, ray values ordered from the FOV's clockwise/right edge to its
counter-clockwise/left edge.

The single agent-facing numeric contract of one eye is the ``distances`` vector — shape
``(n_rays_per_eye,)``, world units, first visible surface per ray, walls and objects
indistinguishable. God's-eye / debug fields (absolute ray angles, hit mask, hit points)
are computed only on request and are structurally kept OUT of the numeric contract
(contract §7): ``EyePercept.distances`` is the only field anything downstream may read.

The agent's own body disc is NOT part of ``World``, so it is never a surface for its own
eyes (contract §12) — no ray can return a hit on the body it is mounted on. That is
enforced by construction (the disc is simply not in the geometry), not by a filter here.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional

import numpy as np

from v0_4.reference.geometry import World, cast_ray
from v0_4.reference.morphology import MorphologyConfig
from v0_4.reference.pose import WorldEye


def ray_offsets(morphology: MorphologyConfig) -> np.ndarray:
    """Per-ray angular offsets from an eye's visual axis, bin-center sampled (§7).

    For ``n = n_rays_per_eye`` bins spanning ``[-fov/2, +fov/2]``, ray ``i`` sits at the
    center of bin ``i``: ``-fov/2 + (i + 0.5) * fov / n``. Ordered from the right
    (clockwise, negative) edge to the left (counter-clockwise, positive) edge — the exact
    interval edges are never sampled (matching the v0.1 convention, contract §6/§7).
    """
    fov = morphology.eye_fov_rad
    n = morphology.n_rays_per_eye
    i = np.arange(n, dtype=float)
    return -fov / 2.0 + (i + 0.5) * (fov / n)


@dataclass(frozen=True)
class EyePercept:
    """One eye's first-person output — a 1-D horizon of distances.

    Attributes
    ----------
    name:
        "left" or "right" (structural; carries the eye's identity/order, never inferred).
    distances:
        THE CONTRACT. Shape ``(n_rays,)``, float, world units, ordered right (clockwise)
        edge -> left (counter-clockwise) edge of the eye's FOV. Rays with no hit within
        ``max_range`` hold ``no_hit_value``. The only field fed downstream.
    ray_angles, hit_mask, hit_points:
        DEBUG / god's-eye only (absolute world ray angles, whether a real surface was hit,
        ray end points). Populated only when ``include_debug=True``. NOT part of the
        numeric contract and never read by any agent-facing path (contract §7).
    """

    name: str
    distances: np.ndarray
    ray_angles: Optional[np.ndarray] = None
    hit_mask: Optional[np.ndarray] = None
    hit_points: Optional[np.ndarray] = None

    def __len__(self) -> int:
        return int(self.distances.shape[0])


def cast_eye(world: World, eye: WorldEye, morphology: MorphologyConfig, *,
             include_debug: bool = False) -> EyePercept:
    """Cast one eye's rays into ``world`` and return its horizon of distances (§7).

    ``eye`` supplies the (arbitrary) origin and visual-axis angle; ``morphology`` supplies
    the shared FOV, ray count, ``max_range`` and ``no_hit_value``. Each ray returns ONLY
    the distance to the first surface it hits (wall or object, indistinguishably).
    """
    offsets = ray_offsets(morphology)
    ray_angles = eye.axis_angle + offsets
    seg = world.segment_array()
    max_range = float(morphology.max_range)
    no_hit = float(morphology.no_hit_value)

    n = morphology.n_rays_per_eye
    distances = np.empty(n, dtype=float)
    ox, oy = eye.origin
    cos_a = np.cos(ray_angles)
    sin_a = np.sin(ray_angles)

    debug = include_debug
    hit_mask = np.empty(n, dtype=bool) if debug else None
    hit_points = np.empty((n, 2), dtype=float) if debug else None

    for i in range(n):
        dxi, dyi = float(cos_a[i]), float(sin_a[i])
        dist = cast_ray(ox, oy, dxi, dyi, seg, max_range)
        if math.isinf(dist):
            distances[i] = no_hit
            if debug:
                hit_mask[i] = False
                hit_points[i] = (ox + dxi * max_range, oy + dyi * max_range)
        else:
            distances[i] = dist
            if debug:
                hit_mask[i] = True
                hit_points[i] = (ox + dxi * dist, oy + dyi * dist)

    return EyePercept(
        name=eye.name,
        distances=distances,
        ray_angles=ray_angles if debug else None,
        hit_mask=hit_mask,
        hit_points=hit_points,
    )


__all__ = ["ray_offsets", "EyePercept", "cast_eye"]
