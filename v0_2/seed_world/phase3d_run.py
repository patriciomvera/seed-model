"""Phase 3-D orchestration: the engineering smoke, the summaries, and the discovery guard.

Three responsibilities, deliberately separated.

**The guard.** :func:`guard_discovery` is the only door to a real discovery run, and it is
shut. It refuses while the protocol is a draft, while any of the eleven candidate decisions is
unapproved, while a required manifest hash is absent, while checkpoint provenance is
incomplete, when a split is ambiguous or sealed, and when an output identity would collide
with an existing valid attempt. No default, test, or ordinary tool path supplies the
confirmation token. Green infrastructure is not a reason to run a campaign.

**The smoke.** :func:`run_smoke` is explicitly **non-scientific** and **calibration-only**. It
walks the whole production path — paired rollouts, branch parity, manifest-ordered checkpoint
loading, frozen-predictor enforcement, the four raw cells, the three contrasts, exposure and
reset accounting, artifact registration — on calibration layouts with signed fixture
checkpoints, and marks every artifact it writes. Its numbers mean nothing and are never
aggregated, compared, or promoted.

**The summaries.** Consolidated CSVs and a JSON integrity report, written so a reader can
inspect the science without opening a checkpoint or a large NPZ. Every row carries its
checkpoint identity, because three of the five formally selected binocular checkpoints are
right-censored at the closed campaign's 1,000-update ceiling and no derived number may hide
that.
"""

from __future__ import annotations

import csv
import datetime as _dt
import os
import platform
import subprocess
import sys
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from seed_world import phase3d_artifacts as ART
from seed_world import phase3d_checkpoints as CK
from seed_world import phase3d_config as cfg
from seed_world import phase3d_dynamics as DYN
from seed_world import phase3d_factorial as FA
from seed_world import phase3d_layouts as PL
from seed_world import phase3d_resets as RS
from seed_world import phase3d_rollout as RO
from seed_world import phase3d_seeds as S
from seed_world import phase3d_world as PW
from seed_world.encoder_guard import COMMITTED_ENCODER_PARAM_SHA256
from seed_world.manifest import build_morphology_manifest
from seed_world.morphology import PRIMARY_MORPHOLOGY
from seed_world.online_arms import V02BinocularArm
from seed_world.online_records import write_json
from seed_world.pipeline import build_perception_pipeline_manifest
from seed_world.policy import POLICY_MANIFEST, manifest_hash as policy_manifest_hash
from seed_world.provenance import sha256_of

_V0_2_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_REPO_ROOT = os.path.dirname(_V0_2_ROOT)
DEFAULT_CAMPAIGN_DIR = os.path.join(_V0_2_ROOT, "experiments", cfg.EXPERIMENT_ID)

SMOKE_SESSION_PREFIX: str = "session-"


class DiscoveryRefused(RuntimeError):
    """The discovery guard refused to start a real Phase 3-D discovery run."""


class SmokeError(RuntimeError):
    """The engineering smoke broke an invariant."""


# ---------------------------------------------------------------------------
# Run configuration.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class RunConfig:
    """Every knob. Scientific values arrive from a manifest, never from a CLI default.

    The defaults here are the *candidate* values recorded in
    :mod:`seed_world.phase3d_config`, and they exist so the engineering smoke can run at all.
    ``is_candidate_shape`` reports whether a configuration still stands on unapproved
    candidates, and the discovery guard refuses when it does.
    """

    mode: str = cfg.DEFAULT_MODE
    split: str = cfg.SPLIT_CALIBRATION
    n_layouts: int = 2
    streams_per_layout: int = 2
    transitions_per_stream: int = 16
    reset_interval: int = cfg.CANDIDATE_RESET_INTERVAL
    n_checkpoint_blocks: int = 2
    shuffle_construction: str = FA.SHUFFLE_FROM_SEED
    allow_identity_permutation: bool = False
    allow_batch_encoding: bool = False
    encode_chunk: int = 32

    @property
    def n_streams(self) -> int:
        return self.n_layouts * self.streams_per_layout

    @property
    def n_matched_pairs(self) -> int:
        return self.n_streams * self.transitions_per_stream

    def reset_policy(self) -> RS.ResetPolicy:
        return RS.ResetPolicy(policy=RS.POLICY_PERIODIC, interval=self.reset_interval)

    def is_candidate_shape(self) -> bool:
        """True while any scientific value still comes from an unapproved candidate."""
        return bool(cfg.unresolved_decisions())

    def record(self) -> Dict[str, Any]:
        return {
            "mode": self.mode, "split": self.split, "n_layouts": self.n_layouts,
            "streams_per_layout": self.streams_per_layout, "n_streams": self.n_streams,
            "transitions_per_stream": self.transitions_per_stream,
            "n_matched_pairs": self.n_matched_pairs,
            "n_evaluated_transitions_all_cells": self.n_matched_pairs * len(cfg.CELLS),
            "exposure_unit": "evaluated_transitions",
            "reset_interval": self.reset_interval,
            "n_checkpoint_blocks": self.n_checkpoint_blocks,
            "shuffle_construction": self.shuffle_construction,
            "allow_identity_permutation": self.allow_identity_permutation,
            "encoding_path": ("batched" if self.allow_batch_encoding
                              else "canonical individual"),
            "encoding_path_note": ("Phase 3-D changes neither the perception nor the inference "
                                   "path, so the batching question stays closed; the canonical "
                                   "individual path is the default and the executed path is "
                                   "recorded"),
            "is_candidate_shape": self.is_candidate_shape(),
            "unresolved_decisions": cfg.unresolved_decisions(),
        }


