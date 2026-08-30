"""Deterministic re-derivation of the retention strata, and the control comparison.

Nothing here runs an organism, loads an encoder or touches a weight. Every number below is a
pure function of a committed ``retention_trace.json`` and its ``run_result.json``, so the
control and the food-memory condition are measured by *the same* code rather than by two
readings of two artifacts.

The definitions are the control's own, recovered from
``swm-p3f-0.3-energy-foraging-retention-probe-v1`` and pinned in
:data:`CONTROL_HEADLINES`. :func:`assert_reproduces_control` re-derives them from the
committed control trace and refuses to load if any of them moves, so a definition cannot be
quietly reshaped to flatter the new condition:

===============================  ==========================================================
immediate write succeeded        every lived state moved toward its target **and** both MAE
                                 and MSE fell over that trajectory's own update
long bout                        ``T > 34`` transitions — the control's own split, fixed
                                 here before the new run so it cannot be chosen afterwards
material write                   a write that actually raised the target-weighted trace
fraction of write surviving      ``end-of-training trace / immediate post-update trace``
interference                     an observation whose trace fell since the previous one,
                                 attributed to the outcome of the episode in between
lived-action rank                the rank of the action the agent actually took among the 15
                                 candidates re-scored at that landmark; chance is 8.0
===============================  ==========================================================

The comparison this module builds is **directional**. It carries no threshold, no verdict and
no classification: the control was classified by reading, and this artifact says what moved
and in which direction, which is all one seed supports.
"""

from __future__ import annotations

import statistics
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

from seed_world import phase3f_energy_config as cfg
from seed_world.provenance import round_field, sha256_of

#: The control's length split between short and long bouts. Fixed from the committed control
#: before the food-memory run, so it is never selected in response to a result.
LONG_BOUT_MIN_TRANSITIONS: int = 35

#: Fifteen registered candidates, so the median rank a blind chooser reaches is 8.0.
CHANCE_LIVED_ACTION_RANK: float = 8.0

#: The committed control's headline numbers, as this module re-derives them. Any drift here
#: means a definition changed, and the comparison would stop being a comparison.
CONTROL_HEADLINES: Dict[str, Any] = {
    "trace_sha256": "fa6f9e811ed13b9b4ebd823f3747bd8fabce9fe61888cad7b2bdd28eac81e67c",
    "analysis_sha256": "00929b0d55b85fdab6d4b9136ac6876bf584de2c6d94267c5e3d4e59c60b59c7",
    "n_fed": 10,
    "n_starved": 37,
    "n_write_successes": 6,
    "n_writes": 10,
    "n_long_bouts": 4,
    "n_long_bout_write_successes": 0,
    "median_fraction_of_write_surviving": 0.088456419,
    "n_after_starved_that_decreased": 145,
    "n_after_starved_observations": 197,
    "n_after_fed_that_decreased": 0,
    "n_after_fed_observations": 45,
    "lived_action_rank_mean": 8.209488273,
    "n_top_action_changed": 1075,
    "n_comparable_for_top_change": 1806,
    "classification": "write_followed_by_interference",
}


class AnalysisError(RuntimeError):
    """A derivation invariant broke. Always a defect, never a result."""


def _round(value: Optional[float]) -> Optional[float]:
    return None if value is None else round_field(float(value))


def _stat(values: Sequence[float]) -> Dict[str, Any]:
    """Count, mean, median and range. ``None`` throughout when there is nothing to describe."""
    vals = [float(v) for v in values if v is not None]
    if not vals:
        return {"n": 0, "mean": None, "median": None, "min": None, "max": None}
    return {"n": len(vals), "mean": _round(float(np.mean(vals))),
            "median": _round(float(statistics.median(vals))),
            "min": _round(min(vals)), "max": _round(max(vals))}


def _content(record: Dict[str, Any]) -> Dict[str, Any]:
    """Accept either a hashed envelope or the content it wraps."""
    return record["content"] if "content" in record else record


