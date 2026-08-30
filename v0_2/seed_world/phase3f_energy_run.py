"""Orchestration for the revised energy-foraging path: smoke, local probe, and a shut gate.

What this module can run:

``smoke``
    A deterministic engineering smoke, with forced ``FED`` and forced ``STARVED`` fixtures for
    every registered condition. It proves plumbing and nothing else, and every record it
    writes says so in its own body.
``local-probe``
    One bounded, **non-scientific** natural probe under its own reduced identity. No forced
    contact, real placement, real frozen encoder for the learned condition.

What this module **cannot** run, by construction:

``formal-job`` / ``campaign``
    :func:`authorize_formal` raises before it looks at a token, because open decisions O7 and
    O8 are unresolved. There is no token to supply — :data:`phase3f_energy_config.
    FORMAL_CONFIRMATION_TOKEN` is ``None`` — and no argument, environment variable or flag
    reaches past the unresolved-decision check. The gate is closed by the *state of the
    science*, not by a missing credential, which is why the check runs first.

The revised runner never imports :mod:`seed_world.phase3f_consolidation` and never calls the
stable/plastic mechanism. :func:`assert_no_consolidation_path` parses this module's own source
and asserts it.
"""

from __future__ import annotations

import ast
import inspect
import os
import platform
import sys
import time
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np
import torch

from seed_world import phase3f_artifacts as ART
from seed_world import phase3f_energy_agent as AG
from seed_world import phase3f_energy_analysis as AN
from seed_world import phase3f_energy_body as BD
from seed_world import phase3f_energy_bootstrap as BS
from seed_world import phase3f_energy_checkpoints as CK
from seed_world import phase3f_energy_config as cfg
from seed_world import phase3f_energy_credit as CR
from seed_world import phase3f_energy_diagnostic as DG
from seed_world import phase3f_energy_episodes as EP
from seed_world import phase3f_energy_food as FOOD
from seed_world import phase3f_energy_seeds as S
from seed_world import phase3f_energy_workload as WL
from seed_world import phase3f_perception as PX
from seed_world import phase3f_roles as RL
from seed_world.pipeline import renderer_for_world
from seed_world.provenance import round_field, sha256_of

Say = Optional[Callable[[str], None]]

#: Identifiers whose presence would mean the revised runner could reach the retired mechanism.
FORBIDDEN_CONSOLIDATION_IDENTIFIERS = (
    "phase3f_consolidation", "Consolidator", "consolidation_decision", "propose",
)

DEFAULT_OUT_DIR: str = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "experiments", cfg.EXPERIMENT_ID)

ENERGY_MANIFEST_FILE: str = "energy_manifest.json"
CREDIT_MANIFEST_FILE: str = "credit_manifest.json"
CHECKPOINT_MANIFEST_FILE: str = "checkpoint_manifest.json"
BOOTSTRAP_MANIFEST_FILE: str = "bootstrap_manifest.json"
DIAGNOSTIC_MANIFEST_FILE: str = "diagnostic_manifest.json"
FOOD_SCHEDULE_FILE: str = "food_schedule.json"
CAMPAIGN_DRAFT_FILE: str = "campaign_draft.json"
WORKLOAD_FILE: str = "workload.json"
SETTINGS_FILE: str = "settings.json"
RESULT_FILE: str = "run_result.json"
DIAGNOSTIC_FILE: str = "hunger_diagnostic.json"


class RunError(RuntimeError):
    """A run precondition failed."""


class FormalAuthorizationBlocked(PermissionError):
    """A formal campaign was attempted while a blocking decision is unresolved."""


# ---------------------------------------------------------------------------
# The shut gate.
# ---------------------------------------------------------------------------

def authorize_formal(*, token: Optional[str] = None, **_ignored: Any) -> Dict[str, Any]:
    """Always raises while an open decision blocks formal execution.

    The unresolved-decision check runs **before** anything else — before the token, before any
    hash, before any gate record. That ordering is the point: a formal campaign is blocked by
    the state of the science, not by a missing credential, and an implementation that checked
    the token first would imply that supplying one could help.

    ``token`` is accepted and ignored so that a caller cannot conclude from the signature that
    some value would work. No value works; there is no minted token to supply.
    """
    blocked, decisions = cfg.formal_is_blocked()
    if blocked:
        raise FormalAuthorizationBlocked(
            "a Phase 3-F formal campaign cannot be authorized: open decisions "
            f"{list(decisions)} are unresolved — "
            + "; ".join(f"{d}: {cfg.OPEN_DECISION_DETAIL[d]}" for d in decisions)
            + ". No token bypasses the unresolved-decision gate, and none is minted. "
            "Resolve the decisions in the amendment register, then create a new executable "
            "protocol identity.")
    raise FormalAuthorizationBlocked(       # pragma: no cover - unreachable while O7/O8 open
        "formal authorization for the revised design has not been implemented; resolving the "
        "open decisions is a separate, explicitly authorized task")


def formal_gate_report() -> Dict[str, Any]:
    """A machine-readable statement of why formal execution is impossible."""
    blocked, decisions = cfg.formal_is_blocked()
    probe = {}
    for candidate in (None, "", "I-HAVE-SEPARATE-AUTHORIZATION-FOR-A-PHASE-3F-FORMAL-RUN",
                      "any-string"):
        try:
            authorize_formal(token=candidate)
        except FormalAuthorizationBlocked as exc:
            probe[repr(candidate)] = "refused"
        else:                                              # pragma: no cover - defect path
            probe[repr(candidate)] = "ACCEPTED"
    if any(v == "ACCEPTED" for v in probe.values()):       # pragma: no cover - defect path
        raise FormalAuthorizationBlocked(
            "a token was accepted while open decisions remain; the gate is not shut")
    return {
        "formal_campaign_authorizable": not blocked,
        "blocking_open_decisions": list(decisions),
        "detail": {d: cfg.OPEN_DECISION_DETAIL[d] for d in decisions},
        "token_minted": cfg.FORMAL_CONFIRMATION_TOKEN is not None,
        "tokens_probed": probe,
        "historical_identities_unauthorized": {
            "protocol_version": cfg.SUPERSEDED_PROTOCOL_VERSIONS[-1],
            "protocol_sha256": cfg.HISTORICAL_PROTOCOL_SHA256,
            "campaign_sha256": cfg.HISTORICAL_CAMPAIGN_SHA256,
            "status": "historically valid; unauthorized for formal execution",
        },
    }


def assert_no_consolidation_path() -> Dict[str, Any]:
    """Parse this module and assert the revised runner cannot reach the retired mechanism."""
    tree = ast.parse(inspect.getsource(sys.modules[__name__]))
    used: set = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            used.add(node.id)
        elif isinstance(node, ast.Attribute):
            used.add(node.attr)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                used.update(alias.name.split("."))
        elif isinstance(node, ast.ImportFrom):
            for part in (node.module or "").split("."):
                used.add(part)
            for alias in node.names:
                used.add(alias.name)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            used.add(node.name)
    hits = sorted(n for n in FORBIDDEN_CONSOLIDATION_IDENTIFIERS if n in used)
    if hits:
        raise RunError(
            f"the revised runner references the retired consolidation mechanism {hits}; "
            "the stable/plastic accept-reject path left the formal design and the revised "
            "runner must never call it")
    return {"module": __name__, "forbidden": list(FORBIDDEN_CONSOLIDATION_IDENTIFIERS),
            "referenced": False, "consolidation_reachable": False}


