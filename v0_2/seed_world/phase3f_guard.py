"""The exposure-sufficiency guard: can the agent's own unguided walk ever find anything?

A predictor cannot fail to learn from a resolution it never experienced. Phase 3-E made that
mistake visible at the perceptual layer — 9.7% of moving transitions delivered any change at
all, and the resulting null could not distinguish "the agent cannot accommodate" from "the
agent never saw anything". Phase 3-F refuses to repeat it one layer up: before any weight
moves, the guard measures whether the **unchanged random walk** ever reaches the source.

"Reachable in principle" is explicitly not enough (contract §7). The online bridge is the
standing warning: without resets the bounded walk spent 81-83% of its transitions against the
boundary and realized about 48% of its intended distance. A source can be geometrically
reachable and still have effectively zero probability of accidental discovery.

**Predictor-free and learned-policy-free by construction.** This module imports no predictor,
no value head, no integrator and no learned policy, and :func:`assert_predictor_free` parses
its own source to prove it rather than promising it. Its only evidence is world geometry, the
unchanged policy, contact geometry, and episode bookkeeping.

**The ladder** (contract §7.2) resolves the horizon and the food radius together, one index,
first passing rung wins, every rung recorded whether it passed or not. Rung 0 is exactly the
shape the contract first fixed. No target is ever lowered: a ladder that exhausts fails.
"""

from __future__ import annotations

import ast
import inspect
import math
import sys
from typing import Any, Callable, Dict, List, Optional, Sequence

import numpy as np

from seed_world import phase3f_artifacts as ART
from seed_world import phase3f_config as cfg
from seed_world import phase3f_episodes as EP
from seed_world import phase3f_food as FOOD
from seed_world import phase3f_roles as RL
from seed_world import phase3f_seeds as S
from seed_world.provenance import round_field, sha256_of

#: Symbols whose mere appearance in this module would mean the guard consulted a model.
FORBIDDEN_SYMBOLS = (
    "torch", "predictor", "phase3f_predictor", "phase3f_value", "phase3f_integrator",
    "phase3f_policy", "stage_b_model", "phase3d_checkpoints", "phase3e_online",
    "residual", "checkpoint", "V_drive", "Q_drive", "state_dict", "forward_model",
)

STATUS_PASS: str = "PASS"
STATUS_FAIL: str = "EXPOSURE_INSUFFICIENT"


class ExposureGuardError(RuntimeError):
    """The guard was asked to do something that would make it not a guard."""


def _this_module():
    return sys.modules[__name__]


def assert_predictor_free() -> Dict[str, Any]:
    """Parse this module and assert it names no predictor, value head or learned policy.

    Executable rather than promised. Only identifiers, attributes and imports are inspected —
    string literals and docstrings are excluded on purpose, because this file has to be able
    to *say* "no predictor" without thereby failing its own check.
    """
    tree = ast.parse(inspect.getsource(_this_module()))
    used: set = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            used.add(node.id)
        elif isinstance(node, ast.Attribute):
            used.add(node.attr)
        elif isinstance(node, ast.Import):
            used.update(a.name for a in node.names)
            used.update(a.asname for a in node.names if a.asname)
        elif isinstance(node, ast.ImportFrom):
            used.add(node.module or "")
            used.update(a.name for a in node.names)
            used.update(a.asname for a in node.names if a.asname)
    hits = sorted(s for s in FORBIDDEN_SYMBOLS
                  if s in used or any(s in u.split(".") for u in used if u))
    if hits:
        raise ExposureGuardError(
            f"the exposure guard references forbidden symbols {hits}; it must decide from "
            "world geometry, the unchanged random-walk policy, contact geometry and episode "
            "bookkeeping alone")
    return {"module": __name__, "forbidden_symbols": list(FORBIDDEN_SYMBOLS),
            "referenced": False,
            "checked": "parsed source (identifiers, attributes, imports)"}


# ---------------------------------------------------------------------------
# The interval.
# ---------------------------------------------------------------------------

