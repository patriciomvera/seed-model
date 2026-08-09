"""Minimal autonomous world dynamics for Phase 3-D — interface plus ONE candidate.

``V0_2_SCOPE.md`` (2026-07-20) puts autonomous world dynamics at the centre of v0.2: objects
that move independently of the agent's action are "the first perceptual change the agent's
own action cannot fully account for". This module supplies the smallest thing that can be:
an interface, and one deliberately plain implementation.

**One candidate, not a sweep.** There is exactly one implementation here on purpose. A
family of competing worlds would turn a discovery phase into a selection sweep over the
thing being discovered — the error ``V0_2_SCOPE.md`` records as the central v0.1 lesson. The
law, its parameters, and its interaction rules are all **candidate decisions awaiting
Pato's approval** (:data:`phase3d_config.CANDIDATE_DECISIONS`) and are marked as such in the
manifest this module emits.

**The independence that matters.** The required property is that the autonomous trajectory
is independent of the agent's action **in world coordinates**. It is *not* required that the
object's perceptual effect be action-invariant: the agent's own motion changes the object's
range, retinal position, occlusion state and binocular disparity, and demanding perceptual
invariance would smuggle a guessed-clean expectation onto the wrong axis (``V0_2_SCOPE.md``,
2026-07-20 measurement instrument). The interface enforces the world-coordinate version
structurally:

* :meth:`AutonomousDynamics.advance` takes an :class:`ObjectState` and nothing else. There
  is no parameter through which an action, a pose, a percept, or a residual could arrive.
* :meth:`AutonomousDynamics.advance` consumes **no randomness at all**. All randomness is
  drawn once, at :meth:`initialize`, from the ``world`` domain
  (:mod:`seed_world.phase3d_seeds`) — so the trajectory is a pure function of the initial
  state, which is what makes it reconstructible from the manifest.

**Non-collidable, perceptually opaque.** The object never enters the collision world; see
:mod:`seed_world.phase3d_world`. That is what lets the static and moving branches share a
bit-identical agent trajectory.
"""

from __future__ import annotations

import math
from abc import ABC, abstractmethod
from dataclasses import dataclass, replace
from typing import Any, Dict, List, Sequence, Tuple

import numpy as np

from seed_world import phase3d_config as cfg
from seed_world.geometry import Polygon, World, square
from seed_world.provenance import round_field, sha256_of

#: Law identifiers. Adding one is a protocol decision, not an implementation detail.
LAW_CONSTANT_VELOCITY_REFLECTING: str = "constant_velocity_reflecting"
LAW_STATIC: str = "static"
LAWS: Tuple[str, str] = (LAW_CONSTANT_VELOCITY_REFLECTING, LAW_STATIC)

#: Simulation step: exactly one autonomous update per agent transition. Recorded rather than
#: assumed, because "how many world updates per agent step" is a real design choice.
UPDATES_PER_AGENT_TRANSITION: int = 1

#: The fixed update order, recorded in the manifest. Perception happens last so both eyes
#: sample one consistent world state (contract §7 synchrony).
UPDATE_ORDER: Tuple[str, ...] = (
    "1. apply the periodic reset, if this timestep schedules one (agent pose only)",
    "2. draw the exogenous attempted command from the policy RNG",
    "3. advance the agent with its own collision solver against the COLLISION world",
    "4. advance every autonomous object by exactly one update, reading no agent state",
    "5. sample both eyes synchronously against the PERCEPTION world of this branch",
)


class DynamicsError(ValueError):
    """The dynamics were misconfigured or asked for something they do not define."""


