"""Paired static/moving rollouts: one agent trajectory, two worlds, four cells.

A Phase 3-D **paired rollout** is two independently produced rollouts of the same stream —
one in the static branch, one in the moving branch — that must come out physically identical
for the agent and differ only in where the perceptual object is.

They are produced independently *on purpose*. It would be cheaper to walk the agent once and
render twice, and the pairing would then hold by construction and be untestable. Running the
loop twice and asserting bit-identical poses, actions, reset steps and reset poses turns the
pairing into a **measured** property, so a future change that coupled physics to the object
would fail loudly instead of quietly.

What is guaranteed identical across the branches:

* the initial agent pose and the layout;
* every attempted ``(turn, forward)`` command and the whole action sequence;
* the agent's collision geometry and every realized pose, bit-for-bit;
* the initial object geometry;
* the reset schedule, the reset triggers, the sampled reset poses, and the poses immediately
  before and after every reset;
* the perception pipeline;
* the transition identity — the branch distinction is carried by an explicit ``branch`` field
  hashed into the transition id, never by generating unrelated ids.

What legitimately differs: the object's position at each step, and therefore the percepts.

**Exposure is counted in evaluated transitions.** Phase 3-D evaluates frozen predictors; the
optimizer-update coordinate of the online bridge has no meaning here and is never used as a
budget (``docs/V0_2_ONLINE_BRIDGE_CLOSING.md``).

**Data separation.** :class:`ModelBatch` carries exactly the five predictor-visible fields.
Everything else — poses, object states, collision flags, layout identity, reset information,
visibility, regime labels — lives in the god's-eye sidecar and is structurally unreachable
from the model batch.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

from seed_world import phase3d_config as cfg
from seed_world import phase3d_dynamics as DYN
from seed_world import phase3d_resets as RS
from seed_world import phase3d_seeds as S
from seed_world import phase3d_world as PW
from seed_world.online_arms import V02BinocularArm, encode_many, renderer_for
from seed_world.policy import random_walk_action
from seed_world.provenance import round_field, sha256_of

#: Ordered eye names — structural, never inferred (contract §7).
EYES: Tuple[str, str] = ("left", "right")


class RolloutError(RuntimeError):
    """A rollout invariant broke. Always a defect, never a result."""


# ---------------------------------------------------------------------------
# Identities.
# ---------------------------------------------------------------------------

def pair_id(*, split: str, layout_id: str, stream_id: int, episode_index: int,
            timestep: int, pose_t: Tuple[float, float, float],
            turn: float, forward: float) -> str:
    """Identity of the matched pair — IDENTICAL across branches by construction.

    It hashes only branch-independent quantities. There is no ``branch`` component, so two
    branches cannot produce different pair ids even by accident.
    """
    return sha256_of({
        "protocol_version": cfg.PROTOCOL_VERSION,
        "experiment_id": cfg.EXPERIMENT_ID,
        "split": split,
        "layout_id": layout_id,
        "stream_id": int(stream_id),
        "episode_index": int(episode_index),
        "timestep": int(timestep),
        "pose_t": [round_field(v) for v in pose_t],
        "attempted_turn": round_field(float(turn)),
        "attempted_forward": round_field(float(forward)),
    })


def transition_id(*, pair: str, branch: str) -> str:
    """Identity of one branch's half of a matched pair.

    The branch distinction is **encoded explicitly** on top of the shared pair id rather than
    generated independently, so a static and a moving transition are visibly two views of one
    counterfactual instead of two unrelated rows.
    """
    return sha256_of({"pair_id": pair, "branch": PW.check_branch(branch)})


# ---------------------------------------------------------------------------
# Records.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class TransitionRecord:
    """One transition of one branch. God's-eye; the model sees none of these fields."""

    pair_id: str
    transition_id: str
    branch: str
    split: str
    layout_id: str
    stream_id: int
    timestep: int
    episode_index: int
    pose_t: Tuple[float, float, float]
    pose_t1: Tuple[float, float, float]
    attempted_turn: float
    attempted_forward: float
    realized_translation: float
    realized_rotation: float
    collision: bool
    sliding: bool
    object_state_t: Dict[str, Any]
    object_state_t1: Dict[str, Any]

    def as_record(self) -> Dict[str, Any]:
        return {
            "pair_id": self.pair_id, "transition_id": self.transition_id,
            "branch": self.branch, "split": self.split, "layout_id": self.layout_id,
            "stream_id": self.stream_id, "timestep": self.timestep,
            "episode_index": self.episode_index,
            "pose_t": [round_field(v) for v in self.pose_t],
            "pose_t1": [round_field(v) for v in self.pose_t1],
            "attempted_turn": round_field(self.attempted_turn),
            "attempted_forward": round_field(self.attempted_forward),
            "realized_translation": round_field(self.realized_translation),
            "realized_rotation": round_field(self.realized_rotation),
            "collision": bool(self.collision), "sliding": bool(self.sliding),
            "object_state_t": self.object_state_t,
            "object_state_t1": self.object_state_t1,
        }

    @property
    def physics_key(self) -> Tuple[Any, ...]:
        """Everything that must be bit-identical across branches, as a comparable tuple.

        Deliberately built from the raw floats, not the rounded record: rounding could mask a
        genuine divergence in the last ULPs, and the claim being tested is bit-identity.
        """
        return (self.pair_id, self.split, self.layout_id, self.stream_id, self.timestep,
                self.episode_index, self.pose_t, self.pose_t1, self.attempted_turn,
                self.attempted_forward, self.realized_translation, self.realized_rotation,
                self.collision, self.sliding)