def wilson_interval(k: int, n: int, z: float = cfg.WILSON_Z) -> Dict[str, float]:
    """The Wilson score interval for ``k`` successes in ``n`` trials.

    Wilson rather than Wald because the rate is small and ``n`` is finite: the Wald interval
    misbehaves exactly in the regime this guard operates in, and an interval is the unit of
    evidence in this program (``V0_2_SCOPE.md``, method carried from v0.1).
    """
    n = int(n)
    if n <= 0:
        return {"point": float("nan"), "lower": 0.0, "upper": 1.0, "n": 0, "k": int(k)}
    p = float(k) / n
    denom = 1.0 + z * z / n
    centre = p + z * z / (2.0 * n)
    margin = z * math.sqrt(p * (1.0 - p) / n + z * z / (4.0 * n * n))
    return {"point": round_field(p),
            "lower": round_field(max(0.0, (centre - margin) / denom)),
            "upper": round_field(min(1.0, (centre + margin) / denom)),
            "n": n, "k": int(k)}


# ---------------------------------------------------------------------------
# One rung.
# ---------------------------------------------------------------------------

def measure_rung(bank: Sequence[RL.Phase3FLayout], *, role: str, horizon: int,
                 food_radius: float, episodes_per_cell: int,
                 seeds: Sequence[int] = cfg.SEEDS,
                 progress: Optional[Callable[[str], None]] = None) -> Dict[str, Any]:
    """Walk one rung's whole sample and report its statistics.

    Every episode is the unchanged random walk. Food contact is read as a god's-eye sidecar
    event and never enters the policy — which consumes only its own RNG and has no parameter
    that could accept one.
    """
    RL.assert_role_permits(role, "measure")
    layouts = RL.layouts_in_role(bank, role)
    per_layout: Dict[str, int] = {}
    per_cell: Dict[str, int] = {}
    steps: List[int] = []
    outcomes: List[EP.EpisodeOutcome] = []
    geometry: List[Dict[str, Any]] = []

    for entry in layouts:
        env = EP.build_environment(entry.world, entry.layout_id, food_radius)
        geometry.append(FOOD.contact_geometry_report(entry.world, env.food))
        per_layout[entry.layout_id] = 0
        for s in seeds:
            cell = f"{entry.layout_id}/{s}"
            per_cell[cell] = 0
            for e in range(int(episodes_per_cell)):
                out = EP.run_random_walk_episode(
                    env, role=role, layout_id=entry.layout_id, seed_index=int(s),
                    episode=e, horizon=int(horizon))
                outcomes.append(out)
                if out.resolved:
                    per_layout[entry.layout_id] += 1
                    per_cell[cell] += 1
                    steps.append(int(out.steps_to_contact))
        if progress:
            progress(f"[3f-guard] {role} {entry.layout_id}: "
                     f"{per_layout[entry.layout_id]} contacts")

    n = len(outcomes)
    k = sum(per_layout.values())
    interval = wilson_interval(k, n)
    cells_with_contact = sum(1 for v in per_cell.values() if v >= 1)
    return {
        "role": role,
        "horizon": int(horizon),
        "food_radius": round_field(float(food_radius)),
        "episodes_per_cell": int(episodes_per_cell),
        "n_layouts": len(layouts),
        "n_seeds": len(list(seeds)),
        "n_episodes": n,
        "n_contacts": k,
        "contact_rate": interval,
        "median_steps_to_contact": (round_field(float(np.median(steps))) if steps
                                    else None),
        "min_contacts_per_layout": (min(per_layout.values()) if per_layout else 0),
        "contacts_per_layout": dict(sorted(per_layout.items())),
        "n_cells": len(per_cell),
        "cells_with_contact": cells_with_contact,
        "cell_coverage": round_field(cells_with_contact / max(1, len(per_cell))),
        "episode_summary": EP.summarize(outcomes),
        "food_geometry": geometry,
    }


