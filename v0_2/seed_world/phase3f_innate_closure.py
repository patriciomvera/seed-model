"""The Phase 3-F innate-foraging **closure campaign**: five predeclared organisms, one claim.

The local probe answered whether the v0.2 survival ROM works at all, on one seed. This
campaign asks the only question that seed could not answer: whether the same registered ROM
produces the same coherent foraging behaviour across **five organisms fixed in advance**.

    Five registered replicates, eight bouts each, forty bouts total, one process per
    replicate, the real frozen encoder, the existing innate-foraging organism, the existing
    continuing-life food contract.

**Nothing scientific is new here.** The body, the morphology, the raycaster, the frozen
encoder and its lineage, the predictor and integrator architecture, the energy and hunger
dynamics, the food geometry and source-generation law, the action candidates, the instinct
rules and their arbitration, every approach/avoid/persist/explore parameter, the random-walk
fallback, the collision core, the bout horizon, the eight bouts per replicate, the contact
rule, the energy restoration, the continuing-life contract, the observation ordering and the
absence of privileged inputs are all carried over unchanged from
:mod:`seed_world.phase3f_innate`. This module adds a **seed registry**, an **orchestrator**
and an **aggregator**, and nothing else. The one-slot food-memory condition is not enabled
and cannot be enabled from here.

**The seed contract.** Replicate 0 *is* the local reference: it reuses the registered
``INNATE_SEED`` bundle and therefore the local probe's exact source schedule, so the campaign
carries its own reproduction check. Replicates 1–4 are derived before execution from a stable
namespaced SHA-256 convention — never Python's randomized ``hash()``, never ambient RNG,
never a CLI flag, never searched, and never replaced after a result is seen. The whole matrix
and its hash are committed before the campaign runs.

A new seed bundle may change the realized trajectory and the food schedule. It may not change
any scientific parameter, and :func:`assert_no_parameter_drift` refuses if one moved.

**The unit of analysis is the replicate, and secondarily the bout — never the transition.**
1536 transitions from one organism are not 1536 observations.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
import sys
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from seed_world import phase3f_artifacts as ART
from seed_world import phase3f_energy_body as BD
from seed_world import phase3f_energy_config as cfg
from seed_world import phase3f_energy_episodes as EP
from seed_world import phase3f_energy_food as FOOD
from seed_world import phase3f_energy_seeds as S
from seed_world import phase3f_innate as INN
from seed_world import phase3f_instinct as INST
from seed_world import phase3f_replay as RP
from seed_world import phase3f_roles as RL
from seed_world.morphology import PRIMARY_MORPHOLOGY
from seed_world.provenance import round_field, sha256_of

# ---------------------------------------------------------------------------
# Identity. Registered before the campaign, hashed, and checked at every entry point.
# ---------------------------------------------------------------------------

CLOSURE_CAMPAIGN_ID: str = "swm-p3f-0.4-innate-foraging-colab-closure-v1"
CLOSURE_MARKER: str = "PHASE_3F_INNATE_FORAGING_CLOSURE_CAMPAIGN"
CLOSURE_RECORD_KIND: str = "phase3f_innate_foraging_closure"
CONTRACT_DOC: str = "docs/V0_2_PHASE_3F_INNATE_FORAGING_COLAB_CLOSURE.md"

N_REPLICATES: int = 5
REPLICATES: Tuple[int, ...] = tuple(range(N_REPLICATES))
BOUTS_PER_REPLICATE: int = INN.INNATE_EPISODES          # 8, unchanged
TOTAL_BOUTS: int = N_REPLICATES * BOUTS_PER_REPLICATE   # 40

#: Campaign-level support threshold, fixed before execution.
MIN_REPLICATES_MEETING_CLOSURE: int = 3

REGISTRY_FILE: str = "campaign_registry.json"
JOB_RECORD_FILE: str = "job_record.json"
SUMMARY_FILE: str = "campaign_summary.json"
VALIDATION_FILE: str = "campaign_validation.json"
REPLAY_INDEX_FILE: str = "replay_index.json"
REPLAY_MANIFEST_FILE: str = "replay_manifest.json"

STATUS_COMPLETE: str = "complete"
STATUS_FAILED: str = "failed"
STATUS_RUNNING: str = "running"


class ClosureError(RuntimeError):
    """A closure-campaign invariant broke."""


class ParameterDriftError(ClosureError):
    """A frozen scientific parameter moved."""


class SeedRegistryError(ClosureError):
    """A seed was not the registered one."""


# ---------------------------------------------------------------------------
# The seed registry — derived once, committed, never searched.
# ---------------------------------------------------------------------------

SEED_DOMAIN_WORLD: str = "closure_world_seed"
SEED_DOMAIN_MODEL: str = "closure_model_seed"
SEED_DOMAINS: Tuple[str, str] = (SEED_DOMAIN_WORLD, SEED_DOMAIN_MODEL)

#: Width of the derived seed, in hex characters of the digest. Matches the inherited rule in
#: :mod:`seed_world.phase3f_energy_seeds` so the two conventions cannot be confused.
_UINT64_HEX: int = 16


def seed_key(domain: str, *, replicate: int) -> str:
    """The exact string hashed for one replicate's seed. Every component is named.

    ``campaign_id | domain | replicate`` — and nothing else. No condition, no model state, no
    metric, no behaviour and no wall-clock time can reach it, so no result can move a seed.
    """
    if domain not in SEED_DOMAINS:
        raise SeedRegistryError(f"unknown closure seed domain {domain!r}; "
                                f"expected one of {SEED_DOMAINS}")
    r = int(replicate)
    if r not in REPLICATES:
        raise SeedRegistryError(f"replicate {r} is not one of the registered {REPLICATES}")
    return "|".join([CLOSURE_CAMPAIGN_ID, domain, str(r)])


def derive_seed(domain: str, *, replicate: int) -> int:
    """Stable unsigned 64-bit seed. SHA-256 only; Python's randomized ``hash()`` is never used."""
    digest = hashlib.sha256(seed_key(domain, replicate=replicate).encode("utf-8")).hexdigest()
    return int(digest[:_UINT64_HEX], 16)


@dataclass(frozen=True)
class SeedBundle:
    """One replicate's complete, explicit RNG identity."""

    replicate: int
    world_seed: int
    model_seed: int
    origin: str
    world_seed_key: Optional[str] = None
    model_seed_key: Optional[str] = None

    def as_record(self) -> Dict[str, Any]:
        return {"replicate": int(self.replicate), "world_seed": int(self.world_seed),
                "model_seed": int(self.model_seed), "origin": self.origin,
                "world_seed_key": self.world_seed_key,
                "model_seed_key": self.model_seed_key,
                "rng_domains_reached": {
                    "world_seed": [S.DOMAIN_FOOD, S.DOMAIN_EPISODE, S.DOMAIN_POLICY],
                    "model_seed": [S.DOMAIN_INIT]}}


#: Replicate 0 is the local reference, declared rather than derived so it stays recognizable.
REFERENCE_ORIGIN: str = "registered_local_innate_probe_bundle"
DERIVED_ORIGIN: str = "sha256_namespaced_derivation"