def smoke_config(**overrides) -> RunConfig:
    """A deliberately tiny, unmistakably non-formal, calibration-only configuration."""
    base: Dict[str, Any] = dict(mode=cfg.MODE_SMOKE, split=cfg.SPLIT_CALIBRATION,
                                n_layouts=2, streams_per_layout=2, transitions_per_stream=12,
                                reset_interval=4, n_checkpoint_blocks=2)
    base.update(overrides)
    config = RunConfig(**base)
    if config.split not in cfg.SMOKE_ALLOWED_SPLITS:
        raise SmokeError(
            f"the engineering smoke may use only {cfg.SMOKE_ALLOWED_SPLITS}; refused "
            f"{config.split!r}")
    return config


# ---------------------------------------------------------------------------
# Environment / code identity.
# ---------------------------------------------------------------------------

def utc_now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).isoformat()


def git_commit() -> str:
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                             cwd=_REPO_ROOT)
        return out.stdout.strip() if out.returncode == 0 else "UNRECORDED"
    except Exception:                                    # noqa: BLE001 - provenance, not logic
        return "UNRECORDED"


def environment_record() -> Dict[str, Any]:
    """Environment provenance. Deliberately carries no absolute path and no machine secret."""
    import torch
    return {"python_version": sys.version.split()[0], "torch_version": torch.__version__,
            "numpy_version": np.__version__, "platform_system": platform.system(),
            "platform_release": platform.release(), "machine": platform.machine(),
            "cpu_count": os.cpu_count(), "cuda_available": bool(torch.cuda.is_available()),
            "device": "cuda" if torch.cuda.is_available() else "cpu"}


def code_identity_record() -> Dict[str, Any]:
    return {"git_commit": git_commit(), "experiment_id": cfg.EXPERIMENT_ID,
            "protocol_version": cfg.PROTOCOL_VERSION, "protocol_status": cfg.PROTOCOL_STATUS,
            "protocol_path": cfg.PROTOCOL_PATH,
            "implementation_plan_path": cfg.IMPLEMENTATION_PLAN_PATH,
            "bridge_closing_path": cfg.BRIDGE_CLOSING_PATH}


def fixture_encoder_provenance(encoder) -> Dict[str, Any]:
    """Provenance for whatever encoder was used, refusing to overstate a substitute."""
    is_reference = bool(getattr(encoder, "is_reference_geometry", False))
    return {
        "class": type(encoder).__name__,
        "is_reference_geometry": is_reference,
        "param_sha256": getattr(encoder, "param_sha256", None),
        "committed_encoder_param_sha256": COMMITTED_ENCODER_PARAM_SHA256,
        "embedding_dim": int(getattr(encoder, "embedding_dim", 0)),
        "note": ("the frozen hash-verified DINOv2-small encoder" if is_reference else
                 "A DETERMINISTIC SUBSTITUTE, NOT the frozen encoder: it certifies "
                 "infrastructure only and no result computed with it has perceptual meaning"),
    }


# ---------------------------------------------------------------------------
# The discovery guard.
# ---------------------------------------------------------------------------

