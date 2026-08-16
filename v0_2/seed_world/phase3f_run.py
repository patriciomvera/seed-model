"""Phase 3-F orchestration: Step Zero, the guard, one job, and the campaign.

``smoke`` and ``formal-job`` run **the same code with the same configuration** and differ only
in shape — how many layouts, seeds and episodes, and how long an episode may be. Nothing
scientific is a mode flag, and nothing scientific is a CLI flag: the horizon and the food
radius come from the exposure guard, which derives them from the body's own walk and freezes
them before a weight exists; everything else comes from ``phase3f_config``.

The order of the gates is not negotiable:

    step-zero  ->  exposure-guard  ->  (smoke)  ->  formal-job  ->  campaign

A formal job additionally requires the confirmation token, a matching protocol hash, a passing
Step Zero record and a passing guard. A completed job is revalidated by re-reading its record
and re-checking its hash, then skipped; a failed or partial job is never resumed in place — a
retry claims a **new attempt directory** and reruns from the same registered seed.
"""

from __future__ import annotations

import os
import platform
import sys
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

from seed_world import phase3f_agent as AG
from seed_world import phase3f_artifacts as ART
from seed_world import phase3f_config as cfg
from seed_world import phase3f_consolidation as CS
from seed_world import phase3f_episodes as EP
from seed_world import phase3f_guard as GD
from seed_world import phase3f_integrator as IN
from seed_world import phase3f_ledger as LG
from seed_world import phase3f_perception as PX
from seed_world import phase3f_predictor as PR
from seed_world import phase3f_roles as RL
from seed_world import phase3f_seeds as S
from seed_world import phase3f_value as VL
from seed_world import phase3f_workload as WL
from seed_world.pipeline import renderer_for_world
from seed_world.provenance import round_field, sha256_of

Say = Optional[Callable[[str], None]]


class RunError(RuntimeError):
    """A run precondition failed."""


class AuthorizationError(PermissionError):
    """A formal run was attempted without the required authorization."""


# ---------------------------------------------------------------------------
# Run shape.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class RunShape:
    """How much of the registered design one execution covers. Never what it computes."""

    mode: str
    n_layouts: Optional[int]
    seeds: Tuple[int, ...]
    train_episodes_per_cell: int
    consolidation_episodes_per_cell: int
    evaluation_episodes_per_cell: int
    bootstrap_episodes_per_cell: int
    horizon_override: Optional[int]

    def record(self) -> Dict[str, Any]:
        return {"mode": self.mode, "n_layouts": self.n_layouts, "seeds": list(self.seeds),
                "train_episodes_per_cell": self.train_episodes_per_cell,
                "consolidation_episodes_per_cell": self.consolidation_episodes_per_cell,
                "evaluation_episodes_per_cell": self.evaluation_episodes_per_cell,
                "bootstrap_episodes_per_cell": self.bootstrap_episodes_per_cell,
                "horizon_override": self.horizon_override}


def shape_for(mode: str) -> RunShape:
    """The registered shape of one execution mode."""
    if mode == cfg.MODE_SMOKE:
        return RunShape(mode=mode, n_layouts=cfg.SMOKE_N_LAYOUTS, seeds=cfg.SMOKE_SEEDS,
                        train_episodes_per_cell=cfg.SMOKE_TRAIN_EPISODES_PER_CELL,
                        consolidation_episodes_per_cell=
                        cfg.SMOKE_CONSOLIDATION_EPISODES_PER_CELL,
                        evaluation_episodes_per_cell=cfg.SMOKE_EVALUATION_EPISODES_PER_CELL,
                        bootstrap_episodes_per_cell=cfg.SMOKE_BOOTSTRAP_EPISODES_PER_CELL,
                        horizon_override=cfg.SMOKE_HORIZON)
    return RunShape(mode=cfg.MODE_FORMAL_JOB, n_layouts=None, seeds=tuple(cfg.SEEDS),
                    train_episodes_per_cell=cfg.TRAIN_EPISODES_PER_CELL,
                    consolidation_episodes_per_cell=cfg.CONSOLIDATION_EPISODES_PER_CELL,
                    evaluation_episodes_per_cell=cfg.EVALUATION_EPISODES_PER_CELL,
                    bootstrap_episodes_per_cell=cfg.BOOTSTRAP_EPISODES_PER_CELL,
                    horizon_override=None)