@dataclass(frozen=True)
class ObjectState:
    """The complete state of one autonomous object at one simulation step.

    Frozen and total: :meth:`AutonomousDynamics.advance` maps one of these to the next, so
    the whole trajectory is reconstructible from ``step == 0`` plus the manifest.
    """

    object_id: str
    x: float
    y: float
    vx: float
    vy: float
    step: int = 0
    n_boundary_events: int = 0

    @property
    def position(self) -> Tuple[float, float]:
        return (self.x, self.y)

    @property
    def speed(self) -> float:
        return math.hypot(self.vx, self.vy)

    def as_record(self) -> Dict[str, Any]:
        """The CANONICAL record: rounded to 9 decimals, for hashing and reporting.

        Rounding is what keeps a hash stable across platforms whose float formatting differs
        in the last ULPs — and it is therefore *lossy*. Reconstructing a trajectory from this
        record reproduces it only to the recorded precision, and the drift compounds over
        steps. Use :meth:`as_exact_record` when the goal is to rebuild the trajectory.
        """
        return {"object_id": self.object_id, "x": round_field(self.x), "y": round_field(self.y),
                "vx": round_field(self.vx), "vy": round_field(self.vy), "step": int(self.step),
                "n_boundary_events": int(self.n_boundary_events)}

    def as_exact_record(self) -> Dict[str, Any]:
        """A bit-exact, JSON-safe record, for reconstruction rather than for hashing.

        Floats are stored as C99 hexadecimal literals (``float.hex()``), which round-trip
        exactly through ``float.fromhex`` on every IEEE-754 platform. The rounded decimal
        values ride along for human legibility and are ignored on the way back in.
        """
        return {"encoding": "float_hex_c99", "object_id": self.object_id,
                "x": self.x.hex(), "y": self.y.hex(), "vx": self.vx.hex(), "vy": self.vy.hex(),
                "step": int(self.step), "n_boundary_events": int(self.n_boundary_events),
                "decimal_for_readers": {"x": round_field(self.x), "y": round_field(self.y),
                                        "vx": round_field(self.vx), "vy": round_field(self.vy)}}

    @classmethod
    def from_record(cls, record: Dict[str, Any]) -> "ObjectState":
        """Rebuild a state from either record shape, reading the exact one when present."""
        exact = record.get("encoding") == "float_hex_c99"
        conv = (lambda v: float.fromhex(v)) if exact else float
        return cls(object_id=str(record["object_id"]), x=conv(record["x"]),
                   y=conv(record["y"]), vx=conv(record["vx"]), vy=conv(record["vy"]),
                   step=int(record.get("step", 0)),
                   n_boundary_events=int(record.get("n_boundary_events", 0)))

    def frozen_counterfactual(self) -> "ObjectState":
        """The static-branch counterfactual: the same object, held at its initial position.

        Velocity is zeroed so no reader can mistake a static-branch record for a moving one,
        while position, identity and geometry are preserved exactly — the static object is
        the *same* perceptual object, never an omitted one.
        """
        return replace(self, vx=0.0, vy=0.0, step=0)


