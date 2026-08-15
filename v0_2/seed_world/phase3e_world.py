"""The Phase 3-E world: one continuous stream in which motion switches on exactly once.

Phase 3-D compared two *branches* of the same stream — one with a frozen object, one with a
moving object — and evaluated a frozen predictor on both. Phase 3-E does something different
and simpler: it runs **one** stream in which the same object is present the whole time, held
still for the first :data:`phase3e_config.STATIC_TRANSITIONS` transitions and then released
into autonomous motion. Motion onset is the only environmental intervention; the agent's
stochastic policy, the reset schedule and the collision solver all continue unchanged across
it.

:class:`MotionOnsetDynamics` is the whole mechanism, and it keeps every property the Phase
3-D dynamics interface guarantees:

* ``advance`` takes an :class:`~seed_world.phase3d_dynamics.ObjectState` and nothing else —
  there is no channel through which an action, a pose, a percept or a residual could arrive;
* ``advance`` consumes no randomness at all: the object's position, direction and speed are
  drawn once, from the ``world`` domain, at initialization;
* the object stays out of the collision world, so it can never push, block, or deflect the
  agent — it exists only for the eyes.

The onset is a function of ``state.step`` alone, which is what keeps the whole trajectory a
pure function of the initial state and therefore reconstructible from the manifest.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

from seed_world import phase3d_config as p3d
from seed_world import phase3d_dynamics as DYN
from seed_world import phase3d_layouts as PL
from seed_world import phase3d_resets as RS
from seed_world import phase3d_rollout as RO
from seed_world import phase3e_config as cfg
from seed_world.geometry import Polygon, World
from seed_world.morphology import PRIMARY_MORPHOLOGY
from seed_world.online_arms import V02BinocularArm
from seed_world.provenance import round_field, sha256_of

#: The single branch label Phase 3-E rolls under. The object genuinely moves inside the
#: stream, so the moving label is the honest one; Phase 3-E has no paired counterfactual.
BRANCH: str = p3d.BRANCH_MOVING


class Phase3EWorldError(RuntimeError):
    """A Phase 3-E world invariant broke. Always a defect, never a result."""


# ---------------------------------------------------------------------------
# The one dynamics law.
# ---------------------------------------------------------------------------

class MotionOnsetDynamics(DYN.AutonomousDynamics):
    """A source law that is switched off until ``onset_step``, then switched on forever.

    Before the onset the object holds its drawn position exactly — its velocity is *retained*
    in the state rather than zeroed, so the released trajectory is the one the world RNG drew
    and nothing about the moving phase depends on how long the static phase lasted. After the
    onset every update delegates to the source law.

    The switch reads ``state.step`` and nothing else. It cannot see the agent, its action, its
    percept, or any residual — the same structural guarantee the Phase 3-D interface makes.
    """

    def __init__(self, source: DYN.AutonomousDynamics, onset_step: int):
        if int(onset_step) < 0:
            raise Phase3EWorldError(f"negative motion onset step {onset_step}")
        self.source = source
        self.onset_step = int(onset_step)
        self.law_id = cfg.OBJECT_MOTION_LAW
        self.n_objects = source.n_objects

    # -- interface --------------------------------------------------------------

    def initialize(self, world: World, rng: np.random.Generator) -> Tuple[DYN.ObjectState, ...]:
        return self.source.initialize(world, rng)

    def bind_arena(self, world: World) -> None:
        self.source.bind_arena(world)

    def advance(self, state: DYN.ObjectState) -> DYN.ObjectState:
        """One update: the identity on position before the onset, the source law after it."""
        if int(state.step) < self.onset_step:
            return replace(state, step=state.step + 1)
        return self.source.advance(state)

    def polygon(self, state: DYN.ObjectState) -> Polygon:
        return self.source.polygon(state)

    def motion_active(self, step: int) -> bool:
        """Whether the autonomous law is live at simulation ``step``."""
        return int(step) >= self.onset_step

    def manifest_content(self) -> Dict[str, Any]:
        content = dict(self.source.manifest_content())
        content["motion_onset"] = {
            "onset_step": self.onset_step,
            "before_onset": ("the object holds its drawn position exactly; only the step "
                             "counter advances. Its velocity is retained in the state, so the "
                             "released trajectory does not depend on the static phase length"),
            "after_onset": f"the {self.source.law_id} law, unmodified",
            "switch_reads": "state.step only",
            "switch_reads_agent_state": False,
            "is_the_only_environmental_intervention": True,
        }
        content["derived_from"] = self.source.law_id
        return content


def build_dynamics_factory(*, radius: float, speed: float,
                           onset_step: int = cfg.MOTION_ONSET_STEP,
                           arena_inset: float = cfg.OBJECT_ARENA_INSET
                           ) -> Callable[[], MotionOnsetDynamics]:
    """A factory producing a fresh dynamics instance per stream (no shared mutable state)."""
    def make() -> MotionOnsetDynamics:
        source = DYN.ConstantVelocityReflecting(
            shape=DYN.ConstantVelocityReflecting.SHAPE_CIRCLE, radius=float(radius),
            speed_min=float(speed), speed_max=float(speed), arena_inset=float(arena_inset))
        return MotionOnsetDynamics(source, onset_step=int(onset_step))
    return make


# ---------------------------------------------------------------------------
# Layout selection — discovery and validation only, sealed splits refused by name.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class LayoutSelection:
    """The layouts one Phase 3-E run opens, with their roles preserved."""

    layout_ids: Tuple[str, ...]
    splits: Tuple[str, ...]

    def record(self) -> Dict[str, Any]:
        return {
            "layout_ids": list(self.layout_ids),
            "splits": list(self.splits),
            "by_split": {s: [l for l, sp in zip(self.layout_ids, self.splits) if sp == s]
                         for s in sorted(set(self.splits))},
            "openable_splits": list(cfg.OPENABLE_SPLITS),
            "confirmatory_opened": False,
            "calibration_opened": False,
            "selection_rule": ("the first N layouts of each role in bank order; the order is "
                               "a property of the committed split assignment and of nothing "
                               "this phase measured"),
        }


def select_layouts(bank: Sequence[PL.Phase3DLayout], *,
                   n_discovery: int = cfg.N_DISCOVERY_LAYOUTS,
                   n_validation: int = cfg.N_VALIDATION_LAYOUTS) -> LayoutSelection:
    """Pick the run's layouts from the openable roles only.

    Discovery first, then validation, each in bank order. Nothing here consults a percept, a
    latent, a residual or a model output, and :func:`phase3d_layouts.open_layout` refuses a
    sealed layout independently of this function.
    """
    ids: List[str] = []
    splits: List[str] = []
    for split, n in ((p3d.SPLIT_DISCOVERY, int(n_discovery)),
                     (p3d.SPLIT_VALIDATION, int(n_validation))):
        if split not in cfg.OPENABLE_SPLITS:
            raise PL.SplitError(f"{split!r} is not openable in Phase 3-E")
        chosen = PL.split_layout_ids(bank, split)[:n]
        if len(chosen) < n:
            raise PL.SplitError(
                f"the {split!r} split holds {len(chosen)} layouts, fewer than the {n} "
                "requested")
        ids.extend(chosen)
        splits.extend([split] * len(chosen))
    return LayoutSelection(layout_ids=tuple(ids), splits=tuple(splits))


def open_phase3e_layout(bank: Sequence[PL.Phase3DLayout], lid: str) -> PL.Phase3DLayout:
    """Open one layout through the Phase 3-D firewall, narrowed to Phase 3-E's roles."""
    return PL.open_layout(bank, lid, allowed_splits=cfg.OPENABLE_SPLITS)