def guard_discovery(config: RunConfig, *, confirm: Optional[str],
                    approvals: Optional[Dict[str, Any]] = None,
                    manifest_hashes: Optional[Dict[str, Optional[str]]] = None,
                    checkpoint_entries: Sequence[CK.CheckpointEntry] = (),
                    out_dir: Optional[str] = None,
                    requested_splits: Sequence[str] = ()) -> Dict[str, Any]:
    """Refuse a discovery run unless every condition is met. Never returns a soft warning.

    Each refusal names its condition, because a guard that fails vaguely gets bypassed.
    """
    refusals: List[str] = []

    if config.mode != cfg.MODE_DISCOVERY:
        return {"discovery": False, "mode": config.mode}

    if cfg.PROTOCOL_STATUS != "FROZEN":
        refusals.append(
            f"the Phase 3-D protocol is {cfg.PROTOCOL_STATUS}; a draft cannot authorize a "
            f"discovery run ({cfg.PROTOCOL_PATH})")

    if confirm != cfg.DISCOVERY_CONFIRMATION_TOKEN:
        refusals.append("the explicit discovery confirmation token was not supplied")

    unresolved = cfg.unresolved_decisions(approvals)
    if unresolved:
        refusals.append(
            f"{len(unresolved)} approval field(s) remain unresolved: {unresolved}")

    hashes = dict(manifest_hashes or {})
    required = ("world_dynamics", "reset_policy", "layout_split", "f_self_checkpoints",
                "morphology", "perception_pipeline")
    absent = [k for k in required if not hashes.get(k)]
    if absent:
        refusals.append(f"required manifest hash(es) absent: {absent}")

    try:
        CK.assert_provenance_complete(list(checkpoint_entries))
    except CK.CheckpointError as exc:
        refusals.append(f"checkpoint provenance incomplete: {exc}")

    for split in (config.split, *requested_splits):
        if split not in cfg.SPLITS:
            refusals.append(f"ambiguous split {split!r}")
        elif split in cfg.SEALED_SPLITS:
            refusals.append(
                f"a confirmatory resource was requested ({split!r}); the confirmatory set "
                "stays sealed until Phase 3-C")
        elif split not in cfg.OPENABLE_SPLITS:
            refusals.append(f"split {split!r} is not openable in Phase 3-D")

    if out_dir and os.path.isdir(out_dir):
        marker = os.path.join(out_dir, ART.CAMPAIGN_INDEX_NAME)
        if os.path.isfile(marker):
            refusals.append(
                f"the output identity conflicts with an existing valid attempt at "
                f"{os.path.basename(out_dir)!r}; attempts are never overwritten or reused")

    if refusals:
        raise DiscoveryRefused(
            "Phase 3-D discovery refused for "
            + f"{len(refusals)} reason(s):\n  - " + "\n  - ".join(refusals))
    return {"discovery": True, "conditions_checked": len(required) + 4}


# ---------------------------------------------------------------------------
# Durable campaign status: idempotent sessions, append-only attempts.
# ---------------------------------------------------------------------------

def read_campaign_status(root: str) -> Optional[Dict[str, Any]]:
    return ART.read_json(os.path.join(root, ART.CAMPAIGN_STATUS_NAME))


def update_campaign_status(root: str, *, session_id: str, kind: str, split: str,
                           status: str, n_units: int,
                           blocked_by: Sequence[str] = ()) -> Dict[str, Any]:
    """Merge one session into the durable status, preserving every prior attempt.

    Two rules, and they pull in opposite directions on purpose:

    * ``sessions`` is keyed by ``session_id`` and is **idempotent** — re-running the same
      session replaces its entry, so a resumed or repeated run never duplicates the single
      valid result for that session.
    * ``attempts`` is **append-only** — every invocation adds a row, including ones that
      overwrote an earlier session entry, so the attempt history survives even when the
      result does not change.

    The write is atomic (``ART.write_json_atomic``), so an interrupted update cannot leave a
    half-written status behind.
    """
    existing = read_campaign_status(root) or {}
    sessions: List[Dict[str, Any]] = list(existing.get("sessions", []))
    attempts: List[Dict[str, Any]] = list(existing.get("attempts", []))

    entry = {"session_id": session_id, "kind": kind, "split": split, "status": status,
             "n_units": int(n_units)}
    replaced = False
    for i, s in enumerate(sessions):
        if s.get("session_id") == session_id:
            sessions[i] = entry
            replaced = True
            break
    if not replaced:
        sessions.append(entry)
    sessions.sort(key=lambda s: str(s.get("session_id")))

    attempts.append({"attempt": len(attempts) + 1, "session_id": session_id, "kind": kind,
                     "status": status, "replaced_existing_session": replaced})

    payload = {
        "schema": "phase3d_campaign_status",
        "schema_version": cfg.SCHEMA_CAMPAIGN_STATUS,
        "experiment_id": cfg.EXPERIMENT_ID,
        "kind": kind,
        "status": status,
        "sessions": sessions,
        "n_sessions": len(sessions),
        "attempts": attempts,
        "n_attempts": len(attempts),
        "attempt_history_is_append_only": True,
        "sessions_are_idempotent_by_session_id": True,
        "discovery_run": False,
        "discovery_blocked_by": list(blocked_by),
        "confirmatory_split_opened": False,
    }
    ART.write_json_atomic(os.path.join(root, ART.CAMPAIGN_STATUS_NAME), payload)
    return payload