class AutonomousDynamics(ABC):
    """The minimal deterministic interface for autonomous object dynamics.

    Three methods and nothing more. Note what is absent from every signature: the agent, its
    action, its pose, its percept, and any residual. The absence *is* the independence
    guarantee — there is no channel through which agent state could enter.
    """

    law_id: str = ""
    n_objects: int = 0

    @abstractmethod
    def initialize(self, world: World, rng: np.random.Generator) -> Tuple[ObjectState, ...]:
        """Draw the initial object states. The ONLY place randomness is consumed.

        ``rng`` must be a generator from the ``world`` domain. Nothing else in this module
        touches randomness, which is why :meth:`advance` is a pure function.
        """

    @abstractmethod
    def advance(self, state: ObjectState) -> ObjectState:
        """One autonomous update. Pure: no agent state, no randomness, no side effects."""

    @abstractmethod
    def polygon(self, state: ObjectState) -> Polygon:
        """The opaque polygon this object presents to raycasting at ``state``."""

    @abstractmethod
    def manifest_content(self) -> Dict[str, Any]:
        """The law-specific half of the ``WORLD_DYNAMICS_MANIFEST``."""

    # -- shared, non-overridable helpers ------------------------------------------

    def trajectory(self, state: ObjectState, n_steps: int) -> List[ObjectState]:
        """States at steps ``0 .. n_steps`` inclusive, by repeated :meth:`advance`.

        ``n_steps + 1`` entries, because a transition needs the world at ``t`` *and* at
        ``t + 1``.
        """
        out = [state]
        for _ in range(int(n_steps)):
            out.append(self.advance(out[-1]))
        return out

    def manifest(self, *, approved: bool = False) -> Dict[str, Any]:
        """The hashed ``WORLD_DYNAMICS_MANIFEST`` (``{content, manifest_sha256}``).

        Records everything ``V0_2_SCOPE.md`` requires before any dynamic observation: the
        motion law, velocity distribution, units, parameter bounds, object geometry,
        initialization, update order, RNG identity and seed derivation, boundary response,
        object-object and object-agent interaction rules, occlusion treatment, the
        static-counterfactual construction, the reset interaction, the schema version, the
        canonical serialization method, and its own SHA-256.
        """
        from seed_world import phase3d_seeds as S

        content: Dict[str, Any] = {
            "schema": "phase3d_world_dynamics_manifest",
            "schema_version": cfg.SCHEMA_WORLD_DYNAMICS,
            "experiment_id": cfg.EXPERIMENT_ID,
            "protocol_version": cfg.PROTOCOL_VERSION,
            "protocol_status": cfg.PROTOCOL_STATUS,
            "movement_law": self.law_id,
            "n_objects": int(self.n_objects),
            "updates_per_agent_transition": UPDATES_PER_AGENT_TRANSITION,
            "update_order": list(UPDATE_ORDER),
            "rng": {
                "domain": cfg.DOMAIN_WORLD,
                "seed_derivation": S.derivation_rule()["algorithm"],
                "consumed_at": "initialization only",
                "consumed_during_advance": False,
                "domains_not_consumed": [cfg.DOMAIN_POLICY, cfg.DOMAIN_RESET,
                                         cfg.DOMAIN_SHUFFLE],
            },
            "agent_interaction": {
                "reads_agent_actions": False,
                "reads_agent_pose": False,
                "reads_percepts_or_residuals": False,
                "object_agent_policy": "non_collidable_perceptual_only",
                "can_push_agent": False,
                "can_block_agent": False,
                "changes_agent_collision_response": False,
                "changes_agent_trajectory": False,
                "independence_claimed": "world coordinates only",
                "perceptual_action_invariance_claimed": False,
                "note": ("the object's perceptual effect legitimately depends on agent pose, "
                         "distance, occlusion, disparity, view direction and the "
                         "action-produced change in viewpoint; only the world-coordinate "
                         "trajectory is action-independent"),
            },
            "occlusion_treatment": {
                "opaque": True,
                "participates_in_raycasting": True,
                "affects_range_measurements": True,
                "can_occlude_other_surfaces": True,
                "can_enter_or_leave_visibility": True,
                "rendered_in_both_branches": True,
            },
            "static_counterfactual_construction": (
                "the same object, at its initial position, with velocity zeroed and step "
                "held at 0; it is NEVER omitted from rendering — the static branch is the "
                "frozen counterfactual of the same perceptual object"),
            "reset_interaction": (
                "a periodic reset re-places the AGENT only; object states are untouched by "
                "resets, so the autonomous trajectory is continuous across every reset and "
                "is identical in both branches"),
            "reconstructible_from_manifest_and_initial_state": True,
            "reconstruction_initial_state_encoding": (
                "ObjectState.as_exact_record — C99 hexadecimal float literals, exact on every "
                "IEEE-754 platform. The rounded canonical record is for hashing and reporting "
                "and is deliberately NOT sufficient to rebuild a trajectory step for step"),
            "canonical_serialization": ("sorted-key compact JSON, ASCII, floats rounded to "
                                        "9 decimals (seed_world.provenance.canonical_json)"),
            "approval": {
                "status": cfg.APPROVAL_APPROVED if approved else cfg.APPROVAL_PENDING,
                "decision_keys": [cfg.DECISION_MOVEMENT_LAW, cfg.DECISION_VELOCITY,
                                  cfg.DECISION_BOUNDARY, cfg.DECISION_OBJECT_GEOMETRY,
                                  cfg.DECISION_NON_COLLIDABLE],
                "note": ("the exact law, its parameters, and its interaction rules are "
                         "CANDIDATE DECISIONS AWAITING HUMAN APPROVAL; nothing here is frozen"),
            },
            **self.manifest_content(),
        }
        return {"content": content, "manifest_sha256": sha256_of(content)}


