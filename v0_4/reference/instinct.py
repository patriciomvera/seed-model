"""The v0.2 survival ROM — the first executable instinct beyond the null random walk.

``INSTINCT.md`` (2026-08-30 amendment) governs this module. The governing distinction is::

    Instinct defines what the organism must accomplish.
    Learning discovers how to accomplish it better.

The organism is born with **one** primary priority — survive by maintaining energy, which
requires seeking food — and with six generic local dispositions that make that priority
executable. It is **not** born with a food identity, a food coordinate, a bearing to food, a
route, a waypoint, a map, a learned association, or any memory of what produced food before.
It is born with a reflex arc that reads its own first-person ray horizon and its own energy.

What this module deliberately forfeits
--------------------------------------
Every capacity hard-coded here is a capacity v0.2 forfeits the right to call emergent
(``INSTINCT.md`` Gate 1). The forfeited claims are named in :data:`FORFEITED_EMERGENCE_CLAIMS`
and repeated in :data:`INSTINCT_MANIFEST`: initial curiosity toward a perceptual
discontinuity, generic visual orientation, first approach, obstacle turning, and short-lived
pursuit persistence. None of them may be reported as learned behaviour.

Locality (Gate 2) is unchanged and fully binding
------------------------------------------------
Locality never required sensory blindness — it required that every input be something the
organism could itself have produced. This module therefore consumes the **raw ordered ray
distances of the same binocular percept already sampled at that step** plus the organism's own
energy, and nothing else. It imports no world, geometry, food, layout, sidecar, artifact or
debug module; the absence of the import is the guarantee (Gate A). No object identity, no
``kind`` label, no food coordinate, no true distance or bearing to food, no route, no future
observation, no progress flag and no scene-wide normalization can reach it, because none of
them is in a parameter it accepts.

The ray horizon as a reflex channel
-----------------------------------
The ordered ray distances are common inherited sensory machinery, in the same sense the frozen
encoder is (``INSTINCT.md``, 2026-07-07). Reading them here is a reflex arc, not a food label:
the rules below cannot tell food from a layout object and do not try to. An organism that walks
up to a rock because the rock is a compact perceptual discontinuity is behaving exactly as
designed, and that is the honest cost of preinstalling investigation.

The ROM is immutable during the organism's lifetime. Nothing in this module learns, and
:class:`InstinctState` is bounded working state — a mode, one angular trace and one age — that
is born empty and dies with the bout. It holds no identity, coordinate, image, latent or
trajectory, so it is not a memory in the sense v0.3 defers.
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, replace
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from v0_4.reference.policy import (MAX_FORWARD, MAX_TURN_DEG, MIN_FORWARD,  # noqa: F401
                               random_walk_action)

INSTINCT_VERSION: str = "0.2"
POLICY_SOURCE: str = "phase3f_instinct.survival_rom_v0_2"

#: The primary innate priority, stated once and quoted by the manifest.
PRIMARY_PRIORITY: str = ("survive by maintaining energy; maintaining energy requires "
                         "seeking food")

# ---------------------------------------------------------------------------
# Modes and rule names. Every mode is a declared rule; the manifest is built from these.
# ---------------------------------------------------------------------------

MODE_EXPLORE: str = "explore"
MODE_APPROACH: str = "approach"
MODE_AVOID: str = "avoid"
MODE_PERSIST: str = "persist"

#: Arbitration order, highest authority first. This tuple *is* the order :func:`decide` runs.
ARBITRATION_ORDER: Tuple[str, ...] = (MODE_AVOID, MODE_APPROACH, MODE_PERSIST, MODE_EXPLORE)

#: The only inputs :func:`decide` accepts. Checked against its signature by validation.
LOCAL_INPUTS: Tuple[str, ...] = ("rng", "energy", "ray_profiles", "state")

# ---------------------------------------------------------------------------
# Fixed parameters. One rule set, no sweep, no CLI flag, no tuning path.
# ---------------------------------------------------------------------------

#: Inherited angular wiring of the eyes. Declared here because the reflex arc must know its
#: own geometry to turn a ray index into a self-relative bearing; it is not world knowledge.
EYE_FOV_DEG: float = 120.0
EYE_AXIS_OFFSET_DEG: float = 30.0

#: A depth step of at least this many world units between adjacent rays is an *edge*: the
#: local discontinuity that separates one surface patch from whatever lies beside it.
CUE_EDGE_STEP: float = 1.0
#: Segments narrower than this are single-ray artifacts and are read as nothing at all.
COMPACT_MIN_WIDTH_DEG: float = 3.0
#: A bounded patch wider than this is not a compact investigation target.
COMPACT_MAX_WIDTH_DEG: float = 120.0
#: A broad surface nearer than this, overlapping the forward sector, must be turned away from.
AVOID_RANGE: float = 1.2
#: The angular sector ahead in which an extended surface is an immediate obstacle.
FORWARD_SECTOR_DEG: float = 40.0
#: Once the residual cue offset is within this, the body commits to the long forward step.
APPROACH_ALIGN_DEG: float = 10.0
APPROACH_FORWARD_ALIGNED: float = 0.6
APPROACH_FORWARD_TURNING: float = 0.2
AVOID_TURN_DEG: float = 20.0
AVOID_FORWARD: float = 0.2
#: Bounded pursuit: how many consecutive steps a lost cue may still steer the body.
PERSIST_HORIZON_STEPS: int = 4
#: Urgency lengthens persistence and changes nothing else. Energy never supplies direction.
PERSIST_URGENT_BONUS_STEPS: int = 2
#: Hunger (= 1 - energy) at or above this is urgent.
URGENT_HUNGER: float = 0.5

#: The inherited discrete motor repertoire the directed rules choose from. Identical to the
#: registered candidate set; a test pins the equality rather than an import doing it, so this
#: module can stay free of every experiment-configuration import.
TURN_SUPPORT_DEG: Tuple[float, ...] = (-20.0, -10.0, 0.0, 10.0, 20.0)
FORWARD_SUPPORT: Tuple[float, ...] = (0.2, 0.4, 0.6)

#: Names that are identity or vocabulary, not tunable parameters.
_NON_PARAMETER_CONSTANTS: Tuple[str, ...] = (
    "INSTINCT_VERSION", "POLICY_SOURCE", "PRIMARY_PRIORITY", "MODE_EXPLORE", "MODE_APPROACH",
    "MODE_AVOID", "MODE_PERSIST", "ARBITRATION_ORDER", "LOCAL_INPUTS",
    "EXCLUDED_INFORMATION", "FORFEITED_EMERGENCE_CLAIMS", "RULES", "PARAMETERS",
    "INSTINCT_MANIFEST", "VALIDATION", "MAX_TURN_DEG", "MIN_FORWARD", "MAX_FORWARD",
)

#: THE registry. Every fixed parameter appears here and the manifest is built from it, so a
#: parameter cannot change without the manifest hash changing.
PARAMETERS: Dict[str, Any] = {
    "eye_fov_deg": EYE_FOV_DEG,
    "eye_axis_offset_deg": EYE_AXIS_OFFSET_DEG,
    "cue_edge_step": CUE_EDGE_STEP,
    "compact_min_width_deg": COMPACT_MIN_WIDTH_DEG,
    "compact_max_width_deg": COMPACT_MAX_WIDTH_DEG,
    "avoid_range": AVOID_RANGE,
    "forward_sector_deg": FORWARD_SECTOR_DEG,
    "approach_align_deg": APPROACH_ALIGN_DEG,
    "approach_forward_aligned": APPROACH_FORWARD_ALIGNED,
    "approach_forward_turning": APPROACH_FORWARD_TURNING,
    "avoid_turn_deg": AVOID_TURN_DEG,
    "avoid_forward": AVOID_FORWARD,
    "persist_horizon_steps": PERSIST_HORIZON_STEPS,
    "persist_urgent_bonus_steps": PERSIST_URGENT_BONUS_STEPS,
    "urgent_hunger": URGENT_HUNGER,
    "turn_support_deg": list(TURN_SUPPORT_DEG),
    "forward_support": list(FORWARD_SUPPORT),
    # The inherited v0.1 exploration draw, unchanged, named here so a change to the walk
    # also moves this manifest's hash.
    "explore_max_turn_deg": MAX_TURN_DEG,
    "explore_min_forward": MIN_FORWARD,
    "explore_max_forward": MAX_FORWARD,
}

#: What may never reach any rule in this module. Enforced by the accepted-parameter set.
EXCLUDED_INFORMATION: Tuple[str, ...] = (
    "true_world_layout", "global_coordinates", "god_view", "object_identities",
    "object_kind_labels", "object_bounding_boxes", "food_identity", "food_coordinates",
    "true_distance_to_food", "true_bearing_to_food", "routes_or_waypoints", "target_poses",
    "future_observations", "progress_flags", "scene_wide_normalization",
    "other_agent_hidden_state", "global_counts_or_aggregates", "learned_food_cue",
    "episodic_food_memory", "sidecar_or_debug_fields",
)

#: The emergence claims v0.2 gives up by preinstalling these dispositions (Gate 1).
FORFEITED_EMERGENCE_CLAIMS: Tuple[str, ...] = (
    "initial curiosity toward a perceptual discontinuity",
    "generic visual orientation toward a local signal",
    "the first approach to anything seen",
    "obstacle turning in response to an extended near surface",
    "short-lived pursuit persistence across a brief loss of signal",
    "searching behaviour as such (a preinstalled exploration routine now exists)",
)


class InstinctError(RuntimeError):
    """Base class. Raised, never asserted, so validation survives ``python -O``."""


class InstinctInputError(InstinctError):
    """An input violated the declared local contract."""


class InstinctManifestError(InstinctError):
    """A rule or parameter is not represented in the manifest."""


class InstinctAuthorityError(InstinctError):
    """The executed action was not the action this ROM declared."""


# ---------------------------------------------------------------------------
# Bounded working state and the decision record.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class InstinctState:
    """The organism's bounded instinct working state. Born empty; dies with the bout.

    Three fields and nothing else: the mode last chosen, one self-relative angular trace of
    the last compact cue, and how many consecutive steps that trace has gone unconfirmed.
    No identity, no coordinate, no image, no latent, no trajectory, no count of anything the
    organism ate. It is working state, not memory.
    """

    mode: str = MODE_EXPLORE
    cue_offset_rad: Optional[float] = None
    lost_age: int = 0

    @property
    def has_trace(self) -> bool:
        return self.cue_offset_rad is not None

    def as_record(self) -> Dict[str, Any]:
        return {"mode": self.mode,
                "cue_offset_rad": (None if self.cue_offset_rad is None
                                   else float(self.cue_offset_rad)),
                "lost_age": int(self.lost_age)}


def new_state() -> InstinctState:
    """A newborn organism's instinct state. Always this, for every organism."""
    return InstinctState()


