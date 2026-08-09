"""One bounded exploratory Phase 3-D factorial run, and its conditional threshold check.

This is the smallest thing that can answer the question the phase exists to ask:

    Does matched autonomous world change produce a meaningful and reasonably consistent
    increase in prediction error for a frozen ``f_self``?

**Exploratory, and labelled as such.** Every world parameter here is an
``exploratory_candidate``: reversible, manifested, and hashed, but not frozen and not
approved. The run is discovery, it confirms nothing, and the sealed confirmatory split is
never touched.

**One rollout, five checkpoints.** The ``policy``, ``reset`` and ``world`` RNG domains are
block-independent, so a single matched transition set serves all five checkpoint blocks.
Rollout and encoding are therefore paid once and only the frozen forward pass repeats — which
is also what makes checkpoint-by-condition variation attributable to the checkpoint rather
than to its sample.

**Two things are measured that the raw factorial cannot show on its own.**

* *Co-location.* The reset pose is validated against the collision world, which excludes the
  non-collidable object, so the agent can end up inside it. Every transition records its
  minimum agent-object separation, and every result is reported twice: over all valid
  transitions, and with co-located transitions excluded.
* *Visible change.* Whether the moving object actually altered the agent's sensory input is
  read directly off the paired latents — identical strips encode to identical latents, so a
  latent difference is exactly a perceptual difference. No labelling subsystem is built.
"""

from __future__ import annotations

import math
import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from seed_world import phase3d_checkpoints as CK
from seed_world import phase3d_config as cfg
from seed_world import phase3d_dynamics as DYN
from seed_world import phase3d_factorial as FA
from seed_world import phase3d_layouts as PL
from seed_world import phase3d_resets as RS
from seed_world import phase3d_rollout as RO
from seed_world.morphology import PRIMARY_MORPHOLOGY
from seed_world.online_arms import V02BinocularArm
from seed_world.provenance import round_field, sha256_of

#: The status every parameter in :class:`ExploratoryConfig` carries. It is not "approved with
#: a different word": it means reversible, recorded, and explicitly not frozen.
CONFIGURATION_STATUS: str = "exploratory_candidate"


@dataclass(frozen=True)
class ExploratoryConfig:
    """The one bounded configuration this run uses. Reversible; manifested; not frozen."""

    # -- world ------------------------------------------------------------------
    object_count: int = 1
    object_shape: str = "opaque_circle"
    object_radius_in_D: float = 0.25
    motion: str = "constant_linear_velocity"
    object_speed_in_D: float = 0.05
    initial_direction: str = "uniform from world RNG"
    boundary_response: str = "deterministic_specular_reflection"
    arena_inset: float = 1.0
    agent_object_physical_collision: bool = False
    binocular_raycast_participation: bool = True
    occlusion: bool = True

    # -- exposure ---------------------------------------------------------------
    streams_per_layout: int = 4
    transitions_per_stream: int = 64
    n_discovery_layouts: int = 4
    n_calibration_layouts: int = 4
    reset_interval: int = cfg.CANDIDATE_RESET_INTERVAL

    # -- analysis ---------------------------------------------------------------
    static_percentile: float = 95.0

    @property
    def body_diameter(self) -> float:
        return float(PRIMARY_MORPHOLOGY.diameter)

    @property
    def object_radius(self) -> float:
        return self.object_radius_in_D * self.body_diameter

    @property
    def object_speed(self) -> float:
        return self.object_speed_in_D * self.body_diameter

    @property
    def co_location_distance(self) -> float:
        """Centre separation below which the agent disc overlaps the object."""
        return float(PRIMARY_MORPHOLOGY.radius) + self.object_radius

    def dynamics_factory(self):
        """A fresh dynamics instance per branch, so neither branch can share mutable state."""
        def make() -> DYN.AutonomousDynamics:
            return DYN.ConstantVelocityReflecting(
                shape=DYN.ConstantVelocityReflecting.SHAPE_CIRCLE,
                radius=self.object_radius,
                speed_min=self.object_speed, speed_max=self.object_speed,
                arena_inset=self.arena_inset)
        return make

    def reset_policy(self) -> RS.ResetPolicy:
        return RS.ResetPolicy(policy=RS.POLICY_PERIODIC, interval=self.reset_interval)

    def record(self) -> Dict[str, Any]:
        content = {
            "configuration_status": CONFIGURATION_STATUS,
            "frozen": False,
            "approved": False,
            "world": {
                "object_count": self.object_count,
                "object_shape": self.object_shape,
                "object_radius_in_D": self.object_radius_in_D,
                "object_radius": round_field(self.object_radius),
                "motion": self.motion,
                "object_speed_in_D": self.object_speed_in_D,
                "object_speed_per_transition": round_field(self.object_speed),
                "initial_direction": self.initial_direction,
                "boundary_response": self.boundary_response,
                "arena_inset": round_field(self.arena_inset),
                "agent_object_physical_collision": self.agent_object_physical_collision,
                "binocular_raycast_participation": self.binocular_raycast_participation,
                "occlusion": self.occlusion,
                "body_diameter_D": round_field(self.body_diameter),
            },
            "exposure": {
                "streams_per_layout": self.streams_per_layout,
                "transitions_per_stream": self.transitions_per_stream,
                "transitions_per_layout": self.streams_per_layout * self.transitions_per_stream,
                "n_discovery_layouts": self.n_discovery_layouts,
                "n_calibration_layouts": self.n_calibration_layouts,
                "unit": "evaluated transitions",
                "shared_across_checkpoint_blocks": True,
            },
            "resets": {"policy": RS.POLICY_PERIODIC, "interval": self.reset_interval,
                       "redesigned_for_this_run": False},
            "analysis": {"static_percentile": self.static_percentile},
            "co_location_distance": round_field(self.co_location_distance),
            "note": ("every value here is an exploratory candidate: reversible, recorded, and "
                     "explicitly NOT frozen and NOT approved"),
        }
        return {"content": content, "config_sha256": sha256_of(content)}


