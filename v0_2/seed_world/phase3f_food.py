"""The minimal food primitive: one source per layout, sensed like everything else.

What a food source **is** (contract §4):

* one per registered layout, placed deterministically from the dedicated ``food`` RNG
  domain, which depends on the layout id and on nothing else;
* an opaque regular polygon standing in for a disc, added to the SAME static surface
  geometry every wall and obstacle uses, so it occludes rays and is rendered through the
  ordinary first-person path;
* **non-collidable**, exactly as the Phase 3-D/3-E perceptual object: it does not enter the
  collision world. The random-walk baseline therefore moves through the unchanged geometry,
  and "reaching food" is never obstructed by the food itself;
* physically reachable, tested **empirically** by the exposure guard rather than asserted
  geometrically.

What a food source is **not**: it carries no identity, no ``kind`` a downstream consumer
could read, no label, no colour channel, and no privileged marker. Its polygon is built with
``kind = "polygon"`` — the same neutral default every other shape helper would produce —
because ``Polygon.kind`` is a debug-only god's-eye field and the agent's own contract is the
distance vector alone (``geometry.Polygon``, ``raycasting.EyePercept``).

Contact is computed by the ENVIRONMENT from privileged state, which is legitimate: it is
world physics, the same place impenetrability and collision already live. Only the resulting
hunger change crosses into the agent's learning path (contract §3.3, §5).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple

import numpy as np

from seed_world import collision as C
from seed_world import phase3f_config as cfg
from seed_world import phase3f_seeds as S
from seed_world.geometry import Point, Polygon, World
from seed_world.morphology import MorphologyConfig, PRIMARY_MORPHOLOGY
from seed_world.provenance import round_field, sha256_of


class FoodPlacementError(RuntimeError):
    """No admissible food position exists for this layout under the placement law."""


@dataclass(frozen=True)
class FoodSource:
    """One food source. Every field here is **god's-eye** and sidecar-only.

    Nothing in this object may reach an encoder, an integrator, a predictor, a value head, a
    policy, or an action score. It is handed to the environment, which uses it to render the
    world and to decide contact, and to the audit sidecar, which records it.
    """

    layout_id: str
    center: Point
    radius: float
    n_vertices: int = cfg.FOOD_N_VERTICES

    def polygon(self) -> Polygon:
        """The source as an opaque polygon, with a deliberately non-distinguishing kind."""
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
        """The god's-eye record. Every key here is in ``cfg.SIDECAR_ONLY_FIELDS``."""
        return {"layout_id": self.layout_id,
                "food_position": [round_field(self.center[0]), round_field(self.center[1])],
                "food_radius": round_field(self.radius),
                "food_polygon": [[round_field(x), round_field(y)]
                                 for x, y in self.polygon().vertices]}


# ---------------------------------------------------------------------------
# Placement.
# ---------------------------------------------------------------------------

def place_food(world: World, layout_id: str, radius: float, *,
               morphology: MorphologyConfig = PRIMARY_MORPHOLOGY) -> FoodSource:
    """Deterministically place the single source of ``layout_id``.

    The RNG comes from the ``food`` domain keyed on the layout id alone, so the source sits
    in the same place for every role, seed, episode and condition — no condition can be
    handed an easier world than another.

    The placement law (contract §4, §7.2):

    * the whole source stays inside the world by ``FOOD_WALL_MARGIN``;
    * it sits within ``radius + FOOD_WALL_BAND`` of a wall — a property of the world, never a
      cue, and the region the bounded random walk actually occupies;
    * it keeps ``FOOD_SURFACE_CLEARANCE`` off every static surface, so it is neither buried
      in an obstacle nor fused with a wall;
    * its centre is not inside an existing object.
    """
    rng = S.rng(S.DOMAIN_FOOD, layout_id=layout_id)
    r = float(radius)
    lo_x, hi_x = r + cfg.FOOD_WALL_MARGIN, world.width - r - cfg.FOOD_WALL_MARGIN
    lo_y, hi_y = r + cfg.FOOD_WALL_MARGIN, world.height - r - cfg.FOOD_WALL_MARGIN
    if not (hi_x > lo_x and hi_y > lo_y):
        raise FoodPlacementError(
            f"a source of radius {r} does not fit in a {world.width}x{world.height} world")

    for _ in range(cfg.FOOD_PLACEMENT_MAX_TRIES):
        x = float(rng.uniform(lo_x, hi_x))
        y = float(rng.uniform(lo_y, hi_y))
        wall_gap = min(x, y, world.width - x, world.height - y)
        if wall_gap > r + cfg.FOOD_WALL_BAND:
            continue
        if world.point_inside_any_object(x, y):
            continue
        if C.min_surface_clearance(world, x, y) < r + cfg.FOOD_SURFACE_CLEARANCE:
            continue
        return FoodSource(layout_id=layout_id, center=(x, y), radius=r)

    raise FoodPlacementError(
        f"no admissible position for a source of radius {r} in {layout_id!r} after "
        f"{cfg.FOOD_PLACEMENT_MAX_TRIES} draws; widen the bounded first-stage geometry, "
        "never the agent's information")


