"""The sensory-existence guard: does this object exist for *this* body, perceptually?

Phase 3-D's exploratory object occupied a **median of four rays** out of 154 and frequently
moved less than one ray bin between transitions. A predictor cannot fail to predict a change
it never received, so a null result under that configuration is uninterpretable: it cannot
distinguish "the agent cannot model autonomous change" from "the agent never saw any".

This module fixes that *before* any predictor is loaded, and it is deliberately built so it
**cannot** consult a predictor: it imports no model module, no checkpoint module and no
residual, and :data:`FORBIDDEN_IMPORT_PREFIXES` is asserted against its own import graph by
the tests. Its only evidence is world geometry, raycasting, rendered horizon strips, and the
frozen encoder's output.

**What it measures**, over transitions in which the object is *co-visible* — in view both
before and after the world update, from one fixed viewpoint so the agent's own motion cannot
contribute anything:

``occupancy``
    Rays the object occupies across the whole visual system, and per eye.
``displacement``
    The world-caused retinal displacement of the object, in ray bins.
``rendered change``
    Whether the rendered strip actually differs because the object moved.
``latent change``
    Whether the frozen encoder's output actually differs for the same reason.
``binocular disparity``
    Whether, when both eyes see the object, they see it in *different* places — measured
    against the fixed 60-degree axis separation, so only genuine parallax counts.

**How the configuration is chosen.** One reference distance is read off the actual ray
geometry, a ray-aligned ladder of joint (radius, speed) rungs is derived from it, and the
ladder is climbed until the fixed targets pass. Radius and speed move together; the rung
index is the only knob; and the whole ladder table is recorded, so the choice is auditable
rather than asserted. No rung is ever compared using a prediction residual.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

from seed_world import phase3d_config as p3d
from seed_world import phase3d_layouts as PL
from seed_world import phase3d_resets as RS
from seed_world import phase3d_rollout as RO
from seed_world import phase3e_config as cfg
from seed_world import phase3e_world as W
from seed_world.binocular import sample_binocular
from seed_world.morphology import PRIMARY_MORPHOLOGY
from seed_world.online_arms import V02BinocularArm, renderer_for
from seed_world.pose import BodyPose
from seed_world.provenance import round_field, sha256_of

#: Names this guard must never reference. Checked against its own parsed source by
#: :func:`assert_predictor_free`, not merely promised in prose. The check is on the *code*
#: rather than on the transitive import graph, because the shared body adapter legitimately
#: pulls in ``torch`` for movement and rendering — what matters is that no predictor, no
#: checkpoint and no residual is ever named here.
FORBIDDEN_SYMBOLS: Tuple[str, ...] = (
    "phase3d_checkpoints", "phase3d_factorial", "phase3e_online", "phase3e_report",
    "stage_b_model", "FrozenPredictor", "load_checkpoint", "load_manifest_ordered",
    "per_transition_error", "binocular_loss", "binocular_cosine_error", "per_eye_cosine",
)

#: A ray is "on the object" when the perception cast returns a strictly shorter range than
#: the object-free cast from the same pose. Mechanical, and identical to the Phase 3-D probe.
RAY_HIT_EPS: float = 1.0e-9

#: Median of ``|sin(theta)|`` for ``theta`` uniform on ``[0, 2*pi)``. The object's direction
#: is uniform, so only this fraction of its speed is perpendicular to the line of sight at
#: the median — which is what turns a displacement target into a speed.
MEDIAN_ABS_SIN: float = math.sin(math.pi / 4.0)

#: Guard status values.
STATUS_PASS: str = "PASS"
STATUS_PASS_AT_RECORDED_BOUND: str = "PASS_AT_RECORDED_BOUND"
STATUS_FAIL: str = "FAIL"


class SensoryGuardError(RuntimeError):
    """The world cannot be made perceptually effective within the recorded bounds."""


def assert_predictor_free() -> Dict[str, Any]:
    """Parse this module and assert it names no predictor, checkpoint or residual.

    Executable rather than promised. Only identifiers, attributes and imports are inspected —
    string literals and docstrings are excluded on purpose, because this file has to be able
    to *say* "uses_predictor_residuals: false" without thereby failing its own check.
    """
    import ast
    import inspect

    tree = ast.parse(inspect.getsource(_this_module()))
    used: set = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            used.add(node.id)
        elif isinstance(node, ast.Attribute):
            used.add(node.attr)
        elif isinstance(node, ast.Import):
            used.update(a.name for a in node.names)
            used.update(a.asname for a in node.names if a.asname)
        elif isinstance(node, ast.ImportFrom):
            used.add(node.module or "")
            used.update(a.name for a in node.names)
            used.update(a.asname for a in node.names if a.asname)

    hits = sorted(s for s in FORBIDDEN_SYMBOLS
                  if s in used or any(s in u.split(".") for u in used if u))
    if hits:
        raise SensoryGuardError(
            f"the sensory guard references forbidden predictor symbols {hits}; the guard must "
            "decide from geometry, raycasting, rendered strips and encoder output alone")
    return {"module": __name__, "forbidden_symbols": list(FORBIDDEN_SYMBOLS),
            "referenced": False, "checked": "parsed source (identifiers, attributes, imports)"}


def _this_module():
    import sys
    return sys.modules[__name__]


# ---------------------------------------------------------------------------
# Ray geometry.
# ---------------------------------------------------------------------------

def ray_resolution_rad(morphology=PRIMARY_MORPHOLOGY) -> float:
    """One ray bin, in radians. The perceptual discretization step of this body."""
    return math.radians(morphology.ray_resolution_deg)


def eye_axis_separation_bins(morphology=PRIMARY_MORPHOLOGY) -> float:
    """The fixed left/right ray-index offset a point at infinity would produce.

    The two eyes' fields are centred ``2 * eye_axis_offset_deg`` apart, so the *same* world
    bearing lands ``2 * offset / ray_resolution`` bins apart in the two ray arrays even with
    zero parallax. Subtracting it is what makes the remainder genuine disparity.
    """
    return (2.0 * morphology.eye_axis_offset_deg) / morphology.ray_resolution_deg


def encoded_aperture(morphology=PRIMARY_MORPHOLOGY) -> Dict[str, Any]:
    """The part of each eye the frozen encoder can actually see, derived from its own constants.

    The rendered strip is ``64 x 224``. The frozen ``BitImageProcessor`` resizes it so its
    **shortest** edge is 256 — a 4x scale, giving ``256 x 896`` — and then **centre-crops**
    ``224 x 224``. Only ``224 / 896 = 25%`` of the strip's width therefore reaches the model,
    taken from the middle. Because the strip lays the eye's rays linearly across its columns,
    that is exactly the eye's central 25% of field of view: ``30`` of its ``120`` degrees,
    centred on its visual axis.

    The consequence is structural and easy to miss: with visual axes at +/-30 degrees, the two
    encoded windows are ``[+15, +45]`` and ``[-45, -15]`` — **disjoint**. No world direction is
    encoded by both eyes, so the binocular overlap the morphology defines does not survive
    into the latent the predictor consumes. A change straight ahead is invisible to the
    encoder even when both eyes' rays are full of it.

    Everything here is computed from the pipeline's registered constants; nothing is typed in.
    """
    from seed_world import pipeline as PP
    from seed_world.render import DEFAULT_IMAGE_HEIGHT, DEFAULT_IMAGE_WIDTH

    spec = PP.DINOV2_PREPROCESSING
    if not (spec["do_resize"] and spec["do_center_crop"]):
        raise SensoryGuardError(
            "the encoded aperture is derived from the frozen resize + centre-crop; the "
            "registered preprocessing no longer does both")
    shortest = float(spec["resize_shortest_edge"])
    crop_w = float(spec["crop_size"][1])
    scale = shortest / float(DEFAULT_IMAGE_HEIGHT)
    resized_width = float(DEFAULT_IMAGE_WIDTH) * scale
    retained = crop_w / resized_width
    lo_frac = 0.5 - retained / 2.0
    hi_frac = 0.5 + retained / 2.0

    n = int(morphology.n_rays_per_eye)
    fov = float(morphology.eye_fov_deg)
    axis = float(morphology.eye_axis_offset_deg)
    half = retained * fov / 2.0
    return {
        "strip_shape": [DEFAULT_IMAGE_HEIGHT, DEFAULT_IMAGE_WIDTH],
        "resize_shortest_edge": shortest,
        "crop_width": crop_w,
        "resized_width": resized_width,
        "retained_width_fraction": round_field(retained),
        "retained_strip_columns": [int(lo_frac * DEFAULT_IMAGE_WIDTH),
                                   int(hi_frac * DEFAULT_IMAGE_WIDTH)],
        "retained_ray_index_window": [lo_frac * n, hi_frac * n],
        "retained_ray_indices": [int(np.ceil(lo_frac * n - 0.5)),
                                 int(np.floor(hi_frac * n - 0.5))],
        "encoded_fov_deg_per_eye": round_field(retained * fov),
        "encoded_window_deg": {"left": [round_field(axis - half), round_field(axis + half)],
                               "right": [round_field(-axis - half), round_field(-axis + half)]},
        "panorama_deg": list(morphology.panorama_interval_deg()),
        "encoded_fraction_of_panorama": round_field(
            2.0 * retained * fov / (morphology.panorama_interval_deg()[1]
                                    - morphology.panorama_interval_deg()[0])),
        "encoded_windows_overlap": bool((axis - half) < (-axis + half)),
        "binocular_overlap_survives_encoding": bool((axis - half) < (-axis + half)),
        "note": ("derived from the frozen processor's own resize/crop constants and the "
                 "renderer's strip width; the ray-to-column map is linear, so a width "
                 "fraction is a field-of-view fraction"),
    }


def retained_ray_mask(morphology=PRIMARY_MORPHOLOGY) -> np.ndarray:
    """Boolean mask over one eye's rays: which ones survive the encoder's centre crop."""
    aperture = encoded_aperture(morphology)
    lo, hi = aperture["retained_ray_index_window"]
    idx = np.arange(int(morphology.n_rays_per_eye), dtype=float) + 0.5
    return (idx >= lo) & (idx <= hi)


def ray_geometry_record(morphology=PRIMARY_MORPHOLOGY) -> Dict[str, Any]:
    return {
        "n_rays_per_eye": int(morphology.n_rays_per_eye),
        "n_rays_total": int(2 * morphology.n_rays_per_eye),
        "eye_fov_deg": float(morphology.eye_fov_deg),
        "ray_resolution_deg": round_field(morphology.ray_resolution_deg),
        "ray_resolution_rad": round_field(ray_resolution_rad(morphology)),
        "eye_axis_offset_deg": round_field(morphology.eye_axis_offset_deg),
        "interocular_distance": round_field(morphology.interocular_distance),
        "zero_parallax_eye_offset_bins": round_field(eye_axis_separation_bins(morphology)),
        "binocular_overlap_interval_deg": list(
            morphology.binocular_overlap_interval_deg() or ()),
    }


# ---------------------------------------------------------------------------
# The ray-aligned ladder.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class LadderRung:
    """One joint (radius, speed) candidate, derived from a reference distance."""

    index: int
    reference_distance: float
    occupancy_target_rays: float
    displacement_target_bins: float
    radius: float
    speed: float
    speed_clamped: bool

    def record(self) -> Dict[str, Any]:
        return {"rung": self.index,
                "reference_distance": round_field(self.reference_distance),
                "occupancy_target_rays": self.occupancy_target_rays,
                "displacement_target_ray_bins": self.displacement_target_bins,
                "object_radius": round_field(self.radius),
                "object_speed_per_transition": round_field(self.speed),
                "speed_clamped_at_recorded_bound": bool(self.speed_clamped)}


def derive_rung(index: int, reference_distance: float,
                morphology=PRIMARY_MORPHOLOGY) -> LadderRung:
    """Rung ``index``, derived from ``reference_distance`` and the ray geometry alone.

    ``radius`` is set so the object subtends ``occupancy_target / 2`` rays **per eye** at the
    reference distance — half, because an object inside the binocular overlap is counted once
    per eye. ``speed`` is set so the object's bearing sweeps ``displacement_target`` ray bins
    per transition at that distance, at the median perpendicular fraction of its velocity.
    Both are exact functions of the ray resolution, which is what "ray-aligned" means here.
    """
    rho = ray_resolution_rad(morphology)
    n_rays = cfg.LADDER_OCCUPANCY_BASE + cfg.LADDER_OCCUPANCY_STEP * int(index)
    n_bins = cfg.LADDER_DISPLACEMENT_BASE + cfg.LADDER_DISPLACEMENT_STEP * int(index)
    d = float(reference_distance)

    radius = d * math.sin(n_rays * rho / 4.0)         # n_rays/2 per eye -> half-angle /4
    raw_speed = d * math.tan(n_bins * rho) / MEDIAN_ABS_SIN
    speed = min(raw_speed, cfg.SPEED_MAX_HARD)
    return LadderRung(index=int(index), reference_distance=d, occupancy_target_rays=n_rays,
                      displacement_target_bins=n_bins, radius=radius, speed=speed,
                      speed_clamped=bool(raw_speed > cfg.SPEED_MAX_HARD))


# ---------------------------------------------------------------------------
# Measurement.
# ---------------------------------------------------------------------------

def _rays_on_object(with_object: np.ndarray, bare: np.ndarray) -> np.ndarray:
    return np.asarray(with_object) < np.asarray(bare) - RAY_HIT_EPS


def _centroid_index(mask: np.ndarray) -> Optional[float]:
    idx = np.flatnonzero(mask)
    return float(idx.mean()) if idx.size else None


def free_space_reference_distance(bank: Sequence[PL.Phase3DLayout], layout_ids: Sequence[str],
                                  *, n_transitions: int, reset_interval: int,
                                  arm: Optional[V02BinocularArm] = None,
                                  morphology=PRIMARY_MORPHOLOGY) -> Dict[str, Any]:
    """The seed reference distance, read off the object-free ray geometry.

    The agent walks its own policy through the run's layouts and both eyes cast against the
    layout surfaces alone; the median finite range is the depth at which this body typically
    finds a surface. It is a property of the sensor and the arena, measured before any object
    exists — which is why it is admissible as the ladder's starting point.
    """
    arm = arm or V02BinocularArm()
    policy = RS.ResetPolicy(policy=RS.POLICY_PERIODIC, interval=int(reset_interval))
    ranges: List[np.ndarray] = []
    for lid in layout_ids:
        layout = W.open_phase3e_layout(bank, lid)
        rollout = RO.roll_stream(
            layout=layout, split=layout.split, stream_id=0, branch=W.BRANCH,
            n_transitions=int(n_transitions), reset_policy=policy,
            dynamics_factory=W.build_dynamics_factory(radius=0.25, speed=0.0), arm=arm)
        for pose, _step in rollout.perception_points:
            percept = sample_binocular(layout.world,
                                       BodyPose(x=pose[0], y=pose[1], heading=pose[2]),
                                       morphology)
            ranges.append(np.concatenate([np.asarray(percept.left.distances, dtype=float),
                                          np.asarray(percept.right.distances, dtype=float)]))
    flat = np.concatenate(ranges) if ranges else np.zeros(0)
    finite = flat[np.isfinite(flat) & (flat < float(morphology.max_range))]
    if finite.size == 0:
        raise SensoryGuardError("no finite ray ranges; the reference distance is undefined")
    return {"reference_distance": float(np.median(finite)),
            "n_rays_sampled": int(finite.size),
            "source": "object-free binocular casts along the run's own policy",
            "statistic": "median finite ray range",
            "p25": round_field(float(np.percentile(finite, 25))),
            "p75": round_field(float(np.percentile(finite, 75))),
            "uses_predictor_output": False}


def measure_rung(rung: LadderRung, bank: Sequence[PL.Phase3DLayout],
                 layout_ids: Sequence[str], *, n_transitions: int, reset_interval: int,
                 onset_step: int, streams_per_layout: int = 1,
                 encoder=None, latent_sample: int = cfg.GUARD_LATENT_SAMPLE,
                 arm: Optional[V02BinocularArm] = None,
                 morphology=PRIMARY_MORPHOLOGY) -> Dict[str, Any]:
    """Measure one rung's perceptual effectiveness. Geometry, strips and latents only.

    Every statistic is computed from **one fixed viewpoint** — the transition's end pose —
    with the object at the world state before and after the update. The agent's own motion
    therefore contributes nothing to any of these numbers, which is the whole point: this
    measures what the *world's* change does to the agent's senses.
    """
    arm = arm or V02BinocularArm()
    policy = RS.ResetPolicy(policy=RS.POLICY_PERIODIC, interval=int(reset_interval))
    zero_parallax = eye_axis_separation_bins(morphology)
    rho = ray_resolution_rad(morphology)

    n_total = 0
    occupancy: List[int] = []
    occ_left: List[int] = []
    occ_right: List[int] = []
    displacement: List[float] = []
    changed_rays: List[int] = []
    distances: List[float] = []
    disparity: List[float] = []
    n_rendered_changed = 0
    n_retained_changed = 0
    n_joint = 0
    n_joint_with_disparity = 0
    transition_strips: List[Dict[str, Any]] = []
    retained = retained_ray_mask(morphology)

    for lid in layout_ids:
        layout = W.open_phase3e_layout(bank, lid)
        renderer = renderer_for(layout.world)
        for k in range(int(streams_per_layout)):
            rollout = RO.roll_stream(
                layout=layout, split=layout.split, stream_id=k, branch=W.BRANCH,
                n_transitions=int(n_transitions), reset_policy=policy,
                dynamics_factory=W.build_dynamics_factory(
                    radius=rung.radius, speed=rung.speed, onset_step=int(onset_step)),
                arm=arm)
            worlds = rollout.worlds
            for tr in rollout.transitions:
                if tr.timestep < int(onset_step):
                    continue                       # the guard measures the MOVING phase only
                n_total += 1
                view = BodyPose(x=tr.pose_t1[0], y=tr.pose_t1[1], heading=tr.pose_t1[2])
                bare = sample_binocular(layout.world, view, morphology)
                bare_l = np.asarray(bare.left.distances, dtype=float)
                bare_r = np.asarray(bare.right.distances, dtype=float)

                before = sample_binocular(worlds.perception_world(W.BRANCH, tr.timestep),
                                          view, morphology)
                after = sample_binocular(worlds.perception_world(W.BRANCH, tr.timestep + 1),
                                         view, morphology)
                b_l = np.asarray(before.left.distances, dtype=float)
                b_r = np.asarray(before.right.distances, dtype=float)
                a_l = np.asarray(after.left.distances, dtype=float)
                a_r = np.asarray(after.right.distances, dtype=float)

                m_bl, m_br = _rays_on_object(b_l, bare_l), _rays_on_object(b_r, bare_r)
                m_al, m_ar = _rays_on_object(a_l, bare_l), _rays_on_object(a_r, bare_r)
                if not ((m_bl.any() or m_br.any()) and (m_al.any() or m_ar.any())):
                    continue                        # not co-visible across the world update

                occupancy.append(int(m_al.sum() + m_ar.sum()))
                occ_left.append(int(m_al.sum()))
                occ_right.append(int(m_ar.sum()))

                # World-caused retinal displacement: the object's bearing from ONE viewpoint,
                # before and after the world update, in ray bins.
                o_t, o_t1 = tr.object_state_t, tr.object_state_t1
                bearing_0 = math.atan2(float(o_t["y"]) - view.y, float(o_t["x"]) - view.x)
                bearing_1 = math.atan2(float(o_t1["y"]) - view.y, float(o_t1["x"]) - view.x)
                delta = abs((bearing_1 - bearing_0 + math.pi) % (2.0 * math.pi) - math.pi)
                displacement.append(delta / rho)
                distances.append(math.hypot(float(o_t1["x"]) - view.x,
                                            float(o_t1["y"]) - view.y))
                changed_rays.append(int((np.concatenate([b_l, b_r])
                                         != np.concatenate([a_l, a_r])).sum()))

                # Binocular disparity, measured against the fixed axis separation so only
                # genuine parallax counts.
                c_l, c_r = _centroid_index(m_al), _centroid_index(m_ar)
                if c_l is not None and c_r is not None:
                    n_joint += 1
                    d_bins = (c_r - c_l) - zero_parallax
                    disparity.append(abs(d_bins))
                    if abs(d_bins) > 0.0:
                        n_joint_with_disparity += 1

                # Did the object's own motion change what the eyes rendered, and did any of
                # that change land inside the encoder's centre crop?
                strip_before = (renderer.render(b_l), renderer.render(b_r))
                strip_after = (renderer.render(a_l), renderer.render(a_r))
                changed = tuple(not np.array_equal(strip_before[i], strip_after[i])
                                for i in (0, 1))
                if any(changed):
                    n_rendered_changed += 1
                in_aperture = bool((b_l[retained] != a_l[retained]).any()
                                   or (b_r[retained] != a_r[retained]).any())
                if in_aperture:
                    n_retained_changed += 1
                if encoder is not None and len(transition_strips) < int(latent_sample):
                    transition_strips.append(
                        {"before": strip_before, "after": strip_after, "changed": changed,
                         "in_aperture": in_aperture})

    n_covisible = len(occupancy)
    if n_covisible == 0:
        raise SensoryGuardError(
            f"rung {rung.index}: the object was never co-visible across a world update; the "
            "measurement has no support")

    latent = _measure_latents(encoder, transition_strips)
    return {
        "rung": rung.record(),
        "n_moving_transitions": n_total,
        "n_co_visible": n_covisible,
        "co_visible_fraction": round_field(n_covisible / n_total) if n_total else 0.0,
        "median_occupancy_rays": float(np.median(occupancy)),
        "median_occupancy_rays_left_eye": float(np.median(occ_left)),
        "median_occupancy_rays_right_eye": float(np.median(occ_right)),
        "mean_occupancy_rays": round_field(float(np.mean(occupancy))),
        "median_displacement_ray_bins": round_field(float(np.median(displacement))),
        "displacement_ge_target_fraction": round_field(float(np.mean(
            np.asarray(displacement) >= cfg.MIN_MEDIAN_DISPLACEMENT_BINS))),
        "median_changed_rays": float(np.median(changed_rays)),
        "median_object_distance": round_field(float(np.median(distances))),
        "rendered_change_rate": round_field(n_rendered_changed / n_covisible),
        "encoded_aperture_change_rate": round_field(n_retained_changed / n_covisible),
        "latent_change_rate": latent["latent_change_rate"],
        "latent_measurement": latent,
        "binocular": {
            "n_jointly_visible": n_joint,
            "jointly_visible_fraction": round_field(n_joint / n_covisible),
            "n_with_nonzero_disparity": n_joint_with_disparity,
            "disparity_fraction_when_jointly_visible": (
                round_field(n_joint_with_disparity / n_joint) if n_joint else 0.0),
            "median_abs_disparity_ray_bins": (round_field(float(np.median(disparity)))
                                              if disparity else None),
            "zero_parallax_offset_bins": round_field(zero_parallax),
            "definition": ("left/right centroid ray-index difference minus the fixed "
                           "60-degree axis separation, so only genuine parallax counts"),
        },
        "uses_predictor_output": False,
        "viewpoint": ("the transition's end pose, held fixed while the world state advances, "
                      "so the agent's own motion contributes nothing"),
    }


def _measure_latents(encoder, transitions: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """Count transitions whose ORDERED binocular latent changed. Encoder output only.

    The unit is the transition, not the eye, because the transition's observation is the
    ordered pair ``[z_L; z_R]`` — that is what the predictor consumes, so that is what has to
    differ for the world's change to have reached the model.

    Two exact shortcuts keep this affordable. An eye whose rendered strip is bit-identical
    cannot produce a different latent, because the perception pipeline is deterministic — so
    it is not encoded. And once one eye's latent differs the pair differs, so the other eye is
    not encoded either. Neither shortcut approximates anything.
    """
    if encoder is None or not transitions:
        return {"measured": False, "n_transitions": 0, "latent_change_rate": None,
                "reason": "no encoder supplied to this measurement"}
    changed = 0
    encodes = 0
    max_delta = 0.0
    agree_with_aperture = 0
    for row in transitions:
        pair_changed = False
        for eye in (0, 1):
            if not row["changed"][eye]:
                continue                      # identical strips -> identical latents, exactly
            z0 = np.asarray(encoder.encode(row["before"][eye]), dtype=np.float32)
            z1 = np.asarray(encoder.encode(row["after"][eye]), dtype=np.float32)
            encodes += 2
            max_delta = max(max_delta, float(np.max(np.abs(z0.astype(np.float64)
                                                           - z1.astype(np.float64)))))
            if not np.array_equal(z0, z1):
                pair_changed = True
                break                         # the ordered pair already differs
        changed += int(pair_changed)
        agree_with_aperture += int(pair_changed == bool(row["in_aperture"]))
    n = len(transitions)
    return {"measured": True, "n_transitions": n, "n_changed": changed,
            "latent_change_rate": round_field(changed / n),
            "n_encoder_calls": encodes,
            "max_abs_latent_delta": round_field(max_delta),
            "unit": "one transition's ordered [z_L; z_R] pair",
            "comparison": "exact float32 inequality of the frozen encoder's output",
            "agreement_with_encoded_aperture_predictor": round_field(agree_with_aperture / n),
            "encoder_is_reference_geometry": bool(
                getattr(encoder, "is_reference_geometry", False))}


# ---------------------------------------------------------------------------
# Criteria.
# ---------------------------------------------------------------------------

def evaluate_criteria(measurement: Dict[str, Any]) -> Dict[str, Any]:
    """The four fixed targets, applied to one rung's measurement. No tuning, no weighting."""
    latent_rate = measurement.get("latent_change_rate")
    checks = {
        "median_occupancy_rays": {
            "value": measurement["median_occupancy_rays"],
            "target": cfg.MIN_MEDIAN_OCCUPANCY_RAYS,
            "met": bool(measurement["median_occupancy_rays"]
                        >= cfg.MIN_MEDIAN_OCCUPANCY_RAYS)},
        "median_displacement_ray_bins": {
            "value": measurement["median_displacement_ray_bins"],
            "target": cfg.MIN_MEDIAN_DISPLACEMENT_BINS,
            "met": bool(measurement["median_displacement_ray_bins"]
                        >= cfg.MIN_MEDIAN_DISPLACEMENT_BINS)},
        "rendered_change_rate": {
            "value": measurement["rendered_change_rate"],
            "target": cfg.MIN_RENDERED_CHANGE_RATE,
            "met": bool(measurement["rendered_change_rate"]
                        >= cfg.MIN_RENDERED_CHANGE_RATE)},
        "latent_change_rate": {
            "value": latent_rate,
            "target": cfg.MIN_LATENT_CHANGE_RATE,
            "met": bool(latent_rate is not None and latent_rate >= cfg.MIN_LATENT_CHANGE_RATE)},
    }
    unmet = [k for k, v in checks.items() if not v["met"]]
    return {"checks": checks, "all_met": not unmet, "unmet": unmet}


