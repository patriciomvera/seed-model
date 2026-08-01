"""The single formal job: exactly one arm, exactly one replicate (protocol §8, §10, §14).

This is the canonical executable unit of the bridge experiment and the only place a formal
result is produced. The campaign orchestrator (``online_campaign``) drives ten of these; it
never re-implements any of it.

Order of operations is deliberate and enforced:

1. validate the requested arm and replicate against the **registered** configuration;
2. validate that the output directory is new and empty;
3. run :func:`online_run.guard_formal` — **before any material effect**, so nothing is
   written, no weights are loaded and no world is generated unless the run is authorized;
4. verify the protocol, its integrity record, and the registered run shape;
5. verify the encoder is the real frozen one (a test double is refused);
6. build the layout context and this arm's frozen validation bank;
7. freeze the experiment manifest;
8. call :func:`online_run.run_one` **exactly once**;
9. emit the selection record, figures, hashes and artifact registry;
10. re-validate everything with the existing validators;
11. only then write ``RUN_COMPLETE.json``.

What this module deliberately does **not** expose: any way to change steps, batch size,
streams, layouts, replay, validation, selection, geometry, loss, or the predictor. The only
inputs are *which arm* and *which replicate*; everything else comes from the frozen
configuration, and :meth:`online_run.RunConfig.is_registered_formal_shape` is asserted by the
guard.

The replicate index is an **index into the registered replicate list**, never an arbitrary
seed: ``online_seeds`` derives the model, policy and pose seeds from it, and the resolved
mapping is recorded in the manifest.
"""

from __future__ import annotations

import os
import time
from typing import Any, Callable, Dict, Optional

from seed_world import online_config as cfg
from seed_world import online_figures as FIG
from seed_world import online_records as REC
from seed_world import online_run as ORUN
from seed_world import online_seeds as S

#: Written only after every validator has passed.
RUN_COMPLETE_NAME: str = "RUN_COMPLETE.json"
JOB_RECORD_NAME: str = "formal_job.json"


class FormalJobError(RuntimeError):
    """A formal job was refused or failed validation. Never a scientific result."""


# ---------------------------------------------------------------------------
# Input validation (before any effect).
# ---------------------------------------------------------------------------

def validate_arm(arm_id: str) -> str:
    if arm_id not in cfg.ARMS:
        raise FormalJobError(f"unknown arm {arm_id!r}; registered arms are {list(cfg.ARMS)}")
    return arm_id


def validate_replicate(replicate: Any) -> int:
    """Accept only a registered replicate index — never an arbitrary seed."""
    try:
        value = int(replicate)
    except (TypeError, ValueError):
        raise FormalJobError(f"replicate must be an integer index, got {replicate!r}")
    if value not in cfg.REPLICATES:
        raise FormalJobError(
            f"replicate {value} is not a registered replicate index; "
            f"registered indices are {list(cfg.REPLICATES)}")
    return value


def validate_out_dir(out_dir: str) -> str:
    """The output directory must be new, or exist and be empty. Never reused."""
    if os.path.exists(out_dir) and not os.path.isdir(out_dir):
        raise FormalJobError(f"--out-dir {out_dir!r} exists and is not a directory")
    if os.path.isdir(out_dir) and os.listdir(out_dir):
        raise FormalJobError(
            f"--out-dir {out_dir!r} already exists and is not empty; a formal attempt "
            "directory is never overwritten or reused — use a new directory")
    return out_dir


def assert_reference_encoder(encoder) -> Dict[str, Any]:
    """Refuse anything that is not the real, hash-verified frozen encoder.

    Guards against a stub or fake being substituted by accident in a formal run. It checks
    the two properties the frozen encoder alone asserts about itself; it is not, and cannot
    be, a defence against in-process code that deliberately impersonates those properties.
    """
    from seed_world.encoder_guard import COMMITTED_ENCODER_PARAM_SHA256

    if not getattr(encoder, "is_reference_geometry", False):
        raise FormalJobError(
            f"{type(encoder).__name__} is not the reference encoder "
            "(is_reference_geometry is not True); a formal run requires the frozen "
            "DINOv2-small weights")
    digest = getattr(encoder, "param_sha256", None)
    if digest != COMMITTED_ENCODER_PARAM_SHA256:
        raise FormalJobError(
            f"encoder param_sha256 {digest!r} does not match the committed "
            f"{COMMITTED_ENCODER_PARAM_SHA256!r}; refusing to run on drifted weights")
    return {"class": type(encoder).__name__,
            "is_reference_geometry": True,
            "param_sha256": digest,
            **(encoder.runtime_provenance() if hasattr(encoder, "runtime_provenance") else {})}