# ---------------------------------------------------------------------------
# Provenance writing.
# ---------------------------------------------------------------------------

def write_provenance(root: str, *, config: RunConfig, encoder,
                     dynamics: DYN.AutonomousDynamics, reset_policy: RS.ResetPolicy,
                     split_manifest: Dict[str, Any],
                     checkpoint_manifest: Dict[str, Any],
                     timestamp: str = "UNRECORDED") -> Dict[str, Any]:
    """Write every provenance artifact and return the map of manifest hashes."""
    tree = ART.create_campaign_tree(root)
    prov = tree["provenance"]

    morphology = build_morphology_manifest(PRIMARY_MORPHOLOGY)
    perception = build_perception_pipeline_manifest()
    dynamics_manifest = dynamics.manifest()
    reset_manifest = reset_policy.manifest()

    write_json(os.path.join(prov, "protocol", "protocol_registry.json"), {
        "schema": "phase3d_protocol_registry", "schema_version": "phase3d-protocol-1.0",
        "experiment_id": cfg.EXPERIMENT_ID, "protocol_version": cfg.PROTOCOL_VERSION,
        "protocol_status": cfg.PROTOCOL_STATUS, "protocol_path": cfg.PROTOCOL_PATH,
        "registered_settings": cfg.registered_settings(),
        "candidate_decisions_pending": cfg.unresolved_decisions(),
        "note": ("the protocol is a DRAFT; this registry records what would be frozen, not "
                 "what is frozen"),
    })
    write_json(os.path.join(prov, "code_identity", "code_identity.json"),
               code_identity_record())
    write_json(os.path.join(prov, "environment", "environment.json"),
               {**environment_record(), "recorded_at": timestamp})
    write_json(os.path.join(prov, "encoder", "encoder.json"),
               fixture_encoder_provenance(encoder))
    write_json(os.path.join(prov, "morphology", "morphology_manifest.json"), morphology)
    write_json(os.path.join(prov, "morphology", "perception_pipeline_manifest.json"),
               perception)
    write_json(os.path.join(prov, "morphology", "policy_manifest.json"),
               {"manifest": POLICY_MANIFEST, "manifest_hash": policy_manifest_hash()})
    write_json(os.path.join(prov, "f_self_checkpoints", "checkpoint_manifest.json"),
               checkpoint_manifest)
    write_json(os.path.join(prov, "f_self_checkpoints", "formal_campaign_identities.json"), {
        "schema": "phase3d_formal_checkpoint_identities",
        "source_campaign": cfg.BRIDGE_EXPERIMENT_ID,
        "campaign_date": cfg.BRIDGE_CAMPAIGN_DATE,
        "right_censoring": cfg.bridge_right_censoring(),
        "expected_entries": [e.as_record() for e in CK.expected_formal_entries()],
        "note": ("the identities of the five formally selected binocular checkpoints are "
                 "preserved here whether or not their artifacts are available, so a smaller "
                 "approved subset could never erase the checkpoints it declined to use"),
    })
    write_json(os.path.join(prov, "world_dynamics", "world_dynamics_manifest.json"),
               dynamics_manifest)
    write_json(os.path.join(prov, "world_dynamics", "reset_policy_manifest.json"),
               reset_manifest)
    write_json(os.path.join(prov, "world_dynamics", "layout_split_manifest.json"),
               split_manifest)
    write_json(os.path.join(prov, "world_dynamics", "seed_derivation.json"),
               S.derivation_rule())

    return {
        "world_dynamics": dynamics_manifest["manifest_sha256"],
        "reset_policy": reset_manifest["manifest_sha256"],
        "layout_split": split_manifest["manifest_sha256"],
        "f_self_checkpoints": checkpoint_manifest["manifest_sha256"],
        "morphology": morphology["manifest_sha256"],
        "perception_pipeline": perception["manifest_sha256"],
    }


