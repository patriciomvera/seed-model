"""Orchestration for the online random-walk bridge (protocol §8, §10, §13, §14).

The **common layer**: protocol/config loading and hash verification, seed derivation, layout
roles, paired stream identities, paired exogenous command generation, exposure accounting,
validation scheduling, artifact schemas, selection records, deterministic visualization entry
points, and run-state and failure handling. Everything package-specific lives in
``online_arms``; nothing here normalizes a scientific difference between the arms away.

**Modes.** ``smoke`` (default) and ``dry-run`` are always safe. ``formal`` additionally
requires an explicit confirmation token *and* the frozen protocol SHA-256 from
``online_protocol_registry.json``; without both, :func:`run` refuses. No ordinary test or
tool invocation can therefore start a 1,000-step five-replicate two-arm formal run, and
nothing here touches Colab or a sealed confirmatory layout.

**Failure handling (protocol §16.4).** Any error, invalid pose, corrupted stream, non-finite
value, or broken invariant marks the run ``invalid`` with its exact reason. An invalid run is
never silently resumed, reset, repaired, or counted as an early-stopped run — the protocol
has no early stopping to be confused with.
"""

from __future__ import annotations

import os
import platform
import sys
import time
import traceback
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import torch

from seed_world import online_arms as A
from seed_world import online_config as cfg
from seed_world import online_exposure as EX
from seed_world import online_layouts as OL
from seed_world import online_records as REC
from seed_world import online_seeds as S
from seed_world import online_streams as ST
from seed_world import stage_b_config as sbcfg
from seed_world import stage_b_model as M
from seed_world.encoder import build_encoder_manifest
from seed_world.manifest import build_morphology_manifest
from seed_world.pipeline import build_perception_pipeline_manifest
from seed_world.policy import POLICY_MANIFEST, manifest_hash as policy_manifest_hash
from seed_world.provenance import sha256_of

_V0_2_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_REPO_ROOT = os.path.dirname(_V0_2_ROOT)
DEFAULT_OUT_DIR = os.path.join(_V0_2_ROOT, "experiments", cfg.EXPERIMENT_ID)
SMOKE_OUT_DIR = os.path.join(DEFAULT_OUT_DIR, "_smoke")
PROTOCOL_FILE = os.path.join(_REPO_ROOT, cfg.PROTOCOL_PATH)
PROTOCOL_REGISTRY = os.path.join(DEFAULT_OUT_DIR, "online_protocol_registry.json")

EXPERIMENT_MANIFEST_NAME = "online_experiment_manifest.json"
LAYOUT_MANIFEST_NAME = "online_layout_role_manifest.json"
VALIDATION_MANIFEST_NAME = "online_validation_stream_manifest.json"
SELECTION_RECORDS_NAME = "online_selection_records.json"
REGISTRY_NAME = "online_artifact_registry.json"


class FormalRunRefused(RuntimeError):
    """The formal-execution guard refused to start a formal run."""


