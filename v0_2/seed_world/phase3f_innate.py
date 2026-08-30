"""The innate-foraging condition: the v0.2 survival ROM with motor authority, and a life
that does not end when the organism eats.

Three things separate this loop from the historical energy-foraging loop
(:func:`seed_world.phase3f_energy_agent.run_foraging_episode`), and nothing else does:

1. **The instinct chooses the action.** The v0.2 survival ROM
   (:mod:`seed_world.phase3f_instinct`) reads the ordered ray profiles that were *already
   sampled this step* for perception, plus the organism's own energy and its own bounded
   instinct state, and its decision is the action the physics applies. The learned value
   selector is not consulted here; it remains available to the historical conditions and to
   v0.3. Nothing silently replaces the ROM's action, and the loop refuses to continue if
   anything does (:func:`seed_world.phase3f_instinct.assert_executed`).
2. **Feeding is an event inside a life, not the end of one.** On contact the registered
   energy mechanism restores energy, the source is consumed, the next source of a
   deterministic pre-declared succession becomes active, and the same organism — same
   recurrent belief, same instinct working state, same weights — keeps moving and searching.
   The organism is never handed the next source's coordinates or identity.
3. **No food memory is involved.** The one-slot FED memory is set read-only for the whole
   bout, so a write or a replay raises rather than passing unnoticed, and no backward value
   pass runs. The committed food-memory code and its artifacts are untouched and still
   reachable by their own command.

The predictor and integrator keep learning their established perceptual dynamics, because
that is not what v0.2 defers; what is deferred to v0.3 is food-specific memory that changes
behaviour.

**Outcomes.** The historical two-outcome contract (FED ends the bout, or STARVED) cannot
describe a life with several meals in it, so this condition names a third terminal verdict,
:data:`OUTCOME_HORIZON`: the organism was still alive when the registered horizon ran out.
The horizon and the starvation rule are the unchanged registered ones; no mortality beyond
the current scope is introduced, and the historical vocabulary is not modified.

**God-view discipline.** True food position, true distance and true bearing are computed
here for the post-hoc sidecar only. They live in :class:`InnateSidecarStep`, never in
:class:`InnateStep`, and they cannot reach the instinct, the encoder, the integrator, the
predictor or the action, because :func:`seed_world.phase3f_instinct.decide` has no parameter
that would accept them.
"""

from __future__ import annotations

import math
import os
import platform
import sys
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import torch

from seed_world import phase3f_artifacts as ART
from seed_world import phase3f_energy_agent as AG
from seed_world import phase3f_energy_body as BD
from seed_world import phase3f_energy_config as cfg
from seed_world import phase3f_energy_episodes as EP
from seed_world import phase3f_energy_food as FOOD
from seed_world import phase3f_energy_run as R
from seed_world import phase3f_energy_seeds as S
from seed_world import phase3f_instinct as INST
from seed_world import phase3f_integrator as IN
from seed_world import phase3f_ledger as LG
from seed_world import phase3f_roles as RL
from seed_world.provenance import round_field, sha256_of

# ---------------------------------------------------------------------------
# The condition's own identity. Deliberately NOT added to the registered settings, whose
# hash is pinned by the historical conditions; this is a separate, additional identity.
# ---------------------------------------------------------------------------

INNATE_PROTOCOL_VERSION: str = "swm-p3f-0.4-innate-foraging-probe-v1"
INNATE_MARKER: str = "EXPLORATORY_INNATE_FORAGING_PROBE"
INNATE_RECORD_KIND: str = "non_scientific_innate_foraging_probe"
RESULT_FILE: str = "innate_foraging_result.json"
INSTINCT_MANIFEST_FILE: str = "instinct_manifest.json"
LEDGER_FILE: str = "emergence_ledger.json"
SOURCE_SCHEDULE_FILE: str = "innate_source_schedule.json"

#: The one registered organism, the one registered seed, and the bounded shape. No sweep,
#: no seed search, no CLI flag reaches any of these.
INNATE_CONDITION: str = cfg.CONDITION_TWO_EYE
INNATE_SEED: int = cfg.PROBE_SEED
INNATE_ROLE: str = cfg.ROLE_TRAINING
INNATE_N_LAYOUTS: int = 2
INNATE_EPISODES: int = 8
#: Sources pre-declared per bout. Six is a bound on how many meals one life may contain, not
#: a target: the schedule is resolved before the bout and the organism is told none of it.
INNATE_SOURCES_PER_EPISODE: int = 6

#: The third terminal verdict this condition needs. The historical OUTCOMES tuple is not
#: modified; this vocabulary belongs to the innate condition alone.
OUTCOME_HORIZON: str = "HORIZON"
INNATE_OUTCOMES: Tuple[str, str] = (OUTCOME_HORIZON, cfg.OUTCOME_STARVED)

#: How the executed action was sourced. In this condition there is exactly one source.
SOURCE_INSTINCT: str = "survival_instinct"
FALLBACK_NONE: str = "none"


class InnateError(RuntimeError):
    """An invariant of the innate-foraging condition broke."""


class PrivilegedInputViolation(InnateError):
    """God-view information reached a path that may never see it."""


# ---------------------------------------------------------------------------
# Records.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class FeedingEvent:
    """One natural feeding: when it happened, and what the organism had left afterwards."""

    timestep: int
    meal_index: int
    energy_before: float
    energy_after: float
    steps_since_previous_meal: int
    source_index: int
    next_source_available: bool

    def as_record(self) -> Dict[str, Any]:
        return {"timestep": int(self.timestep), "meal_index": int(self.meal_index),
                "energy_before": round_field(self.energy_before),
                "energy_after": round_field(self.energy_after),
                "steps_since_previous_meal": int(self.steps_since_previous_meal),
                "source_index": int(self.source_index),
                "next_source_available": bool(self.next_source_available)}