# ---------------------------------------------------------------------------
# One exposure stream.
# ---------------------------------------------------------------------------

@dataclass
class AccommodationStream:
    """One rolled and encoded exposure stream, shared by every checkpoint block.

    The ``policy``, ``reset`` and ``world`` RNG domains are all block-independent, so one
    stream serves all five checkpoints: rollout and encoding are paid once, and only the
    predictor loop repeats. That is also what makes checkpoint-to-checkpoint variation
    attributable to the checkpoint rather than to its sample.
    """

    layout_id: str
    split: str
    stream_id: int
    rollout: RO.StreamRollout
    batch: RO.ModelBatch
    annotations: List[Dict[str, Any]]
    onset_step: int

    def __len__(self) -> int:
        return len(self.rollout.transitions)

    @property
    def stream_key(self) -> str:
        return f"{self.layout_id}/stream-{self.stream_id}"

    def identity(self) -> Dict[str, Any]:
        return {"layout_id": self.layout_id, "split": self.split,
                "stream_id": int(self.stream_id), "stream_key": self.stream_key,
                "n_transitions": len(self), "motion_onset_step": int(self.onset_step),
                "pair_id_set_sha256": sha256_of([t.pair_id
                                                 for t in self.rollout.transitions])}


def annotate_stream(rollout: RO.StreamRollout, *, onset_step: int,
                    reset_policy: RS.ResetPolicy,
                    morphology=None) -> List[Dict[str, Any]]:
    """God's-eye per-transition annotations. Sidecar only; never a predictor input.

    ``post_reset`` matters for reading the residual series: a reset teleports the agent, so
    the transition immediately after one carries a large perceptual jump that has nothing to
    do with the object. Every window statistic is therefore reported twice — as measured, and
    with post-reset transitions removed.

    ``encoded_aperture_change`` matters more. The frozen encoder sees only the middle 25% of
    each eye's field of view (see :func:`phase3e_sensory.encoded_aperture`), so a world change
    outside that window changes the rendered strip and *cannot* change the latent the
    predictor consumes. This flag says, per transition and by raycasting alone, whether the
    object's own motion altered a ray reading the encoder actually receives. It is what turns
    "the perceptual-change link is only partially established" from a caveat into a partition
    of the residual series.
    """
    from seed_world import phase3e_sensory as SG          # local: keeps the guard leaf-level
    from seed_world.binocular import sample_binocular
    from seed_world.pose import BodyPose

    morph = morphology or PRIMARY_MORPHOLOGY
    retained = SG.retained_ray_mask(morph)
    worlds = rollout.worlds

    rows: List[Dict[str, Any]] = []
    for tr in rollout.transitions:
        o_t, o_t1 = tr.object_state_t, tr.object_state_t1
        moved = round_field(float(np.hypot(float(o_t1["x"]) - float(o_t["x"]),
                                           float(o_t1["y"]) - float(o_t["y"]))))
        view = BodyPose(x=tr.pose_t1[0], y=tr.pose_t1[1], heading=tr.pose_t1[2])
        before = sample_binocular(worlds.perception_world(rollout.branch, tr.timestep),
                                  view, morph)
        after = sample_binocular(worlds.perception_world(rollout.branch, tr.timestep + 1),
                                 view, morph)
        in_aperture = bool(
            (np.asarray(before.left.distances)[retained]
             != np.asarray(after.left.distances)[retained]).any()
            or (np.asarray(before.right.distances)[retained]
                != np.asarray(after.right.distances)[retained]).any())
        rows.append({
            "encoded_aperture_change": in_aperture,
            "pair_id": tr.pair_id,
            "transition_id": tr.transition_id,
            "layout_id": tr.layout_id,
            "stream_id": tr.stream_id,
            "timestep": tr.timestep,
            "episode_index": tr.episode_index,
            "motion_active": bool(tr.timestep >= int(onset_step)),
            "post_reset": bool(reset_policy.is_reset_step(tr.timestep)),
            "collision": bool(tr.collision),
            "sliding": bool(tr.sliding),
            "object_world_displacement": moved,
            "realized_translation": round_field(tr.realized_translation),
        })
    return rows


