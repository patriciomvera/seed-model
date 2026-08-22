"""The energy-bounded foraging bout: one body, one world, one moving source, two endings.

An episode starts from a disc-valid pose, runs until the body touches the source or its
energy is exhausted, and produces two strictly separated streams:

``agent-facing``
    ordered eye distance vectors (later, latents), the agent's own nominal and effective
    action, its own energy and hunger, and its own prediction error. This is everything a
    learned module may ever consume.
``god's-eye sidecar``
    poses, collisions, the source's position and radius, the distance and bearing to it,
    contact, the outcome, and the transition of first contact. None of it may reach a learned
    module, and :class:`AgentStep` structurally has nowhere to put it.

The frozen causal ordering of one transition (amendment §5.4), enforced here in exactly this
sequence::

    1. observe the current binocular state and the current energy
    2. select an action causally from currently available information
    3. compute the EFFECTIVE action from the current energy
    4. apply motion and collision mechanics
    5. render and encode the resulting observation
    6. test physical food contact
    7. if contact: FED, energy -> 1.0, one r_food pulse, terminate BEFORE depletion
    8. otherwise deplete by exactly 1/256 and recompute hunger as 1 - energy
    9. if energy reached zero: STARVED with terminal target 0.0; otherwise continue

Steps 3-9 are the whole difference from the historical loop, and each one is load-bearing.
There is no third outcome and no neutral timeout: an episode that reaches the horizon has
exhausted its energy, which is what ``STARVED`` means.

The world the eyes see and the world the body collides with are deliberately different
objects, so the source occludes rays without obstructing motion.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from seed_world import collision as C
from seed_world import phase3f_energy_body as BD
from seed_world import phase3f_energy_config as cfg
from seed_world import phase3f_energy_food as FOOD
from seed_world import phase3f_energy_seeds as S
from seed_world.binocular import sample_binocular
from seed_world.geometry import World
from seed_world.morphology import PRIMARY_MORPHOLOGY, MorphologyConfig
from seed_world.phase3d_resets import sample_reset_pose
from seed_world.policy import random_walk_action
from seed_world.pose import BodyPose
from seed_world.provenance import round_field


class EpisodeError(RuntimeError):
    """An episode invariant broke. Always a defect, never a result."""


class ForcedOutcomeError(RuntimeError):
    """A forced outcome fixture was used outside an engineering namespace."""


# ---------------------------------------------------------------------------
# The two streams.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class AgentStep:
    """Everything the agent may know about one transition, and nothing else.

    There is no field here for a distance, a bearing, a position, a layout id, a food label, a
    visibility flag or a progress hint — not because a convention forbids filling them in, but
    because they do not exist.
    """

    distances_left: np.ndarray
    distances_right: np.ndarray
    energy_t: float
    hunger_t: float
    action_prev: Tuple[float, float]
    prediction_error_prev: float
    nominal_action: Tuple[float, float]
    effective_action: Tuple[float, float]
    energy_t1: float
    hunger_t1: float
    r_food: float
    terminal: bool

    @staticmethod
    def fields() -> Tuple[str, ...]:
        return ("distances_left", "distances_right", "energy_t", "hunger_t", "action_prev",
                "prediction_error_prev", "nominal_action", "effective_action", "energy_t1",
                "hunger_t1", "r_food", "terminal")


@dataclass(frozen=True)
class SidecarStep:
    """One transition's god's-eye record. Never an agent input; evidence only."""

    role: str
    layout_id: str
    world_seed: int
    episode: int
    timestep: int
    pose_t: Tuple[float, float, float]
    pose_t1: Tuple[float, float, float]
    nominal_turn: float
    nominal_forward: float
    effective_turn: float
    effective_forward: float
    translation_scale: float
    realized_translation: float
    collision: bool
    energy_t: float
    energy_t1: float
    food_position: Tuple[float, float]
    food_radius: float
    agent_food_distance: float
    agent_food_bearing: float
    food_contact: bool

    def as_record(self) -> Dict[str, Any]:
        return {"role": self.role, "layout_id": self.layout_id,
                "world_seed": int(self.world_seed), "episode": int(self.episode),
                "timestep": int(self.timestep),
                "pose_t": [round_field(v) for v in self.pose_t],
                "pose_t1": [round_field(v) for v in self.pose_t1],
                "nominal_turn": round_field(self.nominal_turn),
                "nominal_forward": round_field(self.nominal_forward),
                "effective_turn": round_field(self.effective_turn),
                "effective_forward": round_field(self.effective_forward),
                "translation_scale": round_field(self.translation_scale),
                "realized_translation": round_field(self.realized_translation),
                "collision": bool(self.collision),
                "energy_t": round_field(self.energy_t),
                "energy_t1": round_field(self.energy_t1),
                "food_position": [round_field(v) for v in self.food_position],
                "food_radius": round_field(self.food_radius),
                "agent_food_distance": round_field(self.agent_food_distance),
                "agent_food_bearing": round_field(self.agent_food_bearing),
                "food_contact": bool(self.food_contact)}


@dataclass
class EpisodeOutcome:
    """The summary of one foraging bout. God's-eye; reported, never fed back."""

    role: str
    layout_id: str
    world_seed: int
    episode: int
    max_transitions: int
    n_transitions: int
    outcome: str
    fed: bool
    transition_of_contact: Optional[int]
    n_collisions: int
    n_zero_displacement: int
    path_length: float
    energy_at_contact: Optional[float]
    final_energy: float
    final_hunger: float
    hunger_auc: float
    start_distance_to_food: float
    n_fallback: int
    n_learned_selection: int
    n_epsilon_explore: int
    forced: Optional[str] = None
    sidecar: List[SidecarStep] = field(default_factory=list)

    @property
    def starved(self) -> bool:
        return self.outcome == cfg.OUTCOME_STARVED

    @property
    def capped_time_to_food(self) -> int:
        """Transitions to food, with a starved episode assigned the full horizon.

        Required alongside the uncapped figure because a policy that succeeds only when food
        happened to be close, and starves otherwise, lowers the uncapped mean while doing
        worse. Survivorship, measured rather than argued about.
        """
        if self.fed and self.transition_of_contact is not None:
            return int(self.transition_of_contact) + 1
        return int(self.max_transitions)

    @property
    def fallback_rate(self) -> Optional[float]:
        total = self.n_fallback + self.n_learned_selection + self.n_epsilon_explore
        return None if total == 0 else self.n_fallback / total

    def as_record(self, *, with_sidecar: bool = False) -> Dict[str, Any]:
        out = {
            "role": self.role, "layout_id": self.layout_id,
            "world_seed": int(self.world_seed), "episode": int(self.episode),
            "max_transitions": int(self.max_transitions),
            "n_transitions": int(self.n_transitions),
            "outcome": self.outcome, "fed": bool(self.fed), "starved": bool(self.starved),
            "transition_of_contact": (None if self.transition_of_contact is None
                                      else int(self.transition_of_contact)),
            "time_to_food": (None if not self.fed
                             else int(self.transition_of_contact) + 1),
            "capped_time_to_food": self.capped_time_to_food,
            "n_collisions": int(self.n_collisions),
            "collision_rate_per_transition": round_field(
                self.n_collisions / max(1, self.n_transitions)),
            "n_zero_displacement": int(self.n_zero_displacement),
            "path_length": round_field(self.path_length),
            "energy_at_contact": (None if self.energy_at_contact is None
                                  else round_field(self.energy_at_contact)),
            "final_energy": round_field(self.final_energy),
            "final_hunger": round_field(self.final_hunger),
            "hunger_auc": round_field(self.hunger_auc),
            "start_distance_to_food": round_field(self.start_distance_to_food),
            "action_source_counts": {"fallback_patrol": int(self.n_fallback),
                                     "learned_selection": int(self.n_learned_selection),
                                     "epsilon_explore": int(self.n_epsilon_explore)},
            "fallback_rate": (None if self.fallback_rate is None
                              else round_field(self.fallback_rate)),
        }
        if self.forced is not None:
            out["forced_outcome_fixture"] = {"marker": cfg.FORCED_OUTCOME_MARKER,
                                             "forced": self.forced,
                                             "non_scientific": True}
        if with_sidecar:
            out["transitions"] = [s.as_record() for s in self.sidecar]
        return out