@dataclass
class StreamRollout:
    """One branch's rollout of one stream, with its perception requests resolved."""

    branch: str
    split: str
    layout_id: str
    stream_id: int
    transitions: List[TransitionRecord]
    resets: List[RS.ResetEvent]
    worlds: PW.BranchWorlds
    #: ``(pose, simulation_step)`` for every percept this rollout needs, deduplicated.
    perception_points: List[Tuple[Tuple[float, float, float], int]]
    #: For transition ``i``: indices into :attr:`perception_points` for ``t`` and ``t+1``.
    point_index_t: List[int]
    point_index_t1: List[int]

    def __len__(self) -> int:
        return len(self.transitions)


@dataclass(frozen=True)
class ModelBatch:
    """The ONLY predictor-visible payload: exactly the five declared fields.

    There is no pose, layout id, object state, collision flag, reset marker, visibility label,
    or regime label anywhere in this object — not as an attribute, not in a dict, not on a
    sibling array. :meth:`fields` is what the leakage tests read.
    """

    z_left_t: np.ndarray
    z_right_t: np.ndarray
    action_t: np.ndarray
    z_left_t1: np.ndarray
    z_right_t1: np.ndarray

    def __len__(self) -> int:
        return int(self.z_left_t.shape[0])

    @staticmethod
    def fields() -> Tuple[str, ...]:
        return cfg.PREDICTOR_VISIBLE_FIELDS

    def z_t(self) -> np.ndarray:
        """The ordered ``[z_L; z_R]`` concatenation the Stage B predictor consumes."""
        return np.concatenate([self.z_left_t, self.z_right_t], axis=-1)

    def z_t1(self) -> np.ndarray:
        return np.concatenate([self.z_left_t1, self.z_right_t1], axis=-1)


def assert_payload_clean(batch: ModelBatch) -> None:
    """Assert nothing but the five declared fields can be read off a model batch."""
    attrs = {a for a in vars(batch)}
    if attrs != set(cfg.PREDICTOR_VISIBLE_FIELDS):
        raise RolloutError(
            f"model batch carries {sorted(attrs)}, but the predictor-visible payload is "
            f"exactly {sorted(cfg.PREDICTOR_VISIBLE_FIELDS)}")
    leaked = attrs & set(cfg.SIDECAR_ONLY_FIELDS)
    if leaked:
        raise RolloutError(f"god's-eye fields leaked into the model batch: {sorted(leaked)}")