def build_stream(layout: PL.Phase3DLayout, *, stream_id: int, encoder,
                 dynamics_factory: Callable[[], MotionOnsetDynamics],
                 n_transitions: int = cfg.TRANSITIONS_PER_STREAM,
                 onset_step: int = cfg.MOTION_ONSET_STEP,
                 reset_interval: int = cfg.RESET_INTERVAL,
                 arm: Optional[V02BinocularArm] = None) -> AccommodationStream:
    """Roll and encode one continuous exposure stream.

    The agent is advanced against the **collision** world (which excludes the object) and the
    eyes sample the **perception** world (which includes it) — the Phase 3-D asymmetry,
    reused verbatim. Encoding uses the canonical per-image path, not the batch path.
    """
    arm = arm or V02BinocularArm()
    policy = RS.ResetPolicy(policy=RS.POLICY_PERIODIC, interval=int(reset_interval))
    rollout = RO.roll_stream(layout=layout, split=layout.split, stream_id=int(stream_id),
                             branch=BRANCH, n_transitions=int(n_transitions),
                             reset_policy=policy, dynamics_factory=dynamics_factory, arm=arm)
    batch = RO.encode_rollout(rollout, encoder, arm=arm, allow_batch=False)
    if len(batch) != int(n_transitions):
        raise Phase3EWorldError(
            f"encoded {len(batch)} transitions, expected {n_transitions}")

    annotations = annotate_stream(rollout, onset_step=onset_step, reset_policy=policy,
                                  morphology=arm.morphology)
    _assert_onset_semantics(annotations, onset_step=int(onset_step))
    return AccommodationStream(layout_id=layout.layout_id, split=layout.split,
                               stream_id=int(stream_id), rollout=rollout, batch=batch,
                               annotations=annotations, onset_step=int(onset_step))


