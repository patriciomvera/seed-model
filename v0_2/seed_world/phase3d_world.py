"""Branch worlds: one world the agent collides with, another the agent sees.

This module holds the single structural idea Phase 3-D's whole pairing argument rests on.

There are **two** worlds per layout, and they are not interchangeable:

``collision_world``
    The layout's static surfaces only — four boundary walls plus the layout's own obstacle
    polygons. The autonomous object is **not** in it. Agent movement, sliding, spawn
    validity and reset-pose validity are all resolved against this world, and against this
    world alone.

``perception_world(branch, step)``
    The collision world **plus** the autonomous object's polygon at that branch and step.
    Both eyes cast against this. The object is therefore fully opaque: it participates in
    raycasting, shortens range measurements, occludes surfaces behind it, and enters and
    leaves visibility as the agent and the object move.

Because the agent never consults the perception world, and the object never appears in the
collision world, the agent's realized trajectory is **bit-identical** in the static and the
moving branch — not approximately, not within a tolerance, identically. The only difference
between the branches is where the object is: frozen at its initial position in the static
branch, evolving under the world-dynamics law in the moving branch.

The static object is **never omitted from rendering**. It is the frozen counterfactual of the
same perceptual object, not its absence. Omitting it would make ``Delta_world`` a contrast
between "an object is there" and "an object is there and moving", which is a different
question from the one Phase 3-D asks.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Sequence, Tuple

import numpy as np

from seed_world import phase3d_config as cfg
from seed_world import phase3d_dynamics as DYN
from seed_world.geometry import Polygon, World
from seed_world.provenance import round_field, sha256_of


class BranchError(ValueError):
    """An unknown branch was requested, or a world was used for the wrong purpose."""


def check_branch(branch: str) -> str:
    if branch not in cfg.BRANCHES:
        raise BranchError(f"unknown branch {branch!r}; expected one of {cfg.BRANCHES}")
    return branch


@dataclass
class BranchWorlds:
    """The paired static/moving worlds for ONE layout and ONE stream.

    Constructed once per (layout, stream): the object's initial state is drawn from the
    ``world`` domain here and then never redrawn, so both branches — and every checkpoint
    block evaluated on them — share one object initialization.
    """

    layout_id: str
    split: str
    stream_id: int
    collision_world: World
    dynamics: DYN.AutonomousDynamics
    initial_states: Tuple[DYN.ObjectState, ...]
    world_seed: int
    _moving: Dict[int, Tuple[DYN.ObjectState, ...]] = field(default_factory=dict, repr=False)
    _perception: Dict[Tuple[str, int], World] = field(default_factory=dict, repr=False)

    # -- construction --------------------------------------------------------------

    @classmethod
    def build(cls, *, layout_id: str, split: str, stream_id: int, collision_world: World,
              dynamics: DYN.AutonomousDynamics, world_rng: np.random.Generator,
              world_seed: int) -> "BranchWorlds":
        """Draw the object initialization once, from the ``world`` domain generator."""
        states = dynamics.initialize(collision_world, world_rng)
        dynamics.bind_arena(collision_world)
        obj = cls(layout_id=layout_id, split=split, stream_id=int(stream_id),
                  collision_world=collision_world, dynamics=dynamics,
                  initial_states=tuple(states), world_seed=int(world_seed))
        obj._moving[0] = tuple(states)
        return obj

    # -- object state per branch and step -------------------------------------------

    def object_states(self, branch: str, step: int) -> Tuple[DYN.ObjectState, ...]:
        """Object states for ``branch`` at simulation ``step``.

        The static branch returns the frozen counterfactual at every step: the same object,
        same geometry, same position, velocity zeroed. The moving branch advances the law,
        memoized so a step is never advanced twice with different results.
        """
        check_branch(branch)
        step = int(step)
        if step < 0:
            raise BranchError(f"negative simulation step {step}")
        if branch == cfg.BRANCH_STATIC:
            return tuple(s.frozen_counterfactual() for s in self.initial_states)
        if step not in self._moving:
            last = max(k for k in self._moving if k <= step)
            states = self._moving[last]
            for k in range(last, step):
                states = tuple(self.dynamics.advance(s) for s in states)
                self._moving[k + 1] = states
        return self._moving[step]

    def object_polygons(self, branch: str, step: int) -> Tuple[Polygon, ...]:
        return tuple(self.dynamics.polygon(s) for s in self.object_states(branch, step))

    # -- the two worlds --------------------------------------------------------------

    def perception_world(self, branch: str, step: int) -> World:
        """The world the eyes cast against: collision surfaces **plus** the object.

        Memoized per ``(branch, step)`` because ``World`` is immutable and
        ``segment_array()`` is rebuilt on every cast; reusing the instance keeps the cost of
        the paired design to the raycasts themselves.
        """
        key = (check_branch(branch), int(step))
        if key not in self._perception:
            self._perception[key] = World(
                width=self.collision_world.width, height=self.collision_world.height,
                objects=tuple(self.collision_world.objects)
                + self.object_polygons(branch, step))
        return self._perception[key]

    # -- invariants ------------------------------------------------------------------

    def assert_object_absent_from_collision_world(self) -> None:
        """Assert no autonomous object polygon is present among the collision surfaces.

        Compared by vertex geometry rather than by identity, so a copied polygon cannot slip
        in. This is the executable form of "the object cannot push, block, or change the
        agent's collision response".
        """
        collision_vertices = {tuple(o.vertices) for o in self.collision_world.objects}
        for branch in cfg.BRANCHES:
            for step in (0, 1, 2):
                for poly in self.object_polygons(branch, step):
                    if tuple(poly.vertices) in collision_vertices:
                        raise BranchError(
                            f"an autonomous object polygon appears in the collision world "
                            f"for {self.layout_id}/{self.stream_id} ({branch}@{step}); the "
                            "object would then change the agent's physical trajectory")

    def assert_object_present_in_perception(self, branch: str, step: int) -> None:
        """Assert the object IS among the perception surfaces — including in the static branch.

        The static object must not be silently dropped: it is the frozen counterfactual of
        the same perceptual object, and omitting it would change what ``Delta_world`` means.
        """
        pw = self.perception_world(branch, step)
        n_expected = len(self.collision_world.objects) + self.dynamics.n_objects
        if len(pw.objects) != n_expected:
            raise BranchError(
                f"perception world for {branch}@{step} has {len(pw.objects)} objects, "
                f"expected {n_expected} (layout objects + autonomous objects)")

    def record(self) -> Dict[str, Any]:
        """God's-eye record of this stream's world setup. Sidecar only, never model-facing."""
        return {
            "layout_id": self.layout_id,
            "split": self.split,
            "stream_id": self.stream_id,
            "world_seed": self.world_seed,
            "rng_domain": cfg.DOMAIN_WORLD,
            "n_layout_objects": len(self.collision_world.objects),
            "n_autonomous_objects": self.dynamics.n_objects,
            "movement_law": self.dynamics.law_id,
            "initial_object_states": [s.as_record() for s in self.initial_states],
            # The exact record is what makes the moving trajectory rebuildable step for step;
            # the canonical one above is rounded for stable hashing and is lossy.
            "initial_object_states_exact": [s.as_exact_record() for s in self.initial_states],
            "static_counterfactual_states": [s.frozen_counterfactual().as_record()
                                             for s in self.initial_states],
            "collision_world_excludes_autonomous_objects": True,
            "perception_world_includes_autonomous_objects_in_both_branches": True,
        }


# ---------------------------------------------------------------------------
# Cross-branch checks.
# ---------------------------------------------------------------------------

def assert_initial_geometry_equal(static: BranchWorlds, moving: BranchWorlds) -> Dict[str, Any]:
    """Assert the two branch worlds start from identical layout and object geometry.

    Layout geometry is compared by canonical hash; the object's initial state is compared
    field by field. Anything less would let a paired contrast be computed across two
    different worlds.
    """
    from seed_world.layouts import geometry_sha256

    a = geometry_sha256(static.collision_world)
    b = geometry_sha256(moving.collision_world)
    if a != b:
        raise BranchError(f"branch collision worlds differ: {a} vs {b}")
    if static.initial_states != moving.initial_states:
        raise BranchError(
            f"initial object geometry differs across branches: {static.initial_states} vs "
            f"{moving.initial_states}")
    if static.world_seed != moving.world_seed:
        raise BranchError("branch world seeds differ")
    return {"collision_geometry_sha256": a, "identical_layout_geometry": True,
            "identical_initial_object_state": True, "identical_world_seed": True,
            "comparison": "exact equality (no tolerance)"}


def object_visibility(bw: BranchWorlds, branch: str, step: int,
                      pose: Tuple[float, float, float], morphology) -> Dict[str, Any]:
    """Whether the autonomous object is visible from ``pose``, and by how much.

    God's-eye diagnostic ONLY: it is written to the sidecar and is never a predictor input, a
    normalization input, or a selection input. It is computed by casting the eyes twice — once
    against the perception world and once against the collision world — and comparing ranges;
    a ray whose range shortens is a ray the object occupies. That construction is deliberately
    mechanical, because the exploratory regime labels built on it must later become a frozen,
    mutually exclusive classifier before Phase 3-C.
    """
    from seed_world.binocular import sample_binocular
    from seed_world.pose import BodyPose

    body = BodyPose(x=pose[0], y=pose[1], heading=pose[2])
    with_obj = sample_binocular(bw.perception_world(branch, step), body, morphology)
    without = sample_binocular(bw.collision_world, body, morphology)

    out: Dict[str, Any] = {"branch": branch, "step": int(step)}
    total_hits = 0
    for name, a, b in (("left", with_obj.left.distances, without.left.distances),
                       ("right", with_obj.right.distances, without.right.distances)):
        a = np.asarray(a, dtype=float)
        b = np.asarray(b, dtype=float)
        shortened = a < b - 1e-9
        total_hits += int(shortened.sum())
        out[f"{name}_n_rays_on_object"] = int(shortened.sum())
        out[f"{name}_max_range_reduction"] = round_field(
            float(np.max(b - a)) if shortened.any() else 0.0)
    out["visible"] = bool(total_hits > 0)
    out["n_rays_on_object"] = int(total_hits)
    return out


def summarize_branch_worlds(worlds: Sequence[BranchWorlds]) -> Dict[str, Any]:
    """A hashable summary of every stream's world setup, for the campaign manifest."""
    records = [w.record() for w in worlds]
    return {"n_streams": len(records), "streams": records,
            "summary_sha256": sha256_of(records)}


__all__ = [
    "BranchError", "check_branch", "BranchWorlds", "assert_initial_geometry_equal",
    "object_visibility", "summarize_branch_worlds",
]