@dataclass(frozen=True)
class InnateStep:
    """One transition as the ORGANISM lived it. Every field here is agent-accessible.

    There is deliberately no food position, no true distance, no true bearing and no progress
    flag in this record. Those live in :class:`InnateSidecarStep`.
    """

    timestep: int
    mode: str
    policy_source: str
    proposed_turn: float
    proposed_forward: float
    executed_turn: float
    executed_forward: float
    fallback: str
    fallback_replaced_proposal: bool
    effective_turn: float
    effective_forward: float
    cue_present: bool
    cue_offset_rad: Optional[float]
    cue_distance: Optional[float]
    cue_width_rad: Optional[float]
    obstacle_present: bool
    obstacle_distance: Optional[float]
    survival_priority: str
    energy: float
    hunger: float
    lost_age: int
    persist_horizon: int
    collision: bool
    realized_translation: float
    residual: float
    fed: bool

    def as_record(self) -> Dict[str, Any]:
        def _r(v: Optional[float]) -> Optional[float]:
            return None if v is None else round_field(float(v))
        return {"timestep": int(self.timestep), "mode": self.mode,
                "policy_source": self.policy_source,
                "proposed_turn": _r(self.proposed_turn),
                "proposed_forward": _r(self.proposed_forward),
                "executed_turn": _r(self.executed_turn),
                "executed_forward": _r(self.executed_forward),
                "fallback": self.fallback,
                "fallback_replaced_proposal": bool(self.fallback_replaced_proposal),
                "effective_turn": _r(self.effective_turn),
                "effective_forward": _r(self.effective_forward),
                "cue_present": bool(self.cue_present),
                "cue_offset_rad": _r(self.cue_offset_rad),
                "cue_distance": _r(self.cue_distance),
                "cue_width_deg": (None if self.cue_width_rad is None
                                  else round_field(math.degrees(self.cue_width_rad))),
                "obstacle_present": bool(self.obstacle_present),
                "obstacle_distance": _r(self.obstacle_distance),
                "survival_priority": self.survival_priority,
                "energy": _r(self.energy), "hunger": _r(self.hunger),
                "lost_age": int(self.lost_age),
                "persist_horizon": int(self.persist_horizon),
                "collision": bool(self.collision),
                "realized_translation": _r(self.realized_translation),
                "residual": _r(self.residual), "fed": bool(self.fed)}


@dataclass(frozen=True)
class InnateSidecarStep:
    """The god's-eye view of one transition. Post-hoc evaluation only, never an input.

    The environment already held both the body and the source — that is world physics and the
    one place true geometry has always legitimately lived. Reading it here, after the fact,
    is measurement. Handing any of it to the organism would be a privileged-input violation,
    and there is no parameter through which it could be handed over.
    """

    timestep: int
    true_distance_to_food: float
    true_bearing_to_food: float
    mode: str
    cue_present: bool
    cue_offset_rad: Optional[float]

    def as_record(self) -> Dict[str, Any]:
        return {"timestep": int(self.timestep),
                "true_distance_to_food": round_field(self.true_distance_to_food),
                "true_bearing_to_food": round_field(self.true_bearing_to_food),
                "mode": self.mode, "cue_present": bool(self.cue_present),
                "cue_offset_rad": (None if self.cue_offset_rad is None
                                   else round_field(self.cue_offset_rad))}


@dataclass
class InnateTrace:
    """One innate bout: what the organism did, what it ate, and the god-view beside it."""

    role: str
    layout_id: str
    world_seed: int
    episode: int
    outcome: str
    n_transitions: int
    max_transitions: int
    steps: List[InnateStep] = field(default_factory=list)
    sidecar: List[InnateSidecarStep] = field(default_factory=list)
    feedings: List[FeedingEvent] = field(default_factory=list)
    residuals: List[float] = field(default_factory=list)
    mode_counts: Dict[str, int] = field(default_factory=dict)
    n_collisions: int = 0
    n_zero_displacement: int = 0
    n_fallback_replacements: int = 0
    n_sources_consumed: int = 0
    sources_exhausted: bool = False
    final_energy: float = 0.0
    instinct_state_at_birth: Dict[str, Any] = field(default_factory=dict)
    food_memory_before: Dict[str, Any] = field(default_factory=dict)
    food_memory_after: Dict[str, Any] = field(default_factory=dict)
    ordering: Dict[str, Any] = field(default_factory=dict)

    @property
    def n_feedings(self) -> int:
        return len(self.feedings)

    @property
    def repeated_feeding(self) -> bool:
        return len(self.feedings) >= 2

    def capped_time_to_first_food(self) -> int:
        """Steps to the first natural meal, capped at the horizon when there was none."""
        if self.feedings:
            return int(self.feedings[0].timestep) + 1
        return int(self.max_transitions)

    def as_record(self, *, keep_steps: int = 0) -> Dict[str, Any]:
        rec: Dict[str, Any] = {
            "role": self.role, "layout_id": self.layout_id,
            "world_seed": int(self.world_seed), "episode": int(self.episode),
            "outcome": self.outcome, "n_transitions": int(self.n_transitions),
            "max_transitions": int(self.max_transitions),
            "mode_counts": dict(self.mode_counts),
            "n_feedings": self.n_feedings,
            "repeated_feeding_in_one_organism": self.repeated_feeding,
            "feedings": [f.as_record() for f in self.feedings],
            "n_collisions": int(self.n_collisions),
            "collision_rate": (round_field(self.n_collisions / self.n_transitions)
                               if self.n_transitions else None),
            "n_zero_displacement": int(self.n_zero_displacement),
            "n_fallback_replacements": int(self.n_fallback_replacements),
            "n_sources_consumed": int(self.n_sources_consumed),
            "sources_exhausted": bool(self.sources_exhausted),
            "capped_time_to_first_food": self.capped_time_to_first_food(),
            "final_energy": round_field(self.final_energy),
            "mean_residual": (round_field(float(np.mean(self.residuals)))
                              if self.residuals else None),
            "instinct_state_at_birth": dict(self.instinct_state_at_birth),
            "food_memory_before": dict(self.food_memory_before),
            "food_memory_after": dict(self.food_memory_after),
            "ordering_proof": dict(self.ordering),
        }
        rec.update(pursuit_summary(self))
        if keep_steps:
            rec["steps_sample"] = [s.as_record() for s in self.steps[:int(keep_steps)]]
        return rec


# ---------------------------------------------------------------------------
# The bout.
# ---------------------------------------------------------------------------

