"""ROM-preserving controller with a narrow associative approach-selection opening."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any, Optional, Sequence, Tuple

import numpy as np

from .associative_memory import (AssociativeMemoryConfig, AssociativeMemoryState, AssociationKey,
                                 DEFAULT_ASSOCIATIVE_CONFIG, MemoryUpdate, association_key,
                                 new_memory_state, score, update_after_transition,
                                 validate_state_representation, RELATIVE_MOTION_ACTION_V1)
from .instinct import (InstinctDecision, InstinctState, MODE_APPROACH, Segment, _directed_action,
                       decide, read_local_field)
from .visual_guidance import GuidanceProposal, VisualGuidanceInput, proposal_for_current_candidate


@dataclass(frozen=True)
class CandidateScore:
    """Observer diagnostic for a local candidate query, never fed back to the controller."""

    key: AssociationKey
    score: float


@dataclass(frozen=True)
class CandidateProposal:
    """Observer attribution for an inherited candidate before associative scoring."""

    segment: Segment
    original_action: Tuple[float, float]
    proposed_action: Tuple[float, float]
    guidance_eligible: bool


@dataclass(frozen=True)
class ControllerDecision:
    """One local selection with the ROM proposal kept distinct from the final action."""

    rom_decision: InstinctDecision
    decision: InstinctDecision
    selected_key: Optional[AssociationKey]
    selection_source: str
    candidate_scores: Tuple[CandidateScore, ...]
    retrieval_hits: int
    memory_state: AssociativeMemoryState
    candidate_proposals: Tuple[CandidateProposal, ...] = ()
    selected_candidate: Optional[Segment] = None


@dataclass(frozen=True)
class AssociativeController:
    """A first memory controller; ROM modes stay authoritative.

    When disabled, this follows the same candidate enumeration and directed-action path while
    returning neutral scores and retaining no associations or trace.  It consumes no random
    draws beyond the single inherited ROM call.
    """

    enabled: bool = True
    memory_config: AssociativeMemoryConfig = DEFAULT_ASSOCIATIVE_CONFIG

    def new_memory_state(self) -> AssociativeMemoryState:
        """Create empty bounded learner state for one independent lifetime."""
        return new_memory_state(self.memory_config)

    @staticmethod
    def _candidates(ray_profiles: Sequence[np.ndarray]) -> Tuple[Segment, ...]:
        """Return compact candidates in inherited segment order for stable nearest tie breaks."""
        _nearest, _obstacle, segments = read_local_field(ray_profiles)
        return tuple(segment for segment in segments if segment.is_compact)

    def decide(self, *, ray_profiles: Sequence[np.ndarray], energy: float, instinct_state: InstinctState,
               rng: Any, memory_state: Optional[AssociativeMemoryState] = None,
               guidance: Optional[VisualGuidanceInput] = None) -> ControllerDecision:
        """Evaluate the ROM first, then only rank visible compact candidates in approach mode."""
        if self.memory_config.representation == RELATIVE_MOTION_ACTION_V1:
            raise ValueError("AssociativeController does not support relative_motion_action_v1 integration")
        memory = self.new_memory_state() if memory_state is None else memory_state
        validate_state_representation(memory, self.memory_config)
        # Validate external evidence before the ROM could consume exploration RNG.
        guidance_proposal: Optional[GuidanceProposal] = None
        if guidance is not None:
            guidance_proposal = proposal_for_current_candidate(
                guidance=guidance, candidates=self._candidates(ray_profiles), ray_profiles=ray_profiles)
        rom = decide(rng=rng, energy=energy, ray_profiles=ray_profiles, state=instinct_state)
        if rom.mode != MODE_APPROACH:
            return ControllerDecision(rom, rom, None, "rom", (), 0, memory)
        candidates = self._candidates(ray_profiles)
        # The ROM itself established that a compact target exists.  Keep this guard explicit
        # because the controller must never invent a candidate when local segmentation changes.
        if not candidates:
            return ControllerDecision(rom, rom, None, "rom", (), 0, memory)
        prepared = []
        attribution = []
        for segment in candidates:
            original = _directed_action(segment.center_bearing_rad)
            proposed = (guidance_proposal.guided_action if guidance_proposal is not None
                        and segment == guidance_proposal.segment else original)
            prepared.append((segment, proposed))
            attribution.append(CandidateProposal(segment, original, proposed,
                                                  guidance_proposal is not None
                                                  and segment == guidance_proposal.segment))
        prepared = tuple(prepared)
        if self.enabled:
            scored = []
            for segment, action in prepared:
                key = association_key(ray_profiles, energy, segment, action, self.memory_config)
                value, memory = score(memory, key, self.memory_config)
                scored.append((segment, action, key, value))
        else:
            scored = [(segment, action,
                       association_key(ray_profiles, energy, segment, action, self.memory_config), 0.0)
                      for segment, action in prepared]
        # Higher learned score wins; ties use inherited nearest compact then stable segment order.
        selected = min(enumerate(scored), key=lambda pair: (-pair[1][3], pair[1][0].min_distance, pair[0]))[1]
        segment, action, key, _value = selected
        rom_key = association_key(ray_profiles, energy,
                                  min(candidates, key=lambda item: item.min_distance), rom.action,
                                  self.memory_config)
        if key == rom_key and action == rom.action:
            final = rom
            source = "rom_neutral" if not self.enabled else "rom_tie"
        else:
            next_state = InstinctState(mode=MODE_APPROACH,
                                       cue_offset_rad=float(segment.center_bearing_rad - action[0]), lost_age=0)
            final = replace(rom, turn_rad=float(action[0]), forward=float(action[1]),
                            policy_source="seed_model.associative_approach_selector_v0_3",
                            cue_offset_rad=float(segment.center_bearing_rad),
                            cue_distance=float(segment.min_distance), cue_width_rad=float(segment.width_rad),
                            state=next_state)
            selected_guided = any(item.segment == segment and item.guidance_eligible
                                  and item.original_action != item.proposed_action for item in attribution)
            selected_by_memory = segment != min(candidates, key=lambda item: item.min_distance)
            source = ("memory_guidance" if self.enabled and selected_by_memory and selected_guided
                      else "memory" if self.enabled and selected_by_memory
                      else "guidance" if selected_guided else "rom_neutral")
        diagnostics = tuple(CandidateScore(item[2], float(item[3])) for item in scored)
        retained = memory.entries
        hits = sum(1 for item in diagnostics if any(
            entry.key == item.key
            and memory.completed_transitions - entry.last_update_transition <= self.memory_config.retention_max_age
            for entry in retained)) if self.enabled else 0
        return ControllerDecision(rom, final, key, source, diagnostics, hits, memory,
                                  tuple(attribution) if guidance is not None else (), segment)

    def complete(self, memory_state: AssociativeMemoryState, *, selected_key: Optional[AssociationKey],
                 mode: str, energy_before: float, energy_after: float
                 ) -> tuple[AssociativeMemoryState, Optional[MemoryUpdate]]:
        """Apply one post-resolution update only for this controller's issued approach action."""
        if self.memory_config.representation == RELATIVE_MOTION_ACTION_V1:
            raise ValueError("AssociativeController does not support relative_motion_action_v1 integration")
        validate_state_representation(memory_state, self.memory_config)
        if not self.enabled:
            return memory_state, None
        key = selected_key if mode == MODE_APPROACH else None
        return update_after_transition(memory_state, issued_approach_key=key,
                                       energy_before=energy_before, energy_after=energy_after,
                                       config=self.memory_config)


__all__ = ["CandidateScore", "CandidateProposal", "ControllerDecision", "AssociativeController"]