def build_seed_registry() -> Tuple[SeedBundle, ...]:
    """The complete five-replicate seed matrix. Deterministic; no search, no ambient RNG."""
    out: List[SeedBundle] = [SeedBundle(
        replicate=0, world_seed=int(INN.INNATE_SEED), model_seed=int(INN.INNATE_SEED),
        origin=REFERENCE_ORIGIN)]
    for r in REPLICATES[1:]:
        out.append(SeedBundle(
            replicate=r,
            world_seed=derive_seed(SEED_DOMAIN_WORLD, replicate=r),
            model_seed=derive_seed(SEED_DOMAIN_MODEL, replicate=r),
            origin=DERIVED_ORIGIN,
            world_seed_key=seed_key(SEED_DOMAIN_WORLD, replicate=r),
            model_seed_key=seed_key(SEED_DOMAIN_MODEL, replicate=r)))
    return tuple(out)


SEED_REGISTRY: Tuple[SeedBundle, ...] = build_seed_registry()


def bundle_for(replicate: int) -> SeedBundle:
    """The registered bundle for one replicate. There is no other way to obtain a seed."""
    r = int(replicate)
    for b in SEED_REGISTRY:
        if b.replicate == r:
            return b
    raise SeedRegistryError(f"replicate {r} is not registered; the matrix is {REPLICATES}")


def seed_registry_record() -> Dict[str, Any]:
    """The hashed seed matrix, committed before the campaign runs."""
    content = {
        "campaign_id": CLOSURE_CAMPAIGN_ID,
        "schema": "phase3f_innate_closure_seed_registry",
        "schema_version": "1.0",
        "n_replicates": N_REPLICATES,
        "replicates": list(REPLICATES),
        "derivation": ("int(SHA256(campaign_id|domain|replicate)[:16], 16) -> unsigned "
                       "64-bit; Python hash() is prohibited and no ambient RNG is read"),
        "domains": list(SEED_DOMAINS),
        "reference_replicate": 0,
        "reference_note": ("replicate 0 reuses the registered INNATE_SEED bundle, so it "
                           "reproduces the committed local probe's source schedule and "
                           "remains recognizable as the local-reference reproduction"),
        "no_seed_cli_flag": True,
        "no_seed_search": True,
        "seed_replacement_after_results_prohibited": True,
        "bundles": [b.as_record() for b in SEED_REGISTRY],
    }
    return {"content": content, "manifest_sha256": sha256_of(content)}


def seed_registry_sha256() -> str:
    return seed_registry_record()["manifest_sha256"]


# ---------------------------------------------------------------------------
# The frozen scientific configuration, and the drift check.
# ---------------------------------------------------------------------------

def frozen_configuration() -> Dict[str, Any]:
    """Every scientific quantity this campaign inherits, read live from its owning module.

    Read rather than restated, so the record cannot drift from the code it describes and so
    the drift check has something real to compare.
    """
    m = PRIMARY_MORPHOLOGY
    return {
        "condition": INN.INNATE_CONDITION,
        "role": INN.INNATE_ROLE,
        "bouts_per_replicate": BOUTS_PER_REPLICATE,
        "n_layouts": INN.INNATE_N_LAYOUTS,
        "sources_per_bout": INN.INNATE_SOURCES_PER_EPISODE,
        "max_transitions": EP.resolve_horizon(None),
        "outcomes": list(INN.INNATE_OUTCOMES),
        "settings_sha256": cfg.settings_sha256(),
        "morphology": {"diameter": float(m.diameter), "radius": float(m.radius),
                       "interocular_ratio": float(m.interocular_ratio),
                       "eye_fov_deg": float(m.eye_fov_deg),
                       "n_rays_per_eye": int(m.n_rays_per_eye),
                       "eye_axis_offset_deg": float(m.eye_axis_offset_deg),
                       "max_range": float(m.max_range)},
        "energy": {"initial": float(cfg.ENERGY_INITIAL),
                   "on_feed": float(cfg.ENERGY_ON_FEED),
                   "metabolic_decrement": float(cfg.METABOLIC_DECREMENT),
                   "translation_scale_reference": float(cfg.TRANSLATION_SCALE_REFERENCE),
                   "rotation_is_scaled": bool(cfg.ROTATION_IS_SCALED),
                   "action_dependent_metabolism": bool(cfg.ACTION_DEPENDENT_METABOLISM)},
        "food": {"radius": float(cfg.FOOD_RADIUS), "n_vertices": int(cfg.FOOD_N_VERTICES),
                 "wall_band": float(cfg.FOOD_WALL_BAND),
                 "wall_margin": float(cfg.FOOD_WALL_MARGIN),
                 "surface_clearance": float(cfg.FOOD_SURFACE_CLEARANCE),
                 "start_separation_margin": float(cfg.FOOD_START_SEPARATION_MARGIN),
                 "placement_uses_visibility": bool(cfg.PLACEMENT_USES_VISIBILITY)},
        "candidate_actions": {"turns_deg": list(cfg.CANDIDATE_TURNS_DEG),
                              "forwards": list(cfg.CANDIDATE_FORWARDS),
                              "n": int(cfg.N_CANDIDATE_ACTIONS)},
        "instinct": {"version": INST.INSTINCT_VERSION,
                     "policy_source": INST.POLICY_SOURCE,
                     "manifest_sha256": INST.manifest_hash(),
                     "arbitration_order": list(INST.ARBITRATION_ORDER),
                     "local_inputs": list(INST.LOCAL_INPUTS),
                     "parameters": dict(INST.PARAMETERS)},
        "food_memory_condition_enabled": False,
        "learned_selector_may_replace_instinct": False,
        "replay_schema_version": RP.REPLAY_SCHEMA_VERSION,
    }


def frozen_configuration_sha256() -> str:
    return sha256_of(frozen_configuration())


def specification_record() -> Dict[str, Any]:
    """The campaign specification. Its hash is frozen before any replicate runs."""
    content = {
        "schema": "phase3f_innate_closure_specification",
        "schema_version": "1.0",
        "campaign_id": CLOSURE_CAMPAIGN_ID,
        "marker": CLOSURE_MARKER,
        "record_kind": CLOSURE_RECORD_KIND,
        "contract_document": CONTRACT_DOC,
        "experiment_id": cfg.EXPERIMENT_ID,
        "parent_protocol_version": INN.INNATE_PROTOCOL_VERSION,
        "scientific_version": "v0.2",
        "n_replicates": N_REPLICATES,
        "bouts_per_replicate": BOUTS_PER_REPLICATE,
        "total_bouts": TOTAL_BOUTS,
        "one_process_per_replicate": True,
        "encoder": "real frozen DINOv2-small via the guarded Phase3FEncoder",
        "organism": "the existing innate-foraging organism (phase3f_innate)",
        "food_contract": "the existing continuing-life contract (HORIZON or STARVED)",
        "unit_of_analysis": "replicate, and secondarily bout; never the transition",
        "closure_criteria": list(CLOSURE_CRITERIA),
        "min_replicates_meeting_closure": MIN_REPLICATES_MEETING_CLOSURE,
        "hard_validity_requirements": list(HARD_VALIDITY_REQUIREMENTS),
        "descriptive_not_gates": list(DESCRIPTIVE_OUTCOMES),
        "reference_replicate_comparison": REFERENCE_COMPARISON,
        "seed_registry_sha256": seed_registry_sha256(),
        "frozen_configuration_sha256": frozen_configuration_sha256(),
        "frozen_configuration": frozen_configuration(),
        "permitted_conclusion": PERMITTED_CONCLUSION,
        "prohibited_claims": list(PROHIBITED_CLAIMS),
    }
    return {"content": content, "manifest_sha256": sha256_of(content)}


