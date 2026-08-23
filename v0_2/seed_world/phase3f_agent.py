"""The hunger-driven agent: one episode, one enforced order, two timescales.

Per transition, and in exactly this order:

    1. observe the two eyes and encode them  ->  z_lr_t
    2. integrate                             ->  b_t
    3. choose an action from b_t, h_t and the agent's own models
    4. PREDICT z_hat_t+1 with the CURRENT parameters
    5. act; the environment resolves contact from privileged state
    6. observe z_lr_t+1 and the resulting hunger change  ->  r_drive
    7. SCORE the pre-update prediction
    8. UPDATE the predictor once and the value head once, from this transition alone
    9. the updated parameters are used only from the NEXT transition onward

The order is the experiment, so it is enforced by a state machine
(:class:`CausalOrderViolation`) rather than trusted to the reading order of the code — the
Phase 3-E ``OnlineAccommodator`` discipline, carried forward and extended to cover the value
head. ``updates_at_prediction`` must come out exactly ``0, 1, ..., n-1``: a leaked update
makes an entry too large, a reused prediction makes one too small.

**Fast accommodation** is the belief update at step 2. It happens on every transition and
needs no weight change at all; it is the mechanism most likely to produce recovery after a
wrong anticipation.

**Slow consolidation** is elsewhere (:mod:`seed_world.phase3f_consolidation`), because Phase
3-E's lesson is not optional: 25,600 real updates moved the weights by a mean L2 of 1.366 and
bought a difference from the frozen anchor of -0.0004. **Weight movement is not evidence of
improvement.**

Gradients are truncated at the transition boundary: ``b_t`` is computed from a detached
``b_t-1``, so the integrator learns through one step. Bounded and recorded, not a silent
choice.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import torch

from seed_world import phase3f_config as cfg
from seed_world import phase3f_episodes as EP
from seed_world import phase3f_hunger as HG
from seed_world import phase3f_integrator as IN
from seed_world import phase3f_predictor as PR
from seed_world import phase3f_seeds as S
from seed_world import phase3f_value as VL
from seed_world import stage_b_model as M
from seed_world.policy import random_walk_action
from seed_world.provenance import round_field

PHASE_PREDICT: str = "awaiting_predict"
PHASE_SCORE: str = "awaiting_score"
PHASE_UPDATE: str = "awaiting_update"

#: Gradients flow through one integrator step. Recorded, never silent.
BPTT_TRUNCATION: int = 1


class CausalOrderViolation(RuntimeError):
    """The predict -> score -> update order was broken. Always a defect, never a result."""


class AgentError(RuntimeError):
    """An agent invariant broke."""


# ---------------------------------------------------------------------------
# The learned apparatus of one condition.
# ---------------------------------------------------------------------------

@dataclass
class LearnedAgent:
    """One condition's integrator, forward model and value head, plus their optimizers."""

    condition: str
    integrator: IN.BeliefModule
    forward_model: PR.Phase3FForwardModel
    value: VL.DriveValue
    predictor_optimizer: torch.optim.Optimizer
    value_learner: VL.DriveValueLearner
    init_seed: int

    @property
    def belief_dim(self) -> int:
        return int(self.integrator.belief_dim)

    def parameter_counts(self) -> Dict[str, int]:
        return {"integrator": self.integrator.parameter_count(),
                "forward_model": PR.parameter_count(self.forward_model),
                "value": VL.parameter_count(self.value),
                "total": (self.integrator.parameter_count()
                          + PR.parameter_count(self.forward_model)
                          + VL.parameter_count(self.value))}

    def state_hashes(self) -> Dict[str, str]:
        return {"integrator": M.state_dict_sha256(self.integrator.state_dict()),
                "forward_model": PR.state_hash(self.forward_model),
                "value": M.state_dict_sha256(self.value.state_dict())}

    def train(self) -> None:
        self.integrator.train()
        self.forward_model.train()
        self.value.train()

    def eval(self) -> None:
        self.integrator.eval()
        self.forward_model.eval()
        self.value.eval()