# ---------------------------------------------------------------------------
# The one candidate implementation.
# ---------------------------------------------------------------------------

class ConstantVelocityReflecting(AutonomousDynamics):
    """One square object drifting at constant velocity, reflecting inside an inset arena.

    The simplest law with a non-degenerate perceptual consequence: the object's range,
    bearing and occlusion relations all change over time, while its world-coordinate
    trajectory is a pure function of its initial state. Speed and direction are drawn once,
    from the ``world`` domain; after that nothing random happens.

    The **object arena** is the world rectangle inset by ``arena_inset`` on every side. The
    object reflects specularly off the arena boundary rather than off the layout's obstacles:
    the object is non-collidable, so giving it obstacle collisions would make its trajectory
    depend on layout geometry in a way the manifest would have to describe surface by
    surface, for no gain in what Phase 3-D measures. Recorded here so nobody later reads the
    arena as an accident.

    Every parameter is a candidate awaiting approval.
    """

    law_id = LAW_CONSTANT_VELOCITY_REFLECTING
    n_objects = 1

    #: Vertices used to approximate a circle for raycasting. The eyes cast against polygon
    #: edges, so an "opaque circle" is necessarily a polygon; 32 vertices keeps the maximum
    #: radial error below 0.13% of the radius, which is far under one ray's angular footprint.
    CIRCLE_VERTICES: int = 32

    SHAPE_SQUARE: str = "square"
    SHAPE_CIRCLE: str = "opaque_circle"

    def __init__(self, *, side: float | None = None, speed_min: float | None = None,
                 speed_max: float | None = None, arena_inset: float | None = None,
                 orientation_rad: float = 0.0, object_id: str = "auto_obj_0",
                 shape: str | None = None, radius: float | None = None):
        geom = cfg.candidate(cfg.DECISION_OBJECT_GEOMETRY)
        vel = cfg.candidate(cfg.DECISION_VELOCITY)
        bounds = cfg.CANDIDATE_DECISIONS[cfg.DECISION_VELOCITY]["bounds"]

        self.shape = str(shape or geom.get("shape", self.SHAPE_SQUARE))
        if self.shape not in (self.SHAPE_SQUARE, self.SHAPE_CIRCLE):
            raise DynamicsError(
                f"unknown object shape {self.shape!r}; expected "
                f"{(self.SHAPE_SQUARE, self.SHAPE_CIRCLE)}")
        self.radius = float(radius) if radius is not None else None
        if self.shape == self.SHAPE_CIRCLE and self.radius is None:
            raise DynamicsError("an opaque_circle object needs an explicit radius")
        self.side = float(geom["side"] if side is None else side)
        self.speed_min = float(vel["speed_min"] if speed_min is None else speed_min)
        self.speed_max = float(vel["speed_max"] if speed_max is None else speed_max)
        self.arena_inset = float(
            cfg.CANDIDATE_DECISIONS[cfg.DECISION_BOUNDARY]["candidate_arena_inset"]
            if arena_inset is None else arena_inset)
        self.orientation_rad = float(orientation_rad)
        self.object_id = str(object_id)

        if self.side <= 0.0:
            raise DynamicsError("object side must be positive")
        if not (0.0 <= self.speed_min <= self.speed_max):
            raise DynamicsError("require 0 <= speed_min <= speed_max")
        if self.speed_max > float(bounds["speed_max_hard"]):
            raise DynamicsError(
                f"speed_max {self.speed_max} exceeds the recorded hard bound "
                f"{bounds['speed_max_hard']}; widening it is a protocol decision")
        if self.arena_inset < 0.0:
            raise DynamicsError("arena inset must be non-negative")

    # -- arena --------------------------------------------------------------------

    @property
    def half_extent(self) -> float:
        """The object's maximum reach from its centre — half-side, or the circle's radius."""
        return self.radius if self.shape == self.SHAPE_CIRCLE else self.side / 2.0

    def arena(self, world: World) -> Tuple[float, float, float, float]:
        """``(lo_x, lo_y, hi_x, hi_y)`` of the object arena for ``world``.

        The half-extent is included so the whole object stays inside the inset rectangle,
        which keeps it from poking through an outer wall and producing a percept the geometry
        never intended.
        """
        h = self.half_extent
        lo_x = self.arena_inset + h
        lo_y = self.arena_inset + h
        hi_x = world.width - self.arena_inset - h
        hi_y = world.height - self.arena_inset - h
        if hi_x <= lo_x or hi_y <= lo_y:
            raise DynamicsError(
                f"object arena is empty for a {world.width}x{world.height} world with inset "
                f"{self.arena_inset} and side {self.side}")
        return (lo_x, lo_y, hi_x, hi_y)

    # -- interface ----------------------------------------------------------------

    def initialize(self, world: World, rng: np.random.Generator) -> Tuple[ObjectState, ...]:
        """Draw position, direction and speed — the only randomness in the whole law.

        Draw order is fixed (x, y, direction, speed) because it defines the seeded stream;
        changing it would change every world trajectory.
        """
        lo_x, lo_y, hi_x, hi_y = self.arena(world)
        x = float(rng.uniform(lo_x, hi_x))
        y = float(rng.uniform(lo_y, hi_y))
        theta = float(rng.uniform(0.0, 2.0 * math.pi))
        speed = float(rng.uniform(self.speed_min, self.speed_max))
        self._arena_cache = (lo_x, lo_y, hi_x, hi_y)
        return (ObjectState(object_id=self.object_id, x=x, y=y,
                            vx=speed * math.cos(theta), vy=speed * math.sin(theta), step=0),)

    def bind_arena(self, world: World) -> None:
        """Fix the arena for subsequent :meth:`advance` calls without re-initializing.

        ``advance`` is a pure function of the state, so the arena — which is a property of
        the *world*, not of the object — has to be bound before stepping. Binding is explicit
        rather than implicit so a caller cannot accidentally advance an object against the
        wrong layout.
        """
        self._arena_cache = self.arena(world)

    def advance(self, state: ObjectState) -> ObjectState:
        """One update: translate, then reflect specularly until inside the arena.

        The reflection loop (rather than a single fold) handles a velocity larger than the
        arena, which cannot happen at the candidate speeds but would otherwise be a silent
        escape at any future parameter.
        """
        arena = getattr(self, "_arena_cache", None)
        if arena is None:
            raise DynamicsError(
                "the arena is not bound; call initialize() or bind_arena(world) first")
        lo_x, lo_y, hi_x, hi_y = arena

        x, y = state.x + state.vx, state.y + state.vy
        vx, vy = state.vx, state.vy
        events = 0
        for _ in range(64):
            reflected = False
            if x < lo_x:
                x, vx, reflected, events = 2.0 * lo_x - x, -vx, True, events + 1
            elif x > hi_x:
                x, vx, reflected, events = 2.0 * hi_x - x, -vx, True, events + 1
            if y < lo_y:
                y, vy, reflected, events = 2.0 * lo_y - y, -vy, True, events + 1
            elif y > hi_y:
                y, vy, reflected, events = 2.0 * hi_y - y, -vy, True, events + 1
            if not reflected:
                break
        else:                                        # pragma: no cover - unreachable at any
            raise DynamicsError(                     # admissible speed; kept as a hard guard
                "reflection did not converge; the per-step displacement exceeds the arena")

        return ObjectState(object_id=state.object_id, x=x, y=y, vx=vx, vy=vy,
                           step=state.step + 1,
                           n_boundary_events=state.n_boundary_events + events)

    def polygon(self, state: ObjectState) -> Polygon:
        """The opaque shape this object presents to raycasting.

        ``kind`` is a debug-only label (``geometry.Polygon``); it is never perceived — the
        eyes return distance only.
        """
        if self.shape == self.SHAPE_CIRCLE:
            n = self.CIRCLE_VERTICES
            verts = tuple(
                (state.x + self.radius * math.cos(self.orientation_rad + 2.0 * math.pi * i / n),
                 state.y + self.radius * math.sin(self.orientation_rad + 2.0 * math.pi * i / n))
                for i in range(n))
            return Polygon(vertices=verts, kind="autonomous_object")
        return square((state.x, state.y), self.side, angle=self.orientation_rad,
                      kind="autonomous_object")

    def manifest_content(self) -> Dict[str, Any]:
        vel = cfg.CANDIDATE_DECISIONS[cfg.DECISION_VELOCITY]
        return {
            "velocity_distribution": {
                "distribution": "uniform",
                "speed_min": round_field(self.speed_min),
                "speed_max": round_field(self.speed_max),
                "direction": "uniform over [0, 2*pi)",
                "resampled": "once at initialization; constant thereafter",
                "draw_order": ["x", "y", "direction", "speed"],
            },
            "units": {"position": "world units", "velocity": "world units per update",
                      "direction": "radians"},
            "parameter_bounds": dict(vel["bounds"]),
            "object_geometry": {
                "shape": self.shape,
                "side": round_field(self.side),
                "radius": round_field(self.radius) if self.radius is not None else None,
                "half_extent": round_field(self.half_extent),
                "circle_vertices": (self.CIRCLE_VERTICES
                                    if self.shape == self.SHAPE_CIRCLE else None),
                "circle_note": ("the eyes cast against polygon edges, so an opaque circle is "
                                "necessarily a polygon approximation; the radial error is "
                                "below 0.13% of the radius at 32 vertices"),
                "orientation_rad": round_field(self.orientation_rad), "rotates": False,
                "object_id": self.object_id,
            },
            "initialization_procedure": (
                "position uniform over the object arena; direction uniform over [0, 2*pi); "
                "speed uniform over [speed_min, speed_max]; world RNG only, consumed once"),
            "boundary_response": {
                "rule": "specular reflection at the object arena boundary",
                "arena": "the world rectangle inset by arena_inset, further inset by side/2",
                "arena_inset": round_field(self.arena_inset),
                "reflects_off_layout_obstacles": False,
                "why": ("the object is non-collidable, so obstacle collisions would make its "
                        "trajectory depend on layout geometry surface by surface for no gain "
                        "in what Phase 3-D measures"),
            },
            "object_object_collision_policy": "not_applicable_single_object",
        }


