"""The registered workload of the revised energy-foraging design.

**Operational metadata, not a scientific parameter.** Nothing here changes what is measured,
and nothing here may be consulted to choose a design value or to authorize a campaign. It
exists so a measured throughput can be multiplied by a registered count and yield an honest
projection.

Two rules inherited from the historical workload module, and one new one:

* **derived exclusively from executable configuration.** Every number is arithmetic over
  :mod:`seed_world.phase3f_energy_config`. There is no measurement and no tuning knob here;
* **no invented throughput.** Counts are registered here; rates are measured elsewhere and
  combined there. A plausible-looking hour count produced from a guessed encode rate is
  exactly the number that later gets quoted as if it had been observed;
* **consolidation is reported explicitly as zero**, rather than omitted. An absent row reads
  as an oversight; an explicit zero reads as a decision.

Bootstrap is reported with both a **maximum** (the hard cap, which is what a machine must be
able to afford) and an **expectation** (the minimum divided by a per-episode feeding rate,
which is what it will probably cost). The expectation needs a rate the revised design has not
measured yet — the historical 0.2393 was measured under layout-invariant placement and a
different episode contract — so it is reported as ``None`` unless a rate is supplied, and it
is labelled with the rate it came from.
"""

from __future__ import annotations

import math
from typing import Any, Dict, Optional

from seed_world import phase3f_energy_config as cfg
from seed_world.provenance import round_field, sha256_of

#: Two eye images per observation, and one observation precedes the first transition.
EYES_PER_OBSERVATION: int = 2
OBSERVATIONS_PER_EPISODE_OFFSET: int = 1


def _episode_counts() -> Dict[str, Any]:
    """Episodes one revised job runs, by phase. A job is one ``(condition, world_seed)``."""
    return {
        "bootstrap_max": cfg.BOOTSTRAP_HARD_CAP_EPISODES,
        "bootstrap_min_natural_fed_required": cfg.BOOTSTRAP_MIN_NATURAL_FED,
        "learned": cfg.LEARNED_EPISODES_PER_JOB,
        "evaluation": cfg.EVALUATION_EPISODES_PER_JOB,
        "consolidation": cfg.CONSOLIDATION_EPISODES_PER_JOB,
        "total_max": (cfg.BOOTSTRAP_HARD_CAP_EPISODES + cfg.LEARNED_EPISODES_PER_JOB
                      + cfg.EVALUATION_EPISODES_PER_JOB),
        "bootstrap_consumes_learned_episodes": False,
    }


def expected_bootstrap_episodes(feeding_rate: Optional[float]) -> Optional[float]:
    """Expected bootstrap length at a per-episode feeding rate, capped at the hard cap."""
    if feeding_rate is None or float(feeding_rate) <= 0.0:
        return None
    expected = float(cfg.BOOTSTRAP_MIN_NATURAL_FED) / float(feeding_rate)
    return float(min(expected, float(cfg.BOOTSTRAP_HARD_CAP_EPISODES)))


