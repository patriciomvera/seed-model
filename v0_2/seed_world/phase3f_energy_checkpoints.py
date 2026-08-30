"""Passive, append-only checkpoints — and the identity that keeps lineages apart.

Amendment §11 retires the stable/plastic accept-reject mechanism from the revised formal
path. What replaces it is deliberately much less than it: a checkpoint here **records
development and does nothing else**.

A checkpoint may not:

* evaluate a candidate against a reference;
* accept or reject a parameter change;
* restore, roll back or select weights;
* generate an auxiliary evaluation episode;
* compare two checkpoints and prefer one.

There is no acceptance criterion in this module, no reference model, and no code path that
writes a weight. :func:`assert_passive` parses this module's own source and asserts the
absence, so "passive" is a property of the file rather than a promise in its docstring.

**Why the mechanism left, restated where it is implemented.** Stable/plastic asks whether a
candidate should *replace* a stable model. That presupposes there is something worth
preserving. Phase 3-F must first answer whether a useful food-seeking behaviour exists at
all, and the historical design spent 4,096 of its 4,480 per-job episodes — about 91.4% — on
that audit instead. Removing it is a scope decision, not a speed optimization.

**Identity is load-bearing.** A checkpoint minted under the historical hunger-reward design
and one minted here differ in the episode contract, the teaching signal and the credit rule
while looking identical by shape. :func:`assert_usable` refuses each under the other's
identity by name, so a stale artifact is rejected rather than silently reinterpreted.
"""

from __future__ import annotations

import ast
import inspect
import os
import sys
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence

from seed_world import phase3f_config as p3f
from seed_world import phase3f_energy_config as cfg
from seed_world import phase3f_perception as PX
from seed_world.provenance import round_field, sha256_of

#: Identifiers whose presence would mean this module could select or restore weights.
FORBIDDEN_IDENTIFIERS = (
    "load_state_dict", "accept", "reject", "restore", "rollback", "consolidate",
    "Consolidator", "propose", "select_best", "prefer",
)


class CheckpointError(RuntimeError):
    """A checkpoint invariant broke. Always a defect, never a result."""


def assert_passive() -> Dict[str, Any]:
    """Parse this module and assert it contains no accept/reject/restore mechanism."""
    tree = ast.parse(inspect.getsource(sys.modules[__name__]))
    used: set = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            used.add(node.id)
        elif isinstance(node, ast.Attribute):
            used.add(node.attr)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            used.add(node.name)
    hits = sorted(name for name in FORBIDDEN_IDENTIFIERS if name in used)
    if hits:
        raise CheckpointError(
            f"the checkpoint module references {hits}; a passive checkpoint records "
            "development and may never accept, reject, restore, compare or select weights")
    return {"module": __name__, "forbidden_identifiers": list(FORBIDDEN_IDENTIFIERS),
            "referenced": False, "passive": True,
            "checked": "parsed source (identifiers, attributes, definitions)"}