def evaluate_criterion(measurement: Dict[str, Any], *,
                       train_episodes: int = cfg.TRAIN_EPISODES) -> Dict[str, Any]:
    """Apply the four registered criteria of contract §7.2.1 exactly.

    No threshold is read from the measurement, and none is ever lowered: this function
    compares observations against the constants in ``phase3f_config`` and reports which of
    them held.
    """
    rate = measurement["contact_rate"]
    median = measurement["median_steps_to_contact"]
    expected = float(rate["lower"]) * int(train_episodes)
    checks = {
        "sufficiency_wilson_lower_ge_min": bool(
            rate["lower"] >= cfg.MIN_CONTACT_RATE_LOWER),
        "non_triviality_wilson_upper_le_max": bool(
            rate["upper"] <= cfg.MAX_CONTACT_RATE_UPPER),
        "non_triviality_median_steps_ge_min": bool(
            median is not None and median >= cfg.MIN_MEDIAN_STEPS_TO_CONTACT),
        "coverage_contacts_per_layout": bool(
            measurement["min_contacts_per_layout"] >= cfg.MIN_CONTACTS_PER_LAYOUT),
        "coverage_cells": bool(measurement["cell_coverage"] >= cfg.MIN_CELL_COVERAGE),
        "expected_resolutions_ge_floor": bool(expected >= cfg.MIN_EXPECTED_RESOLUTIONS),
    }
    return {
        "checks": checks,
        "passed": all(checks.values()),
        "failed_checks": sorted(k for k, v in checks.items() if not v),
        "thresholds": {
            "wilson_lower_min": cfg.MIN_CONTACT_RATE_LOWER,
            "wilson_upper_max": cfg.MAX_CONTACT_RATE_UPPER,
            "median_steps_min": cfg.MIN_MEDIAN_STEPS_TO_CONTACT,
            "contacts_per_layout_min": cfg.MIN_CONTACTS_PER_LAYOUT,
            "cell_coverage_min": cfg.MIN_CELL_COVERAGE,
            "expected_resolutions_floor": cfg.MIN_EXPECTED_RESOLUTIONS,
        },
        "expected_resolutions_in_training_exposure": round_field(expected),
        "train_episodes": int(train_episodes),
        "empirical_reachability": bool(measurement["n_contacts"] > 0),
        "thresholds_lowered": False,
    }


# ---------------------------------------------------------------------------
# The ladder.
# ---------------------------------------------------------------------------