def build_agent(condition: str, seed: int) -> LearnedAgent:
    """Build one condition's apparatus from its registered init seed."""
    if condition not in cfg.LEARNED_CONDITIONS:
        raise AgentError(f"{condition!r} is not a learned condition")
    integrator = IN.build_integrator(condition, seed=seed)
    belief_dim = integrator.belief_dim
    forward_model = PR.build_predictor(belief_dim, seed=seed)
    value = VL.build_value(belief_dim, seed=seed)
    params = list(integrator.parameters()) + list(forward_model.parameters())
    optimizer = torch.optim.AdamW(params, lr=cfg.PREDICTOR_LEARNING_RATE,
                                  weight_decay=cfg.WEIGHT_DECAY) if params else None
    return LearnedAgent(condition=condition, integrator=integrator,
                        forward_model=forward_model, value=value,
                        predictor_optimizer=optimizer,
                        value_learner=VL.DriveValueLearner(value), init_seed=int(seed))


def clone_agent(agent: LearnedAgent) -> LearnedAgent:
    """A deep, independent copy — the stable reference, or a candidate to be tested.

    Built by deep-copying state dictionaries into freshly constructed modules rather than by
    aliasing, so the two share no storage and neither can be mutated by accident.
    """
    twin = build_agent(agent.condition, agent.init_seed)
    twin.integrator.load_state_dict(copy.deepcopy(agent.integrator.state_dict()))
    twin.forward_model.load_state_dict(copy.deepcopy(agent.forward_model.state_dict()))
    twin.value.load_state_dict(copy.deepcopy(agent.value.state_dict()))
    if twin.state_hashes() != agent.state_hashes():
        raise AgentError("the clone does not start from the source's exact weights")
    return twin


def freeze(agent: LearnedAgent) -> LearnedAgent:
    """Make a copy permanently frozen: no gradients, eval mode, no optimizer use."""
    twin = clone_agent(agent)
    for module in (twin.integrator, twin.forward_model, twin.value):
        module.eval()
        for p in module.parameters():
            p.requires_grad_(False)
    return twin


# ---------------------------------------------------------------------------
# The ordered loop.
# ---------------------------------------------------------------------------

class CausalLoop:
    """Enforces predict -> score -> update for one episode of one agent."""

    def __init__(self, agent: LearnedAgent, *, learning: bool):
        self.agent = agent
        self.learning = bool(learning)
        self.phase = PHASE_PREDICT
        self.n_predictions = 0
        self.n_updates = 0
        self.updates_at_prediction: List[int] = []
        self._pred: Optional[torch.Tensor] = None
        self._belief: Optional[torch.Tensor] = None
        self._z_lr: Optional[torch.Tensor] = None
        self._action: Optional[torch.Tensor] = None

    def predict(self, belief: torch.Tensor, z_lr_t: torch.Tensor,
                action: torch.Tensor) -> torch.Tensor:
        if self.phase != PHASE_PREDICT:
            raise CausalOrderViolation(
                f"predict() called while {self.phase}; the order is predict -> score -> update")
        self.updates_at_prediction.append(self.n_updates)
        self._pred = self.agent.forward_model(belief, z_lr_t, action)
        self._belief, self._z_lr, self._action = belief, z_lr_t, action
        self.n_predictions += 1
        self.phase = PHASE_SCORE
        return self._pred

    def score(self, z_lr_t1: torch.Tensor) -> float:
        """Score the PRE-UPDATE prediction. The scored tensor is the trained-on tensor."""
        if self.phase != PHASE_SCORE:
            raise CausalOrderViolation(
                f"score() called while {self.phase}; this transition has not been predicted")
        assert self._pred is not None
        residual = PR.per_transition_residual(
            self._pred.detach().numpy().reshape(-1), z_lr_t1.detach().numpy().reshape(-1))
        self.phase = PHASE_UPDATE
        self._target = z_lr_t1
        return float(residual)

    def update(self, *, belief_t1: torch.Tensor, hunger_t: float, hunger_t1: float,
               r_drive: float, terminal: bool) -> Dict[str, Any]:
        """One predictor step and one value step, from this transition alone."""
        if self.phase != PHASE_UPDATE:
            raise CausalOrderViolation(
                f"update() called while {self.phase}; score the transition first")
        out: Dict[str, Any] = {"predictor_updated": False, "value_updated": False}
        if self.learning:
            loss = M.binocular_loss(self._pred, self._target)
            if not torch.isfinite(loss):
                raise AgentError("non-finite prediction loss")
            opt = self.agent.predictor_optimizer
            if opt is not None:
                opt.zero_grad(set_to_none=True)
                loss.backward(retain_graph=False)
                torch.nn.utils.clip_grad_norm_(
                    [p for g in opt.param_groups for p in g["params"]], cfg.GRAD_CLIP_NORM)
                opt.step()
            out["predictor_updated"] = opt is not None
            out["prediction_loss"] = float(loss.detach().item())
            td = self.agent.value_learner.update(
                belief_t=self._belief.detach(), hunger_t=hunger_t, r_drive=r_drive,
                belief_t1=belief_t1.detach(), hunger_t1=hunger_t1, terminal=terminal)
            out["value_updated"] = True
            out["td"] = td.as_record()
        self.n_updates += 1
        self._pred = None
        self.phase = PHASE_PREDICT
        return out

    def ordering_proof(self) -> Dict[str, Any]:
        """Assert the recorded update counts prove the causal order, and return them."""
        expected = list(range(self.n_predictions))
        if self.updates_at_prediction != expected:
            first = next(i for i, (a, b) in enumerate(
                zip(self.updates_at_prediction, expected)) if a != b)
            raise CausalOrderViolation(
                f"prediction {first} was made after {self.updates_at_prediction[first]} "
                f"updates, expected {expected[first]}; the order broke")
        if self.n_updates != self.n_predictions:
            raise CausalOrderViolation(
                f"{self.n_updates} updates for {self.n_predictions} predictions")
        return {"n_predictions": self.n_predictions, "n_updates": self.n_updates,
                "updates_at_prediction_is_0_to_n_minus_1": True,
                "learning_enabled": self.learning,
                "scored_and_trained_tensor_identical": True}


