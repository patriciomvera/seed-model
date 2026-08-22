"""The body: energy as a bodily resource, hunger as its deficit, weakness as its consequence.

This module is deliberately tiny and deliberately blind. Like the hunger module it replaces,
it imports **no world, no geometry, no food module and no perception**. An energy transition
is a function of the agent's own scalar state and one boolean the environment hands it, and
that absence is the structural form of Gate 2: the numbers this module produces could have
been produced by the agent from its own body alone.

The contract (amendment §5)::

    E_0   = 0.75                              energy at the start of every episode
    h_t   = 1 - E_t                           hunger is deficit, not an independent state
    E_t+1 = max(0, E_t - 1/256)               a non-resolving transition
    E     = 1.0                               on FED, in the terminal record

    with H = 192:  E_192 = 0.75 - 192/256 = 0 exactly, and h_192 = 1.0

Both constants are exact binary fractions (``3/4`` and ``2**-8``), and every intermediate
energy is an integer multiple of ``2**-8`` in ``[0, 0.75]``. The horizon endpoint is therefore
reached **exactly** under IEEE-754 double arithmetic, not within a tolerance — asserted at
import and again by the test suite.

The one bodily weakness rule (amendment O1)::

    translation_scale(E) = clip(E / E_0, 0, 1)

* it scales the **translational** component of every candidate and of every applied action;
* it does **not** scale rotation — the agent can keep turning and observing until it starves;
* it does not touch rendering, latents, integration, capacity or the learning rate.

What the rule represents, and nothing more: a deficit that grows through ``h_t``, movement
that is still attempted on every transition, translation that weakens progressively, and an
intact ability to look around right up to the end.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple

from seed_world import phase3f_energy_config as cfg
from seed_world.provenance import round_field, sha256_of


class EnergyError(ValueError):
    """An energy value left its declared bounds. Always a defect, never a result."""


# ---------------------------------------------------------------------------
# Energy and hunger.
# ---------------------------------------------------------------------------

def clamp(energy: float) -> float:
    """Clamp an energy value into ``[ENERGY_MIN, ENERGY_MAX]``."""
    return float(min(max(float(energy), cfg.ENERGY_MIN), cfg.ENERGY_MAX))


def check(energy: float) -> float:
    """Assert an energy value is in bounds and return it."""
    value = float(energy)
    if not (cfg.ENERGY_MIN - 1e-12 <= value <= cfg.ENERGY_MAX + 1e-12):
        raise EnergyError(f"energy {value!r} left [{cfg.ENERGY_MIN}, {cfg.ENERGY_MAX}]")
    return value


def initial_energy() -> float:
    """Energy at the start of every episode."""
    return float(cfg.ENERGY_INITIAL)


def hunger_of(energy: float) -> float:
    """``h_t = 1 - E_t``. Hunger is a readout of energy, never an independent state."""
    return float(cfg.ENERGY_MAX - check(energy))


def initial_hunger() -> float:
    """Hunger at the start of every episode — the complement of the initial energy."""
    return hunger_of(initial_energy())


def deplete(energy: float) -> float:
    """One non-resolving transition's metabolic cost. Constant and action-independent."""
    return max(cfg.ENERGY_MIN, check(energy) - cfg.METABOLIC_DECREMENT)


def is_exhausted(energy: float) -> bool:
    """True when the body has no energy left. The episode is then terminal."""
    return check(energy) <= cfg.ENERGY_MIN


def energy_after(n_transitions: int, start: Optional[float] = None) -> float:
    """Energy after ``n`` consecutive non-resolving transitions, computed by iteration.

    Iterated rather than solved in closed form on purpose: the iteration is what the episode
    actually does, so this function and the runner cannot disagree about rounding.
    """
    energy = initial_energy() if start is None else check(start)
    for _ in range(int(n_transitions)):
        energy = deplete(energy)
    return energy


def transitions_to_exhaustion(start: Optional[float] = None) -> int:
    """How many non-resolving transitions take a body from ``start`` energy to exactly zero.

    The episode horizon is **derived** from this rather than configured beside it. That is
    what makes "there is no neutral timeout" true by construction: a bout cannot run out of
    permitted transitions before it runs out of energy, because the two bounds are the same
    number. A horizon supplied independently could silently reintroduce the third outcome the
    amendment removed.
    """
    energy = initial_energy() if start is None else check(start)
    steps = 0
    while energy > cfg.ENERGY_MIN:
        energy = deplete(energy)
        steps += 1
        if steps > 100_000:                                # pragma: no cover - defect path
            raise EnergyError("energy depletion did not terminate")
    return steps