# ---------------------------------------------------------------------------
# Per-transition god's-eye annotations.
# ---------------------------------------------------------------------------

def _separation(pose: Tuple[float, float, float], obj: Dict[str, Any]) -> float:
    return math.hypot(pose[0] - float(obj["x"]), pose[1] - float(obj["y"]))


class _VisibilityProbe:
    """Per-branch object visibility by raycasting. God's-eye only; never a model input.

    ``visible_change`` says the two branches *differed*; it cannot say which branch had the
    object in view. That distinction is what separates a genuine result from a selection
    asymmetry: the static branch pins the object at one place for a whole stream while the
    moving branch spreads it along a trajectory, so a subset selected on "the branches differ"
    can be systematically enriched for one branch having the object and the other not.

    A ray is "on the object" when it returns a shorter range against the perception world than
    against the object-free collision world. The object-free cast depends on neither branch nor
    step, so it is computed once per pose and reused — which keeps this cheap relative to
    encoding (raycasting is pure NumPy; the encoder is the expensive stage).
    """

    def __init__(self, worlds: PW.BranchWorlds, morphology=PRIMARY_MORPHOLOGY):
        self.worlds = worlds
        self.morphology = morphology
        self._bare: Dict[Tuple[float, float, float], np.ndarray] = {}

    def _cast(self, world, pose: Tuple[float, float, float]) -> np.ndarray:
        from seed_world.binocular import sample_binocular
        from seed_world.pose import BodyPose
        p = sample_binocular(world, BodyPose(x=pose[0], y=pose[1], heading=pose[2]),
                             self.morphology)
        return np.concatenate([np.asarray(p.left.distances, dtype=float),
                               np.asarray(p.right.distances, dtype=float)])

    def n_rays_on_object(self, branch: str, step: int,
                         pose: Tuple[float, float, float]) -> int:
        key = (pose[0], pose[1], pose[2])
        if key not in self._bare:
            self._bare[key] = self._cast(self.worlds.collision_world, pose)
        with_obj = self._cast(self.worlds.perception_world(branch, step), pose)
        return int((with_obj < self._bare[key] - 1e-9).sum())