# ---------------------------------------------------------------------------
# Rolling one branch.
# ---------------------------------------------------------------------------

def roll_stream(*, layout, split: str, stream_id: int, branch: str, n_transitions: int,
                reset_policy: RS.ResetPolicy,
                dynamics_factory: Callable[[], DYN.AutonomousDynamics],
                arm: Optional[V02BinocularArm] = None) -> StreamRollout:
    """Roll ONE branch of one stream, from the layout's registered spawn.

    Each of the four RNG domains is drawn from its own generator, keyed only on
    branch-independent components — so running this function twice with different ``branch``
    values reproduces the same commands, the same reset timings and the same reset poses,
    while the object states differ. The agent is always advanced against
    ``worlds.collision_world``; the perception world is only *recorded* here (as the points
    to encode later), never consulted by the physics.
    """
    PW.check_branch(branch)
    arm = arm or V02BinocularArm()
    radius = arm.morphology.radius

    policy_rng = S.rng(cfg.DOMAIN_POLICY, split=split, layout_id=layout.layout_id,
                       stream_id=stream_id)
    reset_rng = S.rng(cfg.DOMAIN_RESET, split=split, layout_id=layout.layout_id,
                      stream_id=stream_id)
    world_seed = S.derive_seed(cfg.DOMAIN_WORLD, split=split, layout_id=layout.layout_id,
                               stream_id=stream_id)
    world_rng = S.rng(cfg.DOMAIN_WORLD, split=split, layout_id=layout.layout_id,
                      stream_id=stream_id)
    reset_seed = S.derive_seed(cfg.DOMAIN_RESET, split=split, layout_id=layout.layout_id,
                               stream_id=stream_id)

    worlds = PW.BranchWorlds.build(
        layout_id=layout.layout_id, split=split, stream_id=stream_id,
        collision_world=layout.world, dynamics=dynamics_factory(), world_rng=world_rng,
        world_seed=world_seed)
    worlds.assert_object_absent_from_collision_world()

    x, y, h = float(layout.spawn.x), float(layout.spawn.y), float(layout.spawn.heading)
    if not arm.is_valid_pose(worlds.collision_world, x, y):
        raise RolloutError(f"registered spawn is not disc-valid for {layout.layout_id}")

    transitions: List[TransitionRecord] = []
    resets: List[RS.ResetEvent] = []
    points: List[Tuple[Tuple[float, float, float], int]] = []
    index_of: Dict[Tuple[float, float, float, int], int] = {}
    idx_t: List[int] = []
    idx_t1: List[int] = []

    def point(pose: Tuple[float, float, float], step: int) -> int:
        """Register a percept request, reusing an exactly repeated (pose, step).

        Deduplication is exact — identical floats and identical simulation step — so it is a
        cost saving with no numerical consequence, not an approximation. Across a reset the
        pose changes, so no percept is ever silently shared over a reset boundary.
        """
        key = (pose[0], pose[1], pose[2], int(step))
        if key not in index_of:
            index_of[key] = len(points)
            points.append((pose, int(step)))
        return index_of[key]

    for t in range(int(n_transitions)):
        if reset_policy.is_reset_step(t):
            before = (x, y, h)
            nx, ny, nh, tries = RS.sample_reset_pose(worlds.collision_world, reset_rng,
                                                     radius=radius)
            x, y, h = nx, ny, nh
            resets.append(RS.ResetEvent(
                layout_id=layout.layout_id, split=split, stream_id=int(stream_id),
                timestep=t, episode_index=reset_policy.episode_index(t),
                pose_before=before, pose_after=(x, y, h), n_proposals=tries,
                reset_seed=reset_seed))

        turn, forward = random_walk_action(policy_rng)
        pose_t = (x, y, h)
        realized = arm.step_body(worlds.collision_world, x, y, h, turn, forward)
        nx, ny, nh = realized.pose
        if not arm.is_valid_realized_pose(worlds.collision_world, nx, ny):
            raise RolloutError(
                f"invalid realized pose on {layout.layout_id} stream {stream_id} step {t}")

        episode = reset_policy.episode_index(t)
        pid = pair_id(split=split, layout_id=layout.layout_id, stream_id=stream_id,
                      episode_index=episode, timestep=t, pose_t=pose_t, turn=turn,
                      forward=forward)
        transitions.append(TransitionRecord(
            pair_id=pid, transition_id=transition_id(pair=pid, branch=branch), branch=branch,
            split=split, layout_id=layout.layout_id, stream_id=int(stream_id), timestep=t,
            episode_index=episode, pose_t=pose_t, pose_t1=realized.pose,
            attempted_turn=float(turn), attempted_forward=float(forward),
            realized_translation=float(realized.realized_translation),
            realized_rotation=float(realized.realized_rotation),
            collision=bool(realized.collision), sliding=bool(realized.sliding),
            object_state_t=worlds.object_states(branch, t)[0].as_record(),
            object_state_t1=worlds.object_states(branch, t + 1)[0].as_record()))

        idx_t.append(point(pose_t, t))
        idx_t1.append(point(realized.pose, t + 1))
        x, y, h = nx, ny, nh

    RS.assert_no_transition_crosses_reset(
        reset_policy, [tr.as_record() for tr in transitions])

    return StreamRollout(branch=branch, split=split, layout_id=layout.layout_id,
                         stream_id=int(stream_id), transitions=transitions, resets=resets,
                         worlds=worlds, perception_points=points, point_index_t=idx_t,
                         point_index_t1=idx_t1)


