"""Learned drive value, temporal credit assignment, and action selection.

This module is where "the agent moves because something is missing" actually becomes an
action, and it is therefore the module with the most to prove. Two structural facts do most
of that proving:

**It imports no world.** No ``geometry``, no ``collision``, no ``layouts``, no
``phase3f_food``, no ``phase3f_episodes``. The action-selection path *cannot* read a
position, a distance, a bearing, a layout id or a food label, because it has no way to reach
one — the same guarantee ``instinct.py`` has held since v0.1, where the absence of the import
is the proof (``INSTINCT.md`` Gate A). :func:`assert_world_free` parses this module's own
source and asserts it.

**Its only food-linked input is a scalar the agent computed about its own body.**
``r_drive = max(0, h_t - h_t+1)`` arrives as a number. Nothing accompanies it: not what
resolved the need, not where, not whether an action helped.

The mechanism, fixed before any learned-agent result and never swept:

    V_drive(b_t, h_t)                                   one small MLP head
    TD(0):  target = r_drive + gamma * V(b_t+1, h_t+1)  bootstrapped, or 0 at a resolution
    score(a) = V_drive( Integrator(Forward(b_t, a), ...), h_hat )

A resolution **terminates** the episode, so its bootstrap is exactly zero and the value of
the states that led there is pulled up by the return rather than by any hand-written credit.
A horizon truncation is *not* terminal and bootstraps normally, so the horizon never teaches
the agent that time itself is fatal.
"""

from __future__ import annotations

import ast
import inspect
import sys
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np
import torch
import torch.nn as nn

from seed_world import phase3f_config as cfg
from seed_world.provenance import round_field, sha256_of

#: Modules whose mere appearance here would mean the action path could reach the world.
FORBIDDEN_MODULES = (
    "geometry", "collision", "layouts", "world", "raycasting", "binocular", "pose",
    "phase3f_food", "phase3f_episodes", "phase3d_layouts", "phase3f_roles",
    "phase3d_world", "phase3e_world", "render",
)


class DriveValueError(RuntimeError):
    """A drive-value invariant broke. Always a defect, never a result."""


def _this_module():
    return sys.modules[__name__]


def assert_world_free() -> Dict[str, Any]:
    """Parse this module and assert the action path cannot reach world state.

    Executable rather than promised, and identifiers-only so this file can *say* the word
    "world" in a docstring without failing its own check.
    """
    tree = ast.parse(inspect.getsource(_this_module()))
    used: set = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            used.add(node.id)
        elif isinstance(node, ast.Attribute):
            used.add(node.attr)
        elif isinstance(node, ast.Import):
            for a in node.names:
                used.update(a.name.split("."))
                if a.asname:
                    used.add(a.asname)
        elif isinstance(node, ast.ImportFrom):
            for part in (node.module or "").split("."):
                used.add(part)
            for a in node.names:
                used.add(a.name)
                if a.asname:
                    used.add(a.asname)
    hits = sorted(s for s in FORBIDDEN_MODULES if s in used)
    if hits:
        raise DriveValueError(
            f"the action-selection path references world modules {hits}; it must decide from "
            "the agent's own belief, hunger, model and error alone")
    return {"module": __name__, "forbidden_modules": list(FORBIDDEN_MODULES),
            "referenced": False,
            "checked": "parsed source (identifiers, attributes, imports)"}


# ---------------------------------------------------------------------------
# The value head.
# ---------------------------------------------------------------------------

class DriveValue(nn.Module):
    """``V_drive(b_t, h_t)`` — expected future endogenous hunger reduction.

    Small on purpose. Its inputs are the belief and the agent's own hunger, concatenated;
    there is no third input and no slot for one.
    """

    def __init__(self, belief_dim: int, hidden: int = cfg.VALUE_HIDDEN):
        super().__init__()
        self.belief_dim = int(belief_dim)
        self.net = nn.Sequential(
            nn.Linear(self.belief_dim + 1, int(hidden)), nn.GELU(),
            nn.Linear(int(hidden), int(hidden)), nn.GELU(),
            nn.Linear(int(hidden), 1),
        )

    def forward(self, belief: torch.Tensor, hunger: torch.Tensor) -> torch.Tensor:
        h = torch.as_tensor(hunger, dtype=torch.float32).reshape(belief.shape[0], 1)
        return self.net(torch.cat([belief, h], dim=-1)).reshape(-1)