# ---------------------------------------------------------------------------
# Run configuration.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class RunConfig:
    """Every knob, defaulting to the registered formal values (protocol §8.3, §10)."""

    mode: str = cfg.DEFAULT_MODE
    n_layouts: int = cfg.N_LAYOUTS
    n_train_layouts: int = cfg.N_TRAIN_LAYOUTS
    n_validation_layouts: int = cfg.N_VALIDATION_LAYOUTS
    n_confirmatory_layouts: int = cfg.N_CONFIRMATORY_LAYOUTS
    streams_per_train_layout: int = cfg.FORMAL_STREAMS_PER_TRAIN_LAYOUT
    val_streams_per_layout: int = cfg.VAL_STREAMS_PER_LAYOUT
    val_transitions_per_stream: int = cfg.VAL_TRANSITIONS_PER_STREAM
    total_steps: int = cfg.FORMAL_TOTAL_STEPS
    validation_interval: int = cfg.VALIDATION_INTERVAL
    replicates: Tuple[int, ...] = cfg.REPLICATES
    layout_seed_base: int = cfg.ONLINE_LAYOUT_SEED_BASE
    encode_chunk: int = 128

    @property
    def batch_size(self) -> int:
        return self.n_train_layouts * self.streams_per_train_layout

    @property
    def n_validation_transitions(self) -> int:
        return (self.n_validation_layouts * self.val_streams_per_layout
                * self.val_transitions_per_stream)

    def validation_schedule(self) -> Tuple[int, ...]:
        return cfg.validation_schedule(self.total_steps, self.validation_interval)

    def eligible_steps(self) -> Tuple[int, ...]:
        return cfg.eligible_steps(self.total_steps, self.validation_interval)

    def fixed_exposure_steps(self) -> Tuple[int, ...]:
        """Steps at which the full reporting metric set is evaluated.

        For the registered formal shape this is exactly the protocol's list
        (``100, 250, 500, 600, 700, 1000``, §11.4) — a value the protocol owns and no runtime
        argument may alter. A smoke or dry-run configuration has a far shorter grid on which
        none of those steps exists, so it uses its own eligible steps instead; that keeps the
        smoke test exercising the metric and artifact path end to end without ever
        substituting a different list into a formal run.
        """
        if self.is_registered_formal_shape():
            return cfg.FIXED_EXPOSURE_STEPS
        registered = tuple(s for s in cfg.FIXED_EXPOSURE_STEPS if s in self.eligible_steps())
        return registered or self.eligible_steps()

    def record(self) -> Dict[str, Any]:
        return {
            "mode": self.mode,
            "n_layouts": self.n_layouts,
            "n_train_layouts": self.n_train_layouts,
            "n_validation_layouts": self.n_validation_layouts,
            "n_confirmatory_layouts": self.n_confirmatory_layouts,
            "streams_per_train_layout": self.streams_per_train_layout,
            "n_streams": self.batch_size,
            "batch_size": self.batch_size,
            "val_streams_per_layout": self.val_streams_per_layout,
            "val_transitions_per_stream": self.val_transitions_per_stream,
            "n_validation_transitions": self.n_validation_transitions,
            "total_steps": self.total_steps,
            "validation_interval": self.validation_interval,
            "validation_schedule": list(self.validation_schedule()),
            "eligible_steps": list(self.eligible_steps()),
            "n_eligible": len(self.eligible_steps()),
            "fixed_exposure_steps": list(self.fixed_exposure_steps()),
            "replicates": list(self.replicates),
            "layout_seed_base": self.layout_seed_base,
            "replay_buffer_size": cfg.REPLAY_BUFFER_SIZE,
            "reset_policy": cfg.RESET_POLICY,
        }

    def is_registered_formal_shape(self) -> bool:
        """True only if every registered formal quantity is exactly as frozen."""
        return (self.n_layouts == cfg.N_LAYOUTS
                and self.n_train_layouts == cfg.N_TRAIN_LAYOUTS
                and self.n_validation_layouts == cfg.N_VALIDATION_LAYOUTS
                and self.n_confirmatory_layouts == cfg.N_CONFIRMATORY_LAYOUTS
                and self.streams_per_train_layout == cfg.FORMAL_STREAMS_PER_TRAIN_LAYOUT
                and self.batch_size == cfg.FORMAL_N_STREAMS == cfg.BATCH_SIZE
                and self.val_streams_per_layout == cfg.VAL_STREAMS_PER_LAYOUT
                and self.val_transitions_per_stream == cfg.VAL_TRANSITIONS_PER_STREAM
                and self.n_validation_transitions == cfg.VAL_N_TRANSITIONS
                and self.total_steps == cfg.FORMAL_TOTAL_STEPS
                and self.validation_interval == cfg.VALIDATION_INTERVAL
                and tuple(self.replicates) == cfg.REPLICATES
                and self.layout_seed_base == cfg.ONLINE_LAYOUT_SEED_BASE)


def smoke_config(**overrides) -> RunConfig:
    """A deliberately tiny, clearly non-formal configuration.

    Dedicated smoke-only sizes and its own output directory. It uses **train-role layouts
    only** for streams and **validation-role layouts only** for validation; sealed
    confirmatory layouts are never touched, and ``open_layout`` would refuse anyway.
    """
    base = dict(mode=cfg.MODE_SMOKE, n_layouts=cfg.N_LAYOUTS,
                n_train_layouts=4, n_validation_layouts=2, n_confirmatory_layouts=8,
                streams_per_train_layout=2, val_streams_per_layout=1,
                val_transitions_per_stream=3, total_steps=8, validation_interval=4,
                replicates=(0,), encode_chunk=8)
    base.update(overrides)
    return RunConfig(**base)


# ---------------------------------------------------------------------------
# Environment / determinism.
# ---------------------------------------------------------------------------

