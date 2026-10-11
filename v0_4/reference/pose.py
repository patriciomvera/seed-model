"""Body pose: transform body-fixed eye geometry into world coordinates (v0.2).

Contract §3, §5, §6. The body is a rigid unit: a center ``p = (x, y)`` and a heading
``theta``. The two eyes are rigidly attached to the anterior arc; turning the body turns
its eyes and their visual axes together. This module is the ONE place that maps the
body-frame :class:`~seed_model.morphology.EyeSpec`s (produced by the authoritative
``MorphologyConfig``) into world eye origins and world visual-axis angles.

Body-fixed unit vectors (contract §3):

    h = (cos θ, sin θ)      # anatomical front
    l = (-sin θ, cos θ)     # anatomical left

A body-frame eye at forward ``f`` and lateral ``s`` maps to the world origin
``p + f·h + s·l``; its visual axis at body-relative offset ``φ`` maps to the world angle
``θ + φ``. No morphology is re-derived here — it is read from the config.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import Tuple

from v0_4.reference.geometry import Point
from v0_4.reference.morphology import EyeSpec, MorphologyConfig


@dataclass(frozen=True)
class WorldEye:
    """One eye placed in the world: origin, visual-axis angle, and its name/order.

    ``origin`` is the world position the eye casts from; ``axis_angle`` is the absolute
    world angle (radians, +x = 0, CCW +) of the eye's visual axis. ``name`` is "left" or
    "right"; the ``(left, right)`` order is fixed by the morphology and carried through.
    """

    name: str
    origin: Point
    axis_angle: float


@dataclass(frozen=True)
class BodyPose:
    """The rigid body's world pose: center ``(x, y)`` and ``heading`` (radians).

    Movement helpers return NEW poses (immutable). Kinematics here are world-UNAWARE
    (pure translation/rotation of the rigid body); collision-aware locomotion lives in
    ``collision`` and operates on the full disc.
    """

    x: float
    y: float
    heading: float = 0.0

    @property
    def center(self) -> Point:
        return (self.x, self.y)

    @property
    def h(self) -> Point:
        """Body-front unit vector h = (cos θ, sin θ) (contract §3)."""
        return (math.cos(self.heading), math.sin(self.heading))

    @property
    def left(self) -> Point:
        """Anatomical-left unit vector l = (-sin θ, cos θ) (contract §3)."""
        return (-math.sin(self.heading), math.cos(self.heading))

    def turned(self, delta: float) -> "BodyPose":
        """Rotate the body in place by ``delta`` radians (CCW +).

        The body is circular, so rotation in place does not change the occupied region
        (contract §4); it does rigidly rotate both eye origins and axes about the center.
        """
        return replace(self, heading=self.heading + delta)

    def translated(self, dx: float, dy: float) -> "BodyPose":
        """Translate the body center by ``(dx, dy)`` (world-unaware; no collision)."""
        return replace(self, x=self.x + dx, y=self.y + dy)

    # -- body-frame -> world mapping (contract §3, §5, §6) -----------------------------

    def place_eye(self, spec: EyeSpec) -> WorldEye:
        """Map one body-frame :class:`EyeSpec` to a world eye (origin + axis angle)."""
        hx, hy = self.h
        lx, ly = self.left
        ox = self.x + spec.forward * hx + spec.lateral * lx
        oy = self.y + spec.forward * hy + spec.lateral * ly
        return WorldEye(name=spec.name,
                        origin=(ox, oy),
                        axis_angle=self.heading + spec.axis_offset_rad)

    def eyes(self, morphology: MorphologyConfig) -> Tuple[WorldEye, WorldEye]:
        """Both eyes in world coordinates, in canonical (left, right) order.

        Reads the body-frame specs from the authoritative ``morphology`` and places each.
        Translating the body translates both origins identically; rotating rotates both
        origins and both axes rigidly about the center (contract §12, Geometry).
        """
        left_spec, right_spec = morphology.eyes()
        return (self.place_eye(left_spec), self.place_eye(right_spec))


__all__ = ["WorldEye", "BodyPose"]