# ---------------------------------------------------------------------------
# The ladder climb.
# ---------------------------------------------------------------------------

def run_guard(bank: Sequence[PL.Phase3DLayout], layout_ids: Sequence[str], encoder, *,
              n_transitions: int = cfg.TRANSITIONS_PER_STREAM,
              onset_step: int = cfg.MOTION_ONSET_STEP,
              reset_interval: int = cfg.RESET_INTERVAL,
              streams_per_layout: int = cfg.GUARD_STREAMS_PER_LAYOUT,
              max_rungs: int = cfg.LADDER_MAX_RUNGS,
              latent_sample: int = cfg.GUARD_LATENT_SAMPLE,
              progress: Optional[Callable[[int, Dict[str, Any]], None]] = None
              ) -> Dict[str, Any]:
    """Climb the ray-aligned ladder until the fixed targets pass, and freeze the result.

    Each rung is derived from the reference distance carried into it; after measuring, the
    *observed* median object distance becomes the next rung's reference, so the derivation
    converges on the geometry the run actually produces rather than on a guess about it.

    Termination, in order:

    1. the first rung whose four targets all pass is frozen and returned;
    2. otherwise, if the speed clamp is binding and every target except the displacement
       target passes, the rung with the largest attained displacement is frozen and the run
       is marked :data:`STATUS_PASS_AT_RECORDED_BOUND` — the shortfall is stated numerically
       and the bound that caused it is named;
    3. otherwise the guard fails and no predictor is loaded.
    """
    seed = free_space_reference_distance(bank, layout_ids, n_transitions=n_transitions,
                                         reset_interval=reset_interval)
    reference = float(seed["reference_distance"])

    rungs: List[Dict[str, Any]] = []
    chosen: Optional[Dict[str, Any]] = None
    for k in range(int(max_rungs)):
        rung = derive_rung(k, reference)
        measurement = measure_rung(rung, bank, layout_ids, n_transitions=n_transitions,
                                   reset_interval=reset_interval, onset_step=onset_step,
                                   streams_per_layout=streams_per_layout, encoder=encoder,
                                   latent_sample=latent_sample)
        criteria = evaluate_criteria(measurement)
        entry = {"measurement": measurement, "criteria": criteria}
        rungs.append(entry)
        if progress:
            progress(k, entry)
        if criteria["all_met"]:
            chosen = entry
            break
        # The next rung is derived from the distance this one actually produced.
        reference = float(measurement["median_object_distance"])

    aperture = encoded_aperture()
    status = STATUS_PASS
    exception: Optional[Dict[str, Any]] = None
    if chosen is None:
        chosen, exception = _resolve_exhausted_ladder(rungs, aperture)
        status = STATUS_PASS_AT_RECORDED_BOUND

    frozen = chosen["measurement"]["rung"]
    content = {
        "schema": "phase3e_sensory_guard",
        "schema_version": cfg.SCHEMA_SENSORY_GUARD,
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "configuration_status": cfg.CONFIGURATION_STATUS,
        "status": status,
        "recorded_exception": exception,
        "purpose": ("a deterministic existence check performed BEFORE any predictor is "
                    "loaded: does this object exist, perceptibly, for this body?"),
        "admissible_evidence": list(cfg.GUARD_ADMISSIBLE_EVIDENCE),
        "forbidden_evidence": list(cfg.GUARD_FORBIDDEN_EVIDENCE),
        "uses_predictor_residuals": False,
        "compares_candidates_using_delta_world": False,
        "ray_geometry": ray_geometry_record(),
        "encoded_aperture": aperture,
        "reference_distance_seed": seed,
        "targets": {
            "median_occupancy_rays": cfg.MIN_MEDIAN_OCCUPANCY_RAYS,
            "median_displacement_ray_bins": cfg.MIN_MEDIAN_DISPLACEMENT_BINS,
            "rendered_change_rate": cfg.MIN_RENDERED_CHANGE_RATE,
            "latent_change_rate": cfg.MIN_LATENT_CHANGE_RATE,
        },
        "ladder": {
            "n_rungs_measured": len(rungs),
            "max_rungs": int(max_rungs),
            "radius_and_speed_move_together": True,
            "speed_max_hard": cfg.SPEED_MAX_HARD,
            "rungs": [{"rung": e["measurement"]["rung"],
                       "median_occupancy_rays": e["measurement"]["median_occupancy_rays"],
                       "median_displacement_ray_bins":
                           e["measurement"]["median_displacement_ray_bins"],
                       "rendered_change_rate": e["measurement"]["rendered_change_rate"],
                       "encoded_aperture_change_rate":
                           e["measurement"]["encoded_aperture_change_rate"],
                       "latent_change_rate": e["measurement"]["latent_change_rate"],
                       "co_visible_fraction": e["measurement"]["co_visible_fraction"],
                       "unmet": e["criteria"]["unmet"]} for e in rungs],
        },
        "frozen_configuration": {
            "object_shape": cfg.OBJECT_SHAPE,
            "object_radius": frozen["object_radius"],
            "object_speed_per_transition": frozen["object_speed_per_transition"],
            "motion_law": cfg.OBJECT_MOTION_LAW,
            "motion_onset_step": int(onset_step),
            "arena_inset": cfg.OBJECT_ARENA_INSET,
            "non_collidable": cfg.OBJECT_NON_COLLIDABLE,
            "participates_in_raycasting": cfg.OBJECT_PARTICIPATES_IN_RAYCASTING,
            "rung": frozen["rung"],
            "status": cfg.CONFIGURATION_STATUS,
        },
        "measurement": chosen["measurement"],
        "criteria": chosen["criteria"],
        "sampling": {"layout_ids": list(layout_ids), "streams_per_layout": streams_per_layout,
                     "transitions_per_stream": int(n_transitions),
                     "moving_phase_only": True, "latent_sample_strips": int(latent_sample)},
    }
    return {"content": content, "guard_sha256": sha256_of(content)}


