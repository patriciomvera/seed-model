"""Standalone value selector for a single current relative-motion candidate.

This module is intentionally below controller authority: it neither calls the ROM nor advances
tracking, physics, or memory completion.  A later integration may invoke it only at the existing
visible-target interaction boundary after higher priorities have arbitrated.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Optional, Sequence, Tuple

import numpy as np

from .associative_memory import AssociationKey
from .instinct import _directed_action
from .relative_motion_memory import (
    DEFAULT_RELATIVE_MOTION_ACTION_CONFIG, RelativeMotionAction, RelativeMotionActionConfig,
    RelativeMotionActionState, relative_motion_action_key, relative_motion_action_score,
    validate_relative_motion_action_state,
)
from .visual_guidance import (VisualGuidanceInput, proposal_for_current_candidate,
                              validate_current_candidate)
from .visual_orientation import CompactSurfaceObservation
from .visual_prediction import VisualSurfacePrediction, predict_one_step


@dataclass(frozen=True)
class RelativeMotionSelectorConfig:
    """Selection-only settings.

    ``exploration_probability=0.10`` is an engineering reference, not an optimized policy.
    On an eligible call with positive probability, the selector draws ``rng.random()`` once; if
    that draw is below the probability, it then draws ``rng.integers(n_unique_alternatives)``.
    Disabled exploration and every fallback consume no selector RNG. ``frozen_values`` provides
    a matched neutral-value selection mode without mutating or querying acquired values.
    """

    exploration_probability: float = 0.10
    frozen_values: bool = False

    def __post_init__(self) -> None:
        if (not math.isfinite(float(self.exploration_probability))
                or not 0.0 <= self.exploration_probability <= 1.0):
            raise ValueError("exploration_probability must be finite and in [0, 1]")


DEFAULT_RELATIVE_MOTION_SELECTOR_CONFIG = RelativeMotionSelectorConfig()


@dataclass(frozen=True)
class RelativeMotionAlternative:
    """One deduplicated legal physical alternative and the exact key used to score it."""

    action: RelativeMotionAction
    key: AssociationKey
    score: float


@dataclass(frozen=True)
class RelativeMotionSelection:
    """Immutable selector result; an ineligible result leaves memory and RNG untouched."""

    eligible: bool
    fallback_reason: Optional[str]
    candidate_transition_index: int
    candidate_ordinal: int
    alternatives: Tuple[RelativeMotionAlternative, ...]
    selected_action: Optional[RelativeMotionAction]
    selected_key: Optional[AssociationKey]
    used_exploration: bool
    memory_state: RelativeMotionActionState


def _not_applicable(candidate: CompactSurfaceObservation, reason: str,
                    memory_state: RelativeMotionActionState) -> RelativeMotionSelection:
    return RelativeMotionSelection(False, reason, candidate.transition_index, candidate.ordinal,
                                   (), None, None, False, memory_state)


def _alternatives(approach: Tuple[float, float]) -> Tuple[RelativeMotionAction, ...]:
    """Construct the three requested actions, retaining only the first exact physical command."""
    raw = (RelativeMotionAction("approach", approach),
           RelativeMotionAction("reorientation", (float(approach[0]), 0.0)),
           RelativeMotionAction("wait", (0.0, 0.0)))
    deduplicated = []
    seen = set()
    for action in raw:
        command = action.command
        if command in seen:
            continue
        seen.add(command)
        # The zero-turn reorientation is physically wait, so give its one retained entry the
        # canonical wait label rather than creating a label-only competing alternative.
        if command == (0.0, 0.0):
            action = RelativeMotionAction("wait", command)
        deduplicated.append(action)
    return tuple(deduplicated)


def select_relative_motion_action(*, candidate: CompactSurfaceObservation,
                                  guidance: VisualGuidanceInput, ray_profiles: Sequence[np.ndarray],
                                  energy: float, memory_state: RelativeMotionActionState,
                                  rng: Any,
                                  memory_config: RelativeMotionActionConfig = DEFAULT_RELATIVE_MOTION_ACTION_CONFIG,
                                  selector_config: RelativeMotionSelectorConfig = DEFAULT_RELATIVE_MOTION_SELECTOR_CONFIG
                                  ) -> RelativeMotionSelection:
    """Select among one candidate's legal actions from acquired values or matched neutral values.

    A current uniquely matched, valid estimate is required. Missing, ambiguous, initialized, or
    replaced estimates return a normal explicit fallback. Structural evidence errors raise before
    selector RNG use. The function only retrieves values; callers must later credit the returned
    ``selected_key`` if final authority actually executes it.
    """
    if not isinstance(candidate, CompactSurfaceObservation):
        raise TypeError("candidate must be a CompactSurfaceObservation")
    if not isinstance(selector_config, RelativeMotionSelectorConfig):
        raise TypeError("selector_config must be a RelativeMotionSelectorConfig")
    validate_relative_motion_action_state(memory_state, memory_config)
    current = validate_current_candidate(guidance=guidance, candidate=candidate, ray_profiles=ray_profiles)
    if current is None:
        return _not_applicable(candidate, "tracking_unavailable", memory_state)
    estimate = guidance.update.estimate
    if not estimate.observed or estimate.correspondence != "matched" or not estimate.valid:
        return _not_applicable(candidate, f"tracking_{estimate.correspondence}", memory_state)
    prediction: VisualSurfacePrediction = predict_one_step(update=guidance.update)
    if not prediction.available:
        return _not_applicable(candidate, "prediction_unavailable", memory_state)
    # Reuse guidance's established lead and inherited discrete approach support.  It returns None
    # for observed rest and for a quantized no-op, both of which remain eligible here.
    proposal = proposal_for_current_candidate(guidance=guidance, candidates=(candidate.segment,),
                                              ray_profiles=ray_profiles)
    approach = (proposal.guided_action if proposal is not None
                else _directed_action(candidate.segment.center_bearing_rad))
    actions = _alternatives(approach)
    # Construction validates every exact command and every motion field before value retrieval/RNG.
    prepared = tuple((action, relative_motion_action_key(candidate=candidate, tracking=guidance.update,
                                                          prediction=prediction, energy=energy,
                                                          action=action, config=memory_config))
                     for action in actions)
    memory = memory_state
    alternatives = []
    for action, key in prepared:
        if selector_config.frozen_values:
            value = 0.0
        else:
            value, memory = relative_motion_action_score(memory, key, memory_config)
        alternatives.append(RelativeMotionAlternative(action, key, value))
    alternatives_tuple = tuple(alternatives)
    # Equal values deterministically retain the inherited approach, which is first in construction.
    selected_index = min(range(len(alternatives_tuple)), key=lambda index: (-alternatives_tuple[index].score, index))
    used_exploration = False
    if selector_config.exploration_probability > 0.0:
        if float(rng.random()) < selector_config.exploration_probability:
            selected_index = int(rng.integers(len(alternatives_tuple)))
            used_exploration = True
    selected = alternatives_tuple[selected_index]
    return RelativeMotionSelection(True, None, candidate.transition_index, candidate.ordinal,
                                   alternatives_tuple, selected.action, selected.key,
                                   used_exploration, memory)


__all__ = ["RelativeMotionSelectorConfig", "DEFAULT_RELATIVE_MOTION_SELECTOR_CONFIG",
           "RelativeMotionAlternative", "RelativeMotionSelection", "select_relative_motion_action"]