# ---------------------------------------------------------------------------
# The environment.
# ---------------------------------------------------------------------------

class ForagingEnvironment:
    """One layout's world plus the physics of movement, contact and starvation.

    The environment is the only object permitted to hold both the food and the body at once.
    That is world physics, and it is where true geometry has always legitimately entered.

    The source is re-placed per episode from the deterministic schedule, so this object holds
    a layout and a placement *policy* rather than one fixed source.
    """

    def __init__(self, base_world: World, layout_id: str, *, world_seed: int,
                 radius: float = cfg.FOOD_RADIUS,
                 morphology: MorphologyConfig = PRIMARY_MORPHOLOGY):
        self.base_world = base_world
        self.layout_id = layout_id
        self.world_seed = int(world_seed)
        self.radius = float(radius)
        self.morphology = morphology
        self.collision_world = FOOD.collision_world(base_world)

    # -- pose ---------------------------------------------------------------

    def start_pose(self, *, role: str, episode: int) -> BodyPose:
        """A disc-valid start pose from the ``episode`` domain.

        The domain does not depend on the condition, so the random-walk baseline and every
        learned condition begin each episode from a bit-identical pose.
        """
        rng = S.rng(S.DOMAIN_EPISODE, role=role, world_seed=self.world_seed,
                    layout_id=self.layout_id, episode=int(episode))
        x, y, theta, _ = sample_reset_pose(self.collision_world, rng,
                                           radius=self.morphology.radius)
        return BodyPose(x=x, y=y, heading=theta)

    # -- the episode's source -----------------------------------------------

    def place(self, *, role: str, episode: int,
              start: Optional[BodyPose] = None) -> FOOD.ScheduledFood:
        """This episode's source, from the deterministic schedule."""
        pose = start if start is not None else self.start_pose(role=role, episode=episode)
        return FOOD.place_food(self.base_world, role=role, world_seed=self.world_seed,
                               layout_id=self.layout_id, episode=int(episode),
                               radius=self.radius, start_pose=(pose.x, pose.y),
                               morphology=self.morphology)

    def perception_world(self, food: FOOD.ScheduledFood) -> World:
        FOOD.assert_food_absent_from_collision_world(self.base_world, food)
        return FOOD.perception_world(self.base_world, food)

    # -- mechanics ----------------------------------------------------------

    def step_body(self, pose: BodyPose, turn: float,
                  forward: float) -> Tuple[BodyPose, bool, float]:
        """Apply one EFFECTIVE action through the unchanged swept-disc collision core.

        Returns the new pose, whether the body collided, and the realized translation. A
        collision may leave the realized translation at exactly zero — the transition still
        happened and still cost energy, which is the point.
        """
        turned = pose.turned(float(turn))
        moved = C.swept_forward(self.collision_world, turned, float(forward), self.morphology)
        realized = math.hypot(moved.x - turned.x, moved.y - turned.y)
        return moved, bool(realized < float(forward) - 1.0e-9), float(realized)

    def distances(self, world: World, pose: BodyPose) -> Tuple[np.ndarray, np.ndarray]:
        """The ordered ``(left, right)`` distance horizons — the agent-facing contract."""
        return sample_binocular(world, pose, self.morphology).ordered_distances()

    # -- privileged bookkeeping (sidecar only) -------------------------------

    def is_contact(self, food: FOOD.ScheduledFood, pose: BodyPose) -> bool:
        return food.is_contact(pose.x, pose.y, self.morphology)

    def food_distance(self, food: FOOD.ScheduledFood, pose: BodyPose) -> float:
        fx, fy = food.center
        return float(math.hypot(pose.x - fx, pose.y - fy))

    def food_bearing(self, food: FOOD.ScheduledFood, pose: BodyPose) -> float:
        fx, fy = food.center
        return float(math.atan2(fy - pose.y, fx - pose.x) - pose.heading)


