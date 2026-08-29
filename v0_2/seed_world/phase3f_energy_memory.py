"""One-slot episodic food memory, and the atomic episode-level value update that uses it.

The retention probe (``swm-p3f-0.3-energy-foraging-retention-probe-v1``, trace ``fa6f9e81``,
analysis ``00929b0d``) established the failure this module addresses, and nothing more:

* short ``FED`` bouts were written into ``V_food``; long ones often were not (6/10);
* later ``STARVED`` bouts erased most of what had been written (145 of 197 observations);
* the median material write kept **8.8%** of its magnitude by the end of learned training;
* no stable action coupling emerged (lived-action mean rank 8.209 against chance 8.0).

Two minimal changes follow, and only these two.

**1. The episode update becomes atomic.** The registered learner took one optimizer step per
transition, sweeping the bout in reverse. A long ``FED`` bout therefore spent most of its own
backward pass stepping on states whose targets are heavily discounted, after the terminal
transition had already moved the head; the recorded consequence was that the fit got *worse*
on 4/4 long bouts. Here one episode is one mean loss, one backward call and one optimizer
step. Nothing else about the update changes: same architecture, same optimizer, same learning
rate, same ``gamma``, same ``R_FOOD``, same Monte Carlo targets, same clipping path.

**2. The agent keeps exactly one remembered feeding.** Capacity is one episode. A natural
``FED`` bout replaces whatever was there; a ``STARVED`` bout never enters and never clears;
a forced or synthetic outcome never enters at all. While a memory exists, a ``STARVED``
episode's update is::

    loss = 0.5 * mean(current STARVED loss) + 0.5 * mean(stored FED memory loss)

so the two episodes carry equal weight **regardless of their lengths** — a 4-transition
feeding is not outvoted 48:1 by a 192-transition starvation. The stored episode is replayed
at most once per current episode.

This is deliberately **not** a replay buffer. There is no sampling, no priority, no
consolidation phase and no second capacity knob; :func:`assert_bounded` proves the absence
rather than promising it.

What the memory holds is what the value learner already consumes and nothing else: detached
beliefs, the lived hunger values, the Monte Carlo targets, an episode identity and a length.
Images, encoder outputs, gradients, optimizer states and checkpoints are refused by
:func:`assert_memory_payload_clean`, by type, before anything is stored.

Like :mod:`seed_world.phase3f_energy_credit`, this module **imports no world**, and
:func:`assert_world_free` parses its own source to prove it.
"""

from __future__ import annotations

import ast
import copy
import inspect
import sys
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import torch

from seed_world import phase3f_energy_config as cfg
from seed_world import phase3f_energy_credit as CR
from seed_world.provenance import round_field, sha256_of

#: The exploratory identity this mechanism runs under. Derived from the deterministic
#: retention-probe organism; it is not a new phase and not a formal condition.
FOOD_MEMORY_IDENTITY: str = "swm-p3f-0.3-energy-foraging-food-memory-probe-v1"

#: Capacity, in episodes. One. There is no second slot and no configuration that adds one.
MEMORY_CAPACITY_EPISODES: int = 1

#: The two halves of a ``STARVED``-with-memory update. Equal, and length-independent.
CURRENT_EPISODE_WEIGHT: float = 0.5
MEMORY_EPISODE_WEIGHT: float = 0.5

#: At most one replay of the stored episode per current episode.
MEMORY_REPLAYS_PER_EPISODE: int = 1

#: Exactly one optimizer step per episode, whatever the episode's length.
OPTIMIZER_STEPS_PER_EPISODE: int = 1

#: The learner's declared update granularity, so a consistency check can ask rather than
#: assume. The registered per-transition learner declares the other value.
GRANULARITY_PER_EPISODE: str = "per_episode"
GRANULARITY_PER_TRANSITION: str = "per_transition"

#: The observer's per-step hook is keyed by transition index. An atomic update has no single
#: transition, so it reports this sentinel rather than pretending to be transition 0.
EPISODE_LEVEL_STEP_INDEX: int = -1