# ---------------------------------------------------------------------------
# Shapes.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class RunShape:
    """How much of the registered design one execution covers. Never what it computes."""

    mode: str
    identity: str
    record_kind: str
    conditions: Tuple[str, ...]
    world_seed: int
    n_training_layouts: int
    n_evaluation_layouts: int
    bootstrap_min_natural_fed: int
    bootstrap_cap: int
    learned_episodes: int
    evaluation_episodes: int

    def record(self) -> Dict[str, Any]:
        return {"mode": self.mode, "identity": self.identity,
                "record_kind": self.record_kind, "conditions": list(self.conditions),
                "world_seed": int(self.world_seed),
                "n_training_layouts": self.n_training_layouts,
                "n_evaluation_layouts": self.n_evaluation_layouts,
                "bootstrap_min_natural_fed": self.bootstrap_min_natural_fed,
                "bootstrap_cap": self.bootstrap_cap,
                "learned_episodes": self.learned_episodes,
                "evaluation_episodes": self.evaluation_episodes,
                "scientific": self.record_kind == cfg.FORMAL_RECORD_KIND}


def shape_for(mode: str) -> RunShape:
    """The registered shape of one execution mode."""
    if mode == cfg.MODE_SMOKE:
        return RunShape(mode=mode, identity=cfg.PROTOCOL_VERSION,
                        record_kind=cfg.SMOKE_RECORD_KIND, conditions=cfg.CONDITIONS,
                        world_seed=cfg.SMOKE_SEED, n_training_layouts=cfg.SMOKE_N_LAYOUTS,
                        n_evaluation_layouts=cfg.SMOKE_N_LAYOUTS,
                        bootstrap_min_natural_fed=0, bootstrap_cap=0,
                        learned_episodes=2, evaluation_episodes=0)
    if mode == cfg.MODE_PROBE:
        return RunShape(mode=mode, identity=cfg.PROBE_PROTOCOL_VERSION,
                        record_kind=cfg.PROBE_RECORD_KIND, conditions=cfg.PROBE_CONDITIONS,
                        world_seed=cfg.PROBE_SEED,
                        n_training_layouts=cfg.PROBE_N_TRAINING_LAYOUTS,
                        n_evaluation_layouts=cfg.PROBE_N_EVALUATION_LAYOUTS,
                        bootstrap_min_natural_fed=cfg.PROBE_MIN_NATURAL_FED,
                        bootstrap_cap=cfg.PROBE_BOOTSTRAP_CAP_EPISODES,
                        learned_episodes=cfg.PROBE_LEARNED_EPISODES,
                        evaluation_episodes=cfg.PROBE_EVALUATION_EPISODES)
    raise RunError(f"{mode!r} has no runnable shape in the revised path")


def proposed_campaign_shape() -> RunShape:
    """The *proposed* formal shape. Registered for the draft; never executable here."""
    return RunShape(mode=cfg.MODE_FORMAL_JOB, identity=cfg.PROTOCOL_VERSION,
                    record_kind=cfg.FORMAL_RECORD_KIND, conditions=cfg.CONDITIONS,
                    world_seed=-1, n_training_layouts=cfg.N_TRAINING_LAYOUTS,
                    n_evaluation_layouts=cfg.N_EVALUATION_LAYOUTS,
                    bootstrap_min_natural_fed=cfg.BOOTSTRAP_MIN_NATURAL_FED,
                    bootstrap_cap=cfg.BOOTSTRAP_HARD_CAP_EPISODES,
                    learned_episodes=cfg.LEARNED_EPISODES_PER_JOB,
                    evaluation_episodes=cfg.EVALUATION_EPISODES_PER_JOB)


def campaign_draft() -> Dict[str, Any]:
    """The proposed matrix, recorded as a **draft** that authorizes nothing."""
    shape = proposed_campaign_shape()
    jobs = [{"job_id": f"{condition}__seed{int(seed):02d}", "condition": condition,
             "world_seed": int(seed), "model_seed": int(seed),
             "learned": condition in cfg.LEARNED_CONDITIONS}
            for condition in cfg.CONDITIONS for seed in cfg.SEEDS]
    content = {
        "schema": "phase3f_energy_campaign_draft",
        "schema_version": cfg.SCHEMA_CAMPAIGN,
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "data_namespace": cfg.DATA_NAMESPACE,
        "configuration_status": cfg.CONFIGURATION_STATUS,
        "draft": True,
        "authorized": False,
        "blocked_by": list(cfg.OPEN_DECISIONS_BLOCKING_FORMAL),
        "shape": shape.record(),
        "conditions": list(cfg.CONDITIONS),
        "n_jobs": len(jobs),
        "jobs": jobs,
        "consolidation_episodes": 0,
        "world_seed_is_model_seed": True,
        "pairing_note": ("every condition sharing a world seed faces the same layouts, the "
                         "same start poses and the same food schedule; the model seed "
                         "reaches the init domain only"),
        "confirmatory_payloads": "sealed; never enumerated, opened or seeded",
    }
    return {"content": content, "manifest_sha256": sha256_of(content)}


# ---------------------------------------------------------------------------
# Verification.
# ---------------------------------------------------------------------------

def verify() -> Dict[str, Any]:
    """Everything a reader needs in order to know what the revised path may and may not do."""
    return {
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "settings_sha256": cfg.settings_sha256(),
        "data_namespace": cfg.DATA_NAMESPACE,
        "perception_lineage_namespace": cfg.PERCEPTION_LINEAGE_NAMESPACE,
        "configuration_status": cfg.CONFIGURATION_STATUS,
        "supersedes": list(cfg.SUPERSEDED_PROTOCOL_VERSIONS),
        "energy_contract": BD.build_energy_manifest()["content"]["state"],
        "energy_manifest_sha256": BD.build_energy_manifest()["manifest_sha256"],
        "credit_manifest_sha256": CR.build_credit_manifest()["manifest_sha256"],
        "credit_rule": cfg.CREDIT_ASSIGNMENT_RULE,
        "monotonicity_guard": CR.assert_earlier_is_better(),
        "credit_path_is_world_free": CR.assert_world_free(),
        "checkpoints_are_passive": CK.assert_passive(),
        "historical_checkpoint_refused": CK.assert_historical_identity_refused(),
        "consolidation_unreachable": assert_no_consolidation_path(),
        "consolidation_episodes": WL.assert_no_consolidation(),
        "food_key_excludes_condition": S.assert_food_key_excludes_condition(),
        "namespace_is_new": S.assert_namespace_is_new(),
        "selected_pipeline": PX.SELECTED_PIPELINE,
        "perception_pipeline_sha256": PX.build_pipeline_manifest()["manifest_sha256"],
        "lineage_id": PX.lineage_id(),
        "lineage_unchanged_note": ("the perceptual lineage namespace is frozen at the "
                                   "historical value, so lineage_id is byte-identical and "
                                   "the committed Step Zero record stays valid unrerun"),
        "encoder_param_sha256": PX.COMMITTED_ENCODER_PARAM_SHA256,
        "roles": {"opened": list(cfg.OPENED_ROLES), "refused": list(cfg.REFUSED_ROLES)},
        "formal_gate": formal_gate_report(),
        "open_decisions_resolved": dict(cfg.RESOLVED_OPEN_DECISIONS),
        "run_shapes": {m: shape_for(m).record() for m in (cfg.MODE_SMOKE, cfg.MODE_PROBE)},
        "campaign_draft_sha256": campaign_draft()["manifest_sha256"],
        "workload_sha256": WL.workload()["manifest_sha256"],
        "runnable_modes": [cfg.MODE_VERIFY, cfg.MODE_WORKLOAD, cfg.MODE_SMOKE,
                           cfg.MODE_PROBE, cfg.MODE_RETENTION_PROBE, cfg.MODE_STATUS],
        "blocked_modes": [cfg.MODE_FORMAL_JOB, cfg.MODE_CAMPAIGN],
    }