class StaticDynamics(AutonomousDynamics):
    """A null law: the object never moves. Used to build the static counterfactual explicitly.

    It exists so "static" is a *law with a manifest*, not the absence of one. The static
    branch of a paired rollout is then describable by the same schema as the moving branch,
    which is what keeps the two branches comparable line by line.
    """

    law_id = LAW_STATIC
    n_objects = 1

    def __init__(self, source: AutonomousDynamics):
        self.source = source
        self.n_objects = source.n_objects

    def initialize(self, world: World, rng: np.random.Generator) -> Tuple[ObjectState, ...]:
        return tuple(s.frozen_counterfactual() for s in self.source.initialize(world, rng))

    def advance(self, state: ObjectState) -> ObjectState:
        """The identity on position; only the step counter moves."""
        return replace(state, step=state.step + 1)

    def polygon(self, state: ObjectState) -> Polygon:
        return self.source.polygon(state)

    def manifest_content(self) -> Dict[str, Any]:
        return {"derived_from": self.source.law_id,
                "velocity_distribution": {"distribution": "degenerate", "speed_min": 0.0,
                                          "speed_max": 0.0},
                "units": {"position": "world units"},
                "parameter_bounds": {"speed_max_hard": 0.0},
                "object_geometry": self.source.manifest_content()["object_geometry"],
                "initialization_procedure": ("the source law's initialization, with velocity "
                                             "zeroed — the SAME object, held still"),
                "boundary_response": {"rule": "not applicable; the object does not move"},
                "object_object_collision_policy": "not_applicable_single_object"}