#: The committed control this condition is compared against, by hash. Read-only, forever.
CONTROL_RETENTION_ARTIFACTS: Dict[str, str] = {
    "retention_trace_sha256":
        "fa6f9e811ed13b9b4ebd823f3747bd8fabce9fe61888cad7b2bdd28eac81e67c",
    "retention_analysis_sha256":
        "00929b0d55b85fdab6d4b9136ac6876bf584de2c6d94267c5e3d4e59c60b59c7",
    "food_schedule_sha256":
        "704224d026ca346117f16d0af2be3adfd6b28ac4e7b6be93c367d805429ee480",
    "settings_sha256":
        "5c4275b15f591d77843f4d7cd385e592d85c9c3a61e7ca995fafdf0ce9177c97",
}

#: The strongest permitted reading of this condition's probe.
CLAIM_BOUNDARY: str = (
    "The bounded food memory improved or failed to improve the persistence and behavioral "
    "use of naturally acquired food value under the registered local probe. One seed, one "
    "deterministic run, no preregistered threshold: it licenses no claim about general "
    "food-seeking competence and resolves no open decision.")

#: Modules whose mere appearance here would mean the memory could reach world state.
FORBIDDEN_MODULES = CR.FORBIDDEN_MODULES

#: Identifiers whose presence would mean this is a replay buffer rather than one slot.
FORBIDDEN_BUFFER_IDENTIFIERS = (
    "ReplayBuffer", "sample", "choice", "shuffle", "priority", "prioritized",
    "consolidate", "Consolidator", "capacity_for", "maxlen", "deque",
)

#: Payload types that must never be stored in the memory, checked by type before writing.
FORBIDDEN_MEMORY_TYPES = (bytes, bytearray, memoryview, np.ndarray)


class FoodMemoryError(RuntimeError):
    """A food-memory invariant broke. Always a defect, never a result."""


def _this_module():
    return sys.modules[__name__]


def _identifiers() -> set:
    """Every identifier, attribute, definition and import name this module's source uses."""
    tree = ast.parse(inspect.getsource(_this_module()))
    used: set = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            used.add(node.id)
        elif isinstance(node, ast.Attribute):
            used.add(node.attr)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            used.add(node.name)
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
    return used


def assert_world_free() -> Dict[str, Any]:
    """Parse this module and assert the memory path cannot reach world state."""
    hits = sorted(name for name in FORBIDDEN_MODULES if name in _identifiers())
    if hits:
        raise FoodMemoryError(
            f"the food-memory path references world modules {hits}; it may hold only what "
            "the value learner already consumes")
    return {"module": __name__, "forbidden_modules": list(FORBIDDEN_MODULES),
            "referenced": False,
            "checked": "parsed source (identifiers, attributes, imports)"}


def assert_bounded() -> Dict[str, Any]:
    """Parse this module and assert it is one slot, not a replay buffer.

    Executable rather than promised: a later refactor that reached for a sampler, a priority
    or a consolidation phase would fail here rather than be caught by reading.
    """
    hits = sorted(name for name in FORBIDDEN_BUFFER_IDENTIFIERS if name in _identifiers())
    if hits:
        raise FoodMemoryError(
            f"the food memory references {hits}; its capacity is exactly "
            f"{MEMORY_CAPACITY_EPISODES} episode and it has no sampling, priority or "
            "consolidation mechanism")
    if MEMORY_CAPACITY_EPISODES != 1:
        raise FoodMemoryError("capacity is one episode by construction")
    if abs(CURRENT_EPISODE_WEIGHT + MEMORY_EPISODE_WEIGHT - 1.0) > 1e-15:
        raise FoodMemoryError("the two halves of the balanced loss must sum to one")
    if CURRENT_EPISODE_WEIGHT != MEMORY_EPISODE_WEIGHT:
        raise FoodMemoryError("the two episodes must carry equal weight")
    return {"capacity_episodes": MEMORY_CAPACITY_EPISODES,
            "forbidden_identifiers": list(FORBIDDEN_BUFFER_IDENTIFIERS),
            "referenced": False,
            "replays_per_current_episode": MEMORY_REPLAYS_PER_EPISODE,
            "sampling_strategy": None, "priority_system": None,
            "consolidation_phase": None,
            "checked": "parsed source (identifiers, attributes, definitions)"}