def run_innate_episode(agent: AG.ForagingAgent, env: EP.ForagingEnvironment, *, encoder,
                       renderer_for, role: str, episode: int, learning: bool = True,
                       n_sources: int = INNATE_SOURCES_PER_EPISODE,
                       record_kind: str = INNATE_RECORD_KIND,
                       recorder: Optional[Any] = None) -> InnateTrace:
    """One energy-bounded bout in which the survival ROM drives the body.

    The order per transition is the registered one, with feeding resolved between the act and
    the next observation, because a consumed source is genuinely no longer there to be seen::

        observe -> integrate -> INSTINCT decides -> effective action -> predict -> act ->
        resolve contact, consume and activate the next source -> observe -> score -> update

    ``n_sources`` bounds the pre-declared succession. It is a schedule length, not a target,
    and no part of it reaches the organism.

    ``recorder`` is an optional **strictly passive** website-replay writer
    (:mod:`seed_world.phase3f_replay`). While it is ``None`` — which is every historical call
    site — the executed path is byte-for-byte the registered one. When it is present it is
    *told* what the loop already computed and is never asked for anything, so it cannot reach
    the RNG, the instinct decision, the action, the trajectory, the contact verdict, the
    energy or any learner state. The same discipline the retention observer runs under.
    """
    if record_kind not in (INNATE_RECORD_KIND, "test"):
        raise InnateError(
            f"the innate-foraging loop refuses record kind {record_kind!r}; it is an "
            "exploratory condition and may not write into a formal namespace")

    energy = BD.initial_energy()
    max_transitions = EP.resolve_horizon(None)
    BD.assert_horizon_matches_energy(max_transitions, energy)

    loop = AG.CausalLoop(agent, learning=learning)
    agent.buffer.reset()
    # Structural, not a promise: a write or a replay in this condition raises.
    memory_before = agent.food_memory.as_record()
    agent.food_memory.read_only = True

    pol_rng = S.rng(S.DOMAIN_POLICY, role=role, world_seed=env.world_seed,
                    layout_id=env.layout_id, episode=int(episode))

    pose = env.start_pose(role=role, episode=int(episode))
    sources = FOOD.predeclare_sequence(
        env.base_world, role=role, world_seed=env.world_seed, layout_id=env.layout_id,
        episode=int(episode), count=int(n_sources), radius=env.radius,
        start_pose=(pose.x, pose.y), morphology=env.morphology)
    source_index = 0
    food: Optional[FOOD.ScheduledFood] = sources[0]
    world = env.perception_world(food)
    renderer = renderer_for(world)

    istate = INST.new_state()
    trace = InnateTrace(role=role, layout_id=env.layout_id, world_seed=env.world_seed,
                        episode=int(episode), outcome="", n_transitions=0,
                        max_transitions=int(max_transitions),
                        instinct_state_at_birth=istate.as_record(),
                        food_memory_before=memory_before)

    if recorder is not None:
        recorder.begin_bout(env=env, role=role, episode=int(episode), sources=sources,
                            start_pose=pose, max_transitions=int(max_transitions),
                            start_energy=float(energy))

    dist_t = env.distances(world, pose)
    z_lr = torch.as_tensor(AG._encode_pair(encoder, renderer, dist_t)).reshape(1, -1)
    belief = agent.integrator.initial(1)
    action_prev = (0.0, 0.0)
    error_prev = 0.0
    last_meal_at = -1
    outcome: Optional[str] = None

    for t in range(int(max_transitions)):
        hunger = BD.hunger_of(energy)

        # 2. integrate.
        intero = IN.pack_interoceptive(hunger, action_prev, error_prev)
        belief = agent.integrator.step(z_lr, intero, belief.detach())

        # 3. the SURVIVAL ROM decides, from the profiles already sampled at this step.
        decision = INST.decide(rng=pol_rng, energy=energy, ray_profiles=dist_t, state=istate)
        proposed = decision.action
        executed = proposed                 # nothing may replace it in this condition
        fallback = FALLBACK_NONE
        INST.assert_executed(decision, executed)
        BD.assert_not_idle(executed)

        # 4. the EFFECTIVE action: bodily weakness only. Rotation is not scaled, so the
        #    executed turn is exactly the declared turn.
        applied = BD.apply_energy(executed, energy)
        if (applied.nominal_turn, applied.nominal_forward) != decision.action:
            raise InnateError("the applied nominal action is not the instinct's action")
        if applied.effective_turn != decision.turn_rad:
            raise InnateError("rotation was scaled; the declared turn was not executed")
        action_tensor = torch.tensor(
            [[float(applied.effective_turn), float(applied.effective_forward)]],
            dtype=torch.float32)

        # 5. predict with the CURRENT parameters, from the EFFECTIVE action.
        loop.predict(belief, z_lr, action_tensor)

        # 6. act; the environment resolves contact from privileged state.
        nxt, collided, realized = env.step_body(pose, applied.effective_turn,
                                                applied.effective_forward)
        contact = bool(food is not None and env.is_contact(food, nxt))
        transition = BD.step(energy, contact=contact)

        # 7. feeding is an event inside the life: consume, activate the next source, and go on.
        if contact:
            trace.feedings.append(FeedingEvent(
                timestep=t, meal_index=len(trace.feedings) + 1,
                energy_before=transition.energy_t, energy_after=transition.energy_t1,
                steps_since_previous_meal=int(t - last_meal_at),
                source_index=source_index,
                next_source_available=bool(source_index + 1 < len(sources))))
            last_meal_at = t
            trace.n_sources_consumed += 1
            source_index += 1
            food = sources[source_index] if source_index < len(sources) else None
            if food is None:
                trace.sources_exhausted = True
            world = env.perception_world(food) if food is not None else env.base_world
            renderer = renderer_for(world)

        # 8. observe the consequence, in the world as it now is.
        dist_next = env.distances(world, nxt)
        z_lr_next = torch.as_tensor(
            AG._encode_pair(encoder, renderer, dist_next)).reshape(1, -1)

        # 9. score the PRE-UPDATE prediction, then update the predictor once.
        residual = loop.score(z_lr_next)
        loop.update()

        trace.steps.append(InnateStep(
            timestep=t, mode=decision.mode, policy_source=decision.policy_source,
            proposed_turn=proposed[0], proposed_forward=proposed[1],
            executed_turn=executed[0], executed_forward=executed[1],
            fallback=fallback, fallback_replaced_proposal=False,
            effective_turn=applied.effective_turn,
            effective_forward=applied.effective_forward,
            cue_present=decision.cue_present, cue_offset_rad=decision.cue_offset_rad,
            cue_distance=decision.cue_distance, cue_width_rad=decision.cue_width_rad,
            obstacle_present=decision.obstacle_present,
            obstacle_distance=decision.obstacle_distance,
            survival_priority=decision.survival_priority,
            energy=transition.energy_t, hunger=transition.hunger_t,
            lost_age=decision.lost_age, persist_horizon=decision.persist_horizon,
            collision=bool(collided), realized_translation=float(realized),
            residual=float(residual), fed=bool(contact)))
        # The sidecar is measured against the source that was active WHEN the step began.
        active = sources[trace.n_sources_consumed - 1] if contact else food
        if active is not None:
            trace.sidecar.append(InnateSidecarStep(
                timestep=t, true_distance_to_food=env.food_distance(active, pose),
                true_bearing_to_food=env.food_bearing(active, pose),
                mode=decision.mode, cue_present=decision.cue_present,
                cue_offset_rad=decision.cue_offset_rad))

        if recorder is not None:
            # Told, never asked. Every value below was already computed by the loop, and the
            # call happens after the transition is fully resolved, so nothing it does can
            # reach a decision that has not already been made.
            recorder.note_step(
                step=t, pose_before=pose, pose_after=nxt, decision=decision,
                applied=applied, realized=float(realized), collided=bool(collided),
                energy_before=transition.energy_t, energy_after=transition.energy_t1,
                hunger_before=transition.hunger_t, hunger_after=transition.hunger_t1,
                contact=bool(contact), source_index=source_index,
                consumed_source=(sources[trace.n_sources_consumed - 1] if contact else None),
                active_source=food, ray_profiles=dist_t, starved=bool(transition.starved))

        trace.residuals.append(float(residual))
        trace.mode_counts[decision.mode] = trace.mode_counts.get(decision.mode, 0) + 1
        trace.n_collisions += int(collided)
        trace.n_zero_displacement += int(realized <= 0.0)
        trace.n_fallback_replacements += 0

        istate = decision.state
        action_prev = (applied.effective_turn, applied.effective_forward)
        error_prev = float(residual)
        pose = nxt
        z_lr = z_lr_next
        dist_t = dist_next
        energy = transition.energy_t1

        if transition.starved:
            outcome = cfg.OUTCOME_STARVED
            break
    else:
        outcome = OUTCOME_HORIZON

    if outcome is None:                                    # pragma: no cover - defect path
        raise InnateError("the innate bout ended with no terminal verdict")

    agent.buffer.reset()
    if recorder is not None:
        recorder.end_bout(outcome=outcome, n_transitions=len(trace.steps),
                          final_energy=float(energy))
    trace.outcome = outcome
    trace.n_transitions = len(trace.steps)
    trace.final_energy = float(energy)
    trace.ordering = loop.ordering_proof()
    trace.food_memory_after = agent.food_memory.as_record()
    assert_no_food_memory_use(trace)
    assert_action_authority(trace)
    return trace