# ---------------------------------------------------------------------------
# Summaries.
# ---------------------------------------------------------------------------

def _write_csv(path: str, header: Sequence[str], rows: Sequence[Sequence[Any]]) -> str:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(list(header))
        for row in rows:
            w.writerow(list(row))
    return path


def _ck_cols(identity: Dict[str, Any]) -> List[Any]:
    return [identity.get("block_id"), identity.get("formal_replicate"),
            identity.get("selected_update"),
            (identity.get("checkpoint_sha256") or "")[:16],
            identity.get("right_censored")]


_CK_HEADER = ["block_id", "formal_replicate", "selected_update", "checkpoint_sha256_16",
              "right_censored"]


def write_summaries(root: str, *, cells: Sequence[FA.FactorialCells],
                    metrics: Dict[str, Any], exposure: Dict[str, Any],
                    reset_report: Dict[str, Any], kind: str) -> Dict[str, str]:
    """Write the consolidated CSVs and the integrity report.

    Every CSV carries the checkpoint identity columns, so no derived row can be read without
    knowing which right-censored checkpoint produced it. They are written so a reader can
    inspect the science without opening a checkpoint or a large NPZ.
    """
    summaries = os.path.join(root, ART.SUMMARIES_DIR)
    paths: Dict[str, str] = {}

    paths["factorial_cells"] = _write_csv(
        os.path.join(summaries, ART.FACTORIAL_CELLS_CSV),
        _CK_HEADER + ["split", "layout_id", "n_transitions", *cfg.CELLS,
                      "permutation_sha256_16", "kind"],
        [[*_ck_cols(c.checkpoint_identity), c.split, c.layout_id, c.n_transitions,
          *[c.cell_means[k] for k in cfg.CELLS],
          (c.permutation_record.get("permutation_sha256") or "")[:16], kind]
         for c in cells])

    paths["factorial_comparison"] = _write_csv(
        os.path.join(summaries, ART.FACTORIAL_COMPARISON_CSV),
        _CK_HEADER + ["split", "layout_id", "n_transitions", *cfg.CONTRASTS,
                      "delta_self_formula", "delta_world_formula", "I_formula", "kind"],
        [[*_ck_cols(u["checkpoint_identity"]), u["split"], u["layout_id"], u["n_transitions"],
          *[u["contrasts"][k] for k in cfg.CONTRASTS],
          cfg.CONTRAST_FORMULAS[cfg.CONTRAST_DELTA_SELF],
          cfg.CONTRAST_FORMULAS[cfg.CONTRAST_DELTA_WORLD],
          cfg.CONTRAST_FORMULAS[cfg.CONTRAST_INTERACTION], kind]
         for u in metrics["units"]])

    long_rows: List[List[Any]] = []
    for c in cells:
        for cell in cfg.CELLS:
            branch, action = cfg.CELL_DEFINITION[cell]
            long_rows.append([*_ck_cols(c.checkpoint_identity), c.split, c.layout_id,
                              "cell", cell, branch, action, c.n_transitions,
                              c.cell_means[cell], kind])
        for name, value in FA.contrasts(c.cell_means).items():
            long_rows.append([*_ck_cols(c.checkpoint_identity), c.split, c.layout_id,
                              "contrast", name, "", "", c.n_transitions, value, kind])
    paths["metrics_long"] = _write_csv(
        os.path.join(summaries, ART.METRICS_LONG_CSV),
        _CK_HEADER + ["split", "layout_id", "quantity_kind", "quantity", "branch",
                      "action_condition", "n_transitions", "value", "kind"],
        long_rows)

    paths["checkpoint_by_condition"] = _write_csv(
        os.path.join(summaries, ART.CHECKPOINT_BY_CONDITION_CSV),
        _CK_HEADER + ["n_units", *cfg.CELLS, *cfg.CONTRASTS, "kind"],
        [[*_ck_cols(v["checkpoint_identity"]), v["n_units"],
          *[v["cells"][k] for k in cfg.CELLS], *[v["contrasts"][k] for k in cfg.CONTRASTS],
          kind]
         for _, v in sorted(metrics["checkpoint_by_condition"].items())])

    paths["exposure_and_coverage"] = _write_csv(
        os.path.join(summaries, ART.EXPOSURE_AND_COVERAGE_CSV),
        ["metric", "value", "unit", "kind"],
        [["n_streams", exposure["n_streams"], "streams", kind],
         ["n_matched_pairs", exposure["n_matched_pairs"], "pairs", kind],
         ["n_evaluated_transitions_per_cell", exposure["n_evaluated_transitions_per_cell"],
          "transitions", kind],
         ["n_evaluated_transitions_all_cells",
          exposure["n_evaluated_transitions_all_cells"], "transitions", kind],
         ["optimizer_updates", "", "not applicable — Phase 3-D trains nothing", kind],
         ["attempted_distance_total", exposure["attempted_distance_total"], "world units",
          kind],
         ["realized_distance_total", exposure["realized_distance_total"], "world units", kind],
         ["realized_over_attempted", exposure["realized_over_attempted"], "ratio", kind],
         ["contact_fraction", exposure["contact_fraction"], "fraction", kind],
         ["sliding_fraction", exposure["sliding_fraction"], "fraction", kind]])

    paths["resets"] = _write_csv(
        os.path.join(summaries, ART.RESETS_CSV),
        ["layout_id", "split", "stream_id", "timestep", "episode_index", "x_before",
         "y_before", "heading_before", "x_after", "y_after", "heading_after", "n_proposals",
         "kind"],
        [[e["layout_id"], e["split"], e["stream_id"], e["timestep"], e["episode_index"],
          *e["pose_before"], *e["pose_after"], e["n_proposals"], kind]
         for e in reset_report["events"]])

    integrity = {
        "schema": "phase3d_integrity_report",
        "schema_version": cfg.SCHEMA_INTEGRITY_REPORT,
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "protocol_status": cfg.PROTOCOL_STATUS,
        "kind": kind,
        "n_units": len(cells),
        "all_units_matched": FA.assert_all_units_matched(cells),
        "all_cells_finite": all(c.all_finite for c in cells),
        "raw_cells_persisted_before_contrasts": True,
        "contrast_formulas": dict(cfg.CONTRAST_FORMULAS),
        "metric": FA.METRIC_DEFINITION,
        "exposure": exposure,
        "resets": {k: v for k, v in reset_report.items() if k != "events"},
        "right_censoring": cfg.bridge_right_censoring(),
        "unresolved_decisions": cfg.unresolved_decisions(),
        "confirmatory_split_opened": False,
        "f_dynamic_trained": False,
    }
    if kind == cfg.SMOKE_RECORD_KIND:
        integrity["marker"] = cfg.SMOKE_MARKER
        integrity["warning"] = ("engineering validation only; these values have no scientific "
                                "meaning and must never be aggregated or interpreted")
    paths["integrity_report"] = write_json(
        os.path.join(summaries, ART.INTEGRITY_REPORT_NAME), integrity)
    return paths


