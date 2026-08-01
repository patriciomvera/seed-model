"""Persistent online trajectory streams for the bridge experiment (protocol §7, §8, §9).

A **stream** is one agent walking one layout, forever, inside one run. Its world, pose,
heading, RNG, timestep, cumulative counters, and cached latent all persist across optimizer
updates; nothing is regenerated and nothing is replayed.

The formal design (protocol §8.3, §18-B): **256 persistent training streams**, exactly **8
per training layout** over **32 training layouts**, one fresh sequential transition per
stream per optimizer update, batch size 256, **no replay buffer**, **no sampling from past
transitions**, and **no scheduled resets**. Collisions do not terminate a stream.

**Why the two arms stay paired.** Every seed that produces movement is arm-independent
(``online_seeds`` §9.4): the same ``(replicate, layout_id, stream_id)`` yields the same
initial pose and the same attempted-command RNG for both bodies. The two arms therefore
generate bit-identical attempted ``(turn, forward)`` sequences, and — because rotation is
never blocked in either package (protocol §7.4) — bit-identical heading sequences. Only the
*realized position* diverges, which is the measured consequence of morphology the experiment
exists to observe.

**Freshness.** A transition is fresh because its identity has not appeared before in this
run, not because it was recomputed. Both the paired-command identity and the arm-specific
realized identity are recorded, and the exposure accountant rejects a repeat of either.

**Latent caching is exact.** ``z_(t+1)`` at update *k* is the same world, pose, morphology,
and frozen pipeline as ``z_t`` at update *k+1*, so reusing it is not an approximation. The
runner verifies this against uncached encoding before it relies on it.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from seed_world import online_arms as A
from seed_world import online_config as cfg
from seed_world import online_layouts as OL
from seed_world import online_seeds as S
from seed_world.geometry import World
from seed_world.policy import random_walk_action
from seed_world.provenance import round_field

#: Namespaces keep training and validation identities in disjoint spaces.
NS_TRAINING: str = "training"
NS_VALIDATION: str = "validation"

_POSE_MAX_TRIES: int = 5000


# ---------------------------------------------------------------------------
# Stream specification (arm-independent by construction).
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class StreamSpec:
    """The arm-independent identity of one stream: who walks where, with which seeds."""

    stream_id: int
    layout_id: str
    role: str
    namespace: str
    replicate: Optional[int]
    policy_seed: int
    pose_seed: int

    def as_record(self) -> Dict[str, Any]:
        return {"stream_id": self.stream_id, "layout_id": self.layout_id, "role": self.role,
                "namespace": self.namespace, "replicate": self.replicate,
                "policy_seed": self.policy_seed, "pose_seed": self.pose_seed}


def training_stream_specs(train_layout_ids: Sequence[str], replicate: int, *,
                          streams_per_layout: int = cfg.FORMAL_STREAMS_PER_TRAIN_LAYOUT
                          ) -> List[StreamSpec]:
    """``len(train_layout_ids) * streams_per_layout`` specs, balanced by construction."""
    specs: List[StreamSpec] = []
    sid = 0
    for lid in train_layout_ids:
        for k in range(streams_per_layout):
            specs.append(StreamSpec(
                stream_id=sid, layout_id=lid, role=cfg.ROLE_TRAIN, namespace=NS_TRAINING,
                replicate=int(replicate),
                policy_seed=S.derive_seed(S.ROLE_TRAINING_POLICY, replicate=replicate,
                                          layout_id=lid, stream_id=k),
                pose_seed=S.derive_seed(S.ROLE_INITIAL_POSE, replicate=replicate,
                                        layout_id=lid, stream_id=k)))
            sid += 1
    return specs


def validation_stream_specs(validation_layout_ids: Sequence[str], *,
                            streams_per_layout: int = cfg.VAL_STREAMS_PER_LAYOUT
                            ) -> List[StreamSpec]:
    """Validation specs — deliberately independent of the replicate (protocol §10.1)."""
    specs: List[StreamSpec] = []
    sid = 0
    for lid in validation_layout_ids:
        for k in range(streams_per_layout):
            specs.append(StreamSpec(
                stream_id=sid, layout_id=lid, role=cfg.ROLE_VALIDATION,
                namespace=NS_VALIDATION, replicate=None,
                policy_seed=S.derive_seed(S.ROLE_VALIDATION_POLICY, layout_id=lid,
                                          stream_id=k),
                pose_seed=S.derive_seed(S.ROLE_INITIAL_POSE, layout_id=lid, stream_id=k,
                                        extra="validation")))
            sid += 1
    return specs


# ---------------------------------------------------------------------------
# Jointly valid initial poses (protocol §9.3).
# ---------------------------------------------------------------------------

def sample_initial_pose(world: World, pose_seed: int, *,
                        radius: float = OL.BODY_RADIUS) -> Tuple[float, float, float, int]:
    """Deterministically sample a start valid for BOTH bodies.

    The disc-valid set is the intersection of the two bodies' valid sets (the point body is
    valid wherever it is inside the world and outside every object), so validating the disc
    is exactly the joint condition. Arm-independent: no morphology of a specific arm enters.

    Returns ``(x, y, heading, n_proposals)``; the proposal count feeds the recorded
    initial-state restriction.
    """
    from seed_world import collision as C
    rng = np.random.default_rng(pose_seed)
    lo_x, hi_x = radius, world.width - radius
    lo_y, hi_y = radius, world.height - radius
    for attempt in range(1, _POSE_MAX_TRIES + 1):
        x = float(rng.uniform(lo_x, hi_x))
        y = float(rng.uniform(lo_y, hi_y))
        if C.is_valid_center(world, x, y, radius):
            h = float(rng.uniform(0.0, 2.0 * math.pi))
            return (x, y, h, attempt)
    raise RuntimeError("no jointly valid initial pose found; layout generation conflict")


def initial_state_restriction(world: World, *, radius: float = OL.BODY_RADIUS,
                              n_probe: int = 4000, seed: int = 0) -> Dict[str, Any]:
    """The recorded restriction of the initial-state distribution for one layout (§9.3)."""
    from seed_world import collision as C
    rng = np.random.default_rng(seed)
    xs = rng.uniform(radius, world.width - radius, size=n_probe)
    ys = rng.uniform(radius, world.height - radius, size=n_probe)
    ok = sum(1 for x, y in zip(xs, ys) if C.is_valid_center(world, float(x), float(y), radius))
    return {"n_probe": int(n_probe), "n_accepted": int(ok),
            "accepted_fraction": round(ok / n_probe, 6),
            "excluded_band": round_field(radius + C.CONTACT_EPS),
            "note": ("both arms are restricted identically; the v0.1-derived arm is thereby "
                     "denied the near-surface band historical v0.1 could occupy (§9.3)")}


# ---------------------------------------------------------------------------
# Per-stream live state (one arm's copy).
# ---------------------------------------------------------------------------

@dataclass
class StreamState:
    """Live state of one stream for one arm. Persists across optimizer updates."""

    spec: StreamSpec
    world: World
    renderer: Any
    x: float
    y: float
    heading: float
    rng: np.random.Generator
    timestep: int = 0
    z: Optional[np.ndarray] = None            # cached latent at the CURRENT pose
    cum_attempted: float = 0.0
    cum_realized: float = 0.0
    collisions: int = 0
    slides: int = 0
    start_pose: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    n_pose_proposals: int = 0


@dataclass
class Batch:
    """One optimizer update's worth of transitions, plus its god's-eye sidecar.

    ``z_t``/``action``/``z_t1`` are the ONLY model-facing arrays. ``diagnostics`` is the
    sidecar: it is written to a separate file and is never handed to the predictor or to the
    command generator.
    """

    z_t: np.ndarray
    action: np.ndarray
    z_t1: np.ndarray
    diagnostics: List[Dict[str, Any]] = field(default_factory=list)

    def __len__(self) -> int:
        return int(self.z_t.shape[0])


# ---------------------------------------------------------------------------
# The stream bank.
# ---------------------------------------------------------------------------

class StreamBank:
    """A bank of persistent streams for ONE arm.

    Construction encodes each stream's initial pose once. Every subsequent
    :meth:`step` advances every stream by exactly one transition and reuses the cached
    latent as the new ``z_t`` — the exact identity that makes caching sound.
    """

    def __init__(self, arm: A.OnlineArm, specs: Sequence[StreamSpec],
                 bank: Sequence[OL.OnlineLayout], encoder, *,
                 allow_batch_encoding: bool = True, encode_chunk: int = 128):
        self.arm = arm
        self.encoder = encoder
        self.allow_batch_encoding = bool(allow_batch_encoding)
        self.encode_chunk = int(encode_chunk)
        self._layouts = {s.layout_id: s for s in bank}
        self.streams: List[StreamState] = []

        worlds: Dict[str, World] = {}
        renderers: Dict[str, Any] = {}
        strips: List[np.ndarray] = []
        per_stream_counts: List[int] = []

        for spec in specs:
            layout = OL.open_layout(list(bank), spec.layout_id)   # refuses sealed layouts
            if spec.layout_id not in worlds:
                worlds[spec.layout_id] = layout.world
                renderers[spec.layout_id] = A.renderer_for(layout.world)
            world = worlds[spec.layout_id]
            x, y, h, tries = sample_initial_pose(world, spec.pose_seed)
            if not arm.is_valid_pose(world, x, y):
                raise RuntimeError(
                    f"initial pose invalid for {arm.arm_id} on {spec.layout_id}: ({x}, {y})")
            st = StreamState(spec=spec, world=world, renderer=renderers[spec.layout_id],
                             x=x, y=y, heading=h,
                             rng=np.random.default_rng(spec.policy_seed),
                             start_pose=(x, y, h), n_pose_proposals=tries)
            self.streams.append(st)
            s = arm.strips(world, st.renderer, x, y, h)
            strips.extend(s)
            per_stream_counts.append(len(s))

        encoded = A.encode_many(self.encoder, strips, chunk=self.encode_chunk,
                                allow_batch=self.allow_batch_encoding)
        pos = 0
        for st, k in zip(self.streams, per_stream_counts):
            st.z = arm.assemble_latent(encoded[pos:pos + k])
            pos += k

    # -- properties ---------------------------------------------------------------

    def __len__(self) -> int:
        return len(self.streams)

    @property
    def timestep(self) -> int:
        return self.streams[0].timestep if self.streams else 0

    def layout_stream_counts(self) -> Dict[str, int]:
        counts: Dict[str, int] = {}
        for st in self.streams:
            counts[st.spec.layout_id] = counts.get(st.spec.layout_id, 0) + 1
        return counts

    # -- the one advance ----------------------------------------------------------

    def step(self) -> Batch:
        """Advance every stream by exactly one fresh sequential transition."""
        arm = self.arm
        n = len(self.streams)
        z_t = np.empty((n, arm.latent_dim), dtype=np.float32)
        actions = np.empty((n, 2), dtype=np.float64)
        strips: List[np.ndarray] = []
        counts: List[int] = []
        pending: List[Dict[str, Any]] = []

        for i, st in enumerate(self.streams):
            # 1. the exogenous attempted command — RNG only, no pose/percept/collision.
            turn, forward = random_walk_action(st.rng)
            actions[i] = (turn, forward)
            z_t[i] = st.z                                   # cached: exact, not approximate
            pose_t = (st.x, st.y, st.heading)

            # 2. realize it with THIS arm's own movement semantics.
            realized = arm.step_body(st.world, st.x, st.y, st.heading, turn, forward)
            nx, ny, nh = realized.pose
            if not arm.is_valid_realized_pose(st.world, nx, ny):
                raise RuntimeError(
                    f"invalid realized pose for {arm.arm_id} on {st.spec.layout_id} "
                    f"stream {st.spec.stream_id} timestep {st.timestep}: ({nx}, {ny})")

            paired = A.paired_command_id(replicate=st.spec.replicate,
                                         layout_id=st.spec.layout_id,
                                         stream_id=st.spec.stream_id, timestep=st.timestep,
                                         turn=turn, forward=forward,
                                         namespace=st.spec.namespace)
            realized_id = A.realized_transition_id(arm_id=arm.arm_id, paired_id=paired,
                                                   pose_t=pose_t, pose_t1=realized.pose)
            pending.append({
                "arm": arm.arm_id,
                "layout_id": st.spec.layout_id,
                "layout_role": st.spec.role,
                "namespace": st.spec.namespace,
                "replicate": st.spec.replicate,
                "stream_id": st.spec.stream_id,
                "stream_timestep": st.timestep,
                "paired_command_id": paired,
                "realized_transition_id": realized_id,
                "attempted_turn": float(turn),
                "attempted_forward": float(forward),
                "attempted_translation": float(forward),
                "attempted_rotation": float(turn),
                "realized_translation": float(realized.realized_translation),
                "realized_rotation": float(realized.realized_rotation),
                "collision": bool(realized.collision),
                "sliding": bool(realized.sliding),
                "pose_t": [float(v) for v in pose_t],
                "pose_t1": [float(v) for v in realized.pose],
                "heading_t": float(pose_t[2]),
                "heading_t1": float(realized.pose[2]),
            })

            # 3. perception at the new pose.
            s = arm.strips(st.world, st.renderer, nx, ny, nh)
            strips.extend(s)
            counts.append(len(s))

            # 4. advance the persistent state exactly once.
            st.x, st.y, st.heading = nx, ny, nh
            st.timestep += 1
            st.cum_attempted += abs(float(forward))
            st.cum_realized += float(realized.realized_translation)
            st.collisions += int(bool(realized.collision))
            st.slides += int(bool(realized.sliding))

        encoded = A.encode_many(self.encoder, strips, chunk=self.encode_chunk,
                                allow_batch=self.allow_batch_encoding)
        z_t1 = np.empty((n, arm.latent_dim), dtype=np.float32)
        pos = 0
        for i, (st, k) in enumerate(zip(self.streams, counts)):
            z_t1[i] = arm.assemble_latent(encoded[pos:pos + k])
            pos += k
            st.z = z_t1[i]                              # becomes the next z_t, exactly
            pending[i]["cumulative_attempted_distance"] = float(st.cum_attempted)
            pending[i]["cumulative_realized_distance"] = float(st.cum_realized)

        if not (np.isfinite(z_t).all() and np.isfinite(z_t1).all()):
            raise RuntimeError(f"non-finite latent produced by {arm.arm_id}")
        return Batch(z_t=z_t, action=actions, z_t1=z_t1, diagnostics=pending)

    # -- reporting ----------------------------------------------------------------

    def movement_summary(self) -> Dict[str, Any]:
        """Realized movement exposure for this arm — a measured outcome of morphology."""
        return {
            "arm": self.arm.arm_id,
            "n_streams": len(self.streams),
            "timesteps_per_stream": self.timestep,
            "attempted_distance_total": float(sum(s.cum_attempted for s in self.streams)),
            "realized_distance_total": float(sum(s.cum_realized for s in self.streams)),
            "collisions": int(sum(s.collisions for s in self.streams)),
            "slides": int(sum(s.slides for s in self.streams)),
            "reset_policy": cfg.RESET_POLICY,
            "resets_performed": 0,
        }

    def stream_records(self) -> List[Dict[str, Any]]:
        return [{**s.spec.as_record(),
                 "start_pose": [round_field(v) for v in s.start_pose],
                 "n_pose_proposals": s.n_pose_proposals,
                 "timestep": s.timestep,
                 "cumulative_attempted_distance": round_field(s.cum_attempted),
                 "cumulative_realized_distance": round_field(s.cum_realized),
                 "collisions": s.collisions, "slides": s.slides}
                for s in self.streams]


def first_divergence_steps(diag_a: Sequence[Sequence[Dict[str, Any]]],
                           diag_b: Sequence[Sequence[Dict[str, Any]]],
                           *, tol: float = 0.0) -> Dict[int, Optional[int]]:
    """Per stream, the first timestep at which realized positions differ.

    Secondary diagnostic only (protocol §12.4). ``None`` means the two bodies stayed
    together for the whole observed window.
    """
    out: Dict[int, Optional[int]] = {}
    for step_a, step_b in zip(diag_a, diag_b):
        for da, db in zip(step_a, step_b):
            sid = int(da["stream_id"])
            if out.get(sid) is not None:
                continue
            dx = abs(da["pose_t1"][0] - db["pose_t1"][0])
            dy = abs(da["pose_t1"][1] - db["pose_t1"][1])
            if max(dx, dy) > tol:
                out.setdefault(sid, int(da["stream_timestep"]))
            else:
                out.setdefault(sid, None)
    return out


__all__ = [
    "NS_TRAINING", "NS_VALIDATION", "StreamSpec",
    "training_stream_specs", "validation_stream_specs",
    "sample_initial_pose", "initial_state_restriction",
    "StreamState", "Batch", "StreamBank", "first_divergence_steps",
]
