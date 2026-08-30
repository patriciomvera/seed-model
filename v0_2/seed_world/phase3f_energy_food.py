"""Episode-varying food placement, from a deterministic pre-registered schedule.

What changes from the historical placement law, and what does not.

**Unchanged** (amendment O6): the geometry. One opaque, non-collidable regular 12-gon of the
registered radius 1.8, added to the same static surface geometry every wall uses, occluding
rays through the ordinary first-person path, with the ordinary physical contact test
``hypot(body - source) <= body_radius + food_radius``. The existing legality rules are reused
verbatim — wall margin, boundary band, surface clearance, and the requirement that the centre
is not inside an object. No maze solver and no curriculum is introduced.

**Changed** (amendment O5, §10): the schedule. The historical key was the layout id alone, so
one source sat in the same place for every episode, and "reach food" and "return to the one
place in this layout where food always is" were the same behaviour. The revised key is::

    (data_namespace, role, world_seed, layout_id, episode)

so the source moves between bouts while every condition sharing a world seed faces exactly
the same physical sequence.

**Added** (amendment O6, the minimum guarantees): a placement may not overlap the body at the
start pose and may not already be in contact with it, or the episode would begin solved. The
resampling is deterministic and bounded, and the number of rejected draws is recorded rather
than hidden.

**Never added**: any criterion involving whether the source happens to be visible from the
start pose, inside the current field of view, or inside the encoded aperture. Placing food
where the agent is about to look is a directional cue delivered through the world instead of
through the input vector, and it is refused here as firmly as a bearing channel would be.

Every field this module produces is **god's-eye and sidecar-only**. Nothing in a
:class:`ScheduledFood` may reach an encoder, an integrator, a predictor, a value head, a
policy or an action score.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

from seed_world import collision as C
from seed_world import phase3f_energy_config as cfg
from seed_world import phase3f_energy_seeds as S
from seed_world.geometry import Point, Polygon, World
from seed_world.morphology import PRIMARY_MORPHOLOGY, MorphologyConfig
from seed_world.provenance import round_field, sha256_of


class FoodPlacementError(RuntimeError):
    """No admissible food position exists for this episode under the placement law."""


class UnreachableFoodError(RuntimeError):
    """A placement passed legality but the body cannot legally occupy its neighbourhood.

    Raised rather than repaired. The amendment forbids silently adding an oracle or curating
    the world, so an unreachable placement stops the pipeline and is reported.
    """


@dataclass(frozen=True)
class ScheduledFood:
    """One episode's food source. Every field here is god's-eye and sidecar-only."""

    role: str
    world_seed: int
    layout_id: str
    episode: int
    center: Point
    radius: float
    schedule_key: str
    resample_count: int
    n_vertices: int = cfg.FOOD_N_VERTICES

    def polygon(self) -> Polygon:
        """The source as an opaque polygon with a deliberately non-distinguishing kind."""
        cx, cy = self.center
        verts = tuple(
            (cx + self.radius * math.cos(2.0 * math.pi * k / self.n_vertices),
             cy + self.radius * math.sin(2.0 * math.pi * k / self.n_vertices))
            for k in range(self.n_vertices))
        return Polygon(vertices=verts, kind=cfg.FOOD_KIND)

    def contact_radius(self, morphology: MorphologyConfig = PRIMARY_MORPHOLOGY) -> float:
        """Centre-to-centre distance at which the body touches the source."""
        return float(morphology.radius + self.radius)

    def is_contact(self, x: float, y: float,
                   morphology: MorphologyConfig = PRIMARY_MORPHOLOGY) -> bool:
        """True when the body disc at ``(x, y)`` touches the source. Environment-only."""
        cx, cy = self.center
        return math.hypot(float(x) - cx, float(y) - cy) <= self.contact_radius(morphology)

    def sidecar_record(self) -> Dict[str, Any]:
        return {"role": self.role, "world_seed": int(self.world_seed),
                "layout_id": self.layout_id, "food_episode_index": int(self.episode),
                "food_position": [round_field(self.center[0]), round_field(self.center[1])],
                "food_radius": round_field(self.radius),
                "food_schedule_key": self.schedule_key,
                "food_resample_count": int(self.resample_count)}


# ---------------------------------------------------------------------------
# Legality — the existing rules, reused.
# ---------------------------------------------------------------------------

def is_legal_center(world: World, x: float, y: float, radius: float) -> Tuple[bool, str]:
    """The inherited placement law, applied to one candidate centre.

    Returns the verdict and the name of the first rule it failed, so a rejection is
    reportable rather than anonymous.
    """
    r = float(radius)
    if not (r + cfg.FOOD_WALL_MARGIN <= x <= world.width - r - cfg.FOOD_WALL_MARGIN):
        return False, "wall_margin_x"
    if not (r + cfg.FOOD_WALL_MARGIN <= y <= world.height - r - cfg.FOOD_WALL_MARGIN):
        return False, "wall_margin_y"
    wall_gap = min(x, y, world.width - x, world.height - y)
    if wall_gap > r + cfg.FOOD_WALL_BAND:
        return False, "outside_boundary_band"
    if world.point_inside_any_object(x, y):
        return False, "centre_inside_object"
    if C.min_surface_clearance(world, x, y) < r + cfg.FOOD_SURFACE_CLEARANCE:
        return False, "surface_clearance"
    return True, ""


def assert_reachable(world: World, center: Point, radius: float, *,
                     morphology: MorphologyConfig = PRIMARY_MORPHOLOGY) -> Dict[str, Any]:
    """Assert the body can legally occupy at least one point in contact with the source.

    Geometric reachability is necessary and not sufficient — the empirical test is the
    exposure guard — but a placement the body provably cannot touch is a defect, and it stops
    the pipeline rather than being quietly resampled into something friendlier.
    """
    cx, cy = float(center[0]), float(center[1])
    contact = float(morphology.radius + float(radius))
    # Probe the contact circle at a fixed, deterministic set of bearings.
    n_probes = 32
    admissible: List[float] = []
    for k in range(n_probes):
        angle = 2.0 * math.pi * k / n_probes
        px = cx + contact * math.cos(angle)
        py = cy + contact * math.sin(angle)
        if C.is_valid_center(world, px, py, morphology.radius):
            admissible.append(round_field(angle))
    if not admissible:
        raise UnreachableFoodError(
            f"no legal body centre exists on the contact circle of a source at "
            f"({cx:.4f}, {cy:.4f}) with radius {radius}; the body could never touch it. "
            "Reported rather than repaired: the amendment forbids adding an oracle or "
            "curating the world.")
    return {"n_probes": n_probes, "n_admissible_body_centres": len(admissible),
            "contact_radius": round_field(contact), "reachable": True}


# ---------------------------------------------------------------------------
# Placement.
# ---------------------------------------------------------------------------

def place_food(world: World, *, role: str, world_seed: int, layout_id: str, episode: int,
               radius: float = cfg.FOOD_RADIUS,
               start_pose: Optional[Tuple[float, float]] = None,
               morphology: MorphologyConfig = PRIMARY_MORPHOLOGY) -> ScheduledFood:
    """Deterministically place one episode's source.

    ``start_pose`` is the body's own start position, supplied by the environment so the two
    minimum guarantees can be enforced: the source may not overlap the body and may not
    already be in contact with it at ``t = 0``. It is used **only** to reject a draw; it never
    biases one toward or away from the agent, and no visibility or field-of-view test exists.

    Resampling is deterministic (one seeded stream, drawn in order) and bounded. The number of
    rejected draws is recorded in the returned object rather than discarded.
    """
    key = S.food_key(role=role, world_seed=int(world_seed), layout_id=layout_id,
                     episode=int(episode))
    rng = S.rng(S.DOMAIN_FOOD, role=role, world_seed=int(world_seed), layout_id=layout_id,
                episode=int(episode))
    r = float(radius)
    lo_x, hi_x = r + cfg.FOOD_WALL_MARGIN, world.width - r - cfg.FOOD_WALL_MARGIN
    lo_y, hi_y = r + cfg.FOOD_WALL_MARGIN, world.height - r - cfg.FOOD_WALL_MARGIN
    if not (hi_x > lo_x and hi_y > lo_y):
        raise FoodPlacementError(
            f"a source of radius {r} does not fit in a {world.width}x{world.height} world")

    return _draw_source(world, rng, radius=r, bounds=(lo_x, hi_x, lo_y, hi_y),
                        start_pose=start_pose, avoid_centers=(), morphology=morphology,
                        role=role, world_seed=int(world_seed), layout_id=layout_id,
                        episode=int(episode), key=key)


def _draw_source(world: World, rng, *, radius: float,
                 bounds: Tuple[float, float, float, float],
                 start_pose: Optional[Tuple[float, float]],
                 avoid_centers: Sequence[Point],
                 morphology: MorphologyConfig,
                 role: str, world_seed: int, layout_id: str, episode: int,
                 key: str) -> ScheduledFood:
    """Draw one admissible source from ``rng``, in the single fixed draw order.

    Extracted so one seeded stream can resolve a whole within-episode succession in order
    without any caller reproducing the acceptance rules. :func:`place_food` passes no
    ``avoid_centers``, so it is byte-for-byte the placement it always was.

    ``avoid_centers`` holds the centres already resolved in this stream; a later source may
    not sit on top of an earlier one. It is a property of the schedule, resolved before the
    bout begins, so it can never depend on where the body happens to be.
    """
    r = float(radius)
    lo_x, hi_x, lo_y, hi_y = bounds
    min_separation = float(morphology.radius + r + cfg.FOOD_START_SEPARATION_MARGIN)
    source_separation = float(2.0 * r + cfg.FOOD_START_SEPARATION_MARGIN)
    rejected = 0
    for _ in range(cfg.FOOD_PLACEMENT_MAX_TRIES):
        x = float(rng.uniform(lo_x, hi_x))
        y = float(rng.uniform(lo_y, hi_y))
        legal, _reason = is_legal_center(world, x, y, r)
        if not legal:
            rejected += 1
            continue
        if start_pose is not None:
            if math.hypot(x - float(start_pose[0]), y - float(start_pose[1])) \
                    < min_separation:
                rejected += 1
                continue
        if any(math.hypot(x - float(cx), y - float(cy)) < source_separation
               for (cx, cy) in avoid_centers):
            rejected += 1
            continue
        assert_reachable(world, (x, y), r, morphology=morphology)
        return ScheduledFood(role=role, world_seed=int(world_seed), layout_id=layout_id,
                             episode=int(episode), center=(x, y), radius=r,
                             schedule_key=key, resample_count=rejected)

    raise FoodPlacementError(
        f"no admissible position for a source of radius {r} in {layout_id!r} episode "
        f"{episode} after {cfg.FOOD_PLACEMENT_MAX_TRIES} draws ({rejected} rejected); widen "
        "the bounded first-stage geometry, never the agent's information")


def predeclare_sequence(world: World, *, role: str, world_seed: int, layout_id: str,
                        episode: int, count: int, radius: float = cfg.FOOD_RADIUS,
                        start_pose: Optional[Tuple[float, float]] = None,
                        morphology: MorphologyConfig = PRIMARY_MORPHOLOGY
                        ) -> List[ScheduledFood]:
    """Resolve one bout's whole succession of sources, in order, before the bout begins.

    Continuous feeding needs more than one source per life: when the organism eats, that
    source is consumed and the next one in this list becomes the active one. The list is
    drawn from the **same** ``(role, world_seed, layout_id, episode)`` food stream in the same
    order, so ``predeclare_sequence(..., count=1)`` is exactly ``place_food(...)`` and the
    historical single-source schedule is a prefix of this one.

    Two properties make the succession a schedule rather than a reward: it is resolved before
    the first transition, and its key excludes the condition, the model, the weights and every
    behavioural quantity — so nothing the organism does can move its own next meal. The
    organism is never told a source's coordinates or identity; it is told nothing at all. The
    only thing that crosses into its life is the contact verdict and the energy that follows.
    """
    n = int(count)
    if n < 1:
        raise FoodPlacementError(f"a bout needs at least one source, not {n}")
    key = S.food_key(role=role, world_seed=int(world_seed), layout_id=layout_id,
                     episode=int(episode))
    rng = S.rng(S.DOMAIN_FOOD, role=role, world_seed=int(world_seed), layout_id=layout_id,
                episode=int(episode))
    r = float(radius)
    lo_x, hi_x = r + cfg.FOOD_WALL_MARGIN, world.width - r - cfg.FOOD_WALL_MARGIN
    lo_y, hi_y = r + cfg.FOOD_WALL_MARGIN, world.height - r - cfg.FOOD_WALL_MARGIN
    if not (hi_x > lo_x and hi_y > lo_y):
        raise FoodPlacementError(
            f"a source of radius {r} does not fit in a {world.width}x{world.height} world")

    out: List[ScheduledFood] = []
    for index in range(n):
        # The first source keeps the historical start-pose guarantees; its successors are
        # drawn against the sources already resolved, never against the body's live position.
        out.append(_draw_source(
            world, rng, radius=r, bounds=(lo_x, hi_x, lo_y, hi_y),
            start_pose=(start_pose if index == 0 else None),
            avoid_centers=tuple(f.center for f in out), morphology=morphology,
            role=role, world_seed=int(world_seed), layout_id=layout_id,
            episode=int(episode), key=key))
    return out


def perception_world(base: World, food: Optional[ScheduledFood]) -> World:
    """The world the EYES see: the layout plus this episode's source."""
    if food is None:
        return base
    return World(width=base.width, height=base.height,
                 objects=tuple(base.objects) + (food.polygon(),))