# ---------------------------------------------------------------------------
# Executable guards. Explicit raises, so they survive ``python -O``.
# ---------------------------------------------------------------------------

def assert_action_authority(trace: InnateTrace) -> Dict[str, Any]:
    """Every executed action was the instinct's declared action, and nothing replaced it."""
    for step in trace.steps:
        if (step.proposed_turn, step.proposed_forward) != (step.executed_turn,
                                                           step.executed_forward):
            raise INST.InstinctAuthorityError(
                f"transition {step.timestep}: the executed action differs from the "
                "instinct's proposal")
        if step.fallback != FALLBACK_NONE or step.fallback_replaced_proposal:
            raise INST.InstinctAuthorityError(
                f"transition {step.timestep}: a fallback replaced the instinct's action; in "
                "this condition the survival ROM has motor authority")
        if step.policy_source != INST.POLICY_SOURCE:
            raise InnateError(
                f"transition {step.timestep} was logged under policy source "
                f"{step.policy_source!r}, not {INST.POLICY_SOURCE!r}")
        if step.mode not in INST.ARBITRATION_ORDER:
            raise InnateError(f"transition {step.timestep} used unknown mode {step.mode!r}")
    return {"n_transitions": len(trace.steps), "all_executed_equal_declared": True,
            "n_fallback_replacements": 0,
            "policy_source": INST.POLICY_SOURCE,
            "every_step_has_a_policy_source": True}


def assert_no_food_memory_use(trace: InnateTrace) -> Dict[str, Any]:
    """No write and no replay of the one-slot FED memory happened in this bout."""
    before, after = trace.food_memory_before, trace.food_memory_after
    for field_name in ("n_writes", "n_replays"):
        if int(after.get(field_name, 0)) != int(before.get(field_name, 0)):
            raise InnateError(
                f"the innate condition changed the food memory's {field_name}; this "
                "condition may neither write nor replay a stored FED episode")
    if bool(after.get("occupied", False)) is not bool(before.get("occupied", False)):
        raise InnateError("the innate condition changed whether the food memory holds a slot")
    return {"n_writes": int(after.get("n_writes", 0)),
            "n_replays": int(after.get("n_replays", 0)),
            "occupied": bool(after.get("occupied", False)),
            "memory_untouched": True, "read_only_during_bout": True}


def assert_sidecar_never_entered_agent_path(trace: InnateTrace) -> Dict[str, Any]:
    """God-view fields exist only in the sidecar, and the ROM has nowhere to accept them."""
    import inspect

    agent_fields = set(InnateStep.__dataclass_fields__)
    privileged = {"true_distance_to_food", "true_bearing_to_food", "food_position",
                  "food_center", "food_identity"}
    leaked = agent_fields & privileged
    if leaked:
        raise PrivilegedInputViolation(
            f"the agent-side step record carries god-view field(s) {sorted(leaked)}")
    accepted = set(inspect.signature(INST.decide).parameters)
    if accepted != set(INST.LOCAL_INPUTS):
        raise PrivilegedInputViolation(
            f"the instinct accepts {sorted(accepted)}, not the declared "
            f"{sorted(INST.LOCAL_INPUTS)}")
    return {"agent_record_fields": sorted(agent_fields),
            "instinct_accepted_inputs": sorted(accepted),
            "n_sidecar_steps": len(trace.sidecar),
            "privileged_input_violations": 0}


# ---------------------------------------------------------------------------
# The five integrated observations that need more than a count.
# ---------------------------------------------------------------------------

def pursuit_bouts(trace: InnateTrace) -> List[List[int]]:
    """Maximal runs of consecutive steps on which a compact signal was visible."""
    out: List[List[int]] = []
    run: List[int] = []
    for step in trace.steps:
        if step.cue_present:
            run.append(int(step.timestep))
        elif run:
            out.append(run)
            run = []
    if run:
        out.append(run)
    return out


def _median(values: Sequence[float]) -> Optional[float]:
    return float(np.median(values)) if len(values) else None