def _pin_threads() -> None:
    torch.set_num_threads(cfg.TORCH_NUM_THREADS)


def environment_record() -> Dict[str, Any]:
    return {"python_version": sys.version.split()[0], "torch_version": torch.__version__,
            "numpy_version": np.__version__, "platform": platform.platform(),
            "machine": platform.machine(), "cpu_count": os.cpu_count(),
            "torch_num_threads": torch.get_num_threads(),
            "cuda_available": bool(torch.cuda.is_available()),
            "device": "cuda" if torch.cuda.is_available() else "cpu"}


def deterministic_settings() -> Dict[str, Any]:
    return {"seed_derivation": S.derivation_rule()["algorithm"],
            "python_hash_prohibited": True,
            "parameter_init": "torch.manual_seed(replicate) immediately before construction",
            "batch_composition": ("the batch IS the stream bank in stream order; no "
                                  "randint sampling and therefore no batch-order seed"),
            "torch_num_threads_pinned": cfg.TORCH_NUM_THREADS,
            "note": ("bit-identical reproduction is guaranteed only within a pinned software "
                     "stack and device class; cross-device identity is not claimed")}


# ---------------------------------------------------------------------------
# The formal-execution guard (authorization §7).
# ---------------------------------------------------------------------------

def registered_protocol_sha256(registry_path: str = PROTOCOL_REGISTRY) -> str:
    import json
    with open(registry_path, "r", encoding="utf-8") as fh:
        registry = json.load(fh)
    return registry["content"]["documents"]["protocol"]["sha256"]


def verify_protocol(protocol_path: str = PROTOCOL_FILE,
                    registry_path: str = PROTOCOL_REGISTRY) -> Dict[str, Any]:
    """Compare the on-disk protocol against the frozen integrity record."""
    on_disk = REC.file_sha256(protocol_path)
    registered = registered_protocol_sha256(registry_path)
    return {"protocol_path": cfg.PROTOCOL_PATH, "on_disk_sha256": on_disk,
            "registered_sha256": registered, "matches": on_disk == registered}


def guard_formal(config: RunConfig, *, confirm: Optional[str],
                 protocol_sha256: Optional[str],
                 registry_path: str = PROTOCOL_REGISTRY) -> Dict[str, Any]:
    """Refuse a formal run unless every condition is met. Smoke/dry-run pass through."""
    if config.mode != cfg.MODE_FORMAL:
        return {"formal": False, "mode": config.mode}
    if confirm != cfg.FORMAL_CONFIRMATION_TOKEN:
        raise FormalRunRefused(
            "formal execution requires the explicit confirmation token; no default, test, or "
            "ordinary tool path supplies it — it must be passed deliberately")
    check = verify_protocol(registry_path=registry_path)
    if not protocol_sha256:
        raise FormalRunRefused("formal execution requires the frozen protocol SHA-256")
    if protocol_sha256 != check["registered_sha256"]:
        raise FormalRunRefused(
            f"supplied protocol hash {protocol_sha256} != registered "
            f"{check['registered_sha256']}")
    if not check["matches"]:
        raise FormalRunRefused(
            "the on-disk protocol no longer matches its frozen integrity record; the "
            "protocol changed after freeze and a new version is required")
    if not config.is_registered_formal_shape():
        raise FormalRunRefused(
            "the run configuration is not the registered formal shape; a runtime argument "
            "may never silently execute a different protocol")
    return {"formal": True, "protocol": check}


# ---------------------------------------------------------------------------
# Layouts and the frozen validation bank.
# ---------------------------------------------------------------------------

def build_layout_context(config: RunConfig) -> Dict[str, Any]:
    """Generate the bank, resolve roles, and select the layouts this run will use."""
    bank = OL.build_bank(config.n_layouts, seed_base=config.layout_seed_base)
    train_all = OL.role_layout_ids(bank, cfg.ROLE_TRAIN)
    val_all = OL.role_layout_ids(bank, cfg.ROLE_VALIDATION)
    sealed = OL.role_layout_ids(bank, cfg.ROLE_CONFIRMATORY)
    train = train_all[:config.n_train_layouts]
    val = val_all[:config.n_validation_layouts]
    if len(train) != config.n_train_layouts or len(val) != config.n_validation_layouts:
        raise RuntimeError("not enough role layouts for the requested configuration")
    overlap = set(train) & set(val)
    if overlap:
        raise RuntimeError(f"train/validation layout overlap: {sorted(overlap)}")
    if (set(train) | set(val)) & set(sealed):
        raise RuntimeError("a sealed confirmatory layout entered train or validation")
    return {"bank": bank, "train_layout_ids": train, "validation_layout_ids": val,
            "sealed_layout_ids": sealed,
            "disjoint_from_stage_a": OL.assert_disjoint_from_stage_a(bank)}