def verify_checkpoint_reload(path: str, agent) -> Dict[str, Any]:
    """Reload a serialized checkpoint into a throwaway twin and confirm the hashes match.

    This lives here rather than in :mod:`seed_world.phase3f_energy_checkpoints` on purpose:
    that module's whole claim is that it contains no weight-writing call, and its own
    passivity check fails if one appears. The verification is a runner concern.

    The live agent is never written to, so verifying a checkpoint can never become a way of
    restoring one.
    """
    import torch

    blob = torch.load(path, map_location="cpu", weights_only=False)
    if blob.get("protocol_version") != cfg.PROTOCOL_VERSION:
        raise CK.CheckpointError(
            f"checkpoint binary was written under {blob.get('protocol_version')!r}, not "
            f"{cfg.PROTOCOL_VERSION!r}")
    if blob.get("condition") != agent.condition:
        raise CK.CheckpointError("checkpoint binary belongs to a different condition")
    before = agent.state_hashes()
    memory_before = agent.food_memory.state_dict()
    twin = AG.build_agent(agent.condition, agent.init_seed)
    twin.integrator.load_state_dict(blob["integrator"])
    twin.forward_model.load_state_dict(blob["forward_model"])
    twin.value.load_state_dict(blob["value"])
    twin.food_memory.restore(blob.get("food_memory"))
    if twin.state_hashes() != before:
        raise CK.CheckpointError(
            "a reloaded checkpoint does not reproduce its recorded hashes")
    # A resumed agent must not have forgotten its last food encounter. The content hash is
    # over the stored beliefs, hungers and targets themselves, so "preserved" means exact.
    memory_after = twin.food_memory.state_dict()
    if (bool(memory_before.get("occupied")) != bool(memory_after.get("occupied"))
            or memory_before.get("content_sha256") != memory_after.get("content_sha256")):
        raise CK.CheckpointError(
            "a reloaded checkpoint does not reproduce the agent's food memory; a resumed "
            "agent would have forgotten a feeding it actually lived through")
    if agent.state_hashes() != before:                     # pragma: no cover - defect path
        raise CK.CheckpointError("verifying a checkpoint modified the live agent")
    return {"path": os.path.basename(path), "reload_reproduces_hashes": True,
            "learned_episodes": int(blob.get("learned_episodes", -1)),
            "food_memory_occupied": bool(memory_after.get("occupied")),
            "food_memory_content_sha256": memory_after.get("content_sha256"),
            "reload_preserves_food_memory": True,
            "live_agent_modified": False}


# ---------------------------------------------------------------------------
# Environments.
# ---------------------------------------------------------------------------

def _environments(bank, role: str, world_seed: int, limit: Optional[int]
                  ) -> List[EP.ForagingEnvironment]:
    entries = RL.layouts_in_role(bank, role)
    if limit is not None:
        entries = entries[:int(limit)]
    return [EP.build_environment(e.world, e.layout_id, world_seed=world_seed)
            for e in entries]


def _renderer_cache() -> Callable[[Any], Any]:
    """One renderer per distinct world, so a moving source does not rebuild it every step."""
    cache: Dict[int, Any] = {}

    def _for(world) -> Any:
        key = id(world)
        if key not in cache:
            cache[key] = renderer_for_world(world)
        return cache[key]

    return _for


# ---------------------------------------------------------------------------
# The engineering smoke.
# ---------------------------------------------------------------------------

def run_smoke(*, encoder, out_dir: Optional[str] = None, bank=None,
              progress: Say = None) -> Dict[str, Any]:
    """A deterministic engineering smoke: forced FED and forced STARVED, every condition.

    It exercises the complete plumbing — causal ordering, energy-scaled action application,
    both terminal branches, both backward-pass targets, passive checkpoint serialization and
    reload, the hunger diagnostic, and the formal-authorization refusal — and it proves
    **nothing** about learned food seeking. Every record says so.
    """
    shape = shape_for(cfg.MODE_SMOKE)
    root = out_dir or os.path.join(DEFAULT_OUT_DIR, "_smoke",
                                   f"settings_{cfg.settings_sha256()[:12]}")
    bank = list(bank if bank is not None else RL.build_bank())
    envs = _environments(bank, cfg.ROLE_TRAINING, shape.world_seed, cfg.SMOKE_N_LAYOUTS)
    renderer_for = _renderer_cache()
    started = time.time()

    fixture_energy = cfg.SMOKE_HORIZON * cfg.METABOLIC_DECREMENT
    results: Dict[str, Any] = {}

    for condition in shape.conditions:
        learned = condition in cfg.LEARNED_CONDITIONS
        entry: Dict[str, Any] = {"condition": condition, "learned": learned, "episodes": []}
        agent = AG.build_agent(condition, shape.world_seed) if learned else None
        hashes_start = agent.state_hashes() if learned else None
        samples: List[Dict[str, Any]] = []

        for kind, at in ((cfg.OUTCOME_FED, cfg.SMOKE_FORCED_FED_STEP),
                         (cfg.OUTCOME_STARVED, None)):
            forced = EP.ForcedOutcome(kind=kind, at_transition=at,
                                      start_energy=fixture_energy,
                                      namespace=cfg.SMOKE_RECORD_KIND)
            if learned:
                trace = AG.run_foraging_episode(
                    agent, envs[0], encoder=encoder, renderer_for=renderer_for,
                    role=cfg.ROLE_TRAINING, episode=0 if kind == cfg.OUTCOME_FED else 1,
                    learning=True, bootstrap=False, forced=forced,
                    keep_belief_samples=True, record_kind=cfg.SMOKE_RECORD_KIND)
                record = trace.as_record()
                if trace.beliefs:
                    import torch
                    for b in trace.beliefs[:3]:
                        samples.append({
                            "belief": torch.as_tensor(b).reshape(1, -1),
                            "z_lr": torch.zeros(1, len(trace.z_left[0])
                                                + len(trace.z_right[0]))})
            else:
                outcome = EP.run_patrol_episode(
                    envs[0], role=cfg.ROLE_TRAINING,
                    episode=0 if kind == cfg.OUTCOME_FED else 1, forced=forced,
                    record_kind=cfg.SMOKE_RECORD_KIND)
                record = outcome.as_record()
            record["forced_fixture"] = forced.as_record()
            entry["episodes"].append(record)
            if progress:
                progress(f"[3f-energy] smoke {condition}: forced {kind} -> "
                         f"{record['outcome']} in {record['n_transitions']} transitions")

        if learned:
            log = CK.CheckpointLog()
            binary_dir = os.path.join(root, "checkpoints", condition)
            checkpoint = log.record(agent, learned_episodes=64,
                                    world_seed=shape.world_seed,
                                    model_seed=shape.world_seed, binary_dir=binary_dir)
            entry["checkpoint"] = log.as_record()
            entry["checkpoint_reload"] = verify_checkpoint_reload(checkpoint.binary_path,
                                                                 agent)
            entry["hunger_diagnostic"] = (
                DG.run_hunger_diagnostic(agent, samples) if samples else None)
            entry["state_hashes"] = {"start": hashes_start, "end": agent.state_hashes()}
            entry["weights_changed"] = hashes_start != agent.state_hashes()
            entry["credit_summary"] = agent.credit.summary()
            entry["parameter_counts"] = agent.parameter_counts()
        results[condition] = entry

    content = {
        "schema": "phase3f_energy_job_result",
        "schema_version": cfg.SCHEMA_JOB,
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "settings_sha256": cfg.settings_sha256(),
        "data_namespace": cfg.DATA_NAMESPACE,
        "record_kind": cfg.SMOKE_RECORD_KIND,
        "marker": cfg.SMOKE_MARKER,
        "forced_outcome_marker": cfg.FORCED_OUTCOME_MARKER,
        "scientific": False,
        "claimable_as_learned_foraging": False,
        "shape": shape.record(),
        "fixture_energy": round_field(fixture_energy),
        "fixture_horizon": BD.transitions_to_exhaustion(fixture_energy),
        "conditions": results,
        "formal_gate": formal_gate_report(),
        "consolidation_calls": 0,
        "lineage": {"pipeline": PX.SELECTED_PIPELINE, "lineage_id": PX.lineage_id(),
                    "perception_pipeline_sha256":
                        PX.build_pipeline_manifest()["manifest_sha256"]},
        "wall_seconds": round_field(time.time() - started),
        "environment": {"python": sys.version.split()[0], "platform": platform.system()},
        "interpretation_limit": (
            "engineering plumbing only; forced outcomes are fixtures and never observations"),
    }
    record = {"content": content, "manifest_sha256": sha256_of(content)}
    ART.write(os.path.join(root, RESULT_FILE), record)
    return record