# ---------------------------------------------------------------------------
# Identity.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class EnergyCheckpointIdentity:
    """Everything a revised checkpoint must carry to be usable at all.

    Recorded together on purpose: the protocol, the namespace, the energy contract, the food
    schedule, the credit rule, the condition, the seed and the learned-episode count are one
    fact, and separating them is exactly how a checkpoint gets paired with the wrong design.
    """

    protocol_version: str
    data_namespace: str
    perception_lineage_namespace: str
    energy_contract_sha256: str
    food_schedule_sha256: Optional[str]
    credit_rule: str
    condition: str
    integrator_family: str
    stateless: bool
    belief_dim: int
    world_seed: int
    model_seed: int
    learned_episodes: int
    state_sha256: Dict[str, str]
    pipeline: str
    lineage_id: str
    perception_pipeline_sha256: str
    encoder_param_sha256: str
    experiment_id: str = cfg.EXPERIMENT_ID
    settings_sha256: Optional[str] = None

    def as_record(self) -> Dict[str, Any]:
        return {
            "schema": "phase3f_energy_checkpoint_identity",
            "schema_version": cfg.SCHEMA_CHECKPOINT,
            "experiment_id": self.experiment_id,
            "protocol_version": self.protocol_version,
            "superseded_protocol_versions": list(cfg.SUPERSEDED_PROTOCOL_VERSIONS),
            "data_namespace": self.data_namespace,
            "perception_lineage_namespace": self.perception_lineage_namespace,
            "energy_contract_sha256": self.energy_contract_sha256,
            "food_schedule_sha256": self.food_schedule_sha256,
            "credit_rule": self.credit_rule,
            "condition": self.condition,
            "integrator_family": self.integrator_family,
            "stateless": bool(self.stateless),
            "belief_dim": int(self.belief_dim),
            "world_seed": int(self.world_seed),
            "model_seed": int(self.model_seed),
            "learned_episodes": int(self.learned_episodes),
            "state_sha256": dict(self.state_sha256),
            "pipeline": self.pipeline,
            "lineage_id": self.lineage_id,
            "perception_pipeline_sha256": self.perception_pipeline_sha256,
            "encoder_param_sha256": self.encoder_param_sha256,
            "settings_sha256": self.settings_sha256,
            "passive": True,
            "selects_weights": False,
            "consolidation_decisions": 0,
            "inherits_legacy_weights": False,
        }


def make_identity(agent, *, world_seed: int, model_seed: int, learned_episodes: int,
                  food_schedule_sha256: Optional[str] = None,
                  pipeline: str = PX.SELECTED_PIPELINE) -> EnergyCheckpointIdentity:
    """Bind a live agent to the revised design's identity."""
    from seed_world import phase3f_energy_body as BD

    condition = agent.condition
    if condition in cfg.RETIRED_CONDITIONS:
        raise CheckpointError(
            f"{condition!r} was retired by the 2026-08-17 capacity amendment; no checkpoint "
            f"may be minted under it (superseded by {cfg.RETIRED_CONDITIONS[condition]!r})")
    family = cfg.INTEGRATOR_FAMILY.get(condition)
    if family is None:
        raise CheckpointError(f"{condition!r} has no registered integrator family")
    return EnergyCheckpointIdentity(
        protocol_version=cfg.PROTOCOL_VERSION,
        data_namespace=cfg.DATA_NAMESPACE,
        perception_lineage_namespace=cfg.PERCEPTION_LINEAGE_NAMESPACE,
        energy_contract_sha256=BD.build_energy_manifest()["manifest_sha256"],
        food_schedule_sha256=food_schedule_sha256,
        credit_rule=cfg.CREDIT_ASSIGNMENT_RULE,
        condition=condition, integrator_family=family,
        stateless=cfg.is_stateless(condition), belief_dim=int(agent.belief_dim),
        world_seed=int(world_seed), model_seed=int(model_seed),
        learned_episodes=int(learned_episodes),
        state_sha256=agent.state_hashes(),
        pipeline=PX.check_pipeline(pipeline), lineage_id=PX.lineage_id(pipeline),
        perception_pipeline_sha256=PX.build_pipeline_manifest(pipeline)["manifest_sha256"],
        encoder_param_sha256=PX.COMMITTED_ENCODER_PARAM_SHA256,
        settings_sha256=cfg.settings_sha256())


