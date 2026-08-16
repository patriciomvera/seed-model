"""The Phase 3-F episode: one body, one world, one source, one interoceptive state.

An episode is the experimental unit. It starts from a disc-valid pose drawn from the
``episode`` RNG domain, runs until the body touches the source or the horizon expires, and
produces two strictly separated streams:

``agent-facing``
    ordered eye distance vectors (later, latents), the agent's own action, its own hunger and
    its own prediction error. This is everything a learned module may ever consume.
``god's-eye sidecar``
    poses, collisions, the source's position and radius, the distance and bearing to it,
    contact, the outcome, steps-to-first-contact. None of it may reach a learned module, and
    :class:`AgentStep` structurally has nowhere to put it.

**This module imports no torch, no predictor, no value head and no policy learner.** It is
the shared substrate of the predictor-free exposure guard and of the learned agent, and the
guard's strongest guarantee comes from the fact that the thing it walks is the same thing the
learned agent walks — minus the learning.

The world the eyes see and the world the body collides with are deliberately different
objects (:func:`phase3f_food.perception_world` / :func:`phase3f_food.collision_world`). The
source occludes rays and does not obstruct motion, so the random-walk baseline moves through
exactly the geometry the online bridge and Phase 3-D measured.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

from seed_world import collision as C
from seed_world import phase3f_config as cfg
from seed_world import phase3f_food as FOOD
from seed_world import phase3f_hunger as HG
from seed_world import phase3f_seeds as S
from seed_world.binocular import sample_binocular
from seed_world.geometry import World
from seed_world.morphology import PRIMARY_MORPHOLOGY, MorphologyConfig
from seed_world.phase3d_resets import sample_reset_pose
from seed_world.policy import random_walk_action
from seed_world.pose import BodyPose
from seed_world.provenance import round_field

OUTCOME_RESOLVED: str = "resolved"
OUTCOME_TRUNCATED: str = "truncated_at_horizon"


class EpisodeError(RuntimeError):
    """An episode invariant broke. Always a defect, never a result."""


# ---------------------------------------------------------------------------
# The two streams.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class AgentStep:
    """Everything the agent may know about one transition, and nothing else.

    There is no field here for a distance, a bearing, a position, a layout id, a food label
    or a progress flag — not because a convention forbids filling them in, but because they do
    not exist. A learned module handed one of these cannot reach privileged state.
    """

    distances_left: np.ndarray
    distances_right: np.ndarray
    hunger_t: float
    action_prev: Tuple[float, float]
    prediction_error_prev: float
    action_t: Tuple[float, float]
    hunger_t1: float
    r_drive: float
    terminal: bool

    @staticmethod
    def fields() -> Tuple[str, ...]:
        return ("distances_left", "distances_right", "hunger_t", "action_prev",
                "prediction_error_prev", "action_t", "hunger_t1", "r_drive", "terminal")


@dataclass(frozen=True)
class SidecarStep:
    """One transition's god's-eye record. Never an agent input; evidence only."""

    role: str
    layout_id: str
    seed_index: int
    episode: int
    timestep: int
    pose_t: Tuple[float, float, float]
    pose_t1: Tuple[float, float, float]
    attempted_turn: float
    attempted_forward: float
    realized_translation: float
    collision: bool
    food_position: Tuple[float, float]
    food_radius: float
    agent_food_distance: float
    agent_food_bearing: float
    food_contact: bool

    def as_record(self) -> Dict[str, Any]:
        return {"role": self.role, "layout_id": self.layout_id,
                "seed_index": int(self.seed_index), "episode": int(self.episode),
                "timestep": int(self.timestep),
                "pose_t": [round_field(v) for v in self.pose_t],
                "pose_t1": [round_field(v) for v in self.pose_t1],
                "attempted_turn": round_field(self.attempted_turn),
                "attempted_forward": round_field(self.attempted_forward),
                "realized_translation": round_field(self.realized_translation),
                "collision": bool(self.collision),
                "food_position": [round_field(v) for v in self.food_position],
                "food_radius": round_field(self.food_radius),
                "agent_food_distance": round_field(self.agent_food_distance),
                "agent_food_bearing": round_field(self.agent_food_bearing),
                "food_contact": bool(self.food_contact)}


@dataclass
class EpisodeOutcome:
    """The summary of one episode. God's-eye; reported, never fed back."""

    role: str
    layout_id: str
    seed_index: int
    episode: int
    horizon: int
    n_transitions: int
    outcome: str
    resolved: bool
    steps_to_contact: Optional[int]
    n_collisions: int
    path_length: float
    start_distance_to_food: float
    final_hunger: float
    total_r_drive: float
    sidecar: List[SidecarStep] = field(default_factory=list)

    def as_record(self, *, with_sidecar: bool = False) -> Dict[str, Any]:
        out = {"role": self.role, "layout_id": self.layout_id,
               "seed_index": int(self.seed_index), "episode": int(self.episode),
               "horizon": int(self.horizon), "n_transitions": int(self.n_transitions),
               "outcome": self.outcome, "resolved": bool(self.resolved),
               "steps_to_contact": (None if self.steps_to_contact is None
                                    else int(self.steps_to_contact)),
               "n_collisions": int(self.n_collisions),
               "path_length": round_field(self.path_length),
               "start_distance_to_food": round_field(self.start_distance_to_food),
               "final_hunger": round_field(self.final_hunger),
               "total_r_drive": round_field(self.total_r_drive)}
        if with_sidecar:
            out["transitions"] = [s.as_record() for s in self.sidecar]
        return out