@dataclass(frozen=True)
class Segment:
    """One contiguous surface patch of the merged ray horizon, and how it reads locally."""

    start_index: int
    end_index: int
    start_bearing_rad: float
    end_bearing_rad: float
    min_distance: float
    touches_field_edge: bool

    @property
    def width_rad(self) -> float:
        return float(self.end_bearing_rad - self.start_bearing_rad)

    @property
    def center_bearing_rad(self) -> float:
        return float(0.5 * (self.start_bearing_rad + self.end_bearing_rad))

    @property
    def is_negligible(self) -> bool:
        return bool(self.width_rad < math.radians(COMPACT_MIN_WIDTH_DEG))

    @property
    def is_extended(self) -> bool:
        if self.is_negligible:
            return False
        return bool(self.touches_field_edge
                    or self.width_rad > math.radians(COMPACT_MAX_WIDTH_DEG))

    @property
    def is_compact(self) -> bool:
        return bool(not self.is_negligible and not self.is_extended)

    def overlaps_forward_sector(self) -> bool:
        half = math.radians(FORWARD_SECTOR_DEG)
        return bool(self.start_bearing_rad <= half and self.end_bearing_rad >= -half)

    def as_record(self) -> Dict[str, Any]:
        return {"center_bearing_rad": round(self.center_bearing_rad, 6),
                "width_deg": round(math.degrees(self.width_rad), 4),
                "min_distance": round(float(self.min_distance), 6),
                "touches_field_edge": bool(self.touches_field_edge)}