def assert_usable(identity: Dict[str, Any], *, condition: Optional[str] = None
                  ) -> Dict[str, Any]:
    """Refuse an unusable checkpoint by name, before it can produce a number.

    The rejections, each of them a way a number could look like a result and not be:

    * a **historical hunger-reward checkpoint** under the revised design, or the reverse;
    * a checkpoint carrying a superseded protocol revision or the superseded RNG namespace;
    * a checkpoint whose perceptual lineage does not match the frozen one;
    * a recurrent checkpoint under the stateless condition, or the reverse;
    * a retired zero-parameter control artifact.
    """
    got_protocol = identity.get("protocol_version")
    if got_protocol is None:
        raise CheckpointError(
            "checkpoint carries no protocol version. The revised and historical designs "
            "differ in the episode contract, the teaching signal and the credit rule while "
            "looking identical by shape, so identity is refused rather than assumed.")
    if got_protocol in cfg.SUPERSEDED_PROTOCOL_VERSIONS:
        raise CheckpointError(
            f"checkpoint was minted under the superseded revision {got_protocol!r}; it "
            f"belongs to the historical hunger-reward design and cannot be used under "
            f"{cfg.PROTOCOL_VERSION!r}, whose episodes end in FED or STARVED and whose "
            "credit is full-episode Monte Carlo")
    if got_protocol != cfg.PROTOCOL_VERSION:
        raise CheckpointError(
            f"checkpoint protocol {got_protocol!r} is not {cfg.PROTOCOL_VERSION!r}")

    got_namespace = identity.get("data_namespace")
    if got_namespace != cfg.DATA_NAMESPACE:
        raise CheckpointError(
            f"checkpoint data namespace {got_namespace!r} is not {cfg.DATA_NAMESPACE!r}; it "
            "describes a different physical food schedule")
    if identity.get("credit_rule") != cfg.CREDIT_ASSIGNMENT_RULE:
        raise CheckpointError(
            f"checkpoint credit rule {identity.get('credit_rule')!r} is not "
            f"{cfg.CREDIT_ASSIGNMENT_RULE!r}")
    if identity.get("inherits_legacy_weights"):
        raise CheckpointError(
            "this checkpoint declares inherited legacy weights; the revised design reuses "
            "the architecture and its loss discipline, never trained weights")

    PX.assert_lineage_compatible(identity, what="checkpoint")

    got_condition = identity.get("condition")
    if got_condition in cfg.RETIRED_CONDITIONS:
        raise CheckpointError(
            f"checkpoint carries the retired condition {got_condition!r}, superseded by "
            f"{cfg.RETIRED_CONDITIONS[got_condition]!r}")
    if condition is not None:
        if got_condition != condition:
            raise CheckpointError(
                f"checkpoint condition {got_condition!r} does not match {condition!r}; "
                "cross-condition checkpoint reuse is never valid")
        want_family = cfg.INTEGRATOR_FAMILY.get(condition)
        got_family = identity.get("integrator_family")
        if got_family != want_family:
            raise CheckpointError(
                f"integrator family {got_family!r} cannot be used under a {want_family!r} "
                "condition; the two differ in temporal persistence, which is the one "
                "variable the two-eye contrast isolates")
        if bool(identity.get("stateless")) != cfg.is_stateless(condition):
            raise CheckpointError(
                f"checkpoint stateless={identity.get('stateless')} does not match condition "
                f"{condition!r}")
    return {"usable": True, "protocol_version": got_protocol,
            "data_namespace": got_namespace, "condition": got_condition}


def assert_historical_identity_refused() -> Dict[str, Any]:
    """Executable proof that a historical Phase 3-F checkpoint is refused here.

    Constructed from the historical configuration rather than hand-written, so it stays true
    if the historical module is ever re-read.
    """
    historical = {
        "protocol_version": p3f.PROTOCOL_VERSION,
        "data_namespace": p3f.DATA_NAMESPACE,
        "credit_rule": p3f.CREDIT_ASSIGNMENT_RULE,
        "condition": p3f.CONDITION_HUNGER_TWO_EYE,
        "integrator_family": p3f.INTEGRATOR_FAMILY[p3f.CONDITION_HUNGER_TWO_EYE],
        "stateless": False,
        "pipeline": PX.SELECTED_PIPELINE,
        "lineage_id": PX.lineage_id(),
        "perception_pipeline_sha256": PX.build_pipeline_manifest()["manifest_sha256"],
        "encoder_param_sha256": PX.COMMITTED_ENCODER_PARAM_SHA256,
    }
    try:
        assert_usable(historical, condition=p3f.CONDITION_HUNGER_TWO_EYE)
    except CheckpointError as exc:
        return {"historical_protocol": p3f.PROTOCOL_VERSION, "refused": True,
                "reason": str(exc)}
    raise CheckpointError(                                 # pragma: no cover - defect path
        "a historical hunger-reward checkpoint was accepted under the revised design")