def assert_horizon_matches_energy(max_transitions: int,
                                  start: Optional[float] = None) -> Dict[str, Any]:
    """Refuse a horizon that does not coincide with energy exhaustion.

    Enforced rather than documented: if a caller could shorten the horizon independently, an
    episode could end having neither fed nor starved, and the two-outcome contract would be a
    convention instead of a mechanism.
    """
    required = transitions_to_exhaustion(start)
    if int(max_transitions) != required:
        raise EnergyError(
            f"horizon {int(max_transitions)} does not match energy exhaustion at "
            f"{required} transitions from E_0={initial_energy() if start is None else start}. "
            "The horizon is derived from the energy contract; a shorter one would let an "
            "episode end with neither FED nor STARVED, which the amendment forbids.")
    return {"max_transitions": int(max_transitions), "start_energy": float(
        initial_energy() if start is None else start), "coincides_with_exhaustion": True}


@dataclass(frozen=True)
class EnergyTransition:
    """One transition of the bodily state, with its terminal verdict."""

    energy_t: float
    energy_t1: float
    hunger_t: float
    hunger_t1: float
    fed: bool
    starved: bool
    r_food: float

    @property
    def terminal(self) -> bool:
        return bool(self.fed or self.starved)

    @property
    def outcome(self) -> str:
        if self.fed:
            return cfg.OUTCOME_FED
        if self.starved:
            return cfg.OUTCOME_STARVED
        return ""

    def as_record(self) -> Dict[str, Any]:
        return {"energy_t": round_field(self.energy_t),
                "energy_t1": round_field(self.energy_t1),
                "hunger_t": round_field(self.hunger_t),
                "hunger_t1": round_field(self.hunger_t1),
                "fed": bool(self.fed), "starved": bool(self.starved),
                "terminal": self.terminal, "outcome": self.outcome,
                "r_food": round_field(self.r_food)}


def step(energy_t: float, *, contact: bool) -> EnergyTransition:
    """Advance the bodily state once, in the amendment's frozen terminal order.

    ``contact`` is the environment's privileged verdict — world physics, the same place
    impenetrability lives — and it is the entire channel through which the food may influence
    the agent. Contact is tested **before** metabolic depletion, so a contact achieved on the
    final available transition counts as ``FED``: the agent that reaches food on its last
    step has eaten, not starved on the doorstep.
    """
    e_t = check(energy_t)
    if contact:
        return EnergyTransition(energy_t=e_t, energy_t1=float(cfg.ENERGY_ON_FEED),
                                hunger_t=hunger_of(e_t),
                                hunger_t1=hunger_of(cfg.ENERGY_ON_FEED),
                                fed=True, starved=False, r_food=float(cfg.R_FOOD))
    e_t1 = deplete(e_t)
    starved = is_exhausted(e_t1)
    return EnergyTransition(energy_t=e_t, energy_t1=e_t1, hunger_t=hunger_of(e_t),
                            hunger_t1=hunger_of(e_t1), fed=False, starved=starved,
                            r_food=float(cfg.R_ORDINARY))


# ---------------------------------------------------------------------------
# The one bodily weakness rule.
# ---------------------------------------------------------------------------

def translation_scale(energy: float) -> float:
    """``clip(E / E_0, 0, 1)`` — the only way energy changes what the body can do."""
    raw = check(energy) / float(cfg.TRANSLATION_SCALE_REFERENCE)
    return float(min(max(raw, 0.0), 1.0))


def effective_action(nominal: Tuple[float, float], energy: float) -> Tuple[float, float]:
    """The action the body can actually execute at this energy.

    The turn passes through untouched (:data:`ROTATION_IS_SCALED` is ``False``); the forward
    component is scaled. The result is what the physics applies **and** what the forward model
    is asked to anticipate — a candidate must never be predicted as a movement the body cannot
    make.
    """
    turn, forward = float(nominal[0]), float(nominal[1])
    return turn, forward * translation_scale(energy)