def collision_world(base: World) -> World:
    """The world the BODY collides with: the layout, unchanged, with no source in it."""
    return base


def assert_food_absent_from_collision_world(base: World, food: ScheduledFood) -> None:
    """Assert the source never entered the collision geometry."""
    poly = food.polygon()
    for obj in collision_world(base).objects:
        if obj.vertices == poly.vertices:
            raise RuntimeError(
                "the food source entered the collision world; it must be non-collidable so "
                "the body walks the unchanged geometry and reaching food is never obstructed "
                "by the food itself")


# ---------------------------------------------------------------------------
# The schedule manifest.
# ---------------------------------------------------------------------------

def build_schedule(worlds: Sequence[Tuple[str, World]], *, role: str, world_seed: int,
                   episodes: int, radius: float = cfg.FOOD_RADIUS,
                   start_poses: Optional[Dict[Tuple[str, int], Tuple[float, float]]] = None,
                   morphology: MorphologyConfig = PRIMARY_MORPHOLOGY
                   ) -> List[ScheduledFood]:
    """Resolve every placement of one ``(role, world_seed)`` before learning begins."""
    out: List[ScheduledFood] = []
    for layout_id, world in worlds:
        for episode in range(int(episodes)):
            start = None if start_poses is None else start_poses.get((layout_id, episode))
            out.append(place_food(world, role=role, world_seed=world_seed,
                                  layout_id=layout_id, episode=episode, radius=radius,
                                  start_pose=start, morphology=morphology))
    return out


