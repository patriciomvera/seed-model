"""The causal hunger diagnostic — exploratory, and deliberately without a verdict.

Amendment §12.2 requires a probe that addresses the first arrow of the causal chain,
``energy deficit -> search``, directly. Without it, a policy that ignores its own hunger
coordinate entirely and merely became a better wanderer would pass every other test in §3.3.

The construction is frozen by the amendment; the **acceptance threshold is open decision O8
and is not defined here**. Every artifact this module produces is stamped
``EXPLORATORY_DIAGNOSTIC_ONLY`` and states in its own body that it decides nothing.

The intervention, stated exactly:

* take beliefs from **causal lived trajectories** — states the agent actually reached by
  acting, never synthesized states it never occupied;
* hold the belief and the candidate action set **fixed**;
* vary **only** hunger, between ``0.25`` and ``0.75``, both inside the trained support
  (an episode traverses ``h`` from ``0.25`` to ``1.0``, so neither value is an extrapolation);
* report what changed: candidate values, the selected action, the action-value margin, and
  whether the fallback would have fired.

**Candidates are never labelled using food coordinates.** The probe reports whether *the
relative ordering and the margins* moved, not whether they moved "toward the food" — that
would require exactly the privileged geometry the whole design excludes. What "food-predictive"
means operationally is part of the open threshold decision, not something this module smuggles
in.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence

import numpy as np
import torch

from seed_world import phase3f_energy_body as BD
from seed_world import phase3f_energy_config as cfg
from seed_world.provenance import round_field, sha256_of

#: Fields that would let the probe label candidates by privileged geometry.
FORBIDDEN_LABELLING_FIELDS = (
    "food_position", "agent_food_distance", "agent_food_bearing", "agent_food_visible",
    "food_contact", "pose", "layout_id",
)


class DiagnosticError(RuntimeError):
    """A diagnostic invariant broke."""


def probe_belief(agent, belief: torch.Tensor, z_lr: torch.Tensor, *,
                 energy: float, prev_error: float = 0.0) -> Dict[str, Any]:
    """Score every candidate from one lived belief at one energy, with nothing else varying."""
    from seed_world import phase3f_energy_agent as AG

    scored = AG.score_candidates(agent, belief=belief, z_lr_t=z_lr, energy=energy,
                                 prev_error=prev_error)
    choice, fallback_reason, margin = AG.select_candidate(scored)
    values = [s.value for s in scored]
    order = list(np.argsort(values)[::-1])
    return {
        "energy": round_field(energy),
        "hunger": round_field(BD.hunger_of(energy)),
        "values": [round_field(v) for v in values],
        "selected_index": (None if choice is None else int(choice.index)),
        "selected_nominal": (None if choice is None else
                             [round_field(choice.nominal_turn),
                              round_field(choice.nominal_forward)]),
        "margin": (None if margin is None or not np.isfinite(margin)
                   else round_field(float(margin))),
        "fallback_would_fire": bool(choice is None),
        "fallback_reason": fallback_reason,
        "value_ranking": [int(i) for i in order],
        "value_spread": round_field(float(max(values) - min(values))),
        "mean_value": round_field(float(np.mean(values))),
    }


def _energy_for_hunger(hunger: float) -> float:
    """``E = 1 - h``, so intervening on hunger is intervening on the one bodily scalar."""
    return BD.check(float(cfg.ENERGY_MAX) - float(hunger))


def run_hunger_diagnostic(agent, samples: Sequence[Dict[str, Any]], *,
                          hunger_low: float = cfg.DIAGNOSTIC_HUNGER_LOW,
                          hunger_high: float = cfg.DIAGNOSTIC_HUNGER_HIGH
                          ) -> Dict[str, Any]:
    """Compare candidate preferences at two hunger levels, with everything else held fixed.

    ``samples`` are ``{"belief": tensor, "z_lr": tensor}`` records captured from lived
    trajectories. Each is probed twice; nothing but the hunger scalar differs between the two
    evaluations, so any difference in the output is attributable to it.

    Reports only. There is no pass, no fail and no threshold: that is open decision O8.
    """
    if not samples:
        raise DiagnosticError("the diagnostic needs at least one lived belief to probe")
    for sample in samples:
        bad = sorted(set(sample) & set(FORBIDDEN_LABELLING_FIELDS))
        if bad:
            raise DiagnosticError(
                f"a diagnostic sample carries privileged fields {bad}; candidates may never "
                "be labelled using food coordinates or god's-eye state")

    e_low, e_high = _energy_for_hunger(hunger_low), _energy_for_hunger(hunger_high)
    if not (cfg.HUNGER_INITIAL - 1e-12 <= hunger_low <= cfg.ENERGY_MAX
            and cfg.HUNGER_INITIAL - 1e-12 <= hunger_high <= cfg.ENERGY_MAX):
        raise DiagnosticError(
            f"hunger values {hunger_low} and {hunger_high} must lie inside the trained "
            f"support [{cfg.HUNGER_INITIAL}, {cfg.ENERGY_MAX}]; a value outside it would "
            "measure extrapolation, not causation")

    pairs: List[Dict[str, Any]] = []
    selection_changed = 0
    margin_deltas: List[float] = []
    spread_deltas: List[float] = []
    rank_changed = 0
    fallback_low = fallback_high = 0

    with torch.no_grad():
        for i, sample in enumerate(samples):
            belief = sample["belief"]
            z_lr = sample["z_lr"]
            prev_error = float(sample.get("prev_error", 0.0))
            low = probe_belief(agent, belief, z_lr, energy=e_low, prev_error=prev_error)
            high = probe_belief(agent, belief, z_lr, energy=e_high, prev_error=prev_error)
            changed = low["selected_index"] != high["selected_index"]
            selection_changed += int(changed)
            rank_changed += int(low["value_ranking"] != high["value_ranking"])
            fallback_low += int(low["fallback_would_fire"])
            fallback_high += int(high["fallback_would_fire"])
            if low["margin"] is not None and high["margin"] is not None:
                margin_deltas.append(float(high["margin"]) - float(low["margin"]))
            spread_deltas.append(float(high["value_spread"]) - float(low["value_spread"]))
            pairs.append({"sample": i, "low": low, "high": high,
                          "selection_changed": bool(changed)})

    n = len(samples)
    return {
        "schema": "phase3f_energy_hunger_diagnostic",
        "schema_version": cfg.SCHEMA_DIAGNOSTIC,
        "marker": cfg.DIAGNOSTIC_MARKER,
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "construction": {
            "belief_held_fixed": True,
            "candidate_set_held_fixed": True,
            "intervened_variable": "hunger (equivalently energy, since h = 1 - E)",
            "hunger_low": round_field(hunger_low),
            "hunger_high": round_field(hunger_high),
            "energy_low": round_field(e_low),
            "energy_high": round_field(e_high),
            "inside_trained_support": True,
            "beliefs_from_causal_lived_trajectories": True,
            "candidates_labelled_by_food_coordinates": False,
            "forbidden_labelling_fields": list(FORBIDDEN_LABELLING_FIELDS),
        },
        "n_samples": n,
        "results": {
            "n_selection_changed": selection_changed,
            "selection_change_rate": round_field(selection_changed / n),
            "n_ranking_changed": rank_changed,
            "ranking_change_rate": round_field(rank_changed / n),
            "mean_margin_delta_high_minus_low": (round_field(float(np.mean(margin_deltas)))
                                                 if margin_deltas else None),
            "mean_value_spread_delta_high_minus_low": (
                round_field(float(np.mean(spread_deltas))) if spread_deltas else None),
            "n_fallback_would_fire_low_hunger": fallback_low,
            "n_fallback_would_fire_high_hunger": fallback_high,
        },
        "pairs": pairs[:8],
        "acceptance_threshold_defined": cfg.DIAGNOSTIC_HAS_ACCEPTANCE_THRESHOLD,
        "verdict": None,
        "interpretation_limit": (
            "EXPLORATORY DIAGNOSTIC ONLY. This artifact reports what changed when hunger "
            "was intervened on and decides nothing. Its acceptance criterion is open "
            "decision O8 and must be preregistered before any formal interpretation. A "
            "non-zero selection-change rate is not evidence that hunger causes search; it is "
            "evidence that the hunger coordinate is not being ignored by the value head."),
    }


def build_diagnostic_manifest() -> Dict[str, Any]:
    """The hashed declaration of the probe's construction, and of its missing threshold."""
    content = {
        "schema": "phase3f_energy_diagnostic_manifest",
        "schema_version": cfg.SCHEMA_DIAGNOSTIC,
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "marker": cfg.DIAGNOSTIC_MARKER,
        "hunger_low": cfg.DIAGNOSTIC_HUNGER_LOW,
        "hunger_high": cfg.DIAGNOSTIC_HUNGER_HIGH,
        "both_inside_trained_support": True,
        "trained_support": [cfg.HUNGER_INITIAL, cfg.ENERGY_MAX],
        "belief_held_fixed": True,
        "candidate_set_held_fixed": True,
        "beliefs_from_causal_lived_trajectories": True,
        "candidates_labelled_by_food_coordinates": False,
        "reports": ["candidate values", "selected action", "action-value margin",
                    "value ranking", "fallback invocation"],
        "acceptance_threshold_defined": cfg.DIAGNOSTIC_HAS_ACCEPTANCE_THRESHOLD,
        "open_decision": "O8",
        "open_decision_detail": cfg.OPEN_DECISION_DETAIL["O8"],
        "blocks_formal_authorization": "O8" in cfg.OPEN_DECISIONS_BLOCKING_FORMAL,
    }
    return {"content": content, "manifest_sha256": sha256_of(content)}


__all__ = [
    "FORBIDDEN_LABELLING_FIELDS", "DiagnosticError", "probe_belief",
    "run_hunger_diagnostic", "build_diagnostic_manifest",
]