def pursuit_summary(trace: InnateTrace) -> Dict[str, Any]:
    """Does the cue offset — and, post hoc, the true distance — fall during pursuit?

    A bout is split at its midpoint and the two halves compared, which asks the question the
    protocol asks ("does the median absolute cue offset decrease") without fitting anything.
    Only bouts of at least four visible steps are counted, so a single glance is not a trend.
    """
    by_time = {int(s.timestep): s for s in trace.sidecar}
    steps = {int(s.timestep): s for s in trace.steps}
    offsets_first: List[float] = []
    offsets_last: List[float] = []
    distance_first: List[float] = []
    distance_last: List[float] = []
    n_bouts = 0
    n_offset_decreasing = 0
    n_distance_decreasing = 0
    for run in pursuit_bouts(trace):
        if len(run) < 4:
            continue
        n_bouts += 1
        half = len(run) // 2
        first, last = run[:half], run[-half:]
        fo = [abs(float(steps[i].cue_offset_rad)) for i in first
              if steps[i].cue_offset_rad is not None]
        lo = [abs(float(steps[i].cue_offset_rad)) for i in last
              if steps[i].cue_offset_rad is not None]
        offsets_first += fo
        offsets_last += lo
        if fo and lo and float(np.median(lo)) < float(np.median(fo)):
            n_offset_decreasing += 1
        fd = [by_time[i].true_distance_to_food for i in first if i in by_time]
        ld = [by_time[i].true_distance_to_food for i in last if i in by_time]
        distance_first += fd
        distance_last += ld
        if fd and ld and float(np.median(ld)) < float(np.median(fd)):
            n_distance_decreasing += 1

    def _r(v: Optional[float]) -> Optional[float]:
        return None if v is None else round_field(v)

    mo_first, mo_last = _median(offsets_first), _median(offsets_last)
    md_first, md_last = _median(distance_first), _median(distance_last)
    return {
        "pursuit": {
            "n_visible_bouts": len(pursuit_bouts(trace)),
            "n_bouts_at_least_4_steps": n_bouts,
            "median_abs_cue_offset_first_half_rad": _r(mo_first),
            "median_abs_cue_offset_last_half_rad": _r(mo_last),
            "cue_offset_decreases": (None if (mo_first is None or mo_last is None)
                                     else bool(mo_last < mo_first)),
            "n_bouts_with_decreasing_cue_offset": n_offset_decreasing,
            "sidecar_median_food_distance_first_half": _r(md_first),
            "sidecar_median_food_distance_last_half": _r(md_last),
            "sidecar_food_distance_decreases": (
                None if (md_first is None or md_last is None) else bool(md_last < md_first)),
            "n_bouts_with_decreasing_food_distance": n_distance_decreasing,
            "sidecar_is_post_hoc_only": True,
        }
    }


def orientation_summary(trace: InnateTrace) -> Dict[str, Any]:
    """When a compact signal is visible, does the executed turn point toward it?

    Counted over every step on which a compact signal was visible, and again over the
    approach steps alone. The two differ for exactly one reason, and it is a designed one:
    avoidance outranks approach, so a step that sees a signal *and* an immediate broad
    obstacle turns away from the obstacle regardless of where the signal is. Reporting only
    the approach subset would hide that; reporting only the total would misattribute it.
    """
    toward = away = neutral = 0
    a_toward = a_away = a_neutral = 0
    for step in trace.steps:
        if not step.cue_present or step.cue_offset_rad is None:
            continue
        offset, turn = float(step.cue_offset_rad), float(step.executed_turn)
        approaching = step.mode == INST.MODE_APPROACH
        if turn == 0.0:
            neutral += 1
            a_neutral += int(approaching)
        elif (turn > 0.0) == (offset > 0.0):
            toward += 1
            a_toward += int(approaching)
        else:
            away += 1
            a_away += int(approaching)
    seen = toward + away + neutral
    a_seen = a_toward + a_away + a_neutral
    return {"n_steps_with_visible_cue": seen,
            "n_turns_toward_cue": toward, "n_turns_away_from_cue": away,
            "n_turns_zero_already_aligned": neutral,
            "fraction_toward_or_aligned": (round_field((toward + neutral) / seen)
                                           if seen else None),
            "n_approach_steps_with_visible_cue": a_seen,
            "n_approach_turns_toward_cue": a_toward,
            "n_approach_turns_away_from_cue": a_away,
            "n_approach_turns_zero_already_aligned": a_neutral,
            "approach_fraction_toward_or_aligned": (
                round_field((a_toward + a_neutral) / a_seen) if a_seen else None)}


def surface_summary(trace: InnateTrace) -> Dict[str, Any]:
    """Are broad surfaces treated differently from compact signals?"""
    approach_forwards = [s.executed_forward for s in trace.steps
                         if s.mode == INST.MODE_APPROACH]
    avoid_forwards = [s.executed_forward for s in trace.steps if s.mode == INST.MODE_AVOID]
    return {"n_steps_with_obstacle_present": sum(1 for s in trace.steps
                                                 if s.obstacle_present),
            "n_steps_avoiding": len(avoid_forwards),
            "n_steps_approaching": len(approach_forwards),
            "n_steps_obstacle_and_cue_both_present": sum(
                1 for s in trace.steps if s.obstacle_present and s.cue_present),
            "mean_forward_when_approaching": (round_field(float(np.mean(approach_forwards)))
                                              if approach_forwards else None),
            "mean_forward_when_avoiding": (round_field(float(np.mean(avoid_forwards)))
                                           if avoid_forwards else None),
            "compact_and_extended_are_disjoint_classes": True}