@dataclass(frozen=True)
class InstinctDecision:
    """One step's decision: the action, the mode that produced it, and its local evidence."""

    turn_rad: float
    forward: float
    mode: str
    policy_source: str
    cue_present: bool
    cue_offset_rad: Optional[float]
    cue_distance: Optional[float]
    cue_width_rad: Optional[float]
    obstacle_present: bool
    obstacle_distance: Optional[float]
    obstacle_bearing_rad: Optional[float]
    survival_priority: str
    hunger: float
    persist_horizon: int
    lost_age: int
    state: InstinctState

    @property
    def action(self) -> Tuple[float, float]:
        return (float(self.turn_rad), float(self.forward))

    def as_record(self) -> Dict[str, Any]:
        def _r(v: Optional[float]) -> Optional[float]:
            return None if v is None else round(float(v), 6)
        return {"mode": self.mode, "policy_source": self.policy_source,
                "turn_rad": _r(self.turn_rad), "forward": _r(self.forward),
                "cue_present": bool(self.cue_present),
                "cue_offset_rad": _r(self.cue_offset_rad),
                "cue_offset_deg": (None if self.cue_offset_rad is None
                                   else round(math.degrees(self.cue_offset_rad), 4)),
                "cue_distance": _r(self.cue_distance),
                "cue_width_deg": (None if self.cue_width_rad is None
                                  else round(math.degrees(self.cue_width_rad), 4)),
                "obstacle_present": bool(self.obstacle_present),
                "obstacle_distance": _r(self.obstacle_distance),
                "obstacle_bearing_rad": _r(self.obstacle_bearing_rad),
                "survival_priority": self.survival_priority,
                "hunger": _r(self.hunger),
                "persist_horizon": int(self.persist_horizon),
                "lost_age": int(self.lost_age)}