# ---------------------------------------------------------------------------
# Post-run validation (the same checks the campaign re-applies on recovery).
# ---------------------------------------------------------------------------

def validate_formal_artifacts(out_dir: str, arm_id: str, replicate: int) -> Dict[str, Any]:
    """Validate an emitted formal attempt. Pure: reads artifacts, mutates nothing."""
    index_path = os.path.join(out_dir, ORUN.SELECTION_RECORDS_NAME)
    if not os.path.isfile(index_path):
        return {"valid": False, "reason": "no selection record emitted", "checks": {}}

    import json
    try:
        with open(index_path, encoding="utf-8") as fh:
            index = json.load(fh)
    except (OSError, ValueError) as exc:
        return {"valid": False, "reason": f"unreadable selection record: {exc}", "checks": {}}

    try:
        REC.assert_formal_index_clean(index)      # refuses any smoke record
    except RuntimeError as exc:
        return {"valid": False, "reason": str(exc), "checks": {}}

    run = next((r["content"] for r in index.get("runs", [])
                if r["content"].get("arm") == arm_id
                and int(r["content"].get("replicate", -1)) == replicate), None)
    if run is None:
        return {"valid": False, "reason": f"no record for {arm_id}/replicate {replicate}",
                "checks": {}}

    exp = run.get("exposure", {})
    sel = run.get("selection", {})
    total = cfg.FORMAL_TOTAL_STEPS
    generated = cfg.FORMAL_GENERATED_TRANSITIONS
    checks = {
        "kind_is_formal": run.get("kind") == "formal",
        "run_status_complete": run.get("run_status") == cfg.RUN_STATUS_COMPLETE,
        "optimizer_steps_exact": exp.get("optimizer_step") == total,
        "examples_presented_exact": exp.get("examples_presented") == generated,
        "generated_transitions_exact": exp.get("generated_transitions") == generated,
        "distinct_transitions_exact": exp.get("distinct_transitions") == generated,
        "replay_ratio_zero": exp.get("replay_ratio") == 0,
        "observed_reuse_zero": exp.get("observed_reuse") == 0,
        "no_resets": exp.get("resets_performed") == 0,
        "n_streams_exact": exp.get("n_active_streams") == cfg.FORMAL_N_STREAMS,
        "validation_curve_complete":
            len(run.get("validation_curve", [])) == len(cfg.validation_schedule()),
        "step_0_not_eligible": sel.get("step_0_eligible") is False,
        "selected_step_eligible": sel.get("selected_step") in cfg.eligible_steps(),
        "checkpoint_hash_present": bool(run.get("checkpoint_sha256")),
        "fixed_exposure_metrics_complete":
            set(run.get("fixed_exposure_metrics", {})) == {str(s)
                                                           for s in cfg.FIXED_EXPOSURE_STEPS},
        "figures_present": os.path.isdir(os.path.join(out_dir, "figures"))
                           and bool(os.listdir(os.path.join(out_dir, "figures"))),
        "artifact_registry_present": os.path.isfile(
            os.path.join(out_dir, ORUN.REGISTRY_NAME)),
    }
    failed = [k for k, v in checks.items() if not v]
    return {"valid": not failed, "reason": ("" if not failed else f"failed checks: {failed}"),
            "checks": checks, "failed_checks": failed,
            "selected_step": sel.get("selected_step"),
            "selection_boundary_censored": sel.get("selection_boundary_censored"),
            "checkpoint_sha256": run.get("checkpoint_sha256"),
            "wall_clock_seconds": exp.get("wall_clock_seconds")}