def build_environment(world: World, layout_id: str, *, world_seed: int,
                      radius: float = cfg.FOOD_RADIUS,
                      morphology: MorphologyConfig = PRIMARY_MORPHOLOGY
                      ) -> ForagingEnvironment:
    return ForagingEnvironment(world, layout_id, world_seed=world_seed, radius=radius,
                               morphology=morphology)


# ---------------------------------------------------------------------------
# Forced outcome fixtures — engineering only.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ForcedOutcome:
    """A deterministic engineering fixture. Refused outside a smoke or test namespace.

    Two shapes, and neither fakes an outcome the physics would not produce:

    ``FED``      contact is asserted at ``at_transition``, so the real FED branch runs.
    ``STARVED``  contact is suppressed and ``start_energy`` is lowered, so the real
                 depletion branch runs to a real exhaustion — in a handful of transitions
                 instead of 192. The episode genuinely starves; it is only made to do so
                 sooner, which is what keeps the fixture a shortcut rather than a lie.
    """

    kind: str                      # cfg.OUTCOME_FED or cfg.OUTCOME_STARVED
    at_transition: Optional[int] = None
    start_energy: Optional[float] = None
    namespace: str = ""

    def check(self) -> "ForcedOutcome":
        if self.kind not in cfg.OUTCOMES:
            raise ForcedOutcomeError(f"unknown forced outcome {self.kind!r}")
        if self.namespace not in (cfg.SMOKE_RECORD_KIND, "test"):
            raise ForcedOutcomeError(
                f"a forced outcome fixture is permitted only in the {cfg.SMOKE_RECORD_KIND!r} "
                "and 'test' namespaces; it may never enter bootstrap, training, evaluation, "
                "an exposure guard or any scientific artifact")
        return self

    def as_record(self) -> Dict[str, Any]:
        return {"marker": cfg.FORCED_OUTCOME_MARKER, "kind": self.kind,
                "at_transition": self.at_transition, "start_energy": self.start_energy,
                "namespace": self.namespace, "non_scientific": True}


