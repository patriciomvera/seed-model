"""Arm adapters for the online random-walk bridge (protocol §6, §12).

The common orchestration layer owns seeds, layouts, stream identities, exogenous commands,
exposure accounting, validation scheduling, artifacts, selection records, and figures. This
module owns the part that must stay **package-specific**, and only that part:

* the body and its pose validity;
* movement realization, collision, and sliding;
* perception generation;
* encoder input and latent targets;
* the action representation;
* the predictor;
* the training loss;
* the evaluation baselines and metrics.

**Scientific differences between the arms are never normalized away.** Arm A is a point body
with a 100 deg / 64-ray monocular sensor and a 384-d latent target; Arm B is a disc of radius
``0.5D`` with two 120 deg / 77-ray eyes and a 768-d ordered latent target. They share exactly
three things, all of which are authoritative for both: the frozen ``HorizonRenderer``, the
frozen DINOv2-small encoder, and the frozen ``(turn, forward)`` action support.

Nothing here re-implements numerics that already exist. The predictor, action normalization,
distances, PSS/ADI, deterministic action shuffle, and checkpoint selection all come from
``stage_b_model`` (itself a verbatim port of executable v0.1); disc collision comes from
``collision``; binocular sampling from ``binocular``; rendering from ``render``.

Arm A's point movement is the one thing with no v0.2 equivalent, so
:func:`point_slide_move` reproduces ``experiment/seed_world/world.py:slide_move`` exactly —
advance to ``dist - eps``, project the residual onto the hit edge's **tangent**, at most
``_MAX_SLIDE_ITERS`` iterations, ``clearance = 1e-6``. Note this is a *different response
law* from ``collision.swept_disc_move``, which removes the into-surface **normal** component
against a radius-``R`` capsule. The two are not merged: that difference is the experiment.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import torch

from seed_world import collision as C
from seed_world import online_config as ocfg
from seed_world import stage_b_config as sbcfg
from seed_world import stage_b_model as M
from seed_world.binocular import sample_binocular
from seed_world.geometry import World, nearest_surface_hit
from seed_world.morphology import MorphologyConfig, PRIMARY_MORPHOLOGY
from seed_world.pipeline import renderer_for_world
from seed_world.pose import BodyPose
from seed_world.provenance import round_field, sha256_of
from seed_world.render import HorizonRenderer

# Single-sourced numerics: reuse the ported v0.1 float64 cosine/MSE rather than restating it.
_cos_dist_np = M._cos_dist_np          # noqa: SLF001 — deliberate single source of truth
_mse_np = M._mse_np                    # noqa: SLF001

# ---------------------------------------------------------------------------
# Arm A body: the v0.1 point agent (experiment/seed_world/world.py).
# ---------------------------------------------------------------------------

#: v0.1 ``world._CONTACT_EPS`` — a numerical guard, NOT a body radius.
POINT_CONTACT_EPS: float = 1.0e-6
#: v0.1 ``world._MAX_SLIDE_ITERS``.
POINT_MAX_SLIDE_ITERS: int = 8
#: v0.1 ``world._EPS``.
_EPS: float = 1.0e-12

#: v0.1 ``world.DEFAULT_FOV_DEG`` / ``DEFAULT_N_RAYS`` / ``DEFAULT_MAX_RANGE``.
V01_FOV_DEG: float = 100.0
V01_N_RAYS: int = 64
V01_MAX_RANGE: float = 1.0e3
#: v0.1 ``predictor_config.LATENT_DIM``.
V01_LATENT_DIM: int = 384
#: The v0.1 model's parameter count at that latent width — asserted, never assumed.
V01_PARAMETER_COUNT: int = 676_352
#: The v0.2 primary binocular model's parameter count (Stage B manifest).
V02_PARAMETER_COUNT: int = 1_069_952


def v01_ray_offsets(n_rays: int = V01_N_RAYS, fov_deg: float = V01_FOV_DEG) -> np.ndarray:
    """Bin-center ray offsets, right/CW -> left/CCW — v0.1 ``Sensor.ray_offsets``."""
    fov = math.radians(fov_deg)
    i = np.arange(n_rays, dtype=float)
    return -fov / 2.0 + (i + 0.5) * (fov / n_rays)


def point_slide_move(world: World, x: float, y: float, mx: float, my: float, *,
                     clearance: float = POINT_CONTACT_EPS,
                     max_iters: int = POINT_MAX_SLIDE_ITERS) -> Tuple[float, float, bool, bool]:
    """Move a POINT by ``(mx, my)``, colliding and sliding — v0.1 ``world.slide_move``.

    Returns ``(x, y, collided, slid)``. The two flags are god's-eye diagnostics recorded in
    the sidecar; they never reach the predictor or the command generator.
    """
    eps = max(float(clearance), POINT_CONTACT_EPS)
    seg = world.segment_array()
    px, py = float(x), float(y)
    rx, ry = float(mx), float(my)
    collided = False
    slid = False

    for _ in range(max_iters):
        rlen = math.hypot(rx, ry)
        if rlen <= _EPS:
            break
        dx, dy = rx / rlen, ry / rlen
        dist, idx = nearest_surface_hit(px, py, dx, dy, seg, rlen)
        if math.isinf(dist):
            px += rx
            py += ry
            break
        collided = True
        advance = max(dist - eps, 0.0)
        px += dx * advance
        py += dy * advance
        ax, ay, bx, by = seg[idx]
        elx, ely = bx - ax, by - ay
        elen = math.hypot(elx, ely)
        if elen <= _EPS:
            break
        tx, ty = elx / elen, ely / elen
        residual = rlen - advance
        along = (dx * tx + dy * ty) * residual
        if abs(along) > _EPS:
            slid = True
        rx, ry = along * tx, along * ty

    if not world.contains(px, py):
        raise RuntimeError(f"point slide left the world: ({px}, {py})")
    if world.point_inside_any_object(px, py):
        raise RuntimeError(f"point slide ended inside an object: ({px}, {py})")
    return (px, py, collided, slid)


# ---------------------------------------------------------------------------
# Realized-movement record (god's-eye; sidecar only).
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Realized:
    """What one arm's body actually did with one attempted command."""

    pose: Tuple[float, float, float]        # (x, y, heading) after the move
    realized_translation: float             # euclidean centre displacement
    realized_rotation: float                # signed heading change
    collision: bool
    sliding: bool