def build_schedule_manifest(schedules: Dict[str, Sequence[ScheduledFood]]
                            ) -> Dict[str, Any]:
    """The hashed record of the placement law and every resolved position.

    Keyed by role, so the disjointness of training and evaluation placements is visible in the
    artifact rather than argued for in prose.
    """
    resolved = {role: [f.sidecar_record() for f in sorted(
        items, key=lambda f: (f.layout_id, f.episode))] for role, items in schedules.items()}
    content = {
        "schema": "phase3f_energy_food_schedule",
        "schema_version": cfg.SCHEMA_FOOD_SCHEDULE,
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "data_namespace": cfg.DATA_NAMESPACE,
        "determined_before_learning": True,
        "geometry": {
            "radius": round_field(cfg.FOOD_RADIUS),
            "n_vertices": cfg.FOOD_N_VERTICES,
            "shape": "regular polygon standing in for a disc",
            "polygon_kind": cfg.FOOD_KIND,
            "non_collidable": cfg.FOOD_NON_COLLIDABLE,
            "participates_in_raycasting": True,
            "identity_in_agent_payload": False,
            "unchanged_from_historical_design": True,
        },
        "placement_law": {
            "rng_domain": S.DOMAIN_FOOD,
            "key_components": list(S.DOMAIN_DEPENDENCIES[S.DOMAIN_FOOD]),
            "forbidden_key_components": list(S.FOOD_KEY_FORBIDDEN_COMPONENTS),
            "varies_per_episode": True,
            "wall_margin": cfg.FOOD_WALL_MARGIN,
            "wall_band": cfg.FOOD_WALL_BAND,
            "surface_clearance": cfg.FOOD_SURFACE_CLEARANCE,
            "start_separation_margin": cfg.FOOD_START_SEPARATION_MARGIN,
            "no_initial_overlap": True,
            "no_initial_contact": True,
            "reachability_checked": True,
            "resampling": "deterministic, bounded, counted",
            "max_tries": cfg.FOOD_PLACEMENT_MAX_TRIES,
            "uses_visibility_or_fov": cfg.PLACEMENT_USES_VISIBILITY,
            "uses_condition_or_learned_metric": False,
            "band_is_a_property_of_the_world_not_a_cue": True,
        },
        "contact_rule": "hypot(body_centre - source_centre) <= body_radius + food_radius",
        "contact_computed_by": "the environment, from privileged state (world physics)",
        "crosses_into_learning": "the FED verdict, and nothing else",
        "roles": sorted(resolved),
        "counts": {role: len(items) for role, items in resolved.items()},
        "placements": resolved,
    }
    return {"content": content, "manifest_sha256": sha256_of(content)}