@dataclass(frozen=True)
class AppliedAction:
    """One action, recorded nominally and effectively, with the scale that separates them."""

    nominal_turn: float
    nominal_forward: float
    effective_turn: float
    effective_forward: float
    translation_scale: float

    @property
    def differs(self) -> bool:
        return (self.nominal_forward != self.effective_forward
                or self.nominal_turn != self.effective_turn)

    def as_record(self) -> Dict[str, Any]:
        return {"nominal_turn": round_field(self.nominal_turn),
                "nominal_forward": round_field(self.nominal_forward),
                "effective_turn": round_field(self.effective_turn),
                "effective_forward": round_field(self.effective_forward),
                "translation_scale": round_field(self.translation_scale),
                "nominal_and_effective_differ": self.differs}


def apply_energy(nominal: Tuple[float, float], energy: float) -> AppliedAction:
    """Build the recorded pair ``(nominal, effective)`` for one action at one energy."""
    scale = translation_scale(energy)
    turn, forward = float(nominal[0]), float(nominal[1])
    return AppliedAction(nominal_turn=turn, nominal_forward=forward,
                         effective_turn=turn, effective_forward=forward * scale,
                         translation_scale=scale)


def assert_not_idle(nominal: Tuple[float, float]) -> Tuple[float, float]:
    """Refuse an idle, wait or energy-saving no-op action.

    A locomotor action must be attempted on every non-terminal transition. An agent allowed to
    stand still would conserve energy perfectly and never eat, and Phase 3-F is not equipped
    to tell that failure mode apart from a competence — so the option does not exist.
    """
    turn, forward = float(nominal[0]), float(nominal[1])
    if forward <= 0.0:
        raise EnergyError(
            f"action {(turn, forward)!r} attempts no translation; there is no idle, wait or "
            "energy-saving no-op action in the registered set (amendment O1)")
    return turn, forward


# ---------------------------------------------------------------------------
# The manifest.
# ---------------------------------------------------------------------------

def build_energy_manifest() -> Dict[str, Any]:
    """The hashed declaration of the preinstalled body and its arithmetic.

    This is the Emergence Ledger's ``hard-coded instinct`` row in machine-readable form: what
    was preinstalled (that living costs energy and that exhaustion ends the bout), what it
    consumes (the agent's own scalar state and one environment verdict), and what it is
    forbidden to consume.
    """
    content = {
        "schema": "phase3f_energy_manifest",
        "schema_version": cfg.SCHEMA_ENERGY,
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "declares": ("living consumes an internal bodily resource, and exhausting it ends "
                     "the foraging bout"),
        "never_declares": ["what restores the resource", "what food looks like",
                           "where food is", "which direction to move",
                           "which action is correct", "whether an action makes progress"],
        "state": {
            "energy": {"symbol": "E_t", "range": [cfg.ENERGY_MIN, cfg.ENERGY_MAX],
                       "initial": round_field(cfg.ENERGY_INITIAL),
                       "interoceptive": True},
            "hunger": {"symbol": "h_t", "definition": "h_t = 1 - E_t",
                       "initial": round_field(cfg.HUNGER_INITIAL),
                       "independent_state": False},
            "metabolic_decrement": round_field(cfg.METABOLIC_DECREMENT),
            "action_dependent_metabolism": cfg.ACTION_DEPENDENT_METABOLISM,
            "max_transitions": cfg.MAX_TRANSITIONS,
            "energy_at_horizon": round_field(energy_after(cfg.MAX_TRANSITIONS)),
            "hunger_at_horizon": round_field(
                hunger_of(energy_after(cfg.MAX_TRANSITIONS))),
            "energy_one_step_before_horizon": round_field(
                energy_after(cfg.MAX_TRANSITIONS - 1)),
            "saturates_before_horizon": False,
            "reaches_endpoint_exactly": energy_after(cfg.MAX_TRANSITIONS) == 0.0,
        },
        "terminal_events": {
            "FED": {"condition": "physical food contact before energy exhaustion",
                    "energy_in_terminal_record": round_field(cfg.ENERGY_ON_FEED),
                    "hunger_in_terminal_record": 0.0,
                    "teaching_pulse": round_field(cfg.R_FOOD),
                    "pulse_lasts_n_transitions": 1},
            "STARVED": {"condition": "energy reaches zero without food contact",
                        "terminal_target": round_field(cfg.R_STARVED)},
            "neutral_timeout_exists": False,
            "contact_tested_before_depletion": True,
            "contact_on_final_transition_counts_as_FED": True,
        },
        "reward": {
            "ordinary_transition": round_field(cfg.R_ORDINARY),
            "grows_with_waiting": False,
            "note": ("the pulse is constant, so reaching food later is never worth more; "
                     "with a fixed discount, earlier feeding always returns strictly more"),
        },
        "embodiment": {
            "translation_scale": "clip(E_t / E_0, 0, 1)",
            "reference": round_field(cfg.TRANSLATION_SCALE_REFERENCE),
            "scale_at_episode_start": round_field(translation_scale(cfg.ENERGY_INITIAL)),
            "rotation_is_scaled": cfg.ROTATION_IS_SCALED,
            "idle_action_exists": cfg.IDLE_ACTION_EXISTS,
            "scales_rendering_or_latents": False,
            "scales_network_capacity_or_learning_rate": False,
            "action_support_unchanged": True,
        },
        "gate_1_defence": ("a self-supervised predictor has no body to run down; an "
                           "energetic bound cannot be bootstrapped from prediction error, so "
                           "admitting it forfeits the right to call HAVING a need emergent "
                           "and buys the right to ask whether RESOLVING it is learned"),
        "gate_2_defence": ("interoceptive: energy and its deficit are properties of the "
                           "agent's own body, not readings of the world; this module imports "
                           "no world, no geometry, no food and no perception"),
        "emergence_ledger_origin": "hard-coded instinct",
    }
    return {"content": content, "manifest_sha256": sha256_of(content)}