# ---------------------------------------------------------------------------
# Reading the ray horizon. Geometry only; no identity, no world.
# ---------------------------------------------------------------------------

def eye_bearings(n_rays: int, axis_offset_rad: float) -> np.ndarray:
    """Self-relative bearings of one eye's rays, bin-centre sampled, right edge first.

    Mirrors the inherited casting convention exactly: ray ``i`` of ``n`` sits at
    ``-fov/2 + (i + 0.5) * fov/n`` from its own visual axis. The result is an angle relative
    to the organism's own heading — a first-person quantity it could produce from its own
    body plan, never a world coordinate.
    """
    n = int(n_rays)
    if n <= 0:
        raise InstinctInputError("a ray profile must have at least one ray")
    fov = math.radians(EYE_FOV_DEG)
    i = np.arange(n, dtype=float)
    return float(axis_offset_rad) + (-fov / 2.0 + (i + 0.5) * (fov / n))


def merged_horizon(ray_profiles: Sequence[np.ndarray]) -> Tuple[np.ndarray, np.ndarray]:
    """Merge the ordered ``(left, right)`` profiles into one bearing-sorted reflex channel.

    Both eyes' samples are placed on the organism's own angular axis and sorted. Nothing is
    fused, averaged or reprojected: the merged channel carries each eye's own raw distance at
    its own bearing. The two eyes are not re-cast and the world is not re-rendered here.
    """
    if len(ray_profiles) != 2:
        raise InstinctInputError(
            f"expected the ordered (left, right) pair of ray profiles, got "
            f"{len(ray_profiles)} profile(s)")
    left = np.asarray(ray_profiles[0], dtype=float).reshape(-1)
    right = np.asarray(ray_profiles[1], dtype=float).reshape(-1)
    if left.size != right.size:
        raise InstinctInputError(
            f"the two eyes returned {left.size} and {right.size} rays; the inherited body "
            "plan casts the same count from both")
    if not (np.all(np.isfinite(left)) and np.all(np.isfinite(right))):
        raise InstinctInputError("a ray profile carried a non-finite distance")
    off = math.radians(EYE_AXIS_OFFSET_DEG)
    bearings = np.concatenate([eye_bearings(left.size, +off),
                               eye_bearings(right.size, -off)])
    distances = np.concatenate([left, right])
    order = np.argsort(bearings, kind="stable")
    return bearings[order], distances[order]


def segment_horizon(bearings: np.ndarray, distances: np.ndarray) -> List[Segment]:
    """Cut the merged horizon at its depth discontinuities into contiguous surface patches.

    A boundary is an adjacent-ray depth step of at least :data:`CUE_EDGE_STEP`. That is the
    whole edge criterion: "locally observable edges or depth discontinuities", computed from
    the raw distances alone. A patch that runs off either end of the field continues beyond
    what the organism can see, which is what makes it an extended surface rather than a
    bounded thing.
    """
    n = int(distances.shape[0])
    if n < 2:
        raise InstinctInputError("the merged horizon needs at least two rays")
    steps = np.abs(np.diff(distances))
    cuts = np.nonzero(steps >= float(CUE_EDGE_STEP))[0]
    starts = [0] + [int(c) + 1 for c in cuts]
    ends = [int(c) for c in cuts] + [n - 1]
    out: List[Segment] = []
    for s, e in zip(starts, ends):
        out.append(Segment(
            start_index=s, end_index=e,
            start_bearing_rad=float(bearings[s]), end_bearing_rad=float(bearings[e]),
            min_distance=float(np.min(distances[s:e + 1])),
            touches_field_edge=bool(s == 0 or e == n - 1)))
    return out