def resolve_start_energy(forced: Optional[ForcedOutcome]) -> float:
    """The energy a bout begins with: the registered ``E_0``, or a fixture's reduced value."""
    if forced is not None and forced.start_energy is not None:
        return BD.check(float(forced.start_energy))
    return BD.initial_energy()


def resolve_horizon(forced: Optional[ForcedOutcome] = None) -> int:
    """The bout's transition bound, DERIVED from the energy it starts with.

    Never configured beside the energy contract. Because the bound is exactly the number of
    transitions to exhaustion, an episode cannot run out of permitted transitions before it
    runs out of energy, and the two-outcome contract holds by construction at every run shape.
    """
    return BD.transitions_to_exhaustion(resolve_start_energy(forced))


def assert_forced_outcome_allowed(forced: Optional[ForcedOutcome],
                                  record_kind: str) -> None:
    """Refuse a forced fixture anywhere it could contaminate a scientific record."""
    if forced is None:
        return
    if record_kind not in (cfg.SMOKE_RECORD_KIND, "test"):
        raise ForcedOutcomeError(
            f"a forced outcome fixture reached a {record_kind!r} record; forced FED and "
            "forced STARVED exist only to exercise plumbing deterministically and are "
            "never a scientific observation")
    forced.check()


# ---------------------------------------------------------------------------
# The random-walk baseline, walked as an energy-bounded bout.
# ---------------------------------------------------------------------------