def assert_memory_payload_clean(beliefs: Sequence[Any], hungers: Sequence[Any],
                                targets: Sequence[Any]) -> Dict[str, Any]:
    """Refuse anything that is not a detached belief tensor and two scalar sequences.

    The point is the *absence* of images, encoder outputs, gradients, optimizer states and
    checkpoints, so the check is by type rather than by field name, and it runs before a
    single tensor is retained.
    """
    if not (len(beliefs) == len(hungers) == len(targets)):
        raise FoodMemoryError(
            f"a stored episode must be rectangular: {len(beliefs)} beliefs, "
            f"{len(hungers)} hungers, {len(targets)} targets")
    for item in beliefs:
        if isinstance(item, FORBIDDEN_MEMORY_TYPES):
            raise FoodMemoryError(
                f"refusing to store {type(item).__name__} in the food memory: it holds "
                "detached beliefs, lived hunger values and Monte Carlo targets only")
        if not isinstance(item, torch.Tensor):
            raise FoodMemoryError(
                f"a stored belief must be a tensor, not {type(item).__name__}")
        if item.requires_grad or item.grad_fn is not None:
            raise FoodMemoryError(
                "refusing to store a belief that still carries a gradient; the memory holds "
                "detached values and never a live graph")
        if item.dim() != 2 or int(item.shape[0]) != 1:
            raise FoodMemoryError(
                f"a stored belief must have shape (1, belief_dim), not {tuple(item.shape)}")
    for label, values in (("hunger", hungers), ("target", targets)):
        for value in values:
            if isinstance(value, (torch.Tensor,) + FORBIDDEN_MEMORY_TYPES):
                raise FoodMemoryError(
                    f"a stored {label} must be a plain float, not {type(value).__name__}")
            if not np.isfinite(float(value)):
                raise FoodMemoryError(f"a stored {label} must be finite")
    return {"n_transitions": len(beliefs),
            "forbidden_types": [t.__name__ for t in FORBIDDEN_MEMORY_TYPES],
            "stores_images": False, "stores_encoder_outputs": False,
            "stores_gradients": False, "stores_optimizer_state": False,
            "stores_checkpoints": False, "clean": True}


# ---------------------------------------------------------------------------
# What is remembered.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class RememberedEpisode:
    """Exactly one naturally ``FED`` trajectory, detached and agent-facing only.

    Frozen, and its tensors are detached clones taken at write time, so the trajectory the
    agent goes on living cannot reach back and edit what was remembered.
    """

    beliefs: Tuple[torch.Tensor, ...]
    hungers: Tuple[float, ...]
    targets: Tuple[float, ...]
    outcome: str
    phase: Optional[str]
    episode_index: Optional[int]
    n_transitions: int
    written_at_updates: int

    def content_sha256(self) -> str:
        """A content digest of what is stored, so a round trip can be proved exact."""
        return sha256_of({
            "beliefs": [[round(float(v), 9) for v in b.reshape(-1).tolist()]
                        for b in self.beliefs],
            "hungers": [round(float(h), 9) for h in self.hungers],
            "targets": [round(float(g), 9) for g in self.targets],
            "outcome": self.outcome, "phase": self.phase,
            "episode_index": self.episode_index,
            "n_transitions": int(self.n_transitions),
            "written_at_updates": int(self.written_at_updates)})

    def as_record(self) -> Dict[str, Any]:
        """Scalars and identifiers only. No belief ever leaves memory."""
        return {"outcome": self.outcome, "phase": self.phase,
                "episode_index": self.episode_index,
                "n_transitions": int(self.n_transitions),
                "written_at_updates": int(self.written_at_updates),
                "first_target": (round_field(float(self.targets[0]))
                                 if self.targets else None),
                "terminal_target": (round_field(float(self.targets[-1]))
                                    if self.targets else None),
                "content_sha256": self.content_sha256()}