def annotate_transitions(paired: RO.PairedStream, static: RO.ModelBatch,
                         moving: RO.ModelBatch, config: ExploratoryConfig
                         ) -> List[Dict[str, Any]]:
    """God's-eye annotations per matched pair. Sidecar only; never a predictor input.

    ``visible_change`` is read off the latents rather than labelled: the perception pipeline
    is deterministic, so identical strips encode to identical latents and any difference
    between the branches *is* a difference in what the agent saw. ``visible_static`` and
    ``visible_moving`` are measured separately by :class:`_VisibilityProbe`, so the symmetric
    "visible in BOTH branches" subset can be analysed on its own.
    """
    probe_s = _VisibilityProbe(paired.static.worlds)
    probe_m = _VisibilityProbe(paired.moving.worlds)
    rows: List[Dict[str, Any]] = []
    for i, (s, m) in enumerate(zip(paired.static.transitions, paired.moving.transitions)):
        rays_s = max(probe_s.n_rays_on_object(cfg.BRANCH_STATIC, s.timestep, s.pose_t),
                     probe_s.n_rays_on_object(cfg.BRANCH_STATIC, s.timestep + 1, s.pose_t1))
        rays_m = max(probe_m.n_rays_on_object(cfg.BRANCH_MOVING, m.timestep, m.pose_t),
                     probe_m.n_rays_on_object(cfg.BRANCH_MOVING, m.timestep + 1, m.pose_t1))
        seps = [_separation(m.pose_t, m.object_state_t),
                _separation(m.pose_t1, m.object_state_t1)]
        static_seps = [_separation(s.pose_t, s.object_state_t),
                       _separation(s.pose_t1, s.object_state_t1)]
        min_sep = min(seps + static_seps)
        delta_t = float(np.max(np.abs(
            np.concatenate([static.z_left_t[i] - moving.z_left_t[i],
                            static.z_right_t[i] - moving.z_right_t[i]]))))
        delta_t1 = float(np.max(np.abs(
            np.concatenate([static.z_left_t1[i] - moving.z_left_t1[i],
                            static.z_right_t1[i] - moving.z_right_t1[i]]))))
        rows.append({
            "pair_id": s.pair_id,
            "layout_id": s.layout_id,
            "stream_id": s.stream_id,
            "timestep": s.timestep,
            "episode_index": s.episode_index,
            "collision": bool(s.collision),
            "min_agent_object_separation": round_field(min_sep),
            "co_located": bool(min_sep < config.co_location_distance),
            "latent_delta_t": delta_t,
            "latent_delta_t1": delta_t1,
            "visible_change": bool(delta_t > 0.0 or delta_t1 > 0.0),
            "n_rays_on_object_static": rays_s,
            "n_rays_on_object_moving": rays_m,
            "visible_static": bool(rays_s > 0),
            "visible_moving": bool(rays_m > 0),
            "visible_both": bool(rays_s > 0 and rays_m > 0),
            "visible_static_only": bool(rays_s > 0 and rays_m == 0),
            "visible_moving_only": bool(rays_m > 0 and rays_s == 0),
        })
    return rows


# ---------------------------------------------------------------------------
# Rolling and encoding one split.
# ---------------------------------------------------------------------------

@dataclass
class SplitData:
    """The matched, encoded transition set for one split — computed once, reused per block."""

    split: str
    layout_ids: List[str]
    pair_ids: List[str] = field(default_factory=list)
    static: Optional[RO.ModelBatch] = None
    moving: Optional[RO.ModelBatch] = None
    annotations: List[Dict[str, Any]] = field(default_factory=list)
    per_layout: Dict[str, Tuple[int, int]] = field(default_factory=dict)
    streams: List[RO.PairedStream] = field(default_factory=list)

    def __len__(self) -> int:
        return len(self.pair_ids)