# ---------------------------------------------------------------------------
# The bounded natural local probe.
# ---------------------------------------------------------------------------

def run_local_probe(*, encoder, out_dir: Optional[str] = None, bank=None,
                    progress: Say = None,
                    observer_factory: Optional[Callable[[str], Any]] = None,
                    agent_factory: Optional[Callable[[str, int], Any]] = None
                    ) -> Dict[str, Any]:
    """One bounded, NON-SCIENTIFIC natural probe under its own reduced identity.

    Real placement, real frozen encoder for the learned condition, no forced contact. Its
    reduced counts are a separate identity and never overwrite the proposed formal
    configuration.

    The acceptable conclusions from this probe are exactly four: the organism can execute the
    complete lifecycle locally; natural food contacts do or do not occur; the learning
    plumbing changes weights causally; and a larger campaign may or may not be warranted.

    ``agent_factory`` optionally supplies the organism. While it is ``None`` -- which is
    every historical call site, including ``local-probe`` and ``retention-probe`` -- the
    agent is the registered :func:`seed_world.phase3f_energy_agent.build_agent` one. The
    food-memory condition passes a factory that differs in exactly one respect: the learner.
    Everything else this function does -- shape, world, layouts, food schedule, seeds,
    bootstrap rule, checkpoint schedule, exploration, evaluation -- is literally the same
    code, so the two conditions cannot drift apart in anything but the learner.

    ``observer_factory`` optionally supplies a strictly passive reader
    (:mod:`seed_world.phase3f_energy_retention`) for each learned condition. While it is
    ``None`` -- which is every historical call site, including the ``local-probe`` command --
    the executed path is byte-for-byte the registered one. The retention diagnostic runs
    *this* function rather than a copy of it, so the observed configuration cannot drift away
    from the configuration it claims to observe.
    """
    shape = shape_for(cfg.MODE_PROBE)
    root = out_dir or os.path.join(DEFAULT_OUT_DIR, "_local_probe",
                                   f"{cfg.PROBE_PROTOCOL_VERSION}")
    bank = list(bank if bank is not None else RL.build_bank())
    train_envs = _environments(bank, cfg.ROLE_TRAINING, shape.world_seed,
                               shape.n_training_layouts)
    eval_envs = _environments(bank, cfg.ROLE_EVALUATION, shape.world_seed,
                              shape.n_evaluation_layouts)
    renderer_for = _renderer_cache()
    started = time.time()

    schedules = {
        cfg.ROLE_TRAINING: FOOD.build_schedule(
            [(e.layout_id, e.base_world) for e in train_envs],
            role=cfg.ROLE_TRAINING, world_seed=shape.world_seed,
            episodes=shape.bootstrap_cap + shape.learned_episodes),
        cfg.ROLE_EVALUATION: FOOD.build_schedule(
            [(e.layout_id, e.base_world) for e in eval_envs],
            role=cfg.ROLE_EVALUATION, world_seed=shape.world_seed,
            episodes=shape.evaluation_episodes),
    }
    schedule_manifest = FOOD.build_schedule_manifest(schedules)
    roles_disjoint = FOOD.assert_roles_disjoint(schedules)
    ART.write(os.path.join(root, FOOD_SCHEDULE_FILE), schedule_manifest)

    results: Dict[str, Any] = {}
    for condition in shape.conditions:
        learned = condition in cfg.LEARNED_CONDITIONS
        build = agent_factory if agent_factory is not None else AG.build_agent
        agent = build(condition, shape.world_seed) if learned else None
        hashes_start = agent.state_hashes() if learned else None
        observer = (observer_factory(condition)
                    if (learned and observer_factory is not None) else None)
        if observer is not None:
            observer.attach(agent)
        env_by_layout = {e.layout_id: e for e in train_envs}
        samples: List[Dict[str, Any]] = []

        def _bootstrap_episode(layout_id: str, episode: int) -> EP.EpisodeOutcome:
            env = env_by_layout[layout_id]
            if learned:
                if observer is not None:
                    observer.begin_episode(phase="bootstrap", index=int(episode))
                trace = AG.run_foraging_episode(
                    agent, env, encoder=encoder, renderer_for=renderer_for,
                    role=cfg.ROLE_TRAINING, episode=episode, learning=True, bootstrap=True,
                    keep_belief_samples=len(samples) < 8,
                    record_kind=cfg.PROBE_RECORD_KIND, observer=observer)
                if observer is not None:
                    observer.after_episode(outcome=trace.outcome.outcome,
                                           phase="bootstrap", index=int(episode))
                if trace.beliefs and len(samples) < 8:
                    import torch
                    idx = len(trace.beliefs) // 2
                    samples.append({
                        "belief": torch.as_tensor(trace.beliefs[idx]).reshape(1, -1),
                        "z_lr": torch.as_tensor(
                            np.concatenate([trace.z_left[idx],
                                            trace.z_right[idx]])).reshape(1, -1)})
                return trace.outcome
            return EP.run_patrol_episode(env, role=cfg.ROLE_TRAINING, episode=episode,
                                         record_kind=cfg.PROBE_RECORD_KIND)

        boot = BS.run_bootstrap(episode_runner=_bootstrap_episode,
                                layout_ids=[e.layout_id for e in train_envs],
                                min_natural_fed=shape.bootstrap_min_natural_fed,
                                hard_cap=shape.bootstrap_cap, progress=progress)
        if progress:
            progress(f"[3f-energy] probe {condition}: bootstrap {boot.status} after "
                     f"{boot.n_episodes} episodes, {boot.n_fed} natural FED")

        learned_outcomes: List[EP.EpisodeOutcome] = []
        log = CK.CheckpointLog()
        base = boot.n_episodes
        for i in range(shape.learned_episodes):
            layout = train_envs[i % len(train_envs)]
            episode = base + i
            if learned:
                if observer is not None:
                    observer.begin_episode(phase="learned", index=int(i))
                trace = AG.run_foraging_episode(
                    agent, layout, encoder=encoder, renderer_for=renderer_for,
                    role=cfg.ROLE_TRAINING, episode=episode, learning=True, bootstrap=False,
                    epsilon=cfg.EXPLORATION_EPSILON, keep_belief_samples=len(samples) < 8,
                    record_kind=cfg.PROBE_RECORD_KIND, observer=observer)
                if observer is not None:
                    observer.after_episode(outcome=trace.outcome.outcome,
                                           phase="learned", index=int(i))
                if trace.beliefs and len(samples) < 8:
                    import torch
                    idx = len(trace.beliefs) // 2
                    samples.append({
                        "belief": torch.as_tensor(trace.beliefs[idx]).reshape(1, -1),
                        "z_lr": torch.as_tensor(
                            np.concatenate([trace.z_left[idx],
                                            trace.z_right[idx]])).reshape(1, -1)})
                learned_outcomes.append(trace.outcome)
            else:
                learned_outcomes.append(EP.run_patrol_episode(
                    layout, role=cfg.ROLE_TRAINING, episode=episode,
                    record_kind=cfg.PROBE_RECORD_KIND))
            if learned and CK.is_checkpoint_episode(i + 1):
                log.record(agent, learned_episodes=i + 1, world_seed=shape.world_seed,
                           model_seed=shape.world_seed,
                           food_schedule_sha256=schedule_manifest["manifest_sha256"])
            if progress and (i + 1) % 8 == 0:
                progress(f"[3f-energy] probe {condition}: learned {i + 1}/"
                         f"{shape.learned_episodes}")

        if observer is not None:
            # The last reading, once learned training has ended and before the frozen
            # evaluation begins. Evaluation takes no backward pass and is never observed.
            observer.finalize()
        frozen = AG.freeze(agent) if learned else None
        eval_outcomes: List[EP.EpisodeOutcome] = []
        for i in range(shape.evaluation_episodes):
            env = eval_envs[i % len(eval_envs)]
            if learned:
                trace = AG.run_foraging_episode(
                    frozen, env, encoder=encoder, renderer_for=renderer_for,
                    role=cfg.ROLE_EVALUATION, episode=i, learning=False, bootstrap=False,
                    epsilon=cfg.EVALUATION_EPSILON, record_kind=cfg.PROBE_RECORD_KIND)
                eval_outcomes.append(trace.outcome)
            else:
                eval_outcomes.append(EP.run_patrol_episode(
                    env, role=cfg.ROLE_EVALUATION, episode=i,
                    record_kind=cfg.PROBE_RECORD_KIND))

        entry: Dict[str, Any] = {
            "condition": condition, "learned": learned,
            "bootstrap": boot.as_record(),
            "learned_phase": EP.summarize(learned_outcomes),
            "learned_phase_blocks": EP.blocks(learned_outcomes, 4),
            "evaluation": EP.summarize(eval_outcomes),
            "evaluation_placements_unseen_in_training": roles_disjoint,
        }
        if learned:
            entry.update({
                "checkpoints": log.as_record(),
                "credit_summary": agent.credit.summary(),
                "food_memory": agent.food_memory.as_record(),
                "state_hashes": {"start": hashes_start, "end": agent.state_hashes()},
                "weights_changed": hashes_start != agent.state_hashes(),
                "frozen_for_evaluation": frozen.state_hashes() == agent.state_hashes(),
                "hunger_diagnostic": (DG.run_hunger_diagnostic(agent, samples)
                                      if samples else None),
                "parameter_counts": agent.parameter_counts(),
            })
        results[condition] = entry

    content = {
        "schema": "phase3f_energy_job_result",
        "schema_version": cfg.SCHEMA_JOB,
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROBE_PROTOCOL_VERSION,
        "parent_protocol_version": cfg.PROTOCOL_VERSION,
        "settings_sha256": cfg.settings_sha256(),
        "data_namespace": cfg.DATA_NAMESPACE,
        "record_kind": cfg.PROBE_RECORD_KIND,
        "marker": cfg.PROBE_MARKER,
        "scientific": False,
        "shape": shape.record(),
        "food_schedule_sha256": schedule_manifest["manifest_sha256"],
        "conditions": results,
        "formal_gate": formal_gate_report(),
        "consolidation_calls": 0,
        "reduced_counts_note": (
            "the probe's 4/32/32/16 counts are a separate identity and do not modify the "
            f"proposed formal {cfg.BOOTSTRAP_MIN_NATURAL_FED}/"
            f"{cfg.BOOTSTRAP_HARD_CAP_EPISODES}/{cfg.LEARNED_EPISODES_PER_JOB}/"
            f"{cfg.EVALUATION_EPISODES_PER_JOB} configuration"),
        "wall_seconds": round_field(time.time() - started),
        "environment": {"python": sys.version.split()[0], "platform": platform.system()},
        "permitted_conclusions": [
            "the organism can execute the complete lifecycle locally",
            "natural food contacts occur or fail to occur",
            "learning plumbing changes weights causally",
            "a larger campaign may or may not be warranted",
        ],
        "interpretation_limit": (
            "NON-SCIENTIFIC LOCAL PROBE. One seed, reduced counts, no preregistered "
            "threshold. It licenses no claim about learned food seeking, about any control "
            "comparison, or about the effect of any design decision."),
    }
    record = {"content": content, "manifest_sha256": sha256_of(content)}
    ART.write(os.path.join(root, RESULT_FILE), record)
    return record