class OneSlotFoodMemory:
    """The agent's bounded episodic memory of feeding. Capacity: one episode.

    Starts empty. Only a **natural** ``FED`` episode may write it, and a write replaces
    whatever was there. A ``STARVED`` episode neither writes nor clears it. A forced or
    synthetic outcome is refused outright, so nothing that never happened can enter the
    scientific path. It survives a checkpoint round trip; it does not survive the creation of
    a new agent, because a new agent has not eaten yet.
    """

    capacity: int = MEMORY_CAPACITY_EPISODES

    def __init__(self, *, read_only: bool = False) -> None:
        self._slot: Optional[RememberedEpisode] = None
        self.read_only = bool(read_only)
        self.n_writes = 0
        self.n_write_attempts_refused = 0
        self.n_replays = 0

    # -- state ------------------------------------------------------------

    def __len__(self) -> int:
        return 0 if self._slot is None else 1

    @property
    def is_empty(self) -> bool:
        return self._slot is None

    def peek(self) -> Optional[RememberedEpisode]:
        """Read the remembered episode. Reading never mutates and never counts as a replay."""
        return self._slot

    def clear(self) -> None:
        """Forget. Used when an agent is reset; never used by a ``STARVED`` episode."""
        self._assert_writable("clear")
        self._slot = None

    # -- writing ----------------------------------------------------------

    def _assert_writable(self, what: str) -> None:
        if self.read_only:
            raise FoodMemoryError(
                f"refusing to {what} a read-only food memory: frozen evaluation may read "
                "the learned model but may not modify what the agent remembers")

    def write(self, beliefs: Sequence[torch.Tensor], hungers: Sequence[float],
              targets: Sequence[float], *, fed: bool, natural: bool, outcome: str,
              phase: Optional[str] = None, episode_index: Optional[int] = None,
              written_at_updates: int = 0) -> bool:
        """Store this trajectory if — and only if — it is a natural ``FED`` bout.

        Returns whether the slot was written. A refusal is a normal outcome, not an error:
        most episodes end ``STARVED`` and simply leave the memory exactly as it stands.
        """
        self._assert_writable("write")
        if (not fed) or str(outcome) != cfg.OUTCOME_FED or (not natural) or not len(beliefs):
            self.n_write_attempts_refused += 1
            return False
        assert_memory_payload_clean(beliefs, hungers, targets)
        self._slot = RememberedEpisode(
            beliefs=tuple(b.detach().clone().requires_grad_(False) for b in beliefs),
            hungers=tuple(float(h) for h in hungers),
            targets=tuple(float(g) for g in targets),
            outcome=str(outcome), phase=(None if phase is None else str(phase)),
            episode_index=(None if episode_index is None else int(episode_index)),
            n_transitions=len(beliefs), written_at_updates=int(written_at_updates))
        self.n_writes += 1
        return True

    def note_replay(self) -> None:
        """Record that the stored episode entered one current episode's loss. Bounded."""
        self.n_replays += 1

    # -- persistence ------------------------------------------------------

    def state_dict(self) -> Dict[str, Any]:
        """Serializable state, so a resumed agent does not forget its last food encounter."""
        base: Dict[str, Any] = {
            "schema": "phase3f_energy_food_memory_state",
            "capacity": int(self.capacity), "occupied": not self.is_empty,
            "n_writes": int(self.n_writes), "n_replays": int(self.n_replays)}
        slot = self._slot
        if slot is None:
            return base
        base.update({
            "beliefs": [b.detach().clone() for b in slot.beliefs],
            "hungers": list(slot.hungers), "targets": list(slot.targets),
            "outcome": slot.outcome, "phase": slot.phase,
            "episode_index": slot.episode_index,
            "n_transitions": int(slot.n_transitions),
            "written_at_updates": int(slot.written_at_updates),
            "content_sha256": slot.content_sha256()})
        return base

    def restore(self, state: Optional[Dict[str, Any]]) -> "OneSlotFoodMemory":
        """Restore from :meth:`state_dict`. The exact inverse, proved by content hash."""
        self._assert_writable("restore")
        if not state:
            self._slot = None
            return self
        self.n_writes = int(state.get("n_writes", 0))
        self.n_replays = int(state.get("n_replays", 0))
        if not state.get("occupied"):
            self._slot = None
            return self
        beliefs = [torch.as_tensor(b).detach().clone().requires_grad_(False)
                   for b in state["beliefs"]]
        hungers = [float(h) for h in state["hungers"]]
        targets = [float(g) for g in state["targets"]]
        assert_memory_payload_clean(beliefs, hungers, targets)
        self._slot = RememberedEpisode(
            beliefs=tuple(beliefs), hungers=tuple(hungers), targets=tuple(targets),
            outcome=str(state["outcome"]), phase=state.get("phase"),
            episode_index=state.get("episode_index"),
            n_transitions=int(state["n_transitions"]),
            written_at_updates=int(state.get("written_at_updates", 0)))
        recorded = state.get("content_sha256")
        if recorded is not None and self._slot.content_sha256() != recorded:
            raise FoodMemoryError(
                "a restored food memory does not reproduce its recorded content hash; a "
                "resumed agent must remember exactly what it remembered")
        return self

    def copy(self, *, read_only: bool = False) -> "OneSlotFoodMemory":
        """An independent copy sharing no storage with this one."""
        twin = OneSlotFoodMemory()
        twin.restore(copy.deepcopy(self.state_dict()))
        twin.n_write_attempts_refused = int(self.n_write_attempts_refused)
        twin.read_only = bool(read_only)
        return twin

    # -- reporting --------------------------------------------------------

    def as_record(self) -> Dict[str, Any]:
        """Scalars and identifiers only."""
        return {"capacity_episodes": int(self.capacity),
                "occupied": not self.is_empty,
                "read_only": bool(self.read_only),
                "n_writes": int(self.n_writes),
                "n_write_attempts_refused": int(self.n_write_attempts_refused),
                "n_replays": int(self.n_replays),
                "remembered": (None if self._slot is None else self._slot.as_record())}


