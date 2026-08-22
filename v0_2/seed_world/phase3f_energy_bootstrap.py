"""Natural-exposure bootstrap: enough real feeding events, or an invalid job.

The interpretive principle this module exists to protect (amendment §9.1): **successful
learning cannot be interpreted if the learner never received enough naturally occurring
feeding events.** An agent that never ate has not failed to learn; it was never taught, and a
null result under insufficient exposure names the wrong broken link.

The controller is therefore a stopping rule with two registered numbers and no third option::

    stop when the 16th NATURAL FED event completes        -> READY
    stop at episode 128 without those 16 events           -> INVALID

``INVALID`` is not a result. It is a statement that this job never entered the regime the
experiment is about, and it is reported as such rather than folded into a success rate.

What the bootstrap may and may not do:

* it **may** learn from the perceptual trajectories it lives — the predictor and the value
  head both update, exactly as they will later;
* its **actions** may never depend on a learned food direction. Every bootstrap action comes
  from the registered non-directional patrol;
* it may **never** force a resolution, move the agent toward food, move food toward the
  agent, enlarge the source, or curate a placement;
* its physical action stream is paired across conditions sharing a world seed, so no arm gets
  an easier bootstrap.

None of the four numbers here — the minimum, the cap, the food radius, the placement law —
may be adjusted in response to a failing job. A job that reaches the cap is marked and left
marked.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from seed_world import phase3f_energy_config as cfg
from seed_world import phase3f_energy_episodes as EP
from seed_world.provenance import round_field

STATUS_READY: str = "READY"
STATUS_INVALID: str = "INVALID_INSUFFICIENT_NATURAL_EXPOSURE"
STATUS_RUNNING: str = "RUNNING"


class BootstrapError(RuntimeError):
    """A bootstrap invariant broke. Always a defect, never a result."""


@dataclass
class BootstrapResult:
    """What one job's natural-exposure phase produced."""

    status: str
    min_required: int
    hard_cap: int
    n_episodes: int
    n_fed: int
    n_starved: int
    stopped_because: str
    outcomes: List[EP.EpisodeOutcome] = field(default_factory=list)

    @property
    def ready(self) -> bool:
        return self.status == STATUS_READY

    @property
    def invalid(self) -> bool:
        return self.status == STATUS_INVALID

    def as_record(self) -> Dict[str, Any]:
        rec = {
            "status": self.status,
            "ready": self.ready,
            "invalid": self.invalid,
            "min_required_natural_fed": int(self.min_required),
            "hard_cap_episodes": int(self.hard_cap),
            "n_bootstrap_episodes": int(self.n_episodes),
            "n_natural_fed": int(self.n_fed),
            "n_starved": int(self.n_starved),
            "stopped_because": self.stopped_because,
            "policy": cfg.BOOTSTRAP_POLICY,
            "actions_depend_on_learned_food_direction": False,
            "forced_resolution_used": False,
            "consumes_learned_episodes": False,
            "threshold_lowered": False,
            "cap_raised": False,
            "summary": EP.summarize(self.outcomes),
        }
        if self.invalid:
            rec["interpretation"] = (
                "this job never entered the regime the experiment is about; it is INVALID "
                "for scientific interpretation and must not be reported as failed learning, "
                "and neither the minimum nor the cap may be adjusted in response to it")
        return rec


def run_bootstrap(*, episode_runner: Callable[[str, int], EP.EpisodeOutcome],
                  layout_ids: Sequence[str],
                  min_natural_fed: int = cfg.BOOTSTRAP_MIN_NATURAL_FED,
                  hard_cap: int = cfg.BOOTSTRAP_HARD_CAP_EPISODES,
                  progress: Optional[Callable[[str], None]] = None) -> BootstrapResult:
    """Run natural-exposure episodes until the minimum is met or the cap is reached.

    ``episode_runner(layout_id, episode)`` runs exactly one bootstrap bout and returns its
    outcome. Layouts are visited round-robin so exposure is spread across the training set
    rather than concentrated in whichever world happens to be easiest — a spreading rule, not
    a difficulty rule, and it consults no outcome.

    The counter advances only on a **natural** ``FED``. A forced outcome reaching this
    function is a defect and is refused, because a bootstrap that manufactured its own
    exposure would prove nothing about whether the world provides.
    """
    if int(min_natural_fed) <= 0:
        raise BootstrapError("the natural-exposure minimum must be positive")
    if int(hard_cap) <= int(min_natural_fed):
        raise BootstrapError("the hard cap must exceed the minimum it bounds")
    if not layout_ids:
        raise BootstrapError("no layouts to bootstrap on")

    outcomes: List[EP.EpisodeOutcome] = []
    n_fed = 0
    episode = 0
    while episode < int(hard_cap):
        layout_id = layout_ids[episode % len(layout_ids)]
        outcome = episode_runner(layout_id, episode)
        if outcome.forced is not None:
            raise BootstrapError(
                f"a forced {outcome.forced!r} outcome reached the natural-exposure "
                "bootstrap; forced fixtures exist only to exercise plumbing and may never "
                "manufacture the exposure the guard is meant to measure")
        outcomes.append(outcome)
        if outcome.fed:
            n_fed += 1
        episode += 1
        if progress and episode % 8 == 0:
            progress(f"[3f-energy] bootstrap {episode}/{hard_cap}: {n_fed} natural FED")
        if n_fed >= int(min_natural_fed):
            return BootstrapResult(
                status=STATUS_READY, min_required=int(min_natural_fed),
                hard_cap=int(hard_cap), n_episodes=episode, n_fed=n_fed,
                n_starved=sum(1 for o in outcomes if o.starved),
                stopped_because=f"the {min_natural_fed}th natural FED event completed",
                outcomes=outcomes)

    return BootstrapResult(
        status=STATUS_INVALID, min_required=int(min_natural_fed), hard_cap=int(hard_cap),
        n_episodes=episode, n_fed=n_fed,
        n_starved=sum(1 for o in outcomes if o.starved),
        stopped_because=(f"reached the hard cap of {hard_cap} episodes with only {n_fed} of "
                         f"{min_natural_fed} required natural FED events"),
        outcomes=outcomes)