# ---------------------------------------------------------------------------
# The passive food-memory retention diagnostic.
# ---------------------------------------------------------------------------

def _git(*args: str) -> str:
    """Read-only git, from the repository this package lives in."""
    import subprocess
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    out = subprocess.run(("git", "-C", root) + tuple(args), capture_output=True, text=True)
    if out.returncode != 0:
        raise RunError("git " + " ".join(args) + " failed: " + out.stderr.strip())
    return out.stdout.strip()


def original_probe_dir() -> str:
    """Where the observed local probe's committed artifacts live."""
    return os.path.join(DEFAULT_OUT_DIR, "_local_probe", cfg.PROBE_PROTOCOL_VERSION)


def retention_preflight(*, require_clean: bool = True) -> Dict[str, Any]:
    """Every premise the diagnostic stands on, recomputed before any encoder is loaded.

    Refuses to run if a parent artifact hash differs, if the live configuration has moved,
    or if the source tree is dirty. The check is deliberately cheap and deliberately first:
    loading the frozen encoder takes real time, and a run that cannot be attributed to an
    exact source revision is not worth starting.
    """
    from seed_world import phase3f_energy_retention as RT

    parent = RT.RETENTION_SPEC["parent"]
    checks: Dict[str, Any] = {}

    live_settings = cfg.settings_sha256()
    if live_settings != parent["settings_sha256"]:
        raise RunError(
            "the live configuration hashes to " + live_settings + ", not the observed "
            "probe's " + parent["settings_sha256"] + "; the diagnostic would not be "
            "observing the run it claims to observe")
    checks["settings_sha256"] = live_settings

    for name, expected in (("run_result.json", parent["local_probe_result_sha256"]),
                           ("food_schedule.json", parent["food_schedule_sha256"])):
        record = ART.read(os.path.join(original_probe_dir(), name))
        actual = sha256_of(record["content"])
        if actual != expected:
            raise RunError(
                name + " hashes to " + actual + ", not the recorded " + expected + "; the "
                "parent artifact changed and this diagnostic may not reinterpret it")
        checks[name] = actual

    audit_hash = sha256_of(
        ART.read(os.path.join(DEFAULT_OUT_DIR, "credit_audit.json"))["content"])
    if audit_hash != parent["credit_audit_sha256"]:
        raise RunError("credit_audit.json hashes to " + audit_hash + ", not the recorded "
                       + parent["credit_audit_sha256"])
    checks["credit_audit.json"] = audit_hash

    dirty = _git("status", "--porcelain")
    if require_clean and dirty:
        raise RunError(
            "the source tree is dirty; a diagnostic that cannot be attributed to an exact "
            "committed revision is not interpretable. Uncommitted: " + dirty)
    checks["working_tree_clean"] = not dirty
    checks["source_git_sha"] = _git("rev-parse", "HEAD")
    checks["diagnostic_specification_sha256"] = RT.retention_spec_sha256()
    checks["identity"] = RT.RETENTION_IDENTITY

    # Structural passivity, proved on a throwaway agent, before any encoder exists.
    twin = AG.build_agent(cfg.CONDITION_TWO_EYE, shape_for(cfg.MODE_PROBE).world_seed)
    checks["stateful_forward_ops"] = RT.assert_no_stateful_forward_ops(
        twin.integrator, twin.forward_model, twin.value)
    checks["initialisation_reproducible"] = assert_reproducible_initialization(
        strict=bool(require_clean))
    checks["formal_gate"] = formal_gate_report()
    checks["authorizes_formal_campaign"] = False
    return checks


