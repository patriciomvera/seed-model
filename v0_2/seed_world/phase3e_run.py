"""The Phase 3-E entry point: guard first, then stream, then accommodate, then report.

One function does the whole run (:func:`run`), in a fixed order that matters:

1. **the sensory-existence guard**, before any predictor exists. If the object is not
   perceptually effective for this body, nothing downstream can be interpreted, so the run
   stops there rather than producing a beautifully instrumented null.
2. **checkpoint import and verification**, through the existing Phase 3-D importer — the same
   five formal ``v02_binocular`` weights, the same two hashes, the same refusals.
3. **stream construction**, once per ``(layout, stream_id)``. The ``policy``, ``reset`` and
   ``world`` RNG domains are block-independent, so one encoded stream serves every checkpoint;
   rollout and encoding are paid once and the checkpoints differ only in their weights.
4. **online accommodation**, one anchored/plastic pair per ``(checkpoint, layout, stream)``.
5. **reporting**, from pre-update residuals only.

``smoke`` and ``formal`` differ **only** in how many of each unit they run. The exposure
shape, the world configuration, the optimizer, the learning rate, the windows and the
analysis are identical, which is what makes the smoke a real rehearsal rather than a
different experiment.
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Sequence

from seed_world import phase3d_checkpoints as CK
from seed_world import phase3d_import as IMP
from seed_world import phase3d_layouts as PL
from seed_world import phase3d_run as R3D
from seed_world import phase3e_config as cfg
from seed_world import phase3e_online as ON
from seed_world import phase3e_report as REP
from seed_world import phase3e_sensory as SG
from seed_world import phase3e_world as W
from seed_world.online_records import write_json
from seed_world.provenance import round_field, sha256_of

_V0_2_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_OUT_DIR = os.path.join(_V0_2_ROOT, "experiments", cfg.EXPERIMENT_ID)


class Phase3ERunError(RuntimeError):
    """The Phase 3-E run could not proceed."""


@dataclass(frozen=True)
class RunShape:
    """How many of each experimental unit this run uses. The ONLY smoke/formal difference."""

    mode: str
    n_checkpoints: int
    n_discovery_layouts: int
    n_validation_layouts: int
    streams_per_layout: int

    @property
    def n_layouts(self) -> int:
        return self.n_discovery_layouts + self.n_validation_layouts

    @property
    def n_units(self) -> int:
        return self.n_checkpoints * self.n_layouts * self.streams_per_layout

    def record(self) -> Dict[str, Any]:
        return {"mode": self.mode, "n_checkpoints": self.n_checkpoints,
                "n_discovery_layouts": self.n_discovery_layouts,
                "n_validation_layouts": self.n_validation_layouts,
                "streams_per_layout": self.streams_per_layout,
                "n_layouts": self.n_layouts, "n_streams": self.n_layouts *
                self.streams_per_layout, "n_units": self.n_units,
                "transitions_per_stream": cfg.TRANSITIONS_PER_STREAM,
                "identical_configuration_to_the_other_mode": True}


def shape_for(mode: str) -> RunShape:
    if mode == cfg.MODE_SMOKE:
        return RunShape(mode=mode, n_checkpoints=cfg.SMOKE_N_CHECKPOINTS,
                        n_discovery_layouts=cfg.SMOKE_N_LAYOUTS, n_validation_layouts=0,
                        streams_per_layout=cfg.SMOKE_STREAMS_PER_LAYOUT)
    if mode == cfg.MODE_FORMAL:
        return RunShape(mode=mode, n_checkpoints=cfg.N_CHECKPOINTS,
                        n_discovery_layouts=cfg.N_DISCOVERY_LAYOUTS,
                        n_validation_layouts=cfg.N_VALIDATION_LAYOUTS,
                        streams_per_layout=cfg.STREAMS_PER_LAYOUT)
    raise Phase3ERunError(f"unknown mode {mode!r}; expected one of {cfg.MODES}")


def pin_threads() -> None:
    import torch
    torch.set_num_threads(int(cfg.TORCH_NUM_THREADS))


def guard_layout_selection(bank: Sequence[PL.Phase3DLayout]) -> W.LayoutSelection:
    """The layouts the sensory guard always measures on — the FORMAL set, in every mode.

    The guard certifies one configuration for the whole phase, so it must not be measured on
    a smoke-sized slice of the world and then applied to the full one. Both modes therefore
    consume the same frozen guard.
    """
    return W.select_layouts(bank, n_discovery=cfg.N_DISCOVERY_LAYOUTS,
                            n_validation=cfg.N_VALIDATION_LAYOUTS)


def run_sensory_guard(encoder, *, out_path: Optional[str] = None,
                      progress: Optional[Callable[[str], None]] = None) -> Dict[str, Any]:
    """Derive and freeze the object configuration. No predictor is loaded anywhere here."""
    say = progress or (lambda _msg: None)
    SG.assert_predictor_free()
    bank = PL.build_bank()
    selection = guard_layout_selection(bank)
    guard = SG.run_guard(
        bank, selection.layout_ids, encoder,
        progress=lambda k, e: say(
            f"[guard] rung {k}: radius={e['measurement']['rung']['object_radius']:.4f} "
            f"speed={e['measurement']['rung']['object_speed_per_transition']:.4f} "
            f"occupancy={e['measurement']['median_occupancy_rays']:.1f} rays  "
            f"displacement={e['measurement']['median_displacement_ray_bins']:.3f} bins  "
            f"rendered={e['measurement']['rendered_change_rate']:.3f}  "
            f"latent={e['measurement']['latent_change_rate']}  "
            f"unmet={e['criteria']['unmet']}"))
    if out_path:
        write_json(out_path, guard)
        say(f"[guard] written -> {out_path}")
    return guard


# ---------------------------------------------------------------------------
# The manifest.
# ---------------------------------------------------------------------------

def build_manifest(*, shape: RunShape, guard: Dict[str, Any], encoder,
                   selection: W.LayoutSelection, checkpoint_manifest: Dict[str, Any],
                   timestamp: str) -> Dict[str, Any]:
    """The hashed Phase 3-E manifest: configuration, guard, layouts, checkpoints, provenance.

    The frozen object configuration enters here **from the guard**, not from a constant, so
    the manifest cannot claim a configuration the guard did not certify.
    """
    radius, speed = SG.frozen_object_config(guard)
    content = {
        "schema": "phase3e_manifest",
        "schema_version": cfg.SCHEMA_MANIFEST,
        "configuration": cfg.registered_settings(),
        "run_shape": shape.record(),
        "frozen_object_configuration": {
            "object_radius": round_field(radius),
            "object_speed_per_transition": round_field(speed),
            "source": "the sensory-existence guard, frozen before any predictor was loaded",
            "guard_sha256": guard["guard_sha256"],
            "guard_status": guard["content"]["status"],
        },
        "layouts": selection.record(),
        "checkpoints": {
            "manifest_sha256": checkpoint_manifest["manifest_sha256"],
            "n_available": checkpoint_manifest["content"]["n_checkpoints"],
            "identities": [c["block_index"] for c in
                           checkpoint_manifest["content"]["checkpoints"]],
        },
        "encoder": R3D.fixture_encoder_provenance(encoder),
        "code_identity": {"git_commit": R3D.git_commit(),
                          "experiment_id": cfg.EXPERIMENT_ID,
                          "protocol_version": cfg.PROTOCOL_VERSION,
                          "phase": cfg.PHASE},
        "environment": R3D.environment_record(),
        "timestamp": timestamp,
        "confirmatory_split_opened": False,
        "phase_3d_reopened": False,
    }
    return {"content": content, "manifest_sha256": sha256_of(content)}


# ---------------------------------------------------------------------------
# The run.
# ---------------------------------------------------------------------------

def run(out_dir: str, encoder, *, mode: str = cfg.MODE_SMOKE,
        guard_path: Optional[str] = None,
        progress: Optional[Callable[[str], None]] = None,
        write_artifacts: bool = True) -> Dict[str, Any]:
    """Execute one bounded Phase 3-E run and write its artifacts."""
    pin_threads()
    say = progress or (lambda _msg: None)
    t0 = time.time()
    shape = shape_for(mode)
    bank = PL.build_bank()
    selection = W.select_layouts(bank, n_discovery=shape.n_discovery_layouts,
                                 n_validation=shape.n_validation_layouts)

    # 1. The sensory-existence guard, before any predictor is loaded. It is measured on the
    #    formal layout set in both modes and frozen once for the whole phase.
    if guard_path and os.path.isfile(guard_path):
        guard = _read_json(guard_path)
        say(f"[3e] sensory guard loaded from {guard_path} "
            f"(status {guard['content']['status']})")
    else:
        say("[3e] sensory-existence guard: deriving the object configuration from ray "
            "geometry (no predictor is loaded yet)")
        guard = run_sensory_guard(encoder, out_path=guard_path, progress=say)
    radius, speed = SG.frozen_object_config(guard)
    say(f"[3e] frozen object configuration: radius={radius:.6f} speed={speed:.6f} "
        f"({guard['content']['status']})")

    # 2. Checkpoints: the existing importer, its verification, its refusals.
    imported = IMP.import_formal_checkpoints(source_commit=R3D.git_commit(),
                                             timestamp=R3D.utc_now())
    checkpoint_manifest = imported["manifest"]
    predictors = CK.load_manifest_ordered(checkpoint_manifest, IMP.LOCAL_ARTIFACT_DIR)
    predictors = predictors[:shape.n_checkpoints]
    say(f"[3e] {len(predictors)} formal checkpoint(s) verified and frozen")

    manifest = build_manifest(shape=shape, guard=guard, encoder=encoder,
                              selection=selection,
                              checkpoint_manifest=checkpoint_manifest,
                              timestamp=R3D.utc_now())

    # 3. Streams: one per (layout, stream_id), shared by every checkpoint.
    factory = W.build_dynamics_factory(radius=radius, speed=speed,
                                       onset_step=cfg.MOTION_ONSET_STEP)
    streams: List[W.AccommodationStream] = []
    for lid in selection.layout_ids:
        layout = W.open_phase3e_layout(bank, lid)
        for k in range(shape.streams_per_layout):
            stream = W.build_stream(layout, stream_id=k, encoder=encoder,
                                    dynamics_factory=factory)
            streams.append(stream)
            say(f"[3e] encoded {stream.stream_key} ({len(stream)} transitions, "
                f"{time.time() - t0:6.0f}s)")

    # 4. Online accommodation.
    units: List[Dict[str, Any]] = []
    series: Dict[str, Any] = {}
    for predictor in predictors:
        for stream in streams:
            result = ON.run_stream_unit(predictor, stream)
            metrics = REP.unit_metrics(result)
            units.append(metrics)
            series[result.unit_id] = {
                "residual_online": [round_field(v) for v in result.residual_online],
                "residual_anchor": [round_field(v) for v in result.residual_anchor],
                "post_reset": [bool(v) for v in result.post_reset],
                "encoded_aperture_change": [bool(v) for v in result.aperture_change],
            }
            say(f"[3e] {result.unit_id}: static={metrics['online']['static_baseline']:.5f} "
                f"shock=+{metrics['online']['shock_increase_over_static']:+.5f} "
                f"early={metrics['online']['early_moving']:.5f} "
                f"late={metrics['online']['late_moving']:.5f} "
                f"anchor_late={metrics['anchor']['late_moving']:.5f} "
                f"({time.time() - t0:6.0f}s)")

    # 5. Reporting.
    summary = REP.summarize(units)
    chain = REP.diagnose_chain(summary, guard, units)
    head = REP.headline(summary, chain)

    result_payload = {
        "schema": "phase3e_run_result",
        "schema_version": cfg.SCHEMA_RUN_RESULT,
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "phase": cfg.PHASE,
        "configuration_status": cfg.CONFIGURATION_STATUS,
        "mode": mode,
        "run_shape": shape.record(),
        "manifest_sha256": manifest["manifest_sha256"],
        "guard_sha256": guard["guard_sha256"],
        "guard_status": guard["content"]["status"],
        "frozen_object_configuration": manifest["content"]["frozen_object_configuration"],
        "causal_contract": cfg.CAUSAL_CONTRACT,
        "update_order": list(cfg.UPDATE_ORDER),
        "onset": [W.onset_report(s.annotations, onset_step=s.onset_step) for s in streams],
        "summary": summary,
        "causal_chain": chain,
        "headline": head,
        "interpretation_limit": cfg.INTERPRETATION_LIMIT,
        "wall_clock_seconds": round(time.time() - t0, 1),
    }

    if write_artifacts:
        write_json(os.path.join(out_dir, "phase3e_manifest.json"), manifest)
        write_json(os.path.join(out_dir, "sensory_guard.json"), guard)
        write_json(os.path.join(out_dir, "run_result.json"), result_payload)
        write_json(os.path.join(out_dir, "unit_metrics.json"),
                   {"schema": "phase3e_unit_metrics",
                    "schema_version": cfg.SCHEMA_STREAM_RESULT,
                    "mode": mode, "n_units": len(units), "units": units})
        write_json(os.path.join(out_dir, "residual_series.json"),
                   {"schema": "phase3e_residual_series",
                    "note": ("pre-update per-transition equal-eye cosine residuals, so the "
                             "whole analysis can be recomputed without re-encoding"),
                    "mode": mode, "windows": {k: list(v) for k, v in REP.WINDOWS},
                    "motion_onset_step": cfg.MOTION_ONSET_STEP, "series": series})
        write_json(os.path.join(out_dir, "RESULT_SUMMARY.json"), small_summary(result_payload))
        say(f"[3e] written -> {out_dir}")

    return {"manifest": manifest, "guard": guard, "units": units, "summary": summary,
            "chain": chain, "headline": head, "result": result_payload,
            "streams": streams, "predictors": predictors}


def small_summary(result: Dict[str, Any]) -> Dict[str, Any]:
    """The compact, machine-readable summary. Small enough to read; complete enough to cite."""
    s = result["summary"]
    return {
        "experiment_id": result["experiment_id"],
        "protocol_version": result["protocol_version"],
        "phase": result["phase"],
        "configuration_status": result["configuration_status"],
        "mode": result["mode"],
        "run_shape": result["run_shape"],
        "manifest_sha256": result["manifest_sha256"],
        "guard_sha256": result["guard_sha256"],
        "guard_status": result["guard_status"],
        "frozen_object_configuration": result["frozen_object_configuration"],
        "online_learning_rate": cfg.ONLINE_LEARNING_RATE,
        "optimizer": cfg.OPTIMIZER,
        "headline": result["headline"],
        "evidence_conditions": s["evidence_conditions"],
        "all_conditions_met": s["all_conditions_met"],
        "causal_chain": {"first_broken_link": result["causal_chain"]["first_broken_link"],
                         "links": {l["link"]: l["holds"]
                                   for l in result["causal_chain"]["links"]}},
        "by_checkpoint": {b: {"online_early": v["online"]["early_moving"],
                              "online_late": v["online"]["late_moving"],
                              "anchor_late": v["anchor"]["late_moving"],
                              "late_anchor_minus_online": v["late_anchor_minus_online"],
                              "recovery_fraction": v["online"]["recovery_fraction"]}
                          for b, v in s["by_checkpoint"].items()},
        "by_layout": {l: {"online_early": v["online"]["early_moving"],
                          "online_late": v["online"]["late_moving"],
                          "anchor_late": v["anchor"]["late_moving"],
                          "late_anchor_minus_online": v["late_anchor_minus_online"],
                          "recovery_fraction": v["online"]["recovery_fraction"]}
                      for l, v in s["by_layout"].items()},
        "interpretation_limit": result["interpretation_limit"],
        "wall_clock_seconds": result["wall_clock_seconds"],
    }


def _read_json(path: str) -> Dict[str, Any]:
    import json
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


__all__ = ["DEFAULT_OUT_DIR", "Phase3ERunError", "RunShape", "shape_for", "pin_threads",
           "build_manifest", "run", "small_summary"]