# ---------------------------------------------------------------------------
# The strata.
# ---------------------------------------------------------------------------

def population(trace: Dict[str, Any]) -> Dict[str, Any]:
    """Natural ``FED``/``STARVED`` totals and the optimizer work they cost."""
    episodes = _content(trace)["episode_measurements"]
    fed = [e for e in episodes if e["fed"]]
    starved = [e for e in episodes if not e["fed"]]
    return {
        "n_training_episodes": len(episodes),
        "n_natural_fed": len(fed),
        "n_natural_starved": len(starved),
        "n_transitions": sum(int(e["trajectory_length"]) for e in episodes),
        "n_optimizer_steps": sum(int(e["n_optimizer_steps"]) for e in episodes),
        "optimizer_steps_per_episode": _stat(
            [float(e["n_optimizer_steps"]) for e in episodes]),
        "fed_trajectory_lengths": sorted(int(e["trajectory_length"]) for e in fed),
        "n_long_fed_bouts": sum(1 for e in fed
                                if int(e["trajectory_length"]) >= LONG_BOUT_MIN_TRANSITIONS),
        "positive_target_transitions": sum(int(e["n_positive_targets"]) for e in episodes),
        "zero_target_transitions": sum(int(e["n_zero_targets"]) for e in episodes),
    }


def _write_succeeded(bank: Dict[str, Any]) -> bool:
    """The control's own criterion: everything moved toward target, and both errors fell."""
    post = bank["post_update"]
    return bool(post.get("fraction_moved_toward_target") == 1.0
                and (post.get("delta_mae") or 0.0) < 0.0
                and (post.get("delta_mse") or 0.0) < 0.0)


def immediate_write(trace: Dict[str, Any]) -> Dict[str, Any]:
    """Was the food experience written into the value function by its own update?"""
    banks = _content(trace)["trajectory_write_measurements"]
    rows = []
    for bank in banks:
        post = bank["post_update"]
        total = int(bank["n_transitions"])
        rows.append({
            "bank_id": bank["bank_id"], "phase": bank["phase"],
            "episode_index": bank["episode_index"], "n_transitions": total,
            "long_bout": total >= LONG_BOUT_MIN_TRANSITIONS,
            "fraction_moved_toward_target": post.get("fraction_moved_toward_target"),
            "delta_mae": post.get("delta_mae"), "delta_mse": post.get("delta_mse"),
            "delta_target_weighted_value": post.get("delta_target_weighted_value"),
            "write_succeeded": _write_succeeded(bank),
        })
    long_rows = [r for r in rows if r["long_bout"]]
    short_rows = [r for r in rows if not r["long_bout"]]

    def _group(group: List[Dict[str, Any]]) -> Dict[str, Any]:
        return {
            "n_trajectories": len(group),
            "n_write_successes": sum(1 for r in group if r["write_succeeded"]),
            "success_rate": (_round(sum(1 for r in group if r["write_succeeded"])
                                    / len(group)) if group else None),
            "trajectory_lengths": sorted(r["n_transitions"] for r in group),
            "fraction_moved_toward_target": _stat(
                [r["fraction_moved_toward_target"] for r in group]),
            "delta_mae": _stat([r["delta_mae"] for r in group]),
            "delta_target_weighted_value": _stat(
                [r["delta_target_weighted_value"] for r in group]),
        }

    n_ok = sum(1 for r in rows if r["write_succeeded"])
    return {
        "question": "was the food experience written into the value function immediately?",
        "criterion": ("every lived state moved toward its target and both MAE and MSE fell "
                      "over that trajectory's own update"),
        "long_bout_threshold_transitions": LONG_BOUT_MIN_TRANSITIONS,
        "long_bout_threshold_source": (
            "the committed control's own split, fixed before this run"),
        "n_writes": len(rows), "n_write_successes": n_ok,
        "write_success_rate": _round(n_ok / len(rows)) if rows else None,
        "short_trajectories": _group(short_rows),
        "long_trajectories": _group(long_rows),
        "per_trajectory": rows,
    }