# ---------------------------------------------------------------------------
# The checkpoint itself.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class PassiveCheckpoint:
    """One append-only record of development at a registered learned-episode count."""

    learned_episodes: int
    identity: Dict[str, Any]
    parameter_counts: Dict[str, int]
    credit_summary: Dict[str, Any]
    binary_path: Optional[str] = None
    food_memory: Optional[Dict[str, Any]] = None

    def as_record(self) -> Dict[str, Any]:
        return {"learned_episodes": int(self.learned_episodes),
                "identity": dict(self.identity),
                "parameter_counts": dict(self.parameter_counts),
                "credit_summary": dict(self.credit_summary),
                "food_memory": (None if self.food_memory is None
                                else dict(self.food_memory)),
                "binary_path": self.binary_path,
                "passive": True,
                "evaluated_a_candidate": False,
                "accepted_or_rejected_weights": False,
                "restored_weights": False,
                "auxiliary_episodes_generated": 0}


def is_checkpoint_episode(learned_episodes: int) -> bool:
    """True at exactly the registered learned-episode counts 64, 128, 192 and 256."""
    return int(learned_episodes) in cfg.CHECKPOINT_LEARNED_EPISODES


class CheckpointLog:
    """An append-only log of passive checkpoints for one job.

    Append-only in the strict sense: a later checkpoint never overwrites, invalidates or
    supersedes an earlier one, and there is no method to remove or reorder an entry.
    """

    def __init__(self) -> None:
        self._entries: List[PassiveCheckpoint] = []

    def __len__(self) -> int:
        return len(self._entries)

    @property
    def entries(self) -> List[PassiveCheckpoint]:
        return list(self._entries)

    @property
    def episodes(self) -> List[int]:
        return [e.learned_episodes for e in self._entries]

    def record(self, agent, *, learned_episodes: int, world_seed: int, model_seed: int,
               food_schedule_sha256: Optional[str] = None,
               binary_dir: Optional[str] = None) -> PassiveCheckpoint:
        """Record development after ``learned_episodes``. Reads the agent; never writes it."""
        if not is_checkpoint_episode(learned_episodes):
            raise CheckpointError(
                f"{learned_episodes} is not a registered checkpoint episode; the schedule is "
                f"exactly {cfg.CHECKPOINT_LEARNED_EPISODES}")
        if self._entries and learned_episodes <= self._entries[-1].learned_episodes:
            raise CheckpointError(
                f"checkpoint at {learned_episodes} would not append after "
                f"{self._entries[-1].learned_episodes}; the log is append-only")

        identity = make_identity(agent, world_seed=world_seed, model_seed=model_seed,
                                 learned_episodes=learned_episodes,
                                 food_schedule_sha256=food_schedule_sha256).as_record()
        path = None
        if binary_dir is not None:
            path = _write_binary(agent, binary_dir, learned_episodes)
        entry = PassiveCheckpoint(
            learned_episodes=int(learned_episodes), identity=identity,
            parameter_counts=agent.parameter_counts(),
            credit_summary=agent.credit.summary(), binary_path=path,
            food_memory=agent.food_memory.as_record())
        self._entries.append(entry)
        return entry

    def as_record(self) -> Dict[str, Any]:
        return {
            "schedule": list(cfg.CHECKPOINT_LEARNED_EPISODES),
            "recorded_at": self.episodes,
            "n_checkpoints": len(self._entries),
            "append_only": True,
            "passive": True,
            "consolidation_decisions": 0,
            "consolidation_episodes": cfg.CONSOLIDATION_EPISODES_PER_JOB,
            "weights_ever_selected_restored_or_rejected": False,
            "entries": [e.as_record() for e in self._entries],
        }