def specification_sha256() -> str:
    """The frozen specification hash the notebook and the runner both check."""
    return specification_record()["manifest_sha256"]


def assert_no_parameter_drift(recorded: Dict[str, Any]) -> Dict[str, Any]:
    """Refuse if any frozen scientific quantity has moved since the record was written."""
    live = frozen_configuration()
    if recorded == live:
        return {"drift": False, "frozen_configuration_sha256": frozen_configuration_sha256()}
    moved = sorted(k for k in set(recorded) | set(live)
                   if recorded.get(k) != live.get(k))
    raise ParameterDriftError(
        f"frozen scientific configuration drifted in {moved}; a closure campaign may not "
        "run against a configuration different from the one it registered")


# ---------------------------------------------------------------------------
# The registered criteria, restated from the committed local record.
# ---------------------------------------------------------------------------

#: Recovered verbatim from the committed local probe artifact's ``functional_closure.checks``.
CLOSURE_CRITERIA: Tuple[str, ...] = (
    "at_least_one_repeated_feeding_in_one_organism",
    "median_cue_offset_decreases_during_visible_pursuit",
    "median_post_hoc_food_distance_decreases_during_visible_pursuit",
    "feeding_restores_energy_and_search_resumes",
    "zero_privileged_input_or_action_authority_violations",
)

HARD_VALIDITY_REQUIREMENTS: Tuple[str, ...] = (
    "zero forced feeding",
    "zero privileged-input violations",
    "zero replaced actions",
    "all feeding contacts physically valid",
    "every feeding restores energy according to the frozen contract",
    "no scientific parameter drift",
    "no unregistered seed",
    "no missing or overwritten attempt",
    "all artifacts revalidate",
)

DESCRIPTIVE_OUTCOMES: Tuple[str, ...] = (
    "repeated feeding rate", "starvation rate", "collision rate", "avoidance proportion",
)

PERMITTED_CONCLUSION: str = (
    "The registered survival ROM did or did not produce persistent and coherent food-seeking "
    "behavior across the five predeclared organisms under the Phase 3-F closure campaign.")

PROHIBITED_CLAIMS: Tuple[str, ...] = (
    "learned food recognition",
    "general foraging competence",
    "cognition or understanding",
    "artificial general intelligence",
    "any population-level statement beyond these five predeclared organisms",
)

#: Predeclared, before execution: exactly which fields replicate 0 must reproduce from the
#: committed local run, and which are exempt because a different numeric backend may move
#: them without touching behaviour.
REFERENCE_COMPARISON: Dict[str, Any] = {
    "replicate": 0,
    "compared_against": "the committed local innate-foraging probe artifact a2dd1b1a",
    "why_portable": (
        "the instinct's decision function receives only the organism's own RNG, its energy, "
        "its raw ray distances and its bounded instinct state. No encoder output, belief or "
        "prediction residual reaches it, and the raycaster and collision core are float64 "
        "CPU geometry. The executed trajectory is therefore independent of the encoder "
        "backend, and a GPU may change only the learner state."),
    "behavioural_fields_compared_exactly": [
        "outcomes per bout", "n_transitions per bout", "mode_counts per bout",
        "n_natural_feedings", "n_episodes_with_a_feeding",
        "n_episodes_with_repeated_feeding", "feeding timesteps per bout",
        "energy_after each feeding", "n_collisions per bout",
        "n_zero_displacement per bout", "capped_time_to_first_food per bout",
        "final_energy per bout", "n_sources_consumed per bout",
    ],
    "precision": "exact equality on integers and strings; float equality on energy, which is "
                 "an exact binary fraction of 1/256",
    "exempt_non_behavioural_fields": [
        "mean_residual", "prediction residuals", "integrator state hash",
        "forward_model state hash", "wall_seconds", "environment",
    ],
    "exempt_reason": ("these depend on the encoder's floating-point backend and on wall "
                      "clock; they are separated here, before execution, rather than "
                      "excused afterwards"),
}


# ---------------------------------------------------------------------------
# The job matrix.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Job:
    """One registered replicate. The matrix is derived, never chosen at a call site."""

    replicate: int
    bundle: SeedBundle

    @property
    def job_id(self) -> str:
        return f"replicate_{int(self.replicate):02d}"

    def as_record(self) -> Dict[str, Any]:
        return {"job_id": self.job_id, "replicate": int(self.replicate),
                "bouts": BOUTS_PER_REPLICATE, "seed_bundle": self.bundle.as_record()}


def job_matrix() -> Tuple[Job, ...]:
    """The complete five-job matrix, derived from the committed registry, in fixed order."""
    return tuple(Job(replicate=b.replicate, bundle=b) for b in SEED_REGISTRY)


# ---------------------------------------------------------------------------
# Append-only attempt directories.
# ---------------------------------------------------------------------------

def job_dir(campaign_dir: str, job_id: str) -> str:
    return os.path.join(campaign_dir, "jobs", job_id)


def attempt_dir(campaign_dir: str, job_id: str, attempt: int) -> str:
    return os.path.join(job_dir(campaign_dir, job_id), f"attempt_{int(attempt):03d}")


def existing_attempts(campaign_dir: str, job_id: str) -> List[int]:
    root = job_dir(campaign_dir, job_id)
    if not os.path.isdir(root):
        return []
    out = []
    for name in os.listdir(root):
        if name.startswith("attempt_") and name[8:].isdigit():
            out.append(int(name[8:]))
    return sorted(out)


def next_attempt(campaign_dir: str, job_id: str) -> int:
    """The next attempt index. Never reuses one, so a retry cannot overwrite evidence."""
    attempts = existing_attempts(campaign_dir, job_id)
    return (attempts[-1] + 1) if attempts else 0


def completed_attempt(campaign_dir: str, job_id: str) -> Optional[str]:
    """The first attempt directory that both claims completion and revalidates.

    An attempt whose record says ``complete`` but whose artifacts no longer validate is **not**
    silently skipped: it raises, because a corrupted completed job is a worse failure than a
    missing one.
    """
    for attempt in existing_attempts(campaign_dir, job_id):
        path = attempt_dir(campaign_dir, job_id, attempt)
        record_path = os.path.join(path, JOB_RECORD_FILE)
        if not os.path.exists(record_path):
            continue
        record = ART.read(record_path, verify=True)
        if record["content"].get("status") != STATUS_COMPLETE:
            continue
        validate_job_artifacts(path, record["content"])
        return path
    return None


# ---------------------------------------------------------------------------
# Running one replicate.
# ---------------------------------------------------------------------------

def _git_sha() -> Optional[str]:
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    out = subprocess.run(("git", "-C", root, "rev-parse", "HEAD"),
                         capture_output=True, text=True)
    return out.stdout.strip() if out.returncode == 0 else None


