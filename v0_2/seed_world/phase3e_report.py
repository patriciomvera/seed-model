"""Turning residual time series into the six numbers the phase was run to obtain.

Everything here is computed from **pre-update** residuals — the error each model made on a
transition using the parameters it held *before* that transition taught it anything. A metric
computed from post-update predictions would be measuring memorisation of the sample it is
scored on, which is a different and much easier question.

The reported windows are fixed in :mod:`seed_world.phase3e_config` and are never chosen after
looking at a curve:

======================  ======================================================
static baseline         the whole static phase, before the object ever moves
shock                   the first few transitions after motion onset
early moving            the first moving window
late moving             the last moving window
cumulative moving       the whole moving phase
======================  ======================================================

**The experimental units are (checkpoint, layout, stream).** Every aggregate below is an
unweighted mean over those units. Individual transitions are never treated as independent
replicates: they are serially dependent by construction, and the online model changes between
each of them.

**Resets are reported twice.** A periodic reset teleports the agent, so the transition right
after one carries a large perceptual jump that has nothing to do with the object. Every
window statistic is therefore given as measured *and* with post-reset transitions removed.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from seed_world import phase3e_config as cfg
from seed_world.phase3e_online import StreamResult
from seed_world.provenance import round_field

#: The windows, in reporting order.
WINDOWS: Tuple[Tuple[str, Tuple[int, int]], ...] = (
    ("static", cfg.STATIC_WINDOW),
    ("shock", cfg.SHOCK_WINDOW),
    ("early_moving", cfg.EARLY_WINDOW),
    ("late_moving", cfg.LATE_WINDOW),
    ("cumulative_moving", cfg.MOVING_WINDOW),
)


def _window_mean(series: np.ndarray, window: Tuple[int, int],
                 keep: Optional[np.ndarray] = None) -> float:
    lo, hi = window
    seg = np.asarray(series, dtype=float)[lo:hi]
    if keep is not None:
        seg = seg[np.asarray(keep, dtype=bool)[lo:hi]]
    seg = seg[np.isfinite(seg)]
    return float(seg.mean()) if seg.size else float("nan")


def _recovery(early: float, late: float, static: float) -> Tuple[float, float]:
    """``(recovery, recovery_fraction)``.

    ``recovery`` is the raw early-to-late drop. ``recovery_fraction`` expresses it as a share
    of the motion-induced excess ``early - static``: 1.0 would mean the residual returned all
    the way to the static baseline, and the phase explicitly does **not** require that. The
    fraction is undefined — and reported as NaN rather than clipped — when motion produced no
    excess to recover from, because a ratio against a non-positive denominator would be an
    artifact rather than a measurement.
    """
    excess = early - static
    if not np.isfinite(excess) or excess <= 0.0:
        return early - late, float("nan")
    return early - late, (early - late) / excess


def unit_metrics(result: StreamResult) -> Dict[str, Any]:
    """The full metric set for one (checkpoint, layout, stream) unit."""
    keep = ~np.asarray(result.post_reset, dtype=bool)
    out: Dict[str, Any] = {
        "unit_id": result.unit_id,
        "checkpoint_identity": result.checkpoint_identity,
        "block_id": result.checkpoint_identity["block_id"],
        "layout_id": result.layout_id,
        "split": result.split,
        "stream_id": result.stream_id,
        "n_transitions": int(np.asarray(result.residual_online).size),
        "motion_onset_step": result.onset_step,
        "n_post_reset_transitions": int(np.asarray(result.post_reset).sum()),
    }

    for model, series in (("online", result.residual_online),
                          ("anchor", result.residual_anchor)):
        windows = {name: _window_mean(series, w) for name, w in WINDOWS}
        excl = {name: _window_mean(series, w, keep) for name, w in WINDOWS}
        recovery, fraction = _recovery(windows["early_moving"], windows["late_moving"],
                                       windows["static"])
        recovery_x, fraction_x = _recovery(excl["early_moving"], excl["late_moving"],
                                           excl["static"])
        out[model] = {
            "static_baseline": windows["static"],
            "shock": windows["shock"],
            "shock_increase_over_static": windows["shock"] - windows["static"],
            "early_moving": windows["early_moving"],
            "late_moving": windows["late_moving"],
            "cumulative_moving": windows["cumulative_moving"],
            "early_to_late_recovery": recovery,
            "recovery_fraction": fraction,
            "moving_excess_over_static": windows["cumulative_moving"] - windows["static"],
            "excluding_post_reset": {
                **{k: excl[k] for k, _ in WINDOWS},
                "shock_increase_over_static": excl["shock"] - excl["static"],
                "early_to_late_recovery": recovery_x,
                "recovery_fraction": fraction_x,
            },
        }

    # The stratification the sensory guard's shortfall demands. The frozen encoder receives
    # only the middle 25% of each eye, so most of the object's motion never reaches the latent
    # at all. Restricted to the transitions where it DID, the same windows answer the same
    # question without the dilution. The static window is deliberately absent: by construction
    # the object does not move before the onset, so no static transition can be in this subset.
    hit = np.asarray(result.aperture_change, dtype=bool)
    out["n_transitions_reaching_the_encoded_aperture"] = int(hit.sum())
    out["encoded_aperture_change_rate_moving"] = (
        float(hit[cfg.MOTION_ONSET_STEP:].mean()) if hit.size > cfg.MOTION_ONSET_STEP
        else float("nan"))
    for model, series in (("online", result.residual_online),
                          ("anchor", result.residual_anchor)):
        windows = {name: _window_mean(series, w, hit)
                   for name, w in WINDOWS if name != "static"}
        recovery, fraction = _recovery(windows["early_moving"], windows["late_moving"],
                                       out[model]["static_baseline"])
        out[model]["reaching_the_encoded_aperture"] = {
            **windows,
            "n_early": int(hit[cfg.EARLY_WINDOW[0]:cfg.EARLY_WINDOW[1]].sum()),
            "n_late": int(hit[cfg.LATE_WINDOW[0]:cfg.LATE_WINDOW[1]].sum()),
            "n_moving": int(hit[cfg.MOVING_WINDOW[0]:cfg.MOVING_WINDOW[1]].sum()),
            "shock_increase_over_static": windows["shock"] - out[model]["static_baseline"],
            "early_to_late_recovery": recovery,
            "recovery_fraction": fraction,
            "static_window_omitted": ("the object does not move before the onset, so no "
                                      "static transition can reach the encoded aperture"),
        }
    out["late_anchor_minus_online_reaching_the_encoded_aperture"] = (
        out["anchor"]["reaching_the_encoded_aperture"]["late_moving"]
        - out["online"]["reaching_the_encoded_aperture"]["late_moving"])

    out["late_anchor_minus_online"] = out["anchor"]["late_moving"] - out["online"]["late_moving"]
    out["cumulative_anchor_minus_online"] = (out["anchor"]["cumulative_moving"]
                                             - out["online"]["cumulative_moving"])
    out["static_anchor_minus_online"] = (out["anchor"]["static_baseline"]
                                         - out["online"]["static_baseline"])
    out["conditions"] = {
        "motion_produced_initial_surprise": bool(out["online"]["shock_increase_over_static"] > 0),
        "online_recovers_early_to_late": bool(out["online"]["late_moving"]
                                              < out["online"]["early_moving"]),
        "online_beats_anchor_late": bool(out["late_anchor_minus_online"] > 0),
    }
    out["ordering"] = result.ordering
    out["integrity"] = result.integrity
    out["probes"] = result.probes
    out["action_sensitivity"] = _unit_action_sensitivity(result)
    return out


def _unit_action_sensitivity(result: StreamResult) -> Dict[str, Any]:
    """Action sensitivity and static-world retention for one unit, from its probes."""
    pre = result.probes.get("pre_accommodation", {})
    post = result.probes.get("post_accommodation", {})

    def get(stage: Dict[str, Any], window: str, key: str) -> float:
        entry = stage.get(window)
        return float(entry[key]) if entry else float("nan")

    out: Dict[str, Any] = {}
    for window in ("static_world", "moving_world"):
        out[window] = {
            "pre": {k: get(pre, window, k) for k in
                    ("E_correct", "E_shuffled", "action_sensitivity", "ADI")},
            "post": {k: get(post, window, k) for k in
                     ("E_correct", "E_shuffled", "action_sensitivity", "ADI")},
        }
        out[window]["sensitivity_positive_before"] = bool(
            out[window]["pre"]["action_sensitivity"] > 0)
        out[window]["sensitivity_positive_after"] = bool(
            out[window]["post"]["action_sensitivity"] > 0)
        out[window]["sensitivity_change"] = (out[window]["post"]["action_sensitivity"]
                                             - out[window]["pre"]["action_sensitivity"])
    out["static_world_error_change"] = (out["static_world"]["post"]["E_correct"]
                                        - out["static_world"]["pre"]["E_correct"])
    out["static_world_deteriorated"] = bool(out["static_world_error_change"] > 0)
    out["note"] = ("'pre' is the online model at motion onset and 'post' is the same model at "
                   "the end of the stream; both probes run with learning disabled on frozen "
                   "snapshots whose state hash is verified unchanged")
    return out


# ---------------------------------------------------------------------------
# Aggregation over experimental units.
# ---------------------------------------------------------------------------

def _mean(rows: Sequence[Dict[str, Any]], path: Sequence[str]) -> float:
    values: List[float] = []
    for r in rows:
        v: Any = r
        for key in path:
            v = v[key]
        v = float(v)
        if np.isfinite(v):
            values.append(v)
    return float(np.mean(values)) if values else float("nan")


def _summary_block(rows: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """The headline residual metrics for a set of units, as unweighted unit means."""
    block: Dict[str, Any] = {"n_units": len(rows)}
    for model in ("online", "anchor"):
        block[model] = {
            "static_baseline": _mean(rows, (model, "static_baseline")),
            "shock": _mean(rows, (model, "shock")),
            "shock_increase_over_static": _mean(rows, (model, "shock_increase_over_static")),
            "early_moving": _mean(rows, (model, "early_moving")),
            "late_moving": _mean(rows, (model, "late_moving")),
            "cumulative_moving": _mean(rows, (model, "cumulative_moving")),
            "early_to_late_recovery": _mean(rows, (model, "early_to_late_recovery")),
            "recovery_fraction": _mean(rows, (model, "recovery_fraction")),
            "excluding_post_reset": {
                "static": _mean(rows, (model, "excluding_post_reset", "static")),
                "shock_increase_over_static": _mean(
                    rows, (model, "excluding_post_reset", "shock_increase_over_static")),
                "early_moving": _mean(rows, (model, "excluding_post_reset", "early_moving")),
                "late_moving": _mean(rows, (model, "excluding_post_reset", "late_moving")),
                "early_to_late_recovery": _mean(
                    rows, (model, "excluding_post_reset", "early_to_late_recovery")),
                "recovery_fraction": _mean(
                    rows, (model, "excluding_post_reset", "recovery_fraction")),
            },
        }
    for model in ("online", "anchor"):
        block[model]["n_units_with_defined_recovery_fraction"] = int(sum(
            1 for r in rows if np.isfinite(float(r[model]["recovery_fraction"]))))
        block[model]["reaching_the_encoded_aperture"] = {
            key: _mean(rows, (model, "reaching_the_encoded_aperture", key))
            for key in ("shock", "early_moving", "late_moving", "cumulative_moving",
                        "shock_increase_over_static", "early_to_late_recovery",
                        "recovery_fraction")}
        block[model]["reaching_the_encoded_aperture"]["n_early_total"] = int(sum(
            r[model]["reaching_the_encoded_aperture"]["n_early"] for r in rows))
        block[model]["reaching_the_encoded_aperture"]["n_late_total"] = int(sum(
            r[model]["reaching_the_encoded_aperture"]["n_late"] for r in rows))
    block["late_anchor_minus_online_reaching_the_encoded_aperture"] = _mean(
        rows, ("late_anchor_minus_online_reaching_the_encoded_aperture",))
    block["encoded_aperture_change_rate_moving"] = _mean(
        rows, ("encoded_aperture_change_rate_moving",))
    block["late_anchor_minus_online"] = _mean(rows, ("late_anchor_minus_online",))
    block["cumulative_anchor_minus_online"] = _mean(rows, ("cumulative_anchor_minus_online",))
    block["static_anchor_minus_online"] = _mean(rows, ("static_anchor_minus_online",))
    block["direction_counts"] = {
        key: int(sum(1 for r in rows if r["conditions"][key]))
        for key in ("motion_produced_initial_surprise", "online_recovers_early_to_late",
                    "online_beats_anchor_late")}
    block["action_sensitivity"] = {
        "moving_world_post_sensitivity": _mean(
            rows, ("action_sensitivity", "moving_world", "post", "action_sensitivity")),
        "moving_world_pre_sensitivity": _mean(
            rows, ("action_sensitivity", "moving_world", "pre", "action_sensitivity")),
        "static_world_post_sensitivity": _mean(
            rows, ("action_sensitivity", "static_world", "post", "action_sensitivity")),
        "static_world_pre_sensitivity": _mean(
            rows, ("action_sensitivity", "static_world", "pre", "action_sensitivity")),
        "n_units_sensitivity_positive_after": int(sum(
            1 for r in rows if r["action_sensitivity"]["moving_world"]
            ["sensitivity_positive_after"])),
        "static_world_error_change": _mean(rows, ("action_sensitivity",
                                                  "static_world_error_change")),
        "n_units_static_world_deteriorated": int(sum(
            1 for r in rows if r["action_sensitivity"]["static_world_deteriorated"])),
    }
    return block


def summarize(units: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """Overall, by-checkpoint and by-layout summaries, plus the evidence conditions."""
    units = list(units)
    if not units:
        raise ValueError("no experimental units to summarize")

    overall = _summary_block(units)
    by_checkpoint = {b: _summary_block([u for u in units if u["block_id"] == b])
                     for b in sorted({u["block_id"] for u in units})}
    by_layout = {l: _summary_block([u for u in units if u["layout_id"] == l])
                 for l in sorted({u["layout_id"] for u in units})}

    n_ck = len(by_checkpoint)
    n_lay = len(by_layout)
    ck_recover = sum(1 for v in by_checkpoint.values()
                     if v["online"]["late_moving"] < v["online"]["early_moving"])
    ck_beat = sum(1 for v in by_checkpoint.values() if v["late_anchor_minus_online"] > 0)
    lay_recover = sum(1 for v in by_layout.values()
                      if v["online"]["late_moving"] < v["online"]["early_moving"])
    lay_beat = sum(1 for v in by_layout.values() if v["late_anchor_minus_online"] > 0)

    conditions = {
        "1_motion_produced_initial_surprise": {
            "value": overall["online"]["shock_increase_over_static"],
            "met": bool(overall["online"]["shock_increase_over_static"] > 0),
            "definition": "mean shock-window residual minus mean static-window residual"},
        "2_online_residual_falls_early_to_late": {
            "value": overall["online"]["early_to_late_recovery"],
            "met": bool(overall["online"]["late_moving"] < overall["online"]["early_moving"]),
            "definition": "early-moving mean minus late-moving mean, f_online"},
        "3_late_online_below_late_anchor": {
            "value": overall["late_anchor_minus_online"],
            "met": bool(overall["late_anchor_minus_online"] > 0),
            "definition": "late-moving f_anchor mean minus late-moving f_online mean"},
        "4_direction_reasonably_consistent": {
            "checkpoints_recovering": ck_recover, "checkpoints_total": n_ck,
            "checkpoints_beating_anchor": ck_beat,
            "layouts_recovering": lay_recover, "layouts_total": n_lay,
            "layouts_beating_anchor": lay_beat,
            "units_recovering": overall["direction_counts"]["online_recovers_early_to_late"],
            "units_beating_anchor": overall["direction_counts"]["online_beats_anchor_late"],
            "n_units": overall["n_units"],
            "met": bool(ck_recover * 2 > n_ck and ck_beat * 2 > n_ck
                        and lay_recover * 2 > n_lay and lay_beat * 2 > n_lay),
            "definition": ("a majority of checkpoints AND a majority of layouts show both "
                           "recovery and a late advantage over the anchor")},
        "5_action_sensitivity_survives": {
            "value": overall["action_sensitivity"]["moving_world_post_sensitivity"],
            "n_units_positive": overall["action_sensitivity"][
                "n_units_sensitivity_positive_after"],
            "n_units": overall["n_units"],
            "met": bool(overall["action_sensitivity"]["moving_world_post_sensitivity"] > 0),
            "definition": ("shuffled-action error minus correct-action error, after "
                           "accommodation, with learning disabled")},
    }
    unmet = [k for k, v in conditions.items() if not v["met"]]

    return {
        "aggregation": ("unweighted means over (checkpoint, layout, stream) units; "
                        "individual transitions are NOT independent replicates"),
        "windows": {name: list(w) for name, w in WINDOWS},
        "measured_on": "pre-update residuals only",
        "overall": overall,
        "by_checkpoint": by_checkpoint,
        "by_layout": by_layout,
        "evidence_conditions": conditions,
        "all_conditions_met": not unmet,
        "unmet_conditions": unmet,
        "recovery_to_zero_required": False,
        "recovery_to_static_baseline_required": False,
    }


# ---------------------------------------------------------------------------
# The causal chain, link by link.
# ---------------------------------------------------------------------------

def diagnose_chain(summary: Dict[str, Any], guard: Dict[str, Any],
                   units: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """Locate the first broken link of ``world change -> ... -> future error reduction``.

    Reported whether or not the run succeeds. When every link holds it says so; when one
    fails it names *that* link rather than the outcome, because "no accommodation" and "no
    perceptual change to accommodate to" are different findings with different next steps.
    """
    g = guard["content"]["measurement"]
    overall = summary["overall"]
    units = list(units)

    weights_changed = all(u["integrity"]["online"]["changed"] for u in units)
    anchor_held = all(u["integrity"]["anchor"]["unchanged"] for u in units)
    mean_l2 = float(np.mean([u["integrity"]["online"]["distance_from_initialisation"]
                             ["l2_distance"] for u in units])) if units else float("nan")

    links = [
        {"link": "world change",
         "holds": bool(g["n_co_visible"] > 0),
         "evidence": {"co_visible_moving_transitions": g["n_co_visible"],
                      "median_object_distance": g["median_object_distance"],
                      "median_displacement_ray_bins": g["median_displacement_ray_bins"]}},
        {"link": "perceptual change",
         "holds": bool(g["rendered_change_rate"] >= cfg.MIN_RENDERED_CHANGE_RATE
                       and (g["latent_change_rate"] or 0.0) >= cfg.MIN_LATENT_CHANGE_RATE),
         "evidence": {"rendered_change_rate": g["rendered_change_rate"],
                      "latent_change_rate": g["latent_change_rate"],
                      "median_occupancy_rays": g["median_occupancy_rays"],
                      "encoded_aperture": guard["content"].get("encoded_aperture"),
                      "moving_transitions_reaching_the_encoded_aperture":
                          overall["encoded_aperture_change_rate_moving"],
                      "note": ("the rendered strip changes in every co-visible transition, but "
                               "the frozen encoder receives only the middle 25% of each eye, "
                               "so most of that change never reaches the latent. The stratified "
                               "windows under 'reaching_the_encoded_aperture' are the same "
                               "measurement without the dilution")}},
        {"link": "prediction surprise",
         "holds": bool(overall["online"]["shock_increase_over_static"] > 0),
         "evidence": {"shock_increase_over_static":
                      overall["online"]["shock_increase_over_static"],
                      "cumulative_moving_excess": (overall["online"]["cumulative_moving"]
                                                   - overall["online"]["static_baseline"]),
                      "units_with_positive_shock":
                          overall["direction_counts"]["motion_produced_initial_surprise"]}},
        {"link": "weight update",
         "holds": bool(weights_changed and anchor_held),
         "evidence": {"all_online_models_changed": weights_changed,
                      "all_anchors_unchanged": anchor_held,
                      "mean_l2_parameter_distance_from_initialisation": round_field(mean_l2),
                      "updates_per_stream": cfg.TRANSITIONS_PER_STREAM}},
        {"link": "future error reduction",
         "holds": bool(overall["online"]["late_moving"] < overall["online"]["early_moving"]
                       and overall["late_anchor_minus_online"] > 0),
         "evidence": {"early_to_late_recovery": overall["online"]["early_to_late_recovery"],
                      "recovery_fraction": overall["online"]["recovery_fraction"],
                      "late_anchor_minus_online": overall["late_anchor_minus_online"]}},
    ]
    broken = [l["link"] for l in links if not l["holds"]]
    return {
        "chain": ["world change", "perceptual change", "prediction surprise",
                  "weight update", "future error reduction"],
        "links": links,
        "first_broken_link": broken[0] if broken else None,
        "broken_links": broken,
        "complete": not broken,
    }


def headline(summary: Dict[str, Any], chain: Dict[str, Any]) -> Dict[str, Any]:
    """The smallest honest statement of the outcome."""
    o = summary["overall"]
    return {
        "static_baseline_online": o["online"]["static_baseline"],
        "static_baseline_anchor": o["anchor"]["static_baseline"],
        "shock_increase_online": o["online"]["shock_increase_over_static"],
        "shock_increase_anchor": o["anchor"]["shock_increase_over_static"],
        "n_units_with_defined_recovery_fraction": o["online"][
            "n_units_with_defined_recovery_fraction"],
        "early_moving_online": o["online"]["early_moving"],
        "late_moving_online": o["online"]["late_moving"],
        "cumulative_moving_online": o["online"]["cumulative_moving"],
        "late_moving_anchor": o["anchor"]["late_moving"],
        "late_anchor_minus_online": o["late_anchor_minus_online"],
        "early_to_late_recovery": o["online"]["early_to_late_recovery"],
        "recovery_fraction": o["online"]["recovery_fraction"],
        "action_sensitivity_after": o["action_sensitivity"]["moving_world_post_sensitivity"],
        "static_world_error_change": o["action_sensitivity"]["static_world_error_change"],
        "moving_transitions_reaching_the_encoded_aperture":
            o["encoded_aperture_change_rate_moving"],
        "reaching_the_encoded_aperture": {
            "early_moving_online": o["online"]["reaching_the_encoded_aperture"]["early_moving"],
            "late_moving_online": o["online"]["reaching_the_encoded_aperture"]["late_moving"],
            "late_moving_anchor": o["anchor"]["reaching_the_encoded_aperture"]["late_moving"],
            "early_to_late_recovery": o["online"]["reaching_the_encoded_aperture"][
                "early_to_late_recovery"],
            "late_anchor_minus_online":
                o["late_anchor_minus_online_reaching_the_encoded_aperture"],
        },
        "all_evidence_conditions_met": summary["all_conditions_met"],
        "unmet_conditions": summary["unmet_conditions"],
        "first_broken_link": chain["first_broken_link"],
        "interpretation_limit": cfg.INTERPRETATION_LIMIT,
    }


__all__ = [
    "WINDOWS", "unit_metrics", "summarize", "diagnose_chain", "headline",
]
