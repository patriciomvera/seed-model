"""Bounded innate recovery from repeated collision-resolved locomotion failure."""
from __future__ import annotations
from dataclasses import dataclass
import math
from .orientation import BodilyMotion
from .policy import MAX_TURN_DEG, MIN_FORWARD

BLOCKED_RATIO = 0.10
BLOCKED_TOLERANCE = 1.0e-6
BLOCKED_REQUIRED = 2
RECOVERY_STEPS = 4

@dataclass(frozen=True)
class RecoveryState:
    """Fixed-size innate working state, reset independently at birth."""
    blocked_count: int = 0
    turn_sign: int = 1
    remaining: int = 0

def new_recovery_state() -> RecoveryState: return RecoveryState()

def active(state: RecoveryState) -> bool: return state.remaining > 0

def action(state: RecoveryState) -> tuple[float, float]:
    """Use inherited motor limits with a committed deterministic turn direction."""
    return state.turn_sign * math.radians(MAX_TURN_DEG), MIN_FORWARD

def update(state: RecoveryState, *, expected_forward: float, issued_turn: float,
           motion: BodilyMotion) -> RecoveryState:
    """Update once from completed body feedback; progress exits a bout immediately.

    A command is blocked only when its weakness-adjusted expected translation is positive and
    total measured translation is below ten percent of that expectation (plus tolerance).
    The first blocked event chooses the opposite of the failed turn; a zero-turn tie is right.
    """
    progress = math.hypot(motion.forward, motion.lateral)
    attempted = expected_forward > BLOCKED_TOLERANCE
    blocked = attempted and progress < max(BLOCKED_TOLERANCE, BLOCKED_RATIO * expected_forward)
    if active(state):
        if not blocked:
            return RecoveryState(turn_sign=state.turn_sign)
        remaining = state.remaining - 1
        return RecoveryState(blocked_count=0, turn_sign=state.turn_sign, remaining=max(0, remaining))
    if not blocked:
        return RecoveryState(turn_sign=state.turn_sign)
    count = state.blocked_count + 1
    sign = -1 if issued_turn >= 0.0 else 1
    if count >= BLOCKED_REQUIRED:
        return RecoveryState(turn_sign=sign, remaining=RECOVERY_STEPS)
    return RecoveryState(blocked_count=count, turn_sign=sign)

__all__ = ["BLOCKED_RATIO", "BLOCKED_TOLERANCE", "BLOCKED_REQUIRED", "RECOVERY_STEPS",
           "RecoveryState", "new_recovery_state", "active", "action", "update"]
