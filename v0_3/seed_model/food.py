"""Physical food contact for the v0.3 technical foundation.

Food is environment state. Its coordinates and identity are never passed to the instinct.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .pose import BodyPose

INHERITED_FOOD_RADIUS = 1.8


@dataclass(frozen=True)
class Food:
    """One observer/environment-resolved food source, not an organism-facing signal."""

    x: float
    y: float
    radius: float = INHERITED_FOOD_RADIUS
    identifier: str = "environment-food"


def is_contacting(pose: BodyPose, body_radius: float, food: Food) -> bool:
    """Return whether the physical body disc touches the food disc."""
    return math.hypot(pose.x - food.x, pose.y - food.y) <= float(body_radius) + float(food.radius)