# ---------------------------------------------------------------------------
# The atomic episode-level learner.
# ---------------------------------------------------------------------------

@dataclass
class _EpisodeLoss:
    """One episode's mean value loss, with the readings a record needs beside it."""

    loss: torch.Tensor
    predicted: List[float]
    n_transitions: int


class AtomicFoodMemoryLearner(CR.EpisodicValueLearner):
    """One episode, one mean loss, one backward call, one clip, one optimizer step.

    Subclasses the registered learner rather than editing it, so the historical
    per-transition path stays available byte-for-byte for artifact reproducibility, and the
    optimizer, learning rate, weight decay, clipping norm, ``gamma``, ``R_FOOD`` and Monte
    Carlo targets are literally inherited rather than restated.
    """

    granularity: str = GRANULARITY_PER_EPISODE

    def __init__(self, value, *, lr: float = cfg.VALUE_LEARNING_RATE,
                 memory: Optional[OneSlotFoodMemory] = None):
        super().__init__(value, lr=lr)
        self.memory = memory if memory is not None else OneSlotFoodMemory()
        self.n_memory_replays = 0
        self.n_memory_writes = 0

    # -- the update -------------------------------------------------------

    def _episode_loss(self, beliefs: Sequence[torch.Tensor], hungers: Sequence[float],
                      targets: Sequence[float]) -> _EpisodeLoss:
        """The mean value loss over one complete trajectory, in one forward call.

        ``0.5 * mean((V - G)^2)`` is exactly the mean of the registered per-transition
        ``0.5 * (V_t - G_t)^2``; only the number of optimizer steps taken over it changed.
        """
        belief_batch = torch.cat(list(beliefs), dim=0)
        hunger_batch = torch.tensor([float(h) for h in hungers], dtype=torch.float32)
        target_batch = torch.tensor([float(g) for g in targets], dtype=torch.float32)
        predicted = self.value(belief_batch, hunger_batch).reshape(-1)
        if not torch.isfinite(predicted).all():
            raise CR.CreditError("non-finite value estimate during the episode update")
        loss = 0.5 * (predicted - target_batch).pow(2).mean()
        return _EpisodeLoss(loss=loss,
                            predicted=[float(v) for v in predicted.detach().tolist()],
                            n_transitions=len(targets))

    def learn_from_episode(self, transitions: Sequence[CR.LivedTransition], *, fed: bool,
                           outcome: str, natural: bool = True,
                           phase: Optional[str] = None,
                           episode_index: Optional[int] = None) -> CR.BackwardPass:
        """One atomic episode-level update, balanced against the food memory when one exists.

        ``FED``                       one mean loss over this bout; then remember it.
        ``STARVED``, memory empty     one mean loss over this bout.
        ``STARVED``, memory occupied  ``0.5 * mean(current) + 0.5 * mean(remembered)``.

        The stored episode is replayed at most once, and equal weighting means a
        4-transition feeding is not outvoted by a 192-transition starvation.
        """
        CR.assert_payload_clean(list(transitions))
        total = len(transitions)
        targets = CR.monte_carlo_returns(total, fed=fed)
        before = CR._state_signature(self.value)        # noqa: SLF001 - the same helper
        observer = self.observer
        if observer is not None:
            observer.before_sweep(self, list(transitions), list(targets),
                                  fed=fed, outcome=outcome)

        beliefs = [tr.belief.detach() for tr in transitions]
        hungers = [float(tr.hunger_t) for tr in transitions]
        current = self._episode_loss(beliefs, hungers, targets)

        replayed = False
        remembered = self.memory.peek()
        if (not fed) and remembered is not None:
            stored = self._episode_loss(remembered.beliefs, remembered.hungers,
                                        remembered.targets)
            loss = (CURRENT_EPISODE_WEIGHT * current.loss
                    + MEMORY_EPISODE_WEIGHT * stored.loss)
            replayed = True
        else:
            loss = current.loss

        # Exactly one backward call, one clip through the existing path, one step.
        self.optimizer.zero_grad(set_to_none=True)
        loss.backward()
        grad_norm = torch.nn.utils.clip_grad_norm_(self.value.parameters(),
                                                   cfg.GRAD_CLIP_NORM)
        self.optimizer.step()
        self.n_updates += OPTIMIZER_STEPS_PER_EPISODE
        if replayed:
            self.memory.note_replay()
            self.n_memory_replays += 1

        if observer is not None:
            observer.note_step(EPISODE_LEVEL_STEP_INDEX, float(loss.detach().item()),
                               float(grad_norm))

        if fed:
            self.n_memory_writes += int(self.memory.write(
                beliefs, hungers, targets, fed=True, natural=bool(natural),
                outcome=str(outcome), phase=phase, episode_index=episode_index,
                written_at_updates=int(self.n_updates)))

        self.n_passes += 1
        errors = [abs(float(g) - float(v)) for g, v in zip(targets, current.predicted)]
        record = CR.BackwardPass(
            outcome=outcome, n_transitions=total, n_updates=OPTIMIZER_STEPS_PER_EPISODE,
            terminal_target=(float(targets[-1]) if targets else 0.0),
            first_target=(float(targets[0]) if targets else 0.0),
            last_target=(float(targets[-1]) if targets else 0.0),
            mean_abs_error=(float(np.mean(errors)) if errors else 0.0),
            mean_value_before=(float(np.mean(current.predicted))
                               if current.predicted else 0.0),
            value_state_changed=(total > 0 and CR._state_signature(  # noqa: SLF001
                self.value) != before))
        self.passes.append(record)
        if observer is not None:
            observer.after_sweep(self, fed=fed, outcome=outcome)
        return record

    # -- reporting --------------------------------------------------------

    def summary(self) -> Dict[str, Any]:
        out = super().summary()
        out.update({
            "update_granularity": self.granularity,
            "optimizer_steps_per_episode": OPTIMIZER_STEPS_PER_EPISODE,
            "food_memory": self.memory.as_record(),
            "n_memory_replays": int(self.n_memory_replays),
            "n_memory_writes": int(self.n_memory_writes),
            "starved_with_memory_loss": (
                f"{CURRENT_EPISODE_WEIGHT} * mean(current STARVED loss) + "
                f"{MEMORY_EPISODE_WEIGHT} * mean(stored FED memory loss)"),
            "weighting_is_length_independent": True,
            "optimizer_lineage_unchanged": True,
        })
        return out