def _assert_onset_semantics(annotations: Sequence[Dict[str, Any]], *, onset_step: int) -> None:
    """Assert the object is genuinely still before the onset and genuinely moving after it.

    Measured from the recorded object states, not asserted from the configuration — a law
    that silently failed to switch on would otherwise produce a whole run of null results
    that looked like a scientific finding.
    """
    before = [r for r in annotations if r["timestep"] < onset_step]
    after = [r for r in annotations if r["timestep"] >= onset_step]
    moved_before = [r for r in before if r["object_world_displacement"] > 0.0]
    if moved_before:
        raise Phase3EWorldError(
            f"the object moved during the static phase at timesteps "
            f"{[r['timestep'] for r in moved_before][:5]}; motion onset is the only "
            "environmental intervention")
    still_after = [r for r in after if r["object_world_displacement"] <= 0.0]
    if after and still_after:
        raise Phase3EWorldError(
            f"the object did not move at {len(still_after)} moving-phase transitions "
            f"(first at timestep {still_after[0]['timestep']}); the autonomous law failed to "
            "switch on")


def onset_report(annotations: Sequence[Dict[str, Any]], *, onset_step: int) -> Dict[str, Any]:
    """A small, checkable statement that the intervention happened where it was supposed to."""
    before = [r for r in annotations if r["timestep"] < onset_step]
    after = [r for r in annotations if r["timestep"] >= onset_step]
    disp = [r["object_world_displacement"] for r in after]
    return {
        "motion_onset_step": int(onset_step),
        "n_static_transitions": len(before),
        "n_moving_transitions": len(after),
        "object_displacement_before_onset_max": (max(r["object_world_displacement"]
                                                     for r in before) if before else 0.0),
        "object_displacement_after_onset_min": round_field(min(disp)) if disp else None,
        "object_displacement_after_onset_median": (round_field(float(np.median(disp)))
                                                   if disp else None),
        "n_post_reset_transitions": sum(1 for r in annotations if r["post_reset"]),
        "n_collision_transitions": sum(1 for r in annotations if r["collision"]),
        "n_moving_transitions_reaching_the_encoded_aperture": sum(
            1 for r in after if r["encoded_aperture_change"]),
        "encoded_aperture_change_rate_moving": (
            round_field(sum(1 for r in after if r["encoded_aperture_change"]) / len(after))
            if after else None),
        "only_environmental_intervention": "motion onset",
    }


__all__ = [
    "BRANCH", "Phase3EWorldError", "MotionOnsetDynamics", "build_dynamics_factory",
    "LayoutSelection", "select_layouts", "open_phase3e_layout", "AccommodationStream",
    "annotate_stream", "build_stream", "onset_report",
]