def build_split_data(bank, split: str, config: ExploratoryConfig, encoder, *,
                     n_layouts: int, progress=None) -> SplitData:
    """Roll and encode one split's paired transitions once, for every checkpoint block."""
    arm = V02BinocularArm()
    policy = config.reset_policy()
    layout_ids = PL.split_layout_ids(bank, split)[:n_layouts]
    data = SplitData(split=split, layout_ids=list(layout_ids))

    s_parts: List[RO.ModelBatch] = []
    m_parts: List[RO.ModelBatch] = []
    cursor = 0
    for lid in layout_ids:
        layout = PL.open_layout(bank, lid, allowed_splits=(split,))
        start = cursor
        for k in range(config.streams_per_layout):
            ps = RO.pair_stream(layout=layout, split=split, stream_id=k,
                                n_transitions=config.transitions_per_stream,
                                reset_policy=policy,
                                dynamics_factory=config.dynamics_factory(), arm=arm)
            sb = RO.encode_rollout(ps.static, encoder, arm=arm, allow_batch=False)
            mb = RO.encode_rollout(ps.moving, encoder, arm=arm, allow_batch=False)
            data.streams.append(ps)
            data.pair_ids.extend(ps.pair_ids)
            data.annotations.extend(annotate_transitions(ps, sb, mb, config))
            s_parts.append(sb)
            m_parts.append(mb)
            cursor += len(ps)
            if progress:
                progress(split, lid, k, cursor)
        data.per_layout[lid] = (start, cursor)

    data.static = _concat(s_parts)
    data.moving = _concat(m_parts)
    RO.assert_unique_transition_ids(data.streams)
    FA.assert_matched(data.static, data.moving, data.pair_ids)
    return data


def _concat(parts: Sequence[RO.ModelBatch]) -> RO.ModelBatch:
    out = RO.ModelBatch(
        z_left_t=np.concatenate([p.z_left_t for p in parts]),
        z_right_t=np.concatenate([p.z_right_t for p in parts]),
        action_t=np.concatenate([p.action_t for p in parts]),
        z_left_t1=np.concatenate([p.z_left_t1 for p in parts]),
        z_right_t1=np.concatenate([p.z_right_t1 for p in parts]))
    RO.assert_payload_clean(out)
    return out


def _slice(batch: RO.ModelBatch, lo: int, hi: int) -> RO.ModelBatch:
    return RO.ModelBatch(z_left_t=batch.z_left_t[lo:hi], z_right_t=batch.z_right_t[lo:hi],
                         action_t=batch.action_t[lo:hi], z_left_t1=batch.z_left_t1[lo:hi],
                         z_right_t1=batch.z_right_t1[lo:hi])


# ---------------------------------------------------------------------------
# The factorial, per checkpoint block and per layout.
# ---------------------------------------------------------------------------

def run_factorial(data: SplitData, predictors: Sequence[CK.FrozenPredictor]
                  ) -> List[FA.FactorialCells]:
    """Evaluate the four raw cells for every (checkpoint block, layout) unit."""
    cells: List[FA.FactorialCells] = []
    fingerprints = [p.fingerprint() for p in predictors]
    for predictor in predictors:
        for lid, (lo, hi) in data.per_layout.items():
            cells.append(FA.evaluate_cells(
                predictor, static=_slice(data.static, lo, hi),
                moving=_slice(data.moving, lo, hi), pair_ids=data.pair_ids[lo:hi],
                split=data.split, layout_id=lid))
    CK.assert_no_state_change(list(predictors), fingerprints)
    return cells


def _mask_stats(err: np.ndarray, mask: np.ndarray) -> Dict[str, Any]:
    sel = err[mask]
    return {"n": int(mask.sum()),
            "mean": float(np.mean(sel)) if sel.size else float("nan")}


