"""Shared static surface geometry for Seed World Model v0.2 (Stage A).

GEOMETRY ONLY — produces *numbers*: obstacle polygons, the bounded world box, and the
low-level ray/segment and point/segment math that both the eyes (raycasting) and the body
(disc collision) cast against. No DINOv2, no latents, no learning, no moving objects.

This is the single shared surface representation the contract refers to (§5, §7): the four
world-boundary walls plus every solid object edge, unified into one set of segments and
treated identically. The agent's own body disc is deliberately NOT part of this geometry —
it is never a surface for the agent's own eyes (contract §12, Physical validity).

Conventions (inherited from v0.1, contract §3):
  * World coordinates are 2-D; the world spans ``[0, width] x [0, height]``.
  * Heading ``0`` points along ``+x``; positive angles rotate counter-clockwise.
  * The rectangular boundary is a perceptible wall the agent can hit.

Self-contained: this module does not import the frozen v0.1 ``experiment/seed_world`` tree.
It re-implements the small geometry core v0.2 needs, matching v0.1's math so results stay
comparable, but keeping the two versions independent.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence, Tuple

import numpy as np

Point = Tuple[float, float]

# Numerical tolerance for treating a ray as parallel to a segment (no crossing).
_EPS: float = 1.0e-12


# ---------------------------------------------------------------------------
# Obstacles as closed polygons made of line segments.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Polygon:
    """A closed, opaque polygonal obstacle.

    Stored as an ordered ring of vertices; edges are consecutive pairs plus the closing
    edge (last -> first). ``kind`` is a DEBUG-ONLY label (e.g. "square", "triangle"); the
    agent never perceives it — eyes return distance only, and ``kind`` never enters the
    agent-facing numeric contract.
    """

    vertices: Tuple[Point, ...]
    kind: str = "polygon"

    def __post_init__(self) -> None:
        if len(self.vertices) < 3:
            raise ValueError("A polygon needs at least 3 vertices.")

    def segments(self) -> Tuple[Tuple[Point, Point], ...]:
        """Return the closed loop of edges as ``((ax, ay), (bx, by))`` pairs."""
        vs = self.vertices
        return tuple((vs[i], vs[(i + 1) % len(vs)]) for i in range(len(vs)))

    def contains_point(self, x: float, y: float) -> bool:
        """True if ``(x, y)`` is strictly inside this polygon (even-odd ray crossing)."""
        vs = self.vertices
        n = len(vs)
        inside = False
        j = n - 1
        for i in range(n):
            xi, yi = vs[i]
            xj, yj = vs[j]
            if (yi > y) != (yj > y):
                x_cross = (xj - xi) * (y - yi) / (yj - yi) + xi
                if x < x_cross:
                    inside = not inside
            j = i
        return inside


def square(center: Point, size: float, angle: float = 0.0, kind: str = "square") -> Polygon:
    """Axis-aligned (or rotated) square of side ``size`` centered at ``center``.

    ``angle`` (radians) rotates the square about its center, counter-clockwise.
    """
    cx, cy = center
    h = size / 2.0
    base = [(-h, -h), (h, -h), (h, h), (-h, h)]
    ca, sa = math.cos(angle), math.sin(angle)
    verts = tuple((cx + x * ca - y * sa, cy + x * sa + y * ca) for (x, y) in base)
    return Polygon(vertices=verts, kind=kind)


def triangle(vertices: Sequence[Point], kind: str = "triangle") -> Polygon:
    """Triangle from three explicit vertices."""
    if len(vertices) != 3:
        raise ValueError("triangle() expects exactly 3 vertices.")
    return Polygon(vertices=tuple(vertices), kind=kind)


def equilateral_triangle(center: Point, size: float, angle: float = 0.0,
                         kind: str = "triangle") -> Polygon:
    """Equilateral triangle with circumradius ``size``, pointing along ``angle``."""
    cx, cy = center
    verts = tuple(
        (cx + size * math.cos(angle + k * 2.0 * math.pi / 3.0),
         cy + size * math.sin(angle + k * 2.0 * math.pi / 3.0))
        for k in range(3)
    )
    return triangle(verts, kind=kind)


# ---------------------------------------------------------------------------
# World: bounded rectangle + static obstacles.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class World:
    """A closed rectangular plane ``[0, width] x [0, height]`` with static objects.

    The boundary is a perceptible wall (the agent cannot leave and rays hit it). Objects
    never move in Stage A; only the agent does. The agent's own body disc is not stored
    here and is never a surface for its own eyes.
    """

    width: float
    height: float
    objects: Tuple[Polygon, ...] = ()

    def __post_init__(self) -> None:
        if self.width <= 0 or self.height <= 0:
            raise ValueError("World width and height must be positive.")

    def wall_segments(self) -> Tuple[Tuple[Point, Point], ...]:
        """The four boundary walls as segments (counter-clockwise)."""
        w, h = self.width, self.height
        corners = [(0.0, 0.0), (w, 0.0), (w, h), (0.0, h)]
        return tuple((corners[i], corners[(i + 1) % 4]) for i in range(4))

    def all_segments(self) -> Tuple[Tuple[Point, Point], ...]:
        """Every surface a ray can hit: walls first, then all object edges."""
        segs = list(self.wall_segments())
        for obj in self.objects:
            segs.extend(obj.segments())
        return tuple(segs)

    def segment_array(self) -> np.ndarray:
        """Segments as an ``(M, 4)`` array ``[ax, ay, bx, by]`` for vectorized math."""
        segs = self.all_segments()
        arr = np.empty((len(segs), 4), dtype=float)
        for i, ((ax, ay), (bx, by)) in enumerate(segs):
            arr[i] = (ax, ay, bx, by)
        return arr

    def contains(self, x: float, y: float, margin: float = 0.0) -> bool:
        """True if ``(x, y)`` lies inside the world (optionally inset by ``margin``)."""
        return (margin <= x <= self.width - margin
                and margin <= y <= self.height - margin)

    def clamp(self, x: float, y: float, margin: float = 0.0) -> Point:
        """Clamp a point into the world so it cannot leave the plane."""
        return (min(max(x, margin), self.width - margin),
                min(max(y, margin), self.height - margin))

    def point_inside_any_object(self, x: float, y: float) -> bool:
        """True if ``(x, y)`` lies inside any static object polygon."""
        return any(obj.contains_point(x, y) for obj in self.objects)


# ---------------------------------------------------------------------------
# Ray / segment intersection core (shared by eyes and collision).
# ---------------------------------------------------------------------------

def cast_ray(ox: float, oy: float, dx: float, dy: float,
             seg: np.ndarray, max_range: float) -> float:
    """Distance from ``(ox, oy)`` along unit dir ``(dx, dy)`` to the nearest segment hit.

    ``seg`` is an ``(M, 4)`` array of ``[ax, ay, bx, by]``. Returns the distance to the
    closest valid intersection within ``max_range``, or ``inf`` if none.

    Ray:      ``P = O + t * D``, ``t >= 0`` (``D`` unit, so ``t`` is distance)
    Segment:  ``Q = A + u * E``, ``u in [0, 1]``, ``E = B - A``
    Solved via cross products: ``t = cross(W, E) / cross(D, E)``,
    ``u = cross(W, D) / cross(D, E)``, ``W = A - O``.
    """
    ax, ay = seg[:, 0], seg[:, 1]
    ex = seg[:, 2] - ax
    ey = seg[:, 3] - ay

    denom = dx * ey - dy * ex          # cross(D, E)
    wx = ax - ox
    wy = ay - oy

    safe = np.abs(denom) > _EPS
    denom_safe = np.where(safe, denom, 1.0)

    t = (wx * ey - wy * ex) / denom_safe
    u = (wx * dy - wy * dx) / denom_safe

    valid = safe & (t >= 0.0) & (t <= max_range) & (u >= 0.0) & (u <= 1.0)
    if not valid.any():
        return math.inf
    return float(t[valid].min())


def nearest_surface_hit(ox: float, oy: float, dx: float, dy: float,
                        seg: np.ndarray, max_dist: float) -> Tuple[float, int]:
    """Nearest segment crossed by the ray, returning ``(distance, segment_index)``.

    Same ray/segment solve as :func:`cast_ray`, but also returns the *index* of the hit
    segment (so a caller can read its tangent), or ``(inf, -1)`` if nothing is crossed.
    Rays parallel to a segment (``denom ~ 0``) do not count as hits — which lets a body
    slide ALONG a surface it is already touching without spuriously re-colliding with it.
    """
    ax, ay = seg[:, 0], seg[:, 1]
    ex = seg[:, 2] - ax
    ey = seg[:, 3] - ay

    denom = dx * ey - dy * ex
    wx = ax - ox
    wy = ay - oy

    safe = np.abs(denom) > _EPS
    denom_safe = np.where(safe, denom, 1.0)

    t = (wx * ey - wy * ex) / denom_safe
    u = (wx * dy - wy * dx) / denom_safe

    valid = safe & (t >= 0.0) & (t <= max_dist) & (u >= 0.0) & (u <= 1.0)
    if not valid.any():
        return (math.inf, -1)
    t_masked = np.where(valid, t, np.inf)
    idx = int(np.argmin(t_masked))
    return (float(t_masked[idx]), idx)


def point_segment_distances(px: float, py: float, seg: np.ndarray) -> np.ndarray:
    """Euclidean distance from point ``(px, py)`` to each segment (clamped to the ends).

    Vectorized over the ``(M, 4)`` segment array. Used by disc collision to measure the
    body-center clearance to every solid surface (contract §4: the minimum distance from
    the center to every surface must be at least ``r + eps``).
    """
    ax, ay = seg[:, 0], seg[:, 1]
    bx, by = seg[:, 2], seg[:, 3]
    ex, ey = bx - ax, by - ay
    len2 = ex * ex + ey * ey
    # Projection parameter of the point onto each (infinite) edge line, clamped to [0, 1].
    safe = len2 > _EPS
    len2_safe = np.where(safe, len2, 1.0)
    s = ((px - ax) * ex + (py - ay) * ey) / len2_safe
    s = np.clip(np.where(safe, s, 0.0), 0.0, 1.0)
    cx = ax + s * ex
    cy = ay + s * ey
    return np.hypot(px - cx, py - cy)


__all__ = [
    "Point",
    "Polygon", "square", "triangle", "equilateral_triangle",
    "World",
    "cast_ray", "nearest_surface_hit", "point_segment_distances",
]