def build_validation_bank(arm: A.OnlineArm, ctx: Dict[str, Any], config: RunConfig,
                          encoder, *, allow_batch: bool = True) -> Dict[str, Any]:
    """Generate the frozen validation bank ONCE for one arm and cache its latents.

    Validation-only layouts and validation-only seeds, deterministic, paired attempted
    commands across arms, identical across replicates. Generated once and never regenerated
    or resampled at a later checkpoint (protocol §10.1).
    """
    specs = ST.validation_stream_specs(ctx["validation_layout_ids"],
                                       streams_per_layout=config.val_streams_per_layout)
    bank = ST.StreamBank(arm, specs, ctx["bank"], encoder,
                         allow_batch_encoding=allow_batch, encode_chunk=config.encode_chunk)
    z_t, action, z_t1, lids, pids = [], [], [], [], []
    for _ in range(config.val_transitions_per_stream):
        batch = bank.step()
        z_t.append(batch.z_t)
        action.append(batch.action)
        z_t1.append(batch.z_t1)
        lids.extend(d["layout_id"] for d in batch.diagnostics)
        pids.extend(d["paired_command_id"] for d in batch.diagnostics)
    out = {
        "z_t": np.concatenate(z_t), "action": np.concatenate(action),
        "z_t1": np.concatenate(z_t1), "layout_id": np.asarray(lids),
        "paired_command_id": pids,
        "n_transitions": int(len(lids)),
        "layout_ids": list(ctx["validation_layout_ids"]),
        "streams": bank.stream_records(),
        "movement": bank.movement_summary(),
        "identity_sha256": sha256_of(pids),
    }
    if out["n_transitions"] != config.n_validation_transitions:
        raise RuntimeError(
            f"validation bank has {out['n_transitions']} transitions, expected "
            f"{config.n_validation_transitions}")
    return out


def validation_manifest(banks: Dict[str, Dict[str, Any]], config: RunConfig
                        ) -> Dict[str, Any]:
    """The frozen validation-bank manifest, recorded before training."""
    ids = {arm: b["identity_sha256"] for arm, b in banks.items()}
    content = {
        "schema": "online_validation_stream_manifest",
        "schema_version": "online-validation-stream-1.0",
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "n_validation_layouts": config.n_validation_layouts,
        "streams_per_layout": config.val_streams_per_layout,
        "transitions_per_stream": config.val_transitions_per_stream,
        "n_transitions_per_arm": config.n_validation_transitions,
        "frozen_once": True,
        "reused_unchanged_at_every_checkpoint": True,
        "identical_across_replicates": True,
        "excluded_from_training_exposure": True,
        "latent_caching": "encoder is frozen, so validation latents are encoded once per arm",
        "paired_command_identity_sha256": ids,
        "paired_across_arms": len(set(ids.values())) == 1,
        "per_arm": {arm: {"layout_ids": b["layout_ids"], "streams": b["streams"],
                          "movement": b["movement"]} for arm, b in banks.items()},
    }
    return {"content": content, "manifest_sha256": sha256_of(content)}


# ---------------------------------------------------------------------------
# Freeze.
# ---------------------------------------------------------------------------