def read_completion_marker(out_dir: str) -> Optional[Dict[str, Any]]:
    """Return a parsed, structurally sound ``RUN_COMPLETE.json``, else ``None``."""
    import json
    path = os.path.join(out_dir, RUN_COMPLETE_NAME)
    if not os.path.isfile(path):
        return None
    try:
        with open(path, encoding="utf-8") as fh:
            marker = json.load(fh)
    except (OSError, ValueError):
        return None
    required = {"arm", "replicate", "protocol_version", "protocol_sha256",
                "encoder_param_sha256", "runner_commit", "selected_step", "completed_at"}
    if not isinstance(marker, dict) or not required.issubset(marker):
        return None
    return marker


def job_is_complete(out_dir: str, arm_id: str, replicate: int) -> Dict[str, Any]:
    """A job counts as complete ONLY if its marker parses AND the validators pass again.

    The existence of a directory — or even of a marker file — is never sufficient.
    """
    marker = read_completion_marker(out_dir)
    if marker is None:
        return {"complete": False, "reason": "missing or unreadable RUN_COMPLETE.json"}
    if marker.get("arm") != arm_id or int(marker.get("replicate", -1)) != replicate:
        return {"complete": False, "reason": "completion marker is for a different job"}
    if marker.get("protocol_sha256") != ORUN.registered_protocol_sha256():
        return {"complete": False, "reason": "completion marker has a different protocol hash"}
    validation = validate_formal_artifacts(out_dir, arm_id, replicate)
    if not validation["valid"]:
        return {"complete": False, "reason": f"revalidation failed: {validation['reason']}",
                "validation": validation}
    return {"complete": True, "reason": "", "marker": marker, "validation": validation}


# ---------------------------------------------------------------------------
# The single formal job.
# ---------------------------------------------------------------------------