def retention_and_interference(trace: Dict[str, Any]) -> Dict[str, Any]:
    """Did the trace survive later episodes, and did ``STARVED`` weaken it?"""
    banks = _content(trace)["trajectory_write_measurements"]
    after_fed: List[float] = []
    after_starved: List[float] = []
    n_fed_down = n_starved_down = 0
    at_end: List[float] = []
    material: List[Dict[str, Any]] = []

    for bank in banks:
        post_trace = bank["post_update"].get("target_weighted_value")
        pre_trace = bank["pre_update"].get("target_weighted_value")
        end_trace = None
        for row in bank["retention"]:
            delta = row.get("delta_since_previous_observation")
            if delta is not None:
                if row.get("intervening_outcome") == cfg.OUTCOME_FED:
                    after_fed.append(float(delta))
                    n_fed_down += int(float(delta) < 0.0)
                elif row.get("intervening_outcome") == cfg.OUTCOME_STARVED:
                    after_starved.append(float(delta))
                    n_starved_down += int(float(delta) < 0.0)
            if row.get("occasion") == "end_of_learned_training":
                end_trace = row.get("target_weighted_value")
                ratio = row.get("retention_ratio_vs_immediate_write")
                if ratio is not None:
                    at_end.append(float(ratio))
        # A "material" write is one that actually raised the trace. Asking what survived of a
        # write that never happened would be dividing by an event.
        if (post_trace is not None and pre_trace is not None and post_trace > pre_trace
                and end_trace is not None and abs(float(post_trace)) > 0.0):
            material.append({
                "bank_id": bank["bank_id"], "phase": bank["phase"],
                "episode_index": bank["episode_index"],
                "n_transitions": int(bank["n_transitions"]),
                "pre_update_trace": _round(pre_trace),
                "post_update_trace": _round(post_trace),
                "end_of_training_trace": _round(end_trace),
                "fraction_of_write_surviving": _round(
                    float(end_trace) / float(post_trace))})

    surviving = [m["fraction_of_write_surviving"] for m in material]
    # The ratio's denominator is the immediate post-update trace, which can sit arbitrarily
    # close to zero; one such bank produces a huge ratio from a tiny movement. The direction
    # count below is the same question asked without dividing, so a near-zero denominator
    # cannot dominate the answer.
    n_above = sum(1 for m in material
                  if m["end_of_training_trace"] > m["post_update_trace"])
    return {
        "question": "did the trace survive later episodes, and did STARVED weaken it?",
        "n_material_writes": len(material),
        "n_ending_above_immediate_write": int(n_above),
        "fraction_ending_above_immediate_write": (
            _round(n_above / len(material)) if material else None),
        "ratio_denominator_note": (
            "fraction_of_write_surviving divides by the immediate post-update trace; where "
            "that denominator is near zero the ratio is unstable, so the direction count "
            "above is reported beside it and never replaced by it"),
        "median_fraction_of_write_surviving": (
            _round(float(statistics.median(surviving))) if surviving else None),
        "fraction_of_write_surviving": _stat(surviving),
        "material_write_decay": material,
        "observations_after_fed_episode": _stat(after_fed),
        "observations_after_starved_episode": _stat(after_starved),
        "n_after_fed_observations": len(after_fed),
        "n_after_fed_that_decreased": int(n_fed_down),
        "n_after_starved_observations": len(after_starved),
        "n_after_starved_that_decreased": int(n_starved_down),
        "fraction_after_starved_that_decreased": (
            _round(n_starved_down / len(after_starved)) if after_starved else None),
        "retention_ratio_at_end_of_learned_training": _stat(at_end),
    }