# ---------------------------------------------------------------------------
# Step Zero and the guard.
# ---------------------------------------------------------------------------

def run_step_zero(encoder, *, out_path: Optional[str] = None, encoder_kind: str = "real",
                  progress: Say = None) -> Dict[str, Any]:
    """The bounded pipeline-transition audit. Writes a small hashed record."""
    if progress:
        progress("[3f] step-zero: auditing legacy centre crop vs the full-strip candidate")
    record = PX.step_zero_audit(encoder, encoder_kind=encoder_kind)
    path = out_path or os.path.join(ART.DEFAULT_OUT_DIR, ART.STEP_ZERO_FILE)
    ART.write(path, record)
    if progress:
        c = record["content"]
        progress(f"[3f] step-zero: {c['verdict']['status']} -> {c['selected_pipeline']}")
    return record


def run_exposure_guard(*, out_path: Optional[str] = None,
                       episodes_per_cell: int = cfg.GUARD_EPISODES_PER_CELL,
                       max_rungs: int = cfg.LADDER_MAX_RUNGS,
                       progress: Say = None) -> Dict[str, Any]:
    """The predictor-free exposure-sufficiency guard. Writes a small hashed record."""
    record = GD.run_guard(episodes_per_cell=episodes_per_cell, max_rungs=max_rungs,
                          progress=progress)
    path = out_path or os.path.join(ART.DEFAULT_OUT_DIR, ART.GUARD_FILE)
    ART.write(path, record)
    return record


def load_gate_records(*, step_zero_path: Optional[str] = None,
                      guard_path: Optional[str] = None) -> Tuple[Dict, Dict]:
    """Read and revalidate both gate records. Raises if either is missing or failed."""
    sz_path = step_zero_path or os.path.join(ART.DEFAULT_OUT_DIR, ART.STEP_ZERO_FILE)
    g_path = guard_path or os.path.join(ART.DEFAULT_OUT_DIR, ART.GUARD_FILE)
    step_zero = ART.read(sz_path)
    guard = ART.read(g_path)
    if step_zero["content"]["verdict"]["status"] != "PASS":
        raise RunError("Step Zero did not pass; no Phase 3-F agent may be built on a "
                       "perception pipeline that failed its integrity checks")
    if not GD.guard_passed(guard):
        raise RunError("the exposure guard did not pass; a learned agent may not be trained "
                       "against an exposure never shown to contain resolutions")
    return step_zero, guard