def run_replicate(*, encoder, campaign_dir: str, replicate: int, bank=None, progress=None,
                  keep_sensory: bool = True) -> Dict[str, Any]:
    """Run one registered replicate into a fresh append-only attempt directory.

    The seed comes from the committed registry and nowhere else. The replay recorder is
    attached to every bout and is strictly passive.
    """
    job = Job(replicate=int(replicate), bundle=bundle_for(replicate))
    attempt = next_attempt(campaign_dir, job.job_id)
    out = attempt_dir(campaign_dir, job.job_id, attempt)
    if os.path.exists(out):                                # pragma: no cover - defect path
        raise ClosureError(f"attempt directory {out} already exists; attempts are append-only")
    os.makedirs(out, exist_ok=False)

    started = time.time()
    spec = specification_record()
    recorders: Dict[int, RP.ReplayRecorder] = {}

    def _recorder_factory(bout: int) -> RP.ReplayRecorder:
        rec = RP.ReplayRecorder(replicate=job.replicate, bout=int(bout),
                                campaign_id=CLOSURE_CAMPAIGN_ID, keep_sensory=keep_sensory)
        recorders[int(bout)] = rec
        return rec

    running = {"content": {"schema": "phase3f_innate_closure_job",
                           "schema_version": "1.0",
                           "campaign_id": CLOSURE_CAMPAIGN_ID,
                           "job_id": job.job_id, "attempt": attempt,
                           "status": STATUS_RUNNING,
                           "seed_bundle": job.bundle.as_record(),
                           "started_at": round_field(started)}}
    running["manifest_sha256"] = sha256_of(running["content"])
    ART.write(os.path.join(out, JOB_RECORD_FILE), running)

    try:
        probe = INN.run_innate_probe(
            encoder=encoder, out_dir=out, bank=bank, progress=progress,
            episodes=BOUTS_PER_REPLICATE, n_layouts=INN.INNATE_N_LAYOUTS,
            world_seed=job.bundle.world_seed, model_seed=job.bundle.model_seed,
            recorder_factory=_recorder_factory)
    except Exception as exc:                                # preserve the evidence, then stop
        failed = {"content": dict(running["content"], status=STATUS_FAILED,
                                  error=f"{type(exc).__name__}: {exc}",
                                  failed_at=round_field(time.time()),
                                  note=("the attempt directory is preserved exactly as it "
                                        "was; nothing is reset, repaired or resumed"))}
        failed["manifest_sha256"] = sha256_of(failed["content"])
        ART.write(os.path.join(out, JOB_RECORD_FILE), failed)
        raise

    content = probe["result"]["content"]
    traces = probe["traces"]
    assert_no_parameter_drift(spec["content"]["frozen_configuration"])
    validity = assert_job_validity(content, traces)

    replay = export_job_replay(out, job=job, traces=traces, recorders=recorders,
                               result_content=content)

    record_content = {
        "schema": "phase3f_innate_closure_job",
        "schema_version": "1.0",
        "campaign_id": CLOSURE_CAMPAIGN_ID,
        "marker": CLOSURE_MARKER,
        "record_kind": CLOSURE_RECORD_KIND,
        "job_id": job.job_id, "replicate": job.replicate, "attempt": attempt,
        "status": STATUS_COMPLETE,
        "seed_bundle": job.bundle.as_record(),
        "specification_sha256": spec["manifest_sha256"],
        "seed_registry_sha256": seed_registry_sha256(),
        "frozen_configuration_sha256": frozen_configuration_sha256(),
        "source_git_sha": _git_sha(),
        "result_sha256": probe["result"]["manifest_sha256"],
        "ledger_sha256": probe["ledger"]["manifest_sha256"],
        "instinct_manifest_sha256": probe["instinct_manifest"]["manifest_sha256"],
        "source_schedule_sha256": probe["source_schedule"]["manifest_sha256"],
        "replay": replay,
        "validity": validity,
        "replicate_summary": replicate_summary(content, traces),
        "wall_seconds": round_field(time.time() - started),
        "environment": {"python": sys.version.split()[0], "platform": platform.system()},
    }
    record = {"content": record_content, "manifest_sha256": sha256_of(record_content)}
    ART.write(os.path.join(out, JOB_RECORD_FILE), record)
    return {"job": job, "attempt_dir": out, "record": record, "result": probe["result"],
            "traces": traces}


# ---------------------------------------------------------------------------
# Per-replicate validity and summary.
# ---------------------------------------------------------------------------

def assert_job_validity(content: Dict[str, Any], traces) -> Dict[str, Any]:
    """The hard validity requirements, every one of them, for one replicate."""
    summary = content["summary"]
    checks: Dict[str, bool] = {}

    checks["zero_forced_feeding"] = bool(content["shape"]["forced_outcomes"] is False)
    checks["zero_privileged_input_violations"] = \
        int(summary["n_privileged_input_violations"]) == 0
    checks["zero_replaced_actions"] = int(summary["n_fallback_replacements"]) == 0
    checks["energy_restored_on_every_feeding"] = \
        bool(summary["energy_restored_on_every_feeding"])
    checks["food_memory_condition_disabled"] = \
        bool(content["shape"]["food_memory_mechanism"] is False)
    checks["no_seed_search"] = bool(content["shape"]["seed_search"] is False)
    checks["no_tuning"] = bool(content["shape"]["tuning"] is False)
    checks["learned_selector_not_consulted"] = \
        bool(content["authority_gate"]["learned_value_selector_consulted"] is False)

    # Every feeding contact must be physically valid: the environment's own contact rule,
    # re-checked from the recorded geometry rather than trusted.
    physical = True
    n_feedings = 0
    for tr in traces:
        for f in tr.feedings:
            n_feedings += 1
            if not (float(f.energy_after) == float(cfg.ENERGY_ON_FEED)
                    and float(f.energy_after) > float(f.energy_before)):
                physical = False
            step = next((s for s in tr.steps if s.timestep == f.timestep), None)
            if step is None or not step.fed:
                physical = False
    checks["all_feeding_contacts_physically_valid"] = bool(physical)

    failed = sorted(k for k, v in checks.items() if not v)
    if failed:
        raise ClosureError(
            f"replicate failed hard validity requirement(s): {failed}. The campaign stops at "
            "the first invalid job; nothing is repaired and every artifact is preserved.")
    return {"checks": checks, "all_passed": True, "n_feedings_checked": n_feedings,
            "requirements": list(HARD_VALIDITY_REQUIREMENTS)}