def action_coupling(trace: Dict[str, Any]) -> Dict[str, Any]:
    """Did lived actions improve in rank or margin, and did retained value reach selection?"""
    banks = _content(trace)["trajectory_write_measurements"]
    ranks: List[float] = []
    margins: List[float] = []
    lived_minus_median: List[float] = []
    n_changed = n_comparable = 0
    n_first = 0
    n_candidates: List[int] = []
    for bank in banks:
        for reading in bank["action_coupling"]:
            for mark in reading["landmarks"]:
                rank = mark.get("lived_action_rank")
                if rank is not None:
                    ranks.append(float(rank))
                    n_first += int(int(rank) == 1)
                if mark.get("top_two_margin") is not None:
                    margins.append(float(mark["top_two_margin"]))
                if mark.get("lived_minus_median_score") is not None:
                    lived_minus_median.append(float(mark["lived_minus_median_score"]))
                if mark.get("n_candidates") is not None:
                    n_candidates.append(int(mark["n_candidates"]))
                changed = mark.get("top_action_changed")
                if changed is not None:
                    n_comparable += 1
                    n_changed += int(bool(changed))
    n_cand = max(n_candidates) if n_candidates else 0
    return {
        "question": ("did lived actions improve in rank or margin, and did retained value "
                     "reach action selection?"),
        "n_candidates": int(n_cand),
        "n_landmark_rescorings": len(ranks),
        "lived_action_rank": _stat(ranks),
        "lived_action_rank_chance_level": CHANCE_LIVED_ACTION_RANK,
        "lived_action_rank_minus_chance": (
            _round(float(np.mean(ranks)) - CHANCE_LIVED_ACTION_RANK) if ranks else None),
        "lived_action_rank_first_place_rate": (
            _round(n_first / len(ranks)) if ranks else None),
        "chance_first_place_rate": _round(1.0 / n_cand) if n_cand else None,
        "n_comparable_for_top_change": int(n_comparable),
        "n_top_action_changed": int(n_changed),
        "top_action_change_rate": (
            _round(n_changed / n_comparable) if n_comparable else None),
        "top_two_margin": _stat(margins),
        "lived_minus_median_score": _stat(lived_minus_median),
    }


