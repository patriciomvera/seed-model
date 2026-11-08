"""Bounded hue/action credit with an explicit legal reorientation alternative.

Only local numeric perceptions, issued approach and bodily reserve enter learning.
The inherited recovery and return arbitration still run outside this selector.
"""
from dataclasses import asdict, dataclass, replace
import math
import numpy as np
from v0_4.reference import associative_memory as memory
from v0_4.reference.instinct import InstinctState
from v0_4.experiments.exp_005_color_association.controller import (
    ChromaController, ChromaConfig, Decision as ChromaDecision, LocalView,
    REPRESENTATION as REFERENCE_REPRESENTATION, merged_contrasts)

REPRESENTATION = 'hue_issued_approach_v1'


class CandidateConfig:
    def __init__(self, **fields):
        base = memory.AssociativeMemoryConfig(**{**fields, 'representation': 'candidate_local_v1'})
        self.__dict__.update(asdict(base))
        self.representation = REPRESENTATION


@dataclass(frozen=True)
class Decision(ChromaDecision):
    action_learning: object = None


@dataclass(frozen=True)
class CandidateController:
    memory_config: object
    enabled: bool = True
    basal_cost: float = 1 / 256

    def new_memory_state(self):
        return memory.new_memory_state(self.memory_config)

    def decide(self, *, ray_profiles, contrasts, energy, instinct_state, rng, memory_state=None):
        state = self.new_memory_state() if memory_state is None else memory_state
        memory.validate_state_representation(state, self.memory_config)
        if any(len(e.key) != 2 or e.key[0] not in (-1, 1) or e.key[1] != 0
               for e in (*state.entries, *state.trace)):
            raise ValueError('invalid hue/action key')
        # Neutral inherited ranking uses no candidate memory and no extra random draws.
        neutral = ChromaController(ChromaConfig(representation=REFERENCE_REPRESENTATION), False)
        cd = neutral.decide(ray_profiles=ray_profiles, contrasts=contrasts, energy=energy,
                            instinct_state=instinct_state, rng=rng)
        cd = Decision(**{**asdict_shallow(cd), 'memory_state': state, 'selected_key': None})
        if cd.neutral_index is None:
            return cd
        cue = cd.chroma_candidates[cd.neutral_index]
        # Binocular disparity can put a small cue outside the fused depth segment.
        # Use an explicitly coarse scene context; conflicting chromatic signs abstain.
        samples = merged_contrasts(contrasts)
        colored = samples[np.abs(samples) > 1/3]
        hue = (int(np.sign(colored[0])) if len(colored) >= 2
               and np.all(np.sign(colored) == np.sign(colored[0])) else 0)
        if hue == 0:  # Mixed/neutral evidence cannot authorize a learned alternative.
            return cd
        key = (hue, 0)
        value, queried = memory.score(state, key, self.memory_config) if self.enabled else (0.0, state)
        entry = next((e for e in state.entries if e.key == key), None)
        hit = self.enabled and entry is not None and state.completed_transitions - entry.last_update_transition <= self.memory_config.retention_max_age
        # Shared exploratory departure from ROM: 25%; unknown evidence preserves this fallback.
        probability = min(.95, max(.10, .75 + 16 * value))
        draw = float(rng.random())
        approach = draw < probability
        bearing = cd.decision.cue_offset_rad
        alternative = (-math.copysign(math.radians(20), bearing if bearing else 1), 0.0)
        final = cd.decision if approach else replace(cd.decision,
            turn_rad=alternative[0], forward=0.0, policy_source='exp006.learned_reorientation',
            state=InstinctState(mode='approach', cue_offset_rad=float(bearing-alternative[0]), lost_age=0))
        diagnostics = {'key': key, 'value': value, 'retrieval': hit,
            'entry_age': state.completed_transitions-entry.last_update_transition if entry else None,
            'approach_probability': probability, 'draw': draw, 'selected': 'approach' if approach else 'reorientation',
            'alternatives': [cd.decision.action, alternative], 'chroma_bin': hue}
        return replace(cd, decision=final, memory_state=queried,
            selected_key=key if approach else None, retrieval_hits=int(hit),
            selection_source='candidate_approach' if approach else 'candidate_reorientation',
            action_learning=diagnostics)

    def complete(self, state, *, selected_key, mode, energy_before, energy_after):
        if not self.enabled:
            return state, None
        reward = energy_after-energy_before+min(energy_before, self.basal_cost)
        # No unreinforced erasure: only a salient immediate issued approach earns credit.
        eligible = selected_key if mode == 'approach' and abs(reward) > 1e-12 else None
        return memory.update_after_transition(state, issued_approach_key=eligible,
            energy_before=0.0, energy_after=reward, config=self.memory_config)


def asdict_shallow(value):
    return {name: getattr(value, name) for name in value.__dataclass_fields__}


@dataclass(frozen=True)
class ReadOnlyController:
    """Permit retrieval during assessment while freezing acquisition."""
    controller: object

    @property
    def enabled(self): return self.controller.enabled

    @property
    def memory_config(self): return self.controller.memory_config

    def decide(self, **inputs): return self.controller.decide(**inputs)

    def complete(self, state, **inputs): return state, None