def assert_reproducible_initialization(*, strict: bool = True) -> Dict[str, Any]:
    """Is the agent's birth a function of its registered seed alone?

    Checked **before** the probe runs, because an organism that cannot be rebuilt cannot be
    re-examined, and a 56-minute run nobody can reconstruct is an anecdote rather than a
    measurement.

    Three independent ways the old defect could return are checked: two constructions in a
    row must agree; a construction after unrelated RNG consumption must agree with them; and
    building an agent must leave the caller's stream byte-identical, so nothing downstream
    can be shifted by an agent having been built.

    It deliberately does **not** require the historical local probe's hashes. That organism
    was a one-off draw from ambient state, it is not reconstructible, and searching for a
    seed that reproduced it would be fitting the initialisation to a result. The recorded
    starting hashes are reported alongside for transparency, never as a requirement.
    """
    from seed_world import phase3f_energy_retention as RT

    condition = cfg.CONDITION_TWO_EYE
    seed = shape_for(cfg.MODE_PROBE).world_seed

    first = AG.build_agent(condition, seed).state_hashes()
    second = AG.build_agent(condition, seed).state_hashes()
    torch.manual_seed(0x5EED)
    _ = torch.randn(4096)
    after_noise = AG.build_agent(condition, seed).state_hashes()

    before_state = torch.get_rng_state().clone()
    AG.build_agent(condition, seed)
    stream_preserved = bool(torch.equal(torch.get_rng_state(), before_state))

    repeatable = first == second
    ambient_independent = first == after_noise
    reproducible = bool(repeatable and ambient_independent and stream_preserved)

    historical = ART.read(os.path.join(original_probe_dir(), RESULT_FILE))
    recorded = historical["content"]["conditions"][condition]["state_hashes"]["start"]

    report = {
        "reproducible": reproducible,
        "repeated_construction_agrees": bool(repeatable),
        "ambient_rng_independent": bool(ambient_independent),
        "caller_rng_state_preserved": stream_preserved,
        "initial_state_hashes": first,
        "historical_probe_initial_state_hashes": recorded,
        "matches_historical_probe": first == recorded,
        "historical_match_is_required": False,
        "historical_note": (
            "the historical local probe remains valid as a one-off exploratory organism "
            "drawn from ambient RNG; it is not reconstructed, and no seed was searched for "
            "that would reproduce it"),
        "introduced_by_the_observer": False,
        "marker": (None if reproducible else RT.INVALID_INITIALISATION_MARKER),
    }
    if strict and not reproducible:
        broken = [name for name, ok in (
            ("two constructions with the same model_seed disagree", repeatable),
            ("construction depends on ambient RNG", ambient_independent),
            ("construction alters the caller's RNG state", stream_preserved)) if not ok]
        raise RunError(
            "the agent's birth is not reproducible: " + "; ".join(broken) + ". This is "
            + RT.INVALID_INITIALISATION_MARKER + " -- a property of the organism, not of "
            "the observer. An organism that cannot be rebuilt cannot be re-examined, so the "
            "run is refused before the frozen encoder loads rather than after 56 minutes.")
    return report