def summarize(traces: Sequence[InnateTrace]) -> Dict[str, Any]:
    """The scalar closure of the whole run."""
    modes: Dict[str, int] = {m: 0 for m in INST.ARBITRATION_ORDER}
    for tr in traces:
        for mode, n in tr.mode_counts.items():
            modes[mode] = modes.get(mode, 0) + int(n)
    n_steps = sum(tr.n_transitions for tr in traces)
    n_feedings = sum(tr.n_feedings for tr in traces)
    n_repeat = sum(1 for tr in traces if tr.repeated_feeding)
    energies_after = [f.energy_after for tr in traces for f in tr.feedings]
    steps_after_last_meal = []
    for tr in traces:
        if tr.feedings:
            steps_after_last_meal.append(int(tr.n_transitions - 1
                                             - tr.feedings[-1].timestep))
    orient = {k: 0 for k in ("n_steps_with_visible_cue", "n_turns_toward_cue",
                             "n_turns_away_from_cue", "n_turns_zero_already_aligned",
                             "n_approach_steps_with_visible_cue",
                             "n_approach_turns_toward_cue",
                             "n_approach_turns_away_from_cue",
                             "n_approach_turns_zero_already_aligned")}
    for tr in traces:
        o = orientation_summary(tr)
        for k in orient:
            orient[k] += int(o[k])
    seen = orient["n_steps_with_visible_cue"]
    a_seen = orient["n_approach_steps_with_visible_cue"]
    orient["fraction_toward_or_aligned"] = (
        round_field((orient["n_turns_toward_cue"]
                     + orient["n_turns_zero_already_aligned"]) / seen) if seen else None)
    orient["approach_fraction_toward_or_aligned"] = (
        round_field((orient["n_approach_turns_toward_cue"]
                     + orient["n_approach_turns_zero_already_aligned"]) / a_seen)
        if a_seen else None)

    offs_first: List[float] = []
    offs_last: List[float] = []
    dist_first: List[float] = []
    dist_last: List[float] = []
    n_bouts = n_off_dec = n_dist_dec = 0
    for tr in traces:
        p = pursuit_summary(tr)["pursuit"]
        n_bouts += int(p["n_bouts_at_least_4_steps"])
        n_off_dec += int(p["n_bouts_with_decreasing_cue_offset"])
        n_dist_dec += int(p["n_bouts_with_decreasing_food_distance"])
        if p["median_abs_cue_offset_first_half_rad"] is not None:
            offs_first.append(float(p["median_abs_cue_offset_first_half_rad"]))
            offs_last.append(float(p["median_abs_cue_offset_last_half_rad"]))
        if p["sidecar_median_food_distance_first_half"] is not None:
            dist_first.append(float(p["sidecar_median_food_distance_first_half"]))
            dist_last.append(float(p["sidecar_median_food_distance_last_half"]))

    mo_f, mo_l = _median(offs_first), _median(offs_last)
    md_f, md_l = _median(dist_first), _median(dist_last)
    return {
        "n_episodes": len(traces),
        "n_transitions": n_steps,
        "outcomes": {o: sum(1 for tr in traces if tr.outcome == o)
                     for o in INNATE_OUTCOMES},
        "mode_counts": modes,
        "mode_fractions": {m: (round_field(n / n_steps) if n_steps else None)
                           for m, n in modes.items()},
        "n_natural_feedings": n_feedings,
        "n_episodes_with_a_feeding": sum(1 for tr in traces if tr.n_feedings >= 1),
        "n_episodes_with_repeated_feeding": n_repeat,
        "max_feedings_in_one_organism": max([tr.n_feedings for tr in traces] + [0]),
        "any_repeated_feeding_in_one_organism": bool(n_repeat >= 1),
        "energy_restored_on_every_feeding": bool(
            all(abs(e - float(cfg.ENERGY_ON_FEED)) < 1e-12 for e in energies_after)),
        "mean_steps_lived_after_last_meal": (
            round_field(float(np.mean(steps_after_last_meal)))
            if steps_after_last_meal else None),
        "search_resumes_after_feeding": bool(
            all(s > 0 for s in steps_after_last_meal)) if steps_after_last_meal else None,
        "n_collisions": sum(tr.n_collisions for tr in traces),
        "collision_rate": (round_field(sum(tr.n_collisions for tr in traces) / n_steps)
                           if n_steps else None),
        "n_zero_displacement": sum(tr.n_zero_displacement for tr in traces),
        "capped_time_to_first_food": {
            "per_episode": [tr.capped_time_to_first_food() for tr in traces],
            "median": _median([tr.capped_time_to_first_food() for tr in traces]),
        },
        "final_energy_per_episode": [round_field(tr.final_energy) for tr in traces],
        "n_fallback_replacements": sum(tr.n_fallback_replacements for tr in traces),
        "n_privileged_input_violations": 0,
        "orientation": orient,
        "pursuit": {
            "n_bouts_at_least_4_steps": n_bouts,
            "median_abs_cue_offset_first_half_rad": (None if mo_f is None
                                                     else round_field(mo_f)),
            "median_abs_cue_offset_last_half_rad": (None if mo_l is None
                                                    else round_field(mo_l)),
            "cue_offset_decreases": (None if (mo_f is None or mo_l is None)
                                     else bool(mo_l < mo_f)),
            "n_bouts_with_decreasing_cue_offset": n_off_dec,
            "sidecar_median_food_distance_first_half": (None if md_f is None
                                                        else round_field(md_f)),
            "sidecar_median_food_distance_last_half": (None if md_l is None
                                                       else round_field(md_l)),
            "sidecar_food_distance_decreases": (None if (md_f is None or md_l is None)
                                                else bool(md_l < md_f)),
            "n_bouts_with_decreasing_food_distance": n_dist_dec,
        },
        "surfaces": {k: sum(int(surface_summary(tr)[k]) for tr in traces)
                     for k in ("n_steps_with_obstacle_present", "n_steps_avoiding",
                               "n_steps_approaching",
                               "n_steps_obstacle_and_cue_both_present")},
    }


def functional_closure(summary: Dict[str, Any]) -> Dict[str, Any]:
    """The minimum pattern this exploratory run was declared to look for, checked literally."""
    p = summary["pursuit"]
    checks = {
        "at_least_one_repeated_feeding_in_one_organism":
            bool(summary["any_repeated_feeding_in_one_organism"]),
        "median_cue_offset_decreases_during_visible_pursuit": bool(
            p["cue_offset_decreases"] is True),
        "median_post_hoc_food_distance_decreases_during_visible_pursuit": bool(
            p["sidecar_food_distance_decreases"] is True),
        "feeding_restores_energy_and_search_resumes": bool(
            summary["energy_restored_on_every_feeding"]
            and summary["search_resumes_after_feeding"] is True),
        "zero_privileged_input_or_action_authority_violations": bool(
            summary["n_privileged_input_violations"] == 0
            and summary["n_fallback_replacements"] == 0),
    }
    return {"checks": checks, "met": all(checks.values()),
            "unmet": sorted(k for k, v in checks.items() if not v),
            "note": ("one seed, one bounded exploratory run; meeting this pattern "
                     "establishes functional closure of the mechanism and no claim about "
                     "general foraging competence")}


# ---------------------------------------------------------------------------
# The Emergence Ledger rows this condition adds.
# ---------------------------------------------------------------------------