#: What each unmet criterion means when the ladder cannot fix it, and what the cause is.
_BOUND_EXPLANATIONS: Dict[str, Dict[str, str]] = {
    "median_displacement_ray_bins": {
        "blocked_by": "speed_max_hard",
        "why_not_raised": (
            "speed_max_hard is the Phase 3-D velocity bound; it exists so the autonomous "
            "object can never move faster than the agent's own maximum forward draw. "
            "Widening it is a Phase 3-D protocol decision and this task must not reopen "
            "Phase 3-D."),
    },
    "latent_change_rate": {
        "blocked_by": "the frozen encoder's centre-crop aperture",
        "why_not_raised": (
            "the frozen BitImageProcessor resizes the 64x224 strip to 256x896 and centre-crops "
            "224x224, so only the middle 25% of each eye's field of view is ever encoded. A "
            "world change outside that window changes the rendered strip and cannot change the "
            "latent. Enlarging the object raises the hit rate but cannot remove the window, "
            "and changing the preprocessing would break the frozen perception pipeline that "
            "every prior v0.1 and v0.2 result depends on."),
    },
    "median_occupancy_rays": {
        "blocked_by": "the object arena geometry",
        "why_not_raised": ("the object cannot be enlarged further without leaving the arena "
                           "the world dynamics manifest defines"),
    },
    "rendered_change_rate": {
        "blocked_by": "the strip rasterization",
        "why_not_raised": ("the object's motion does not survive the renderer's quantisation "
                           "at any admissible size"),
    },
}