def perception_world(base: World, food: Optional[FoodSource]) -> World:
    """The world the EYES see: the layout plus the source, as ordinary surface geometry.

    The collision world is deliberately not this one — see :func:`collision_world`. Keeping
    them apart is what makes the source non-collidable while still fully visible.
    """
    if food is None:
        return base
    return World(width=base.width, height=base.height,
                 objects=tuple(base.objects) + (food.polygon(),))


def collision_world(base: World) -> World:
    """The world the BODY collides with: the layout, unchanged, with no source in it."""
    return base


def assert_food_absent_from_collision_world(base: World, food: FoodSource) -> None:
    """Assert the source never entered the collision geometry."""
    poly = food.polygon()
    for obj in collision_world(base).objects:
        if obj.vertices == poly.vertices:
            raise RuntimeError(
                "the food source entered the collision world; it must be non-collidable so "
                "the guard measures the unchanged random walk in the unchanged geometry")


def build_food_manifest(radius: float, placements: Dict[str, FoodSource]) -> Dict[str, Any]:
    """The hashed record of the placement law and every resolved position."""
    content = {
        "schema": "phase3f_food_manifest",
        "schema_version": cfg.SCHEMA_FOOD,
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "one_source_per_layout": True,
        "radius": round_field(float(radius)),
        "n_vertices": cfg.FOOD_N_VERTICES,
        "shape": "regular polygon standing in for a disc",
        "polygon_kind": cfg.FOOD_KIND,
        "identity_in_agent_payload": False,
        "non_collidable": cfg.FOOD_NON_COLLIDABLE,
        "participates_in_raycasting": cfg.FOOD_PARTICIPATES_IN_RAYCASTING,
        "placement_law": {
            "rng_domain": S.DOMAIN_FOOD,
            "rng_depends_on": list(S.DOMAIN_DEPENDENCIES[S.DOMAIN_FOOD]),
            "wall_margin": cfg.FOOD_WALL_MARGIN,
            "wall_band": cfg.FOOD_WALL_BAND,
            "surface_clearance": cfg.FOOD_SURFACE_CLEARANCE,
            "max_tries": cfg.FOOD_PLACEMENT_MAX_TRIES,
            "band_is_a_property_of_the_world_not_a_cue": True,
        },
        "contact_rule": "hypot(body_centre - source_centre) <= body_radius + food_radius",
        "contact_computed_by": "the environment, from privileged state (world physics)",
        "crosses_into_learning": "the resulting hunger change, and nothing else",
        "placements": {lid: placements[lid].sidecar_record()
                       for lid in sorted(placements)},
    }
    return {"content": content, "manifest_sha256": sha256_of(content)}


def contact_geometry_report(world: World, food: FoodSource,
                            morphology: MorphologyConfig = PRIMARY_MORPHOLOGY
                            ) -> Dict[str, Any]:
    """God's-eye descriptive geometry of one placement, for the guard artifact only."""
    cx, cy = food.center
    return {
        "layout_id": food.layout_id,
        "food_position": [round_field(cx), round_field(cy)],
        "food_radius": round_field(food.radius),
        "contact_radius": round_field(food.contact_radius(morphology)),
        "wall_gap": round_field(min(cx, cy, world.width - cx, world.height - cy)),
        "min_surface_clearance": round_field(C.min_surface_clearance(world, cx, cy)),
        "contact_disc_area_fraction": round_field(
            math.pi * food.contact_radius(morphology) ** 2 / (world.width * world.height)),
    }


__all__ = [
    "FoodPlacementError", "FoodSource", "place_food", "perception_world", "collision_world",
    "assert_food_absent_from_collision_world", "build_food_manifest",
    "contact_geometry_report",
]