# ---------------------------------------------------------------------------
# The environment.
# ---------------------------------------------------------------------------

class EpisodeEnvironment:
    """One layout's world, its single source, and the physics of contact.

    The environment is the only object permitted to hold both the food and the body at once.
    That is world physics, and it is where true geometry has always legitimately entered
    (``INSTINCT.md``: the instinct decision and the world's enforcement stay separate).
    """

    def __init__(self, base_world: World, food: FOOD.FoodSource, *,
                 morphology: MorphologyConfig = PRIMARY_MORPHOLOGY):
        self.base_world = base_world
        self.food = food
        self.morphology = morphology
        self.collision_world = FOOD.collision_world(base_world)
        self.perception_world = FOOD.perception_world(base_world, food)
        FOOD.assert_food_absent_from_collision_world(base_world, food)

    # -- pose ---------------------------------------------------------------

    def start_pose(self, *, role: str, layout_id: str, seed_index: int,
                   episode: int) -> BodyPose:
        """A disc-valid start pose from the ``episode`` domain.

        The domain does not depend on the condition, so the random-walk baseline and every
        learned condition begin each episode from a bit-identical pose.
        """
        rng = S.rng(S.DOMAIN_EPISODE, role=role, layout_id=layout_id,
                    seed_index=seed_index, episode=episode)
        x, y, theta, _ = sample_reset_pose(self.collision_world, rng,
                                           radius=self.morphology.radius)
        return BodyPose(x=x, y=y, heading=theta)

    def step_body(self, pose: BodyPose, turn: float, forward: float) -> Tuple[BodyPose, bool]:
        """Apply one action through the unchanged swept-disc collision core."""
        turned = pose.turned(float(turn))
        moved = C.swept_forward(self.collision_world, turned, float(forward), self.morphology)
        intended = float(forward)
        realized = math.hypot(moved.x - turned.x, moved.y - turned.y)
        return moved, bool(realized < intended - 1.0e-9)

    # -- perception ---------------------------------------------------------

    def distances(self, pose: BodyPose) -> Tuple[np.ndarray, np.ndarray]:
        """The ordered ``(left, right)`` distance horizons — the agent-facing contract."""
        percept = sample_binocular(self.perception_world, pose, self.morphology)
        return percept.ordered_distances()

    # -- privileged bookkeeping (sidecar only) -------------------------------

    def is_contact(self, pose: BodyPose) -> bool:
        return self.food.is_contact(pose.x, pose.y, self.morphology)

    def food_distance(self, pose: BodyPose) -> float:
        fx, fy = self.food.center
        return float(math.hypot(pose.x - fx, pose.y - fy))

    def food_bearing(self, pose: BodyPose) -> float:
        fx, fy = self.food.center
        return float(math.atan2(fy - pose.y, fx - pose.x) - pose.heading)


def build_environment(world: World, layout_id: str, food_radius: float, *,
                      morphology: MorphologyConfig = PRIMARY_MORPHOLOGY
                      ) -> EpisodeEnvironment:
    """Place the layout's single source and build its environment."""
    food = FOOD.place_food(world, layout_id, food_radius, morphology=morphology)
    return EpisodeEnvironment(world, food, morphology=morphology)


# ---------------------------------------------------------------------------
# The unchanged random walk, walked as an episode.
# ---------------------------------------------------------------------------