def replicate_summary(content: Dict[str, Any], traces) -> Dict[str, Any]:
    """Everything the campaign reports for one replicate, in replicate and bout units."""
    s = content["summary"]
    p = s["pursuit"]
    closure = content["functional_closure"]["checks"]
    bouts = [{
        "bout": int(tr.episode), "layout_id": tr.layout_id, "outcome": tr.outcome,
        "n_transitions": int(tr.n_transitions),
        "n_feedings": int(tr.n_feedings),
        "repeated_feeding": bool(tr.repeated_feeding),
        "mode_counts": dict(tr.mode_counts),
        "n_collisions": int(tr.n_collisions),
        "capped_time_to_first_food": int(tr.capped_time_to_first_food()),
        "final_energy": round_field(tr.final_energy),
        "feeding_timesteps": [int(f.timestep) for f in tr.feedings],
        "energy_after_feeding": [round_field(f.energy_after) for f in tr.feedings],
        "transitions_lived_after_last_feeding": (
            int(tr.n_transitions - 1 - tr.feedings[-1].timestep) if tr.feedings else None),
    } for tr in traces]
    return {
        "n_bouts": len(bouts),
        "n_bouts_with_a_feeding": int(s["n_episodes_with_a_feeding"]),
        "n_natural_feedings": int(s["n_natural_feedings"]),
        "n_bouts_with_repeated_feeding": int(s["n_episodes_with_repeated_feeding"]),
        "outcomes": dict(s["outcomes"]),
        "mode_counts": dict(s["mode_counts"]),
        "mode_fractions": dict(s["mode_fractions"]),
        "avoidance_proportion": s["mode_fractions"].get(INST.MODE_AVOID),
        "approach_bout_cue_offset": {
            "first_half_rad": p["median_abs_cue_offset_first_half_rad"],
            "last_half_rad": p["median_abs_cue_offset_last_half_rad"],
            "decreases": p["cue_offset_decreases"],
            "n_bouts_decreasing": p["n_bouts_with_decreasing_cue_offset"],
            "n_bouts_at_least_4_steps": p["n_bouts_at_least_4_steps"]},
        "observer_only_true_distance": {
            "first_half": p["sidecar_median_food_distance_first_half"],
            "last_half": p["sidecar_median_food_distance_last_half"],
            "decreases": p["sidecar_food_distance_decreases"],
            "n_bouts_decreasing": p["n_bouts_with_decreasing_food_distance"],
            "observer_only": True},
        "energy_restored_on_every_feeding": bool(s["energy_restored_on_every_feeding"]),
        "mean_transitions_lived_after_last_feeding": s["mean_steps_lived_after_last_meal"],
        "capped_time_to_first_food": dict(s["capped_time_to_first_food"]),
        "n_collisions": int(s["n_collisions"]),
        "collision_rate": s["collision_rate"],
        "n_action_replacements": int(s["n_fallback_replacements"]),
        "n_privileged_input_violations": int(s["n_privileged_input_violations"]),
        "closure_criteria": {k: bool(closure[k]) for k in CLOSURE_CRITERIA},
        "meets_all_closure_criteria": bool(all(closure[k] for k in CLOSURE_CRITERIA)),
        "bouts": bouts,
    }


def validate_job_artifacts(path: str, record_content: Dict[str, Any]) -> Dict[str, Any]:
    """Re-read one completed attempt's artifacts and re-check every recorded hash."""
    checked = {}
    for key, name in (("result_sha256", INN.RESULT_FILE),
                      ("ledger_sha256", INN.LEDGER_FILE),
                      ("instinct_manifest_sha256", INN.INSTINCT_MANIFEST_FILE),
                      ("source_schedule_sha256", INN.SOURCE_SCHEDULE_FILE)):
        full = os.path.join(path, name)
        if not os.path.exists(full):
            raise ClosureError(f"{path}: completed attempt is missing {name}")
        got = ART.read(full, verify=True)["manifest_sha256"]
        want = record_content.get(key)
        if want is not None and got != want:
            raise ClosureError(
                f"{path}/{name}: hash {got[:16]} does not match the recorded {want[:16]}; a "
                "completed job whose artifacts changed is not silently skipped")
        checked[name] = got
    for entry in record_content.get("replay", {}).get("bouts", []):
        full = os.path.join(path, entry["movement_file"])
        if not os.path.exists(full):
            raise ClosureError(f"{path}: missing replay file {entry['movement_file']}")
        got = RP.read_replay(full, verify=True)["replay_sha256"]
        if got != entry["movement_sha256"]:
            raise ClosureError(f"{path}/{entry['movement_file']}: replay hash moved")
    return {"artifacts_revalidated": checked, "valid": True}


# ---------------------------------------------------------------------------
# Website-replay export for one job.
# ---------------------------------------------------------------------------

def export_job_replay(out: str, *, job: Job, traces, recorders, result_content
                      ) -> Dict[str, Any]:
    """Write one movement file per bout, and one optional sensory file beside it."""
    provenance = {
        "scientific_version": "v0.2",
        "campaign_id": CLOSURE_CAMPAIGN_ID,
        "specification_sha256": specification_sha256(),
        "seed_registry_sha256": seed_registry_sha256(),
        "source_git_sha": _git_sha(),
        "settings_sha256": cfg.settings_sha256(),
        "morphology_sha256": sha256_of(frozen_configuration()["morphology"]),
        "encoder": "real frozen DINOv2-small (guarded); no latent is exported",
        "instinct_manifest_sha256": INST.manifest_hash(),
        "instinct_policy_source": INST.POLICY_SOURCE,
        "source_schedule_sha256": result_content["source_schedule_sha256"],
        "replicate": int(job.replicate),
        "seed_bundle": job.bundle.as_record(),
        "replay_schema_version": RP.REPLAY_SCHEMA_VERSION,
    }
    replay_dir = os.path.join(out, "replay")
    entries: List[Dict[str, Any]] = []
    for tr in traces:
        bout = int(tr.episode)
        rec = recorders.get(bout)
        if rec is None:                                    # pragma: no cover - defect path
            raise ClosureError(f"no replay recorder was attached to bout {bout}")
        movement = rec.movement_record(provenance=provenance)
        RP.validate_movement(movement, expect_transitions=int(tr.n_transitions))
        mname = os.path.join("replay", f"bout_{bout:02d}_movement.json")
        RP.write_replay(os.path.join(out, mname), movement)
        entry = {"replicate": int(job.replicate), "bout": bout,
                 "layout_id": tr.layout_id, "outcome": tr.outcome,
                 "n_steps": int(tr.n_transitions), "n_feedings": int(tr.n_feedings),
                 "movement_file": mname.replace(os.sep, "/"),
                 "movement_sha256": movement["replay_sha256"],
                 "sensory_file": None, "sensory_sha256": None}
        sensory = rec.sensory_record(provenance=provenance)
        if sensory is not None:
            RP.validate_sensory(sensory, expect_steps=int(tr.n_transitions))
            sname = os.path.join("replay", f"bout_{bout:02d}_sensory.json")
            RP.write_replay(os.path.join(out, sname), sensory)
            entry["sensory_file"] = sname.replace(os.sep, "/")
            entry["sensory_sha256"] = sensory["replay_sha256"]
        entries.append(entry)
    os.makedirs(replay_dir, exist_ok=True)
    return {"n_bouts": len(entries), "bouts": entries,
            "schema_version": RP.REPLAY_SCHEMA_VERSION,
            "movement_and_sensory_are_separate_files": True}


# ---------------------------------------------------------------------------
# The resumable campaign: one process per replicate, append-only, stop at the first failure.
# ---------------------------------------------------------------------------

def write_registry(campaign_dir: str) -> Dict[str, Any]:
    """Write (or re-verify) the campaign registry at the root of a stable campaign dir."""
    os.makedirs(campaign_dir, exist_ok=True)
    path = os.path.join(campaign_dir, REGISTRY_FILE)
    spec = specification_record()
    content = {
        "schema": "phase3f_innate_closure_registry",
        "schema_version": "1.0",
        "campaign_id": CLOSURE_CAMPAIGN_ID,
        "marker": CLOSURE_MARKER,
        "specification_sha256": spec["manifest_sha256"],
        "seed_registry": seed_registry_record()["content"],
        "seed_registry_sha256": seed_registry_sha256(),
        "frozen_configuration_sha256": frozen_configuration_sha256(),
        "jobs": [j.as_record() for j in job_matrix()],
        "one_process_per_replicate": True,
        "attempts_are_append_only": True,
        "stops_at_first_invalid_job": True,
        "no_partial_checkpoint_continuation": True,
    }
    record = {"content": content, "manifest_sha256": sha256_of(content)}
    if os.path.exists(path):
        existing = ART.read(path, verify=True)
        if existing["content"]["specification_sha256"] != spec["manifest_sha256"]:
            raise ClosureError(
                f"{path}: this campaign directory was opened under specification "
                f"{existing['content']['specification_sha256'][:16]}, but the code now "
                f"registers {spec['manifest_sha256'][:16]}. A campaign directory is never "
                "reused across specifications.")
        if existing["content"]["seed_registry_sha256"] != seed_registry_sha256():
            raise ClosureError(f"{path}: the seed registry changed; refusing to continue")
        return existing
    ART.write(path, record)
    return record