# ---------------------------------------------------------------------------
# One episode.
# ---------------------------------------------------------------------------

@dataclass
class EpisodeTrace:
    """What one learned episode produced. God's-eye summary plus agent-side series."""

    outcome: EP.EpisodeOutcome
    residuals: List[float] = field(default_factory=list)
    r_drives: List[float] = field(default_factory=list)
    beliefs: List[np.ndarray] = field(default_factory=list)
    z_left: List[np.ndarray] = field(default_factory=list)
    z_right: List[np.ndarray] = field(default_factory=list)
    decisions: List[Dict[str, Any]] = field(default_factory=list)
    ordering: Dict[str, Any] = field(default_factory=dict)

    def as_record(self, *, keep_decisions: int = 3) -> Dict[str, Any]:
        rec = self.outcome.as_record()
        rec.update({
            "mean_residual": round_field(float(np.mean(self.residuals)))
            if self.residuals else None,
            "n_transitions_scored": len(self.residuals),
            "total_r_drive": round_field(float(sum(self.r_drives))),
            "positive_r_drive_count": int(sum(1 for r in self.r_drives if r > 0.0)),
            "decisions_sample": self.decisions[:int(keep_decisions)],
            "ordering_proof": self.ordering,
        })
        return rec


def _encode_pair(encoder, renderer, distances: Tuple[np.ndarray, np.ndarray]) -> np.ndarray:
    """Render and encode both eyes through the SAME pipeline, ordered (left, right)."""
    z_l = encoder.encode(renderer.render(distances[0]))
    z_r = encoder.encode(renderer.render(distances[1]))
    return np.concatenate([z_l, z_r]).astype(np.float32)


