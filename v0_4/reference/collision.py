"""Disc collision for the v0.2 physical body (contract §4).

The v0.2 agent occupies a closed disc ``B(p, r)``, ``r = D/2``. ``D`` is a REAL physical
and collision parameter — not a virtual scale used only to place the eyes. Therefore:

  * spawn validation checks the FULL body, not only its center;
  * translation uses swept-disc collision detection;
  * collision response preserves tangential sliding, operating on the disc rather than a
    point-agent clearance approximation;
  * the numerical contact tolerance ``CONTACT_EPS`` is kept DISTINCT from the body radius.

Method (contract §4). The collision geometry is equivalent to moving a POINT through
configuration space after expanding every solid surface by ``r`` and insetting the outer
boundary by ``r``. This module implements that equivalent robustly: the disc center is
swept as a point that must never come closer than ``r`` to any surface. Contact is solved
against each surface's *capsule* of radius ``R = r + CONTACT_EPS`` (two parallel offset
lines plus endpoint circles), so the disc stops a fixed tiny ``CONTACT_EPS`` short of every
wall, edge, vertex, and corner. Sliding uses the correct tangent for the contact feature —
the edge direction for a side contact, the circle tangent for a vertex/corner contact — so
the swept disc slides along surfaces and around corners without ever penetrating them.

The agent's own body disc is never part of :class:`~seed_model.geometry.World`, so it is
never a surface for its own eyes (contract §12, Physical validity) — that invariant is
structural, enforced by the geometry, not by this module.
"""

from __future__ import annotations

import math
from typing import Optional, Tuple

import numpy as np

from v0_4.reference.geometry import Point, World, point_segment_distances
from v0_4.reference.morphology import MorphologyConfig
from v0_4.reference.pose import BodyPose

# Numerical contact tolerance (world units): how far BEYOND the body radius the disc is
# kept from every surface. A tiny guard so the disc never lands exactly on a surface
# (ambiguous under float rounding), NOT a substitute for the body radius (contract §4).
CONTACT_EPS: float = 1.0e-6

# Bounded slide iterations (a concave trap can never loop forever). On exhaustion the last
# valid position is kept — an unchecked move is never applied (mirrors v0.1 slide_move).
_MAX_SLIDE_ITERS: int = 8

_EPS: float = 1.0e-12

# A contact whose entry ``t`` is within this much BEHIND the current center counts as a
# resting (t=0) contact — the disc is already at that surface's standoff. Without it, a disc
# resting exactly on a wall's capsule boundary (a hair inside, from a previous move) reads
# the wall's entry root as slightly negative and would penetrate it on the next slide.
_REST_T_TOL: float = 1.0e-6

# The motion must have a component INTO a surface (its dot with the outward normal must be
# more negative than this) for that surface to block. Moving along or away from a surface is
# never a blocking contact — which is what lets the disc slide, and leave a resting contact.
_INTO_TOL: float = 1.0e-12


# ---------------------------------------------------------------------------
# Static validity: does the WHOLE disc fit? (contract §4, spawn validation)
# ---------------------------------------------------------------------------

def min_surface_clearance(world: World, cx: float, cy: float) -> float:
    """Minimum distance from the body center ``(cx, cy)`` to any solid surface.

    Covers the four boundary walls AND every object edge (one unified surface set). The
    full disc of radius ``r`` is clear of every surface iff this clearance is at least
    ``r + CONTACT_EPS``.
    """
    seg = world.segment_array()
    if seg.shape[0] == 0:
        return math.inf
    return float(point_segment_distances(cx, cy, seg).min())


def is_valid_center(world: World, cx: float, cy: float, radius: float,
                    eps: float = CONTACT_EPS) -> bool:
    """True iff a disc of ``radius`` centered at ``(cx, cy)`` is a valid placement.

    The complete disc must lie inside the world and outside every solid object. This holds
    iff the center is inside the plane, outside every object interior, and at least
    ``radius + eps`` from every surface (walls included). A center that is admissible as a
    point but whose body intersects a surface is rejected — contact tolerance is NOT a
    substitute for the body radius (contract §4, §12).
    """
    if not world.contains(cx, cy):
        return False
    if world.point_inside_any_object(cx, cy):
        return False
    return min_surface_clearance(world, cx, cy) >= radius + eps


def is_valid_pose(world: World, pose: BodyPose, morphology: MorphologyConfig,
                  eps: float = CONTACT_EPS) -> bool:
    """Full-body validity of a :class:`BodyPose` given the body radius from morphology."""
    return is_valid_center(world, pose.x, pose.y, morphology.radius, eps)


# ---------------------------------------------------------------------------
# Swept-disc contact against one surface capsule.
# ---------------------------------------------------------------------------