def read_local_field(ray_profiles: Sequence[np.ndarray]
                     ) -> Tuple[Optional[Segment], Optional[Segment], List[Segment]]:
    """The two things the ROM looks for: the nearest compact patch, the nearest obstacle.

    Returns ``(compact, obstacle, all_segments)``. ``obstacle`` is the nearest extended
    surface that is both within :data:`AVOID_RANGE` and overlapping the forward sector — the
    only extended surface that is *immediately* required to matter.
    """
    bearings, distances = merged_horizon(ray_profiles)
    segments = segment_horizon(bearings, distances)
    compact: Optional[Segment] = None
    obstacle: Optional[Segment] = None
    for seg in segments:
        if seg.is_compact and (compact is None or seg.min_distance < compact.min_distance):
            compact = seg
        if (seg.is_extended and seg.min_distance <= float(AVOID_RANGE)
                and seg.overlaps_forward_sector()
                and (obstacle is None or seg.min_distance < obstacle.min_distance)):
            obstacle = seg
    return compact, obstacle, segments


# ---------------------------------------------------------------------------
# Turning a local offset into an action from the inherited motor repertoire.
# ---------------------------------------------------------------------------

def _nearest_support_turn(offset_rad: float) -> float:
    """The support turn closest to ``offset_rad``; ties go to the smaller magnitude.

    Both the support and the tie rule are symmetric, so a mirrored offset yields exactly the
    mirrored turn. No new continuous motor range is created here.
    """
    best: Optional[float] = None
    best_key: Optional[Tuple[float, float]] = None
    for deg in TURN_SUPPORT_DEG:
        turn = math.radians(float(deg))
        key = (abs(float(offset_rad) - turn), abs(turn))
        if best_key is None or key < best_key:
            best, best_key = turn, key
    return float(best)


def _directed_action(offset_rad: float) -> Tuple[float, float]:
    """Reduce the cue offset and advance, using only the inherited discrete support."""
    turn = _nearest_support_turn(float(offset_rad))
    residual = abs(float(offset_rad) - turn)
    forward = (APPROACH_FORWARD_ALIGNED if residual <= math.radians(APPROACH_ALIGN_DEG)
               else APPROACH_FORWARD_TURNING)
    return float(turn), float(forward)


def _avoid_action(obstacle: Segment, mean_left: float,
                  mean_right: float) -> Tuple[float, float]:
    """Turn away from an extended near surface, toward whichever side is more open.

    The bearing sign of the obstacle decides first. A surface centred exactly ahead gives no
    sign, so the more open half of the organism's own horizon decides; an exactly symmetric
    horizon (a measure-zero case, reachable only in a fixture) turns to the organism's left.
    """
    centre = obstacle.center_bearing_rad
    if centre > 0.0:
        sign = -1.0
    elif centre < 0.0:
        sign = +1.0
    elif mean_left > mean_right:
        sign = +1.0
    elif mean_right > mean_left:
        sign = -1.0
    else:
        sign = +1.0
    return float(sign * math.radians(AVOID_TURN_DEG)), float(AVOID_FORWARD)


def persist_horizon(hunger: float) -> int:
    """How long a lost cue may still steer. Urgency lengthens it; it never points anywhere."""
    urgent = float(hunger) >= float(URGENT_HUNGER)
    return int(PERSIST_HORIZON_STEPS + (PERSIST_URGENT_BONUS_STEPS if urgent else 0))


# ---------------------------------------------------------------------------
# The one arbitrated decision.
# ---------------------------------------------------------------------------