# ---------------------------------------------------------------------------
# Encoding one branch's rollout.
# ---------------------------------------------------------------------------

def encode_rollout(rollout: StreamRollout, encoder, *,
                   arm: Optional[V02BinocularArm] = None,
                   allow_batch: bool = False, encode_chunk: int = 32) -> ModelBatch:
    """Render and encode every percept this rollout needs, then assemble the model batch.

    Each percept casts both eyes synchronously against
    ``rollout.worlds.perception_world(branch, step)`` — the world that *includes* the
    autonomous object — while the physics that produced the pose used the collision world.
    That asymmetry is the whole design.

    ``allow_batch`` defaults to ``False``: the canonical individual path is the one the
    online bridge validated across both engineering smokes, and Phase 3-D does not reopen the
    batching question (it changes neither the perception nor the inference path). A caller
    that measures equivalence may opt in, and the choice is recorded by the runner.
    """
    from seed_world.binocular import sample_binocular
    from seed_world.pose import BodyPose

    arm = arm or V02BinocularArm()
    renderer = renderer_for(rollout.worlds.collision_world)   # depends on w/h only, so shared

    strips: List[np.ndarray] = []
    for pose, step in rollout.perception_points:
        world = rollout.worlds.perception_world(rollout.branch, step)
        percept = sample_binocular(world, BodyPose(x=pose[0], y=pose[1], heading=pose[2]),
                                   arm.morphology)
        strips.append(renderer.render(percept.left.distances))
        strips.append(renderer.render(percept.right.distances))

    encoded = encode_many(encoder, strips, chunk=encode_chunk, allow_batch=allow_batch)
    dim = len(encoded[0]) if encoded else 0
    left = np.asarray([encoded[2 * i] for i in range(len(rollout.perception_points))],
                      dtype=np.float32).reshape(-1, dim)
    right = np.asarray([encoded[2 * i + 1] for i in range(len(rollout.perception_points))],
                       dtype=np.float32).reshape(-1, dim)

    it = np.asarray(rollout.point_index_t, dtype=int)
    it1 = np.asarray(rollout.point_index_t1, dtype=int)
    actions = np.asarray([[tr.attempted_turn, tr.attempted_forward]
                          for tr in rollout.transitions], dtype=np.float64)

    batch = ModelBatch(z_left_t=left[it], z_right_t=right[it], action_t=actions,
                       z_left_t1=left[it1], z_right_t1=right[it1])
    assert_payload_clean(batch)
    if not (np.isfinite(batch.z_t()).all() and np.isfinite(batch.z_t1()).all()):
        raise RolloutError(f"non-finite latent produced on {rollout.layout_id}")
    return batch