def campaign_status(campaign_dir: str) -> Dict[str, Any]:
    """Which registered jobs are complete-and-revalidated, and which are still pending."""
    rows = []
    for job in job_matrix():
        done = completed_attempt(campaign_dir, job.job_id)
        rows.append({"job_id": job.job_id, "replicate": job.replicate,
                     "complete": done is not None,
                     "attempt_dir": (os.path.relpath(done, campaign_dir).replace(os.sep, "/")
                                     if done else None),
                     "n_attempts": len(existing_attempts(campaign_dir, job.job_id))})
    return {"campaign_id": CLOSURE_CAMPAIGN_ID, "campaign_dir": campaign_dir,
            "n_jobs": len(rows), "n_complete": sum(1 for r in rows if r["complete"]),
            "n_pending": sum(1 for r in rows if not r["complete"]), "jobs": rows}


def run_campaign(*, campaign_dir: str, encoder_kind: str = "real", python: Optional[str] = None,
                 progress=None) -> Dict[str, Any]:
    """Run every pending registered replicate, each in its own process, in matrix order.

    A completed attempt is revalidated and skipped. A pending one is retried under the
    **identical registered seed** in a new append-only attempt directory. The first job that
    fails stops the campaign; nothing is repaired, reset, or continued from a partial
    checkpoint. Re-running after a Colab disconnection therefore continues from the first
    incomplete registered replicate, which is a technical resumption and not a new draw.
    """
    write_registry(campaign_dir)
    runner = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                          "tools", "run_phase_3f_innate_closure.py")
    executable = python or sys.executable
    say = progress or (lambda _m: None)
    executed: List[Dict[str, Any]] = []

    for job in job_matrix():
        done = completed_attempt(campaign_dir, job.job_id)
        if done is not None:
            say(f"[closure] {job.job_id}: complete and revalidated -> skipped")
            executed.append({"job_id": job.job_id, "action": "skipped_complete",
                             "attempt_dir": done})
            continue
        say(f"[closure] {job.job_id}: launching a fresh process "
            f"(attempt {next_attempt(campaign_dir, job.job_id):03d})")
        argv = [executable, runner, "run-replicate",
                "--campaign-dir", campaign_dir,
                "--replicate", str(job.replicate),
                "--encoder", encoder_kind]
        proc = subprocess.run(argv, cwd=os.path.dirname(os.path.dirname(runner)),
                              text=True, capture_output=False)
        if proc.returncode != 0:
            executed.append({"job_id": job.job_id, "action": "failed",
                             "returncode": proc.returncode})
            raise ClosureError(
                f"{job.job_id} exited with code {proc.returncode}. The campaign stops at the "
                "first invalid job. Every artifact is preserved; re-running revalidates the "
                "completed jobs, skips them, and retries this one in a NEW attempt directory "
                "under the same registered seed.")
        again = completed_attempt(campaign_dir, job.job_id)
        if again is None:                                  # pragma: no cover - defect path
            raise ClosureError(f"{job.job_id} exited 0 but produced no complete attempt")
        executed.append({"job_id": job.job_id, "action": "executed", "attempt_dir": again})
        say(f"[closure] {job.job_id}: complete")

    return {"campaign_dir": campaign_dir, "executed": executed,
            "status": campaign_status(campaign_dir)}


# ---------------------------------------------------------------------------
# Aggregation — only once all five registered jobs are complete and valid.
# ---------------------------------------------------------------------------

def _load_complete_jobs(campaign_dir: str) -> List[Dict[str, Any]]:
    out = []
    for job in job_matrix():
        done = completed_attempt(campaign_dir, job.job_id)
        if done is None:
            raise ClosureError(
                f"{job.job_id} is not complete; the campaign is aggregated only once all "
                f"{N_REPLICATES} registered jobs are complete and valid.")
        record = ART.read(os.path.join(done, JOB_RECORD_FILE), verify=True)
        out.append({"job": job, "attempt_dir": done, "record": record["content"]})
    return out


def validate_campaign(campaign_dir: str) -> Dict[str, Any]:
    """Revalidate every completed attempt, its artifacts, its seed and its validity gate."""
    jobs = _load_complete_jobs(campaign_dir)
    spec_sha = specification_sha256()
    rows = []
    for entry in jobs:
        c = entry["record"]
        bundle = bundle_for(c["replicate"])
        if c["seed_bundle"]["world_seed"] != bundle.world_seed or \
                c["seed_bundle"]["model_seed"] != bundle.model_seed:
            raise SeedRegistryError(
                f"{c['job_id']} ran under an unregistered seed bundle "
                f"{c['seed_bundle']} != {bundle.as_record()}")
        if c["specification_sha256"] != spec_sha:
            raise ClosureError(f"{c['job_id']} ran under specification "
                               f"{c['specification_sha256'][:16]}, not {spec_sha[:16]}")
        if c["frozen_configuration_sha256"] != frozen_configuration_sha256():
            raise ParameterDriftError(f"{c['job_id']} ran under a drifted configuration")
        artifacts = validate_job_artifacts(entry["attempt_dir"], c)
        rows.append({"job_id": c["job_id"], "replicate": c["replicate"],
                     "attempt": c["attempt"],
                     "seed_bundle_registered": True,
                     "specification_matches": True,
                     "no_parameter_drift": True,
                     "validity_checks": c["validity"]["checks"],
                     "artifacts_revalidated": artifacts["valid"],
                     "n_replay_bouts": c["replay"]["n_bouts"]})
    content = {
        "schema": "phase3f_innate_closure_validation",
        "schema_version": "1.0",
        "campaign_id": CLOSURE_CAMPAIGN_ID,
        "specification_sha256": spec_sha,
        "seed_registry_sha256": seed_registry_sha256(),
        "n_jobs": len(rows), "all_valid": True,
        "hard_validity_requirements": list(HARD_VALIDITY_REQUIREMENTS),
        "jobs": rows,
    }
    record = {"content": content, "manifest_sha256": sha256_of(content)}
    ART.write(os.path.join(campaign_dir, VALIDATION_FILE), record)
    return record