def summarize(cells: Sequence[FA.FactorialCells], data: SplitData) -> Dict[str, Any]:
    """Overall, by-layout and by-checkpoint ``Delta_world``, with the co-location sensitivity.

    Layout and checkpoint identities stay explicit throughout, and individual transitions are
    never treated as independent experimental replicates: the aggregates below are unweighted
    means over (checkpoint block, layout) units, and the transition-level arrays exist only to
    support the co-location sensitivity and the threshold check.
    """
    co_located = np.asarray([a["co_located"] for a in data.annotations], dtype=bool)
    visible = np.asarray([a["visible_change"] for a in data.annotations], dtype=bool)
    # The symmetric subset: the object is in view in BOTH branches, so neither branch is
    # advantaged by simply having no object to predict. This is the comparison that
    # distinguishes a genuine effect of autonomous motion from a selection asymmetry.
    both_vis = np.asarray([a.get("visible_both", False) for a in data.annotations], dtype=bool)
    keep = ~co_located

    per_unit: List[Dict[str, Any]] = []
    for c in cells:
        lo, hi = data.per_layout[c.layout_id]
        unit_keep = keep[lo:hi]
        unit_visible = visible[lo:hi]
        unit_both = both_vis[lo:hi]
        raw = {k: float(c.cell_means[k]) for k in cfg.CELLS}
        excl = {k: float(np.mean(c.per_transition[k][unit_keep]))
                if unit_keep.any() else float("nan") for k in cfg.CELLS}
        # Restricted to transitions where the object actually altered what the agent saw.
        # Without this, a Delta_world computed over every transition is diluted by however
        # many transitions the object was invisible in — which is a fact about the world
        # configuration, not about the predictor.
        vis = {k: float(np.mean(c.per_transition[k][unit_visible]))
               if unit_visible.any() else float("nan") for k in cfg.CELLS}
        bothc = {k: float(np.mean(c.per_transition[k][unit_both]))
                 if unit_both.any() else float("nan") for k in cfg.CELLS}
        per_unit.append({
            "n_visible_change": int(unit_visible.sum()),
            "n_visible_both": int(unit_both.sum()),
            "cells_visible_both": bothc,
            "contrasts_visible_both": (FA.contrasts(bothc) if unit_both.any()
                                       else {k: float("nan") for k in cfg.CONTRASTS}),
            "cells_visible_change_only": vis,
            "contrasts_visible_change_only": (FA.contrasts(vis) if unit_visible.any()
                                              else {k: float("nan") for k in cfg.CONTRASTS}),
            "checkpoint_identity": c.checkpoint_identity,
            "block_id": c.checkpoint_identity["block_id"],
            "formal_replicate": c.checkpoint_identity["formal_replicate"],
            "selected_update": c.checkpoint_identity["selected_update"],
            "right_censored": c.checkpoint_identity["right_censored"],
            "layout_id": c.layout_id,
            "split": c.split,
            "n_transitions": c.n_transitions,
            "n_co_located": int(co_located[lo:hi].sum()),
            "cells": raw,
            "contrasts": FA.contrasts(raw),
            "cells_excluding_co_located": excl,
            "contrasts_excluding_co_located": FA.contrasts(excl),
            "delta_world_relative_to_E_SC": (
                (raw[cfg.CELL_MC] - raw[cfg.CELL_SC]) / raw[cfg.CELL_SC]
                if raw[cfg.CELL_SC] else float("nan")),
        })

    def agg(rows, key, sub="contrasts"):
        return float(np.mean([r[sub][key] for r in rows])) if rows else float("nan")

    by_layout: Dict[str, Any] = {}
    for lid in data.per_layout:
        rows = [r for r in per_unit if r["layout_id"] == lid]
        vis_rows = [r for r in rows if r["n_visible_change"] > 0]
        by_layout[lid] = {
            "n_units": len(rows),
            "n_visible_change": int(sum(r["n_visible_change"] for r in rows)),
            "cells": {k: float(np.mean([r["cells"][k] for r in rows])) for k in cfg.CELLS},
            "contrasts": {k: agg(rows, k) for k in cfg.CONTRASTS},
            "contrasts_excluding_co_located": {
                k: agg(rows, k, "contrasts_excluding_co_located") for k in cfg.CONTRASTS},
            "contrasts_visible_change_only": (
                {k: agg(vis_rows, k, "contrasts_visible_change_only") for k in cfg.CONTRASTS}
                if vis_rows else {k: float("nan") for k in cfg.CONTRASTS}),
            "delta_world_relative_to_E_SC": float(np.mean(
                [r["delta_world_relative_to_E_SC"] for r in rows])),
        }

    by_checkpoint: Dict[str, Any] = {}
    for block in sorted({r["block_id"] for r in per_unit}):
        rows = [r for r in per_unit if r["block_id"] == block]
        vis_rows = [r for r in rows if r["n_visible_change"] > 0]
        by_checkpoint[block] = {
            "checkpoint_identity": rows[0]["checkpoint_identity"],
            "n_units": len(rows),
            "n_visible_change": int(sum(r["n_visible_change"] for r in rows)),
            "cells": {k: float(np.mean([r["cells"][k] for r in rows])) for k in cfg.CELLS},
            "contrasts": {k: agg(rows, k) for k in cfg.CONTRASTS},
            "contrasts_excluding_co_located": {
                k: agg(rows, k, "contrasts_excluding_co_located") for k in cfg.CONTRASTS},
            "contrasts_visible_change_only": (
                {k: agg(vis_rows, k, "contrasts_visible_change_only") for k in cfg.CONTRASTS}
                if vis_rows else {k: float("nan") for k in cfg.CONTRASTS}),
            "contrasts_visible_both": (
                {k: agg([r for r in rows if r["n_visible_both"] > 0], k,
                        "contrasts_visible_both") for k in cfg.CONTRASTS}
                if any(r["n_visible_both"] > 0 for r in rows)
                else {k: float("nan") for k in cfg.CONTRASTS}),
            "n_visible_both": int(sum(r["n_visible_both"] for r in rows)),
            "delta_world_relative_to_E_SC": float(np.mean(
                [r["delta_world_relative_to_E_SC"] for r in rows])),
        }

    overall_cells = {k: float(np.mean([r["cells"][k] for r in per_unit])) for k in cfg.CELLS}
    overall = FA.contrasts(overall_cells)
    overall_excl_cells = {k: float(np.mean([r["cells_excluding_co_located"][k]
                                            for r in per_unit])) for k in cfg.CELLS}
    both_units = [r for r in per_unit if r["n_visible_both"] > 0]
    overall_both_cells = ({k: float(np.mean([r["cells_visible_both"][k]
                                             for r in both_units])) for k in cfg.CELLS}
                          if both_units else {k: float("nan") for k in cfg.CELLS})
    vis_units = [r for r in per_unit if r["n_visible_change"] > 0]
    overall_vis_cells = ({k: float(np.mean([r["cells_visible_change_only"][k]
                                            for r in vis_units])) for k in cfg.CELLS}
                         if vis_units else {k: float("nan") for k in cfg.CELLS})

    dw = cfg.CONTRAST_DELTA_WORLD
    layouts_positive = sum(1 for v in by_layout.values() if v["contrasts"][dw] > 0)
    blocks_positive = sum(1 for v in by_checkpoint.values() if v["contrasts"][dw] > 0)

    return {
        "split": data.split,
        "n_units": len(per_unit),
        "n_layouts": len(by_layout),
        "n_checkpoints": len(by_checkpoint),
        "n_matched_pairs": len(data),
        "n_co_located": int(co_located.sum()),
        "co_located_fraction": float(co_located.mean()) if co_located.size else 0.0,
        "n_visible_change": int(sum(a["visible_change"] for a in data.annotations)),
        "visible_change_fraction": float(np.mean(
            [a["visible_change"] for a in data.annotations])) if data.annotations else 0.0,
        "cells": overall_cells,
        "cells_excluding_co_located": overall_excl_cells,
        "cells_visible_change_only": overall_vis_cells,
        "cells_visible_both_branches": overall_both_cells,
        "contrasts": overall,
        "contrasts_excluding_co_located": FA.contrasts(overall_excl_cells),
        "contrasts_visible_change_only": (FA.contrasts(overall_vis_cells) if vis_units
                                          else {k: float("nan") for k in cfg.CONTRASTS}),
        "contrasts_visible_both_branches": (FA.contrasts(overall_both_cells) if both_units
                                            else {k: float("nan") for k in cfg.CONTRASTS}),
        "visibility_breakdown": {
            "n_visible_static": int(sum(a.get("visible_static", False)
                                        for a in data.annotations)),
            "n_visible_moving": int(sum(a.get("visible_moving", False)
                                        for a in data.annotations)),
            "n_visible_both": int(both_vis.sum()),
            "n_visible_static_only": int(sum(a.get("visible_static_only", False)
                                             for a in data.annotations)),
            "n_visible_moving_only": int(sum(a.get("visible_moving_only", False)
                                             for a in data.annotations)),
            "note": ("a large static-only vs moving-only imbalance would mean the "
                     "visible-change subset selects asymmetrically between branches, which "
                     "would explain a negative Delta_world without any real effect of "
                     "autonomous motion"),
        },
        "visible_change_note": (
            "the visible-change subset is every transition whose paired latents differ "
            "between branches. A Delta_world over ALL transitions is diluted by the "
            "transitions in which the object was never in view, which is a property of the "
            "world configuration rather than of the predictor"),
        "delta_world_relative_to_E_SC": (
            overall[dw] / overall_cells[cfg.CELL_SC] if overall_cells[cfg.CELL_SC] else
            float("nan")),
        "by_layout": by_layout,
        "by_checkpoint": by_checkpoint,
        "units": per_unit,
        "consistency": {
            "delta_world_positive_overall": bool(overall[dw] > 0),
            "layouts_positive": layouts_positive,
            "layouts_total": len(by_layout),
            "layouts_majority_positive": bool(layouts_positive * 2 > len(by_layout)),
            "checkpoints_positive": blocks_positive,
            "checkpoints_total": len(by_checkpoint),
            "checkpoints_majority_positive": bool(blocks_positive * 2 > len(by_checkpoint)),
            "survives_co_location_exclusion": bool(
                FA.contrasts(overall_excl_cells)[dw] > 0),
            "criterion": ("exploratory engineering criterion, NOT a confirmatory hypothesis: "
                          "Delta_world > 0 overall, positive in a majority of layouts and a "
                          "majority of checkpoints, and not dependent on co-located "
                          "transitions alone"),
        },
        "aggregation_note": ("means are unweighted over (checkpoint block, layout) units; "
                             "individual transitions are NOT independent replicates"),
    }