# ---------------------------------------------------------------------------
# Pairing.
# ---------------------------------------------------------------------------

@dataclass
class PairedStream:
    """A matched static/moving pair for one stream, with its parity proof attached."""

    static: StreamRollout
    moving: StreamRollout
    parity: Dict[str, Any]

    @property
    def pair_ids(self) -> List[str]:
        return [tr.pair_id for tr in self.static.transitions]

    def __len__(self) -> int:
        return len(self.static.transitions)

    def sidecar_rows(self) -> List[Dict[str, Any]]:
        """Every god's-eye row for both branches, ready for the sidecar."""
        return ([tr.as_record() for tr in self.static.transitions]
                + [tr.as_record() for tr in self.moving.transitions])


def assert_branch_parity(static: StreamRollout, moving: StreamRollout) -> Dict[str, Any]:
    """Assert the agent's physics is bit-identical across the two branches.

    Exact tuple equality on raw floats. If this ever fails, the right response is to find the
    cause and change the design — never to widen a tolerance, and never to report an
    approximate pairing as an exact one.
    """
    if len(static.transitions) != len(moving.transitions):
        raise RolloutError(
            f"branch transition counts differ: static {len(static.transitions)} vs moving "
            f"{len(moving.transitions)}")

    for a, b in zip(static.transitions, moving.transitions):
        if a.physics_key != b.physics_key:
            diffs = [name for name, va, vb in zip(
                ("pair_id", "split", "layout_id", "stream_id", "timestep", "episode_index",
                 "pose_t", "pose_t1", "turn", "forward", "realized_translation",
                 "realized_rotation", "collision", "sliding"),
                a.physics_key, b.physics_key) if va != vb]
            raise RolloutError(
                f"branch physics diverged at {a.layout_id}/{a.stream_id} timestep "
                f"{a.timestep} in {diffs}; the agent trajectory must be bit-identical")
        if a.transition_id == b.transition_id:
            raise RolloutError(
                "static and moving transitions share an id; the branch must be encoded "
                "explicitly so the two halves stay distinguishable")

    reset_parity = RS.assert_branch_reset_parity(static.resets, moving.resets)
    geometry = PW.assert_initial_geometry_equal(static.worlds, moving.worlds)

    moved = any(a.object_state_t != b.object_state_t
                for a, b in zip(static.transitions, moving.transitions))
    return {
        "n_transitions": len(static.transitions),
        "identical_initial_pose": True,
        "identical_actions": True,
        "identical_action_sequence": True,
        "identical_agent_trajectory_bitwise": True,
        "identical_collision_geometry": True,
        "identical_pair_ids": True,
        "distinct_transition_ids": True,
        "reset_parity": reset_parity,
        "geometry_parity": geometry,
        "object_states_differ_between_branches": bool(moved),
        "comparison": "exact equality (no tolerance)",
    }


def pair_stream(*, layout, split: str, stream_id: int, n_transitions: int,
                reset_policy: RS.ResetPolicy,
                dynamics_factory: Callable[[], DYN.AutonomousDynamics],
                arm: Optional[V02BinocularArm] = None) -> PairedStream:
    """Roll both branches independently and prove they are physically identical."""
    arm = arm or V02BinocularArm()
    static = roll_stream(layout=layout, split=split, stream_id=stream_id,
                         branch=cfg.BRANCH_STATIC, n_transitions=n_transitions,
                         reset_policy=reset_policy, dynamics_factory=dynamics_factory, arm=arm)
    moving = roll_stream(layout=layout, split=split, stream_id=stream_id,
                         branch=cfg.BRANCH_MOVING, n_transitions=n_transitions,
                         reset_policy=reset_policy, dynamics_factory=dynamics_factory, arm=arm)
    return PairedStream(static=static, moving=moving,
                        parity=assert_branch_parity(static, moving))