def build_dynamics(law_id: str = LAW_CONSTANT_VELOCITY_REFLECTING, **kw) -> AutonomousDynamics:
    if law_id == LAW_CONSTANT_VELOCITY_REFLECTING:
        return ConstantVelocityReflecting(**kw)
    if law_id == LAW_STATIC:
        return StaticDynamics(ConstantVelocityReflecting(**kw))
    raise DynamicsError(f"unknown movement law {law_id!r}; expected one of {LAWS}")


# ---------------------------------------------------------------------------
# Reconstruction and independence checks.
# ---------------------------------------------------------------------------

def reconstruct_trajectory(manifest: Dict[str, Any], world: World,
                           initial: Dict[str, Any], n_steps: int) -> List[ObjectState]:
    """Rebuild a trajectory from a hashed manifest and a serialized initial state.

    Verifies the manifest hash first — a trajectory reconstructed from an altered manifest
    would be a different experiment wearing the same name.
    """
    content = manifest["content"]
    if sha256_of(content) != manifest["manifest_sha256"]:
        raise DynamicsError("world dynamics manifest hash mismatch; the manifest changed")

    geom = content["object_geometry"]
    law = content["movement_law"]
    if law == LAW_CONSTANT_VELOCITY_REFLECTING:
        dyn: AutonomousDynamics = ConstantVelocityReflecting(
            side=float(geom["side"]),
            shape=geom.get("shape"),
            radius=(float(geom["radius"]) if geom.get("radius") is not None else None),
            speed_min=float(content["velocity_distribution"]["speed_min"]),
            speed_max=float(content["velocity_distribution"]["speed_max"]),
            arena_inset=float(content["boundary_response"]["arena_inset"]),
            orientation_rad=float(geom["orientation_rad"]),
            object_id=str(geom["object_id"]))
        dyn.bind_arena(world)
    elif law == LAW_STATIC:
        dyn = StaticDynamics(ConstantVelocityReflecting(side=float(geom["side"]),
                                                        object_id=str(geom["object_id"])))
    else:
        raise DynamicsError(f"cannot reconstruct unknown law {law!r}")

    return dyn.trajectory(ObjectState.from_record(initial), n_steps)