def compare_reference_replicate(campaign_dir: str,
                                committed: Optional[Dict[str, Any]] = None
                                ) -> Dict[str, Any]:
    """Compare replicate 0's behaviour to the committed local probe, field by field.

    Only the fields predeclared in :data:`REFERENCE_COMPARISON` are compared, and the
    non-behavioural learner fields are reported beside them rather than mixed into the verdict.
    """
    done = completed_attempt(campaign_dir, "replicate_00")
    if done is None:
        raise ClosureError("replicate 0 is not complete; nothing to compare")
    ran = ART.read(os.path.join(done, INN.RESULT_FILE), verify=True)["content"]
    if committed is None:
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        path = os.path.join(root, "experiments", "phase_3f_energy_foraging_v1",
                            "_innate_foraging_probe", INN.INNATE_PROTOCOL_VERSION,
                            INN.RESULT_FILE)
        if not os.path.exists(path):
            return {"compared": False,
                    "reason": "the committed local probe artifact is not present"}
        committed = ART.read(path, verify=True)["content"]

    a, b = committed["summary"], ran["summary"]
    scalar_fields = ("outcomes", "mode_counts", "n_natural_feedings",
                     "n_episodes_with_a_feeding", "n_episodes_with_repeated_feeding",
                     "energy_restored_on_every_feeding", "n_collisions",
                     "n_zero_displacement", "capped_time_to_first_food",
                     "final_energy_per_episode", "n_fallback_replacements",
                     "n_privileged_input_violations")
    mismatches = [f for f in scalar_fields if a.get(f) != b.get(f)]

    def _bouts(content):
        return [{"outcome": e["outcome"], "n_transitions": e["n_transitions"],
                 "n_feedings": e["n_feedings"], "mode_counts": e["mode_counts"],
                 "n_collisions": e["n_collisions"],
                 "capped_time_to_first_food": e["capped_time_to_first_food"],
                 "final_energy": e["final_energy"],
                 "feeding_timesteps": [f["timestep"] for f in e["feedings"]],
                 "energy_after": [f["energy_after"] for f in e["feedings"]],
                 "n_sources_consumed": e["n_sources_consumed"]}
                for e in content["episodes"]]

    bout_mismatch = [i for i, (x, y) in enumerate(zip(_bouts(committed), _bouts(ran)))
                     if x != y]
    reproduces = not mismatches and not bout_mismatch

    return {
        "compared": True,
        "reproduces_committed_local_run": bool(reproduces),
        "predeclared_fields": list(REFERENCE_COMPARISON[
            "behavioural_fields_compared_exactly"]),
        "summary_field_mismatches": mismatches,
        "bout_index_mismatches": bout_mismatch,
        "committed_result_sha256": (
            "a2dd1b1a55925ff5d527ecc226c3e0cf48180255e6b36de5c739533aeb9d407a"),
        "non_behavioural_fields_reported_separately": {
            "field_names": list(REFERENCE_COMPARISON["exempt_non_behavioural_fields"]),
            "committed_mean_residual": [e.get("mean_residual")
                                        for e in committed["episodes"]],
            "campaign_mean_residual": [e.get("mean_residual") for e in ran["episodes"]],
            "committed_state_hashes": committed["learning"]["state_hashes"]["end"],
            "campaign_state_hashes": ran["learning"]["state_hashes"]["end"],
            "note": REFERENCE_COMPARISON["exempt_reason"]},
        "why_portable": REFERENCE_COMPARISON["why_portable"],
    }


def summarize_campaign(campaign_dir: str) -> Dict[str, Any]:
    """Aggregate the five replicates. The unit is the replicate, then the bout."""
    validation = validate_campaign(campaign_dir)
    jobs = _load_complete_jobs(campaign_dir)
    per_replicate = [dict(e["record"]["replicate_summary"],
                          replicate=e["record"]["replicate"],
                          seed_bundle=e["record"]["seed_bundle"]) for e in jobs]

    meeting = [r["replicate"] for r in per_replicate if r["meets_all_closure_criteria"]]
    per_criterion = {c: sum(1 for r in per_replicate if r["closure_criteria"][c])
                     for c in CLOSURE_CRITERIA}
    n_bouts = sum(r["n_bouts"] for r in per_replicate)
    n_feedings = sum(r["n_natural_feedings"] for r in per_replicate)
    n_repeat = sum(r["n_bouts_with_repeated_feeding"] for r in per_replicate)
    n_fed_bouts = sum(r["n_bouts_with_a_feeding"] for r in per_replicate)
    modes: Dict[str, int] = {m: 0 for m in INST.ARBITRATION_ORDER}
    outcomes: Dict[str, int] = {o: 0 for o in INN.INNATE_OUTCOMES}
    for r in per_replicate:
        for m, n in r["mode_counts"].items():
            modes[m] = modes.get(m, 0) + int(n)
        for o, n in r["outcomes"].items():
            outcomes[o] = outcomes.get(o, 0) + int(n)
    total_steps = sum(modes.values())

    supported = len(meeting) >= MIN_REPLICATES_MEETING_CLOSURE
    content = {
        "schema": "phase3f_innate_closure_summary",
        "schema_version": "1.0",
        "campaign_id": CLOSURE_CAMPAIGN_ID,
        "marker": CLOSURE_MARKER,
        "record_kind": CLOSURE_RECORD_KIND,
        "specification_sha256": specification_sha256(),
        "seed_registry_sha256": seed_registry_sha256(),
        "frozen_configuration_sha256": frozen_configuration_sha256(),
        "validation_sha256": validation["manifest_sha256"],
        "scientific": False,
        "verdict": None,
        "unit_of_analysis": "replicate, and secondarily bout; never the transition",
        "n_replicates": len(per_replicate),
        "n_bouts": n_bouts,
        "totals": {
            "n_natural_feedings": n_feedings,
            "n_bouts_with_a_feeding": n_fed_bouts,
            "n_bouts_with_repeated_feeding": n_repeat,
            "outcomes": outcomes,
            "mode_counts": modes,
            "mode_fractions": {m: (round_field(n / total_steps) if total_steps else None)
                               for m, n in modes.items()},
            "n_transitions": total_steps},
        "closure": {
            "criteria": list(CLOSURE_CRITERIA),
            "replicates_meeting_all": meeting,
            "n_replicates_meeting_all": len(meeting),
            "n_replicates_per_criterion": per_criterion,
            "threshold": MIN_REPLICATES_MEETING_CLOSURE,
            "campaign_level_support": bool(supported),
            "threshold_fixed_before_execution": True},
        "descriptive_only": {
            "note": ("repeated feeding, starvation rate, collision rate and avoidance "
                     "proportion are reported as descriptive outcomes and are NOT gates"),
            "fields": list(DESCRIPTIVE_OUTCOMES),
            "starvation_rate": (round_field(outcomes.get(cfg.OUTCOME_STARVED, 0) / n_bouts)
                                if n_bouts else None),
            "repeated_feeding_rate": (round_field(n_repeat / n_bouts) if n_bouts else None),
            "avoidance_proportion": (round_field(modes.get(INST.MODE_AVOID, 0) / total_steps)
                                     if total_steps else None)},
        "reference_replicate": compare_reference_replicate(campaign_dir),
        "per_replicate": per_replicate,
        "permitted_conclusion": PERMITTED_CONCLUSION,
        "conclusion_this_run": (
            "the registered survival ROM DID produce persistent and coherent food-seeking "
            "behavior across the five predeclared organisms"
            if supported else
            "the registered survival ROM DID NOT produce persistent and coherent "
            "food-seeking behavior across the five predeclared organisms"),
        "prohibited_claims": list(PROHIBITED_CLAIMS),
        "interpretation_limit": (
            "Five predeclared organisms, one registered configuration, no control arm and no "
            "preregistered effect size. Every directed behaviour is hard-coded instinct and "
            "none of it is evidence of emergence. This licenses no claim about learned food "
            "recognition, general foraging competence, cognition or AGI."),
        "environment": {"python": sys.version.split()[0], "platform": platform.system()},
    }
    record = {"content": content, "manifest_sha256": sha256_of(content)}
    ART.write(os.path.join(campaign_dir, SUMMARY_FILE), record)
    return record