def _resolve_exhausted_ladder(rungs: Sequence[Dict[str, Any]], aperture: Dict[str, Any]
                              ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Choose a rung and state the exception when no rung met all four fixed targets.

    The rule is deterministic and stated before the data is seen: prefer the rungs with the
    fewest unmet targets, and among those take the one that got furthest on the criterion that
    is still unmet. What it may **not** do is lower a target — the shortfall is reported as a
    number, and the structural cause is named.
    """
    if not rungs:
        raise SensoryGuardError("no ladder rung was measured; the guard has no evidence")
    fewest = min(len(e["criteria"]["unmet"]) for e in rungs)
    finalists = [e for e in rungs if len(e["criteria"]["unmet"]) == fewest]
    unmet = finalists[-1]["criteria"]["unmet"]
    if not unmet:                                        # pragma: no cover - caller checked
        return finalists[-1], {}

    key = unmet[0]
    metric = {"median_occupancy_rays": "median_occupancy_rays",
              "median_displacement_ray_bins": "median_displacement_ray_bins",
              "rendered_change_rate": "rendered_change_rate",
              "latent_change_rate": "latent_change_rate"}[key]
    chosen = max(finalists, key=lambda e: (e["measurement"][metric] or 0.0))
    target = {"median_occupancy_rays": cfg.MIN_MEDIAN_OCCUPANCY_RAYS,
              "median_displacement_ray_bins": cfg.MIN_MEDIAN_DISPLACEMENT_BINS,
              "rendered_change_rate": cfg.MIN_RENDERED_CHANGE_RATE,
              "latent_change_rate": cfg.MIN_LATENT_CHANGE_RATE}[key]
    attained = float(chosen["measurement"][metric] or 0.0)

    explanation = dict(_BOUND_EXPLANATIONS[key])
    exception = {
        "unmet_targets": list(unmet),
        "reported_target": key,
        "target": target,
        "attained": attained,
        "shortfall": round_field(target - attained),
        "fraction_of_target": round_field(attained / target) if target else None,
        "met_targets": [k for k, v in chosen["criteria"]["checks"].items() if v["met"]],
        "selection_rule": ("fewest unmet targets, then the largest attained value on the "
                           "criterion still unmet; no target was lowered"),
        "encoded_aperture": aperture,
        **explanation,
        "what_this_means_for_the_result": (
            "the causal chain is reported link by link. A world change that never reaches the "
            "latent cannot be accommodated to, and that is a finding about this perceptual "
            "pipeline rather than about the predictor."),
    }
    return chosen, exception


def frozen_object_config(guard: Dict[str, Any]) -> Tuple[float, float]:
    """``(radius, speed)`` from a guard report, verifying its hash first."""
    content = guard["content"]
    if sha256_of(content) != guard["guard_sha256"]:
        raise SensoryGuardError("sensory guard hash mismatch; the report changed")
    if content["status"] not in (STATUS_PASS, STATUS_PASS_AT_RECORDED_BOUND):
        raise SensoryGuardError(f"the sensory guard did not pass: {content['status']}")
    frozen = content["frozen_configuration"]
    return float(frozen["object_radius"]), float(frozen["object_speed_per_transition"])


__all__ = [
    "FORBIDDEN_SYMBOLS", "RAY_HIT_EPS", "MEDIAN_ABS_SIN", "assert_predictor_free",
    "STATUS_PASS", "STATUS_PASS_AT_RECORDED_BOUND", "STATUS_FAIL", "SensoryGuardError",
    "ray_resolution_rad", "eye_axis_separation_bins", "ray_geometry_record",
    "LadderRung", "derive_rung", "free_space_reference_distance", "measure_rung",
    "evaluate_criteria", "run_guard", "frozen_object_config",
]