def decide(*, rng: Any, energy: float, ray_profiles: Sequence[np.ndarray],
           state: InstinctState) -> InstinctDecision:
    """One survival decision from purely local information, in the declared priority order.

    ``rng``            the organism's own randomness, used by exploration alone.
    ``energy``         its own bounded energy in ``[0, 1]``; hunger is ``1 - energy``.
    ``ray_profiles``   the ordered ``(left, right)`` raw distance horizons of the binocular
                       percept **already sampled this step**. Not re-cast, not re-rendered,
                       not re-encoded.
    ``state``          its own bounded :class:`InstinctState`.

    There is no fifth parameter, and that is the mechanism: no food identity, coordinate,
    bearing, route or progress flag has anywhere to enter.
    """
    e = float(energy)
    if not math.isfinite(e) or not (0.0 <= e <= 1.0):
        raise InstinctInputError(f"energy {energy!r} is outside the bounded range [0, 1]")
    if not isinstance(state, InstinctState):
        raise InstinctInputError("instinct state must be an InstinctState")
    hunger = 1.0 - e
    horizon = persist_horizon(hunger)
    priority = "urgent" if hunger >= float(URGENT_HUNGER) else "baseline"

    compact, obstacle, _segments = read_local_field(ray_profiles)
    left = np.asarray(ray_profiles[0], dtype=float)
    right = np.asarray(ray_profiles[1], dtype=float)

    # -- arbitration, in ARBITRATION_ORDER ---------------------------------
    if obstacle is not None:
        mode = MODE_AVOID
        turn, forward = _avoid_action(obstacle, float(np.mean(left)), float(np.mean(right)))
    elif compact is not None:
        mode = MODE_APPROACH
        turn, forward = _directed_action(compact.center_bearing_rad)
    elif state.has_trace and int(state.lost_age) < horizon:
        mode = MODE_PERSIST
        turn, forward = _directed_action(float(state.cue_offset_rad))
    else:
        mode = MODE_EXPLORE
        turn, forward = random_walk_action(rng)

    # -- the bounded trace: refreshed when seen, aged when not, dropped when exploring --
    if compact is not None:
        next_state = InstinctState(mode=mode,
                                   cue_offset_rad=float(compact.center_bearing_rad - turn),
                                   lost_age=0)
    elif mode == MODE_EXPLORE:
        next_state = InstinctState(mode=mode, cue_offset_rad=None, lost_age=0)
    elif state.has_trace:
        next_state = InstinctState(mode=mode,
                                   cue_offset_rad=float(state.cue_offset_rad - turn),
                                   lost_age=int(state.lost_age) + 1)
    else:
        next_state = replace(state, mode=mode)

    return InstinctDecision(
        turn_rad=float(turn), forward=float(forward), mode=mode,
        policy_source=POLICY_SOURCE,
        cue_present=compact is not None,
        cue_offset_rad=(None if compact is None else compact.center_bearing_rad),
        cue_distance=(None if compact is None else compact.min_distance),
        cue_width_rad=(None if compact is None else compact.width_rad),
        obstacle_present=obstacle is not None,
        obstacle_distance=(None if obstacle is None else obstacle.min_distance),
        obstacle_bearing_rad=(None if obstacle is None else obstacle.center_bearing_rad),
        survival_priority=priority, hunger=float(hunger), persist_horizon=int(horizon),
        lost_age=int(state.lost_age), state=next_state)


def assert_executed(decision: InstinctDecision, executed: Tuple[float, float]) -> None:
    """Refuse silently substituted motor output. An explicit raise, never an ``assert``."""
    if (float(executed[0]), float(executed[1])) != decision.action:
        raise InstinctAuthorityError(
            f"the executed action {tuple(float(v) for v in executed)} is not the instinct's "
            f"declared action {decision.action} (mode {decision.mode!r}); in the innate "
            "condition the survival ROM has motor authority and nothing may replace it")


# ---------------------------------------------------------------------------
# The manifest — built from the code above, so it cannot drift from it.
# ---------------------------------------------------------------------------