def run_patrol_episode(env: ForagingEnvironment, *, role: str, episode: int,
                       keep_sidecar: bool = False,
                       forced: Optional[ForcedOutcome] = None,
                       record_kind: str = cfg.PROBE_RECORD_KIND) -> EpisodeOutcome:
    """One bout under the unchanged non-directional patrol.

    The policy consumes only its own RNG — no world, no percept, no pose, no energy — exactly
    as it has since v0.1. It is the random-walk baseline, the bootstrap policy, and the
    fallback the learned agent drops to when it has no useful preference.
    """
    assert_forced_outcome_allowed(forced, record_kind)
    energy = resolve_start_energy(forced)
    max_transitions = resolve_horizon(forced)
    BD.assert_horizon_matches_energy(max_transitions, energy)
    rng = S.rng(S.DOMAIN_POLICY, role=role, world_seed=env.world_seed,
                layout_id=env.layout_id, episode=int(episode))
    pose = env.start_pose(role=role, episode=int(episode))
    food = env.place(role=role, episode=int(episode), start=pose)
    world = env.perception_world(food)

    start_distance = env.food_distance(food, pose)
    contact_at: Optional[int] = None
    energy_at_contact: Optional[float] = None
    n_collisions = 0
    n_zero = 0
    path = 0.0
    hunger_auc = 0.0
    sidecar: List[SidecarStep] = []
    outcome: Optional[str] = None
    t = -1

    for t in range(int(max_transitions)):
        hunger_auc += BD.hunger_of(energy)
        nominal = BD.assert_not_idle(random_walk_action(rng))
        applied = BD.apply_energy(nominal, energy)
        pose_t = (pose.x, pose.y, pose.heading)
        nxt, collided, realized = env.step_body(pose, applied.effective_turn,
                                                applied.effective_forward)
        contact = env.is_contact(food, nxt)
        if forced is not None and forced.kind == cfg.OUTCOME_FED \
                and t == int(forced.at_transition or 0):
            contact = True
        if forced is not None and forced.kind == cfg.OUTCOME_STARVED:
            contact = False

        transition = BD.step(energy, contact=contact)
        if keep_sidecar:
            sidecar.append(SidecarStep(
                role=role, layout_id=env.layout_id, world_seed=env.world_seed,
                episode=int(episode), timestep=t, pose_t=pose_t,
                pose_t1=(nxt.x, nxt.y, nxt.heading),
                nominal_turn=applied.nominal_turn, nominal_forward=applied.nominal_forward,
                effective_turn=applied.effective_turn,
                effective_forward=applied.effective_forward,
                translation_scale=applied.translation_scale, realized_translation=realized,
                collision=collided, energy_t=transition.energy_t,
                energy_t1=transition.energy_t1, food_position=food.center,
                food_radius=food.radius, agent_food_distance=env.food_distance(food, nxt),
                agent_food_bearing=env.food_bearing(food, nxt), food_contact=contact))

        path += realized
        n_collisions += int(collided)
        n_zero += int(realized <= 0.0)
        pose = nxt
        if transition.fed:
            contact_at = t
            energy_at_contact = transition.energy_t
            outcome = cfg.OUTCOME_FED
            energy = transition.energy_t1
            break
        energy = transition.energy_t1
        if transition.starved:
            outcome = cfg.OUTCOME_STARVED
            break

    if outcome is None:
        raise EpisodeError(
            f"episode {episode} of {env.layout_id} ended after {t + 1} transitions with "
            "neither FED nor STARVED; there is no neutral timeout, so this is a defect in "
            "the derived horizon rather than a third outcome")
    fed = outcome == cfg.OUTCOME_FED
    return EpisodeOutcome(
        role=role, layout_id=env.layout_id, world_seed=env.world_seed, episode=int(episode),
        max_transitions=int(max_transitions), n_transitions=t + 1, outcome=outcome, fed=fed,
        transition_of_contact=contact_at, n_collisions=n_collisions,
        n_zero_displacement=n_zero, path_length=path, energy_at_contact=energy_at_contact,
        final_energy=energy, final_hunger=BD.hunger_of(energy), hunger_auc=hunger_auc,
        start_distance_to_food=start_distance, n_fallback=t + 1, n_learned_selection=0,
        n_epsilon_explore=0, forced=(None if forced is None else forced.kind),
        sidecar=sidecar)