def _ray_segment_t(px: float, py: float, dx: float, dy: float,
                   ax: float, ay: float, bx: float, by: float,
                   max_dist: float) -> Optional[float]:
    """``t`` where ray ``(px,py)+t(dx,dy)`` meets segment AB, or ``None``.

    Accepts ``t`` slightly negative (within ``_REST_T_TOL``) so a center resting exactly on
    the offset line is still reported (as a near-zero contact); the caller clamps to ``0``.
    """
    ex, ey = bx - ax, by - ay
    denom = dx * ey - dy * ex
    if abs(denom) <= _EPS:
        return None
    wx, wy = ax - px, ay - py
    t = (wx * ey - wy * ex) / denom
    u = (wx * dy - wy * dx) / denom
    if -_REST_T_TOL <= t <= max_dist and 0.0 <= u <= 1.0:
        return t
    return None


def _circle_entry_t(px: float, py: float, dx: float, dy: float,
                    cx: float, cy: float, R: float, max_dist: float) -> Optional[float]:
    """Entry ``t`` where the ray reaches distance ``R`` of C, or ``None``.

    Accepts ``t`` slightly negative (within ``_REST_T_TOL``) for a resting cap contact.
    """
    fx, fy = px - cx, py - cy
    b = 2.0 * (dx * fx + dy * fy)
    c = fx * fx + fy * fy - R * R
    disc = b * b - 4.0 * c            # a = 1 (D is unit)
    if disc < 0.0:
        return None
    sq = math.sqrt(disc)
    t = (-b - sq) / 2.0               # entering root (nearer)
    if -_REST_T_TOL <= t <= max_dist:
        return t
    return None


def _capsule_contact(px: float, py: float, dx: float, dy: float,
                     seg_row: np.ndarray, R: float, max_dist: float
                     ) -> Optional[Tuple[float, Point]]:
    """Earliest BLOCKING contact of the swept center with one surface's radius-``R`` capsule.

    Returns ``(t, normal_unit)`` — the (clamped, non-negative) distance to first contact and
    the OUTWARD unit normal there (surface -> center) — or ``None`` if the center does not
    reach distance ``R`` of segment AB while moving INTO it within ``max_dist``.

    The capsule is the set of points at distance ``R`` from segment AB: two parallel offset
    lines (normal = the edge normal on the center's side) plus endpoint circles (normal =
    the vertex->center radius). A feature blocks only when the motion has a component INTO it
    (``d · normal < 0``); moving along or away from a surface never blocks. The caller slides
    by removing only the into-surface component, so a side contact slides along a wall and a
    vertex contact slides around a convex corner — and neither the sweep nor a resting
    contact can ever push the center INTO a surface, even at a concave world corner.
    """
    ax, ay, bx, by = float(seg_row[0]), float(seg_row[1]), float(seg_row[2]), float(seg_row[3])
    ex, ey = bx - ax, by - ay
    elen = math.hypot(ex, ey)

    best_t = math.inf
    best_normal: Optional[Point] = None

    if elen > _EPS:
        ux, uy = ex / elen, ey / elen          # edge unit direction
        nx, ny = -uy, ux                        # edge unit normal
        # Two offset side segments, parallel to AB at +/- R along the normal.
        for sgn in (1.0, -1.0):
            onx, ony = sgn * nx, sgn * ny       # outward normal: surface -> center
            if dx * onx + dy * ony >= -_INTO_TOL:
                continue                        # not moving into this side
            oax, oay = ax + sgn * R * nx, ay + sgn * R * ny
            obx, oby = bx + sgn * R * nx, by + sgn * R * ny
            t = _ray_segment_t(px, py, dx, dy, oax, oay, obx, oby, max_dist)
            if t is None:
                continue
            tc = t if t > 0.0 else 0.0
            if tc < best_t:
                best_t = tc
                best_normal = (onx, ony)

    # Endpoint circles (caps). Valid only where the contact point lies beyond the endpoint
    # (its projection onto the edge is outside [0, 1]) so caps never shadow the sides.
    for (cxp, cyp, cap) in ((ax, ay, "A"), (bx, by, "B")):
        t = _circle_entry_t(px, py, dx, dy, cxp, cyp, R, max_dist)
        if t is None:
            continue
        tc = t if t > 0.0 else 0.0
        if tc >= best_t:
            continue
        qx, qy = px + tc * dx, py + tc * dy
        if elen > _EPS:
            proj = ((qx - ax) * ex + (qy - ay) * ey) / (elen * elen)
            if cap == "A" and proj > 0.0:
                continue
            if cap == "B" and proj < 1.0:
                continue
        # Outward normal at the cap contact: the vertex -> contact radius direction.
        rrx, rry = qx - cxp, qy - cyp
        rlen = math.hypot(rrx, rry)
        if rlen <= _EPS:
            continue
        onx, ony = rrx / rlen, rry / rlen
        if dx * onx + dy * ony >= -_INTO_TOL:
            continue                            # not moving into this cap
        best_t = tc
        best_normal = (onx, ony)

    if best_normal is None:
        return None
    return (best_t, best_normal)