# ---------------------------------------------------------------------------
# The arm interface.
# ---------------------------------------------------------------------------

class OnlineArm:
    """Base adapter. Subclasses own everything package-specific and nothing else."""

    arm_id: str = ""
    latent_dim: int = 0
    parameter_count: int = 0
    body: str = ""
    selection_metric_name: str = ""

    # -- body ---------------------------------------------------------------------

    def is_valid_pose(self, world: World, x: float, y: float) -> bool:
        """**Spawn** validity: may this body START here? (protocol §9.3)

        Deliberately strict. For the disc it is ``collision.is_valid_center``, which demands
        clearance ``>= r + CONTACT_EPS``. Because the point body is valid wherever it is
        inside the world and outside every object, the disc-valid set is exactly the
        intersection of the two bodies' valid sets — which is what makes a start pose
        *jointly* valid.
        """
        raise NotImplementedError

    def is_valid_realized_pose(self, world: World, x: float, y: float) -> bool:
        """**Post-move** validity: the invariant this arm's OWN collision solver guarantees.

        This is not the same predicate as :meth:`is_valid_pose`, and conflating the two is a
        real bug. ``collision.swept_disc_move`` is designed to bring the disc to rest exactly
        at the standoff ``r + CONTACT_EPS`` and asserts only ``min_surface_clearance >=
        radius - CONTACT_EPS``; a resting contact therefore lands within half a ULP of the
        spawn threshold and fails the *spawn* predicate while being a perfectly legal resting
        state. Re-asserting the stricter spawn predicate after a move would impose a
        condition v0.2's own frozen physics never promised — that would change collision
        semantics, which the protocol forbids. Each arm therefore asserts exactly what its
        authoritative solver guarantees, and nothing more.
        """
        raise NotImplementedError

    def step_body(self, world: World, x: float, y: float, heading: float,
                  turn: float, forward: float) -> Realized:
        """Apply one attempted command with this arm's OWN movement semantics.

        Rotation is applied first and is never blocked (protocol §7.4); only translation is
        clipped by collision.
        """
        raise NotImplementedError

    # -- perception ---------------------------------------------------------------

    def strips(self, world: World, renderer: HorizonRenderer,
               x: float, y: float, heading: float) -> List[np.ndarray]:
        """The strip image(s) this body produces at one pose (1 for Arm A, 2 for Arm B)."""
        raise NotImplementedError

    def assemble_latent(self, encoded: Sequence[np.ndarray]) -> np.ndarray:
        """Assemble this arm's latent vector from its encoded strips."""
        raise NotImplementedError

    # -- model / loss / metrics ---------------------------------------------------

    def build_model(self, seed: int) -> torch.nn.Module:
        model = M.build_model(int(seed), latent_dim=self.latent_dim)
        n = M.parameter_count(model)
        if n != self.parameter_count:
            raise RuntimeError(
                f"{self.arm_id}: parameter count {n} != registered {self.parameter_count}")
        return model

    def training_loss(self, pred: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
        raise NotImplementedError

    def selection_error(self, pred: torch.Tensor, target: torch.Tensor) -> float:
        raise NotImplementedError

    def cosine_error_np(self, pred: np.ndarray, target: np.ndarray) -> np.ndarray:
        raise NotImplementedError

    def mse_np(self, pred: np.ndarray, target: np.ndarray) -> np.ndarray:
        raise NotImplementedError

    def record(self) -> Dict[str, Any]:
        raise NotImplementedError


class V01DerivedArm(OnlineArm):
    """Arm A — the v0.1-derived package (protocol §6.1).

    Point body, one forward 100 deg / 64-ray sensor, single 384-d latent target, point slide
    collision, ``ResidualActionForwardModel`` at latent width 384, training loss
    ``cosine + 0.10 * MSE``, selection on cosine alone.

    The predictor class is ``stage_b_model.BinocularResidualActionForwardModel``, which is
    the v0.1 ``ResidualActionForwardModel`` parameterized by latent width — at 384 it *is*
    the v0.1 model, topology for topology. The name reflects the width Stage B used, not a
    second eye; ``tests/test_online_arms.py`` re-reads the v0.1 source and asserts the
    inherited values, and ``build_model`` asserts the 676,352-parameter count.
    """

    arm_id = ocfg.ARM_V01_DERIVED
    latent_dim = V01_LATENT_DIM
    parameter_count = V01_PARAMETER_COUNT
    body = "point"
    selection_metric_name = "validation cosine error (single 384-d latent)"

    def __init__(self, n_rays: int = V01_N_RAYS, fov_deg: float = V01_FOV_DEG,
                 max_range: float = V01_MAX_RANGE):
        self.n_rays = int(n_rays)
        self.fov_deg = float(fov_deg)
        self.max_range = float(max_range)
        self.no_hit_value = float(max_range)
        self._offsets = v01_ray_offsets(self.n_rays, self.fov_deg)

    # -- body -----------------------------------------------------------------

    def is_valid_pose(self, world: World, x: float, y: float) -> bool:
        """A point is valid inside the world and outside every object (v0.1 semantics)."""
        return bool(world.contains(x, y) and not world.point_inside_any_object(x, y))

    def is_valid_realized_pose(self, world: World, x: float, y: float) -> bool:
        """Exactly the invariant ``world.slide_move`` asserts: in the world, outside objects."""
        return self.is_valid_pose(world, x, y)

    def step_body(self, world: World, x: float, y: float, heading: float,
                  turn: float, forward: float) -> Realized:
        new_heading = heading + turn                     # never blocked (protocol §7.4)
        dx, dy = math.cos(new_heading), math.sin(new_heading)
        nx, ny, collided, slid = point_slide_move(world, x, y, dx * forward, dy * forward)
        return Realized(pose=(nx, ny, new_heading),
                        realized_translation=math.hypot(nx - x, ny - y),
                        realized_rotation=turn, collision=collided, sliding=slid)

    # -- perception -----------------------------------------------------------

    def cast(self, world: World, x: float, y: float, heading: float) -> np.ndarray:
        """v0.1 ``perceive``: one distance vector, right/CW -> left/CCW."""
        from seed_world.geometry import cast_ray
        seg = world.segment_array()
        angles = heading + self._offsets
        out = np.empty(self.n_rays, dtype=float)
        cos_a, sin_a = np.cos(angles), np.sin(angles)
        for i in range(self.n_rays):
            d = cast_ray(x, y, float(cos_a[i]), float(sin_a[i]), seg, self.max_range)
            out[i] = self.no_hit_value if math.isinf(d) else d
        return out

    def strips(self, world, renderer, x, y, heading):
        return [renderer.render(self.cast(world, x, y, heading))]

    def assemble_latent(self, encoded):
        if len(encoded) != 1:
            raise ValueError("the v0.1-derived arm has exactly one channel")
        return np.asarray(encoded[0], dtype=np.float32)

    # -- loss / metrics -------------------------------------------------------

    def training_loss(self, pred, target):
        """Exactly v0.1 ``predictor.predictor_loss``: cosine + 0.10 * MSE."""
        return (M.cosine_distance(pred, target).mean()
                + sbcfg.LOSS_MSE_WEIGHT * M.latent_mse(pred, target).mean())

    def selection_error(self, pred, target):
        """Exactly v0.1 ``train_predictor._val_cosine_error``: cosine only."""
        return float(M.cosine_distance(pred, target).mean().item())

    def cosine_error_np(self, pred, target):
        return _cos_dist_np(pred, target)

    def mse_np(self, pred, target):
        return _mse_np(pred, target)

    def record(self):
        return {
            "arm_id": self.arm_id,
            "package": "v0.1-derived (NOT v0.1, NOT a rerun of v0.1)",
            "body": "point agent, no body radius",
            "movement": ("turned() then point slide with contact epsilon 1e-6, tangent "
                         "projection, <= 8 slide iterations (v0.1 world.slide_move)"),
            "sensor": {"fov_deg": self.fov_deg, "n_rays": self.n_rays,
                       "sampling": "bin_center", "max_range": self.max_range,
                       "no_hit_value": self.no_hit_value,
                       "signal": "first_surface_metric_distance"},
            "latent_dim": self.latent_dim,
            "n_channels": 1,
            "parameter_count": self.parameter_count,
            "training_loss": "cosine + 0.10 * MSE (experiment/seed_world/predictor.py)",
            "selection_metric": self.selection_metric_name,
            "selection_metric_source": "experiment/seed_world/train_predictor.py",
            "baselines": ["copy_last", "action_shuffle", "no_action_neutral"],
            "pss": "1 - E_model / E_copy",
            "adi": "1 - E_model / E_shuffle (executed v0.1 definition)",
        }


class V02BinocularArm(OnlineArm):
    """Arm B — the current v0.2 primary binocular package (protocol §6.2), unchanged."""

    arm_id = ocfg.ARM_V02_BINOCULAR
    latent_dim = sbcfg.BINOCULAR_LATENT_DIM
    parameter_count = V02_PARAMETER_COUNT
    body = "disc"
    selection_metric_name = "equal-eye mean validation cosine error"

    def __init__(self, morphology: MorphologyConfig = PRIMARY_MORPHOLOGY):
        if not morphology.is_primary:
            raise ValueError("the v0.2 arm must use the a-priori primary morphology")
        self.morphology = morphology

    # -- body -----------------------------------------------------------------

    def is_valid_pose(self, world, x, y):
        """Spawn validity: the FULL disc clear by ``r + CONTACT_EPS`` (contract §4)."""
        return bool(C.is_valid_center(world, x, y, self.morphology.radius))

    def is_valid_realized_pose(self, world, x, y):
        """Exactly the invariant ``collision.swept_disc_move`` asserts after a move.

        ``clearance >= radius - CONTACT_EPS`` — the tolerance the authoritative solver
        itself uses, so a legal resting contact at the standoff is not misreported as an
        invalid pose.
        """
        if not world.contains(x, y) or world.point_inside_any_object(x, y):
            return False
        return C.min_surface_clearance(world, x, y) >= self.morphology.radius - C.CONTACT_EPS

    def step_body(self, world, x, y, heading, turn, forward):
        new_heading = heading + turn                     # never blocked (protocol §7.4)
        hx, hy = math.cos(new_heading), math.sin(new_heading)
        nx, ny = C.swept_disc_move(world, x, y, hx * forward, hy * forward,
                                   self.morphology.radius)
        realized = math.hypot(nx - x, ny - y)
        attempted = abs(float(forward))
        collided = realized < attempted - 1.0e-9
        # Sliding: blocked along the attempted direction yet still displaced off-axis.
        along = (nx - x) * hx + (ny - y) * hy
        lateral = math.hypot(nx - x - along * hx, ny - y - along * hy)
        slid = bool(collided and lateral > 1.0e-9)
        return Realized(pose=(nx, ny, new_heading), realized_translation=realized,
                        realized_rotation=turn, collision=bool(collided), sliding=slid)

    # -- perception -----------------------------------------------------------

    def strips(self, world, renderer, x, y, heading):
        percept = sample_binocular(world, BodyPose(x=x, y=y, heading=heading), self.morphology)
        return [renderer.render(percept.left.distances),
                renderer.render(percept.right.distances)]

    def assemble_latent(self, encoded):
        if len(encoded) != 2:
            raise ValueError("the v0.2 binocular arm has exactly two ordered channels")
        return np.concatenate([np.asarray(encoded[0], dtype=np.float32),
                               np.asarray(encoded[1], dtype=np.float32)])

    # -- loss / metrics -------------------------------------------------------

    def training_loss(self, pred, target):
        return M.binocular_loss(pred, target)

    def selection_error(self, pred, target):
        return float(M.binocular_cosine_error(pred, target).item())

    def cosine_error_np(self, pred, target):
        cl, cr = M.per_eye_cosine(pred, target)
        return 0.5 * (cl + cr)

    def mse_np(self, pred, target):
        ml, mr = M.per_eye_mse(pred, target)
        return 0.5 * (ml + mr)

    def record(self):
        m = self.morphology
        return {
            "arm_id": self.arm_id,
            "package": "v0.2 primary binocular (current authoritative package)",
            "body": f"disc, D={m.diameter}, r={m.radius}",
            "movement": ("turned() then swept-disc collision with tangential sliding "
                         "(collision.swept_disc_move), CONTACT_EPS distinct from the radius"),
            "sensor": {"interocular_ratio": m.interocular_ratio,
                       "eye_axis_offset_deg": m.eye_axis_offset_deg,
                       "eye_fov_deg": m.eye_fov_deg, "n_rays_per_eye": m.n_rays_per_eye,
                       "panorama_interval_deg": list(m.panorama_interval_deg()),
                       "sampling": "bin_center", "max_range": m.max_range,
                       "no_hit_value": m.no_hit_value,
                       "signal": "first_surface_metric_distance"},
            "latent_dim": self.latent_dim,
            "n_channels": 2,
            "parameter_count": self.parameter_count,
            "training_loss": "equal-eye mean of cosine + 0.10 * MSE",
            "selection_metric": self.selection_metric_name,
            "selection_metric_source": "v0_2/seed_world/stage_b_run.py",
            "baselines": ["copy_last", "action_shuffle", "no_action_neutral"],
            "pss": "1 - E_model / E_copy",
            "adi": "1 - E_model / E_shuffle (executed v0.1 definition)",
        }


def build_arm(arm_id: str) -> OnlineArm:
    if arm_id == ocfg.ARM_V01_DERIVED:
        return V01DerivedArm()
    if arm_id == ocfg.ARM_V02_BINOCULAR:
        return V02BinocularArm()
    raise ValueError(f"unknown arm {arm_id!r}; expected one of {ocfg.ARMS}")


# ---------------------------------------------------------------------------
# Encoding helpers (batched where it is proven equivalent, never otherwise).
# ---------------------------------------------------------------------------

def encode_many(encoder, images: Sequence[np.ndarray], *, chunk: int = 128,
                allow_batch: bool = True) -> List[np.ndarray]:
    """Encode strips, using the encoder's batch path only when it is enabled and available.

    Falls back to per-image :meth:`encode` otherwise, which is always the reference
    semantics. ``allow_batch`` is set by the runner from the measured equivalence check, so
    batching is never used on faith.
    """
    if not images:
        return []
    fn = getattr(encoder, "encode_batch", None)
    if allow_batch and callable(fn):
        out: List[np.ndarray] = []
        for i in range(0, len(images), max(1, int(chunk))):
            out.extend(np.asarray(v, dtype=np.float32) for v in fn(images[i:i + chunk]))
        return out
    return [np.asarray(encoder.encode(img), dtype=np.float32) for img in images]


def verify_encoder_batch_equivalence(encoder, images: Sequence[np.ndarray]
                                     ) -> Dict[str, Any]:
    """Measure ``encode_batch`` against per-image ``encode`` on the given strips.

    Returns the maximum absolute deviation and whether it is exactly zero. The runner
    records this and only enables batching when the deviation is within the recorded
    tolerance — the honest handling of a batching path that *may* select different kernels.
    """
    fn = getattr(encoder, "encode_batch", None)
    if not callable(fn):
        return {"available": False, "reason": "encoder exposes no encode_batch"}
    ref = np.stack([np.asarray(encoder.encode(img), dtype=np.float64) for img in images])
    got = np.asarray(fn(list(images)), dtype=np.float64)
    delta = float(np.max(np.abs(ref - got))) if ref.size else 0.0
    return {"available": True, "n_images": len(images), "max_abs_delta": delta,
            "exact": delta == 0.0}


def renderer_for(world: World) -> HorizonRenderer:
    """The shared renderer, ``render_range`` = world diagonal — the v0.1 rule, both arms."""
    return renderer_for_world(world)


# ---------------------------------------------------------------------------
# Transition identities (protocol §8.5).
# ---------------------------------------------------------------------------

def paired_command_id(*, replicate: Optional[int], layout_id: str, stream_id: int,
                      timestep: int, turn: float, forward: float,
                      namespace: str = "training") -> str:
    """Identity of the *attempted command*, IDENTICAL across arms by construction."""
    return sha256_of({
        "protocol_version": ocfg.PROTOCOL_VERSION,
        "namespace": namespace,
        "replicate": replicate,
        "layout_id": layout_id,
        "stream_id": int(stream_id),
        "timestep": int(timestep),
        "attempted_turn": round_field(float(turn)),
        "attempted_forward": round_field(float(forward)),
    })


def realized_transition_id(*, arm_id: str, paired_id: str,
                           pose_t: Tuple[float, float, float],
                           pose_t1: Tuple[float, float, float]) -> str:
    """Identity of the *realized* transition — differs across arms wherever paths diverge."""
    return sha256_of({
        "paired_command_id": paired_id,
        "arm": arm_id,
        "pose_t": [round_field(v) for v in pose_t],
        "pose_t1": [round_field(v) for v in pose_t1],
    })


__all__ = [
    "POINT_CONTACT_EPS", "POINT_MAX_SLIDE_ITERS",
    "V01_FOV_DEG", "V01_N_RAYS", "V01_MAX_RANGE", "V01_LATENT_DIM",
    "V01_PARAMETER_COUNT", "V02_PARAMETER_COUNT",
    "v01_ray_offsets", "point_slide_move", "Realized",
    "OnlineArm", "V01DerivedArm", "V02BinocularArm", "build_arm",
    "encode_many", "verify_encoder_batch_equivalence", "renderer_for",
    "paired_command_id", "realized_transition_id",
]