# ---------------------------------------------------------------------------
# Aggregation.
# ---------------------------------------------------------------------------

def summarize(outcomes: Sequence[EpisodeOutcome]) -> Dict[str, Any]:
    """Per-episode aggregates. Episodes are the unit; transitions never are.

    Every rate is reported with the denominator it was computed over, and time-to-food is
    reported both uncapped (over successful episodes) and capped (with a starved episode
    assigned the full horizon), because the uncapped figure alone is a survivorship trap.
    """
    n = len(outcomes)
    if n == 0:
        return {"n_episodes": 0}
    fed = [o for o in outcomes if o.fed]
    starved = [o for o in outcomes if o.starved]
    times = [o.transition_of_contact + 1 for o in fed if o.transition_of_contact is not None]
    capped = [o.capped_time_to_food for o in outcomes]
    energies = [o.energy_at_contact for o in fed if o.energy_at_contact is not None]
    total_actions = sum(o.n_fallback + o.n_learned_selection + o.n_epsilon_explore
                        for o in outcomes)
    return {
        "n_episodes": n,
        "n_fed": len(fed),
        "n_starved": len(starved),
        "outcomes_sum_to_n": len(fed) + len(starved) == n,
        "feeding_success_rate": round_field(len(fed) / n),
        "denominator": n,
        "mean_time_to_food_when_fed": (round_field(float(np.mean(times))) if times
                                       else None),
        "median_time_to_food_when_fed": (round_field(float(np.median(times))) if times
                                         else None),
        "n_fed_denominator": len(fed),
        "mean_capped_time_to_food": round_field(float(np.mean(capped))),
        "mean_energy_at_contact": (round_field(float(np.mean(energies))) if energies
                                   else None),
        "mean_hunger_auc": round_field(float(np.mean([o.hunger_auc for o in outcomes]))),
        "mean_transitions": round_field(float(np.mean([o.n_transitions for o in outcomes]))),
        "mean_collisions": round_field(float(np.mean([o.n_collisions for o in outcomes]))),
        "collision_rate_per_transition": round_field(
            sum(o.n_collisions for o in outcomes)
            / max(1, sum(o.n_transitions for o in outcomes))),
        "mean_zero_displacement": round_field(
            float(np.mean([o.n_zero_displacement for o in outcomes]))),
        "mean_path_length": round_field(float(np.mean([o.path_length for o in outcomes]))),
        "mean_final_energy": round_field(float(np.mean([o.final_energy for o in outcomes]))),
        "action_source_counts": {
            "fallback_patrol": sum(o.n_fallback for o in outcomes),
            "learned_selection": sum(o.n_learned_selection for o in outcomes),
            "epsilon_explore": sum(o.n_epsilon_explore for o in outcomes),
            "total": total_actions},
        "fallback_rate": (round_field(sum(o.n_fallback for o in outcomes) / total_actions)
                          if total_actions else None),
    }


def blocks(outcomes: Sequence[EpisodeOutcome], n_blocks: int) -> List[Dict[str, Any]]:
    """Split a chronological episode series into preregistered equal blocks and summarize.

    The block count is fixed before any result is read, so a learning trend is measured
    against a registered partition rather than a window chosen after seeing the data.
    """
    n = len(outcomes)
    if n == 0 or n_blocks <= 0:
        return []
    size = max(1, n // int(n_blocks))
    out: List[Dict[str, Any]] = []
    for i in range(int(n_blocks)):
        lo = i * size
        hi = n if i == int(n_blocks) - 1 else min(n, lo + size)
        if lo >= n:
            break
        chunk = list(outcomes[lo:hi])
        summary = summarize(chunk)
        summary.update({"block": i, "episode_range": [lo, hi - 1]})
        out.append(summary)
    return out


__all__ = [
    "EpisodeError", "ForcedOutcomeError", "AgentStep", "SidecarStep", "EpisodeOutcome",
    "ForagingEnvironment", "build_environment", "ForcedOutcome",
    "assert_forced_outcome_allowed", "run_patrol_episode", "summarize", "blocks",
]
