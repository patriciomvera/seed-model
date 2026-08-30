"""Successful-trajectory credit: one bounded backward Monte Carlo pass over the lived bout.

This module is where "the agent remembers how it ate" becomes a weight change, and it is
therefore the module with the most to prove. Two structural facts do most of the proving.

**It imports no world.** No ``geometry``, no ``collision``, no ``layouts``, no food module,
no episode module. The credit path *cannot* read a position, a distance, a bearing, a layout
id or a food label, because it has no way to reach one. :func:`assert_world_free` parses this
module's own source and asserts it, in the idiom
:func:`seed_world.phase3f_value.assert_world_free` established.

**Its only food-linked input is one boolean and one constant.** The episode ended ``FED`` or
``STARVED``; on ``FED`` the terminal pulse is exactly ``R_FOOD = 1.0``. Nothing accompanies
it: not what resolved the need, not where, not whether an action helped.

The rule (amendment O2), with its indexing spelled out because an off-by-one here would
silently change the scientific contract::

    transitions are indexed t = 0, 1, ..., T-1        zero-based, in lived order
    the terminal event happens ON transition T-1

    FED:      G_t = gamma ** (T - 1 - t) * R_FOOD     so  G_{T-1} = R_FOOD exactly
    STARVED:  G_t = R_STARVED = 0.0                   for every t

The amendment states the same rule with one-based indexing as ``G_t = gamma**(T-t)``; the
two agree under ``t_zero_based = t_one_based - 1``, and :func:`monte_carlo_returns` is tested
at both endpoints so the mapping cannot drift.

Two consequences the design leans on:

* the whole successful route is valued in **one** pass, so a feeding event is not consumed
  once and discarded the way TD(0) with no replay consumed it;
* from an otherwise identical prior state, **earlier contact always returns strictly more**:
  the return from the start of a bout that fed on transition ``k`` is exactly ``gamma**k``,
  which is strictly decreasing in ``k`` over the whole horizon.

What may never enter: an invented trajectory, a future observation the agent had not yet
made at the time it acted, a god's-eye state, a target coordinate, or validation evidence.
The payload is checked for those, by field name, before a single gradient is taken.
"""

from __future__ import annotations

import ast
import inspect
import sys
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence

import numpy as np
import torch

from seed_world import phase3f_energy_config as cfg
from seed_world.provenance import round_field, sha256_of

#: Modules whose mere appearance here would mean the credit path could reach the world.
FORBIDDEN_MODULES = (
    "geometry", "collision", "layouts", "raycasting", "binocular", "pose", "render",
    "phase3f_food", "phase3f_episodes", "phase3f_energy_food", "phase3f_energy_episodes",
    "phase3d_layouts", "phase3f_roles", "phase3d_world", "phase3e_world",
)

#: Field names that would smuggle privileged state into the learner payload. Checked by name
#: on every stored transition, so a future refactor cannot widen the payload quietly.
FORBIDDEN_PAYLOAD_FIELDS = (
    "food_position", "food_radius", "food_polygon", "food_contact", "agent_food_distance",
    "agent_food_bearing", "agent_food_visible", "food_schedule_key", "food_episode_index",
    "pose", "pose_t", "pose_t1", "x", "y", "heading", "layout_id", "world_seed",
    "start_distance_to_food", "steps_to_first_contact", "episode_outcome",
    "validation_metric", "future_observation",
)


class CreditError(RuntimeError):
    """A credit-assignment invariant broke. Always a defect, never a result."""


def _this_module():
    return sys.modules[__name__]


def assert_world_free() -> Dict[str, Any]:
    """Parse this module and assert the credit path cannot reach world state.

    Executable rather than promised, and identifiers-only so this file can *say* the word
    "world" in a docstring without failing its own check.
    """
    tree = ast.parse(inspect.getsource(_this_module()))
    used: set = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            used.add(node.id)
        elif isinstance(node, ast.Attribute):
            used.add(node.attr)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                used.update(alias.name.split("."))
                if alias.asname:
                    used.add(alias.asname)
        elif isinstance(node, ast.ImportFrom):
            for part in (node.module or "").split("."):
                used.add(part)
            for alias in node.names:
                used.add(alias.name)
                if alias.asname:
                    used.add(alias.asname)
    hits = sorted(name for name in FORBIDDEN_MODULES if name in used)
    if hits:
        raise CreditError(
            f"the credit path references world modules {hits}; it must learn from the "
            "agent's own lived belief, its own body state and one terminal verdict alone")
    return {"module": __name__, "forbidden_modules": list(FORBIDDEN_MODULES),
            "referenced": False,
            "checked": "parsed source (identifiers, attributes, imports)"}


