"""Static 2D world and first-person perception geometry (Seed World Model v0.1).

Flatland-inspired. A single agent lives *inside* a bounded, closed 2D plane. It
does NOT see shapes as shapes: it perceives a 1D horizon, a vector of distances
returned by casting rays across a forward field of view. Walls and objects are
indistinguishable except by the geometry of the distance profile — this
indistinguishability is deliberate and central to the hypothesis (see README /
PREREGISTRATION). No surface-type attribute is exposed in this version.

Scope of this module is GEOMETRY ONLY:
  - it produces *numbers* (a vector of N ray distances), nothing else;
  - no DINOv2, no neural nets, no latents, no image rendering, no thickness /
    opacity. Converting distances into anything richer is a later module's job.

The one debug renderer here is a top-down view for the *researcher*. It is never
what the agent perceives, and is clearly marked as such.

Conventions
-----------
- Coordinates: world units, origin at (0, 0), the world spans [0, width] x
  [0, height]. The rectangular boundary is a perceptible wall the agent can hit.
- Angles: radians, standard math convention — 0 points along +x, and positive
  angles rotate counter-clockwise. ``heading`` is the direction the agent faces.
- FOV is configured in *degrees* (default 100) because that is how it is
  reasoned about; it is converted to radians internally.
- Ray sampling: BIN-CENTER. The FOV is split into ``n_rays`` equal angular bins
  and one ray is cast through the center of each bin. This is symmetric about
  the heading and, for ``n_rays == 1``, casts a single ray exactly along the
  heading. The exact FOV edges (heading ± FOV/2) are never sampled.

The perceptual contract
-----------------------
``perceive()`` returns a :class:`Percept`. The frozen contract that will feed
the perception module and the JSONL replay log is a single vector:
``Percept.distances`` — shape ``(n_rays,)``, float, in world units, ordered from
the FOV's clockwise (right) edge to its counter-clockwise (left) edge. Rays that
hit nothing within ``max_range`` are filled with ``no_hit_value`` (by default
``max_range``). The auxiliary fields (``ray_angles``, ``hit_mask``,
``hit_points``) are for debugging/analysis and are NOT part of the numeric
contract.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from typing import Iterable, Iterator, Optional, Sequence, Tuple

import numpy as np

# ---------------------------------------------------------------------------
# Named defaults — every magic number lives here, all overridable.
# ---------------------------------------------------------------------------

DEFAULT_FOV_DEG: float = 100.0     # forward field of view, degrees
DEFAULT_N_RAYS: int = 64           # rays cast across the FOV
DEFAULT_MAX_RANGE: float = 1.0e3   # a ray sees nothing beyond this distance

# Numerical tolerance for treating a ray as parallel to a segment (no crossing).
_EPS: float = 1.0e-12

# Collision: how far *before* a surface the (point) agent is allowed to stop, in
# world units. This is a NUMERICAL guard, not a body radius: landing exactly on an
# edge makes both the raycast and the point-in-polygon test ambiguous under float
# rounding and can silently break the "never inside a polygon / never outside the
# world" invariant. Stopping a hair short keeps every step unambiguously valid.
_CONTACT_EPS: float = 1.0e-6

# Slide is iterative (advance -> project onto tangent -> re-check for a second
# contact, e.g. sliding into a corner). Bounded so a concave trap can never loop
# forever; on exhaustion we keep the last valid position (see ``slide_move``).
_MAX_SLIDE_ITERS: int = 8

Point = Tuple[float, float]


# ---------------------------------------------------------------------------
# Geometry: obstacles as closed polygons made of line segments.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Polygon:
    """A closed, opaque polygonal obstacle.

    Stored as an ordered ring of vertices; edges are the consecutive pairs plus
    the closing edge (last -> first). ``kind`` is a *debug-only* label (e.g.
    "square", "triangle"); the agent never perceives it — rays return distance
    only.
    """

    vertices: Tuple[Point, ...]
    kind: str = "polygon"

    def __post_init__(self) -> None:
        if len(self.vertices) < 3:
            raise ValueError("A polygon needs at least 3 vertices.")

    def segments(self) -> Tuple[Tuple[Point, Point], ...]:
        """Return the closed loop of edges as ((ax, ay), (bx, by)) pairs."""
        vs = self.vertices
        return tuple((vs[i], vs[(i + 1) % len(vs)]) for i in range(len(vs)))

    def contains_point(self, x: float, y: float) -> bool:
        """True if (x, y) is strictly inside this polygon (even-odd ray crossing).

        Used by the collision invariant (the agent must never END a step inside a
        polygon). A point exactly on an edge is ambiguous under floating point, but
        the collision solver always stops a contact-epsilon short of every edge, so
        the query is only ever made from clearly-outside points.
        """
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
    verts = tuple(
        (cx + x * ca - y * sa, cy + x * sa + y * ca) for (x, y) in base
    )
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
    """A closed rectangular plane [0, width] x [0, height] with static objects.

    The boundary is a perceptible wall (the agent cannot leave and rays hit it).
    Objects never move; only the agent does.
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

    def _segment_array(self) -> np.ndarray:
        """Segments as an (M, 4) array [ax, ay, bx, by] for vectorized casting."""
        segs = self.all_segments()
        arr = np.empty((len(segs), 4), dtype=float)
        for i, ((ax, ay), (bx, by)) in enumerate(segs):
            arr[i] = (ax, ay, bx, by)
        return arr

    def contains(self, x: float, y: float, margin: float = 0.0) -> bool:
        """True if (x, y) lies inside the world (optionally inset by ``margin``)."""
        return (margin <= x <= self.width - margin
                and margin <= y <= self.height - margin)

    def clamp(self, x: float, y: float, margin: float = 0.0) -> Point:
        """Clamp a point into the world so the agent cannot leave the plane."""
        return (min(max(x, margin), self.width - margin),
                min(max(y, margin), self.height - margin))

    def point_inside_any_object(self, x: float, y: float) -> bool:
        """True if (x, y) lies inside any static object polygon."""
        return any(obj.contains_point(x, y) for obj in self.objects)