def run_formal_job(*, arm_id: str, replicate: int, out_dir: str,
                   confirm: Optional[str], protocol_sha256: Optional[str],
                   encoder: Any = None,
                   encoder_factory: Optional[Callable[[], Any]] = None,
                   config: Optional[ORUN.RunConfig] = None,
                   source_commit: str = "UNRECORDED",
                   timestamp: str = "UNRECORDED",
                   allow_batch_encoding: bool = True,
                   run_one: Callable[..., Dict[str, Any]] = ORUN.run_one,
                   ) -> Dict[str, Any]:
    """Execute exactly one arm and one replicate under the frozen protocol."""
    # -- 1-2. inputs, before any effect -------------------------------------------
    arm_id = validate_arm(arm_id)
    replicate = validate_replicate(replicate)
    validate_out_dir(out_dir)

    config = config or ORUN.RunConfig(mode=cfg.MODE_FORMAL)
    if config.mode != cfg.MODE_FORMAL:
        raise FormalJobError("a formal job requires a formal RunConfig")

    # -- 3. the guard, before anything material ------------------------------------
    guard = ORUN.guard_formal(config, confirm=confirm, protocol_sha256=protocol_sha256)

    # -- 4. protocol and registry ---------------------------------------------------
    protocol = ORUN.verify_protocol()
    if not protocol["matches"]:
        raise FormalJobError("the on-disk protocol no longer matches its integrity record")

    # -- 5. the real encoder --------------------------------------------------------
    if encoder is None:
        if encoder_factory is None:
            from seed_world.encoder import DINOv2Encoder
            encoder_factory = DINOv2Encoder
        encoder = encoder_factory()
    encoder_provenance = assert_reference_encoder(encoder)

    t0 = time.time()
    os.makedirs(out_dir, exist_ok=True)

    # -- 6-7. layouts, this arm's frozen validation bank, and the manifest ----------
    from seed_world import online_arms as A

    ctx = ORUN.build_layout_context(config)
    arm = A.build_arm(arm_id)
    val_bank = ORUN.build_validation_bank(arm, ctx, config, encoder,
                                          allow_batch=allow_batch_encoding)
    vman = ORUN.validation_manifest({arm_id: val_bank}, config)
    REC.write_json(os.path.join(out_dir, ORUN.VALIDATION_MANIFEST_NAME), vman)

    frozen = ORUN.freeze(out_dir, config, ctx,
                         validation_manifest_hash=vman["manifest_sha256"],
                         encoder_provenance=encoder_provenance,
                         source_commit=source_commit, timestamp=timestamp)

    seed_record = {
        "replicate_index": replicate,
        "registered_replicates": list(cfg.REPLICATES),
        "model_seed": S.derive_seed(S.ROLE_MODEL_INIT, replicate=replicate),
        "derivation": S.derivation_rule()["algorithm"],
        "note": ("the replicate is an index into the registered replicate list; every seed "
                 "is derived from it, never supplied directly"),
    }
    hashes = {
        "experiment_manifest_sha256": frozen["experiment_manifest"]["manifest_sha256"],
        "layout_manifest_sha256": frozen["layout_manifest"]["manifest_sha256"],
        "validation_manifest_sha256": vman["manifest_sha256"],
        "protocol": protocol,
        "registered_protocol_sha256": ORUN.registered_protocol_sha256(),
        "runner_commit": source_commit,
        "encoder": encoder_provenance,
        "seeds": seed_record,
        "guard": guard,
    }

    # -- 8. run_one, exactly once ---------------------------------------------------
    result = run_one(arm_id, replicate, ctx, config, encoder, val_bank, out_dir,
                     hashes=hashes, allow_batch_encoding=allow_batch_encoding)

    # -- 9. artifacts ---------------------------------------------------------------
    index = {
        "schema": "online_selection_records",
        "schema_version": "online-selection-1.0",
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "mode": cfg.MODE_FORMAL,
        "kind": "formal",
        "arm": arm_id,
        "replicate": replicate,
        "config": config.record(),
        "hashes": hashes,
        "runs": [result["record"]],
    }
    REC.write_json(os.path.join(out_dir, ORUN.SELECTION_RECORDS_NAME), index)

    figs = FIG.generate_all([result], os.path.join(out_dir, "figures"),
                            mode=cfg.MODE_FORMAL, total_steps=config.total_steps)
    REC.write_json(os.path.join(out_dir, "figure_hashes.json"), FIG.figure_hashes(figs))
    REC.write_json(os.path.join(out_dir, JOB_RECORD_NAME), {
        "arm": arm_id, "replicate": replicate, "out_dir": out_dir,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "protocol_sha256": protocol["registered_sha256"],
        "runner_commit": source_commit, "started_at": timestamp,
        "wall_clock_seconds": round(time.time() - t0, 3),
        "seeds": seed_record, "encoder": encoder_provenance,
        "confirmatory_payload_opened": False,
    })
    REC.write_json(os.path.join(out_dir, ORUN.REGISTRY_NAME),
                   REC.build_artifact_registry(out_dir, root_label=os.path.basename(out_dir),
                                               skip=(ORUN.REGISTRY_NAME,)))

    # -- 10. validate before claiming anything -------------------------------------
    validation = validate_formal_artifacts(out_dir, arm_id, replicate)
    REC.write_json(os.path.join(out_dir, "formal_validation.json"), validation)
    if not validation["valid"]:
        raise FormalJobError(
            f"formal artifacts failed validation ({validation['reason']}); "
            "no completion marker written, and the attempt directory is preserved as "
            "evidence — a retry must use a new directory")

    # -- 11. the completion marker, last ------------------------------------------
    marker = {
        "completed_at": timestamp,
        "arm": arm_id,
        "replicate": replicate,
        "out_dir": out_dir,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "protocol_sha256": protocol["registered_sha256"],
        "encoder_param_sha256": encoder_provenance["param_sha256"],
        "runner_commit": source_commit,
        "experiment_manifest_sha256": hashes["experiment_manifest_sha256"],
        "selected_step": validation["selected_step"],
        "selection_boundary_censored": validation["selection_boundary_censored"],
        "checkpoint_sha256": validation["checkpoint_sha256"],
        "wall_clock_seconds": round(time.time() - t0, 3),
        "confirmatory_payload_opened": False,
        "note": ("one arm, one replicate; no cross-version score or shared competence "
                 "coordinate is produced anywhere"),
    }
    REC.write_json(os.path.join(out_dir, RUN_COMPLETE_NAME), marker)
    return {"marker": marker, "validation": validation, "result": result, "out_dir": out_dir}


__all__ = [
    "RUN_COMPLETE_NAME", "JOB_RECORD_NAME", "FormalJobError",
    "validate_arm", "validate_replicate", "validate_out_dir", "assert_reference_encoder",
    "validate_formal_artifacts", "read_completion_marker", "job_is_complete",
    "run_formal_job",
]