# ---------------------------------------------------------------------------
# The lived episode buffer.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class LivedTransition:
    """One transition the agent actually lived, detached and agent-facing only.

    ``belief`` and the two scalars are exactly what the value head consumes. There is no slot
    for a position, a distance, a bearing or an outcome label, and :func:`assert_payload_clean`
    proves the absence rather than trusting it.
    """

    belief: torch.Tensor            # detached, shape (1, belief_dim)
    energy_t: float
    hunger_t: float
    nominal_action: tuple
    effective_action: tuple
    prediction_error: float

    def as_record(self) -> Dict[str, Any]:
        return {"energy_t": round_field(self.energy_t),
                "hunger_t": round_field(self.hunger_t),
                "nominal_action": [round_field(v) for v in self.nominal_action],
                "effective_action": [round_field(v) for v in self.effective_action],
                "prediction_error": round_field(self.prediction_error)}

    @staticmethod
    def fields() -> tuple:
        return ("belief", "energy_t", "hunger_t", "nominal_action", "effective_action",
                "prediction_error")


class EpisodeBuffer:
    """The transitions of the episode currently being lived, and nothing else.

    Cleared at every episode boundary. It is not a replay buffer: it holds one bout, it is
    consumed by exactly one backward pass, and it is then discarded. Nothing from an earlier
    episode is available to it, so no cross-episode shuffle is even possible.
    """

    def __init__(self) -> None:
        self._items: List[LivedTransition] = []
        self.n_episodes_closed = 0

    def __len__(self) -> int:
        return len(self._items)

    @property
    def transitions(self) -> List[LivedTransition]:
        return list(self._items)

    def reset(self) -> None:
        self._items = []

    def append(self, transition: LivedTransition) -> None:
        if not isinstance(transition, LivedTransition):
            raise CreditError("only a LivedTransition may enter the episode buffer")
        self._items.append(transition)

    def close(self) -> List[LivedTransition]:
        """Hand over the lived episode and clear, so it can never be replayed twice."""
        items = self._items
        self._items = []
        self.n_episodes_closed += 1
        return items


def assert_payload_clean(payload: Any) -> Dict[str, Any]:
    """Refuse a learner payload that carries any privileged field, by name.

    Accepts a :class:`LivedTransition`, a mapping, or a sequence of either.
    """
    def _check_one(item: Any) -> None:
        if isinstance(item, LivedTransition):
            names = set(LivedTransition.fields())
        elif isinstance(item, dict):
            names = set(item)
        else:
            names = {n for n in dir(item) if not n.startswith("_")}
        bad = sorted(names & set(FORBIDDEN_PAYLOAD_FIELDS))
        if bad:
            raise CreditError(
                f"the learner payload carries privileged fields {bad}; the backward pass "
                "learns from the agent's own lived experience and one terminal verdict, "
                "never from god's-eye state")

    items = payload if isinstance(payload, (list, tuple)) else [payload]
    for item in items:
        _check_one(item)
    return {"n_checked": len(items), "forbidden_fields": list(FORBIDDEN_PAYLOAD_FIELDS),
            "clean": True}


# ---------------------------------------------------------------------------
# Monte Carlo returns.
# ---------------------------------------------------------------------------

def monte_carlo_returns(n_transitions: int, *, fed: bool,
                        gamma: float = cfg.GAMMA,
                        r_food: float = cfg.R_FOOD,
                        r_starved: float = cfg.R_STARVED) -> List[float]:
    """The discounted terminal target of every transition of one lived episode.

    Zero-based: ``returns[t]`` is the target of the transition the agent took at index ``t``,
    and the terminal event happened on index ``T - 1``.

    ``FED``      ``returns[t] = gamma ** (T - 1 - t) * r_food``, so ``returns[-1] == r_food``.
    ``STARVED``  ``returns[t] = r_starved`` (zero) for every ``t``.
    """
    total = int(n_transitions)
    if total < 0:
        raise CreditError(f"an episode cannot have {total} transitions")
    if not fed:
        return [float(r_starved)] * total
    return [float(gamma) ** (total - 1 - t) * float(r_food) for t in range(total)]