def build_food_memory_manifest() -> Dict[str, Any]:
    """The hashed declaration of the one-slot food memory and the atomic update."""
    content = {
        "schema": "phase3f_energy_food_memory_manifest",
        "schema_version": "phase3f-energy-food-memory-1.0",
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "identity": FOOD_MEMORY_IDENTITY,
        "derived_from": "swm-p3f-0.3-energy-foraging-retention-probe-v1",
        "marker": cfg.DIAGNOSTIC_MARKER,
        "scientific": False,
        "verdict": None,
        "memory": {
            "capacity_episodes": MEMORY_CAPACITY_EPISODES,
            "starts_empty": True,
            "written_by": "a natural FED episode only",
            "replacement_rule": "a natural FED episode replaces the previous FED memory",
            "starved_may_write": False,
            "starved_may_clear": False,
            "forced_or_synthetic_may_enter": False,
            "persists_across_bootstrap_and_learned_training": True,
            "persists_across_checkpoint_reload": True,
            "cleared_by": "resetting or creating a new agent",
            "frozen_evaluation_may_modify": False,
            "stores": ["detached beliefs", "lived hunger values",
                       "Monte Carlo food targets", "episode identity",
                       "trajectory length"],
            "does_not_store": ["images", "encoder outputs", "gradients",
                               "optimizer states", "checkpoints"],
            "bounded": assert_bounded(),
        },
        "update": {
            "rule": "one episode, one mean loss, one backward call, one clip, one step",
            "optimizer_steps_per_episode": OPTIMIZER_STEPS_PER_EPISODE,
            "fed": "mean value loss over the complete current FED trajectory; then store it",
            "starved_without_memory": "mean value loss over the current STARVED trajectory",
            "starved_with_memory": (
                f"{CURRENT_EPISODE_WEIGHT} * mean(current STARVED loss) + "
                f"{MEMORY_EPISODE_WEIGHT} * mean(stored FED memory loss)"),
            "weighting_is_length_independent": True,
            "memory_replays_per_current_episode": MEMORY_REPLAYS_PER_EPISODE,
            "replay_buffer": False, "sampling_strategy": None, "priority_system": None,
            "consolidation_phase": None,
            "supersedes": "one optimizer step per transition, swept in reverse",
            "superseded_path_still_available": True,
        },
        "unchanged": {
            "value_architecture": True, "optimizer": cfg.OPTIMIZER,
            "learning_rate": cfg.VALUE_LEARNING_RATE,
            "weight_decay": cfg.WEIGHT_DECAY, "grad_clip_norm": cfg.GRAD_CLIP_NORM,
            "gamma": cfg.GAMMA, "r_food": cfg.R_FOOD, "r_starved": cfg.R_STARVED,
            "monte_carlo_targets": cfg.CREDIT_TARGET_DEFINITION,
            "energy_and_hunger": True, "forward_model_learning": True,
            "integrator_learning": True, "action_candidates": True,
            "world_and_food_schedule": True, "perception_and_encoder_lineage": True,
        },
        "control_retention_artifacts": dict(CONTROL_RETENTION_ARTIFACTS),
        "world_free": assert_world_free(),
        "claim_boundary": CLAIM_BOUNDARY,
    }
    return {"content": content, "manifest_sha256": sha256_of(content)}