def value_head_movement(trace: Dict[str, Any]) -> Dict[str, Any]:
    """How far ``FED`` and ``STARVED`` updates each moved the value head."""
    episodes = _content(trace)["episode_measurements"]

    def _side(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
        deltas = [float(e["value_head_parameter_delta_norm"]) for e in rows
                  if e.get("value_head_parameter_delta_norm") is not None]
        return {
            "n": len(rows),
            "mean_steps": _round(float(np.mean([e["n_optimizer_steps"] for e in rows])))
            if rows else None,
            "cumulative_parameter_delta_norm": _round(float(sum(deltas))) if deltas else None,
            "value_head_parameter_delta_norm": _stat(deltas),
            "mean_loss": _stat([e["mean_loss"] for e in rows]),
            "mean_grad_norm": _stat([e["grad_norm_mean"] for e in rows]),
        }

    fed = _side([e for e in episodes if e["fed"]])
    starved = _side([e for e in episodes if not e["fed"]])
    return {"fed": fed, "starved": starved,
            "step_count_is_not_gradient_weight": True}


def behaviour(run_result: Dict[str, Any],
              condition: str = cfg.CONDITION_TWO_EYE) -> Dict[str, Any]:
    """Feeding, time-to-food and collisions, read out of the run's own summaries."""
    entry = _content(run_result)["conditions"][condition]
    learned = entry["learned_phase"]
    evaluation = entry["evaluation"]
    blocks = entry.get("learned_phase_blocks") or []
    return {
        "bootstrap": {"status": entry["bootstrap"]["status"],
                      "n_bootstrap_episodes": entry["bootstrap"]["n_bootstrap_episodes"],
                      "n_natural_fed": entry["bootstrap"]["n_natural_fed"],
                      "n_starved": entry["bootstrap"]["n_starved"],
                      "ready": entry["bootstrap"].get("ready"),
                      "cap_raised": entry["bootstrap"].get("cap_raised"),
                      "threshold_lowered": entry["bootstrap"].get("threshold_lowered"),
                      "forced_resolution_used":
                          entry["bootstrap"].get("forced_resolution_used")},
        "learned_phase": {
            "feeding_success_rate": learned.get("feeding_success_rate"),
            "n_fed": learned.get("n_fed"), "n_starved": learned.get("n_starved"),
            "mean_capped_time_to_food": learned.get("mean_capped_time_to_food"),
            "median_time_to_food_when_fed": learned.get("median_time_to_food_when_fed"),
            "collision_rate_per_transition": learned.get("collision_rate_per_transition"),
            "fallback_rate": learned.get("fallback_rate"),
            "action_source_counts": learned.get("action_source_counts"),
        },
        "feeding_rate_by_learned_block": [
            {"block": b.get("block", i), "episode_range": b.get("episode_range"),
             "n_episodes": b.get("n_episodes"), "n_fed": b.get("n_fed"),
             "feeding_success_rate": b.get("feeding_success_rate"),
             "mean_capped_time_to_food": b.get("mean_capped_time_to_food"),
             "collision_rate_per_transition": b.get("collision_rate_per_transition"),
             "fallback_rate": b.get("fallback_rate")}
            for i, b in enumerate(blocks)],
        "frozen_evaluation": {
            "feeding_success_rate": evaluation.get("feeding_success_rate"),
            "n_fed": evaluation.get("n_fed"), "n_episodes": evaluation.get("n_episodes"),
            "mean_capped_time_to_food": evaluation.get("mean_capped_time_to_food"),
            "collision_rate_per_transition": evaluation.get(
                "collision_rate_per_transition"),
            "fallback_rate": evaluation.get("fallback_rate"),
        },
        "weights_changed": entry.get("weights_changed"),
        "frozen_for_evaluation": entry.get("frozen_for_evaluation"),
        "food_memory": entry.get("food_memory"),
    }


def derive(trace: Dict[str, Any],
           run_result: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Every stratum, from one trace and (optionally) its run result."""
    out = {
        "population": population(trace),
        "immediate_write": immediate_write(trace),
        "retention_and_interference": retention_and_interference(trace),
        "action_coupling": action_coupling(trace),
        "value_head_movement": value_head_movement(trace),
    }
    if run_result is not None:
        out["behaviour"] = behaviour(run_result)
    return out


# ---------------------------------------------------------------------------
# The control, and the comparison against it.
# ---------------------------------------------------------------------------

def headlines(derived: Dict[str, Any]) -> Dict[str, Any]:
    """The handful of numbers the comparison actually turns on."""
    return {
        "n_fed": derived["population"]["n_natural_fed"],
        "n_starved": derived["population"]["n_natural_starved"],
        "n_writes": derived["immediate_write"]["n_writes"],
        "n_write_successes": derived["immediate_write"]["n_write_successes"],
        "write_success_rate": derived["immediate_write"]["write_success_rate"],
        "n_long_bouts": derived["immediate_write"]["long_trajectories"]["n_trajectories"],
        "n_long_bout_write_successes":
            derived["immediate_write"]["long_trajectories"]["n_write_successes"],
        "median_fraction_of_write_surviving":
            derived["retention_and_interference"]["median_fraction_of_write_surviving"],
        "n_after_starved_that_decreased":
            derived["retention_and_interference"]["n_after_starved_that_decreased"],
        "n_after_starved_observations":
            derived["retention_and_interference"]["n_after_starved_observations"],
        "n_after_fed_that_decreased":
            derived["retention_and_interference"]["n_after_fed_that_decreased"],
        "n_after_fed_observations":
            derived["retention_and_interference"]["n_after_fed_observations"],
        "lived_action_rank_mean": derived["action_coupling"]["lived_action_rank"]["mean"],
        "n_top_action_changed": derived["action_coupling"]["n_top_action_changed"],
        "n_comparable_for_top_change":
            derived["action_coupling"]["n_comparable_for_top_change"],
    }


def assert_reproduces_control(control_trace: Dict[str, Any]) -> Dict[str, Any]:
    """Re-derive the committed control's headlines and refuse any drift.

    This is what makes the comparison a comparison: if a definition here no longer produces
    the control's published numbers from the control's own committed trace, the two sides are
    being measured differently and the difference between them means nothing.
    """
    got = headlines(derive(control_trace))
    mismatches = []
    for key, want in CONTROL_HEADLINES.items():
        if key in ("trace_sha256", "analysis_sha256", "classification"):
            continue
        have = got.get(key)
        if isinstance(want, float):
            if have is None or abs(float(have) - want) > 1e-6:
                mismatches.append({"field": key, "control": want, "re_derived": have})
        elif have != want:
            mismatches.append({"field": key, "control": want, "re_derived": have})
    if mismatches:
        raise AnalysisError(
            "re-deriving the committed control's headlines produced " + repr(mismatches)
            + "; a definition moved, so nothing derived by this module may be compared "
            "against the control until it is restored")
    return {"reproduces_control": True, "n_headlines_checked": len(got),
            "control_trace_sha256": sha256_of(_content(control_trace)),
            "derived_by": __name__}


_DIRECTION_HIGHER_IS_BETTER = (
    "write_success_rate", "n_write_successes", "n_long_bout_write_successes",
    "median_fraction_of_write_surviving", "n_fed")


def compare(control: Dict[str, Any], memory: Dict[str, Any]) -> Dict[str, Any]:
    """A directional, threshold-free comparison of two sets of headlines."""
    rows = []
    for key in sorted(set(control) | set(memory)):
        a, b = control.get(key), memory.get(key)
        direction = None
        if isinstance(a, (int, float)) and isinstance(b, (int, float)) \
                and not isinstance(a, bool) and not isinstance(b, bool):
            if b > a:
                direction = "higher"
            elif b < a:
                direction = "lower"
            else:
                direction = "unchanged"
        rows.append({"field": key, "control": a, "food_memory": b,
                     "direction": direction,
                     "higher_is_better": key in _DIRECTION_HIGHER_IS_BETTER})
    return {"rows": rows,
            "threshold": None, "verdict": None,
            "identical_trajectories_expected": False,
            "identical_trajectories_expected_because": (
                "the memory changes the value head, the value head scores the candidates, "
                "so the two organisms diverge from the first learned selection onward"),
            "interpretation": (
                "directional only; one deterministic run per condition at one seed, with no "
                "preregistered threshold to test against")}


def build_comparison(*, trace: Dict[str, Any], run_result: Dict[str, Any],
                     git_sha: str,
                     control_trace: Optional[Dict[str, Any]] = None,
                     control_run_result: Optional[Dict[str, Any]] = None,
                     derived_at_git_sha: Optional[str] = None) -> Dict[str, Any]:
    """The whole scalar-only comparison artifact, in its hashed envelope.

    Both sides carry their behaviour block, so the artifact answers the behavioural half of
    the comparison -- feeding by learned block, frozen-evaluation rate, capped time to food,
    collisions -- without a reader having to open two run results and pair them by hand.
    """
    from seed_world import phase3f_energy_memory as MEM
    from seed_world import phase3f_energy_retention as RT

    if control_trace is None:
        control_trace = read_control_trace()
    if control_run_result is None:
        control_run_result = read_control_run_result()
    control_check = assert_reproduces_control(control_trace)
    control_derived = derive(control_trace, control_run_result)
    memory_derived = derive(trace, run_result)

    content = {
        "schema": "phase3f_energy_food_memory_analysis",
        "schema_version": "phase3f-energy-food-memory-analysis-1.0",
        "experiment_id": cfg.EXPERIMENT_ID,
        "identity": MEM.FOOD_MEMORY_IDENTITY,
        "marker": cfg.DIAGNOSTIC_MARKER,
        "scientific": False,
        "verdict": None,
        "acceptance_threshold_defined": False,
        "authorizes_formal_campaign": False,
        "resolves_open_decisions": [],
        "source_git_sha": str(git_sha),
        # Where the derivation itself was run. Normally the same commit; it differs when a
        # committed trace is re-derived later, which is a re-reading of an unchanged
        # measurement and never a re-run of the organism.
        "derived_at_git_sha": (str(git_sha) if derived_at_git_sha is None
                               else str(derived_at_git_sha)),
        "organism_re_run_for_this_derivation": False,
        "source_trace_sha256": sha256_of(_content(trace)),
        "source_run_result_sha256": sha256_of(_content(run_result)),
        "control_artifacts": dict(MEM.CONTROL_RETENTION_ARTIFACTS),
        "control_run_result_sha256": sha256_of(_content(control_run_result)),
        "control_definitions_reproduced": control_check,
        "control_classification": CONTROL_HEADLINES["classification"],
        "derived_only": (
            "every field below is a deterministic re-derivation from a committed trace; "
            "nothing was re-run, re-fitted or re-tuned to produce it"),
        "control": control_derived,
        "food_memory": memory_derived,
        "headline_comparison": compare(headlines(control_derived),
                                       headlines(memory_derived)),
        "claim_boundary": MEM.CLAIM_BOUNDARY,
        "interpretation_limit": (
            "EXPLORATORY_DIAGNOSTIC_ONLY. One deterministic run per condition at one seed. "
            "It licenses no claim about general food-seeking competence, no population-level "
            "statement, and resolves neither O7 nor O8."),
    }
    RT.assert_scalar_only(content)
    return {"content": content, "manifest_sha256": sha256_of(content)}


def control_trace_path() -> str:
    """Where the committed control trace lives. Read-only, always."""
    import os

    from seed_world import phase3f_energy_retention as RT
    from seed_world import phase3f_energy_run as RUN
    return os.path.join(RUN.DEFAULT_OUT_DIR, RT.RETENTION_SUBDIR, RT.RETENTION_IDENTITY,
                        "attempt_001", RT.RETENTION_TRACE_FILE)


def control_run_result_path() -> str:
    """The committed control run result. Read-only, always."""
    import os

    from seed_world import phase3f_energy_run as RUN
    return os.path.join(os.path.dirname(control_trace_path()), RUN.RESULT_FILE)


def read_control_run_result() -> Dict[str, Any]:
    """Read the committed control run result, for its behaviour block."""
    from seed_world import phase3f_artifacts as ART
    return ART.read(control_run_result_path())


def read_control_trace() -> Dict[str, Any]:
    """Read the committed control trace and confirm it is the one that was published."""
    from seed_world import phase3f_artifacts as ART
    from seed_world import phase3f_energy_memory as MEM

    record = ART.read(control_trace_path())
    actual = sha256_of(record["content"])
    expected = MEM.CONTROL_RETENTION_ARTIFACTS["retention_trace_sha256"]
    if actual != expected:
        raise AnalysisError(
            "the committed control trace hashes to " + actual + ", not " + expected
            + "; the control changed and may not be compared against")
    return record


__all__ = [
    "LONG_BOUT_MIN_TRANSITIONS", "CHANCE_LIVED_ACTION_RANK", "CONTROL_HEADLINES",
    "AnalysisError", "population", "immediate_write", "retention_and_interference",
    "action_coupling", "value_head_movement", "behaviour", "derive", "headlines",
    "assert_reproduces_control", "compare", "build_comparison", "control_trace_path",
    "read_control_trace", "control_run_result_path", "read_control_run_result",
]