def freeze(out_dir: str, config: RunConfig, ctx: Dict[str, Any], *,
           validation_manifest_hash: str, encoder_provenance: Dict[str, Any],
           source_commit: str = "UNRECORDED", timestamp: str = "UNRECORDED"
           ) -> Dict[str, Any]:
    """Write the experiment manifest. Produces no training or validation metric."""
    layout_manifest = OL.build_role_manifest(ctx["bank"], source_commit=source_commit,
                                             creation_timestamp=timestamp)
    seed_map = S.resolve_mapping(ctx["train_layout_ids"], ctx["validation_layout_ids"],
                                 replicates=config.replicates,
                                 streams_per_train_layout=config.streams_per_train_layout,
                                 streams_per_validation_layout=config.val_streams_per_layout)
    arms = {a: A.build_arm(a).record() for a in cfg.ARMS}
    content = {
        "schema": "online_experiment_manifest",
        "schema_version": "online-experiment-1.0",
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol": verify_protocol(),
        "protocol_version": cfg.PROTOCOL_VERSION,
        "mode": config.mode,
        "source_commit": source_commit,
        "registered_settings": cfg.registered_settings(),
        "run_config": config.record(),
        "is_registered_formal_shape": config.is_registered_formal_shape(),
        "layout_manifest_sha256": layout_manifest["manifest_sha256"],
        "train_layout_ids": ctx["train_layout_ids"],
        "validation_layout_ids": ctx["validation_layout_ids"],
        "sealed_confirmatory_layout_ids": ctx["sealed_layout_ids"],
        "sealed_opened": False,
        "stage_a_disjointness": ctx["disjoint_from_stage_a"],
        "validation_manifest_sha256": validation_manifest_hash,
        "seed_mapping": seed_map,
        "arms": arms,
        "morphology_manifest_sha256": build_morphology_manifest(
            A.V02BinocularArm().morphology)["manifest_sha256"],
        "encoder_manifest_sha256": build_encoder_manifest()["manifest_sha256"],
        "encoder": encoder_provenance,
        "perception_pipeline_manifest_sha256":
            build_perception_pipeline_manifest()["manifest_sha256"],
        "policy": {"manifest": POLICY_MANIFEST, "manifest_hash": policy_manifest_hash(),
                   "exogenous": True,
                   "note": "consumes only its RNG; reads no pose, percept, collision, world"},
        "inherited_from_executable_v0_1": sbcfg.inherited_settings(),
        "deterministic_settings": deterministic_settings(),
        "environment": environment_record(),
        "freeze_timestamp": timestamp,
    }
    manifest = {"content": content, "manifest_sha256": sha256_of(content)}
    REC.write_json(os.path.join(out_dir, LAYOUT_MANIFEST_NAME), layout_manifest)
    REC.write_json(os.path.join(out_dir, EXPERIMENT_MANIFEST_NAME), manifest)
    return {"experiment_manifest": manifest, "layout_manifest": layout_manifest,
            "seed_mapping": seed_map}


# ---------------------------------------------------------------------------
# One (arm, replicate) run.
# ---------------------------------------------------------------------------