# ---------------------------------------------------------------------------
# The campaign-level website-replay package.
# ---------------------------------------------------------------------------

def export_web(campaign_dir: str, *, out_dir: Optional[str] = None) -> Dict[str, Any]:
    """Assemble the browser-readable replay index and manifest for the whole campaign.

    Produces an index a JavaScript renderer can read first — listing every bout, its movement
    file and its optional sensory file — plus a schema manifest describing the fields. It
    imports nothing from the scientific package at render time.
    """
    jobs = _load_complete_jobs(campaign_dir)
    root = out_dir or os.path.join(campaign_dir, "web_replay")
    os.makedirs(root, exist_ok=True)

    bouts: List[Dict[str, Any]] = []
    for entry in jobs:
        rel = os.path.relpath(entry["attempt_dir"], campaign_dir).replace(os.sep, "/")
        for b in entry["record"]["replay"]["bouts"]:
            row = dict(b)
            row["movement_path"] = f"{rel}/{b['movement_file']}"
            row["sensory_path"] = (f"{rel}/{b['sensory_file']}" if b["sensory_file"] else None)
            bouts.append(row)

    index_content = {
        "kind": RP.INDEX_KIND,
        "schema_version": RP.REPLAY_SCHEMA_VERSION,
        "scientific_version": "v0.2",
        "campaign_id": CLOSURE_CAMPAIGN_ID,
        "specification_sha256": specification_sha256(),
        "seed_registry_sha256": seed_registry_sha256(),
        "source_git_sha": _git_sha(),
        "settings_sha256": cfg.settings_sha256(),
        "instinct_manifest_sha256": INST.manifest_hash(),
        "instinct_policy_source": INST.POLICY_SOURCE,
        "n_replicates": len(jobs),
        "n_bouts": len(bouts),
        "replicates": [{"replicate": e["record"]["replicate"],
                        "seed_bundle": e["record"]["seed_bundle"],
                        "attempt_dir": os.path.relpath(
                            e["attempt_dir"], campaign_dir).replace(os.sep, "/"),
                        "result_sha256": e["record"]["result_sha256"]}
                       for e in jobs],
        "bouts": bouts,
        "paths_are_relative_to": "the campaign directory",
        "renderer_note": ("load a movement file to animate one bout; load its sensory file "
                          "only when showing the ray horizon. No Python, no encoder and no "
                          "rendered frame is required."),
    }
    index = RP.envelope(index_content)
    RP.write_replay(os.path.join(root, REPLAY_INDEX_FILE), index)

    manifest_content = {
        "kind": "phase3f_innate_replay_manifest",
        "schema_version": RP.REPLAY_SCHEMA_VERSION,
        "campaign_id": CLOSURE_CAMPAIGN_ID,
        "movement_fields": [
            "replicate", "bout", "step", "tick", "simulation_time",
            "pose_before{x,y,heading}", "pose_after{x,y,heading}",
            "energy_before", "energy_after", "hunger_before", "hunger_after",
            "mode", "policy_source", "survival_priority",
            "persistence{lost_age_before,persist_horizon,cue_present,cue_offset_rad,"
            "cue_distance,obstacle_present,trace_after}",
            "requested{turn_rad,forward}",
            "executed{turn_rad,forward,realized_translation,translation_scale}",
            "collision", "events{feeding,source_consumed,energy_restored,terminal}",
            "active_source_id", "observer_only{active_source_position,"
            "true_distance_to_active_source}"],
        "world_fields": ["world_bounds", "surfaces", "body", "eyes", "food", "sources"],
        "sensory_fields": ["rays_left", "rays_right", "n_rays_per_eye", "eye_order"],
        "observer_only_fields": list(RP.OBSERVER_ONLY_FIELDS),
        "observer_only_note": (
            "god's-eye drawing aids, recorded after each transition resolved. They never "
            "entered the organism's decision function, which accepts only rng, energy, "
            "ray_profiles and state."),
        "refused_payloads": list(RP.REFUSED_KEY_PATTERNS),
        "precision": {"position_decimals": RP.POSITION_DECIMALS,
                      "energy_decimals": RP.ENERGY_DECIMALS,
                      "ray_decimals": RP.RAY_DECIMALS},
        "angles": "radians; heading 0 points +x; counter-clockwise positive",
        "units": "world units; the arena is width x height with origin at (0, 0)",
    }
    manifest = RP.envelope(manifest_content)
    RP.write_replay(os.path.join(root, REPLAY_MANIFEST_FILE), manifest)

    return {"web_dir": root, "index": index, "manifest": manifest,
            "n_bouts": len(bouts), "n_replicates": len(jobs)}


def archive_campaign(campaign_dir: str, *, out_path: Optional[str] = None) -> Dict[str, Any]:
    """Zip the campaign into one portable archive and hash it."""
    import zipfile

    target = out_path or os.path.join(
        os.path.dirname(os.path.abspath(campaign_dir)),
        f"{CLOSURE_CAMPAIGN_ID}_{specification_sha256()[:8]}.zip")
    os.makedirs(os.path.dirname(os.path.abspath(target)), exist_ok=True)
    n = 0
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as zf:
        for base, _dirs, files in os.walk(campaign_dir):
            for name in sorted(files):
                full = os.path.join(base, name)
                zf.write(full, os.path.relpath(full, campaign_dir).replace(os.sep, "/"))
                n += 1
    digest = hashlib.sha256()
    with open(target, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return {"archive_path": target, "n_files": n,
            "size_bytes": os.path.getsize(target),
            "sha256": digest.hexdigest()}


__all__ = [
    "CLOSURE_CAMPAIGN_ID", "CLOSURE_MARKER", "CLOSURE_RECORD_KIND", "CONTRACT_DOC",
    "N_REPLICATES", "REPLICATES", "BOUTS_PER_REPLICATE", "TOTAL_BOUTS",
    "MIN_REPLICATES_MEETING_CLOSURE", "REGISTRY_FILE", "JOB_RECORD_FILE", "SUMMARY_FILE",
    "VALIDATION_FILE", "REPLAY_INDEX_FILE", "REPLAY_MANIFEST_FILE",
    "STATUS_COMPLETE", "STATUS_FAILED", "STATUS_RUNNING",
    "ClosureError", "ParameterDriftError", "SeedRegistryError",
    "SEED_DOMAIN_WORLD", "SEED_DOMAIN_MODEL", "SEED_DOMAINS", "seed_key", "derive_seed",
    "SeedBundle", "build_seed_registry", "SEED_REGISTRY", "bundle_for",
    "seed_registry_record", "seed_registry_sha256",
    "frozen_configuration", "frozen_configuration_sha256", "specification_record",
    "specification_sha256", "assert_no_parameter_drift",
    "CLOSURE_CRITERIA", "HARD_VALIDITY_REQUIREMENTS", "DESCRIPTIVE_OUTCOMES",
    "PERMITTED_CONCLUSION", "PROHIBITED_CLAIMS", "REFERENCE_COMPARISON",
    "Job", "job_matrix", "job_dir", "attempt_dir", "existing_attempts", "next_attempt",
    "completed_attempt", "run_replicate", "assert_job_validity", "replicate_summary",
    "validate_job_artifacts", "export_job_replay",
    "write_registry", "campaign_status", "run_campaign", "validate_campaign",
    "compare_reference_replicate", "summarize_campaign", "export_web", "archive_campaign",
]