def return_from_episode_start(transition_of_contact: int, *, gamma: float = cfg.GAMMA,
                              r_food: float = cfg.R_FOOD) -> float:
    """The discounted return a bout earns from its own start when it feeds at index ``k``.

    Exactly ``gamma ** k``: strictly decreasing in ``k``, so earlier feeding is always worth
    strictly more than later feeding, at every one of the 192 possible contact times.
    """
    return float(gamma) ** int(transition_of_contact) * float(r_food)


def assert_earlier_is_better(*, max_transitions: int = cfg.MAX_TRANSITIONS,
                             gamma: float = cfg.GAMMA) -> Dict[str, Any]:
    """Assert monotonicity over EVERY possible contact time, not at sampled points.

    A design in which delay pays must fail here rather than be caught by reading. This is the
    executable form of amendment F19.
    """
    values = [return_from_episode_start(k, gamma=gamma) for k in range(int(max_transitions))]
    for k in range(len(values) - 1):
        if not values[k] > values[k + 1]:
            raise CreditError(
                f"feeding at transition {k} returns {values[k]!r}, which is not strictly "
                f"greater than feeding at {k + 1} ({values[k + 1]!r}); the reward structure "
                "would pay a premium for delay")
    return {"n_contact_times_checked": len(values),
            "first": round_field(values[0]), "last": round_field(values[-1]),
            "strictly_decreasing": True, "gamma": gamma}


# ---------------------------------------------------------------------------
# The learner.
# ---------------------------------------------------------------------------

@dataclass
class BackwardPass:
    """One recorded backward pass over one lived episode."""

    outcome: str
    n_transitions: int
    n_updates: int
    terminal_target: float
    first_target: float
    last_target: float
    mean_abs_error: float
    mean_value_before: float
    value_state_changed: bool

    def as_record(self) -> Dict[str, Any]:
        return {"outcome": self.outcome, "n_transitions": int(self.n_transitions),
                "n_updates": int(self.n_updates),
                "terminal_target": round_field(self.terminal_target),
                "first_transition_target": round_field(self.first_target),
                "last_transition_target": round_field(self.last_target),
                "mean_abs_error": round_field(self.mean_abs_error),
                "mean_value_before": round_field(self.mean_value_before),
                "value_state_changed": bool(self.value_state_changed),
                "passes": cfg.BACKWARD_PASSES_PER_EPISODE}


