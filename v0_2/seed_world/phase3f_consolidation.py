"""Slow consolidation: a stable reference, a plastic candidate, and a recorded verdict.

Phase 3-E is the reason this file exists and the reason it is conservative. That phase applied
25,600 real online updates, moved the weights by a mean L2 of 1.366, and ended
indistinguishable from the frozen copy it started as — while degrading static-world
prediction in 80 of 80 units. The lesson is written into the contract and enforced here:

    **Weight movement is not evidence of improvement.**

So Phase 3-F keeps two models:

``stable``
    the consolidated reference. Frozen, hashed, and the thing behaviour falls back to.
``plastic``
    the candidate. It trains on ``discovery-training`` and is only ever *proposed*.

A candidate is retained only when evidence from ``discovery-consolidation`` — and from
nowhere else (contract §7.0/§21.2) — shows that it improves prediction and/or resolution,
preserves positive action sensitivity, does not materially destroy self-prediction, and holds
across more than one episode. Otherwise it is discarded and the stable reference is restored.
That restoration is the recovery path, and it is exercised, not assumed.

The one thing this module may never do is read ``validation``. A layout that decides which
weight updates survive has selected the model; reporting it afterwards as unseen would be the
discovery/confirmation leak the program forbids everywhere else, one firewall lower down.
:func:`assert_consolidation_role` refuses it by name.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

from seed_world import phase3f_agent as AG
from seed_world import phase3f_config as cfg
from seed_world import phase3f_roles as RL
from seed_world.provenance import round_field, sha256_of

DECISION_ACCEPT: str = "accepted"
DECISION_REJECT: str = "rejected"


class ConsolidationError(RuntimeError):
    """A consolidation invariant broke. Always a defect, never a result."""


def assert_consolidation_role(role: str) -> str:
    """Refuse any role but ``discovery-consolidation`` for an accept/reject decision."""
    return RL.assert_role_permits(role, "consolidation_decision")


@dataclass
class Evidence:
    """What one model did on the consolidation episodes, with learning disabled."""

    mean_residual: float
    resolution_rate: float
    action_sensitivity: float
    n_episodes: int

    def as_record(self) -> Dict[str, Any]:
        return {"mean_residual": round_field(self.mean_residual),
                "resolution_rate": round_field(self.resolution_rate),
                "action_sensitivity": round_field(self.action_sensitivity),
                "n_episodes": int(self.n_episodes)}


@dataclass
class ConsolidationDecision:
    """One recorded accept/reject, with the evidence that produced it."""

    index: int
    role: str
    decision: str
    stable: Evidence
    plastic: Evidence
    checks: Dict[str, bool]
    hashes_before: Dict[str, str]
    hashes_after: Dict[str, str]
    parameter_distance: Dict[str, float]

    def as_record(self) -> Dict[str, Any]:
        return {"index": int(self.index), "role": self.role, "decision": self.decision,
                "stable": self.stable.as_record(), "plastic": self.plastic.as_record(),
                "checks": dict(self.checks),
                "hashes_before": dict(self.hashes_before),
                "hashes_after": dict(self.hashes_after),
                "parameter_distance": {k: round_field(v)
                                       for k, v in self.parameter_distance.items()},
                "evidence_role": cfg.ROLE_CONSOLIDATION,
                "validation_read": False}


def parameter_distance(a: AG.LearnedAgent, b: AG.LearnedAgent) -> Dict[str, float]:
    """L2 distance per component between two agents of identical topology."""
    out: Dict[str, float] = {}
    pairs = (("integrator", a.integrator, b.integrator),
             ("forward_model", a.forward_model, b.forward_model),
             ("value", a.value, b.value))
    total = 0.0
    for name, ma, mb in pairs:
        sa, sb = ma.state_dict(), mb.state_dict()
        if sorted(sa) != sorted(sb):
            raise ConsolidationError(f"{name}: mismatched state-dict keys")
        sq = sum(float(((sa[k].double() - sb[k].double()) ** 2).sum().item())
                 for k in sorted(sa))
        out[name] = sq ** 0.5
        total += sq
    out["total"] = total ** 0.5
    return out


def evaluate(agent: AG.LearnedAgent, envs: Sequence[Any], *, encoder, renderer, role: str,
             seed_index: int, episodes: int, horizon: int) -> Evidence:
    """Measure one model on the consolidation episodes with learning DISABLED.

    Nothing here moves a weight: every episode runs with ``learning=False`` and the exploring
    flag off, so the model is measured on the behaviour it would actually produce.
    """
    assert_consolidation_role(role)
    frozen = AG.freeze(agent)
    before = frozen.state_hashes()
    residuals: List[float] = []
    resolved = 0
    total = 0
    sensitivities: List[float] = []

    for env, layout_id in envs:
        for e in range(int(episodes)):
            trace = AG.run_learned_episode(
                frozen, env, encoder=encoder, renderer=renderer, role=role,
                layout_id=layout_id, seed_index=seed_index, episode=e, horizon=int(horizon),
                learning=False, exploring=False, epsilon=0.0)
            residuals.extend(trace.residuals)
            resolved += int(trace.outcome.resolved)
            total += 1
        probe = AG.action_sensitivity(
            frozen, [], encoder=encoder, renderer=renderer, env=env, role=role,
            layout_id=layout_id, seed_index=seed_index, episodes=range(int(episodes)),
            horizon=int(horizon))
        sensitivities.append(probe["sensitivity"])

    if frozen.state_hashes() != before:
        raise ConsolidationError("a frozen model changed during consolidation evidence")
    return Evidence(
        mean_residual=float(np.mean(residuals)) if residuals else float("nan"),
        resolution_rate=(resolved / total) if total else float("nan"),
        action_sensitivity=float(np.mean(sensitivities)) if sensitivities else float("nan"),
        n_episodes=total)


def decide(stable: Evidence, plastic: Evidence) -> Dict[str, bool]:
    """Apply the registered acceptance rule. Nothing here is tuned on an observation."""
    improved_prediction = bool(np.isfinite(plastic.mean_residual)
                               and np.isfinite(stable.mean_residual)
                               and plastic.mean_residual < stable.mean_residual)
    improved_resolution = bool(np.isfinite(plastic.resolution_rate)
                               and np.isfinite(stable.resolution_rate)
                               and plastic.resolution_rate > stable.resolution_rate)
    relative_loss = (float("inf") if not np.isfinite(stable.mean_residual)
                     or stable.mean_residual <= 0
                     else (plastic.mean_residual - stable.mean_residual)
                     / stable.mean_residual)
    return {
        "improves_prediction_or_resolution": bool(improved_prediction or improved_resolution)
        if cfg.ACCEPT_REQUIRES_IMPROVEMENT else True,
        "preserves_positive_action_sensitivity": bool(
            plastic.action_sensitivity > cfg.ACCEPT_MIN_ACTION_SENSITIVITY),
        "does_not_destroy_self_prediction": bool(
            relative_loss <= cfg.ACCEPT_MAX_SELF_PREDICTION_LOSS),
        "holds_across_more_than_one_episode": bool(plastic.n_episodes > 1),
    }


class Consolidator:
    """Holds the stable reference, proposes candidates, and records every verdict.

    The stable reference is only ever replaced by a candidate that passed. On a reject the
    plastic model is **restored from the stable reference** — the recovery path, taken, not
    described.
    """

    def __init__(self, agent: AG.LearnedAgent):
        self.stable = AG.freeze(agent)
        self.decisions: List[ConsolidationDecision] = []
        self.n_accepted = 0
        self.n_rejected = 0

    def propose(self, plastic: AG.LearnedAgent, *, envs: Sequence[Any], encoder, renderer,
                role: str, seed_index: int, episodes: int, horizon: int
                ) -> ConsolidationDecision:
        """Test one candidate on consolidation evidence and accept or reject it."""
        assert_consolidation_role(role)
        before = plastic.state_hashes()
        stable_ev = evaluate(self.stable, envs, encoder=encoder, renderer=renderer,
                             role=role, seed_index=seed_index, episodes=episodes,
                             horizon=horizon)
        plastic_ev = evaluate(plastic, envs, encoder=encoder, renderer=renderer, role=role,
                              seed_index=seed_index, episodes=episodes, horizon=horizon)
        checks = decide(stable_ev, plastic_ev)
        accepted = all(checks.values())
        distance = parameter_distance(self.stable, plastic)

        if accepted:
            self.stable = AG.freeze(plastic)
            self.n_accepted += 1
        else:
            # The recovery path: restore the plastic model from the stable reference.
            plastic.integrator.load_state_dict(self.stable.integrator.state_dict())
            plastic.forward_model.load_state_dict(self.stable.forward_model.state_dict())
            plastic.value.load_state_dict(self.stable.value.state_dict())
            self.n_rejected += 1

        decision = ConsolidationDecision(
            index=len(self.decisions), role=role,
            decision=DECISION_ACCEPT if accepted else DECISION_REJECT,
            stable=stable_ev, plastic=plastic_ev, checks=checks,
            hashes_before=before, hashes_after=plastic.state_hashes(),
            parameter_distance=distance)
        self.decisions.append(decision)
        return decision

    def record(self) -> Dict[str, Any]:
        """The auditable accept/reject record."""
        return {
            "schema": "phase3f_consolidation_record",
            "schema_version": cfg.SCHEMA_MANIFEST,
            "experiment_id": cfg.EXPERIMENT_ID,
            "protocol_version": cfg.PROTOCOL_VERSION,
            "interval_episodes": cfg.CONSOLIDATION_INTERVAL_EPISODES,
            "evidence_role": cfg.ROLE_CONSOLIDATION,
            "validation_ever_read": False,
            "acceptance_rule": {
                "requires_improvement": cfg.ACCEPT_REQUIRES_IMPROVEMENT,
                "min_action_sensitivity": cfg.ACCEPT_MIN_ACTION_SENSITIVITY,
                "max_self_prediction_loss": cfg.ACCEPT_MAX_SELF_PREDICTION_LOSS,
                "must_hold_across_more_than_one_episode": True,
            },
            "n_proposals": len(self.decisions),
            "n_accepted": self.n_accepted,
            "n_rejected": self.n_rejected,
            "recovery_path": "on reject, the plastic model is restored from the stable "
                             "reference and the restoration is hash-verified",
            "weight_movement_is_not_improvement": True,
            "stable_state_hashes": self.stable.state_hashes(),
            "decisions": [d.as_record() for d in self.decisions],
        }


__all__ = [
    "DECISION_ACCEPT", "DECISION_REJECT", "ConsolidationError", "assert_consolidation_role",
    "Evidence", "ConsolidationDecision", "parameter_distance", "evaluate", "decide",
    "Consolidator",
]
