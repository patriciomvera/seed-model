"""Authoritative binocular morphology configuration (Seed World Model v0.2).

THE single source of truth and the single deterministic derivation path for the v0.2
body/sensor geometry (contract §11). Primary values are fixed by
``docs/V0_2_BINOCULAR_CONTRACT.md`` §2; every derived quantity — body radius, eye anchor
positions, visual axes, binocular-overlap and peripheral intervals, per-ray angular
resolution, and the machine-readable manifest fields — flows from here and ONLY here.

No other v0.2 module re-derives morphology from its own constants. ``pose`` transforms the
body-frame eye specs this module produces into world coordinates; ``raycasting`` reads the
shared FOV / ray count / range / sentinel; ``manifest`` serializes :meth:`manifest_fields`.
If a value about the body or the sensor is needed anywhere, it is obtained from a
:class:`MorphologyConfig`, never recomputed.

Primary morphology (contract §2, §9):

    disc body, D = 1.0, interocular_ratio = 0.5, eyes on the anterior arc, visual axes
    radial at ±30° from heading, 120° FOV per eye, 77 rays per eye, simultaneous sampling,
    first-surface metric distance.

Coordinate conventions (contract §3): heading 0 -> +x, CCW positive; body-fixed unit
vectors h = (cosθ, sinθ) (anatomical front) and l = (-sinθ, cosθ) (anatomical left). The
LEFT eye sits on the +l side with a +offset visual axis; the RIGHT eye on the -l side with
a -offset axis. Ordering is always (left, right).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, Optional, Tuple

# ---------------------------------------------------------------------------
# Fixed primary values and named defaults (contract §2). Every magic number lives here.
# ---------------------------------------------------------------------------

DEFAULT_DIAMETER: float = 1.0
DEFAULT_INTEROCULAR_RATIO: float = 0.5
DEFAULT_EYE_FOV_DEG: float = 120.0
DEFAULT_N_RAYS_PER_EYE: int = 77
DEFAULT_MAX_RANGE: float = 1.0e3          # a ray sees nothing beyond this (world units)

# The a-priori primary morphology (contract §2/§9) — used by ``is_primary`` and by the
# primary-validation assertions in the test gate.
PRIMARY_INTEROCULAR_RATIO: float = 0.5
PRIMARY_EYE_FOV_DEG: float = 120.0
PRIMARY_N_RAYS_PER_EYE: int = 77
PRIMARY_AXIS_OFFSET_DEG: float = 30.0

# v0.1 angular-parity anchor (contract §7, SCOPE §method): v0.1 sampled 100° with 64 rays
# = 1.5625°/ray. v0.2 holds that per-ray resolution across the wider 120° eye. The ray
# count is derived from parity and pinned to 77 (120°/77 = 1.5584416°/ray, ~0.26% off).
V0_1_FOV_DEG: float = 100.0
V0_1_N_RAYS: int = 64
V0_1_RAY_RESOLUTION_DEG: float = V0_1_FOV_DEG / V0_1_N_RAYS   # 1.5625

EYE_PLACEMENTS: Tuple[str, ...] = ("anterior_arc", "colocated")

_ANGLE_TOL_DEG: float = 1.0e-9


def parity_matched_ray_count(fov_deg: float,
                             ref_resolution_deg: float = V0_1_RAY_RESOLUTION_DEG) -> int:
    """Ray count that holds v0.1's per-ray angular resolution across ``fov_deg``.

    v0.1 sampled at ``V0_1_RAY_RESOLUTION_DEG`` (= 100°/64 = 1.5625°/ray). The nearest
    integer number of rays that reproduces that resolution over ``fov_deg`` is
    ``round(fov_deg / ref_resolution_deg)``. For the 120° eye this is ``round(76.8) = 77``
    — the value the contract pins. This is the documented rationale, not a live knob: the
    count is a config parameter (``n_rays_per_eye``) whose primary value is exactly 77.
    """
    return int(round(fov_deg / ref_resolution_deg))


# ---------------------------------------------------------------------------
# Body-frame eye specification (produced here; transformed to world by ``pose``).
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class EyeSpec:
    """One eye's geometry in the BODY frame (heading-relative), before world placement.

    ``forward`` is the offset along +h (anatomical front); ``lateral`` along +l
    (anatomical left, so the left eye is positive and the right eye negative);
    ``axis_offset_rad`` is the visual-axis angle relative to the heading (CCW positive).
    ``pose.BodyPose`` maps these into world eye origins and world axis angles.
    """

    name: str                 # "left" | "right"
    forward: float            # body-frame offset along +h
    lateral: float            # body-frame offset along +l (+ = anatomical left)
    axis_offset_rad: float    # visual-axis angle relative to heading (CCW +)

    @property
    def axis_offset_deg(self) -> float:
        return math.degrees(self.axis_offset_rad)


# ---------------------------------------------------------------------------
# The authoritative configuration.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class MorphologyConfig:
    """The one authoritative body/sensor configuration with a single derivation path.

    Primary parameters (validated in ``__post_init__``); everything else is DERIVED via
    the methods below. Immutable (frozen) so a derived value can never silently drift out
    of sync with the primary parameters that produced it (contract §5, §11).

    Parameters
    ----------
    diameter:
        Body disc diameter ``D > 0`` (contract §2). Default 1.0.
    interocular_ratio:
        Interocular distance as a fraction of ``D``: ``b = interocular_ratio * D`` (§5).
        ``0 <= interocular_ratio <= 1``; ``0`` is permitted ONLY for the tagged
        co-located-eye control (``eye_placement="colocated"``), never for the primary
        morphology (contract §12). The primary value is exactly ``0.5``.
    eye_fov_deg:
        Field of view per eye, degrees (§2). Default 120.
    n_rays_per_eye:
        Rays cast per eye, bin-center sampled (§7). Default 77; see
        :func:`parity_matched_ray_count` for the rationale.
    max_range:
        Shared: a ray sees nothing beyond this distance (world units). Both eyes share it.
    no_hit_value:
        Shared sentinel written for a ray that hits nothing within ``max_range``. Defaults
        to ``max_range`` (finite). Both eyes share it.
    eye_placement:
        ``"anterior_arc"`` (primary / alternative separations — eyes on the disc arc, radial
        axes) or ``"colocated"`` (the tagged zero-separation control). Both use the SAME
        radial derivation; ``"colocated"`` merely permits ``interocular_ratio == 0``, which
        the radial path resolves to ``s = 0``, ``f = r``, ``α = 0`` — both eyes at the same
        anterior point on the same axis. That is the **duplicated-channel capacity control**:
        bit-identical channels, same dimensionality, zero parallax, 120° union panorama
        (SCOPE Phase-1 controls; CONTRACT §9, §17).

        ``colocated`` is a **preserved legacy identifier** for that arm — it is hashed into
        the morphology manifest and into every ``transition_id``, so it is not renamed. It
        does **not** denote the *co-located divergent control* (both origins at
        ``p + f_primary·h``, axes ±30°, 180° union, distinct channels), which the radial path
        cannot express and which has not been generated (CONTRACT §9, §17.5).

        No axis special-casing — the single authoritative derivation covers both arms.
    """

    diameter: float = DEFAULT_DIAMETER
    interocular_ratio: float = DEFAULT_INTEROCULAR_RATIO
    eye_fov_deg: float = DEFAULT_EYE_FOV_DEG
    n_rays_per_eye: int = DEFAULT_N_RAYS_PER_EYE
    max_range: float = DEFAULT_MAX_RANGE
    no_hit_value: Optional[float] = None
    eye_placement: str = "anterior_arc"

    # -- validation (contract §12, Configuration) --------------------------------------

    def __post_init__(self) -> None:
        if not (self.diameter > 0):
            raise ValueError(f"diameter must be > 0 (got {self.diameter!r}).")
        if not (0.0 <= self.interocular_ratio <= 1.0):
            raise ValueError(
                f"interocular_ratio must be in [0, 1] (got {self.interocular_ratio!r}).")
        if self.eye_placement not in EYE_PLACEMENTS:
            raise ValueError(
                f"eye_placement must be one of {EYE_PLACEMENTS} (got {self.eye_placement!r}).")
        # interocular_ratio == 0 is permitted ONLY for the tagged co-located control.
        if self.interocular_ratio == 0.0 and self.eye_placement != "colocated":
            raise ValueError(
                "interocular_ratio == 0 is permitted only for an explicitly tagged "
                "co-located-eye control (eye_placement='colocated'), not for the primary "
                "morphology.")
        if self.eye_placement == "colocated" and self.interocular_ratio != 0.0:
            raise ValueError(
                "eye_placement='colocated' requires interocular_ratio == 0 (the two eye "
                "origins are merged); a nonzero separation is not co-located.")
        if not (0.0 < self.eye_fov_deg <= 360.0):
            raise ValueError(f"eye_fov_deg must be in (0, 360] (got {self.eye_fov_deg!r}).")
        if self.n_rays_per_eye < 1:
            raise ValueError(f"n_rays_per_eye must be >= 1 (got {self.n_rays_per_eye!r}).")
        if not (self.max_range > 0):
            raise ValueError(f"max_range must be > 0 (got {self.max_range!r}).")
        # For the anterior-arc placement each eye must physically lie on the disc, which
        # requires the lateral offset s = b/2 <= r, i.e. interocular_ratio <= 1 (already
        # bounded above); the sqrt below is therefore always real.
        # Resolve the shared sentinel (frozen dataclass: use object.__setattr__).
        if self.no_hit_value is None:
            object.__setattr__(self, "no_hit_value", float(self.max_range))

    # -- primary derived scalars (contract §2, §5, §6) ---------------------------------

    @property
    def radius(self) -> float:
        """Body radius ``r = D / 2`` (contract §2, §4)."""
        return self.diameter / 2.0

    @property
    def interocular_distance(self) -> float:
        """Interocular distance ``b = interocular_ratio * D`` (contract §5)."""
        return self.interocular_ratio * self.diameter

    @property
    def lateral_offset(self) -> float:
        """Per-eye lateral offset ``s = b / 2 = 0.25D`` for the primary (contract §5)."""
        return self.interocular_distance / 2.0

    @property
    def forward_offset(self) -> float:
        """Per-eye forward offset ``f = sqrt(r^2 - s^2)`` — eyes lie on the arc (§5).

        At ``interocular_ratio == 0`` (the duplicated-channel capacity control) ``s = 0`` so
        ``f = r``: both eyes sit at the anterior point ``p + r·h`` — approximately
        ``0.0669873D`` farther forward than the primary mean anterior position
        ``f_primary = (sqrt(3)/4)D ≈ 0.4330127D`` (CONTRACT §17.2).
        """
        r = self.radius
        s = self.lateral_offset
        return math.sqrt(max(r * r - s * s, 0.0))

    @property
    def anchor_angle_rad(self) -> float:
        """Radial angle of an eye anchor from heading: ``alpha = arcsin(s / r)`` (§6).

        Equals ``arcsin(interocular_ratio)`` and, for the primary, 30°. In the radial
        anterior-arc placement the visual axis is this same radial direction, so the axis
        offset equals the anchor angle.
        """
        r = self.radius
        if r == 0.0:
            return 0.0
        return math.asin(min(max(self.lateral_offset / r, 0.0), 1.0))

    @property
    def eye_axis_offset_rad(self) -> float:
        """Magnitude of each eye's visual-axis offset from heading (CCW +) (§6).

        Radial for both placements: equals the anchor angle ``arcsin(interocular_ratio)`` —
        30° for the primary, and 0° at the duplicated-channel capacity control
        (``ratio == 0``). The axis is therefore NOT independent of the separation here: this
        is why ``ratio = 0`` cannot express the co-located divergent control, which requires
        ±30° axes at zero baseline (CONTRACT §9, §17.5).
        """
        return self.anchor_angle_rad

    @property
    def eye_axis_offset_deg(self) -> float:
        return math.degrees(self.eye_axis_offset_rad)

    @property
    def eye_axis_mode(self) -> str:
        """Derivation mode of the visual axes — always 'radial' (single derivation path)."""
        return "radial"

    # -- eye body-frame specs (contract §5, §6) ----------------------------------------

    def eyes(self) -> Tuple[EyeSpec, EyeSpec]:
        """The two eyes in canonical (left, right) order, in the BODY frame.

        Left eye: +lateral (anatomical left, +l) and +axis offset (θ + alpha). Right eye:
        -lateral and -axis offset (θ - alpha). At the duplicated-channel capacity control
        (``ratio == 0``) both ``s`` and the axis offset are 0, so the two eyes coincide
        exactly — identical origin and axis. The two casts are still performed independently
        (``binocular.sample_binocular`` always casts once per eye); nothing is copied, and the
        strips and latents come out bit-identical because the two casts are coincident
        (CONTRACT §17.1).
        """
        f = self.forward_offset
        off = self.eye_axis_offset_rad
        s = self.lateral_offset
        left = EyeSpec(name="left", forward=f, lateral=+s, axis_offset_rad=+off)
        right = EyeSpec(name="right", forward=f, lateral=-s, axis_offset_rad=-off)
        return (left, right)

    # -- sampling resolution (contract §7) ---------------------------------------------

    @property
    def eye_fov_rad(self) -> float:
        return math.radians(self.eye_fov_deg)

    @property
    def ray_resolution_deg(self) -> float:
        """Angular width per ray bin ``eye_fov_deg / n_rays_per_eye`` (contract §7)."""
        return self.eye_fov_deg / self.n_rays_per_eye

    @property
    def ray_resolution_deviation_from_v0_1(self) -> float:
        """Fractional deviation of the per-ray resolution from v0.1's 1.5625°/ray.

        For the primary (120°/77) this is ~0.0026 (0.26%), the small fixed difference the
        contract records rather than silently changing the FOV (contract §7).
        """
        return self.ray_resolution_deg / V0_1_RAY_RESOLUTION_DEG - 1.0

    # -- FOV / overlap / periphery intervals, heading-relative degrees (contract §6) ----

    def eye_fov_interval_deg(self, eye: str) -> Tuple[float, float]:
        """Heading-relative angular interval [lo, hi] of one eye's FOV.

        Left primary -> [-30, +90]; right primary -> [-90, +30] (contract §6).
        """
        offset = self.eye_axis_offset_deg
        half = self.eye_fov_deg / 2.0
        if eye == "left":
            center = +offset
        elif eye == "right":
            center = -offset
        else:
            raise ValueError("eye must be 'left' or 'right'.")
        return (center - half, center + half)

    def panorama_interval_deg(self) -> Tuple[float, float]:
        """Combined panorama [lo, hi]: union of the two eye intervals (contract §6)."""
        ll, lh = self.eye_fov_interval_deg("left")
        rl, rh = self.eye_fov_interval_deg("right")
        return (min(ll, rl), max(lh, rh))

    def binocular_overlap_interval_deg(self) -> Optional[Tuple[float, float]]:
        """Frontal binocular overlap [lo, hi] (intersection), or None if the eyes do not
        overlap. Primary -> [-30, +30] (60° of overlap) (contract §6)."""
        ll, lh = self.eye_fov_interval_deg("left")
        rl, rh = self.eye_fov_interval_deg("right")
        lo, hi = max(ll, rl), min(lh, rh)
        return (lo, hi) if hi > lo else None

    def monocular_periphery_intervals_deg(self) -> Dict[str, Optional[Tuple[float, float]]]:
        """The two monocular peripheries as heading-relative intervals (contract §6).

        Primary -> left (+30, +90], right [-90, -30). Each is the part of one eye's FOV
        outside the binocular overlap. Returns None for an eye whose FOV is fully inside
        the overlap.
        """
        overlap = self.binocular_overlap_interval_deg()
        result: Dict[str, Optional[Tuple[float, float]]] = {}
        for eye in ("left", "right"):
            lo, hi = self.eye_fov_interval_deg(eye)
            if overlap is None:
                result[eye] = (lo, hi)
                continue
            olo, ohi = overlap
            if eye == "left":
                result[eye] = (ohi, hi) if hi > ohi else None
            else:
                result[eye] = (lo, olo) if lo < olo else None
        return result

    # -- primary check ------------------------------------------------------------------

    @property
    def is_primary(self) -> bool:
        """True iff this is exactly the a-priori primary morphology (contract §2, §9)."""
        return (self.eye_placement == "anterior_arc"
                and self.interocular_ratio == PRIMARY_INTEROCULAR_RATIO
                and self.eye_fov_deg == PRIMARY_EYE_FOV_DEG
                and self.n_rays_per_eye == PRIMARY_N_RAYS_PER_EYE
                and abs(self.eye_axis_offset_deg - PRIMARY_AXIS_OFFSET_DEG) <= _ANGLE_TOL_DEG)

    # -- manifest fields (contract §10) -------------------------------------------------

    def manifest_fields(self) -> Dict[str, object]:
        """Deterministic body/sensor fields for the morphology manifest (contract §10).

        Records the primary parameters, every derived value, and the perception constants.
        This dict is what ``manifest.build_morphology_manifest`` hashes; any change to a
        morphology field changes its content and therefore the hash (contract §12,
        Provenance). Body/sensor fields only — no experiment schema.
        """
        left_fov = self.eye_fov_interval_deg("left")
        right_fov = self.eye_fov_interval_deg("right")
        overlap = self.binocular_overlap_interval_deg()
        periphery = self.monocular_periphery_intervals_deg()
        eyes = self.eyes()
        return {
            # primary parameters (contract §2)
            "body_shape": "disc",
            "diameter": float(self.diameter),
            "interocular_ratio": float(self.interocular_ratio),
            "eye_placement": self.eye_placement,
            "eye_axis_mode": self.eye_axis_mode,
            "eye_fov_deg": float(self.eye_fov_deg),
            "n_rays_per_eye": int(self.n_rays_per_eye),
            "sampling": "bin_center",
            "synchronization": "simultaneous",
            "signal": "first_surface_metric_distance",
            "left_right_order": ["left", "right"],
            # shared perception constants (contract §7)
            "max_range": float(self.max_range),
            "no_hit_value": float(self.no_hit_value),
            # derived scalars (contract §5, §6)
            "radius": float(self.radius),
            "interocular_distance": float(self.interocular_distance),
            "lateral_eye_offset": float(self.lateral_offset),
            "forward_eye_offset": float(self.forward_offset),
            "eye_axis_offset_deg": float(self.eye_axis_offset_deg),
            "anchor_angle_deg": float(math.degrees(self.anchor_angle_rad)),
            # body-frame eye specs, canonical (left, right) order (contract §5)
            "eyes": [
                {"name": e.name, "forward": float(e.forward), "lateral": float(e.lateral),
                 "axis_offset_deg": float(e.axis_offset_deg)}
                for e in eyes
            ],
            # sampling resolution + v0.1 parity (contract §7)
            "ray_resolution_deg": float(self.ray_resolution_deg),
            "v0_1_ray_resolution_deg": float(V0_1_RAY_RESOLUTION_DEG),
            "ray_resolution_deviation_from_v0_1": float(
                self.ray_resolution_deviation_from_v0_1),
            # FOV / overlap / periphery intervals, heading-relative degrees (contract §6)
            "eye_fov_interval_deg": {"left": list(left_fov), "right": list(right_fov)},
            "panorama_interval_deg": list(self.panorama_interval_deg()),
            "binocular_overlap_interval_deg": (list(overlap) if overlap is not None
                                               else None),
            "monocular_periphery_intervals_deg": {
                k: (list(v) if v is not None else None) for k, v in periphery.items()},
        }


# The a-priori primary morphology, ready to import (contract §2, §9).
PRIMARY_MORPHOLOGY = MorphologyConfig()


__all__ = [
    "DEFAULT_DIAMETER", "DEFAULT_INTEROCULAR_RATIO", "DEFAULT_EYE_FOV_DEG",
    "DEFAULT_N_RAYS_PER_EYE", "DEFAULT_MAX_RANGE",
    "PRIMARY_INTEROCULAR_RATIO", "PRIMARY_EYE_FOV_DEG", "PRIMARY_N_RAYS_PER_EYE",
    "PRIMARY_AXIS_OFFSET_DEG", "V0_1_FOV_DEG", "V0_1_N_RAYS", "V0_1_RAY_RESOLUTION_DEG",
    "EYE_PLACEMENTS", "parity_matched_ray_count",
    "EyeSpec", "MorphologyConfig", "PRIMARY_MORPHOLOGY",
]