def workload(*, feeding_rate: Optional[float] = None,
             feeding_rate_source: Optional[str] = None) -> Dict[str, Any]:
    """The whole registered workload, derived from executable configuration alone."""
    horizon = cfg.MAX_TRANSITIONS
    episodes = _episode_counts()

    n_conditions = len(cfg.CONDITIONS)
    n_learned_conditions = len(cfg.LEARNED_CONDITIONS)
    n_seeds = cfg.N_SEEDS
    n_jobs = n_conditions * n_seeds

    expected_bootstrap = expected_bootstrap_episodes(feeding_rate)
    learned_job_episodes_max = episodes["total_max"]
    baseline_job_episodes_max = episodes["total_max"]

    learned_transitions_max = learned_job_episodes_max * horizon
    baseline_transitions_max = baseline_job_episodes_max * horizon

    encodes_per_episode = EYES_PER_OBSERVATION * (horizon + OBSERVATIONS_PER_EPISODE_OFFSET)
    encodes_per_learned_job_max = learned_job_episodes_max * encodes_per_episode
    encodes_total_max = encodes_per_learned_job_max * n_learned_conditions * n_seeds

    candidate_evals_per_learned_job_max = learned_transitions_max * cfg.N_CANDIDATE_ACTIONS
    candidate_evals_total_max = (candidate_evals_per_learned_job_max
                                 * n_learned_conditions * n_seeds)

    # One backward Monte Carlo pass per learned episode, one value update per transition of
    # that episode. Bootstrap episodes learn too, so both phases contribute.
    mc_episodes_per_learned_job_max = (cfg.BOOTSTRAP_HARD_CAP_EPISODES
                                       + cfg.LEARNED_EPISODES_PER_JOB)
    mc_updates_per_learned_job_max = mc_episodes_per_learned_job_max * horizon
    forward_updates_per_learned_job_max = mc_updates_per_learned_job_max

    # The local shapes.
    smoke_episodes_per_condition = 2                       # one forced FED, one forced STARVED
    smoke_horizon = cfg.SMOKE_HORIZON
    smoke_encodes = (len(cfg.CONDITIONS) * smoke_episodes_per_condition
                     * EYES_PER_OBSERVATION
                     * (smoke_horizon + OBSERVATIONS_PER_EPISODE_OFFSET))
    probe_episodes = ((cfg.PROBE_BOOTSTRAP_CAP_EPISODES + cfg.PROBE_LEARNED_EPISODES
                       + cfg.PROBE_EVALUATION_EPISODES) * len(cfg.PROBE_CONDITIONS))
    probe_learned_episodes = (cfg.PROBE_BOOTSTRAP_CAP_EPISODES + cfg.PROBE_LEARNED_EPISODES
                              + cfg.PROBE_EVALUATION_EPISODES)
    probe_encodes_max = probe_learned_episodes * encodes_per_episode

    content = {
        "schema": "phase3f_energy_workload",
        "schema_version": cfg.SCHEMA_WORKLOAD,
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "data_namespace": cfg.DATA_NAMESPACE,
        "kind": "operational metadata, not a scientific parameter",
        "derived_from": "executable configuration alone",
        "wall_clock_estimated_here": False,
        "wall_clock_note": ("the repository registers counts, never rates; a measured "
                            "throughput is combined with these counts outside it"),
        "authorizes_formal_campaign": False,
        "authorization_note": ("a workload record is arithmetic; it can never authorize a "
                               "campaign, and open decisions "
                               f"{list(cfg.OPEN_DECISIONS_BLOCKING_FORMAL)} hold the formal "
                               "gate shut regardless of what this record says"),

        "conditions": {"n": n_conditions, "names": list(cfg.CONDITIONS),
                       "n_learned": n_learned_conditions,
                       "learned": list(cfg.LEARNED_CONDITIONS),
                       "random_walk_baseline": cfg.CONDITION_RANDOM_WALK,
                       "trains_parameters": {c: c in cfg.LEARNED_CONDITIONS
                                             for c in cfg.CONDITIONS},
                       "integrator_family": dict(cfg.INTEGRATOR_FAMILY)},
        "seeds": {"n": n_seeds, "values": list(cfg.SEEDS)},
        "jobs": {"total": n_jobs, "learned": n_learned_conditions * n_seeds,
                 "baseline": n_seeds, "unit": "one (condition, world_seed) pair"},
        "horizon": horizon,
        "horizon_note": ("derived from the energy contract: E_0 / metabolic_decrement = "
                         f"{cfg.ENERGY_INITIAL} / {cfg.METABOLIC_DECREMENT} = {horizon}"),

        "episodes_per_job": {
            **episodes,
            "bootstrap_expected": (None if expected_bootstrap is None
                                   else round_field(expected_bootstrap)),
            "bootstrap_expected_from_feeding_rate": (None if feeding_rate is None
                                                     else round_field(float(feeding_rate))),
            "bootstrap_expected_rate_source": feeding_rate_source,
            "bootstrap_expected_note": (
                "requires a per-episode feeding rate measured under THIS design; the "
                "historical 0.2393 was measured under layout-invariant placement and a "
                "different episode contract and is not a property of this world"),
            "checkpoints": len(cfg.CHECKPOINT_LEARNED_EPISODES),
            "checkpoint_learned_episodes": list(cfg.CHECKPOINT_LEARNED_EPISODES),
        },

        "consolidation": {
            "episodes_per_job": 0,
            "episodes_total_campaign": 0,
            "decisions_per_job": 0,
            "enabled": cfg.CONSOLIDATION_ENABLED,
            "status": "retired from the revised formal path (amendment §11)",
            "historical_for_contrast": {
                "episodes_per_job": 4096,
                "total_episodes_per_job": 4480,
                "audit_share": round_field(4096 / 4480),
            },
        },

        "transitions": {
            "registered_upper_bound": True,
            "per_learned_job_max": learned_transitions_max,
            "per_baseline_job_max": baseline_transitions_max,
            "total_registered_max": (learned_transitions_max * n_learned_conditions * n_seeds
                                     + baseline_transitions_max * n_seeds),
            "note": ("a bout ends at energy exhaustion OR at the first contact, so realized "
                     "transitions are strictly fewer than these bounds; bootstrap usually "
                     "stops well before its cap"),
        },

        "value_updates": {
            "rule": cfg.CREDIT_ASSIGNMENT_RULE,
            "backward_passes_per_episode": cfg.BACKWARD_PASSES_PER_EPISODE,
            "monte_carlo_passes_per_learned_job_max": mc_episodes_per_learned_job_max,
            "monte_carlo_value_updates_per_learned_job_max": mc_updates_per_learned_job_max,
            "fed_and_starved_both_produce_a_pass": True,
            "fed_pass_targets": "gamma ** (T - 1 - t) * R_FOOD",
            "starved_pass_targets": "0.0 for every transition",
            "evaluation_value_updates": 0,
            "evaluation_note": "evaluation is frozen; no parameter is updated",
        },

        "forward_model_updates": {
            "per_transition": 1,
            "per_learned_job_max": forward_updates_per_learned_job_max,
            "evaluation_updates": 0,
        },

        "encoding": {
            "eyes_per_observation": EYES_PER_OBSERVATION,
            "observations_per_episode": f"n_transitions + {OBSERVATIONS_PER_EPISODE_OFFSET}",
            "eye_images_per_episode_upper_bound": encodes_per_episode,
            "eye_images_per_learned_job_max": encodes_per_learned_job_max,
            "eye_images_total_campaign_max": encodes_total_max,
            "by_condition": {c: (encodes_per_learned_job_max * n_seeds
                                 if c in cfg.LEARNED_CONDITIONS else 0)
                             for c in cfg.CONDITIONS},
            "baseline_encodes": 0,
            "baseline_note": ("the random-walk baseline needs no latents, so it makes no "
                              "encoder calls at all"),
            "both_eyes_share_one_frozen_encoder": True,
        },

        "candidate_actions": {
            "per_learned_transition": cfg.N_CANDIDATE_ACTIONS,
            "per_learned_job_max": candidate_evals_per_learned_job_max,
            "total_campaign_max": candidate_evals_total_max,
            "costs_encoder_calls": False,
            "note": ("each candidate costs one forward-model, one integrator and one value "
                     "pass over the EFFECTIVE action; anticipation reuses latents the agent "
                     "already holds"),
        },

        "checkpoint_operations": {
            "per_learned_job": len(cfg.CHECKPOINT_LEARNED_EPISODES),
            "total_campaign": (len(cfg.CHECKPOINT_LEARNED_EPISODES)
                               * n_learned_conditions * n_seeds),
            "kind": "passive serialization and identity record",
            "auxiliary_episodes_each": 0,
            "candidate_evaluations_each": 0,
        },

        "local_smoke": {
            "record_kind": cfg.SMOKE_RECORD_KIND,
            "conditions": len(cfg.CONDITIONS),
            "episodes_per_condition": smoke_episodes_per_condition,
            "episodes_total": len(cfg.CONDITIONS) * smoke_episodes_per_condition,
            "fixture_horizon": smoke_horizon,
            "eye_images_upper_bound": smoke_encodes,
            "forced_outcomes": [cfg.OUTCOME_FED, cfg.OUTCOME_STARVED],
            "scientific": False,
        },

        "local_natural_probe": {
            "record_kind": cfg.PROBE_RECORD_KIND,
            "identity": cfg.PROBE_PROTOCOL_VERSION,
            "conditions": list(cfg.PROBE_CONDITIONS),
            "bootstrap_cap": cfg.PROBE_BOOTSTRAP_CAP_EPISODES,
            "bootstrap_min_natural_fed": cfg.PROBE_MIN_NATURAL_FED,
            "learned_episodes": cfg.PROBE_LEARNED_EPISODES,
            "evaluation_episodes": cfg.PROBE_EVALUATION_EPISODES,
            "episodes_total_max": probe_episodes,
            "eye_images_upper_bound": probe_encodes_max,
            "horizon": horizon,
            "scientific": False,
            "note": ("the reduced counts are a separate identity and never overwrite or "
                     "modify the proposed formal "
                     f"{cfg.BOOTSTRAP_MIN_NATURAL_FED}/"
                     f"{cfg.BOOTSTRAP_HARD_CAP_EPISODES}/"
                     f"{cfg.LEARNED_EPISODES_PER_JOB}/"
                     f"{cfg.EVALUATION_EPISODES_PER_JOB} configuration"),
        },

        "full_proposed_campaign": {
            "jobs": n_jobs,
            "episodes_max": (learned_job_episodes_max * n_learned_conditions * n_seeds
                             + baseline_job_episodes_max * n_seeds),
            "transitions_max": (learned_transitions_max * n_learned_conditions * n_seeds
                                + baseline_transitions_max * n_seeds),
            "eye_images_max": encodes_total_max,
            "candidate_evaluations_max": candidate_evals_total_max,
            "consolidation_episodes": 0,
            "authorized": False,
            "blocked_by": list(cfg.OPEN_DECISIONS_BLOCKING_FORMAL),
        },

        "durable_artifact_categories": [
            "energy_manifest.json", "food_schedule.json", "credit_manifest.json",
            "checkpoint_manifest.json", "bootstrap_manifest.json", "campaign_draft.json",
            "workload.json", "per-job run_result.json", "hunger_diagnostic.json",
        ],
        "kept_out_of_version_control": [
            "encoder weights", "checkpoint binaries", "latent arrays", "caches",
            "full per-transition trajectories at formal scale",
        ],
    }
    return {"content": content, "manifest_sha256": sha256_of(content)}


def assert_no_consolidation(record: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Assert the revised workload contains exactly zero consolidation episodes."""
    record = record or workload()
    content = record["content"]
    consolidation = content["consolidation"]
    if consolidation["episodes_per_job"] != 0 or consolidation["episodes_total_campaign"] != 0:
        raise ValueError(
            f"the revised workload reports {consolidation['episodes_per_job']} consolidation "
            "episodes per job; the mechanism was retired from the formal path and its count "
            "must be exactly zero")
    if content["episodes_per_job"]["consolidation"] != 0:
        raise ValueError("the per-job episode table still carries consolidation episodes")
    if content["checkpoint_operations"]["auxiliary_episodes_each"] != 0:
        raise ValueError("a passive checkpoint generated auxiliary episodes")
    return {"consolidation_episodes_per_job": 0, "consolidation_episodes_total": 0,
            "checkpoint_auxiliary_episodes": 0, "verified": True}


__all__ = ["EYES_PER_OBSERVATION", "OBSERVATIONS_PER_EPISODE_OFFSET",
           "expected_bootstrap_episodes", "workload", "assert_no_consolidation"]