RULES: Tuple[Dict[str, Any], ...] = (
    {
        "name": MODE_EXPLORE,
        "summary": ("Explore when no compact signal and no immediate broad obstacle is "
                    "present: the inherited v0.1 seeded random walk, unchanged in draw "
                    "order (turn, then forward). Exploration is a behaviour of last resort, "
                    "never a preference."),
        "local_information": ["own_rng"],
        "action_bias": "none (uniform random turn then forward, exactly as v0.1)",
        "parameters": ["explore_max_turn_deg", "explore_min_forward", "explore_max_forward"],
    },
    {
        "name": MODE_APPROACH,
        "summary": ("Investigate and approach a compact perceptual discontinuity: a bounded "
                    "contiguous angular patch of the merged ray horizon whose two sides are "
                    "genuine depth steps, with more distant returns beyond them. Orient to "
                    "its angular centre with the nearest inherited support turn and advance. "
                    "The patch is never classified by object identity and the rule cannot "
                    "tell food from any other compact thing."),
        "local_information": ["own_ordered_ray_distances"],
        "action_bias": "reduce the local cue offset and advance",
        "parameters": ["eye_fov_deg", "eye_axis_offset_deg", "cue_edge_step",
                       "compact_min_width_deg", "compact_max_width_deg",
                       "approach_align_deg", "approach_forward_aligned",
                       "approach_forward_turning", "turn_support_deg", "forward_support"],
    },
    {
        "name": MODE_AVOID,
        "summary": ("Turn away from an extended near surface: a patch that runs off the edge "
                    "of the organism's own field, or is wider than the compact bound, and is "
                    "within the avoidance range while overlapping the forward sector. The "
                    "distinction from a compact target is made from ray geometry alone, "
                    "never from the environment's object type."),
        "local_information": ["own_ordered_ray_distances"],
        "action_bias": "turn away from the obstacle, toward the more open side, and creep",
        "parameters": ["cue_edge_step", "compact_max_width_deg", "avoid_range",
                       "forward_sector_deg", "avoid_turn_deg", "avoid_forward",
                       "turn_support_deg", "forward_support"],
    },
    {
        "name": MODE_PERSIST,
        "summary": ("Bounded pursuit: when a pursued compact signal disappears, keep one "
                    "self-relative angular trace, corrected by the organism's own executed "
                    "turn, for a fixed number of steps and then return to exploration. "
                    "Working state, not memory: no identity, coordinate, image, latent or "
                    "trajectory, and it resets for every new organism."),
        "local_information": ["own_bounded_instinct_state", "own_energy"],
        "action_bias": "reduce the retained cue offset and advance",
        "parameters": ["persist_horizon_steps", "persist_urgent_bonus_steps", "urgent_hunger",
                       "approach_align_deg", "approach_forward_aligned",
                       "approach_forward_turning", "turn_support_deg", "forward_support"],
    },
)

INSTINCT_MANIFEST: Dict[str, Any] = {
    "version": INSTINCT_VERSION,
    "policy_source": POLICY_SOURCE,
    "supersedes": {"version": "0.1",
                   "policy_source": "instinct.random_walk_with_surface_clearance",
                   "note": ("v0.1's frozen module is preserved unmodified for "
                            "reproducibility; this is a separate, additional identity")},
    "primary_priority": PRIMARY_PRIORITY,
    "dispositions": [
        "explore when no relevant local signal is present",
        "investigate a compact perceptual discontinuity",
        "orient and approach while that signal remains perceptible",
        "avoid or turn away from an extended near surface",
        "retain a bounded short-lived pursuit orientation if the signal disappears briefly",
        "continue searching after energy is restored",
    ],
    "locality_gate": True,
    "uses_global_state": False,
    "uses_perception": True,
    "perception_channel": ("the raw ordered (left, right) ray distances of the binocular "
                           "percept already sampled at that step; not re-cast, not "
                           "re-rendered, not re-encoded"),
    "local_inputs": list(LOCAL_INPUTS),
    "excluded_information": list(EXCLUDED_INFORMATION),
    "arbitration_order": list(ARBITRATION_ORDER),
    "motor_authority": ("in the innate-foraging condition the ROM's action is the executed "
                        "action; no learned value selector may replace it"),
    "rom_is_immutable_during_life": True,
    "working_state_fields": ["mode", "cue_offset_rad", "lost_age"],
    "working_state_is_not_memory": (
        "bounded, born empty, reset for every organism, and structurally incapable of "
        "holding a food identity, coordinate, image, latent or trajectory"),
    "rules": list(RULES),
    "parameters": dict(PARAMETERS),
    "forfeited_emergence_claims": list(FORFEITED_EMERGENCE_CLAIMS),
    "deferred_to_v0_3": [
        "remembering that a particular appearance is food",
        "learned positive or negative cue associations",
        "episodic food replay",
        "learned avoidance such as fire -> damage",
        "route learning",
        "behaviour-modifying active memory",
        "learning from parents or peers",
        "reproduction",
    ],
}