def _validate() -> None:
    """Assert the arithmetic at import, so a regression cannot load silently."""
    assert initial_energy() == 0.75 and initial_hunger() == 0.25
    assert hunger_of(initial_energy()) + initial_energy() == cfg.ENERGY_MAX

    ordinary = step(initial_energy(), contact=False)
    assert ordinary.r_food == 0.0, "an ordinary transition pays exactly zero"
    assert ordinary.energy_t1 < ordinary.energy_t
    assert not ordinary.terminal

    fed = step(0.1, contact=True)
    assert fed.fed and not fed.starved and fed.r_food == cfg.R_FOOD
    assert fed.energy_t1 == cfg.ENERGY_ON_FEED and fed.hunger_t1 == 0.0

    # The horizon endpoint, reached exactly.
    assert energy_after(cfg.MAX_TRANSITIONS) == 0.0
    assert energy_after(cfg.MAX_TRANSITIONS - 1) > 0.0
    assert transitions_to_exhaustion() == cfg.MAX_TRANSITIONS
    assert_horizon_matches_energy(cfg.MAX_TRANSITIONS)
    # A reduced engineering fixture derives its own coinciding horizon.
    assert transitions_to_exhaustion(12 * cfg.METABOLIC_DECREMENT) == 12
    last = step(energy_after(cfg.MAX_TRANSITIONS - 1), contact=False)
    assert last.starved and last.energy_t1 == 0.0 and last.hunger_t1 == 1.0
    # The same final transition, resolved instead: FED wins because contact precedes depletion.
    won = step(energy_after(cfg.MAX_TRANSITIONS - 1), contact=True)
    assert won.fed and not won.starved

    # The weakness rule.
    assert translation_scale(cfg.ENERGY_INITIAL) == 1.0
    assert translation_scale(cfg.ENERGY_MAX) == 1.0, "clipped above the reference"
    assert translation_scale(0.0) == 0.0
    previous = 1.0
    for n in range(cfg.MAX_TRANSITIONS + 1):
        scale = translation_scale(energy_after(n))
        assert scale <= previous + 1e-15, "translation must never strengthen"
        previous = scale
    turn, forward = effective_action((0.3, 0.6), cfg.ENERGY_INITIAL)
    assert (turn, forward) == (0.3, 0.6), "a full-energy body executes its nominal action"
    turn, forward = effective_action((0.3, 0.6), cfg.ENERGY_INITIAL / 2.0)
    assert turn == 0.3, "rotation is not scaled in v0.2"
    assert abs(forward - 0.3) < 1e-12


_validate()


__all__ = [
    "EnergyError", "clamp", "check", "initial_energy", "hunger_of", "initial_hunger",
    "deplete", "is_exhausted", "energy_after", "transitions_to_exhaustion",
    "assert_horizon_matches_energy", "EnergyTransition", "step",
    "translation_scale", "effective_action", "AppliedAction", "apply_energy",
    "assert_not_idle", "build_energy_manifest",
]
