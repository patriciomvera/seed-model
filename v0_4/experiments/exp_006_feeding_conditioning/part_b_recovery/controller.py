"""EXP-006B — Part B of EXP-006: recovery-only motor/state delta.

The inherited selector and ordinary arbitration are called exactly once. The
new rule accepts only prior recovery state and permitted completed body motion.
"""
from dataclasses import dataclass, replace
import math
from v0_4.seed_model import controller as inherited
from v0_4.reference import recovery as original

TARGET = math.radians(20)
TOLERANCE = 1e-6


@dataclass(frozen=True)
class PivotRecovery(original.RecoveryState):
    pivot_rotation: float = 0.0  # Net signed rotation in the committed direction.
    pivot_attempts: int = 0


def update_recovery(state, *, expected_forward, issued_turn, motion):
    if not original.active(state):
        return original.update(state, expected_forward=expected_forward,
                               issued_turn=issued_turn, motion=motion)
    progress = getattr(state, 'pivot_rotation', 0.0) + state.turn_sign * motion.rotation_rad
    attempts = getattr(state, 'pivot_attempts', 0) + 1
    remaining = max(0, state.remaining-1)
    if progress >= TARGET-TOLERANCE or not remaining:
        return original.RecoveryState(turn_sign=state.turn_sign)
    return PivotRecovery(turn_sign=state.turn_sign, remaining=remaining,
                         pivot_rotation=progress, pivot_attempts=attempts)


def choose_action(state, rays, controller, rng, *, pivot_enabled=False):
    proposal = inherited.choose_action(state, rays, controller, rng)
    if not pivot_enabled or not original.active(state.recovery):
        return proposal
    issued = (state.recovery.turn_sign * TARGET, 0.0)
    decision = replace(proposal.decision, turn_rad=issued[0], forward=0.0)
    return replace(proposal, decision=decision, issued=issued,
                   effective=inherited.effective_action(issued, state.energy))


def complete(state, proposal, controller, motion, offered, metabolic_cost, *, pivot_enabled=False):
    if not pivot_enabled:
        return inherited.complete(state, proposal, controller, motion, offered, metabolic_cost)
    # Exact inherited consequence order; only recovery update is replaced. A
    # deliberate pivot never enters the old zero-forward 'not blocked' exit rule.
    after_cost = max(0.0, state.energy-metabolic_cost)
    final = min(1.0, after_cost+offered)
    memory, credit = controller.complete(proposal.associative.memory_state,
        selected_key=proposal.associative.selected_key, mode=proposal.decision.mode,
        energy_before=state.energy, energy_after=final)
    orientation = inherited.integrate(state.orientation, motion)
    recovery = update_recovery(state.recovery, expected_forward=proposal.effective[1],
                               issued_turn=proposal.issued[0], motion=motion)
    anchor, ret = inherited.update_anchor(state.anchor, state.return_state, orientation=orientation,
        transition=state.completed+1, gain=final-state.energy, used_return=proposal.used_return)
    result = inherited.ControllerState(final, proposal.decision.state, memory, orientation, recovery,
                                      anchor, ret, state.completed+1, final <= 0.0)
    return result, {'metabolic_cost':metabolic_cost, 'offered_energy':offered,
        'absorbed_energy':final-after_cost, 'net_energy':final-state.energy,
        'memory_update':None if credit is None else {'reward':credit.reward,
            'credited_key_count':len(credit.credited_keys)},
        'retrieval_hits':proposal.associative.retrieval_hits}


def diagnostic(before, after, motion, pivot_enabled):
    was_active = original.active(before)
    progress = getattr(before, 'pivot_rotation', 0.0) + before.turn_sign*motion.rotation_rad if was_active else 0.0
    attempts = getattr(before, 'pivot_attempts', 0)+1 if was_active else 0
    return {'label':'EXP-006B — Part B of EXP-006', 'pivot_enabled':pivot_enabled,
        'active_before':was_active, 'active_after':original.active(after),
        'activation':not was_active and original.active(after),
        'committed_sign':before.turn_sign if was_active else after.turn_sign,
        'attempt':attempts if pivot_enabled else None,
        'net_directed_rotation':progress if pivot_enabled else None,
        'verified_pivot':bool(pivot_enabled and was_active and progress>=TARGET-TOLERANCE),
        'timeout':bool(pivot_enabled and was_active and not original.active(after) and progress<TARGET-TOLERANCE),
        'before':inherited.replace(before).__dict__, 'after':inherited.replace(after).__dict__}