def _validate() -> None:
    """Assert the mechanism's shape at import, so a drift cannot load silently."""
    assert_world_free()
    assert_bounded()
    memory = OneSlotFoodMemory()
    assert memory.is_empty and len(memory) == 0
    assert memory.capacity == MEMORY_CAPACITY_EPISODES == 1
    # A STARVED write is refused and leaves the slot exactly as it was.
    assert memory.write([], [], [], fed=False, natural=True,
                        outcome=cfg.OUTCOME_STARVED) is False
    assert memory.is_empty


_validate()


__all__ = [
    "FOOD_MEMORY_IDENTITY", "MEMORY_CAPACITY_EPISODES", "CURRENT_EPISODE_WEIGHT",
    "MEMORY_EPISODE_WEIGHT", "MEMORY_REPLAYS_PER_EPISODE", "OPTIMIZER_STEPS_PER_EPISODE",
    "GRANULARITY_PER_EPISODE", "GRANULARITY_PER_TRANSITION", "EPISODE_LEVEL_STEP_INDEX",
    "CONTROL_RETENTION_ARTIFACTS", "CLAIM_BOUNDARY", "FORBIDDEN_MODULES",
    "FORBIDDEN_BUFFER_IDENTIFIERS", "FORBIDDEN_MEMORY_TYPES", "FoodMemoryError",
    "assert_world_free", "assert_bounded", "assert_memory_payload_clean",
    "RememberedEpisode", "OneSlotFoodMemory", "AtomicFoodMemoryLearner",
    "build_food_memory_manifest",
]