def qualifies(summary: Dict[str, Any]) -> bool:
    """The exploratory carry-forward criterion, evaluated in one place."""
    c = summary["consistency"]
    return bool(c["delta_world_positive_overall"] and c["layouts_majority_positive"]
                and c["checkpoints_majority_positive"]
                and c["survives_co_location_exclusion"])


# ---------------------------------------------------------------------------
# The conditional fixed-threshold check.
# ---------------------------------------------------------------------------

def _auroc(pos: np.ndarray, neg: np.ndarray) -> float:
    """AUROC via the rank-sum identity, ties counted as half. No external dependency."""
    if pos.size == 0 or neg.size == 0:
        return float("nan")
    values = np.concatenate([pos, neg])
    order = np.argsort(values, kind="mergesort")
    ordinal = np.empty(order.size, dtype=float)
    ordinal[order] = np.arange(1, order.size + 1, dtype=float)
    # Average the ordinal ranks within each tie group, or the Mann-Whitney identity below
    # would be biased whenever two transitions score identically.
    _, inv, counts = np.unique(values, return_inverse=True, return_counts=True)
    sums = np.zeros(counts.size)
    np.add.at(sums, inv, ordinal)
    ranks = (sums / counts)[inv]
    return float((ranks[:pos.size].sum() - pos.size * (pos.size + 1) / 2.0)
                 / (pos.size * neg.size))