# ---------------------------------------------------------------------------
# Agent: pose (position + heading). Perception config is separate (Sensor).
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Agent:
    """The agent's pose: position (x, y) and heading (radians, +x = 0, CCW).

    Movement helpers return NEW agents (immutable). Two flavors:

    - Pure pose kinematics, world-unaware: :meth:`turned` (rotate in place) and
      :meth:`moved_forward` (translate; optionally *clamp* to a world's outer box).
      These know nothing about interior objects.
    - Collision-aware locomotion, world-aware: :meth:`moved_forward_sliding`, which
      treats the world boundary AND every object edge as one set of solid surfaces
      and slides along them (see :func:`slide_move`). This is what the agent should
      use to move; the pure helpers remain for probes (e.g. finite-difference
      ego-motion) and for the boundary-only clamp guarantee.
    """

    x: float
    y: float
    heading: float = 0.0

    @property
    def position(self) -> Point:
        return (self.x, self.y)

    @property
    def direction(self) -> Point:
        """Unit vector the agent faces."""
        return (math.cos(self.heading), math.sin(self.heading))

    def turned(self, delta: float) -> "Agent":
        """Rotate in place by ``delta`` radians (CCW positive)."""
        return replace(self, heading=self.heading + delta)

    def moved_forward(self, distance: float, world: Optional[World] = None,
                      margin: float = 0.0) -> "Agent":
        """Translate ``distance`` along the heading; clamp to ``world`` if given.

        PURE POSE HELPER. With ``world=None`` this is the raw, unrestricted move.
        With a ``world`` it only clamps to the outer box (axis-aligned), so it
        passes straight through interior objects. For real locomotion that respects
        objects, use :meth:`moved_forward_sliding`.
        """
        dx, dy = self.direction
        nx, ny = self.x + dx * distance, self.y + dy * distance
        if world is not None:
            nx, ny = world.clamp(nx, ny, margin=margin)
        return replace(self, x=nx, y=ny)

    def moved_forward_sliding(self, distance: float, world: World, *,
                              clearance: float = _CONTACT_EPS,
                              max_iters: int = _MAX_SLIDE_ITERS) -> "Agent":
        """Translate ``distance`` along the heading with hard collision + slide.

        World-aware: the agent advances until it would cross a surface (the world
        boundary OR any object edge, treated identically), stops just before it,
        and slides the residual motion along that surface's tangent — re-checking
        for a further contact (e.g. sliding into a corner) up to ``max_iters``.

        ``clearance`` is how far before a surface the agent stops. It defaults to a
        tiny numerical contact epsilon (a true POINT agent, no body radius — the
        v0.1 assumption). A caller may raise it for a visible standoff; that is a
        directional stop distance, not a circular radius. See :func:`slide_move`.
        """
        dx, dy = self.direction
        nx, ny = slide_move(world, self.x, self.y, dx * distance, dy * distance,
                            clearance=clearance, max_iters=max_iters)
        return replace(self, x=nx, y=ny)