def run_learned_episode(agent: LearnedAgent, env: EP.EpisodeEnvironment, *, encoder,
                        renderer, role: str, layout_id: str, seed_index: int, episode: int,
                        horizon: int, learning: bool, exploring: bool,
                        epsilon: float = cfg.EXPLORATION_EPSILON,
                        keep_belief_samples: bool = False,
                        forced_resolution_step: Optional[int] = None) -> EpisodeTrace:
    """One episode of one learned agent, under the enforced causal order.

    ``exploring`` selects the bootstrap regime: while it is true the agent moves by the
    **unchanged random-walk policy** and learns from what happens; afterwards it selects among
    the registered candidates, with probability ``epsilon`` of drawing from the same unchanged
    walk instead. Random exploration is the bootstrap mechanism, never the final behaviour.

    ``forced_resolution_step`` is an ENGINEERING FIXTURE for the smoke only.
    """
    loop = CausalLoop(agent, learning=learning)
    pol_rng = S.rng(S.DOMAIN_POLICY, role=role, layout_id=layout_id, seed_index=seed_index,
                    episode=episode)
    exp_rng = S.rng(S.DOMAIN_EXPLORE, role=role, layout_id=layout_id,
                    seed_index=seed_index, episode=episode, condition=agent.condition)

    pose = env.start_pose(role=role, layout_id=layout_id, seed_index=seed_index,
                          episode=episode)
    start_distance = env.food_distance(pose)
    hunger = HG.initial_hunger()
    action_prev = (0.0, 0.0)
    error_prev = 0.0
    belief = agent.integrator.initial(1)

    z_lr = torch.as_tensor(_encode_pair(encoder, renderer, env.distances(pose))).reshape(1, -1)
    trace = EpisodeTrace(outcome=None)      # type: ignore[arg-type]
    steps_to_contact: Optional[int] = None
    n_collisions = 0
    path = 0.0
    t = 0

    for t in range(int(horizon)):
        # 2. integrate — fast accommodation, every transition, no weight change needed.
        intero = IN.pack_interoceptive(hunger, action_prev, error_prev)
        belief = agent.integrator.step(z_lr, intero, belief.detach())

        # 3. choose.
        if exploring or float(exp_rng.uniform(0.0, 1.0)) < float(epsilon):
            turn, forward = random_walk_action(pol_rng)
            decision = {"source": "random_walk_bootstrap" if exploring else "epsilon_explore"}
        else:
            scored = VL.score_candidates(
                belief=belief.detach(), hunger=hunger, prev_error=error_prev, z_lr_t=z_lr,
                forward_model=agent.forward_model, integrator=agent.integrator,
                value=agent.value,
                next_hunger_fn=lambda h: HG.next_hunger(h, resolved=False))
            best = VL.select_action(scored)
            turn, forward = best.turn, best.forward
            decision = {"source": "learned_selection",
                        "n_candidates": len(scored),
                        "selected": best.as_record(),
                        "candidates": [s.as_record() for s in scored]}
        action = torch.tensor([[float(turn), float(forward)]], dtype=torch.float32)

        # 4. predict with the CURRENT parameters.
        loop.predict(belief, z_lr, action)

        # 5. act; the environment resolves contact from privileged state.
        nxt, collided = env.step_body(pose, turn, forward)
        realized = float(np.hypot(nxt.x - pose.x, nxt.y - pose.y))
        contact = env.is_contact(nxt)
        if forced_resolution_step is not None and t == int(forced_resolution_step):
            contact = True

        # 6. observe the consequence and the resulting hunger change.
        z_lr_next = torch.as_tensor(
            _encode_pair(encoder, renderer, env.distances(nxt))).reshape(1, -1)
        hg = HG.step(hunger, resolved=contact)

        # 7. score the PRE-UPDATE prediction.
        residual = loop.score(z_lr_next)

        # 8. update once, from this transition alone.
        intero_next = IN.pack_interoceptive(hg.h_t1, (turn, forward), residual)
        with torch.no_grad():
            belief_next = agent.integrator.step(z_lr_next, intero_next, belief.detach())
        update_rec = loop.update(belief_t1=belief_next, hunger_t=hg.h_t,
                                 hunger_t1=hg.h_t1, r_drive=hg.r_drive, terminal=contact)

        decision.update({"timestep": t, "residual": round_field(residual),
                         "hunger_t": round_field(hg.h_t), "r_drive": round_field(hg.r_drive),
                         "collision": bool(collided), **{
                             k: v for k, v in update_rec.items() if k != "td"}})
        if "td" in update_rec:
            decision["td"] = update_rec["td"]
        trace.decisions.append(decision)
        trace.residuals.append(residual)
        trace.r_drives.append(hg.r_drive)
        if keep_belief_samples:
            trace.beliefs.append(belief.detach().numpy().reshape(-1).copy())
            trace.z_left.append(z_lr.detach().numpy().reshape(-1)[:cfg.LATENT_DIM_PER_EYE])
            trace.z_right.append(z_lr.detach().numpy().reshape(-1)[cfg.LATENT_DIM_PER_EYE:])

        path += realized
        n_collisions += int(collided)
        hunger = hg.h_t1
        action_prev = (turn, forward)
        error_prev = residual
        pose = nxt
        z_lr = z_lr_next
        belief = belief_next
        if contact:
            steps_to_contact = t
            break

    resolved = steps_to_contact is not None
    trace.outcome = EP.EpisodeOutcome(
        role=role, layout_id=layout_id, seed_index=seed_index, episode=episode,
        horizon=int(horizon), n_transitions=len(trace.residuals),
        outcome=EP.OUTCOME_RESOLVED if resolved else EP.OUTCOME_TRUNCATED, resolved=resolved,
        steps_to_contact=steps_to_contact, n_collisions=n_collisions, path_length=path,
        start_distance_to_food=start_distance, final_hunger=hunger,
        total_r_drive=float(sum(trace.r_drives)))
    trace.ordering = loop.ordering_proof()
    return trace