def _first_contact(px: float, py: float, dx: float, dy: float,
                   seg: np.ndarray, R: float, max_dist: float
                   ) -> Optional[Tuple[float, Point]]:
    """Earliest capsule contact over all surfaces: ``(t, outward_normal_unit)`` or ``None``."""
    best_t = math.inf
    best_normal: Optional[Point] = None
    for i in range(seg.shape[0]):
        hit = _capsule_contact(px, py, dx, dy, seg[i], R, max_dist)
        if hit is not None and hit[0] < best_t:
            best_t, best_normal = hit
    if best_normal is None:
        return None
    return (best_t, best_normal)


# ---------------------------------------------------------------------------
# Swept-disc translation with tangential sliding (contract §4).
# ---------------------------------------------------------------------------

def swept_disc_move(world: World, cx: float, cy: float, mx: float, my: float,
                    radius: float, *, eps: float = CONTACT_EPS,
                    max_iters: int = _MAX_SLIDE_ITERS) -> Point:
    """Move a disc center by ``(mx, my)`` through ``world``, colliding-and-sliding.

    The disc of ``radius`` is swept as a point that must never come within ``radius`` of a
    surface; it stops ``eps`` beyond the radius (standoff ``R = radius + eps``) and slides
    the residual motion along the contact by removing only its into-surface (normal)
    component, re-checking for a further contact (e.g. sliding into a corner) up to
    ``max_iters``. Removing the normal component can never push the center INTO a surface,
    so sliding is safe even where two walls meet a concave corner. Returns the final valid
    center; the whole disc is guaranteed inside the world and outside every object.
    """
    R = radius + eps
    seg = world.segment_array()

    px, py = float(cx), float(cy)
    rx, ry = float(mx), float(my)

    for _ in range(max_iters):
        rlen = math.hypot(rx, ry)
        if rlen <= _EPS:
            break
        dx, dy = rx / rlen, ry / rlen

        contact = _first_contact(px, py, dx, dy, seg, R, rlen)
        if contact is None:                    # clear path: take the whole residual
            px += rx
            py += ry
            break

        t_contact, (nx, ny) = contact
        # Advance to the contact (center reaches distance R from the surface -> still valid).
        advance = t_contact
        if advance < 0.0:
            advance = 0.0
        px += dx * advance
        py += dy * advance

        # Slide: keep the unconsumed motion but remove its component INTO the surface (along
        # the outward normal). What remains is tangential to the contact, so the center can
        # never be driven closer than R to this surface.
        residual = rlen - advance
        vx, vy = dx * residual, dy * residual
        dot_n = vx * nx + vy * ny
        rx, ry = vx - dot_n * nx, vy - dot_n * ny
        # loop: the projected slide is re-cast for a second contact (corner)

    # Hard invariant (contract §4): the full disc ends inside the world and outside every
    # object. Clearance must be at least the radius (the standoff keeps it a hair more).
    assert world.contains(px, py), f"disc slide left the world: ({px}, {py})"
    assert not world.point_inside_any_object(px, py), \
        f"disc slide ended with center inside an object: ({px}, {py})"
    assert min_surface_clearance(world, px, py) >= radius - 1.0e-6, \
        f"disc slide penetrated a surface: clearance < radius at ({px}, {py})"
    return (px, py)


def swept_translate(world: World, pose: BodyPose, dx: float, dy: float,
                    morphology: MorphologyConfig, *, eps: float = CONTACT_EPS,
                    max_iters: int = _MAX_SLIDE_ITERS) -> BodyPose:
    """Translate a body by ``(dx, dy)`` with swept-disc collision + sliding; new pose.

    Heading is unchanged (the body is a rigid circular disc; rotation is a separate,
    region-preserving operation). The returned center is full-body valid.
    """
    nx, ny = swept_disc_move(world, pose.x, pose.y, dx, dy, morphology.radius,
                             eps=eps, max_iters=max_iters)
    return BodyPose(x=nx, y=ny, heading=pose.heading)


def swept_forward(world: World, pose: BodyPose, distance: float,
                  morphology: MorphologyConfig, *, eps: float = CONTACT_EPS,
                  max_iters: int = _MAX_SLIDE_ITERS) -> BodyPose:
    """Move the body ``distance`` along its heading with swept-disc collision + sliding."""
    hx, hy = pose.h
    return swept_translate(world, pose, hx * distance, hy * distance, morphology,
                           eps=eps, max_iters=max_iters)


__all__ = [
    "CONTACT_EPS",
    "min_surface_clearance", "is_valid_center", "is_valid_pose",
    "swept_disc_move", "swept_translate", "swept_forward",
]