# ---------------------------------------------------------------------------
# Collision + slide: one system over the SAME geometry the raycast uses.
#
# Walls (the world box) and object polygon edges are unified into a single set of
# solid segments (``World.all_segments`` -- exactly what ``perceive`` casts against)
# and treated identically. The old "can't leave the plane" clamp becomes a special
# case: the four walls are just four more segments. The agent is a POINT (no body
# radius, v0.1) -- collision means "never cross an edge, never end inside a polygon."
# ---------------------------------------------------------------------------

def _nearest_surface_hit(ox: float, oy: float, dx: float, dy: float,
                         seg: np.ndarray, max_dist: float) -> Tuple[float, int]:
    """Nearest segment crossed by the ray (ox,oy)->+(dx,dy)*t within ``max_dist``.

    Same ray/segment solve as :func:`_cast_ray`, but returns BOTH the hit distance
    and the *index* of the hit segment (so the caller can read its tangent), or
    ``(inf, -1)`` if nothing is crossed. Rays parallel to a segment (denom ~ 0) do
    not count as hits -- which is exactly what lets the agent slide ALONG a surface
    it is already touching without spuriously re-colliding with it.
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

    valid = safe & (t >= 0.0) & (t <= max_dist) & (u >= 0.0) & (u <= 1.0)
    if not valid.any():
        return (math.inf, -1)
    t_masked = np.where(valid, t, np.inf)
    idx = int(np.argmin(t_masked))
    return (float(t_masked[idx]), idx)


def slide_move(world: World, x: float, y: float, mx: float, my: float, *,
               clearance: float = _CONTACT_EPS,
               max_iters: int = _MAX_SLIDE_ITERS) -> Point:
    """Move a point by (mx, my) through ``world``, colliding-and-sliding on contact.

    Geometry core behind :meth:`Agent.moved_forward_sliding`. Returns the final
    ``(x, y)``, guaranteed inside the world and outside every object polygon.

    Algorithm (collide-and-slide, bounded):
      1. Cast the residual motion as a ray against all surfaces.
      2. If nothing is crossed, apply the whole residual and stop.
      3. Otherwise advance up to ``clearance`` *before* the contact (never past it,
         never backward), then project the leftover motion onto the hit edge's
         TANGENT and loop to re-check that slide for a second contact.

    The current-x / current-y clamp of the old boundary logic is only the correct
    slide for axis-aligned surfaces; angled edges (triangles) need this genuine
    tangent projection, of which the axis clamp is a special case.

    Robustness:
      - ``clearance`` (>= a tiny floor) keeps the agent strictly off every surface,
        so it never lands exactly on an edge (ambiguous under float rounding).
      - Iterations are bounded by ``max_iters``. Every position reached is already
        valid (we only ever advance up to just-before-contact), so if the budget is
        exhausted (e.g. a concave corner) we simply keep that last valid position
        and drop the unresolved residual -- we NEVER apply an unchecked move.
      - Aiming exactly at a vertex has no unique tangent; we deterministically take
        the nearest edge's tangent, guarding every normalization against divide-by-
        zero (zero-length residual or degenerate edge -> stop).
    """
    eps = max(float(clearance), _CONTACT_EPS)
    seg = world._segment_array()

    px, py = float(x), float(y)
    rx, ry = float(mx), float(my)

    for _ in range(max_iters):
        rlen = math.hypot(rx, ry)
        if rlen <= _EPS:                       # nothing left to move
            break
        dx, dy = rx / rlen, ry / rlen

        dist, idx = _nearest_surface_hit(px, py, dx, dy, seg, rlen)
        if math.isinf(dist):                   # clear path: take the whole residual
            px += rx
            py += ry
            break

        # Advance up to `eps` before the contact point (never past, never backward).
        advance = dist - eps
        if advance < 0.0:
            advance = 0.0
        px += dx * advance
        py += dy * advance

        # Project the UNCONSUMED motion onto the hit edge's tangent (the slide).
        ax, ay, bx, by = seg[idx]
        elx, ely = bx - ax, by - ay
        elen = math.hypot(elx, ely)
        if elen <= _EPS:                       # degenerate edge: no tangent -> stop
            break
        tx, ty = elx / elen, ely / elen
        residual = rlen - advance              # >= 0
        along = (dx * tx + dy * ty) * residual  # signed tangential component
        rx, ry = along * tx, along * ty
        # loop: the projected slide is re-cast for a second contact (corner)

    # Hard invariants — the guarantee that makes the instrument clean. Every step
    # ends inside the world and outside every object polygon.
    assert world.contains(px, py), f"slide left the world: ({px}, {py})"
    assert not world.point_inside_any_object(px, py), \
        f"slide ended inside an object: ({px}, {py})"
    return (px, py)


# ---------------------------------------------------------------------------
# Sensor: the perception configuration (FOV, ray count, range, sentinel).
# ---------------------------------------------------------------------------

@dataclass
class Sensor:
    """Forward-facing raycasting sensor configuration.

    Parameters
    ----------
    fov_deg:
        Total forward field of view, in degrees. Default 100.
    n_rays:
        Number of rays cast across the FOV (bin-center sampling). Default 64.
    max_range:
        A ray sees nothing beyond this distance (world units).
    no_hit_value:
        Value written into the distance vector for a ray that hits nothing
        within ``max_range``. Defaults to ``max_range`` (finite, net-friendly).
        In a closed world every ray eventually hits a wall, so this only occurs
        when ``max_range`` is smaller than the world; it is handled cleanly
        regardless.
    """

    fov_deg: float = DEFAULT_FOV_DEG
    n_rays: int = DEFAULT_N_RAYS
    max_range: float = DEFAULT_MAX_RANGE
    no_hit_value: Optional[float] = None

    def __post_init__(self) -> None:
        if self.n_rays < 1:
            raise ValueError("n_rays must be >= 1.")
        if not (0.0 < self.fov_deg <= 360.0):
            raise ValueError("fov_deg must be in (0, 360].")
        if self.max_range <= 0:
            raise ValueError("max_range must be positive.")
        if self.no_hit_value is None:
            self.no_hit_value = self.max_range

    @property
    def fov(self) -> float:
        """Field of view in radians."""
        return math.radians(self.fov_deg)

    def ray_offsets(self) -> np.ndarray:
        """Ray angles relative to the heading, bin-center sampled.

        For ``n_rays`` bins spanning ``[-fov/2, +fov/2]``, ray ``i`` sits at the
        center of bin ``i``: ``-fov/2 + (i + 0.5) * fov / n_rays``. Ordered from
        the right (clockwise, negative) edge to the left (counter-clockwise,
        positive) edge. For ``n_rays == 1`` this is exactly ``[0.0]``.
        """
        fov = self.fov
        i = np.arange(self.n_rays, dtype=float)
        return -fov / 2.0 + (i + 0.5) * (fov / self.n_rays)


DEFAULT_SENSOR = Sensor()


# ---------------------------------------------------------------------------
# Percept: the structured perceptual output.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Percept:
    """First-person perceptual output — a 1D horizon of distances.

    Attributes
    ----------
    distances:
        THE CONTRACT. Shape ``(n_rays,)``, float, world units, ordered right
        (clockwise) edge -> left (counter-clockwise) edge of the FOV. Rays with
        no hit within range hold ``no_hit_value``. This is the only field that
        will be logged / fed downstream.
    ray_angles:
        Auxiliary. Absolute world angles (radians) of each ray.
    hit_mask:
        Auxiliary/debug. ``True`` where a real surface was struck within range.
        Lets downstream distinguish a genuine hit at ``max_range`` from a clip,
        without complicating the numeric contract.
    hit_points:
        Auxiliary/debug. Shape ``(n_rays, 2)`` end points of each ray (the hit
        location, or the ray tip at ``max_range`` when nothing was hit). Used by
        the debug renderer only.
    """

    distances: np.ndarray
    ray_angles: np.ndarray
    hit_mask: np.ndarray
    hit_points: np.ndarray

    def __len__(self) -> int:
        return int(self.distances.shape[0])


# ---------------------------------------------------------------------------
# Core raycasting.
# ---------------------------------------------------------------------------

def _cast_ray(ox: float, oy: float, dx: float, dy: float,
              seg: np.ndarray, max_range: float) -> float:
    """Distance from (ox, oy) along unit dir (dx, dy) to the nearest segment hit.

    ``seg`` is an (M, 4) array of [ax, ay, bx, by]. Returns the distance to the
    closest valid intersection within ``max_range``, or ``inf`` if none.

    Ray:      P = O + t * D,  t >= 0   (D unit, so t is distance)
    Segment:  Q = A + u * E,  u in [0, 1],  E = B - A
    Solve via cross products:
        t = cross(W, E) / cross(D, E),  u = cross(W, D) / cross(D, E),  W = A - O
    """
    ax, ay = seg[:, 0], seg[:, 1]
    ex = seg[:, 2] - ax
    ey = seg[:, 3] - ay

    denom = dx * ey - dy * ex          # cross(D, E)
    wx = ax - ox
    wy = ay - oy

    # Guard against division by ~0 (ray parallel to segment).
    safe = np.abs(denom) > _EPS
    denom_safe = np.where(safe, denom, 1.0)

    t = (wx * ey - wy * ex) / denom_safe   # cross(W, E) / denom
    u = (wx * dy - wy * dx) / denom_safe   # cross(W, D) / denom

    valid = safe & (t >= 0.0) & (t <= max_range) & (u >= 0.0) & (u <= 1.0)
    if not valid.any():
        return math.inf
    return float(t[valid].min())


def perceive(world: World, agent: Agent, sensor: Sensor = DEFAULT_SENSOR) -> Percept:
    """Cast the sensor's rays into the world and return the horizon of distances.

    Each ray returns ONLY the distance to the first surface it hits (wall or
    object, indistinguishably). Nothing else about the surface is exposed.
    """
    offsets = sensor.ray_offsets()
    ray_angles = agent.heading + offsets
    seg = world._segment_array()
    max_range = sensor.max_range
    no_hit = float(sensor.no_hit_value)  # resolved in Sensor.__post_init__

    n = sensor.n_rays
    distances = np.empty(n, dtype=float)
    hit_mask = np.empty(n, dtype=bool)
    hit_points = np.empty((n, 2), dtype=float)

    ox, oy = agent.x, agent.y
    cos_a = np.cos(ray_angles)
    sin_a = np.sin(ray_angles)

    for i in range(n):
        dx, dy = float(cos_a[i]), float(sin_a[i])
        dist = _cast_ray(ox, oy, dx, dy, seg, max_range)
        if math.isinf(dist):
            distances[i] = no_hit
            hit_mask[i] = False
            hit_points[i] = (ox + dx * max_range, oy + dy * max_range)
        else:
            distances[i] = dist
            hit_mask[i] = True
            hit_points[i] = (ox + dx * dist, oy + dy * dist)

    return Percept(
        distances=distances,
        ray_angles=ray_angles,
        hit_mask=hit_mask,
        hit_points=hit_points,
    )


# ---------------------------------------------------------------------------
# INVESTIGATOR-ONLY god's-eye labeling — NOT part of the perceptual contract.
#
# This function exposes which ENTITY each ray's nearest hit belongs to. That is
# god's-eye truth used ONLY by the analysis-side diagnostics (transition labeling
# in seed_world.diagnostics). It is DELIBERATELY kept out of ``perceive`` /
# ``Percept``: the agent perceives distances only (SCHEMA §1.1) and has no notion
# of "object-2". The investigator/agent boundary (INSTINCT.md) is enforced here
# STRUCTURALLY, not merely documented:
#   * ``perceive`` above does not call this and ``Percept`` has no entity field, so
#     entity identity cannot reach the agent through the frozen contract;
#   * the perception pipeline (perception.py) reads only ``Percept.distances`` and
#     never imports this symbol.
# Entity identity MUST NOT be wired into the percept or any policy. A leak-guard
# test asserts this boundary directly.
# ---------------------------------------------------------------------------

WALL_ENTITY_ID: int = -1   # the outer boundary is ONE entity (all four walls); a
                           # ray with no hit within range maps here too (in a closed
                           # world every ray hits the boundary).


def raycast_entity_ids(world: World, agent: Agent,
                       sensor: Sensor = DEFAULT_SENSOR) -> np.ndarray:
    """Per-ray entity id of the nearest hit (INVESTIGATOR-ONLY; see module note).

    Returns an integer array shape ``(n_rays,)`` in the SAME ray ordering as
    :func:`perceive`'s ``distances`` (right/CW -> left/CCW):

        ``WALL_ENTITY_ID`` (= -1)  the outer boundary / background — ALL FOUR walls
                                   are treated as ONE entity, and a ray that hits
                                   nothing within range maps here too;
        ``k >= 0``                 interior object ``world.objects[k]``.

    Geometry only; no encoder, no embedding. NOT surfaced through the percept —
    this is analysis-side god's-eye truth for transition labeling. Uses the same
    ray/segment solve as :func:`perceive` (:func:`_nearest_surface_hit` shares
    ``_cast_ray``'s intersection test), so the entity of ray ``i`` is exactly the
    surface that produced ``perceive(...).distances[i]``.
    """
    seg = world._segment_array()
    # all_segments() lays out the four boundary walls first (one shared entity),
    # then each object's edges in order — so segment rows map to entities directly.
    seg_entity = np.full(seg.shape[0], WALL_ENTITY_ID, dtype=int)
    pos = 4  # wall_segments() always contributes exactly four boundary segments
    for k, obj in enumerate(world.objects):
        m = len(obj.segments())
        seg_entity[pos:pos + m] = k
        pos += m

    offsets = sensor.ray_offsets()
    ray_angles = agent.heading + offsets
    cos_a = np.cos(ray_angles)
    sin_a = np.sin(ray_angles)
    ox, oy = agent.x, agent.y

    ids = np.empty(sensor.n_rays, dtype=int)
    for i in range(sensor.n_rays):
        _, idx = _nearest_surface_hit(ox, oy, float(cos_a[i]), float(sin_a[i]),
                                      seg, sensor.max_range)
        ids[i] = WALL_ENTITY_ID if idx < 0 else int(seg_entity[idx])
    return ids


# ---------------------------------------------------------------------------
# Scene / layout: the unit at which train/eval splits are made.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Scene:
    """A named layout: a world, an agent spawn pose, and a split tag.

    Held-out evaluation happens at the SCENE-LAYOUT level (see PREREGISTRATION):
    some scenes are reserved for evaluation and never seen in training. The
    ``split`` tag ("train" | "eval") carries that reservation with the layout.
    """

    name: str
    world: World
    agent_start: Agent
    split: str = "train"

    def __post_init__(self) -> None:
        if self.split not in ("train", "eval"):
            raise ValueError("split must be 'train' or 'eval'.")

    def spawn_agent(self) -> Agent:
        """Return a fresh agent at the scene's start pose."""
        return self.agent_start

    def perceive(self, agent: Optional[Agent] = None,
                 sensor: Sensor = DEFAULT_SENSOR) -> Percept:
        """Convenience: perceive from ``agent`` (or the spawn pose) in this scene."""
        return perceive(self.world, agent or self.agent_start, sensor)


# A single minimal demo scene, for the debug view and quick manual checks.
# NOT a curated train/eval set — that registry is authored in a later step.
DEMO_SCENE = Scene(
    name="demo",
    world=World(
        width=20.0,
        height=20.0,
        objects=(
            square(center=(14.0, 10.0), size=3.0, kind="square"),
            equilateral_triangle(center=(8.0, 14.0), size=2.5,
                                 angle=math.radians(90.0), kind="triangle"),
        ),
    ),
    agent_start=Agent(x=6.0, y=8.0, heading=math.radians(20.0)),
    split="train",
)


# ---------------------------------------------------------------------------
# DEBUG RENDERING — researcher-facing only. This is NEVER what the agent sees.
# matplotlib is imported lazily so the core module has no hard plotting dep.
# ---------------------------------------------------------------------------

def render_debug(world: World, agent: Agent, sensor: Sensor = DEFAULT_SENSOR,
                 percept: Optional[Percept] = None, ax=None, show_rays: bool = True):
    """Top-down debug view: world, objects, agent, FOV cone, and rays.

    DEBUG ONLY. This god's-eye picture is for the researcher; the agent itself
    never perceives shapes, positions, or the cone — only the 1D distance
    vector. Returns the matplotlib Axes.
    """
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as MplPolygon

    if ax is None:
        _, ax = plt.subplots(figsize=(6, 6))

    if percept is None:
        percept = perceive(world, agent, sensor)

    # World boundary (the perceptible outer wall).
    ax.add_patch(MplPolygon(
        [(0, 0), (world.width, 0), (world.width, world.height), (0, world.height)],
        closed=True, fill=False, edgecolor="black", linewidth=2.0))

    # Static objects.
    for obj in world.objects:
        ax.add_patch(MplPolygon(list(obj.vertices), closed=True,
                                facecolor="#9ecae1", edgecolor="#3182bd",
                                linewidth=1.5, alpha=0.9))

    # Rays to their hit points.
    if show_rays:
        for i in range(len(percept)):
            hx, hy = percept.hit_points[i]
            color = "#e6550d" if percept.hit_mask[i] else "#cccccc"
            ax.plot([agent.x, hx], [agent.y, hy], color=color,
                    linewidth=0.6, alpha=0.6, zorder=1)

    # FOV cone edges (the two extreme ray directions).
    half = sensor.fov / 2.0
    for edge in (agent.heading - half, agent.heading + half):
        ex = agent.x + math.cos(edge) * sensor.max_range
        ey = agent.y + math.sin(edge) * sensor.max_range
        ax.plot([agent.x, ex], [agent.y, ey], color="#31a354",
                linewidth=1.2, linestyle="--", alpha=0.8, zorder=2)

    # Agent as a heading arrow.
    body = 0.04 * max(world.width, world.height)
    ax.plot(agent.x, agent.y, "o", color="#756bb1", markersize=8, zorder=3)
    ax.arrow(agent.x, agent.y,
             math.cos(agent.heading) * body * 3, math.sin(agent.heading) * body * 3,
             head_width=body, head_length=body, fc="#756bb1", ec="#756bb1", zorder=3)

    ax.set_xlim(-0.05 * world.width, 1.05 * world.width)
    ax.set_ylim(-0.05 * world.height, 1.05 * world.height)
    ax.set_aspect("equal")
    ax.set_title("DEBUG VIEW — researcher only; NOT what the agent perceives")
    ax.set_xlabel("x")
    ax.set_ylabel("y")
    return ax


def plot_horizon(percept: Percept, sensor: Sensor = DEFAULT_SENSOR, ax=None):
    """Plot the 1D distance profile — the closest thing to what the agent 'has'.

    Still a DEBUG aid: the agent receives the raw ``distances`` vector, not a
    plot. Useful to eyeball the 'localized dip' an object carves into the
    horizon. Returns the matplotlib Axes.
    """
    import matplotlib.pyplot as plt

    if ax is None:
        _, ax = plt.subplots(figsize=(7, 3))

    offsets_deg = np.degrees(sensor.ray_offsets())
    ax.plot(offsets_deg, percept.distances, color="#e6550d", marker=".",
            linewidth=1.0)
    ax.set_xlabel("ray angle relative to heading (deg)")
    ax.set_ylabel("distance (world units)")
    ax.set_title("DEBUG: 1D horizon (distance profile)")
    ax.grid(True, alpha=0.3)
    return ax


__all__ = [
    "DEFAULT_FOV_DEG", "DEFAULT_N_RAYS", "DEFAULT_MAX_RANGE",
    "Polygon", "square", "triangle", "equilateral_triangle",
    "World", "Agent", "slide_move", "Sensor", "DEFAULT_SENSOR", "Percept",
    "perceive", "Scene", "DEMO_SCENE",
    # Investigator-only god's-eye labeling (NOT the percept contract; analysis side).
    "raycast_entity_ids", "WALL_ENTITY_ID",
    "render_debug", "plot_horizon",
]