# ---------------------------------------------------------------------------
# The engineering smoke.
# ---------------------------------------------------------------------------

def run_smoke(root: str, config: RunConfig, encoder, *,
              session_id: Optional[str] = None,
              checkpoint_root: Optional[str] = None,
              timestamp: Optional[str] = None) -> Dict[str, Any]:
    """The NON-SCIENTIFIC, calibration-only engineering smoke.

    It exercises the exact production path with signed fixture checkpoints and whatever
    encoder it is handed, on calibration layouts only. Every artifact it writes is marked, and
    the discovery tree is created but left empty — a smoke has no discovery data to put in it.
    """
    if config.mode != cfg.MODE_SMOKE:
        raise SmokeError(f"run_smoke requires mode {cfg.MODE_SMOKE!r}, got {config.mode!r}")
    PL.assert_split_requested_is_openable(config.split, cfg.SMOKE_ALLOWED_SPLITS)

    timestamp = timestamp or utc_now()
    arm = V02BinocularArm()
    reset_policy = config.reset_policy()
    bank = PL.build_bank()
    split_manifest = PL.build_split_manifest(bank, source_commit=git_commit(),
                                             creation_timestamp=timestamp)
    layout_ids = PL.split_layout_ids(bank, config.split)[:config.n_layouts]
    if len(layout_ids) < config.n_layouts:
        raise SmokeError(f"only {len(layout_ids)} {config.split} layouts available")

    session = session_id or (SMOKE_SESSION_PREFIX
                             + sha256_of({"config": config.record(),
                                          "timestamp": timestamp})[:12])
    smoke_dir = os.path.join(root, ART.ENGINEERING_DIR, ART.SMOKE_SUBDIR, session)

    # -- signed fixture checkpoints (never the formal artifacts, never unverified weights) --
    ck_root = checkpoint_root or os.path.join(smoke_dir, "fixture_checkpoints")
    entries: List[CK.CheckpointEntry] = []
    formal_updates = cfg.BRIDGE_SELECTED_UPDATES[cfg.ARM]
    for i in range(config.n_checkpoint_blocks):
        rel = f"fixture_block{i:02d}.pt"
        signed = CK.write_fixture_checkpoint(os.path.join(ck_root, rel), seed=1000 + i)
        entries.append(CK.CheckpointEntry(
            block_index=i, formal_replicate=int(cfg.BRIDGE_REPLICATES[i]),
            selected_update=int(formal_updates[i]), relative_path=rel,
            checkpoint_sha256=signed["checkpoint_sha256"],
            state_dict_sha256=signed["state_dict_sha256"],
            availability=CK.AVAILABILITY_FIXTURE,
            encoder_param_sha256=COMMITTED_ENCODER_PARAM_SHA256,
            morphology_manifest_sha256=build_morphology_manifest(
                PRIMARY_MORPHOLOGY)["manifest_sha256"],
            perception_pipeline_manifest_sha256=build_perception_pipeline_manifest()[
                "manifest_sha256"],
            training_manifest_sha256="FIXTURE-NOT-A-FORMAL-TRAINING-MANIFEST",
            selection_record_sha256="FIXTURE-NOT-A-FORMAL-SELECTION-RECORD"))
    checkpoint_manifest = CK.build_checkpoint_manifest(
        entries, unused_entries=CK.expected_formal_entries(),
        source_commit=git_commit(), creation_timestamp=timestamp)

    manifest_hashes = write_provenance(
        root, config=config, encoder=encoder,
        dynamics=DYN.build_dynamics(), reset_policy=reset_policy,
        split_manifest=split_manifest, checkpoint_manifest=checkpoint_manifest,
        timestamp=timestamp)

    predictors = CK.load_manifest_ordered(checkpoint_manifest, ck_root, allow_fixtures=True)
    fingerprints = [p.fingerprint_at_load for p in predictors]

    # -- paired rollouts on calibration layouts only --------------------------------
    streams: List[RO.PairedStream] = []
    batches: List[Tuple[str, List[str], RO.ModelBatch, RO.ModelBatch]] = []
    for lid in layout_ids:
        layout = PL.open_layout(bank, lid, allowed_splits=cfg.SMOKE_ALLOWED_SPLITS)
        for k in range(config.streams_per_layout):
            ps = RO.pair_stream(layout=layout, split=config.split, stream_id=k,
                                n_transitions=config.transitions_per_stream,
                                reset_policy=reset_policy,
                                dynamics_factory=lambda: DYN.build_dynamics(), arm=arm)
            streams.append(ps)
            batches.append((
                lid, ps.pair_ids,
                RO.encode_rollout(ps.static, encoder, arm=arm,
                                  allow_batch=config.allow_batch_encoding,
                                  encode_chunk=config.encode_chunk),
                RO.encode_rollout(ps.moving, encoder, arm=arm,
                                  allow_batch=config.allow_batch_encoding,
                                  encode_chunk=config.encode_chunk)))
    RO.assert_unique_transition_ids(streams)

    # -- the four raw cells, per checkpoint block x layout unit ---------------------
    cells: List[FA.FactorialCells] = []
    for predictor in predictors:
        for lid in layout_ids:
            pids = [p for l, ids, _, _ in batches if l == lid for p in ids]
            sb = _concat_batches([b for l, _, b, _ in batches if l == lid])
            mb = _concat_batches([b for l, _, _, b in batches if l == lid])
            cells.append(FA.evaluate_cells(
                predictor, static=sb, moving=mb, pair_ids=pids, split=config.split,
                layout_id=lid, construction=config.shuffle_construction,
                allow_identity=config.allow_identity_permutation))
    state_check = CK.assert_no_state_change(predictors, fingerprints)

    metrics = FA.build_metrics_record(cells)
    exposure = RO.exposure_report(streams, reset_policy=reset_policy)
    accountant = RS.ResetAccountant(policy=reset_policy)
    for ps in streams:
        for event in ps.static.resets:
            accountant.record(event)
    accountant.assert_accounting(n_streams=len(streams),
                                 n_transitions=config.transitions_per_stream)
    reset_report = accountant.report(n_streams=len(streams),
                                     n_transitions=config.transitions_per_stream)

    # -- smoke artifacts, under their own session identity ---------------------------
    write_json(os.path.join(smoke_dir, "factorial_cells.json"), {
        "kind": cfg.SMOKE_RECORD_KIND, "marker": cfg.SMOKE_MARKER, "session_id": session,
        "split": config.split, "calibration_layouts_only": True,
        "units": [c.as_record() for c in cells]})
    write_json(os.path.join(smoke_dir, "factorial_metrics.json"),
               {"kind": cfg.SMOKE_RECORD_KIND, "marker": cfg.SMOKE_MARKER,
                "session_id": session, **metrics})
    write_json(os.path.join(smoke_dir, "branch_parity.json"), {
        "kind": cfg.SMOKE_RECORD_KIND, "session_id": session,
        "streams": [{"layout_id": s.static.layout_id, "stream_id": s.static.stream_id,
                     **s.parity} for s in streams]})
    write_json(os.path.join(smoke_dir, "frozen_predictor_check.json"),
               {"kind": cfg.SMOKE_RECORD_KIND, "session_id": session, **state_check})
    write_json(os.path.join(smoke_dir, "world_setup.json"),
               {"kind": cfg.SMOKE_RECORD_KIND, "session_id": session,
                **PW.summarize_branch_worlds([s.static.worlds for s in streams])})
    write_json(os.path.join(smoke_dir, "sidecar_rows.json"), {
        "kind": cfg.SMOKE_RECORD_KIND, "session_id": session,
        "note": ("god's-eye only; none of these fields is a predictor input, a normalization "
                 "input, or a checkpoint-selection input"),
        "rows": [r for s in streams for r in s.sidecar_rows()]})

    write_json(os.path.join(root, ART.CAMPAIGN_MANIFEST_NAME), {
        "schema": "phase3d_campaign_manifest",
        "schema_version": cfg.SCHEMA_CAMPAIGN_MANIFEST,
        "experiment_id": cfg.EXPERIMENT_ID, "kind": cfg.SMOKE_RECORD_KIND,
        "marker": cfg.SMOKE_MARKER, "session_id": session,
        "run_config": config.record(), "manifest_hashes": manifest_hashes,
        "registered_settings": cfg.registered_settings(),
        "encoder": fixture_encoder_provenance(encoder),
        "code_identity": code_identity_record(), "created_at": timestamp})
    status = update_campaign_status(
        root, session_id=session, kind=cfg.SMOKE_RECORD_KIND, split=config.split,
        status=cfg.RUN_STATUS_COMPLETE, n_units=len(cells),
        blocked_by=cfg.unresolved_decisions() + [
            f"protocol status {cfg.PROTOCOL_STATUS}",
            "formal f_self checkpoint artifacts unavailable in this repository"])

    summary_paths = write_summaries(root, cells=cells, metrics=metrics, exposure=exposure,
                                    reset_report=reset_report, kind=cfg.SMOKE_RECORD_KIND)

    index = ART.build_campaign_index(root, session_id=session)
    ART.write_campaign_index(root, index)
    ART.write_sha256sums(root, index)
    ART.assert_no_secrets(root, index)

    return {
        "session_id": session, "root": root, "config": config.record(),
        "manifest_hashes": manifest_hashes, "n_units": len(cells),
        "n_streams": len(streams), "cells": cells, "metrics": metrics,
        "exposure": exposure, "reset_report": reset_report,
        "frozen_predictor_check": state_check, "summaries": summary_paths,
        "index": index, "status": status, "marker": cfg.SMOKE_MARKER,
        "kind": cfg.SMOKE_RECORD_KIND,
    }


def _concat_batches(batches: Sequence[RO.ModelBatch]) -> RO.ModelBatch:
    """Concatenate model batches along the transition axis, payload fields only."""
    if not batches:
        raise SmokeError("no batches to concatenate")
    out = RO.ModelBatch(
        z_left_t=np.concatenate([b.z_left_t for b in batches]),
        z_right_t=np.concatenate([b.z_right_t for b in batches]),
        action_t=np.concatenate([b.action_t for b in batches]),
        z_left_t1=np.concatenate([b.z_left_t1 for b in batches]),
        z_right_t1=np.concatenate([b.z_right_t1 for b in batches]))
    RO.assert_payload_clean(out)
    return out


__all__ = [
    "DEFAULT_CAMPAIGN_DIR", "SMOKE_SESSION_PREFIX", "DiscoveryRefused", "SmokeError",
    "RunConfig", "smoke_config", "utc_now", "git_commit", "environment_record",
    "code_identity_record", "fixture_encoder_provenance", "guard_discovery",
    "read_campaign_status", "update_campaign_status",
    "write_provenance", "write_summaries", "run_smoke",
]
