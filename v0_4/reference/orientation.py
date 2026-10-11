"""Opt-in ideal bodily-motion sensing and newborn-relative orientation state."""
from __future__ import annotations
import math
from dataclasses import dataclass
from .pose import BodyPose

@dataclass(frozen=True)
class BodilyMotion:
    """Completed physical motion expressed in pre-transition body axes."""
    forward: float
    lateral: float
    rotation_rad: float

@dataclass(frozen=True)
class OrientationState:
    """Organism-owned displacement and heading relative to its birth orientation."""
    x: float = 0.0
    y: float = 0.0
    heading_rad: float = 0.0

def wrap_angle(angle: float) -> float:
    """Wrap radians to [-pi, pi)."""
    return (float(angle) + math.pi) % (2.0 * math.pi) - math.pi

def bodily_motion(before: BodyPose, after: BodyPose) -> BodilyMotion:
    """Adapt resolved simulator poses into explicitly permitted ideal body feedback."""
    dx, dy = after.x - before.x, after.y - before.y
    hx, hy = before.h; lx, ly = before.left
    return BodilyMotion(dx * hx + dy * hy, dx * lx + dy * ly, after.heading - before.heading)

def integrate(state: OrientationState, motion: BodilyMotion) -> OrientationState:
    """Integrate one completed body-frame measurement without a second body rotation."""
    c, s = math.cos(state.heading_rad), math.sin(state.heading_rad)
    return OrientationState(state.x + c * motion.forward - s * motion.lateral,
                            state.y + s * motion.forward + c * motion.lateral,
                            wrap_angle(state.heading_rad + motion.rotation_rad))

__all__ = ["BodilyMotion", "OrientationState", "wrap_angle", "bodily_motion", "integrate"]
