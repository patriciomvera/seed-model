"""The registered workload: what a formal Phase 3-F campaign actually asks a machine to do.

**Operational metadata, not a scientific parameter.** Nothing here changes what is measured,
and nothing here may be consulted to choose a design value. It exists so a GPU smoke can
multiply a *measured* throughput by a *registered* count and get an honest projection.

Two rules the module holds to:

* **derived exclusively from frozen configuration.** Every number below is arithmetic over
  ``phase3f_config`` and the guard's resolved horizon. There is no measurement, no sampling,
  and no tuning knob;
* **no invented throughput.** The repository does not estimate wall-clock time, because it
  has no measured rate to estimate from. Producing a plausible-looking hour count out of a
  guessed encode rate is exactly the kind of number that later gets quoted as if it had been
  observed. Counts are registered here; rates are measured elsewhere and combined there.

Episode counts are **registered upper bounds**: an episode ends at the horizon *or* at the
first resolution, whichever is first, so realized transitions are strictly fewer. Both the
bound and the guard's measured resolution rate are reported, so a reader can see the gap
rather than infer it.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from seed_world import phase3f_config as cfg
from seed_world.provenance import round_field, sha256_of

#: Two eye images are encoded per observation, and one observation precedes the first
#: transition, so an episode of ``n`` transitions costs ``2 * (n + 1)`` encoder calls.
EYES_PER_OBSERVATION: int = 2
OBSERVATIONS_PER_EPISODE_OFFSET: int = 1


def _episode_counts() -> Dict[str, int]:
    """Episodes one formal job runs, by phase. A job is one ``(condition, seed)``."""
    train = cfg.N_TRAINING_LAYOUTS * cfg.TRAIN_EPISODES_PER_CELL
    evaluation = cfg.N_EVALUATION_LAYOUTS * cfg.EVALUATION_EPISODES_PER_CELL
    # Consolidation: one proposal every CONSOLIDATION_INTERVAL_EPISODES training episodes,
    # and each proposal measures BOTH the stable reference and the plastic candidate over
    # every consolidation layout.
    proposals = train // cfg.CONSOLIDATION_INTERVAL_EPISODES
    per_proposal = (cfg.N_CONSOLIDATION_LAYOUTS * cfg.CONSOLIDATION_EPISODES_PER_CELL
                    * 2)                       # stable + plastic
    consolidation = proposals * per_proposal
    return {"train": train, "evaluation": evaluation, "consolidation_proposals": proposals,
            "consolidation": consolidation,
            "total": train + evaluation + consolidation}


def workload(horizon: Optional[int] = None,
             guard_contact_rate: Optional[float] = None) -> Dict[str, Any]:
    """The whole registered workload, derived from frozen configuration alone.

    ``horizon`` defaults to the guard's resolved rung. Passing it explicitly lets ``verify``
    read it from the committed guard artifact rather than re-deriving it.
    """
    h = int(horizon if horizon is not None
            else cfg.ladder_rung(cfg.LADDER_MAX_RUNGS - 1)["horizon"])
    episodes = _episode_counts()

    n_conditions = len(cfg.CONDITIONS)
    n_learned = len(cfg.LEARNED_CONDITIONS)
    n_seeds = cfg.N_SEEDS
    n_jobs = n_conditions * n_seeds

    # A learned job pays the full episode budget; the random-walk baseline learns nothing, so
    # it runs no consolidation and encodes nothing at all (it needs no latents).
    learned_episodes = episodes["total"]
    baseline_episodes = episodes["train"] + episodes["evaluation"]

    learned_transitions = learned_episodes * h
    baseline_transitions = baseline_episodes * h
    per_condition_learned = learned_transitions * n_seeds
    total_transitions = (per_condition_learned * n_learned
                         + baseline_transitions * n_seeds)

    encodes_per_episode = EYES_PER_OBSERVATION * (h + OBSERVATIONS_PER_EPISODE_OFFSET)
    encodes_per_learned_job = learned_episodes * encodes_per_episode
    encodes_total = encodes_per_learned_job * n_learned * n_seeds

    # Candidate scoring costs forward-model, integrator and value passes — never encoder
    # calls, because every candidate is anticipated from latents the agent already has.
    candidate_evals_per_learned_job = learned_transitions * cfg.N_CANDIDATE_ACTIONS
    candidate_evals_total = candidate_evals_per_learned_job * n_learned * n_seeds

    content = {
        "schema": "phase3f_workload",
        "schema_version": "phase3f-workload-1.0",
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "kind": "operational metadata, not a scientific parameter",
        "derived_from": "frozen configuration and the guard's resolved horizon",
        "wall_clock_estimated_here": False,
        "wall_clock_note": ("the repository registers counts, never rates; a measured GPU "
                            "throughput is combined with these counts outside it"),

        "conditions": {"n": n_conditions, "names": list(cfg.CONDITIONS),
                       "n_learned": n_learned, "learned": list(cfg.LEARNED_CONDITIONS),
                       "trains_parameters": {c: c in cfg.LEARNED_CONDITIONS
                                             for c in cfg.CONDITIONS},
                       "random_walk_baseline": cfg.CONDITION_RANDOM_WALK,
                       "integrator_family": dict(cfg.INTEGRATOR_FAMILY)},
        "seeds": {"n": n_seeds, "values": list(cfg.SEEDS)},
        "jobs": {"total": n_jobs, "learned": n_learned * n_seeds,
                 "baseline": n_seeds, "unit": "one (condition, seed) pair"},

        "horizon": h,
        "episodes_per_job": {**episodes, "baseline_total": baseline_episodes,
                             "note": ("consolidation measures both the stable reference and "
                                      "the plastic candidate at every proposal, which is why "
                                      "it dominates the budget")},

        "transitions": {
            "registered_upper_bound": True,
            "per_learned_job": learned_transitions,
            "per_baseline_job": baseline_transitions,
            "per_learned_condition": per_condition_learned,
            "total_registered": total_transitions,
            "note": ("an episode ends at the horizon OR at the first resolution, so realized "
                     "transitions are strictly fewer than these bounds"),
        },

        "encoding": {
            "eyes_per_observation": EYES_PER_OBSERVATION,
            "observations_per_episode": f"n_transitions + {OBSERVATIONS_PER_EPISODE_OFFSET}",
            "eye_images_per_episode_upper_bound": encodes_per_episode,
            "eye_images_per_learned_job": encodes_per_learned_job,
            "eye_images_total_campaign": encodes_total,
            "baseline_encodes": 0,
            "baseline_note": ("the random-walk baseline needs no latents, so it makes no "
                              "encoder calls at all"),
            "both_eyes_share_one_frozen_encoder": True,
        },

        "candidate_actions": {
            "per_learned_transition": cfg.N_CANDIDATE_ACTIONS,
            "per_learned_job": candidate_evals_per_learned_job,
            "total_campaign": candidate_evals_total,
            "costs_encoder_calls": False,
            "note": ("each candidate costs one forward-model, one integrator and one value "
                     "pass; anticipation reuses latents the agent already holds"),
        },

        "durable_artifact_categories": [
            "step_zero.json", "exposure_guard.json", "role_manifest.json", "campaign.json",
            "workload.json", "per-job run_result.json", "per-job emergence_ledger.json",
            "per-job EMERGENCE_LEDGER.txt",
        ],
        "kept_out_of_version_control": [
            "encoder weights", "checkpoint binaries", "latent arrays", "caches",
            "full per-transition trajectories at formal scale",
        ],
    }
    if guard_contact_rate is not None:
        content["guard_measured_contact_rate"] = round_field(float(guard_contact_rate))
        content["realized_transitions_note"] = (
            "the guard measured this per-episode resolution rate under the unchanged random "
            "walk; a resolving episode stops early, so the realized totals sit below the "
            "registered bounds by an amount no registry can predict")
    return {"content": content, "manifest_sha256": sha256_of(content)}


def assert_matches_campaign(campaign: Dict[str, Any],
                            record: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Assert the workload arithmetic agrees with the campaign registry it describes.

    A workload record that disagrees with the matrix it claims to summarise is worse than no
    record at all: it would be quoted with confidence.
    """
    record = record or workload()
    c = record["content"]
    jobs = campaign["content"]["jobs"]
    if c["jobs"]["total"] != len(jobs):
        raise ValueError(f"workload claims {c['jobs']['total']} jobs, campaign has {len(jobs)}")
    learned = sum(1 for j in jobs if j["learned"])
    if c["jobs"]["learned"] != learned:
        raise ValueError(
            f"workload claims {c['jobs']['learned']} learned jobs, campaign has {learned}")
    conditions = {j["condition"] for j in jobs}
    if conditions != set(c["conditions"]["names"]):
        raise ValueError("workload and campaign disagree on the condition set")
    return {"agrees_with_campaign": True, "n_jobs": len(jobs), "n_learned_jobs": learned,
            "campaign_sha256": campaign["manifest_sha256"],
            "workload_sha256": record["manifest_sha256"]}


__all__ = ["EYES_PER_OBSERVATION", "OBSERVATIONS_PER_EPISODE_OFFSET", "workload",
           "assert_matches_campaign"]