def ledger_rows() -> Tuple[LG.LedgerEntry, ...]:
    """Every behaviour this condition can exhibit, classified into exactly one origin.

    The pre-registered rows in :mod:`seed_world.phase3f_ledger` already class the unbiased
    random walk as hard-coded instinct and food contact as world physics. These rows record
    what the v0.2 survival ROM adds — and every one of them is ``claimable: False``, because
    preinstalling a capacity forfeits the right to call it emergent.
    """
    return (
        LG.LedgerEntry(
            behavior="exploring when no compact local signal is visible",
            origin=LG.ORIGIN_INSTINCT,
            evidence=("phase3f_instinct.decide falls through to the inherited v0.1 seeded "
                      "random walk when no rule above it fires"),
            claimable=False,
            note="a preinstalled search routine now exists; 'the agent searches' is forfeit"),
        LG.LedgerEntry(
            behavior="investigating a compact perceptual discontinuity",
            origin=LG.ORIGIN_INSTINCT,
            evidence=("the approach rule, declared in INSTINCT_MANIFEST and computed from "
                      "the raw ray horizon's depth steps"),
            claimable=False,
            note="initial curiosity and first approach are preinstalled, not learned"),
        LG.LedgerEntry(
            behavior="orienting the body toward a visible local signal",
            origin=LG.ORIGIN_INSTINCT,
            evidence="the approach rule selects the support turn that reduces the cue offset",
            claimable=False,
            note="visual orientation is preinstalled; it is not evidence of learned seeking"),
        LG.LedgerEntry(
            behavior="turning away from an extended near surface",
            origin=LG.ORIGIN_INSTINCT,
            evidence="the avoidance rule, from ray geometry alone, never from object type",
            claimable=False,
            note="obstacle turning is preinstalled; the pre-registered 'route and obstacle "
                 "behaviour' row's learned reading is forfeit for this condition"),
        LG.LedgerEntry(
            behavior="continuing to pursue briefly after a signal disappears",
            origin=LG.ORIGIN_INSTINCT,
            evidence=("the bounded persistence rule and its fixed horizon, carried in "
                      "InstinctState and reset for every organism"),
            claimable=False,
            note="bounded working state, not episodic memory"),
        LG.LedgerEntry(
            behavior="hunger lengthening pursuit persistence",
            origin=LG.ORIGIN_INSTINCT,
            evidence=("persist_horizon(hunger); energy modulates a scalar horizon and "
                      "supplies no direction anywhere in the ROM"),
            claimable=False),
        LG.LedgerEntry(
            behavior="a consumed source disappearing and the next one becoming visible",
            origin=LG.ORIGIN_PHYSICS,
            evidence=("the environment consumes the touched source and activates the next "
                      "of a schedule resolved before the bout; the organism is told nothing"),
            claimable=False),
        LG.LedgerEntry(
            behavior="energy being restored to full by contact",
            origin=LG.ORIGIN_PHYSICS,
            evidence="the unchanged registered energy mechanism (phase3f_energy_body.step)",
            claimable=False),
        LG.LedgerEntry(
            behavior="which perceptual transitions the forward model predicts well",
            origin=LG.ORIGIN_LEARNED,
            evidence=("the predictor and integrator keep their established per-transition "
                      "update; nothing about food memory is involved"),
            claimable=True,
            note="perceptual dynamics only; no behavioural claim rests on it here"),
        LG.LedgerEntry(
            behavior="the true distance from body to source falling during a pursuit bout",
            origin=LG.ORIGIN_ARTIFACT,
            evidence=("computed post hoc in the sidecar from god-view positions the organism "
                      "never receives; it is a measurement of the instinct, not a behaviour "
                      "of its own"),
            claimable=False,
            note="reported as evidence about a hard-coded rule, never as an emergent result"),
    )


def build_ledger(record_kind: str = INNATE_RECORD_KIND) -> Dict[str, Any]:
    """The mandatory ledger for this condition, pre-registered rows included."""
    return LG.build_ledger(record_kind=record_kind, observed=list(ledger_rows()))


# ---------------------------------------------------------------------------
# The one integrated local run.
# ---------------------------------------------------------------------------

def _instinct_manifest_record() -> Dict[str, Any]:
    content = {
        "schema": "phase3f_instinct_manifest",
        "schema_version": "1.0",
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": INNATE_PROTOCOL_VERSION,
        "record_kind": INNATE_RECORD_KIND,
        "instinct_manifest": INST.INSTINCT_MANIFEST,
        "instinct_manifest_sha256": INST.manifest_hash(),
        "validation": INST.validate(),
        "historical_v0_1": {
            "path": "experiment/seed_world/instinct.py",
            "preserved_unmodified": True,
            "note": ("the frozen v0.1 module still reproduces v0.1; the v0.2 ROM is a "
                     "separate module under the v0.2 tree"),
        },
    }
    return {"content": content, "manifest_sha256": sha256_of(content)}


def _source_schedule_record(schedule: Dict[str, List[Dict[str, Any]]]) -> Dict[str, Any]:
    content = {
        "schema": "phase3f_innate_source_schedule",
        "schema_version": "1.0",
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": INNATE_PROTOCOL_VERSION,
        "record_kind": INNATE_RECORD_KIND,
        "determined_before_the_bout": True,
        "sources_per_bout": INNATE_SOURCES_PER_EPISODE,
        "rng_domain": S.DOMAIN_FOOD,
        "key_components": list(S.DOMAIN_DEPENDENCIES[S.DOMAIN_FOOD]),
        "first_source_identical_to_historical_placement": True,
        "reaches_the_agent": False,
        "placements": schedule,
    }
    return {"content": content, "manifest_sha256": sha256_of(content)}