def gate_carry_forward(step_zero: Optional[Dict[str, Any]],
                       guard: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Verify the committed gate artifacts still describe the current world and pixels.

    Both gates were produced under protocol ``swm-p3f-0.1-exploratory``. The 2026-08-17
    capacity amendment changed a *condition*, not the world the agent faces or the pixels it
    sees — so those records are carried forward **unchanged**, with their recorded hashes
    intact, rather than regenerated.

    That carry-forward is checked rather than asserted. The comparison is against the
    content-bearing inputs a gate actually depends on: the selected pipeline, its perception
    manifest, the encoder checksum, the RNG namespace that places every food source, the
    ladder, and the thresholds. If any of those had moved, the gate would genuinely be stale
    and would have to be re-run.
    """
    out: Dict[str, Any] = {
        "gates_regenerated": False,
        "produced_under": None,
        "current_protocol_version": cfg.PROTOCOL_VERSION,
        "data_namespace": cfg.DATA_NAMESPACE,
        "rationale": ("the capacity amendment changed a condition definition; it did not "
                      "touch the layouts, the food placements, the start poses, the command "
                      "stream or the perception pipeline"),
    }
    checks: Dict[str, bool] = {}

    if step_zero is not None:
        c = step_zero["content"]
        out["produced_under"] = c.get("protocol_version")
        checks["step_zero_selected_pipeline_unchanged"] = (
            c["selected_pipeline"] == PX.SELECTED_PIPELINE)
        checks["step_zero_perception_manifest_unchanged"] = (
            c["arms"][PX.SELECTED_PIPELINE]["perception_pipeline_sha256"]
            == PX.build_pipeline_manifest()["manifest_sha256"])
        checks["step_zero_lineage_unchanged"] = (
            c["arms"][PX.SELECTED_PIPELINE]["lineage_id"] == PX.lineage_id())
        checks["step_zero_encoder_checksum_unchanged"] = (
            c["encoder"]["committed_param_sha256"]
            == PX.COMMITTED_ENCODER_PARAM_SHA256)

    if guard is not None:
        c = guard["content"]
        checks["guard_rng_namespace_unchanged"] = (
            c["seed_rule"].get("data_namespace", c["seed_rule"].get("protocol_version"))
            == cfg.DATA_NAMESPACE)
        checks["guard_ladder_unchanged"] = (
            c["ladder"]["table"] == [dict(r) for r in cfg.ladder_table()])
        crit = c["rungs"][0]["verdict"]["thresholds"] if c.get("rungs") else {}
        checks["guard_thresholds_unchanged"] = (
            crit.get("wilson_lower_min") == cfg.MIN_CONTACT_RATE_LOWER
            and crit.get("wilson_upper_max") == cfg.MAX_CONTACT_RATE_UPPER
            and crit.get("median_steps_min") == cfg.MIN_MEDIAN_STEPS_TO_CONTACT
            and crit.get("expected_resolutions_floor") == cfg.MIN_EXPECTED_RESOLUTIONS)
        checks["guard_training_exposure_unchanged"] = (
            c["rungs"][0]["verdict"]["train_episodes"] == cfg.TRAIN_EPISODES
            if c.get("rungs") else False)

    out["checks"] = checks
    out["valid"] = all(checks.values()) if checks else False
    out["failed_checks"] = sorted(k for k, v in checks.items() if not v)
    return out


# ---------------------------------------------------------------------------
# The campaign matrix.
# ---------------------------------------------------------------------------

def job_id(condition: str, seed: int) -> str:
    return f"{condition}__seed{int(seed):02d}"


def job_matrix(shape: Optional[RunShape] = None) -> List[Dict[str, Any]]:
    """The whole matrix, derived from frozen configuration. Deterministic and total.

    One job is one ``(condition, seed)``. The random-walk baseline is a job too — it learns
    nothing, but it must walk the same layouts, the same seeds and the same episode shape, or
    it is not a control.
    """
    shape = shape or shape_for(cfg.MODE_FORMAL_JOB)
    jobs: List[Dict[str, Any]] = []
    for condition in cfg.CONDITIONS:
        for seed in shape.seeds:
            jobs.append({"job_id": job_id(condition, seed), "condition": condition,
                         "seed": int(seed),
                         "learned": condition in cfg.LEARNED_CONDITIONS})
    return jobs


def campaign_record(shape: Optional[RunShape] = None) -> Dict[str, Any]:
    """The hashed campaign contract: every job, in order, with its shape."""
    shape = shape or shape_for(cfg.MODE_FORMAL_JOB)
    jobs = job_matrix(shape)
    content = {
        "schema": "phase3f_campaign",
        "schema_version": cfg.SCHEMA_CAMPAIGN,
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "configuration_status": cfg.CONFIGURATION_STATUS,
        "shape": shape.record(),
        "conditions": list(cfg.CONDITIONS),
        "n_jobs": len(jobs),
        "jobs": jobs,
        "derived_from_frozen_configuration": True,
        "arm_seed_layout_selectable_by_cli": False,
        "stop_at_first_failure": True,
        "retry_semantics": ("a failed or partial job is never resumed in place; a retry "
                            "creates a new attempt directory and reruns from the same "
                            "registered seed"),
        "confirmatory_payloads": "sealed; never enumerated, opened or seeded",
    }
    return {"content": content, "manifest_sha256": sha256_of(content)}


# ---------------------------------------------------------------------------
# One job.
# ---------------------------------------------------------------------------

def _environments(bank, role: str, food_radius: float, limit: Optional[int]
                  ) -> List[Tuple[EP.EpisodeEnvironment, str]]:
    entries = RL.layouts_in_role(bank, role)
    if limit is not None:
        entries = entries[:int(limit)]
    return [(EP.build_environment(e.world, e.layout_id, food_radius), e.layout_id)
            for e in entries]


def run_job(*, condition: str, seed: int, encoder, shape: RunShape, horizon: int,
            food_radius: float, bank=None, record_kind: str = cfg.SMOKE_RECORD_KIND,
            forced_resolution_step: Optional[int] = None,
            progress: Say = None) -> Dict[str, Any]:
    """One matrix job: train, consolidate, evaluate, and record everything.

    The three phases read three disjoint roles and no others (contract §7.0):
    ``discovery-training`` moves weights, ``discovery-consolidation`` decides whether a
    candidate is retained, ``validation-evaluation`` is measured once at the end and changes
    nothing.
    """
    if record_kind == cfg.FORMAL_RECORD_KIND and forced_resolution_step is not None:
        raise RunError("the forced-resolution fixture is a smoke-only engineering device and "
                       "may never enter formal training, evaluation or indices")
    bank = list(bank if bank is not None else RL.build_bank())
    started = time.time()
    limit = shape.n_layouts

    train_envs = _environments(bank, cfg.ROLE_TRAINING, food_radius, limit)
    cons_envs = _environments(bank, cfg.ROLE_CONSOLIDATION, food_radius, limit)
    eval_envs = _environments(bank, cfg.ROLE_EVALUATION, food_radius, limit)
    renderer = renderer_for_world(train_envs[0][0].base_world)

    learned = condition in cfg.LEARNED_CONDITIONS
    agent = AG.build_agent(condition, seed) if learned else None
    consolidator = CS.Consolidator(agent) if learned else None
    hashes_start = agent.state_hashes() if learned else None

    train_traces: List[Any] = []
    belief_samples: List[np.ndarray] = []
    left_samples: List[np.ndarray] = []
    right_samples: List[np.ndarray] = []
    episodes_done = 0

    # --- training: discovery-training only ---------------------------------
    RL.assert_role_permits(cfg.ROLE_TRAINING, "plastic_update")
    for env, layout_id in train_envs:
        for e in range(shape.train_episodes_per_cell):
            exploring = e < shape.bootstrap_episodes_per_cell
            if learned:
                trace = AG.run_learned_episode(
                    agent, env, encoder=encoder, renderer=renderer,
                    role=cfg.ROLE_TRAINING, layout_id=layout_id, seed_index=seed,
                    episode=e, horizon=horizon, learning=True, exploring=exploring,
                    keep_belief_samples=(len(belief_samples) < 64),
                    forced_resolution_step=forced_resolution_step)
                belief_samples.extend(trace.beliefs)
                left_samples.extend(trace.z_left)
                right_samples.extend(trace.z_right)
                train_traces.append(trace)
            else:
                train_traces.append(EP.run_random_walk_episode(
                    env, role=cfg.ROLE_TRAINING, layout_id=layout_id, seed_index=seed,
                    episode=e, horizon=horizon,
                    forced_resolution_step=forced_resolution_step))
            episodes_done += 1
            if learned and consolidator is not None and \
                    episodes_done % max(1, min(cfg.CONSOLIDATION_INTERVAL_EPISODES,
                                               shape.train_episodes_per_cell)) == 0:
                consolidator.propose(
                    agent, envs=cons_envs, encoder=encoder, renderer=renderer,
                    role=cfg.ROLE_CONSOLIDATION, seed_index=seed,
                    episodes=shape.consolidation_episodes_per_cell, horizon=horizon)
        if progress:
            progress(f"[3f] {condition} seed{seed}: trained on {layout_id}")

    # --- evaluation: validation, read-only, once, after everything is fixed --
    RL.assert_role_permits(cfg.ROLE_EVALUATION, "measure")
    final = consolidator.stable if learned else None
    eval_outcomes: List[EP.EpisodeOutcome] = []
    eval_residuals: List[float] = []
    for env, layout_id in eval_envs:
        for e in range(shape.evaluation_episodes_per_cell):
            if learned:
                trace = AG.run_learned_episode(
                    final, env, encoder=encoder, renderer=renderer,
                    role=cfg.ROLE_EVALUATION, layout_id=layout_id, seed_index=seed,
                    episode=e, horizon=horizon, learning=False, exploring=False,
                    epsilon=0.0)
                eval_outcomes.append(trace.outcome)
                eval_residuals.extend(trace.residuals)
            else:
                eval_outcomes.append(EP.run_random_walk_episode(
                    env, role=cfg.ROLE_EVALUATION, layout_id=layout_id, seed_index=seed,
                    episode=e, horizon=horizon))

    # --- probes ------------------------------------------------------------
    sensitivity = None
    recovery = None
    if learned:
        sensitivity = AG.action_sensitivity(
            final, [], encoder=encoder, renderer=renderer, env=train_envs[0][0],
            role=cfg.ROLE_TRAINING, layout_id=train_envs[0][1], seed_index=seed,
            episodes=range(min(2, shape.train_episodes_per_cell)), horizon=horizon)
        if belief_samples:
            recovery = IN.eye_recovery_probe(
                np.stack(belief_samples), np.stack(left_samples), np.stack(right_samples))

    # A learned episode yields an EpisodeTrace wrapping its outcome; the random-walk
    # baseline yields the outcome directly. ``EpisodeOutcome`` also carries a field named
    # ``outcome`` (the string), so this dispatches on type, never on attribute presence.
    train_summary = EP.summarize([t if isinstance(t, EP.EpisodeOutcome) else t.outcome
                                  for t in train_traces])
    eval_summary = EP.summarize(eval_outcomes)

    content = {
        "schema": "phase3f_job_result",
        "schema_version": cfg.SCHEMA_JOB_RESULT,
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "configuration_status": cfg.CONFIGURATION_STATUS,
        "record_kind": record_kind,
        "marker": cfg.SMOKE_MARKER if record_kind == cfg.SMOKE_RECORD_KIND else None,
        "run_status": cfg.RUN_STATUS_COMPLETE,
        "job_id": job_id(condition, seed),
        "condition": condition,
        "seed": int(seed),
        "learned": learned,
        "shape": shape.record(),
        "horizon": int(horizon),
        "food_radius": round_field(float(food_radius)),
        "roles": {"training": [lid for _, lid in train_envs],
                  "consolidation": [lid for _, lid in cons_envs],
                  "evaluation": [lid for _, lid in eval_envs],
                  "validation_used_for_training": False,
                  "validation_used_for_consolidation": False,
                  "confirmatory_opened": False},
        "training": train_summary,
        "evaluation": eval_summary,
        "evaluation_mean_residual": (round_field(float(np.mean(eval_residuals)))
                                     if eval_residuals else None),
        "action_sensitivity": sensitivity,
        "per_eye_recoverability": recovery,
        "consolidation": consolidator.record() if learned else None,
        "capacity": IN.capacity_report() if learned else None,
        "parameter_counts": agent.parameter_counts() if learned else None,
        "state_hashes": {"start": hashes_start,
                         "final_stable": final.state_hashes() if learned else None},
        "checkpoint_identity": (PR.make_identity(
            final.forward_model, condition=condition, seed=seed,
            training_role=cfg.ROLE_TRAINING, integrator=final.integrator,
            protocol_sha256=protocol_hash(),
            campaign_sha256=campaign_record().get("manifest_sha256"),
            n_updates=sum(len(t.residuals) for t in train_traces
                          if hasattr(t, "residuals"))).as_record() if learned else None),
        "statelessness": (IN.assert_stateless(final.integrator) if learned else None),
        "ordering_proofs": [t.ordering for t in train_traces if hasattr(t, "ordering")][:5],
        "value_summary": (agent.value_learner.summary() if learned else None),
        "forced_resolution_fixture": (None if forced_resolution_step is None else
                                      {"step": int(forced_resolution_step),
                                       "non_scientific": True,
                                       "smoke_only": True}),
        "lineage": {"pipeline": PX.SELECTED_PIPELINE, "lineage_id": PX.lineage_id(),
                    "perception_pipeline_sha256":
                        PX.build_pipeline_manifest()["manifest_sha256"],
                    "legacy_weights_reused": False},
        "emergence_ledger": LG.build_ledger(record_kind=record_kind)["content"],
        "wall_seconds": round_field(time.time() - started),
        "environment": {"python": sys.version.split()[0], "platform": platform.platform()},
    }
    return {"content": content, "manifest_sha256": sha256_of(content)}


# ---------------------------------------------------------------------------
# Authorization.
# ---------------------------------------------------------------------------

def protocol_hash(protocol_path: Optional[str] = None) -> Optional[str]:
    """SHA-256 of the registered protocol document, if it is present."""
    path = protocol_path or os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
        cfg.PROTOCOL_PATH)
    if not os.path.isfile(path):
        return None
    import hashlib
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def authorize_formal(*, token: Optional[str], expected_protocol_sha256: Optional[str],
                     step_zero_path: Optional[str] = None,
                     guard_path: Optional[str] = None) -> Dict[str, Any]:
    """Every condition a formal job must satisfy before it may start."""
    if token != cfg.FORMAL_CONFIRMATION_TOKEN:
        raise AuthorizationError(
            "a formal Phase 3-F job requires the explicit confirmation token; no default, "
            "test or ordinary tool path supplies it")
    live = protocol_hash()
    if live is None:
        raise AuthorizationError(
            f"the registered protocol {cfg.PROTOCOL_PATH} is not present; a formal run "
            "cannot be authorized against a protocol that does not exist")
    if expected_protocol_sha256 and expected_protocol_sha256 != live:
        raise AuthorizationError(
            f"protocol hash mismatch: {expected_protocol_sha256} != {live}")
    step_zero, guard = load_gate_records(step_zero_path=step_zero_path,
                                         guard_path=guard_path)
    return {"token_accepted": True, "protocol_sha256": live,
            "step_zero_sha256": step_zero["manifest_sha256"],
            "guard_sha256": guard["manifest_sha256"],
            "resolved_shape": GD.resolved_shape(guard)}


def verify(*, step_zero_path: Optional[str] = None, guard_path: Optional[str] = None
           ) -> Dict[str, Any]:
    """Everything a reader needs to know whether a Phase 3-F run may proceed."""
    bank = RL.build_bank()
    blockers: List[str] = []
    step_zero = guard = None
    sz_path = step_zero_path or os.path.join(ART.DEFAULT_OUT_DIR, ART.STEP_ZERO_FILE)
    g_path = guard_path or os.path.join(ART.DEFAULT_OUT_DIR, ART.GUARD_FILE)
    try:
        step_zero = ART.read(sz_path)
        if step_zero["content"]["verdict"]["status"] != "PASS":
            blockers.append("Step Zero did not pass")
    except ART.ArtifactError as exc:
        blockers.append(f"no Step Zero record: {exc}")
    try:
        guard = ART.read(g_path)
        if not GD.guard_passed(guard):
            blockers.append("the exposure guard did not pass")
    except ART.ArtifactError as exc:
        blockers.append(f"no exposure-guard record: {exc}")
    if protocol_hash() is None:
        blockers.append(f"the registered protocol {cfg.PROTOCOL_PATH} is not present")

    return {
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "protocol_sha256": protocol_hash(),
        "configuration_status": cfg.CONFIGURATION_STATUS,
        "roles": RL.build_role_manifest(bank)["content"]["roles"],
        "role_manifest_sha256": RL.build_role_manifest(bank)["manifest_sha256"],
        "role_firewall": {"plastic": list(cfg.PLASTIC_ROLES),
                          "consolidation": list(cfg.CONSOLIDATION_ROLES),
                          "read_only": list(cfg.READ_ONLY_ROLES)},
        "roles_disjoint": RL.assert_disjoint(bank),
        "selected_pipeline": PX.SELECTED_PIPELINE,
        "perception_pipeline_sha256": PX.build_pipeline_manifest()["manifest_sha256"],
        "legacy_pipeline_sha256":
            PX.build_pipeline_manifest(PX.PIPELINE_LEGACY)["manifest_sha256"],
        "lineage_id": PX.lineage_id(),
        "step_zero": (None if step_zero is None else
                      {"sha256": step_zero["manifest_sha256"],
                       "status": step_zero["content"]["verdict"]["status"],
                       "selected": step_zero["content"]["selected_pipeline"]}),
        "exposure_guard": (None if guard is None else
                           {"sha256": guard["manifest_sha256"],
                            "status": guard["content"]["status"],
                            "selected": guard["content"]["selected"]}),
        "guard_is_predictor_free": GD.assert_predictor_free(),
        "action_path_is_world_free": VL.assert_world_free(),
        "hunger": {"r_drive": cfg.R_DRIVE_DEFINITION, "range": list(cfg.R_DRIVE_RANGE)},
        "capacity": IN.capacity_report(),
        "campaign": campaign_record()["content"]["n_jobs"],
        "campaign_sha256": campaign_record()["manifest_sha256"],
        "superseded_protocol_versions": list(cfg.SUPERSEDED_PROTOCOL_VERSIONS),
        "data_namespace": cfg.DATA_NAMESPACE,
        "gate_carry_forward": gate_carry_forward(step_zero, guard),
        "workload": (WL.workload(
            horizon=(guard["content"]["selected"]["horizon"] if guard
                     and guard["content"].get("selected") else None),
            guard_contact_rate=(guard["content"]["selected"]["contact_rate"]["point"]
                                if guard and guard["content"].get("selected") else None)
        )["content"] if guard else None),
        "run_shapes": {m: shape_for(m).record()
                       for m in (cfg.MODE_SMOKE, cfg.MODE_FORMAL_JOB)},
        "formal_requires_token": True,
        "sealed_roles": list(cfg.SEALED_ROLES),
        "blockers": blockers,
        "runnable": not blockers,
    }


def status(root: Optional[str] = None) -> Dict[str, Any]:
    """Revalidate every durable artifact under an output root."""
    base = root or ART.DEFAULT_OUT_DIR
    out: Dict[str, Any] = {"root": base, "artifacts": {}, "jobs": {}}
    for name in (ART.STEP_ZERO_FILE, ART.GUARD_FILE, ART.ROLE_FILE, ART.CAMPAIGN_FILE):
        path = os.path.join(base, name)
        if not os.path.isfile(path):
            out["artifacts"][name] = "missing"
            continue
        try:
            record = ART.read(path)
            out["artifacts"][name] = {"sha256": record["manifest_sha256"], "valid": True}
        except ART.ArtifactError as exc:
            out["artifacts"][name] = {"valid": False, "error": str(exc)}
    # Smoke trees are keyed by the campaign identity they were produced under, so this walks
    # one level deeper for them: every revision's smoke is revalidated separately and none is
    # silently folded into another's.
    roots: List[Tuple[str, str]] = []
    for mode_dir in ("formal_v1", "_smoke"):
        candidate = os.path.join(base, mode_dir)
        if not os.path.isdir(candidate):
            continue
        if os.path.isdir(os.path.join(candidate, "jobs")):
            roots.append((mode_dir, candidate))
        for child in sorted(os.listdir(candidate)):
            nested = os.path.join(candidate, child)
            if os.path.isdir(os.path.join(nested, "jobs")):
                roots.append((f"{mode_dir}/{child}", nested))

    for label, jobs_root in roots:
        found: Dict[str, Any] = {}
        for jid in sorted(os.listdir(os.path.join(jobs_root, "jobs"))):
            done = ART.job_is_complete(jobs_root, jid)
            found[jid] = {"complete": done is not None, "attempt": done}
        out["jobs"][label] = found
    out["current_campaign_sha256"] = campaign_record()["manifest_sha256"]
    out["current_protocol_version"] = cfg.PROTOCOL_VERSION
    out["superseded_protocol_versions"] = list(cfg.SUPERSEDED_PROTOCOL_VERSIONS)
    return out


__all__ = [
    "RunError", "AuthorizationError", "RunShape", "shape_for", "run_step_zero",
    "run_exposure_guard", "load_gate_records", "job_id", "job_matrix", "campaign_record",
    "run_job", "protocol_hash", "authorize_formal", "verify", "status",
]