def threshold_evaluation(calibration_cells: Sequence[FA.FactorialCells],
                         discovery_cells: Sequence[FA.FactorialCells],
                         discovery: SplitData, config: ExploratoryConfig) -> Dict[str, Any]:
    """Fix a threshold on calibration static residuals; apply it ONCE to held-out discovery.

    The threshold is the ``static_percentile`` of the calibration static-correct residual
    distribution, per checkpoint block. It is never refitted on discovery data, and the score
    is a residual — **not** a probability, and it is not described as one anywhere.
    """
    visible = np.asarray([a["visible_change"] for a in discovery.annotations], dtype=bool)
    co_located = np.asarray([a["co_located"] for a in discovery.annotations], dtype=bool)

    per_block: Dict[str, Any] = {}
    for block in sorted({c.checkpoint_identity["block_id"] for c in calibration_cells}):
        cal = [c for c in calibration_cells if c.checkpoint_identity["block_id"] == block]
        dis = [c for c in discovery_cells if c.checkpoint_identity["block_id"] == block]
        if not cal or not dis:
            continue
        cal_static = np.concatenate([c.per_transition[cfg.CELL_SC] for c in cal])
        threshold = float(np.percentile(cal_static, config.static_percentile))

        static_scores = np.empty(len(discovery), dtype=float)
        moving_scores = np.empty(len(discovery), dtype=float)
        for c in dis:
            lo, hi = discovery.per_layout[c.layout_id]
            static_scores[lo:hi] = c.per_transition[cfg.CELL_SC]
            moving_scores[lo:hi] = c.per_transition[cfg.CELL_MC]

        by_layout = {}
        for lid, (lo, hi) in discovery.per_layout.items():
            by_layout[lid] = {
                "static_false_positive_rate": float(np.mean(static_scores[lo:hi] > threshold)),
                "moving_detection_rate": float(np.mean(moving_scores[lo:hi] > threshold)),
                "auroc": _auroc(moving_scores[lo:hi], static_scores[lo:hi]),
            }

        entry = {
            "checkpoint_identity": cal[0].checkpoint_identity,
            "threshold": threshold,
            "threshold_source": (f"{config.static_percentile}th percentile of the CALIBRATION "
                                 "static-correct residual distribution"),
            "refitted_on_discovery": False,
            "n_calibration_transitions": int(cal_static.size),
            "n_discovery_transitions": int(static_scores.size),
            "static_false_positive_rate": float(np.mean(static_scores > threshold)),
            "moving_detection_rate": float(np.mean(moving_scores > threshold)),
            "auroc_static_vs_moving": _auroc(moving_scores, static_scores),
            "score_distribution": {
                "static": _distribution(static_scores),
                "moving": _distribution(moving_scores),
            },
            "by_layout": by_layout,
            "visible_change_subset": {
                "n": int(visible.sum()),
                "moving_detection_rate": (float(np.mean(moving_scores[visible] > threshold))
                                          if visible.any() else float("nan")),
                "auroc_static_vs_moving": (_auroc(moving_scores[visible],
                                                  static_scores[visible])
                                           if visible.any() else float("nan")),
                "definition": ("transitions whose paired latents differ between branches; the "
                               "perception pipeline is deterministic, so a latent difference "
                               "IS a difference in what the agent saw"),
            },
            "excluding_co_located": {
                "n": int((~co_located).sum()),
                "static_false_positive_rate": float(
                    np.mean(static_scores[~co_located] > threshold)),
                "moving_detection_rate": float(
                    np.mean(moving_scores[~co_located] > threshold)),
                "auroc_static_vs_moving": _auroc(moving_scores[~co_located],
                                                 static_scores[~co_located]),
            },
        }
        per_block[block] = entry

    blocks = list(per_block.values())
    return {
        "schema": "phase3d_threshold_evaluation",
        "score_is_a_residual_not_a_probability": True,
        "static_percentile": config.static_percentile,
        "per_checkpoint": per_block,
        "overall": {
            "static_false_positive_rate": float(np.mean(
                [b["static_false_positive_rate"] for b in blocks])) if blocks else float("nan"),
            "moving_detection_rate": float(np.mean(
                [b["moving_detection_rate"] for b in blocks])) if blocks else float("nan"),
            "auroc_static_vs_moving": float(np.mean(
                [b["auroc_static_vs_moving"] for b in blocks])) if blocks else float("nan"),
            "visible_change_detection_rate": float(np.mean(
                [b["visible_change_subset"]["moving_detection_rate"] for b in blocks]))
                if blocks else float("nan"),
        },
        "interpretation_limit": (
            "this establishes only whether a preliminary action-conditioned unexpected-change "
            "signal is usable in this bounded environment; it does NOT establish complete "
            "self/world individuation, and Phase 3-D confirms nothing"),
    }


def _distribution(x: np.ndarray) -> Dict[str, float]:
    return {"n": int(x.size), "mean": float(np.mean(x)), "std": float(np.std(x)),
            "min": float(np.min(x)), "p05": float(np.percentile(x, 5)),
            "p25": float(np.percentile(x, 25)), "median": float(np.median(x)),
            "p75": float(np.percentile(x, 75)), "p95": float(np.percentile(x, 95)),
            "max": float(np.max(x))}


__all__ = [
    "CONFIGURATION_STATUS", "ExploratoryConfig", "annotate_transitions", "SplitData",
    "build_split_data", "run_factorial", "summarize", "qualifies", "threshold_evaluation",
]