def run_innate_probe(*, encoder, out_dir: Optional[str] = None, bank=None,
                     progress=None, episodes: int = INNATE_EPISODES,
                     n_layouts: int = INNATE_N_LAYOUTS,
                     world_seed: Optional[int] = None,
                     model_seed: Optional[int] = None,
                     recorder_factory: Optional[Any] = None) -> Dict[str, Any]:
    """One bounded, exploratory innate-foraging run: one organism identity, one seed.

    No sweep, no seed search, no tuning, no retry on behaviour, no formal token, no notebook
    and no memory mechanism. The permitted conclusions are exactly the twelve integrated
    observations the protocol asks for, and none of them is a claim about general foraging
    competence.

    ``world_seed`` and ``model_seed`` are the closure campaign's registered replicate bundle.
    While both are ``None`` — the local probe's call — they resolve to the single registered
    :data:`INNATE_SEED`, so the executed path is byte-for-byte the committed one. They are
    supplied only from a committed seed registry; there is no CLI flag and no search.

    ``recorder_factory`` optionally supplies the strictly passive website-replay writer for
    each bout. While it is ``None`` the loop records nothing extra and behaves identically.
    """
    started = time.time()
    world_seed = INNATE_SEED if world_seed is None else int(world_seed)
    model_seed = INNATE_SEED if model_seed is None else int(model_seed)
    root = out_dir or os.path.join(R.DEFAULT_OUT_DIR, "_innate_foraging_probe",
                                   INNATE_PROTOCOL_VERSION)
    bank = list(bank if bank is not None else RL.build_bank())
    envs = R._environments(bank, INNATE_ROLE, world_seed, int(n_layouts))
    renderer_for = R._renderer_cache()

    agent = AG.build_agent(INNATE_CONDITION, model_seed)
    hashes_start = agent.state_hashes()
    memory_at_birth = agent.food_memory.as_record()

    schedule: Dict[str, List[Dict[str, Any]]] = {}
    traces: List[InnateTrace] = []
    for i in range(int(episodes)):
        env = envs[i % len(envs)]
        recorder = None if recorder_factory is None else recorder_factory(i)
        trace = run_innate_episode(agent, env, encoder=encoder, renderer_for=renderer_for,
                                   role=INNATE_ROLE, episode=i, learning=True,
                                   recorder=recorder)
        traces.append(trace)
        pose = env.start_pose(role=INNATE_ROLE, episode=i)
        schedule[f"{env.layout_id}#episode{i}"] = [
            f.sidecar_record() for f in FOOD.predeclare_sequence(
                env.base_world, role=INNATE_ROLE, world_seed=env.world_seed,
                layout_id=env.layout_id, episode=i, count=INNATE_SOURCES_PER_EPISODE,
                radius=env.radius, start_pose=(pose.x, pose.y), morphology=env.morphology)]
        if progress:
            progress(f"[3f-innate] episode {i + 1}/{episodes} {env.layout_id}: "
                     f"{trace.outcome}, {trace.n_transitions} transitions, "
                     f"{trace.n_feedings} natural feeding(s), "
                     f"modes {trace.mode_counts}")

    # The three gates run BEFORE anything is summarized, so a summary can only ever be
    # produced for a run in which no gate was violated.
    authority = [assert_action_authority(tr) for tr in traces]
    memory_gate = [assert_no_food_memory_use(tr) for tr in traces]
    privileged = [assert_sidecar_never_entered_agent_path(tr) for tr in traces]

    summary = summarize(traces)
    closure = functional_closure(summary)
    ledger = build_ledger()
    instinct_manifest = _instinct_manifest_record()
    source_schedule = _source_schedule_record(schedule)

    content = {
        "schema": "phase3f_innate_foraging_result",
        "schema_version": "1.0",
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": INNATE_PROTOCOL_VERSION,
        "parent_protocol_version": cfg.PROTOCOL_VERSION,
        "settings_sha256": cfg.settings_sha256(),
        "data_namespace": cfg.DATA_NAMESPACE,
        "record_kind": INNATE_RECORD_KIND,
        "marker": INNATE_MARKER,
        "scientific": False,
        "verdict": None,
        "shape": {"condition": INNATE_CONDITION, "seed": world_seed,
                  "world_seed": world_seed, "model_seed": model_seed, "role": INNATE_ROLE,
                  "n_layouts": int(n_layouts), "episodes": int(episodes),
                  "sources_per_bout": INNATE_SOURCES_PER_EPISODE,
                  "layouts": [e.layout_id for e in envs],
                  "max_transitions": EP.resolve_horizon(None),
                  "seed_search": False, "tuning": False, "retries": 0,
                  "parameter_exposure_flags": False, "food_memory_mechanism": False,
                  "forced_outcomes": False},
        "instinct": {"version": INST.INSTINCT_VERSION,
                     "policy_source": INST.POLICY_SOURCE,
                     "manifest_sha256": INST.manifest_hash(),
                     "arbitration_order": list(INST.ARBITRATION_ORDER),
                     "local_inputs": list(INST.LOCAL_INPUTS),
                     "excluded_information": list(INST.EXCLUDED_INFORMATION),
                     "forfeited_emergence_claims":
                         list(INST.FORFEITED_EMERGENCE_CLAIMS)},
        "summary": summary,
        "functional_closure": closure,
        "episodes": [tr.as_record() for tr in traces],
        "authority_gate": {
            "per_episode": authority,
            "n_fallback_replacements": summary["n_fallback_replacements"],
            "learned_value_selector_consulted": False},
        "memory_gate": {
            "food_memory_at_birth": memory_at_birth,
            "per_episode": memory_gate,
            "reads_or_writes_the_one_slot_memory": False,
            "replays_a_stored_fed_episode": False,
            "uses_the_50_50_starved_fed_memory_loss": False,
            "uses_a_learned_food_cue": False,
            "serializes_a_learned_food_association": False},
        "privileged_input_gate": privileged,
        "learning": {
            "predictor_and_integrator_updated": True,
            "value_backward_pass_run": False,
            "weights_changed": hashes_start != agent.state_hashes(),
            "state_hashes": {"start": hashes_start, "end": agent.state_hashes()},
            "parameter_counts": agent.parameter_counts()},
        "emergence_ledger_sha256": ledger["manifest_sha256"],
        "instinct_manifest_sha256": instinct_manifest["manifest_sha256"],
        "source_schedule_sha256": source_schedule["manifest_sha256"],
        "formal_gate": R.formal_gate_report(),
        "wall_seconds": round_field(time.time() - started),
        "environment": {"python": sys.version.split()[0], "platform": platform.system()},
        "permitted_conclusions": [
            "the survival ROM executes and drives the body",
            "natural repeated feeding within one organism does or does not occur",
            "the executed action does or does not orient toward a visible local signal",
            "the mechanism is or is not functionally closed on this one seed",
        ],
        "interpretation_limit": (
            "EXPLORATORY INNATE-FORAGING PROBE. One seed, one organism, reduced counts, no "
            "preregistered threshold, no control arm. Every directed behaviour here is "
            "hard-coded instinct and none of it is evidence of emergence. This single seed "
            "does not establish general foraging competence."),
    }
    record = {"content": content, "manifest_sha256": sha256_of(content)}

    ART.write(os.path.join(root, INSTINCT_MANIFEST_FILE), instinct_manifest)
    ART.write(os.path.join(root, SOURCE_SCHEDULE_FILE), source_schedule)
    ART.write(os.path.join(root, LEDGER_FILE), ledger)
    ART.write(os.path.join(root, RESULT_FILE), record)
    return {"root": root, "result": record, "ledger": ledger,
            "instinct_manifest": instinct_manifest, "source_schedule": source_schedule,
            "traces": traces}


__all__ = [
    "INNATE_PROTOCOL_VERSION", "INNATE_MARKER", "INNATE_RECORD_KIND", "INNATE_CONDITION",
    "INNATE_SEED", "INNATE_ROLE", "INNATE_N_LAYOUTS", "INNATE_EPISODES",
    "INNATE_SOURCES_PER_EPISODE", "OUTCOME_HORIZON", "INNATE_OUTCOMES",
    "SOURCE_INSTINCT", "FALLBACK_NONE", "InnateError", "PrivilegedInputViolation",
    "FeedingEvent", "InnateStep", "InnateSidecarStep", "InnateTrace",
    "run_innate_episode", "assert_action_authority", "assert_no_food_memory_use",
    "assert_sidecar_never_entered_agent_path", "pursuit_bouts", "pursuit_summary",
    "orientation_summary", "surface_summary", "summarize", "functional_closure",
    "ledger_rows", "build_ledger", "run_innate_probe",
    "RESULT_FILE", "LEDGER_FILE", "INSTINCT_MANIFEST_FILE", "SOURCE_SCHEDULE_FILE",
]