def build_value(belief_dim: int, seed: int) -> DriveValue:
    """Construct the value head with deterministic, seed-controlled initialization."""
    torch.manual_seed(int(seed) + 104729)      # a fixed offset from the predictor's stream
    return DriveValue(belief_dim=int(belief_dim))


def parameter_count(module: nn.Module) -> int:
    return int(sum(p.numel() for p in module.parameters()))


# ---------------------------------------------------------------------------
# TD(0).
# ---------------------------------------------------------------------------

def td_target(r_drive: float, next_value: float, *, terminal: bool,
              discount: float = cfg.TD_DISCOUNT) -> float:
    """``r + gamma * V(next)``, or ``r`` alone when the transition terminated the episode.

    ``r_drive`` is the rectified endogenous signal and is the ONLY food-linked quantity that
    enters. A resolution terminates, so nothing is bootstrapped past it and the whole return
    of that episode is the hunger the agent actually shed.
    """
    if float(r_drive) < 0.0:
        raise DriveValueError(
            "r_drive must be non-negative; the signal is rectified at zero and has no "
            "negative branch (contract §21.1)")
    if terminal:
        return float(r_drive) + float(discount) * float(cfg.TERMINAL_BOOTSTRAP)
    return float(r_drive) + float(discount) * float(next_value)


@dataclass
class TDUpdate:
    """One recorded temporal-difference update."""

    value_before: float
    target: float
    td_error: float
    r_drive: float
    terminal: bool

    def as_record(self) -> Dict[str, Any]:
        return {"value_before": round_field(self.value_before),
                "target": round_field(self.target),
                "td_error": round_field(self.td_error),
                "r_drive": round_field(self.r_drive),
                "terminal": bool(self.terminal)}


class DriveValueLearner:
    """TD(0) on ``V_drive``, one transition at a time, strictly in order.

    There is no replay buffer, no shuffle and no second pass — nothing is even available to
    look ahead at. Each call consumes one transition the agent has just experienced and
    applies exactly one optimizer step.
    """

    def __init__(self, value: DriveValue, *, lr: float = cfg.VALUE_LEARNING_RATE):
        self.value = value
        self.optimizer = torch.optim.AdamW(value.parameters(), lr=float(lr),
                                           weight_decay=cfg.WEIGHT_DECAY)
        self.n_updates = 0
        self.updates: List[TDUpdate] = []

    def update(self, belief_t: torch.Tensor, hunger_t: float, r_drive: float,
               belief_t1: torch.Tensor, hunger_t1: float, *, terminal: bool) -> TDUpdate:
        """One TD(0) step from the agent's own experienced transition."""
        with torch.no_grad():
            next_v = (0.0 if terminal
                      else float(self.value(belief_t1.detach(), hunger_t1).item()))
        target = td_target(r_drive, next_v, terminal=terminal)
        v = self.value(belief_t, hunger_t)
        loss = 0.5 * (v - torch.tensor([target], dtype=torch.float32)).pow(2).mean()
        self.optimizer.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(self.value.parameters(), cfg.GRAD_CLIP_NORM)
        self.optimizer.step()
        self.n_updates += 1
        rec = TDUpdate(value_before=float(v.detach().item()), target=float(target),
                       td_error=float(target - v.detach().item()),
                       r_drive=float(r_drive), terminal=bool(terminal))
        self.updates.append(rec)
        return rec

    def summary(self) -> Dict[str, Any]:
        if not self.updates:
            return {"n_updates": 0}
        rewarded = [u for u in self.updates if u.r_drive > 0.0]
        return {
            "n_updates": self.n_updates,
            "n_rewarded_updates": len(rewarded),
            "n_zero_reward_updates": len(self.updates) - len(rewarded),
            "mean_abs_td_error": round_field(
                float(np.mean([abs(u.td_error) for u in self.updates]))),
            "mean_value": round_field(float(np.mean([u.value_before for u in self.updates]))),
            "max_r_drive": round_field(max(u.r_drive for u in self.updates)),
            "all_r_drive_non_negative": bool(all(u.r_drive >= 0.0 for u in self.updates)),
            "reward_only_on_terminal_resolution": bool(
                all(u.terminal for u in rewarded)),
        }


# ---------------------------------------------------------------------------
# Action selection.
# ---------------------------------------------------------------------------

