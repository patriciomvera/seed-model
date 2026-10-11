"""EXP-005 arbitration and consequence updates with no simulator-facing state."""
from dataclasses import dataclass, replace
from v0_4.reference.associative_memory import AssociativeMemoryState
from v0_4.reference.instinct import InstinctState, new_state
from v0_4.reference.energy import effective_action
from v0_4.reference.orientation import OrientationState, integrate
from v0_4.reference.recovery import RecoveryState, active, action, update
from v0_4.reference.spatial_memory import FoodPlaceAnchor, ReturnState, eligible, directed_action
from v0_4.reference.spatial_memory import update as update_anchor


@dataclass(frozen=True)
class ControllerState:
    energy: float
    instinct: InstinctState
    memory: AssociativeMemoryState
    orientation: OrientationState = OrientationState()
    recovery: RecoveryState = RecoveryState()
    anchor: FoodPlaceAnchor | None = None
    return_state: ReturnState = ReturnState()
    completed: int = 0
    terminal: bool = False


@dataclass(frozen=True)
class Proposal:
    associative: object
    decision: object
    issued: tuple
    effective: tuple
    authority: str
    used_return: bool


def birth(controller, energy):
    energy = min(1.0, max(0.0, float(energy)))
    return ControllerState(energy, new_state(), controller.new_memory_state(),
        orientation=OrientationState(), recovery=RecoveryState(), return_state=ReturnState(), terminal=energy <= 0)


def choose_action(state, rays, controller, rng):
    """Only own energy, rays, working state, acquired memory and private RNG enter."""
    if state.terminal:
        raise RuntimeError('terminal organism cannot decide')
    cd = controller.decide(ray_profiles=rays, energy=state.energy,
                           instinct_state=state.instinct, rng=rng, memory_state=state.memory)
    decision = cd.decision
    issued = decision.action
    authority, used_return = 'proposal', False
    if active(state.recovery):
        issued = action(state.recovery)
        decision = replace(decision, turn_rad=issued[0], forward=issued[1], mode='recovery', state=new_state())
        authority = 'recovery'
    elif decision.mode in ('explore', 'persist') and eligible(state.anchor, state.completed):
        issued, _ = directed_action(state.anchor, state.orientation)
        decision = replace(decision, turn_rad=issued[0], forward=issued[1], mode='return', state=new_state())
        authority, used_return = 'return', True
    return Proposal(cd, decision, issued, effective_action(issued, state.energy), authority, used_return)


def complete(state, proposal, controller, motion, offered, metabolic_cost):
    """The only positional consequence is allowed body-frame feedback, never world pose."""
    after_cost = max(0.0, state.energy - metabolic_cost)
    final = min(1.0, after_cost + offered)
    memory, credit = controller.complete(proposal.associative.memory_state,
        selected_key=proposal.associative.selected_key, mode=proposal.decision.mode,
        energy_before=state.energy, energy_after=final)
    orientation = integrate(state.orientation, motion)
    recovery = update(state.recovery, expected_forward=proposal.effective[1],
                      issued_turn=proposal.issued[0], motion=motion)
    anchor, ret = update_anchor(state.anchor, state.return_state, orientation=orientation,
        transition=state.completed+1, gain=final-state.energy, used_return=proposal.used_return)
    result = ControllerState(final, proposal.decision.state, memory, orientation, recovery,
                             anchor, ret, state.completed+1, final <= 0.0)
    return result, {'metabolic_cost': metabolic_cost, 'offered_energy': offered,
        'absorbed_energy': final-after_cost, 'net_energy': final-state.energy,
        'memory_update': None if credit is None else {'reward':credit.reward,
        'credited_key_count':len(credit.credited_keys)}, 'retrieval_hits':proposal.associative.retrieval_hits}