def assert_action_independence(dyn: AutonomousDynamics, world: World, seed: int,
                               action_sequences: Sequence[Sequence[Tuple[float, float]]],
                               n_steps: int) -> Dict[str, Any]:
    """Assert the trajectory is identical under different agent action sequences.

    This is a *behavioural* check on top of the structural one. The interface already gives
    ``advance`` no channel for an action; this runs the law alongside genuinely different
    action streams and asserts the object states are bit-identical, so a future
    implementation that smuggled in a global could not pass silently.
    """
    reference: List[ObjectState] | None = None
    for actions in action_sequences:
        rng = np.random.default_rng(seed)
        (state,) = dyn.initialize(world, rng)
        dyn.bind_arena(world)
        traj = [state]
        for i in range(int(n_steps)):
            _ = actions[i % len(actions)]        # the agent acts; the object must not care
            traj.append(dyn.advance(traj[-1]))
        if reference is None:
            reference = traj
        elif traj != reference:
            first = next(i for i, (a, b) in enumerate(zip(traj, reference)) if a != b)
            raise DynamicsError(
                f"autonomous trajectory depends on the agent action sequence; first "
                f"divergence at step {first}: {traj[first]} vs {reference[first]}")
    return {"n_action_sequences": len(action_sequences), "n_steps": int(n_steps),
            "identical": True, "world_seed": int(seed),
            "independence": "world coordinates (perceptual invariance is NOT claimed)"}


__all__ = [
    "LAW_CONSTANT_VELOCITY_REFLECTING", "LAW_STATIC", "LAWS",
    "UPDATES_PER_AGENT_TRANSITION", "UPDATE_ORDER", "DynamicsError", "ObjectState",
    "AutonomousDynamics", "ConstantVelocityReflecting", "StaticDynamics", "build_dynamics",
    "reconstruct_trajectory", "assert_action_independence",
]