def assert_paired_action_streams(a: Sequence[EP.EpisodeOutcome],
                                 b: Sequence[EP.EpisodeOutcome]) -> Dict[str, Any]:
    """Assert two conditions walked bit-identical physical bootstrap trajectories.

    Compares the recorded sidecar action streams, so the claim is about the physics the two
    bodies actually executed rather than about the seeds that were supposed to produce it.
    """
    if len(a) != len(b):
        raise BootstrapError(
            f"paired bootstraps ran {len(a)} and {len(b)} episodes; the physical exposure "
            "must be identical across conditions sharing a world seed")
    for i, (x, y) in enumerate(zip(a, b)):
        ka = [(s.nominal_turn, s.nominal_forward, s.effective_forward) for s in x.sidecar]
        kb = [(s.nominal_turn, s.nominal_forward, s.effective_forward) for s in y.sidecar]
        if ka != kb:
            raise BootstrapError(
                f"paired bootstrap episode {i} diverged in its action stream; one condition "
                "was handed a different physical exposure than the other")
        if (x.layout_id, x.episode, x.outcome) != (y.layout_id, y.episode, y.outcome):
            raise BootstrapError(f"paired bootstrap episode {i} diverged in its outcome")
    return {"n_episodes": len(a), "identical_action_streams": True,
            "identical_outcomes": True}


def build_bootstrap_manifest() -> Dict[str, Any]:
    """The hashed declaration of the natural-exposure rule."""
    from seed_world.provenance import sha256_of

    content = {
        "schema": "phase3f_energy_bootstrap_manifest",
        "schema_version": cfg.SCHEMA_SETTINGS,
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "min_natural_fed": cfg.BOOTSTRAP_MIN_NATURAL_FED,
        "hard_cap_episodes": cfg.BOOTSTRAP_HARD_CAP_EPISODES,
        "policy": cfg.BOOTSTRAP_POLICY,
        "learns_from_lived_trajectory": cfg.BOOTSTRAP_LEARNS_FROM_LIVED_TRAJECTORY,
        "actions_depend_on_learned_food_direction": False,
        "forced_resolution_permitted": False,
        "forced_outcomes_permitted_in": [cfg.SMOKE_RECORD_KIND, "test"],
        "layout_visiting_rule": "round-robin over the training layouts; consults no outcome",
        "paired_across_conditions": True,
        "consumes_learned_episodes": False,
        "on_cap_without_minimum": {
            "status": STATUS_INVALID,
            "meaning": "the job never entered the regime the experiment is about",
            "must_not_be_reported_as": "failed learning",
            "permitted_responses": ["report and stop"],
            "forbidden_responses": ["lower the minimum", "raise the cap",
                                    "enlarge the food source", "curate placements",
                                    "force a contact"],
        },
        "guard_note": ("the revised exposure guard must later verify this design under "
                       "episode-varying food placement; the historical measurement of "
                       "0.2393 was made under layout-invariant placement and a different "
                       "episode contract, and is not a property of this world"),
        "historical_bootstrap_for_contrast": {
            "episodes_per_cell": 8,
            "historical_contact_rate": 0.239257812,
            "expected_natural_contacts": round_field(8 * 0.239257812),
        },
    }
    return {"content": content, "manifest_sha256": sha256_of(content)}


__all__ = [
    "STATUS_READY", "STATUS_INVALID", "STATUS_RUNNING", "BootstrapError", "BootstrapResult",
    "run_bootstrap", "assert_paired_action_streams", "build_bootstrap_manifest",
]