# ---------------------------------------------------------------------------
# Action sensitivity, with learning disabled.
# ---------------------------------------------------------------------------

def action_sensitivity(agent: LearnedAgent, traces: Sequence[EpisodeTrace], *,
                       encoder, renderer, env: EP.EpisodeEnvironment,
                       role: str, layout_id: str, seed_index: int,
                       episodes: Sequence[int], horizon: int) -> Dict[str, Any]:
    """Does knowing its own action still help the predictor? Measured on frozen weights.

    Replays each episode's own transitions with the correct action and with a deterministic
    permutation of the action sequence, on a frozen snapshot, and reports
    ``shuffled - correct``. Positive means the action channel survived.
    """
    frozen = freeze(agent)
    before = frozen.state_hashes()
    correct: List[float] = []
    shuffled: List[float] = []

    for episode in episodes:
        pose = env.start_pose(role=role, layout_id=layout_id, seed_index=seed_index,
                              episode=episode)
        rng = S.rng(S.DOMAIN_POLICY, role=role, layout_id=layout_id,
                    seed_index=seed_index, episode=episode)
        actions = [random_walk_action(rng) for _ in range(int(horizon))]
        perm = np.roll(np.arange(len(actions)), 1)
        hunger = HG.initial_hunger()
        action_prev, error_prev = (0.0, 0.0), 0.0
        belief = frozen.integrator.initial(1)
        z_lr = torch.as_tensor(
            _encode_pair(encoder, renderer, env.distances(pose))).reshape(1, -1)
        with torch.no_grad():
            for t, (turn, fwd) in enumerate(actions):
                intero = IN.pack_interoceptive(hunger, action_prev, error_prev)
                belief = frozen.integrator.step(z_lr, intero, belief)
                nxt, _ = env.step_body(pose, turn, fwd)
                z_next = torch.as_tensor(
                    _encode_pair(encoder, renderer, env.distances(nxt))).reshape(1, -1)
                a_ok = torch.tensor([[float(turn), float(fwd)]], dtype=torch.float32)
                s_turn, s_fwd = actions[int(perm[t])]
                a_sh = torch.tensor([[float(s_turn), float(s_fwd)]], dtype=torch.float32)
                correct.append(PR.per_transition_residual(
                    frozen.forward_model(belief, z_lr, a_ok).numpy().reshape(-1),
                    z_next.numpy().reshape(-1)))
                shuffled.append(PR.per_transition_residual(
                    frozen.forward_model(belief, z_lr, a_sh).numpy().reshape(-1),
                    z_next.numpy().reshape(-1)))
                hunger = HG.next_hunger(hunger, resolved=False)
                action_prev, error_prev = (turn, fwd), correct[-1]
                pose, z_lr = nxt, z_next
                if env.is_contact(nxt):
                    break

    if frozen.state_hashes() != before:
        raise AgentError("the frozen snapshot changed during a probe")
    e_c = float(np.mean(correct)) if correct else float("nan")
    e_s = float(np.mean(shuffled)) if shuffled else float("nan")
    return {"n_transitions": len(correct),
            "E_correct": round_field(e_c), "E_shuffled": round_field(e_s),
            "sensitivity": round_field(e_s - e_c),
            "adi": round_field(M.adi(e_c, e_s)),
            "positive": bool(e_s > e_c),
            "learning_disabled": True,
            "snapshot_unchanged": True}


__all__ = [
    "PHASE_PREDICT", "PHASE_SCORE", "PHASE_UPDATE", "BPTT_TRUNCATION",
    "CausalOrderViolation", "AgentError", "LearnedAgent", "build_agent", "clone_agent",
    "freeze", "CausalLoop", "EpisodeTrace", "run_learned_episode", "action_sensitivity",
]
