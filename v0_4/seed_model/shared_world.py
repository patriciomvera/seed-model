"""Archived simplified synchronous world from the original invalid inheritance pilot.

This historical implementation uses global pose in the controller and does not
inherit EXP-005 semantics. The current runner uses controller.py, embodiment.py
and world.py instead. Retained here only for inspection of the original pilot.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field


TAU = 2.0 * math.pi


def wrap(angle: float) -> float:
    return (angle + math.pi) % TAU - math.pi


def distance(a: tuple[float, float], b: tuple[float, float]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


@dataclass(frozen=True)
class Morphology:
    """Fixed rounded-front, tapered-rear body in body-length units."""
    length: float = 1.0
    width: float = 0.36
    prey_length: float = 0.05
    prey_width: float = 0.03
    eyes_forward: float = 0.42
    eyes_lateral: float = 0.11
    mouth_forward: float = 0.50
    mouth_radius: float = 0.07

    @property
    def contact_radius(self) -> float:
        # Conservative envelope for a rounded front plus tapering rear.
        return 0.5 * self.length

    @property
    def prey_radius(self) -> float:
        return 0.5 * math.hypot(self.prey_length, self.prey_width)


@dataclass
class Organism:
    role: str
    x: float
    y: float
    heading: float
    energy: float
    rng: random.Random
    alive: bool = True
    mode: str = "explore"
    trace_heading: float | None = None
    trace_age: int = 0
    associations: dict[int, float] = field(default_factory=dict)
    anchor: tuple[float, float] | None = None
    captures: int = 0
    contact_events: int = 0


@dataclass
class Prey:
    identifier: str
    center: tuple[float, float]
    orbit_radius: float
    phase: float
    sign: int
    speed: float
    available: bool = True
    reappears_at: int | None = None

    def position(self, step: int) -> tuple[float, float]:
        angle = self.phase + self.sign * self.speed / self.orbit_radius * step
        return (self.center[0] + self.orbit_radius * math.cos(angle),
                self.center[1] + self.orbit_radius * math.sin(angle))


@dataclass(frozen=True)
class Action:
    turn: float
    forward: float
    authority: str


def ray_scene(org: Organism, prey: list[Prey], companion: Organism | None,
              step: int, include_companion: bool, morphology: Morphology,
              width: float, height: float) -> list[float]:
    """Return 24 first-person ray depths; no labels or object identities."""
    result: list[float] = []
    # 120-degree frontal field, deliberately finer than prey's angular footprint.
    for i in range(24):
        ray = org.heading + math.radians(-57.5 + 5 * i)
        dx, dy = math.cos(ray), math.sin(ray)
        hit = 6.0
        # Axis-aligned bounds.
        for bound, denom in ((width - org.x, dx), (-org.x, dx),
                             (height - org.y, dy), (-org.y, dy)):
            if abs(denom) > 1e-12:
                t = bound / denom
                if t > 0:
                    qx, qy = org.x + t * dx, org.y + t * dy
                    if -1e-9 <= qx <= width + 1e-9 and -1e-9 <= qy <= height + 1e-9:
                        hit = min(hit, t)
        targets = [(p.position(step), morphology.prey_radius) for p in prey if p.available]
        if include_companion and companion is not None and companion.alive:
            targets.append(((companion.x, companion.y), morphology.contact_radius))
        for (tx, ty), radius in targets:
            px, py = tx - org.x, ty - org.y
            projection = px * dx + py * dy
            perpendicular2 = px * px + py * py - projection * projection
            if projection > 0 and perpendicular2 <= radius * radius:
                hit = min(hit, projection - math.sqrt(max(0.0, radius * radius - perpendicular2)))
        result.append(max(0.0, hit))
    return result


def choose_action(org: Organism, rays: list[float]) -> Action:
    """EXP-005-derived local survival ROM with bounded recovery and spatial return.

    A compact local discontinuity is approached without knowing its identity. A
    short trace supports bounded recovery. Positive capture installs one replaceable
    anchor and a 16-bin local association table; low energy lets the installed return
    rule steer toward that own acquired anchor using ideal self-orientation.
    """
    nearest = min(rays)
    idx = rays.index(nearest)
    bearing = math.radians(-57.5 + 5 * idx)
    if nearest < 0.22:
        org.mode, org.trace_age = "avoid", 0
        return Action(-0.55 if bearing >= 0 else 0.55, 0.02, "recovery")
    compact = nearest < 2.5 and sum(d < nearest + 0.08 for d in rays) <= 3
    if compact:
        org.mode, org.trace_heading, org.trace_age = "approach", org.heading + bearing, 3
        key = idx // 2
        bias = org.associations.get(key, 0.0)
        return Action(max(-0.40, min(0.40, bearing + 0.08 * bias)), 0.10, "proposal")
    if org.energy < 0.42 and org.anchor is not None:
        dx, dy = org.anchor[0] - org.x, org.anchor[1] - org.y
        desired = wrap(math.atan2(dy, dx) - org.heading)
        org.mode, org.trace_age = "return", 0
        return Action(max(-0.35, min(0.35, desired)), 0.08, "return")
    if org.trace_age > 0 and org.trace_heading is not None:
        org.trace_age -= 1
        org.mode = "persist"
        return Action(max(-0.28, min(0.28, wrap(org.trace_heading - org.heading))), 0.07, "proposal")
    org.mode = "explore"
    return Action(org.rng.uniform(-0.32, 0.32), 0.065, "proposal")


def step(organisms: list[Organism], prey: list[Prey], step_index: int,
         allocation_rng: random.Random, include_companion: bool,
         morphology: Morphology, width: float = 12.0, height: float = 10.0) -> dict:
    """Execute one synchronous transition from a common pre-transition scene."""
    for item in prey:
        if not item.available and item.reappears_at is not None and item.reappears_at <= step_index:
            item.available, item.reappears_at = True, None
    old = [(o.x, o.y, o.heading) for o in organisms]
    actions: dict[str, Action] = {}
    depths: dict[str, list[float]] = {}
    exposure: dict[str, int] = {}
    # Decisions all read the same world state before movement, energy or capture changes.
    for i, org in enumerate(organisms):
        if not org.alive:
            continue
        other = organisms[1 - i] if len(organisms) == 2 else None
        depths[org.role] = ray_scene(org, prey, other, step_index, include_companion, morphology, width, height)
        invisible = ray_scene(org, prey, other, step_index, False, morphology, width, height)
        exposure[org.role] = sum(a + 1e-9 < b for a, b in zip(depths[org.role], invisible))
        actions[org.role] = choose_action(org, depths[org.role])
    for org in organisms:
        if not org.alive:
            continue
        action = actions[org.role]
        org.heading = wrap(org.heading + action.turn)
        nx = min(width - morphology.contact_radius, max(morphology.contact_radius, org.x + action.forward * math.cos(org.heading)))
        ny = min(height - morphology.contact_radius, max(morphology.contact_radius, org.y + action.forward * math.sin(org.heading)))
        org.x, org.y = nx, ny
    contacts = 0
    if len(organisms) == 2 and all(o.alive for o in organisms):
        a, b = organisms
        d = distance((a.x, a.y), (b.x, b.y))
        minimum = morphology.width
        if d < minimum:
            contacts = 1
            # Symmetric half-overlap separation; no role ordering.
            ux, uy = ((a.x - b.x) / d, (a.y - b.y) / d) if d > 1e-9 else (1.0, 0.0)
            shift = (minimum - d) / 2
            a.x, a.y = a.x + ux * shift, a.y + uy * shift
            b.x, b.y = b.x - ux * shift, b.y - uy * shift
            a.contact_events += 1; b.contact_events += 1
    claims: dict[str, list[Organism]] = {}
    for item in prey:
        if not item.available:
            continue
        at0, at1 = item.position(step_index), item.position(step_index + 1)
        eligible = []
        for org, (ox, oy, oh) in zip(organisms, old):
            if org.alive:
                mouth0 = (ox + morphology.mouth_forward * math.cos(oh), oy + morphology.mouth_forward * math.sin(oh))
                mouth1 = (org.x + morphology.mouth_forward * math.cos(org.heading), org.y + morphology.mouth_forward * math.sin(org.heading))
                if min(distance(mouth0, at0), distance(mouth1, at1)) <= morphology.mouth_radius + morphology.prey_radius:
                    eligible.append(org)
        if eligible:
            winner = eligible[0] if len(eligible) == 1 else allocation_rng.choice(eligible)
            claims[item.identifier] = [winner]
            item.available, item.reappears_at = False, step_index + 8
            winner.energy = min(1.0, winner.energy + 0.25)
            winner.captures += 1
            winner.anchor = at1
            key = min(11, max(0, int((wrap(math.atan2(at1[1]-winner.y, at1[0]-winner.x)-winner.heading) + math.pi) / TAU * 12)))
            winner.associations[key] = min(1.0, winner.associations.get(key, 0.0) * 0.5 + 0.5)
    terminals: list[str] = []
    for org in organisms:
        if org.alive:
            org.energy = max(0.0, org.energy - 0.0018)
            if org.energy <= 0.0:
                org.alive = False; terminals.append(org.role)
    return {"actions": {k: vars(v) for k, v in actions.items()}, "depths": depths,
            "exposure": exposure, "contacts": contacts, "claims": {k: v[0].role for k, v in claims.items()},
            "terminals": terminals}