class EpisodicValueLearner:
    """Full-episode Monte Carlo on ``V_food(b_t, h_t)``, one bounded backward pass per bout.

    The optimizer lineage is the registered one, unchanged: the same family, the same learning
    rate derived from the same offline base, the same weight decay and the same gradient
    clipping the historical TD learner used. Only the *target* changed, which is exactly the
    decision the amendment authorized and nothing more.
    """

    #: One optimizer step per lived transition. Declared rather than inferred, so a
    #: consistency check can ask a learner what it does instead of assuming the registered
    #: answer; the bounded-memory subclass declares ``per_episode``.
    granularity: str = "per_transition"

    def __init__(self, value, *, lr: float = cfg.VALUE_LEARNING_RATE):
        self.value = value
        self.optimizer = torch.optim.AdamW(value.parameters(), lr=float(lr),
                                           weight_decay=cfg.WEIGHT_DECAY)
        self.n_passes = 0
        self.n_updates = 0
        self.passes: List[BackwardPass] = []
        # An optional strictly passive reader (``phase3f_energy_retention``). While it is
        # ``None`` the executed path below is byte-for-byte the registered one; an observer
        # only ever *reads* already-computed quantities and may never take a step.
        self.observer: Optional[Any] = None

    def learn_from_episode(self, transitions: Sequence[LivedTransition], *, fed: bool,
                           outcome: str, **episode_identity: Any) -> BackwardPass:
        """Exactly one bounded backward pass over the transitions the agent just lived.

        Called **after** the terminal event, never during the bout, so no future observation
        can reach the action that was already taken.

        ``episode_identity`` (``natural``, ``phase``, ``episode_index``) is accepted and
        **ignored** here. This learner has no memory to write, so nothing about it depends on
        which episode it is looking at; the keyword exists only so the one call site in
        :mod:`seed_world.phase3f_energy_agent` can serve both this registered path and the
        bounded-memory subclass without branching on the learner's type. The executed
        arithmetic below is byte-for-byte the registered one.
        """
        assert_payload_clean(list(transitions))
        total = len(transitions)
        targets = monte_carlo_returns(total, fed=fed)
        before = _state_signature(self.value)
        observer = self.observer
        if observer is not None:
            # Read every prediction BEFORE a single step is taken. The sweep below runs in
            # reverse and steps as it goes, so its own in-pass readings are contaminated for
            # every transition but the terminal one; this hook is outside the loop for
            # exactly that reason.
            observer.before_sweep(self, list(transitions), list(targets),
                                  fed=fed, outcome=outcome)

        errors: List[float] = []
        values_before: List[float] = []
        # Backward over the lived order: the terminal transition first, then its predecessors.
        for t in range(total - 1, -1, -1):
            item = transitions[t]
            target = torch.tensor([float(targets[t])], dtype=torch.float32)
            predicted = self.value(item.belief, item.hunger_t)
            if not torch.isfinite(predicted).all():
                raise CreditError("non-finite value estimate during the backward pass")
            loss = 0.5 * (predicted - target).pow(2).mean()
            self.optimizer.zero_grad(set_to_none=True)
            loss.backward()
            # ``clip_grad_norm_`` already computes and returns the pre-clip total norm; the
            # name binding below is the whole instrumentation. No second clip, no second
            # backward, and the clipping itself is the registered one, unchanged.
            grad_norm = torch.nn.utils.clip_grad_norm_(self.value.parameters(),
                                                       cfg.GRAD_CLIP_NORM)
            self.optimizer.step()
            v = float(predicted.detach().reshape(-1)[0].item())
            if observer is not None:
                observer.note_step(t, float(loss.detach().item()), float(grad_norm))
            values_before.append(v)
            errors.append(abs(float(targets[t]) - v))
            self.n_updates += 1

        self.n_passes += 1
        record = BackwardPass(
            outcome=outcome, n_transitions=total, n_updates=total,
            terminal_target=(float(targets[-1]) if targets else 0.0),
            first_target=(float(targets[0]) if targets else 0.0),
            last_target=(float(targets[-1]) if targets else 0.0),
            mean_abs_error=(float(np.mean(errors)) if errors else 0.0),
            mean_value_before=(float(np.mean(values_before)) if values_before else 0.0),
            value_state_changed=(total > 0 and _state_signature(self.value) != before))
        self.passes.append(record)
        if observer is not None:
            # The same frozen inputs, re-read after the sweep. This is the "did the
            # prediction move toward its target" measurement the audit could not make.
            observer.after_sweep(self, fed=fed, outcome=outcome)
        return record

    def summary(self) -> Dict[str, Any]:
        if not self.passes:
            return {"n_passes": 0, "n_updates": 0,
                    "rule": cfg.CREDIT_ASSIGNMENT_RULE}
        fed = [p for p in self.passes if p.outcome == cfg.OUTCOME_FED]
        starved = [p for p in self.passes if p.outcome == cfg.OUTCOME_STARVED]
        return {
            "rule": cfg.CREDIT_ASSIGNMENT_RULE,
            "target": cfg.CREDIT_TARGET_DEFINITION,
            "n_passes": self.n_passes,
            "n_updates": self.n_updates,
            "passes_per_episode": cfg.BACKWARD_PASSES_PER_EPISODE,
            "multi_pass_replay": cfg.MULTI_PASS_REPLAY,
            "n_fed_passes": len(fed),
            "n_starved_passes": len(starved),
            "fed_terminal_targets_all_r_food": all(
                abs(p.terminal_target - cfg.R_FOOD) < 1e-12 for p in fed),
            "starved_targets_all_zero": all(p.terminal_target == 0.0 for p in starved),
            "mean_abs_error": round_field(
                float(np.mean([p.mean_abs_error for p in self.passes]))),
            "gamma": cfg.GAMMA,
            "optimizer": cfg.OPTIMIZER,
            "learning_rate": cfg.VALUE_LEARNING_RATE,
            "optimizer_lineage_unchanged": True,
        }