def acceptance_gate(record: Dict[str, Any],
                    original: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Assert a retention run ran the original local probe's **configuration** exactly.

    Every expected value is recovered from the committed original artifact, never from an
    abbreviated hash in prose. A mismatch marks the run
    ``INVALID_INSTRUMENTATION_NOT_PASSIVE``: the attempt is preserved append-only, retention
    is not interpreted, and nothing is rerun with adjusted parameters.

    The realized organism is **not** compared. Since 2026-08-23 the integrator is seeded from
    the registered ``model_seed`` instead of ambient global RNG, so this is a different draw
    under an identical configuration. Requiring it to reproduce the historical probe's model
    hashes, feeding count or learned behaviour would be requiring a draw that no longer
    exists, and searching for one would be curating rather than measuring.
    """
    from seed_world import phase3f_energy_retention as RT

    if original is None:
        original = ART.read(os.path.join(original_probe_dir(), RESULT_FILE))
    want = original["content"]
    got = record["content"]
    mismatches: List[Dict[str, Any]] = []

    def _cmp(label: str, a: Any, b: Any) -> None:
        if a != b:
            mismatches.append({"field": label, "original": a, "observed": b})

    # Same world, same perception, same food schedule, same energy contract, same learning
    # rule, same counts. This is what must not drift.
    for field in ("food_schedule_sha256", "settings_sha256", "protocol_version",
                  "parent_protocol_version", "data_namespace", "consolidation_calls",
                  "shape"):
        _cmp(field, want.get(field), got.get(field))

    if sorted(want["conditions"]) != sorted(got["conditions"]):
        mismatches.append({"field": "conditions", "original": sorted(want["conditions"]),
                           "observed": sorted(got["conditions"])})

    # Capacity is configuration, so it is compared; weights are the realized draw, so they
    # are not.
    for condition, ref in want["conditions"].items():
        cur = got["conditions"].get(condition)
        if cur is not None and "parameter_counts" in ref:
            _cmp(condition + ".parameter_counts", ref["parameter_counts"],
                 cur.get("parameter_counts"))

    return {"reproduces_original": not mismatches,
            "n_mismatches": len(mismatches),
            "mismatches": mismatches[:32],
            "compared": ["configuration", "shape", "food schedule", "condition set",
                         "parameter counts"],
            "not_compared": ["model state hashes", "FED count", "learned behaviour",
                             "evaluation outcome"],
            "not_compared_because": (
                "the integrator is now seeded from the registered model_seed instead of "
                "ambient RNG, so this is a different realized organism under an identical "
                "configuration"),
            "marker": (None if not mismatches else RT.INVALID_MARKER),
            "expected_recovered_from": "the committed original run_result.json content"}


def assert_expected_population(observer, strict: bool = True) -> Dict[str, Any]:
    """Describe the population this run produced, beside the historical one for context.

    The historical counts are **not** a requirement. This organism is born from its
    registered seed rather than from ambient RNG, so how many natural feeding events the
    world hands it is a result to be accepted, not a target to be hit. Accepting a different
    number is the whole difference between measuring and curating.

    What is enforced is internal consistency: the optimizer step count matches the learner's
    **declared** update granularity, and every episode is terminal in exactly one of ``FED``
    or ``STARVED``. The registered learner declares ``per_transition`` and must show one step
    per lived transition. The bounded-memory learner declares ``per_episode`` and must show
    exactly one step per episode — that is its whole mechanism, so requiring the old count
    would be requiring the change not to have happened.
    """
    from seed_world import phase3f_energy_memory as MEM

    try:
        granularity = str(observer.learner().granularity)
    except Exception:                          # an unattached observer has no learner to ask
        granularity = MEM.GRANULARITY_PER_TRANSITION
    fed = [e for e in observer.episodes if e["fed"]]
    actual = {
        "n_training_episodes": len(observer.episodes),
        "n_fed": len(fed),
        "n_starved": len(observer.episodes) - len(fed),
        "n_value_updates": sum(int(e["n_optimizer_steps"]) for e in observer.episodes),
        "n_transitions": sum(int(e["trajectory_length"]) for e in observer.episodes),
        "bootstrap_contact_times": [int(e["trajectory_length"]) for e in fed
                                    if e["phase"] == "bootstrap"],
        "learned_contact_times": [int(e["trajectory_length"]) for e in fed
                                  if e["phase"] == "learned"],
    }
    historical = {"n_training_episodes": 47, "n_fed": 13, "n_starved": 34,
                  "n_value_updates": 7086,
                  "bootstrap_contact_times": [5, 34, 184, 25],
                  "learned_block_3_contact_time": 42}
    expected_updates = (actual["n_training_episodes"]
                        * MEM.OPTIMIZER_STEPS_PER_EPISODE
                        if granularity == MEM.GRANULARITY_PER_EPISODE
                        else actual["n_transitions"])
    actual["update_granularity"] = granularity
    actual["expected_value_updates"] = int(expected_updates)
    consistent = bool(
        actual["n_value_updates"] == expected_updates
        and actual["n_fed"] + actual["n_starved"] == actual["n_training_episodes"])
    if strict and not consistent:
        raise RunError(
            "the observed population is internally inconsistent: " + repr(actual)
            + "; a " + granularity + " learner must take exactly "
            + str(expected_updates) + " optimizer steps")
    return {"actual": actual, "historical_for_context": historical,
            "update_granularity": granularity,
            "internally_consistent": consistent,
            "matches_historical": actual["n_fed"] == historical["n_fed"],
            "historical_match_is_required": False,
            "note": ("the natural feeding count is a result of this run, not a target; a "
                     "different number is accepted and analysed as it stands")}


def _divergence_marker(gate: Dict[str, Any],
                       initialisation: Optional[Dict[str, Any]]) -> str:
    """Name the cause of a divergence, never merely the fact of one."""
    from seed_world import phase3f_energy_retention as RT

    if gate["reproduces_original"]:
        return RT.RETENTION_MARKER
    if initialisation is not None and not initialisation.get("reproducible", True):
        return RT.INVALID_INITIALISATION_MARKER
    return RT.INVALID_MARKER


def run_retention_probe(*, encoder, out_dir: Optional[str] = None, bank=None,
                        progress: Say = None, preflight: Optional[Dict[str, Any]] = None,
                        require_clean: bool = True,
                        enforce_population: bool = True) -> Dict[str, Any]:
    """The local probe, observed. ``EXPLORATORY_DIAGNOSTIC_ONLY``, ``verdict: null``.

    This runs :func:`run_local_probe` itself -- not a copy -- under the identical registered
    shape, schedule and seeds, with a strictly passive observer attached. It runs no formal
    gate, requires no token, exposes no parameter-tuning flag, and writes into a fresh
    append-only attempt directory so no earlier artifact can be overwritten.
    """
    from seed_world import phase3f_energy_retention as RT

    checks = preflight if preflight is not None else retention_preflight(
        require_clean=require_clean)
    root = out_dir or RT.attempt_root(DEFAULT_OUT_DIR)
    trace_path = os.path.join(root, RT.RETENTION_TRACE_FILE)
    if os.path.exists(trace_path):
        raise RunError(trace_path + " already exists; attempts are append-only")

    observers: Dict[str, Any] = {}

    def _factory(condition: str):
        observers[condition] = RT.RetentionObserver(condition=condition)
        return observers[condition]

    started = time.time()
    record = run_local_probe(encoder=encoder, out_dir=root, bank=bank, progress=progress,
                             observer_factory=_factory)
    gate = acceptance_gate(record)

    observer = observers[cfg.CONDITION_TWO_EYE]
    population = assert_expected_population(observer, strict=bool(enforce_population))
    untrained = observer.assert_banks_untrained(observer.learner())

    fed_contacts = [{"phase": e["phase"], "episode_index": e["episode_index"],
                     "n_transitions": int(e["trajectory_length"]),
                     "transition_of_contact_zero_based": int(e["trajectory_length"]) - 1,
                     "time_to_food": int(e["trajectory_length"])}
                    for e in observer.episodes if e["fed"]]

    passivity = {
        "structural": checks["stateful_forward_ops"],
        "n_guarded_observer_calls": len(observer.passivity_checks),
        "all_guarded_calls_passed": all(c["passed"] for c in observer.passivity_checks),
        "banks_untrained": untrained,
        "reproduces_original_local_probe": gate,
        "expected_population": population,
        "encoder_calls_attributable_to_retention": int(
            observer.n_encoder_calls_attributable),
        "renderer_calls_attributable_to_retention": int(
            observer.n_renderer_calls_attributable),
        "observer_optimizer_steps": int(observer.n_observer_optimizer_steps),
        "initialisation_reproducible": checks.get("initialisation_reproducible"),
        "invalid_marker_if_not_passive": RT.INVALID_MARKER,
        "invalid_marker_if_preexisting": RT.INVALID_INITIALISATION_MARKER,
    }

    trace = RT.build_trace(
        observer=observer, git_sha=checks["source_git_sha"],
        parents=dict(RT.RETENTION_SPEC["parent"],
                     observed_run_result_sha256=record["manifest_sha256"],
                     preflight_working_tree_clean=bool(checks["working_tree_clean"])),
        passivity=passivity, fed_contacts=fed_contacts,
        shape=shape_for(cfg.MODE_PROBE).record(),
        wall_seconds=time.time() - started,
        marker=_divergence_marker(gate, checks.get("initialisation_reproducible")))
    RT.write_trace(trace_path, trace)
    return {"retention_trace": trace, "run_result": record, "root": root,
            "acceptance_gate": gate}


# ---------------------------------------------------------------------------
# The bounded food-memory condition.
# ---------------------------------------------------------------------------

FOOD_MEMORY_MANIFEST_FILE: str = "food_memory_manifest.json"
FOOD_MEMORY_ANALYSIS_FILE: str = "food_memory_analysis.json"


def run_food_memory_probe(*, encoder, out_dir: Optional[str] = None, bank=None,
                          progress: Say = None, preflight: Optional[Dict[str, Any]] = None,
                          require_clean: bool = True,
                          enforce_population: bool = True) -> Dict[str, Any]:
    """The same local probe, the same instrument, one changed learner.

    Everything the control ran is reused rather than reimplemented: the same
    :func:`run_local_probe`, the same registered shape, the same world seed, the same
    layouts, the same food schedule, the same bootstrap rule and counts, the same
    exploration, the same evaluation, and the same passive
    :class:`~seed_world.phase3f_energy_retention.RetentionObserver`. The only difference is
    that the agent is built with ``food_memory=True``: one atomic optimizer step per episode,
    and one remembered natural ``FED`` trajectory replayed at half weight against each later
    ``STARVED`` episode.

    ``EXPLORATORY_DIAGNOSTIC_ONLY``, ``verdict: null``. It runs no formal gate, needs no
    token, resolves neither O7 nor O8, and writes into a fresh append-only attempt directory
    under its own identity so no control artifact can be reached.

    Trajectories after learning begins are **not** expected to match the control. The memory
    changes the value head, the value head scores the candidates, so the two organisms live
    different lives from the first learned selection onward. What must match is the
    configuration, and that is what the acceptance gate compares.
    """
    from seed_world import phase3f_energy_memory as MEM
    from seed_world import phase3f_energy_retention as RT

    checks = preflight if preflight is not None else retention_preflight(
        require_clean=require_clean)
    root = out_dir or RT.attempt_root(DEFAULT_OUT_DIR, identity=MEM.FOOD_MEMORY_IDENTITY,
                                      subdir=RT.FOOD_MEMORY_SUBDIR)
    trace_path = os.path.join(root, RT.RETENTION_TRACE_FILE)
    if os.path.exists(trace_path):
        raise RunError(trace_path + " already exists; attempts are append-only")

    declaration = MEM.build_food_memory_manifest()
    for name, expected in MEM.CONTROL_RETENTION_ARTIFACTS.items():
        if not isinstance(expected, str) or len(expected) != 64:
            raise RunError("the control artifact register is malformed at " + name)

    observers: Dict[str, Any] = {}

    def _observer(condition: str):
        observers[condition] = RT.RetentionObserver(condition=condition)
        return observers[condition]

    def _agent(condition: str, model_seed: int):
        return AG.build_agent(condition, model_seed, food_memory=True)

    started = time.time()
    record = run_local_probe(encoder=encoder, out_dir=root, bank=bank, progress=progress,
                             observer_factory=_observer, agent_factory=_agent)
    gate = acceptance_gate(record)

    observer = observers[cfg.CONDITION_TWO_EYE]
    population = assert_expected_population(observer, strict=bool(enforce_population))
    untrained = observer.assert_banks_untrained(observer.learner())
    learner = observer.learner()
    if learner.granularity != MEM.GRANULARITY_PER_EPISODE:
        raise RunError(
            "the food-memory probe ran the registered per-transition learner; the condition "
            "it claims to measure was not the condition it ran")

    fed_contacts = [{"phase": e["phase"], "episode_index": e["episode_index"],
                     "n_transitions": int(e["trajectory_length"]),
                     "transition_of_contact_zero_based": int(e["trajectory_length"]) - 1,
                     "time_to_food": int(e["trajectory_length"])}
                    for e in observer.episodes if e["fed"]]

    passivity = {
        "structural": checks["stateful_forward_ops"],
        "n_guarded_observer_calls": len(observer.passivity_checks),
        "all_guarded_calls_passed": all(c["passed"] for c in observer.passivity_checks),
        "banks_untrained": untrained,
        "reproduces_original_local_probe": gate,
        "expected_population": population,
        "encoder_calls_attributable_to_retention": int(
            observer.n_encoder_calls_attributable),
        "renderer_calls_attributable_to_retention": int(
            observer.n_renderer_calls_attributable),
        "observer_optimizer_steps": int(observer.n_observer_optimizer_steps),
        "initialisation_reproducible": checks.get("initialisation_reproducible"),
        "invalid_marker_if_not_passive": RT.INVALID_MARKER,
        "invalid_marker_if_preexisting": RT.INVALID_INITIALISATION_MARKER,
    }

    condition_declaration = dict(
        declaration["content"],
        food_memory_manifest_sha256=declaration["manifest_sha256"],
        final_food_memory=(record["content"]["conditions"][cfg.CONDITION_TWO_EYE]
                           ["food_memory"]),
        credit_summary=record["content"]["conditions"][cfg.CONDITION_TWO_EYE][
            "credit_summary"],
        trajectories_expected_to_match_control_after_learning=False,
    )

    trace = RT.build_trace(
        observer=observer, git_sha=checks["source_git_sha"],
        parents=dict(RT.RETENTION_SPEC["parent"],
                     observed_run_result_sha256=record["manifest_sha256"],
                     control_retention_artifacts=dict(MEM.CONTROL_RETENTION_ARTIFACTS),
                     preflight_working_tree_clean=bool(checks["working_tree_clean"])),
        passivity=passivity, fed_contacts=fed_contacts,
        shape=shape_for(cfg.MODE_PROBE).record(),
        wall_seconds=time.time() - started,
        marker=_divergence_marker(gate, checks.get("initialisation_reproducible")),
        identity=MEM.FOOD_MEMORY_IDENTITY,
        condition_declaration=condition_declaration)
    ART.write(os.path.join(root, FOOD_MEMORY_MANIFEST_FILE), declaration)
    RT.write_trace(trace_path, trace)

    analysis = AN.build_comparison(trace=trace, run_result=record,
                                   git_sha=checks["source_git_sha"])
    ART.write(os.path.join(root, FOOD_MEMORY_ANALYSIS_FILE), analysis)
    return {"retention_trace": trace, "run_result": record, "root": root,
            "food_memory_manifest": declaration, "analysis": analysis,
            "acceptance_gate": gate}


# ---------------------------------------------------------------------------
# Manifests and status.
# ---------------------------------------------------------------------------

def write_manifests(out_dir: Optional[str] = None) -> Dict[str, str]:
    """Write every durable declaration of the revised design. Counts and hashes only."""
    root = out_dir or DEFAULT_OUT_DIR
    written: Dict[str, str] = {}
    for name, record in (
            (SETTINGS_FILE, ART.envelope(cfg.registered_settings())),
            (ENERGY_MANIFEST_FILE, BD.build_energy_manifest()),
            (CREDIT_MANIFEST_FILE, CR.build_credit_manifest()),
            (CHECKPOINT_MANIFEST_FILE, CK.build_checkpoint_manifest()),
            (BOOTSTRAP_MANIFEST_FILE, BS.build_bootstrap_manifest()),
            (DIAGNOSTIC_MANIFEST_FILE, DG.build_diagnostic_manifest()),
            (CAMPAIGN_DRAFT_FILE, campaign_draft()),
            (WORKLOAD_FILE, WL.workload())):
        written[name] = ART.write(os.path.join(root, name), record)
    return written


def status(root: Optional[str] = None) -> Dict[str, Any]:
    """Revalidate every durable artifact of the revised path under an output root."""
    base = root or DEFAULT_OUT_DIR
    out: Dict[str, Any] = {"root": base, "artifacts": {}}
    for name in (SETTINGS_FILE, ENERGY_MANIFEST_FILE, CREDIT_MANIFEST_FILE,
                 CHECKPOINT_MANIFEST_FILE, BOOTSTRAP_MANIFEST_FILE,
                 DIAGNOSTIC_MANIFEST_FILE, CAMPAIGN_DRAFT_FILE, WORKLOAD_FILE):
        path = os.path.join(base, name)
        if not os.path.isfile(path):
            out["artifacts"][name] = "missing"
            continue
        try:
            record = ART.read(path)
            out["artifacts"][name] = {"sha256": record["manifest_sha256"], "valid": True}
        except ART.ArtifactError as exc:
            out["artifacts"][name] = {"valid": False, "error": str(exc)}
    out["protocol_version"] = cfg.PROTOCOL_VERSION
    out["settings_sha256"] = cfg.settings_sha256()
    out["formal_gate"] = formal_gate_report()
    return out


_ = assert_no_consolidation_path()


__all__ = [
    "FORBIDDEN_CONSOLIDATION_IDENTIFIERS", "DEFAULT_OUT_DIR", "RunError",
    "FormalAuthorizationBlocked", "authorize_formal", "formal_gate_report",
    "assert_no_consolidation_path", "RunShape", "shape_for", "proposed_campaign_shape",
    "campaign_draft", "verify", "verify_checkpoint_reload", "run_smoke", "run_local_probe",
    "write_manifests", "status",
]
