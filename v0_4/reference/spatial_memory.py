"""One opt-in acquired food-place anchor and bounded return working state."""
from __future__ import annotations
from dataclasses import dataclass
import math
from .orientation import OrientationState
from .policy import MAX_TURN_DEG, MIN_FORWARD

ANCHOR_MAX_AGE = 256
RETURN_MAX_STEPS = 64
ARRIVAL_TOLERANCE = 0.5

@dataclass(frozen=True)
class FoodPlaceAnchor:
    x: float; y: float; gain: float; updated_transition: int

@dataclass(frozen=True)
class ReturnState:
    remaining: int = 0
    active: bool = False

def eligible(anchor, completed):
    return anchor is not None and completed - anchor.updated_transition <= ANCHOR_MAX_AGE

def directed_action(anchor, orientation):
    dx, dy = anchor.x-orientation.x, anchor.y-orientation.y
    distance=math.hypot(dx,dy)
    if distance <= ARRIVAL_TOLERANCE:
        return (math.radians(MAX_TURN_DEG), MIN_FORWARD), True
    bearing=math.atan2(dy,dx); offset=(bearing-orientation.heading_rad+math.pi)%(2*math.pi)-math.pi
    return (max(-math.radians(MAX_TURN_DEG),min(math.radians(MAX_TURN_DEG),offset)), MIN_FORWARD), False

def update(anchor, state, *, orientation, transition, gain, used_return):
    """Acquire after orientation integration; positive gain replaces and ends any attempt."""
    if gain > 0:
        return FoodPlaceAnchor(orientation.x,orientation.y,gain,transition), ReturnState()
    if not eligible(anchor, transition): return None, ReturnState()
    if state.active:
        remaining=state.remaining-1
        return (None,ReturnState()) if remaining <= 0 else (anchor,ReturnState(remaining,True))
    if used_return: return anchor, ReturnState(RETURN_MAX_STEPS-1,True)
    return anchor,state

__all__=['ANCHOR_MAX_AGE','RETURN_MAX_STEPS','ARRIVAL_TOLERANCE','FoodPlaceAnchor','ReturnState','eligible','directed_action','update']