def _state_signature(module) -> str:
    """A cheap content signature of a module's parameters, for change detection."""
    with torch.no_grad():
        flat = torch.cat([p.detach().reshape(-1) for p in module.parameters()])
        return sha256_of([round(float(v), 9) for v in flat[:64].tolist()]
                         + [round(float(flat.sum().item()), 9)])


def build_credit_manifest() -> Dict[str, Any]:
    """The hashed declaration of the credit-assignment mechanism."""
    content = {
        "schema": "phase3f_energy_credit_manifest",
        "schema_version": cfg.SCHEMA_SETTINGS,
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "rule": cfg.CREDIT_ASSIGNMENT_RULE,
        "supersedes": "TD(0)-only food credit with no replay",
        "target": cfg.CREDIT_TARGET_DEFINITION,
        "indexing": {
            "zero_based": True,
            "terminal_transition_index": "T - 1",
            "fed_target": "gamma ** (T - 1 - t) * R_FOOD",
            "starved_target": "R_STARVED = 0.0",
            "amendment_one_based_form": "gamma ** (T - t) * r_food",
            "agreement": "t_zero_based = t_one_based - 1",
        },
        "gamma": cfg.GAMMA,
        "r_food": cfg.R_FOOD,
        "r_starved": cfg.R_STARVED,
        "backward_passes_per_episode": cfg.BACKWARD_PASSES_PER_EPISODE,
        "multi_pass_replay": cfg.MULTI_PASS_REPLAY,
        "external_consolidation_dataset": None,
        "buffer_scope": "the transitions of the episode currently being lived, and nothing else",
        "buffer_cleared_at_episode_boundary": True,
        "pass_runs_after_terminal_event": True,
        "future_information_in_action_selection": False,
        "forbidden_payload_fields": list(FORBIDDEN_PAYLOAD_FIELDS),
        "optimizer": cfg.OPTIMIZER,
        "learning_rate": cfg.VALUE_LEARNING_RATE,
        "weight_decay": cfg.WEIGHT_DECAY,
        "grad_clip_norm": cfg.GRAD_CLIP_NORM,
        "optimizer_lineage_unchanged": True,
        "monotonicity_guard": assert_earlier_is_better(),
        "world_free": assert_world_free(),
    }
    return {"content": content, "manifest_sha256": sha256_of(content)}


def _validate() -> None:
    """Assert the indexing at import, so an off-by-one cannot load silently."""
    assert_world_free()
    # A one-transition FED bout: its single transition IS the terminal one.
    assert monte_carlo_returns(1, fed=True) == [cfg.R_FOOD]
    # A three-transition FED bout, endpoints explicit.
    three = monte_carlo_returns(3, fed=True)
    assert abs(three[2] - cfg.R_FOOD) < 1e-15
    assert abs(three[1] - cfg.GAMMA * cfg.R_FOOD) < 1e-15
    assert abs(three[0] - cfg.GAMMA ** 2 * cfg.R_FOOD) < 1e-15
    assert monte_carlo_returns(3, fed=False) == [0.0, 0.0, 0.0]
    assert monte_carlo_returns(0, fed=True) == []
    # The one-based form of the amendment and the zero-based form used here agree.
    total = 7
    zero_based = monte_carlo_returns(total, fed=True)
    one_based = [cfg.GAMMA ** (total - t) * cfg.R_FOOD for t in range(1, total + 1)]
    assert all(abs(a - b) < 1e-15 for a, b in zip(zero_based, one_based))
    assert_earlier_is_better()


_validate()


__all__ = [
    "FORBIDDEN_MODULES", "FORBIDDEN_PAYLOAD_FIELDS", "CreditError", "assert_world_free",
    "LivedTransition", "EpisodeBuffer", "assert_payload_clean", "monte_carlo_returns",
    "return_from_episode_start", "assert_earlier_is_better", "BackwardPass",
    "EpisodicValueLearner", "build_credit_manifest",
]