def canonical_manifest_json(manifest: Dict[str, Any] = INSTINCT_MANIFEST) -> str:
    """Deterministic JSON serialization (sorted keys, no spaces)."""
    return json.dumps(manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def manifest_hash(manifest: Dict[str, Any] = INSTINCT_MANIFEST) -> str:
    """SHA-256 of the canonical manifest serialization."""
    return hashlib.sha256(canonical_manifest_json(manifest).encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# Executable validation. Explicit raises only — this survives ``python -O``.
# ---------------------------------------------------------------------------

def declared_parameter_constants() -> Dict[str, Any]:
    """Every module-level constant that is a fixed numeric/tuple parameter of this ROM."""
    out: Dict[str, Any] = {}
    for name, value in list(globals().items()):
        if not name.isupper() or name.startswith("_") or name in _NON_PARAMETER_CONSTANTS:
            continue
        if isinstance(value, bool):
            continue
        if isinstance(value, (int, float)):
            out[name] = value
        elif isinstance(value, tuple) and value and all(
                isinstance(v, (int, float)) for v in value):
            out[name] = list(value)
    return out


def validate() -> Dict[str, Any]:
    """Assert the manifest describes the code that actually runs. Raises on any mismatch."""
    import inspect

    params = set(inspect.signature(decide).parameters)
    if params != set(LOCAL_INPUTS):
        raise InstinctManifestError(
            f"decide() accepts {sorted(params)}, but the declared local inputs are "
            f"{sorted(LOCAL_INPUTS)}; a rule may consume nothing it has not declared")

    rule_names = tuple(str(r["name"]) for r in RULES)
    if set(rule_names) != set(ARBITRATION_ORDER):
        raise InstinctManifestError(
            f"the manifest declares rules {sorted(rule_names)} but arbitrates over "
            f"{sorted(ARBITRATION_ORDER)}; every rule must have exactly one manifest entry")
    if len(set(rule_names)) != len(rule_names):
        raise InstinctManifestError("a rule name appears twice in the manifest")

    declared = declared_parameter_constants()
    registry = {k: (list(v) if isinstance(v, (list, tuple)) else v)
                for k, v in PARAMETERS.items()}
    missing = {k for k in declared if k.lower() not in registry}
    if missing:
        raise InstinctManifestError(
            f"fixed parameter(s) {sorted(missing)} are not represented in the manifest; a "
            "parameter that is not declared cannot be audited or hashed")
    for name, value in declared.items():
        if registry[name.lower()] != value:
            raise InstinctManifestError(
                f"parameter {name} is {value!r} in code and {registry[name.lower()]!r} "
                "in the manifest")

    for rule in RULES:
        for pname in rule["parameters"]:
            if pname not in PARAMETERS:
                raise InstinctManifestError(
                    f"rule {rule['name']!r} names parameter {pname!r}, which is not in the "
                    "parameter registry")

    if INSTINCT_MANIFEST["uses_global_state"] is not False:
        raise InstinctManifestError("uses_global_state must be False")
    if INSTINCT_VERSION == "0.1" or POLICY_SOURCE.startswith("instinct.random_walk"):
        raise InstinctManifestError(
            "the v0.2 survival ROM may not reuse the v0.1 identity or policy source")
    if not FORFEITED_EMERGENCE_CLAIMS:
        raise InstinctManifestError(
            "preinstalling a disposition forfeits an emergence claim; the list may not be "
            "empty")

    return {"version": INSTINCT_VERSION, "policy_source": POLICY_SOURCE,
            "manifest_sha256": manifest_hash(),
            "n_rules": len(RULES), "n_parameters": len(PARAMETERS),
            "local_inputs": list(LOCAL_INPUTS), "uses_global_state": False}


#: Runs at import, under ``python -O`` as well, because it raises rather than asserts.
VALIDATION: Dict[str, Any] = validate()


__all__ = [
    "INSTINCT_VERSION", "POLICY_SOURCE", "PRIMARY_PRIORITY",
    "MODE_EXPLORE", "MODE_APPROACH", "MODE_AVOID", "MODE_PERSIST", "ARBITRATION_ORDER",
    "LOCAL_INPUTS", "PARAMETERS", "EXCLUDED_INFORMATION", "FORFEITED_EMERGENCE_CLAIMS",
    "InstinctError", "InstinctInputError", "InstinctManifestError", "InstinctAuthorityError",
    "InstinctState", "new_state", "Segment", "InstinctDecision",
    "eye_bearings", "merged_horizon", "segment_horizon", "read_local_field",
    "persist_horizon", "decide", "assert_executed",
    "RULES", "INSTINCT_MANIFEST", "canonical_manifest_json", "manifest_hash",
    "declared_parameter_constants", "validate", "VALIDATION",
]