@dataclass
class ScoredAction:
    """One candidate action, with every score component named separately."""

    index: int
    turn: float
    forward: float
    drive_value: float
    predicted_error: float
    total: float

    def as_record(self) -> Dict[str, Any]:
        return {"index": int(self.index), "turn": round_field(self.turn),
                "forward": round_field(self.forward),
                "drive_value": round_field(self.drive_value),
                "predicted_error": round_field(self.predicted_error),
                "total": round_field(self.total)}


def score_candidates(*, belief: torch.Tensor, hunger: float, prev_error: float,
                     z_lr_t: torch.Tensor, forward_model, integrator, value: DriveValue,
                     next_hunger_fn: Callable[[float], float],
                     candidates: Sequence[Tuple[float, float]] = None) -> List[ScoredAction]:
    """Anticipate each candidate's perceptual consequence and value the state it reaches.

        predicted_next_pair(a) = Forward(b_t, z_lr_t, a)
        b_hat(a)               = Integrator(predicted_next_pair(a), h_hat, a, e_t, b_t)
        score(a)               = V_drive(b_hat(a), h_hat)

    Every input is agent-accessible: the agent's own belief, its own hunger, its own last
    error, its own latents and its own models. ``next_hunger_fn`` is the agent's own
    interoceptive dynamics, evaluated for the non-resolving case — the agent does not get to
    assume a candidate resolves anything, which is exactly the assumption a progress signal
    would smuggle in.
    """
    from seed_world.phase3f_integrator import pack_interoceptive

    cand = list(candidates if candidates is not None else cfg.candidate_actions())
    h_hat = float(next_hunger_fn(float(hunger)))
    out: List[ScoredAction] = []
    with torch.no_grad():
        for i, (turn, fwd) in enumerate(cand):
            action = torch.tensor([[float(turn), float(fwd)]], dtype=torch.float32)
            z_hat = forward_model(belief, z_lr_t, action)
            intero = pack_interoceptive(h_hat, (float(turn), float(fwd)), float(prev_error))
            b_hat = integrator.step(z_hat, intero, belief)
            v = float(value(b_hat, h_hat).item())
            out.append(ScoredAction(index=i, turn=float(turn), forward=float(fwd),
                                    drive_value=v, predicted_error=float(prev_error),
                                    total=v))
    return out


def select_action(scored: Sequence[ScoredAction]) -> ScoredAction:
    """The highest-scoring candidate; ties broken by the fixed candidate order.

    There is no wall-avoidance rule, no ``if wall ahead, turn``, and no privileged progress
    term. The only thing separating candidates is what the agent's own model expects and what
    its own value head makes of it.
    """
    if not scored:
        raise DriveValueError("no candidate actions to select from")
    best = scored[0]
    for s in scored[1:]:
        if s.total > best.total + 1e-12:
            best = s
    return best


def build_value_manifest(belief_dim: int) -> Dict[str, Any]:
    """The hashed declaration of the credit-assignment mechanism."""
    module = build_value(belief_dim, seed=0)
    content = {
        "schema": "phase3f_value_manifest",
        "schema_version": cfg.SCHEMA_MANIFEST,
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "representation": cfg.VALUE_REPRESENTATION,
        "belief_dim": int(belief_dim),
        "hidden": cfg.VALUE_HIDDEN,
        "parameters": parameter_count(module),
        "rule": cfg.CREDIT_ASSIGNMENT_RULE,
        "discount": cfg.TD_DISCOUNT,
        "terminal_bootstrap": cfg.TERMINAL_BOOTSTRAP,
        "truncation_bootstraps": cfg.TRUNCATION_BOOTSTRAPS,
        "learning_rate": cfg.VALUE_LEARNING_RATE,
        "replay": cfg.REPLAY,
        "only_food_linked_signal": cfg.R_DRIVE_DEFINITION,
        "demonstrations": None,
        "privileged_state_labels": None,
        "successful_routes": None,
        "sweep": False,
        "action_selection": {
            "candidates": cfg.N_CANDIDATE_ACTIONS,
            "score": "V_drive(Integrator(Forward(b_t, z_t, a), ...), h_hat)",
            "components_named_separately": ["drive_value", "predicted_error"],
            "contains_progress_toward_source": False,
            "hard_coded_action_rules": None,
        },
        "world_free": assert_world_free(),
    }
    return {"content": content, "manifest_sha256": sha256_of(content)}


__all__ = [
    "FORBIDDEN_MODULES", "DriveValueError", "assert_world_free", "DriveValue", "build_value",
    "parameter_count", "td_target", "TDUpdate", "DriveValueLearner", "ScoredAction",
    "score_candidates", "select_action", "build_value_manifest",
]