def run_random_walk_episode(env: EpisodeEnvironment, *, role: str, layout_id: str,
                            seed_index: int, episode: int, horizon: int,
                            keep_sidecar: bool = False,
                            forced_resolution_step: Optional[int] = None) -> EpisodeOutcome:
    """One episode under ``policy.random_walk_action``, unchanged and unbiased.

    The policy consumes only its own RNG — no world, no percept, no pose, no hunger — exactly
    as it has since v0.1. Nothing in this function feeds it anything, and it has no parameter
    that could accept one.

    ``forced_resolution_step`` is an ENGINEERING FIXTURE for the smoke only: it forces a
    resolution at a chosen step so the learning path can be exercised deterministically
    without waiting on chance. It is refused by the guard and by every formal path.
    """
    rng = S.rng(S.DOMAIN_POLICY, role=role, layout_id=layout_id, seed_index=seed_index,
                episode=episode)
    pose = env.start_pose(role=role, layout_id=layout_id, seed_index=seed_index,
                          episode=episode)
    start_distance = env.food_distance(pose)

    hunger = HG.initial_hunger()
    steps_to_contact: Optional[int] = None
    n_collisions = 0
    path = 0.0
    total_r = 0.0
    sidecar: List[SidecarStep] = []
    t = 0
    for t in range(int(horizon)):
        turn, forward = random_walk_action(rng)
        pose_t = (pose.x, pose.y, pose.heading)
        nxt, collided = env.step_body(pose, turn, forward)
        realized = math.hypot(nxt.x - pose.x, nxt.y - pose.y)
        contact = env.is_contact(nxt)
        if forced_resolution_step is not None and t == int(forced_resolution_step):
            contact = True
        trans = HG.step(hunger, resolved=contact)
        if keep_sidecar:
            sidecar.append(SidecarStep(
                role=role, layout_id=layout_id, seed_index=seed_index, episode=episode,
                timestep=t, pose_t=pose_t, pose_t1=(nxt.x, nxt.y, nxt.heading),
                attempted_turn=turn, attempted_forward=forward,
                realized_translation=realized, collision=collided,
                food_position=env.food.center, food_radius=env.food.radius,
                agent_food_distance=env.food_distance(nxt),
                agent_food_bearing=env.food_bearing(nxt), food_contact=contact))
        path += realized
        n_collisions += int(collided)
        total_r += trans.r_drive
        hunger = trans.h_t1
        pose = nxt
        if contact:
            steps_to_contact = t
            break

    resolved = steps_to_contact is not None
    return EpisodeOutcome(
        role=role, layout_id=layout_id, seed_index=seed_index, episode=episode,
        horizon=int(horizon), n_transitions=(t + 1) if int(horizon) > 0 else 0,
        outcome=OUTCOME_RESOLVED if resolved else OUTCOME_TRUNCATED, resolved=resolved,
        steps_to_contact=steps_to_contact, n_collisions=n_collisions, path_length=path,
        start_distance_to_food=start_distance, final_hunger=hunger, total_r_drive=total_r,
        sidecar=sidecar)


def summarize(outcomes: Sequence[EpisodeOutcome]) -> Dict[str, Any]:
    """Unweighted per-episode aggregates. Episodes are the unit; transitions never are."""
    n = len(outcomes)
    if n == 0:
        return {"n_episodes": 0}
    resolved = [o for o in outcomes if o.resolved]
    steps = [o.steps_to_contact for o in resolved]
    return {
        "n_episodes": n,
        "n_resolved": len(resolved),
        "resolution_rate": round_field(len(resolved) / n),
        "median_steps_to_contact": (round_field(float(np.median(steps))) if steps else None),
        "mean_transitions": round_field(float(np.mean([o.n_transitions for o in outcomes]))),
        "mean_collisions": round_field(float(np.mean([o.n_collisions for o in outcomes]))),
        "collision_rate_per_transition": round_field(
            float(sum(o.n_collisions for o in outcomes))
            / max(1, sum(o.n_transitions for o in outcomes))),
        "mean_path_length": round_field(float(np.mean([o.path_length for o in outcomes]))),
        "mean_final_hunger": round_field(float(np.mean([o.final_hunger for o in outcomes]))),
        "mean_path_length_when_resolved": (
            round_field(float(np.mean([o.path_length for o in resolved]))) if resolved
            else None),
        "mean_transitions_when_resolved": (
            round_field(float(np.mean([o.n_transitions for o in resolved]))) if resolved
            else None),
    }


__all__ = [
    "OUTCOME_RESOLVED", "OUTCOME_TRUNCATED", "EpisodeError", "AgentStep", "SidecarStep",
    "EpisodeOutcome", "EpisodeEnvironment", "build_environment", "run_random_walk_episode",
    "summarize",
]
