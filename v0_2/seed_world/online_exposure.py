"""Exposure accounting for the online random-walk bridge (protocol §8.6, §8.7).

This module only *accounts*. **It never terminates a run.** The frozen protocol (§8.1,
§10.3) allocates exactly 1,000 optimizer updates to every valid formal run: there is no
early stopping, no plateau rule, no success-based stopping, and nothing whose behaviour
could depend on the validation cadence.

Its real job is to make a silent replay path impossible. At optimizer step ``s`` of a
no-replay run, the registered invariants (§8.6) are

    examples_presented    == batch_size * s
    generated_transitions == batch_size * s
    distinct_transitions  == batch_size * s
    replay_ratio          == 0
    observed_reuse        == 0

and :meth:`ExposureAccountant.record_batch` asserts every one of them on every update. A
transition also has to *be* fresh: both its paired-command identity (shared across arms) and
its arm-specific realized identity (divergent across arms) must be new within the run, so
"fresh" cannot degrade into "recomputed".

Validation exposure is tracked separately and is excluded from every training total
(§10.1), because the validation bank is a frozen evaluation set that is reused unchanged at
every checkpoint and is not training experience.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Sequence, Set

from seed_world import online_config as cfg


class ExposureViolation(RuntimeError):
    """A registered exposure invariant failed — an implementation defect, not a result."""


@dataclass
class ExposureAccountant:
    """Running exposure record for one run of one arm."""

    batch_size: int = cfg.BATCH_SIZE
    n_streams: int = cfg.FORMAL_N_STREAMS
    total_steps: int = cfg.FORMAL_TOTAL_STEPS
    replay_buffer_size: Any = cfg.REPLAY_BUFFER_SIZE
    replay_sampling_policy: str = cfg.REPLAY_SAMPLING_POLICY
    reset_policy: str = cfg.RESET_POLICY

    optimizer_step: int = 0
    examples_presented: int = 0
    generated_transitions: int = 0
    attempted_distance: float = 0.0
    realized_distance: float = 0.0
    collisions: int = 0
    slides: int = 0

    _paired_ids: Set[str] = field(default_factory=set, repr=False)
    _realized_ids: Set[str] = field(default_factory=set, repr=False)
    _repeat_paired: int = 0
    _repeat_realized: int = 0

    # -- the one mutation ---------------------------------------------------------

    def record_batch(self, diagnostics: Sequence[Dict[str, Any]]) -> None:
        """Account for one optimizer update and assert every registered invariant."""
        n = len(diagnostics)
        if n != self.batch_size:
            raise ExposureViolation(
                f"batch of {n} transitions != registered batch size {self.batch_size}; "
                "the no-replay design requires exactly one fresh transition per stream")

        for d in diagnostics:
            pid, rid = d["paired_command_id"], d["realized_transition_id"]
            if pid in self._paired_ids:
                self._repeat_paired += 1
            if rid in self._realized_ids:
                self._repeat_realized += 1
            self._paired_ids.add(pid)
            self._realized_ids.add(rid)
            self.attempted_distance += float(d["attempted_translation"])
            self.realized_distance += float(d["realized_translation"])
            self.collisions += int(bool(d["collision"]))
            self.slides += int(bool(d["sliding"]))

        self.optimizer_step += 1
        self.examples_presented += n
        self.generated_transitions += n

        if self._repeat_paired:
            raise ExposureViolation(
                f"{self._repeat_paired} paired-command identity/identities repeated within "
                "the run; a transition is fresh only if its identity has not appeared before")
        if self._repeat_realized:
            raise ExposureViolation(
                f"{self._repeat_realized} realized transition identity/identities repeated "
                "within the run")
        self.assert_invariants()

    # -- invariants ---------------------------------------------------------------

    @property
    def distinct_transitions(self) -> int:
        return len(self._realized_ids)

    @property
    def distinct_paired_commands(self) -> int:
        return len(self._paired_ids)

    @property
    def replay_ratio(self) -> float:
        """Presentations beyond the first, per distinct transition. Zero by design."""
        d = self.distinct_transitions
        return 0.0 if d == 0 else (self.examples_presented - d) / d

    @property
    def observed_reuse(self) -> float:
        """Observed re-presentations of already-seen transitions. Zero by design."""
        return float(self.examples_presented - self.distinct_transitions)

    def expected_at(self, step: int) -> Dict[str, int]:
        e = cfg.exposure_at(step, self.batch_size)
        return {"examples_presented": e, "generated_transitions": e, "distinct_transitions": e}

    def assert_invariants(self) -> None:
        exp = self.expected_at(self.optimizer_step)
        got = {"examples_presented": self.examples_presented,
               "generated_transitions": self.generated_transitions,
               "distinct_transitions": self.distinct_transitions}
        if got != exp:
            raise ExposureViolation(
                f"exposure invariant failed at step {self.optimizer_step}: {got} != {exp}")
        if self.replay_ratio != 0.0:
            raise ExposureViolation(f"replay_ratio {self.replay_ratio} != 0")
        if self.observed_reuse != 0.0:
            raise ExposureViolation(f"observed_reuse {self.observed_reuse} != 0")
        if self.replay_buffer_size is not None or self.replay_sampling_policy != "none":
            raise ExposureViolation("a replay buffer is not authorized by this protocol")
        if self.reset_policy != "none":
            raise ExposureViolation("scheduled stream resets are not authorized")

    # -- reporting ----------------------------------------------------------------

    def snapshot(self) -> Dict[str, Any]:
        """The exposure coordinates at the current step, for a checkpoint record."""
        return {
            "optimizer_step": self.optimizer_step,
            "batch_size": self.batch_size,
            "examples_presented": self.examples_presented,
            "generated_transitions": self.generated_transitions,
            "distinct_transitions": self.distinct_transitions,
            "distinct_paired_commands": self.distinct_paired_commands,
            "replay_ratio": self.replay_ratio,
            "observed_reuse": self.observed_reuse,
            "expected_reuse": 0.0,
            "presentations_per_transition": 1,
        }

    def report(self, *, layouts: Dict[str, Any], seeds: Dict[str, Any],
               validation: Dict[str, Any], movement: Dict[str, Any],
               wall_clock_seconds: float) -> Dict[str, Any]:
        """The full mandatory exposure report for one run (protocol §8.7)."""
        return {
            **self.snapshot(),
            "n_active_streams": self.n_streams,
            "trajectory_length": self.optimizer_step,
            "reset_policy": self.reset_policy,
            "resets_performed": 0,
            "replay_buffer_size": self.replay_buffer_size,
            "replay_sampling_policy": self.replay_sampling_policy,
            "movement_generation_method": (
                "online random-walk trajectory generation; attempted commands drawn during "
                "trajectory production from a frozen exogenous policy (protocol §7)"),
            "attempted_distance_total": self.attempted_distance,
            "realized_distance_total": self.realized_distance,
            "collisions": self.collisions,
            "slides": self.slides,
            "layouts": layouts,
            "seeds": seeds,
            "validation": validation,
            "movement_summary": movement,
            "wall_clock_seconds": round(float(wall_clock_seconds), 3),
        }


def formal_arithmetic_table(batch_size: int = cfg.BATCH_SIZE,
                            steps: Sequence[int] = (1, cfg.FORMAL_TOTAL_STEPS)
                            ) -> List[Dict[str, int]]:
    """The registered exposure arithmetic at chosen steps — used by tests and the manifest."""
    return [{"optimizer_step": int(s), **{k: v for k, v in
                                          ExposureAccountant(batch_size=batch_size)
                                          .expected_at(int(s)).items()}}
            for s in steps]


__all__ = ["ExposureViolation", "ExposureAccountant", "formal_arithmetic_table"]