def run_guard(bank: Optional[Sequence[RL.Phase3FLayout]] = None, *,
              episodes_per_cell: int = cfg.GUARD_EPISODES_PER_CELL,
              max_rungs: int = cfg.LADDER_MAX_RUNGS,
              train_episodes: int = cfg.TRAIN_EPISODES,
              seeds: Sequence[int] = cfg.SEEDS,
              confirm_consolidation: bool = True,
              progress: Optional[Callable[[str], None]] = None) -> Dict[str, Any]:
    """Climb the ladder on ``discovery-training`` and freeze the first passing rung.

    The ladder table is recorded in full whether it passed or not, so a later reader can see
    exactly what was tried. If it exhausts, the guard reports ``EXPOSURE_INSUFFICIENT`` and
    the run stops: the contract permits adjusting the bounded first-stage geometry before any
    learned-agent result, and forbids adding a direction signal, an approach reward, a
    proximity bonus or any privileged cue.
    """
    assert_predictor_free()
    bank = list(bank if bank is not None else RL.build_bank())

    rungs: List[Dict[str, Any]] = []
    selected: Optional[Dict[str, Any]] = None
    for k in range(int(max_rungs)):
        spec = cfg.ladder_rung(k)
        if progress:
            progress(f"[3f-guard] rung {k}: horizon={spec['horizon']} "
                     f"radius={spec['food_radius']}")
        measurement = measure_rung(
            bank, role=cfg.ROLE_TRAINING, horizon=spec["horizon"],
            food_radius=spec["food_radius"], episodes_per_cell=episodes_per_cell,
            seeds=seeds, progress=None)
        verdict = evaluate_criterion(measurement, train_episodes=train_episodes)
        rung = {"rung": k, "horizon": spec["horizon"], "food_radius": spec["food_radius"],
                "measurement": measurement, "verdict": verdict}
        rungs.append(rung)
        if progress:
            r = measurement["contact_rate"]
            progress(f"[3f-guard]   p={r['point']} [{r['lower']}, {r['upper']}] "
                     f"median={measurement['median_steps_to_contact']} "
                     f"minlay={measurement['min_contacts_per_layout']} "
                     f"-> {'PASS' if verdict['passed'] else 'fail: ' + ','.join(verdict['failed_checks'])}")
        if verdict["passed"]:
            selected = rung
            break

    consolidation: Optional[Dict[str, Any]] = None
    if selected is not None and confirm_consolidation:
        if progress:
            progress("[3f-guard] confirming on discovery-consolidation")
        consolidation = measure_rung(
            bank, role=cfg.ROLE_CONSOLIDATION, horizon=selected["horizon"],
            food_radius=selected["food_radius"],
            episodes_per_cell=cfg.CONSOLIDATION_EPISODES_PER_CELL, seeds=seeds)

    placements = {}
    if selected is not None:
        for entry in RL.layouts_in_role(bank, cfg.ROLE_TRAINING) + \
                RL.layouts_in_role(bank, cfg.ROLE_CONSOLIDATION) + \
                RL.layouts_in_role(bank, cfg.ROLE_EVALUATION):
            placements[entry.layout_id] = FOOD.place_food(
                entry.world, entry.layout_id, selected["food_radius"])

    status = STATUS_PASS if selected is not None else STATUS_FAIL
    content = {
        "schema": "phase3f_exposure_guard",
        "schema_version": cfg.SCHEMA_GUARD,
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "configuration_status": cfg.CONFIGURATION_STATUS,
        "status": status,
        "policy": {"source": "policy.random_walk_action",
                   "unchanged": True,
                   "max_turn_deg": 20.0, "min_forward": 0.2, "max_forward": 0.6,
                   "consumes": "the agent's own RNG only",
                   "reads_percept_or_pose_or_hunger": False},
        "predictor_free": assert_predictor_free(),
        "admissible_evidence": list(cfg.GUARD_ADMISSIBLE_EVIDENCE),
        "forbidden_evidence": list(cfg.GUARD_FORBIDDEN_EVIDENCE),
        "role_used_for_criterion": cfg.ROLE_TRAINING,
        "roles_never_opened": [cfg.ROLE_EVALUATION, cfg.ROLE_SEALED],
        "sample": {"layouts": cfg.N_TRAINING_LAYOUTS, "seeds": list(seeds),
                   "episodes_per_cell": int(episodes_per_cell),
                   "episodes": cfg.N_TRAINING_LAYOUTS * len(list(seeds))
                   * int(episodes_per_cell)},
        "ladder": {"table": list(cfg.ladder_table()),
                   "rule": "the first rung satisfying all criteria wins",
                   "rungs_run": len(rungs),
                   "targets_lowered": False},
        "rungs": rungs,
        "selected": (None if selected is None else
                     {"rung": selected["rung"], "horizon": selected["horizon"],
                      "food_radius": selected["food_radius"],
                      "contact_rate": selected["measurement"]["contact_rate"],
                      "median_steps_to_contact":
                          selected["measurement"]["median_steps_to_contact"],
                      "expected_resolutions_in_training_exposure":
                          selected["verdict"]["expected_resolutions_in_training_exposure"]}),
        "consolidation_confirmation": consolidation,
        "food_manifest": (None if selected is None else
                          FOOD.build_food_manifest(selected["food_radius"], placements)),
        "seed_rule": S.derivation_rule(),
        "encounter_probability_provided_to_agent": False,
        "contact_is_sidecar_only": True,
        "on_failure": ("adjust only the bounded first-stage exposure geometry or horizon "
                       "before any learned-agent result is observed; never add a direction "
                       "signal, an approach reward, a proximity bonus or a privileged cue"),
    }
    return {"content": content, "manifest_sha256": sha256_of(content)}


def guard_passed(record: Dict[str, Any]) -> bool:
    return record["content"]["status"] == STATUS_PASS


def resolved_shape(record: Dict[str, Any]) -> Dict[str, Any]:
    """The horizon and food radius the guard froze. Raises if the guard did not pass."""
    if not guard_passed(record):
        raise ExposureGuardError(
            "the exposure guard did not pass; no learned Phase 3-F agent may be trained or "
            "evaluated against an exposure that was never shown to contain resolutions")
    sel = record["content"]["selected"]
    return {"rung": sel["rung"], "horizon": int(sel["horizon"]),
            "food_radius": float(sel["food_radius"])}


__all__ = [
    "FORBIDDEN_SYMBOLS", "STATUS_PASS", "STATUS_FAIL", "ExposureGuardError",
    "assert_predictor_free", "wilson_interval", "measure_rung", "evaluate_criterion",
    "run_guard", "guard_passed", "resolved_shape",
]