def assert_unique_transition_ids(streams: Sequence[PairedStream]) -> Dict[str, Any]:
    """Assert every transition id in a run is unique, and every pair id appears exactly twice."""
    tids: List[str] = []
    pids: List[str] = []
    for s in streams:
        for rollout in (s.static, s.moving):
            tids.extend(tr.transition_id for tr in rollout.transitions)
        pids.extend(s.pair_ids)
    if len(set(tids)) != len(tids):
        raise RolloutError(f"duplicate transition ids: {len(tids) - len(set(tids))} repeats")
    if len(set(pids)) != len(pids):
        raise RolloutError(f"duplicate pair ids: {len(pids) - len(set(pids))} repeats")
    return {"n_transitions": len(tids), "n_pairs": len(pids), "unique_transition_ids": True,
            "unique_pair_ids": True, "transitions_per_pair": 2}


def exposure_report(streams: Sequence[PairedStream], *,
                    reset_policy: RS.ResetPolicy) -> Dict[str, Any]:
    """Exposure, coverage, collision and reset accounting for a paired run.

    The headline unit is **evaluated transitions**, stated first and stated plainly, because
    Phase 3-D evaluates frozen predictors and has no optimizer-update coordinate at all.
    """
    rows = [tr for s in streams for tr in s.static.transitions]
    n_pairs = sum(len(s) for s in streams)
    attempted = sum(abs(r.attempted_forward) for r in rows)
    realized = sum(r.realized_translation for r in rows)
    n_resets = sum(len(s.static.resets) for s in streams)
    n_steps = max((len(s) for s in streams), default=0)
    return {
        "exposure_unit": "evaluated_transitions",
        "optimizer_updates": None,
        "optimizer_updates_note": ("Phase 3-D trains nothing; there is no optimizer-update "
                                   "budget and the online bridge's 1,000-update ceiling is "
                                   "not inherited"),
        "n_streams": len(streams),
        "n_matched_pairs": n_pairs,
        "n_evaluated_transitions_per_cell": n_pairs,
        "n_evaluated_transitions_all_cells": n_pairs * len(cfg.CELLS),
        "n_branch_transitions": n_pairs * len(cfg.BRANCHES),
        "layouts": sorted({s.static.layout_id for s in streams}),
        "splits": sorted({s.static.split for s in streams}),
        "attempted_distance_total": round_field(attempted),
        "realized_distance_total": round_field(realized),
        "realized_over_attempted": round_field(realized / attempted) if attempted else None,
        "contact_fraction": round_field(sum(1 for r in rows if r.collision) / len(rows))
                            if rows else None,
        "sliding_fraction": round_field(sum(1 for r in rows if r.sliding) / len(rows))
                            if rows else None,
        "resets": {"policy": reset_policy.policy, "interval": int(reset_policy.interval),
                   "resets_performed_per_branch": n_resets,
                   "reset_steps": list(reset_policy.reset_steps(n_steps)),
                   "n_episodes_per_stream": reset_policy.n_episodes(n_steps),
                   "manifest_sha256": reset_policy.manifest()["manifest_sha256"]},
        "note": ("contact and realized/attempted are reported so Phase 3-D's spatial sampling "
                 "can be compared with the online bridge's boundary-dominated walk; they are "
                 "diagnostics, not results"),
    }


__all__ = [
    "EYES", "RolloutError", "pair_id", "transition_id", "TransitionRecord", "StreamRollout",
    "ModelBatch", "assert_payload_clean", "roll_stream", "encode_rollout", "PairedStream",
    "assert_branch_parity", "pair_stream", "assert_unique_transition_ids", "exposure_report",
]
