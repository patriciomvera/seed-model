"""Bounded local associative outcomes for the first v0.3 memory candidate.

This module has no simulator imports.  Its keys are constructed only from local ray profiles,
candidate geometry, an issued approach command, and the organism's energy.  Values are updated
only after a completed bodily energy transition.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional, Sequence, Tuple

import numpy as np

from .instinct import Segment


AssociationKey = Tuple[int, ...]

SCENE_CONTEXT_V1 = "scene_context_v1"
CANDIDATE_LOCAL_V1 = "candidate_local_v1"
RELATIVE_MOTION_ACTION_V1 = "relative_motion_action_v1"
# The third name is accepted at this configuration boundary so that attempts to route it
# through the historical controller fail explicitly there, before ROM or RNG use.  Its keys
# and state live in ``relative_motion_memory`` and are never interpreted here.
SUPPORTED_REPRESENTATIONS = (SCENE_CONTEXT_V1, CANDIDATE_LOCAL_V1, RELATIVE_MOTION_ACTION_V1)


@dataclass(frozen=True)
class AssociativeMemoryConfig:
    """Fixed engineering configuration, not an S0-optimized scientific parameter set."""

    capacity: int = 16
    pooling_bins_per_eye: int = 4
    distance_max: float = 20.0
    distance_bins: int = 8
    bearing_bins: int = 12
    width_bins: int = 8
    energy_bins: int = 4
    learning_rate: float = 0.5
    trace_horizon: int = 3
    trace_decay: float = 0.5
    retention_max_age: int = 12
    representation: str = SCENE_CONTEXT_V1

    def __post_init__(self) -> None:
        if self.capacity < 1 or self.pooling_bins_per_eye < 1:
            raise ValueError("association capacity and pooling bins must be positive")
        if self.distance_max <= 0 or min(self.distance_bins, self.bearing_bins, self.width_bins, self.energy_bins) < 1:
            raise ValueError("association quantization bounds and bin counts must be positive")
        if not 0 < self.learning_rate <= 1 or not 0 < self.trace_decay <= 1:
            raise ValueError("learning rate and trace decay must be in (0, 1]")
        if self.trace_horizon < 1 or self.retention_max_age < 0:
            raise ValueError("trace horizon must be positive and retention age non-negative")
        if self.representation not in SUPPORTED_REPRESENTATIONS:
            raise ValueError(f"unsupported associative representation: {self.representation!r}")


DEFAULT_ASSOCIATIVE_CONFIG = AssociativeMemoryConfig()


@dataclass(frozen=True)
class AssociationEntry:
    """One retained local association and its deterministic update timestamp."""

    key: AssociationKey
    value: float
    last_update_transition: int


@dataclass(frozen=True)
class TraceOccurrence:
    """One eligible issued-approach key, with age measured in completed transitions."""

    key: AssociationKey
    age: int


@dataclass(frozen=True)
class AssociativeMemoryState:
    """All bounded learner state for one organism lifetime."""

    entries: Tuple[AssociationEntry, ...] = ()
    trace: Tuple[TraceOccurrence, ...] = ()
    completed_transitions: int = 0
    query_count: int = 0
    update_count: int = 0
    representation: str = SCENE_CONTEXT_V1


@dataclass(frozen=True)
class MemoryUpdate:
    """Observer-safe compact description of one completed update, never a controller input."""

    reward: float
    credited_keys: Tuple[AssociationKey, ...]
    credit_fractions: Tuple[float, ...]
    evicted_key: Optional[AssociationKey]


def new_memory_state(config: AssociativeMemoryConfig = DEFAULT_ASSOCIATIVE_CONFIG) -> AssociativeMemoryState:
    """Return empty, independently owned acquired memory for a newborn lifetime."""
    return AssociativeMemoryState(representation=config.representation)


def validate_state_representation(state: AssociativeMemoryState, config: AssociativeMemoryConfig) -> None:
    """Reject state from a different key format rather than reinterpreting its entries."""
    if state.representation != config.representation:
        raise ValueError("associative memory state representation does not match configuration")


def _quantize(value: float, low: float, high: float, bins: int) -> int:
    clipped = min(high, max(low, float(value)))
    if clipped == high:
        return bins - 1
    return int((clipped - low) * bins / (high - low))


def _pool_profile(profile: np.ndarray, config: AssociativeMemoryConfig) -> Tuple[int, ...]:
    values = np.asarray(profile, dtype=float).reshape(-1)
    if values.size < config.pooling_bins_per_eye or not np.all(np.isfinite(values)):
        raise ValueError("each local ray profile needs finite values for ordered pooling")
    # array_split preserves angular order and includes both edges in the fixed pooled field.
    return tuple(_quantize(float(np.mean(part)), 0.0, config.distance_max, config.distance_bins)
                 for part in np.array_split(values, config.pooling_bins_per_eye))


def association_key(ray_profiles: Sequence[np.ndarray], energy: float, candidate: Segment,
                    action: Tuple[float, float], config: AssociativeMemoryConfig = DEFAULT_ASSOCIATIVE_CONFIG
                    ) -> AssociationKey:
    """Construct the deterministic bounded local key for one proposed approach action.

    The key is ``left pools, right pools, candidate bearing/distance/width, turn, forward,
    energy``.  Distances use inherited world-length ray units clipped to ``distance_max``;
    bearings cover [-pi/2, pi/2], widths [0, pi], turn [-pi/2, pi/2], forward [0, 1], and
    energy [0, 1].  No scene-wide quantity, food attribute, or simulator value is accepted.
    """
    if config.representation == RELATIVE_MOTION_ACTION_V1:
        raise ValueError("relative_motion_action_v1 requires the dedicated relative-motion key boundary")
    if len(ray_profiles) != 2:
        raise ValueError("an association key requires exactly two ordered eye profiles")
    geometry = (
        _quantize(candidate.center_bearing_rad, -np.pi / 2.0, np.pi / 2.0, config.bearing_bins),
        _quantize(candidate.min_distance, 0.0, config.distance_max, config.distance_bins),
        _quantize(candidate.width_rad, 0.0, np.pi, config.width_bins),
        _quantize(action[0], -np.pi / 2.0, np.pi / 2.0, config.bearing_bins),
        _quantize(action[1], 0.0, 1.0, config.energy_bins),
        _quantize(energy, 0.0, 1.0, config.energy_bins),
    )
    if config.representation == SCENE_CONTEXT_V1:
        left = _pool_profile(ray_profiles[0], config)
        right = _pool_profile(ray_profiles[1], config)
        return left + right + geometry
    return geometry


def score(state: AssociativeMemoryState, key: AssociationKey,
          config: AssociativeMemoryConfig = DEFAULT_ASSOCIATIVE_CONFIG) -> tuple[float, AssociativeMemoryState]:
    """Return a neutral score for absent/expired entries; retrieval never refreshes retention."""
    validate_state_representation(state, config)
    entry = next((item for item in state.entries if item.key == key), None)
    expired = entry is None or state.completed_transitions - entry.last_update_transition > config.retention_max_age
    return (0.0 if expired else float(entry.value),
            AssociativeMemoryState(entries=state.entries, trace=state.trace,
                                   completed_transitions=state.completed_transitions,
                                   query_count=state.query_count + 1, update_count=state.update_count,
                                   representation=state.representation))


def _expired(entries: Iterable[AssociationEntry], transition: int, config: AssociativeMemoryConfig
             ) -> Tuple[AssociationEntry, ...]:
    return tuple(item for item in entries if transition - item.last_update_transition <= config.retention_max_age)


def update_after_transition(state: AssociativeMemoryState, *, issued_approach_key: Optional[AssociationKey],
                            energy_before: float, energy_after: float,
                            config: AssociativeMemoryConfig = DEFAULT_ASSOCIATIVE_CONFIG
                            ) -> tuple[AssociativeMemoryState, MemoryUpdate]:
    """Age the finite trace and apply the declared normalized delayed-energy update once.

    Existing trace occurrences age on every completed transition.  The current issued approach
    is then appended at age zero.  Duplicate keys receive the summed lambda**age weight divided
    by the total trace weight, and each distinct key is updated once.
    """
    validate_state_representation(state, config)
    transition = state.completed_transitions + 1
    entries = list(_expired(state.entries, transition, config))
    trace = [TraceOccurrence(item.key, item.age + 1) for item in state.trace
             if item.age + 1 < config.trace_horizon]
    if issued_approach_key is not None:
        trace.append(TraceOccurrence(issued_approach_key, 0))
    reward = float(energy_after) - float(energy_before)
    weights: dict[AssociationKey, float] = {}
    for item in trace:
        weights[item.key] = weights.get(item.key, 0.0) + config.trace_decay ** item.age
    total = sum(weights.values())
    fractions = {key: weight / total for key, weight in weights.items()} if total else {}
    by_key = {item.key: item for item in entries}
    evicted: Optional[AssociationKey] = None
    for key in sorted(fractions):
        prior = by_key.get(key)
        if prior is None and len(by_key) >= config.capacity:
            victim = min(by_key.values(), key=lambda item: (item.last_update_transition, item.key))
            del by_key[victim.key]
            evicted = victim.key
        old = 0.0 if prior is None else prior.value
        by_key[key] = AssociationEntry(key=key,
                                       value=old + config.learning_rate * fractions[key] * (reward - old),
                                       last_update_transition=transition)
    entries_out = tuple(sorted(by_key.values(), key=lambda item: item.key))
    next_state = AssociativeMemoryState(entries=entries_out, trace=tuple(trace),
                                        completed_transitions=transition,
                                        query_count=state.query_count,
                                        update_count=state.update_count + (1 if fractions else 0),
                                        representation=state.representation)
    return next_state, MemoryUpdate(reward=reward, credited_keys=tuple(sorted(fractions)),
                                    credit_fractions=tuple(fractions[key] for key in sorted(fractions)),
                                    evicted_key=evicted)


__all__ = ["AssociationKey", "SCENE_CONTEXT_V1", "CANDIDATE_LOCAL_V1", "RELATIVE_MOTION_ACTION_V1", "SUPPORTED_REPRESENTATIONS",
           "AssociativeMemoryConfig", "DEFAULT_ASSOCIATIVE_CONFIG",
           "AssociationEntry", "TraceOccurrence", "AssociativeMemoryState", "MemoryUpdate",
           "new_memory_state", "validate_state_representation", "association_key", "score",
           "update_after_transition"]
