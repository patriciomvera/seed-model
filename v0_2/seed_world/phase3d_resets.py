"""The Phase 3-D periodic reset policy — a preregistered sampling intervention.

**What this is.** The online bridge ran a bounded random walk with **no resets**, and the
walk became dominated by the boundary: roughly 81-83% of transitions carried contact and
realized distance was about 48% of intended distance (see
``docs/V0_2_ONLINE_BRIDGE_CLOSING.md``). Interior sampling was therefore thin. Phase 3-D
re-places the agent periodically so that the transitions the frozen ``f_self`` is evaluated
on are not overwhelmingly wall-sliding transitions.

**What this is not.** A reset is not curiosity, not planning, not wall avoidance, and not a
motivated agent policy. The agent has no interior motivation in v0.2 (``V0_2_SCOPE.md``,
2026-07-20 scope cut) and nothing here gives it one. A reset is an experimenter's sampling
decision, applied on a fixed schedule that no percept, residual, latent, or model output can
influence.

Five properties make it safe, and each is enforced here and tested:

1. **Manifest-driven.** The policy comes from a hashed manifest, never from a CLI default.
2. **Outcome-independent timing.** ``is_reset_step`` reads the timestep and the interval and
   nothing else — not the branch, not the checkpoint block, not any error.
3. **Its own randomness.** Reset poses are drawn from the ``reset`` domain
   (:mod:`seed_world.phase3d_seeds`), disjoint from ``policy``, ``world`` and ``shuffle``.
4. **No transition crosses a reset.** The reset is applied *before* the transition at a reset
   step, so the transition that would have straddled the boundary is never emitted. Every
   emitted transition lies wholly inside one episode.
5. **Jointly valid poses.** Validity is evaluated against the **collision world**, which
   excludes the non-collidable perceptual object. Because that world is identical in the
   static and the moving branch, a pose valid in one is valid in the other *by construction*
   — which is exactly why the branches can share a reset pose bit-for-bit.

The consequence of (5) worth stating plainly: since the perceptual object is excluded from
the validity test, a reset can place the agent where the object happens to be. That is a
recorded limitation of the candidate design, not a hidden approximation — it is listed as an
open decision for human review rather than patched with a branch-dependent rejection rule,
because a branch-dependent rule would destroy the bit-identical pairing that ``Delta_world``
depends on.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Sequence, Tuple

import numpy as np

from seed_world import phase3d_config as cfg
from seed_world.geometry import World
from seed_world.provenance import round_field, sha256_of

#: Policy identifiers. ``none`` reproduces the online bridge's no-reset regime and exists so
#: the coverage audit can measure the baseline it is trying to improve on.
POLICY_PERIODIC: str = "periodic"
POLICY_NONE: str = "none"
POLICIES: Tuple[str, str] = (POLICY_PERIODIC, POLICY_NONE)

_POSE_MAX_TRIES: int = 5000


class ResetPolicyError(ValueError):
    """The reset policy is malformed or was asked for something it does not define."""


@dataclass(frozen=True)
class ResetPolicy:
    """The periodic reset policy for one run.

    ``interval`` is measured in **transitions per stream between resets**. It is a candidate
    decision (:data:`phase3d_config.DECISION_RESET_INTERVAL`) awaiting Pato's approval; the
    value carried here is whatever the manifest says, and the code never invents one.
    """

    policy: str = POLICY_PERIODIC
    interval: int = cfg.CANDIDATE_RESET_INTERVAL
    approved: bool = False

    def __post_init__(self) -> None:
        if self.policy not in POLICIES:
            raise ResetPolicyError(f"unknown reset policy {self.policy!r}; expected {POLICIES}")
        if self.policy == POLICY_PERIODIC and int(self.interval) < 1:
            raise ResetPolicyError("a periodic reset interval must be at least 1 transition")

    # -- timing (reads the timestep and nothing else) -----------------------------

    def is_reset_step(self, timestep: int) -> bool:
        """True if a reset is applied **before** the transition at ``timestep``.

        Depends on the timestep and the interval only. It cannot see the branch, the
        checkpoint block, a residual, a percept, or a latent — which is what makes the two
        branches share a reset schedule bit-for-bit.
        """
        if self.policy != POLICY_PERIODIC:
            return False
        t = int(timestep)
        return t > 0 and t % int(self.interval) == 0

    def reset_steps(self, n_transitions: int) -> Tuple[int, ...]:
        """Every timestep in ``range(n_transitions)`` at which a reset is applied."""
        return tuple(t for t in range(int(n_transitions)) if self.is_reset_step(t))

    def episode_index(self, timestep: int) -> int:
        """Which episode (reset segment) ``timestep`` belongs to; 0 before the first reset."""
        if self.policy != POLICY_PERIODIC:
            return 0
        return int(timestep) // int(self.interval)

    def n_episodes(self, n_transitions: int) -> int:
        return len(self.reset_steps(n_transitions)) + 1

    # -- the hashed manifest -------------------------------------------------------

    def manifest(self) -> Dict[str, Any]:
        content = {
            "schema": "phase3d_reset_policy_manifest",
            "schema_version": cfg.SCHEMA_RESET_POLICY,
            "experiment_id": cfg.EXPERIMENT_ID,
            "protocol_version": cfg.PROTOCOL_VERSION,
            "policy": self.policy,
            "interval_transitions_per_stream": int(self.interval),
            "trigger_rule": "timestep > 0 and timestep % interval == 0, applied BEFORE the "
                            "transition at that timestep",
            "transition_crosses_reset": False,
            "rng_domain": cfg.DOMAIN_RESET,
            "rng_domains_not_consumed": [cfg.DOMAIN_POLICY, cfg.DOMAIN_WORLD,
                                         cfg.DOMAIN_SHUFFLE],
            "depends_on_branch": False,
            "depends_on_checkpoint_block": False,
            "depends_on_scientific_residuals": False,
            "pose_validity_world": ("collision world only — the non-collidable perceptual "
                                    "object is excluded, which is what makes a sampled reset "
                                    "pose jointly valid for the static and moving branches"),
            "is_a_sampling_intervention": True,
            "is_not": ["curiosity", "planning", "wall avoidance", "a motivated agent policy"],
            "approval": {
                "decision_key": cfg.DECISION_RESET_INTERVAL,
                "status": cfg.APPROVAL_APPROVED if self.approved else cfg.APPROVAL_PENDING,
                "candidate_interval": cfg.CANDIDATE_RESET_INTERVAL,
                "note": ("the exact interval remains subject to Pato's approval and may never "
                         "be chosen by examining Phase 3-D residual outcomes"),
            },
        }
        return {"content": content, "manifest_sha256": sha256_of(content)}

    @classmethod
    def from_manifest(cls, manifest: Dict[str, Any]) -> "ResetPolicy":
        """Rebuild a policy from its hashed manifest, verifying the hash first."""
        content = manifest["content"]
        if sha256_of(content) != manifest["manifest_sha256"]:
            raise ResetPolicyError("reset policy manifest hash mismatch; the manifest changed")
        return cls(policy=content["policy"],
                   interval=int(content["interval_transitions_per_stream"]),
                   approved=content["approval"]["status"] == cfg.APPROVAL_APPROVED)


# ---------------------------------------------------------------------------
# Reset pose sampling (collision world only — see the module docstring).
# ---------------------------------------------------------------------------

def sample_reset_pose(collision_world: World, rng: np.random.Generator, *, radius: float
                      ) -> Tuple[float, float, float, int]:
    """Draw a pose whose FULL disc body is valid in ``collision_world``.

    ``collision_world`` must be the world *without* the autonomous perceptual object.
    Passing a perception world here would make the draw depend on the object's position and
    would immediately break branch pairing, so the caller's choice of world is the whole
    correctness argument; :func:`assert_branch_reset_parity` re-checks the outcome.

    Returns ``(x, y, heading, n_proposals)``.
    """
    from seed_world import collision as C

    lo_x, hi_x = radius, collision_world.width - radius
    lo_y, hi_y = radius, collision_world.height - radius
    for attempt in range(1, _POSE_MAX_TRIES + 1):
        x = float(rng.uniform(lo_x, hi_x))
        y = float(rng.uniform(lo_y, hi_y))
        if C.is_valid_center(collision_world, x, y, radius):
            h = float(rng.uniform(0.0, 2.0 * math.pi))
            return (x, y, h, attempt)
    raise RuntimeError("no valid reset pose found; layout generation conflict")


# ---------------------------------------------------------------------------
# Accounting.
# ---------------------------------------------------------------------------

@dataclass
class ResetEvent:
    """One recorded reset. Every reset is recorded; none is inferred later."""

    layout_id: str
    split: str
    stream_id: int
    timestep: int
    episode_index: int
    pose_before: Tuple[float, float, float]
    pose_after: Tuple[float, float, float]
    n_proposals: int
    reset_seed: int

    def as_record(self) -> Dict[str, Any]:
        return {
            "layout_id": self.layout_id, "split": self.split, "stream_id": self.stream_id,
            "timestep": self.timestep, "episode_index": self.episode_index,
            "pose_before": [round_field(v) for v in self.pose_before],
            "pose_after": [round_field(v) for v in self.pose_after],
            "n_proposals": self.n_proposals, "reset_seed": self.reset_seed,
        }


@dataclass
class ResetAccountant:
    """Running reset record for one run. Accounts only; never changes a schedule."""

    policy: ResetPolicy
    events: List[ResetEvent] = field(default_factory=list)

    def record(self, event: ResetEvent) -> None:
        if not self.policy.is_reset_step(event.timestep):
            raise ResetPolicyError(
                f"a reset was recorded at timestep {event.timestep}, which the policy "
                f"({self.policy.policy}, interval {self.policy.interval}) does not schedule; "
                "reset timing may never be decided at a call site")
        self.events.append(event)

    def expected_count(self, *, n_streams: int, n_transitions: int) -> int:
        return int(n_streams) * len(self.policy.reset_steps(n_transitions))

    def assert_accounting(self, *, n_streams: int, n_transitions: int) -> None:
        expected = self.expected_count(n_streams=n_streams, n_transitions=n_transitions)
        if len(self.events) != expected:
            raise ResetPolicyError(
                f"reset accounting failed: recorded {len(self.events)} resets, the schedule "
                f"requires exactly {expected} ({n_streams} streams x "
                f"{len(self.policy.reset_steps(n_transitions))} reset steps)")

    def report(self, *, n_streams: int, n_transitions: int) -> Dict[str, Any]:
        steps = self.policy.reset_steps(n_transitions)
        return {
            "policy": self.policy.policy,
            "interval": int(self.policy.interval),
            "reset_steps": list(steps),
            "n_reset_steps_per_stream": len(steps),
            "n_streams": int(n_streams),
            "n_transitions_per_stream": int(n_transitions),
            "resets_performed": len(self.events),
            "resets_expected": self.expected_count(n_streams=n_streams,
                                                   n_transitions=n_transitions),
            "n_episodes_per_stream": self.policy.n_episodes(n_transitions),
            "manifest_sha256": self.policy.manifest()["manifest_sha256"],
            "events": [e.as_record() for e in self.events],
        }


# ---------------------------------------------------------------------------
# Invariants the paired design depends on.
# ---------------------------------------------------------------------------

def assert_no_transition_crosses_reset(policy: ResetPolicy,
                                       transitions: Sequence[Dict[str, Any]]) -> None:
    """Assert every emitted transition lies wholly inside one episode.

    ``transitions`` are per-stream records carrying ``timestep`` and ``episode_index``. A
    transition at a reset step is legal — the reset happened *before* it — but its episode
    index must already be the post-reset one, and consecutive transitions may only change
    episode at a scheduled reset step.
    """
    by_stream: Dict[Any, List[Dict[str, Any]]] = {}
    for t in transitions:
        by_stream.setdefault((t.get("layout_id"), t.get("stream_id")), []).append(t)

    for key, rows in by_stream.items():
        rows = sorted(rows, key=lambda r: int(r["timestep"]))
        for row in rows:
            want = policy.episode_index(int(row["timestep"]))
            if int(row["episode_index"]) != want:
                raise ResetPolicyError(
                    f"stream {key} timestep {row['timestep']} carries episode "
                    f"{row['episode_index']}, but the schedule places it in episode {want}; "
                    "a transition would straddle a reset boundary")
        for prev, nxt in zip(rows, rows[1:]):
            changed = int(prev["episode_index"]) != int(nxt["episode_index"])
            scheduled = policy.is_reset_step(int(nxt["timestep"]))
            if changed and not scheduled:
                raise ResetPolicyError(
                    f"stream {key}: episode changed at unscheduled timestep {nxt['timestep']}")
            if scheduled and not changed:
                raise ResetPolicyError(
                    f"stream {key}: scheduled reset at timestep {nxt['timestep']} did not "
                    "start a new episode")


def assert_branch_reset_parity(static_events: Sequence[ResetEvent],
                               moving_events: Sequence[ResetEvent]) -> Dict[str, Any]:
    """Assert the two branches reset at the same steps, to the same poses, from the same poses.

    Exact equality, not a tolerance: the reset RNG is branch-independent and the validity
    test uses the branch-independent collision world, so any difference is a defect rather
    than a rounding artifact.
    """
    if len(static_events) != len(moving_events):
        raise ResetPolicyError(
            f"branch reset counts differ: static {len(static_events)} vs moving "
            f"{len(moving_events)}")
    for a, b in zip(static_events, moving_events):
        if (a.layout_id, a.stream_id, a.timestep, a.episode_index) != \
                (b.layout_id, b.stream_id, b.timestep, b.episode_index):
            raise ResetPolicyError(f"branch reset schedules differ: {a} vs {b}")
        if a.pose_before != b.pose_before:
            raise ResetPolicyError(
                f"pre-reset poses differ at {a.layout_id}/{a.stream_id}@{a.timestep}: "
                f"{a.pose_before} vs {b.pose_before}")
        if a.pose_after != b.pose_after:
            raise ResetPolicyError(
                f"sampled reset poses differ at {a.layout_id}/{a.stream_id}@{a.timestep}: "
                f"{a.pose_after} vs {b.pose_after}")
        if a.reset_seed != b.reset_seed:
            raise ResetPolicyError("reset seeds differ across branches")
    return {"n_resets": len(static_events), "identical_steps": True,
            "identical_pre_reset_poses": True, "identical_sampled_poses": True,
            "comparison": "exact equality (no tolerance)"}


__all__ = [
    "POLICY_PERIODIC", "POLICY_NONE", "POLICIES", "ResetPolicyError", "ResetPolicy",
    "sample_reset_pose", "ResetEvent", "ResetAccountant",
    "assert_no_transition_crosses_reset", "assert_branch_reset_parity",
]