def _write_binary(agent, directory: str, learned_episodes: int) -> str:
    """Serialize the three modules' state so a checkpoint can be reloaded and verified.

    Binaries are engineering byproducts and stay out of version control; the identity and the
    state hashes that prove what they contain are what gets committed.

    Note that the *reload* half of that round trip deliberately does not live in this module.
    Loading a state dictionary here — even into a throwaway twin — would put a weight-writing
    call in the file whose whole claim is that it has none, and :func:`assert_passive` fails
    on exactly that. The verifier lives in
    :func:`seed_world.phase3f_energy_run.verify_checkpoint_reload` instead.
    """
    import torch

    os.makedirs(directory, exist_ok=True)
    path = os.path.join(directory, f"checkpoint_ep{int(learned_episodes):04d}.pt")
    torch.save({"integrator": agent.integrator.state_dict(),
                "forward_model": agent.forward_model.state_dict(),
                "value": agent.value.state_dict(),
                # An agent that resumed without its last food encounter would have forgotten
                # something it lived through, so the memory travels with the weights.
                "food_memory": agent.food_memory.state_dict(),
                "condition": agent.condition,
                "protocol_version": cfg.PROTOCOL_VERSION,
                "learned_episodes": int(learned_episodes)}, path)
    return path


def build_checkpoint_manifest() -> Dict[str, Any]:
    """The hashed declaration of what a checkpoint is and is not permitted to do."""
    content = {
        "schema": "phase3f_energy_checkpoint_manifest",
        "schema_version": cfg.SCHEMA_CHECKPOINT,
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "schedule_learned_episodes": list(cfg.CHECKPOINT_LEARNED_EPISODES),
        "passive": cfg.CHECKPOINTS_ARE_PASSIVE,
        "may_select_weights": cfg.CHECKPOINTS_MAY_SELECT_WEIGHTS,
        "may_accept_or_reject": False,
        "may_restore": False,
        "may_compare_candidates": False,
        "append_only": True,
        "auxiliary_episodes_per_checkpoint": 0,
        "consolidation_enabled": cfg.CONSOLIDATION_ENABLED,
        "consolidation_episodes_per_job": cfg.CONSOLIDATION_EPISODES_PER_JOB,
        "identity_binds": [
            "protocol version", "data namespace", "perception lineage namespace",
            "energy contract hash", "food schedule hash", "credit rule", "condition",
            "integrator family", "stateless flag", "belief width", "world seed",
            "model seed", "learned episode count", "module state hashes", "pipeline",
            "lineage id", "perception manifest hash", "encoder checksum",
        ],
        "historical_identity_refused": assert_historical_identity_refused(),
        "passivity_proof": assert_passive(),
        "superseded_mechanism": {
            "name": "stable/plastic accept-reject",
            "status": "retired from the revised formal path; historical code and reports "
                      "preserved and never invoked by the revised runner",
            "historical_consolidation_episodes_per_job": 4096,
            "historical_total_episodes_per_job": 4480,
            "historical_audit_share": round_field(4096 / 4480),
        },
    }
    return {"content": content, "manifest_sha256": sha256_of(content)}


_ = assert_passive()


__all__ = [
    "FORBIDDEN_IDENTIFIERS", "CheckpointError", "assert_passive",
    "EnergyCheckpointIdentity", "make_identity", "assert_usable",
    "assert_historical_identity_refused", "PassiveCheckpoint", "is_checkpoint_episode",
    "CheckpointLog", "build_checkpoint_manifest",
]