def assert_schedules_paired(a: Sequence[ScheduledFood],
                            b: Sequence[ScheduledFood]) -> Dict[str, Any]:
    """Assert two conditions received bit-identical physical food schedules."""
    ka = [(f.layout_id, f.episode, f.center, f.radius) for f in a]
    kb = [(f.layout_id, f.episode, f.center, f.radius) for f in b]
    if ka != kb:
        first = next((i for i, (x, y) in enumerate(zip(ka, kb)) if x != y), len(ka))
        raise RuntimeError(
            f"paired conditions received different food schedules; first divergence at "
            f"index {first}. A condition-dependent placement would hand one arm an easier "
            "world than another.")
    return {"n_placements": len(ka), "identical": True,
            "distinct_positions": len({f.center for f in a})}


def assert_roles_disjoint(schedules: Dict[str, Sequence[ScheduledFood]]) -> Dict[str, Any]:
    """Assert no evaluation placement was ever seen during training."""
    train = {(f.layout_id, f.center) for f in schedules.get(cfg.ROLE_TRAINING, ())}
    evaluate = {(f.layout_id, f.center) for f in schedules.get(cfg.ROLE_EVALUATION, ())}
    shared = train & evaluate
    if shared:
        raise RuntimeError(
            f"{len(shared)} evaluation placements were also training placements; evaluation "
            "placements must be unseen during training")
    train_layouts = {f.layout_id for f in schedules.get(cfg.ROLE_TRAINING, ())}
    eval_layouts = {f.layout_id for f in schedules.get(cfg.ROLE_EVALUATION, ())}
    if train_layouts & eval_layouts:
        raise RuntimeError("training and evaluation layouts overlap")
    return {"training_placements": len(train), "evaluation_placements": len(evaluate),
            "shared": 0, "layouts_disjoint": True, "placements_unseen_in_training": True}


__all__ = [
    "FoodPlacementError", "UnreachableFoodError", "ScheduledFood", "is_legal_center",
    "assert_reachable", "place_food", "perception_world", "collision_world",
    "assert_food_absent_from_collision_world", "predeclare_sequence", "build_schedule",
    "build_schedule_manifest",
    "assert_schedules_paired", "assert_roles_disjoint",
]