def run_one(arm_id: str, replicate: int, ctx: Dict[str, Any], config: RunConfig,
            encoder, val_bank: Dict[str, Any], out_dir: str, *,
            hashes: Optional[Dict[str, Any]] = None,
            allow_batch_encoding: bool = True,
            keep_diagnostics: bool = True,
            figure_stream_ids: Sequence[int] = (0,)) -> Dict[str, Any]:
    """Train one arm for one replicate through the FULL registered step allocation.

    No early stopping: the loop runs ``config.total_steps`` updates unless an invariant
    breaks, in which case the run is marked ``invalid`` with its exact reason.
    """
    _pin_threads()
    t0 = time.time()
    arm = A.build_arm(arm_id)
    specs = ST.training_stream_specs(ctx["train_layout_ids"], replicate,
                                     streams_per_layout=config.streams_per_train_layout)
    schedule = config.validation_schedule()
    eligible = config.eligible_steps()
    fixed = config.fixed_exposure_steps()

    timings = {"stream_build": 0.0, "simulation_and_encode": 0.0, "optimizer": 0.0,
               "validation": 0.0, "artifacts": 0.0}
    bank: Optional[ST.StreamBank] = None
    curve: List[List[float]] = []
    exposure_at_ckpt: Dict[str, Dict[str, Any]] = {}
    fixed_metrics: Dict[str, Any] = {}
    all_diags: List[List[Dict[str, Any]]] = []
    fig_ids = set(int(s) for s in figure_stream_ids)
    fig_rows: List[Dict[str, Any]] = []          # retained ONLY for the diagnostic streams
    run_status, status_reason = cfg.RUN_STATUS_COMPLETE, "registered_step_allocation_completed"

    model = arm.build_model(replicate)
    init_sha = M.state_dict_sha256(model.state_dict())
    opt = torch.optim.AdamW(model.parameters(), lr=sbcfg.LEARNING_RATE,
                            weight_decay=sbcfg.WEIGHT_DECAY)
    acct = EX.ExposureAccountant(batch_size=config.batch_size, n_streams=config.batch_size,
                                 total_steps=config.total_steps)
    states: Dict[int, Dict[str, torch.Tensor]] = {}

    try:
        t = time.time()
        bank = ST.StreamBank(arm, specs, ctx["bank"], encoder,
                             allow_batch_encoding=allow_batch_encoding,
                             encode_chunk=config.encode_chunk)
        timings["stream_build"] += time.time() - t
        counts = bank.layout_stream_counts()
        if len(set(counts.values())) != 1:
            raise RuntimeError(f"unbalanced streams per training layout: {counts}")

        # Step 0 — the initialization diagnostic. Never eligible for selection.
        t = time.time()
        err0 = REC.validation_error(arm, model, val_bank["z_t"], val_bank["action"],
                                    val_bank["z_t1"])
        timings["validation"] += time.time() - t
        curve.append([0, err0])
        exposure_at_ckpt["0"] = acct.snapshot()

        for step in range(1, config.total_steps + 1):
            t = time.time()
            batch = bank.step()
            timings["simulation_and_encode"] += time.time() - t

            acct.record_batch(batch.diagnostics)
            if keep_diagnostics:
                all_diags.append(batch.diagnostics)
            for i, d in enumerate(batch.diagnostics):
                if int(d["stream_id"]) in fig_ids:
                    fig_rows.append({**d, "optimizer_step": step,
                                     "_z_t": batch.z_t[i], "_action": batch.action[i],
                                     "_z_t1": batch.z_t1[i]})

            t = time.time()
            pred = model(REC.to_tensor(batch.z_t), REC.to_tensor(batch.action))
            loss = arm.training_loss(pred, REC.to_tensor(batch.z_t1))
            if not torch.isfinite(loss):
                raise RuntimeError(f"non-finite training loss at step {step}")
            opt.zero_grad()
            loss.backward()
            grads = [p.grad for p in model.parameters() if p.grad is not None]
            if not all(torch.isfinite(g).all() for g in grads):
                raise RuntimeError(f"non-finite gradient at step {step}")
            torch.nn.utils.clip_grad_norm_(model.parameters(), sbcfg.GRAD_CLIP_NORM)
            opt.step()
            timings["optimizer"] += time.time() - t

            if step in schedule:
                t = time.time()
                err = REC.validation_error(arm, model, val_bank["z_t"], val_bank["action"],
                                           val_bank["z_t1"])
                timings["validation"] += time.time() - t
                curve.append([step, err])
                exposure_at_ckpt[str(step)] = acct.snapshot()
                states[step] = {k: v.detach().clone() for k, v in model.state_dict().items()}
                if step in fixed:
                    cells = REC.evaluate_arm(arm, model, val_bank, replicate=replicate)
                    fixed_metrics[str(step)] = {
                        "cells": cells, "aggregate": REC.aggregate_cells(cells),
                        "exposure": acct.snapshot()}
    except Exception as exc:                       # noqa: BLE001 — any failure invalidates
        run_status = cfg.RUN_STATUS_INVALID
        status_reason = f"{type(exc).__name__}: {exc}"
        traceback.print_exc()

    # Selection happens AFTER the complete run, from the eligible grid only.
    selection: Dict[str, Any]
    ckpt_sha = ""
    if run_status == cfg.RUN_STATUS_COMPLETE and len(curve) > 1:
        selection = REC.select_checkpoint(curve, eligible, final_step=config.total_steps)
        best = states.get(selection["selected_step"])
        if best is None:
            run_status = cfg.RUN_STATUS_INVALID
            status_reason = "selected checkpoint state missing"
            selection["state_available"] = False
        else:
            ckpt_sha = M.state_dict_sha256(best)
            t = time.time()
            ck = os.path.join(out_dir, "checkpoints",
                              f"{arm_id}_replicate{replicate}.pt")
            os.makedirs(os.path.dirname(ck), exist_ok=True)
            torch.save(best, ck)
            timings["artifacts"] += time.time() - t
    else:
        selection = {"selected_step": None, "selected_error": None,
                     "criterion": cfg.SELECTION_RULE, "tie_break": "earliest eligible step",
                     "tie_epsilon": cfg.SELECTION_TIE_EPS, "eligible_steps": list(eligible),
                     "step_0_eligible": False, "step_0_role": cfg.STEP0_ROLE,
                     "selection_boundary_censored": False,
                     "boundary_step": config.total_steps,
                     "boundary_note": "no selection: the run did not complete"}

    # Per-transition prediction error on the diagnostic streams, computed post hoc with the
    # selected checkpoint. God's-eye analysis output: it feeds figures and the sidecar only.
    figure_data: List[Dict[str, Any]] = []
    if fig_rows and run_status == cfg.RUN_STATUS_COMPLETE and selection["selected_step"]:
        best = states[selection["selected_step"]]
        eval_model = arm.build_model(replicate)
        eval_model.load_state_dict(best)
        eval_model.eval()
        zt = np.stack([r["_z_t"] for r in fig_rows])
        ac = np.stack([r["_action"] for r in fig_rows])
        zn = np.stack([r["_z_t1"] for r in fig_rows])
        with torch.no_grad():
            pred = eval_model(REC.to_tensor(zt), REC.to_tensor(ac)).cpu().numpy()
        err = arm.cosine_error_np(pred, zn)
        copy_err = arm.cosine_error_np(zt, zn)
        for r, e, c in zip(fig_rows, err, copy_err):
            figure_data.append({k: v for k, v in r.items() if not k.startswith("_")}
                               | {"prediction_error": float(e), "copy_error": float(c)})

    t = time.time()
    if keep_diagnostics and all_diags:
        REC.write_sidecar(
            os.path.join(out_dir, "diagnostics", f"{arm_id}_replicate{replicate}.npz"),
            [d for stepdiags in all_diags for d in stepdiags])
    timings["artifacts"] += time.time() - t

    movement = bank.movement_summary() if bank is not None else {}
    exposure_report = acct.report(
        layouts={"train_layout_ids": ctx["train_layout_ids"],
                 "validation_layout_ids": ctx["validation_layout_ids"],
                 "streams_per_train_layout": config.streams_per_train_layout,
                 "layout_stream_counts": bank.layout_stream_counts() if bank else {}},
        seeds={"model_seed": int(replicate),
               "policy_seeds": [s.policy_seed for s in specs],
               "pose_seeds": [s.pose_seed for s in specs]},
        validation={"n_transitions": val_bank["n_transitions"],
                    "identity_sha256": val_bank["identity_sha256"],
                    "excluded_from_training_totals": True},
        movement=movement, wall_clock_seconds=time.time() - t0)

    record = REC.build_selection_record(
        arm=arm, replicate=replicate, mode=config.mode,
        validation_curve=curve, exposure_at_checkpoint=exposure_at_ckpt,
        fixed_exposure_metrics=fixed_metrics, selection=selection,
        run_status=run_status, status_reason=status_reason,
        checkpoint_sha256=ckpt_sha, initial_state_sha256=init_sha,
        seeds={"model_seed": int(replicate), "replicate": int(replicate),
               "derivation": S.derivation_rule()["algorithm"],
               "stream_specs": [s.as_record() for s in specs]},
        pairing={"paired_with": [a for a in cfg.ARMS if a != arm_id],
                 "paired_on": ["layout roles", "stream identities", "starting poses",
                               "attempted commands", "policy seed namespace"],
                 "not_paired_on": ["realized trajectories", "observations",
                                   "collision and sliding exposure", "traveled distance",
                                   "latent dimensionality", "parameter count"]},
        hashes=hashes or {}, exposure_report=exposure_report,
        timings={k: round(v, 4) for k, v in timings.items()})

    return {"record": record, "run_status": run_status, "status_reason": status_reason,
            "validation_curve": curve, "selection": selection,
            "stream_records": bank.stream_records() if bank else [], "movement": movement,
            "diagnostics": all_diags if keep_diagnostics else [],
            "figure_data": figure_data,
            "world": (ctx["bank"], ctx["train_layout_ids"])}


__all__ = [
    "DEFAULT_OUT_DIR", "SMOKE_OUT_DIR", "PROTOCOL_FILE", "PROTOCOL_REGISTRY",
    "EXPERIMENT_MANIFEST_NAME", "LAYOUT_MANIFEST_NAME", "VALIDATION_MANIFEST_NAME",
    "SELECTION_RECORDS_NAME", "REGISTRY_NAME",
    "FormalRunRefused", "RunConfig", "smoke_config",
    "environment_record", "deterministic_settings",
    "registered_protocol_sha256", "verify_protocol", "guard_formal",
    "build_layout_context", "build_validation_bank", "validation_manifest",
    "freeze", "run_one",
]
