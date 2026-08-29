"""The energy-foraging agent: one bout, one enforced order, one backward pass at the end.

Per transition, in exactly this order (amendment §5.4)::

    1. observe both eyes and encode      -> z_lr_t ; read the current energy
    2. integrate                         -> b_t
    3. choose a NOMINAL action causally, from currently available information alone
    4. compute the EFFECTIVE action from the current energy
    5. PREDICT with the CURRENT parameters, from the EFFECTIVE action
    6. act; the environment resolves contact from privileged state
    7. observe z_lr_t+1
    8. SCORE the pre-update prediction
    9. UPDATE the predictor once, from this transition alone
   10. store the lived transition; the value head is NOT updated here

and then, once, after the terminal event::

   11. one bounded backward Monte Carlo pass over the whole lived bout

Steps 4, 5, 10 and 11 are the difference from the historical loop.

**The effective action is the one that matters everywhere.** A candidate is anticipated as
the movement the body can actually make at its current energy, not as a nominal movement it
is too weak to execute, and the same effective action is what the physics applies and what
the predictor is trained on. Predicting a movement the body cannot make would teach the
forward model a world the agent does not live in.

**The value head learns only at the end.** During the bout it is read (to score candidates)
and never written, so no target computed from a later transition can influence an earlier
decision. The backward pass runs after the terminal verdict, which is exactly when the return
first exists.

**The fallback is patrol, never immobility.** Before any learned preference exists, and
whenever the candidate values are numerically tied or non-finite, the agent draws from the
unchanged non-directional random walk and keeps moving. An agent that stopped moving would
accumulate no experience and starve deterministically, and it would score beautifully on
energy conservation while doing so.

The order is the experiment, so it is enforced by a state machine rather than trusted to the
reading order of the code: ``updates_at_prediction`` must come out exactly ``0, 1, ..., n-1``.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import torch

from seed_world import phase3f_energy_body as BD
from seed_world import phase3f_energy_config as cfg
from seed_world import phase3f_energy_credit as CR
from seed_world import phase3f_energy_episodes as EP
from seed_world import phase3f_energy_memory as MEM
from seed_world import phase3f_energy_seeds as S
from seed_world import phase3f_integrator as IN
from seed_world import phase3f_predictor as PR
from seed_world import phase3f_value as VL
from seed_world import stage_b_model as M
from seed_world.policy import random_walk_action
from seed_world.provenance import round_field

PHASE_PREDICT: str = "awaiting_predict"
PHASE_SCORE: str = "awaiting_score"
PHASE_UPDATE: str = "awaiting_update"

#: Gradients flow through one integrator step, exactly as in the historical design.
BPTT_TRUNCATION: int = 1

SOURCE_FALLBACK: str = "fallback_patrol"
SOURCE_LEARNED: str = "learned_selection"
SOURCE_EXPLORE: str = "epsilon_explore"

#: Why the fallback fired, recorded so "the agent has not learned anything yet" and "the
#: value head produced garbage" are never the same row in a table.
FALLBACK_BOOTSTRAP: str = "bootstrap_no_learned_preference"
FALLBACK_TIE: str = "candidate_values_tied"
FALLBACK_NON_FINITE: str = "candidate_value_non_finite"


class CausalOrderViolation(RuntimeError):
    """The predict -> score -> update order was broken. Always a defect, never a result."""


class AgentError(RuntimeError):
    """An agent invariant broke."""


# ---------------------------------------------------------------------------
# The learned apparatus.
# ---------------------------------------------------------------------------

@dataclass
class ForagingAgent:
    """One condition's integrator, forward model and value head, plus their optimizers."""

    condition: str
    integrator: IN.BeliefModule
    forward_model: PR.Phase3FForwardModel
    value: VL.DriveValue
    predictor_optimizer: Optional[torch.optim.Optimizer]
    credit: CR.EpisodicValueLearner
    buffer: CR.EpisodeBuffer
    init_seed: int
    #: The agent's bounded episodic memory of feeding. Empty at birth, and empty for the
    #: registered learner, which has nothing to write into it.
    food_memory: MEM.OneSlotFoodMemory = field(default_factory=MEM.OneSlotFoodMemory)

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


def build_agent(condition: str, model_seed: int, *,
                food_memory: bool = False) -> ForagingAgent:
    """Build one condition's apparatus from its registered init seed.

    ``food_memory`` selects the exploratory bounded-memory condition
    (:mod:`seed_world.phase3f_energy_memory`): the value head is updated once per episode
    and the agent keeps its latest natural ``FED`` trajectory. It is ``False`` at every
    historical call site, and while it is ``False`` the constructed organism is the
    registered one — same three modules, same seeds, same optimizers, same learner.

    A new agent's memory is always empty: an organism that has not eaten has nothing to
    remember, and the flag chooses a learner, never a starting memory.
    """
    if condition not in cfg.LEARNED_CONDITIONS:
        raise AgentError(f"{condition!r} is not a learned condition")
    init = S.derive_seed(S.DOMAIN_INIT, condition=condition, model_seed=int(model_seed))
    # The torch initializers take a 32-bit-friendly stream; the derived 64-bit seed is folded
    # deterministically rather than truncated at a call site.
    torch_seed = int(init % (2 ** 31 - 1))
    # All three modules are born from this one registered seed. The integrator takes its own
    # scoped draw, so the agent no longer depends on ambient global RNG.
    integrator = IN.build_integrator(condition, seed=torch_seed)
    belief_dim = integrator.belief_dim
    forward_model = PR.build_predictor(belief_dim, seed=torch_seed)
    value = VL.build_value(belief_dim, seed=torch_seed)
    params = list(integrator.parameters()) + list(forward_model.parameters())
    optimizer = (torch.optim.AdamW(params, lr=cfg.PREDICTOR_LEARNING_RATE,
                                   weight_decay=cfg.WEIGHT_DECAY) if params else None)
    memory = MEM.OneSlotFoodMemory()
    credit = (MEM.AtomicFoodMemoryLearner(value, memory=memory) if food_memory
              else CR.EpisodicValueLearner(value))
    return ForagingAgent(condition=condition, integrator=integrator,
                         forward_model=forward_model, value=value,
                         predictor_optimizer=optimizer, credit=credit,
                         buffer=CR.EpisodeBuffer(), init_seed=int(model_seed),
                         food_memory=memory)


def clone_agent(agent: ForagingAgent) -> ForagingAgent:
    """A deep, independent copy sharing no storage with its source.

    The copy carries what the source remembers. A clone is the *same* organism at the same
    moment of its life, so forgetting its last food encounter here would make a frozen
    evaluation a different animal from the one that was trained.
    """
    twin = build_agent(agent.condition, agent.init_seed,
                       food_memory=isinstance(agent.credit, MEM.AtomicFoodMemoryLearner))
    twin.integrator.load_state_dict(copy.deepcopy(agent.integrator.state_dict()))
    twin.forward_model.load_state_dict(copy.deepcopy(agent.forward_model.state_dict()))
    twin.value.load_state_dict(copy.deepcopy(agent.value.state_dict()))
    twin.food_memory.restore(copy.deepcopy(agent.food_memory.state_dict()))
    if isinstance(twin.credit, MEM.AtomicFoodMemoryLearner):
        twin.credit.memory = twin.food_memory
    if twin.state_hashes() != agent.state_hashes():
        raise AgentError("the clone does not start from the source's exact weights")
    return twin


def freeze(agent: ForagingAgent) -> ForagingAgent:
    """A copy that cannot learn: eval mode, no gradients, no optimizer use.

    Its food memory is frozen too. Evaluation may *read* what the agent learned and what it
    remembers — that is the behaviour under test — but a write, a replacement or a clear
    during evaluation would let the frozen phase edit the organism it is measuring, so the
    copy's memory refuses all three.
    """
    twin = clone_agent(agent)
    for module in (twin.integrator, twin.forward_model, twin.value):
        module.eval()
        for p in module.parameters():
            p.requires_grad_(False)
    twin.food_memory.read_only = True
    return twin


# ---------------------------------------------------------------------------
# Candidate scoring over EFFECTIVE actions.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ScoredCandidate:
    """One candidate, with its nominal and effective forms and its value, named separately."""

    index: int
    nominal_turn: float
    nominal_forward: float
    effective_turn: float
    effective_forward: float
    translation_scale: float
    value: float

    def as_record(self) -> Dict[str, Any]:
        return {"index": int(self.index),
                "nominal_turn": round_field(self.nominal_turn),
                "nominal_forward": round_field(self.nominal_forward),
                "effective_turn": round_field(self.effective_turn),
                "effective_forward": round_field(self.effective_forward),
                "translation_scale": round_field(self.translation_scale),
                "value": round_field(self.value)}


def score_candidates(agent: ForagingAgent, *, belief: torch.Tensor, z_lr_t: torch.Tensor,
                     energy: float, prev_error: float,
                     candidates: Optional[Sequence[Tuple[float, float]]] = None
                     ) -> List[ScoredCandidate]:
    """Anticipate each candidate's perceptual consequence and value the state it reaches.

    ::

        a_eff(a)   = effective_action(a, E_t)          the movement the body can make
        z_hat(a)   = Forward(b_t, z_lr_t, a_eff(a))
        b_hat(a)   = Integrator(z_hat(a), [h_hat, a_eff(a), e_t], b_t)
        value(a)   = V_food(b_hat(a), h_hat)

    ``h_hat`` is the agent's own bodily dynamics evaluated for the **non-resolving** case: the
    agent does not get to assume a candidate resolves anything, which is exactly the
    assumption a progress signal would smuggle in. Every input is agent-accessible.
    """
    cand = list(candidates if candidates is not None else cfg.candidate_actions())
    h_hat = BD.hunger_of(BD.deplete(energy))
    scale = BD.translation_scale(energy)
    out: List[ScoredCandidate] = []
    with torch.no_grad():
        for i, nominal in enumerate(cand):
            BD.assert_not_idle(nominal)
            eff_turn, eff_forward = BD.effective_action(nominal, energy)
            action = torch.tensor([[float(eff_turn), float(eff_forward)]],
                                  dtype=torch.float32)
            z_hat = agent.forward_model(belief, z_lr_t, action)
            intero = IN.pack_interoceptive(h_hat, (float(eff_turn), float(eff_forward)),
                                           float(prev_error))
            b_hat = agent.integrator.step(z_hat, intero, belief)
            value = float(agent.value(b_hat, h_hat).item())
            out.append(ScoredCandidate(
                index=i, nominal_turn=float(nominal[0]), nominal_forward=float(nominal[1]),
                effective_turn=float(eff_turn), effective_forward=float(eff_forward),
                translation_scale=scale, value=value))
    return out


def select_candidate(scored: Sequence[ScoredCandidate], *,
                     tie_epsilon: float = cfg.VALUE_TIE_EPSILON
                     ) -> Tuple[Optional[ScoredCandidate], Optional[str], float]:
    """The highest-valued candidate, or ``None`` when the values cannot decide.

    Returns ``(choice, fallback_reason, margin)``. The margin is the gap between the best and
    second-best value and is reported whether or not the fallback fired, because "the agent
    chose confidently" and "the agent chose by a hair" are different observations.
    """
    if not scored:
        raise AgentError("no candidate actions to select from")
    values = [s.value for s in scored]
    if not all(np.isfinite(v) for v in values):
        return None, FALLBACK_NON_FINITE, float("nan")
    order = sorted(range(len(values)), key=lambda i: values[i], reverse=True)
    best, second = order[0], (order[1] if len(order) > 1 else order[0])
    margin = float(values[best] - values[second]) if len(order) > 1 else 0.0
    if margin <= float(tie_epsilon):
        return None, FALLBACK_TIE, margin
    return scored[best], None, margin


# ---------------------------------------------------------------------------
# The ordered loop.
# ---------------------------------------------------------------------------

class CausalLoop:
    """Enforces predict -> score -> update for one bout of one agent."""

    def __init__(self, agent: ForagingAgent, *, learning: bool):
        self.agent = agent
        self.learning = bool(learning)
        self.phase = PHASE_PREDICT
        self.n_predictions = 0
        self.n_updates = 0
        self.updates_at_prediction: List[int] = []
        self._pred: Optional[torch.Tensor] = None
        self._target: Optional[torch.Tensor] = None

    def predict(self, belief: torch.Tensor, z_lr_t: torch.Tensor,
                effective_action: torch.Tensor) -> torch.Tensor:
        if self.phase != PHASE_PREDICT:
            raise CausalOrderViolation(
                f"predict() called while {self.phase}; the order is predict -> score -> update")
        self.updates_at_prediction.append(self.n_updates)
        self._pred = self.agent.forward_model(belief, z_lr_t, effective_action)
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
        self._target = z_lr_t1
        self.phase = PHASE_UPDATE
        return float(residual)

    def update(self) -> Dict[str, Any]:
        """One predictor step, from this transition alone. The value head is not touched."""
        if self.phase != PHASE_UPDATE:
            raise CausalOrderViolation(
                f"update() called while {self.phase}; score the transition first")
        out: Dict[str, Any] = {"predictor_updated": False}
        if self.learning and self.agent.predictor_optimizer is not None:
            loss = M.binocular_loss(self._pred, self._target)
            if not torch.isfinite(loss):
                raise AgentError("non-finite prediction loss")
            opt = self.agent.predictor_optimizer
            opt.zero_grad(set_to_none=True)
            loss.backward(retain_graph=False)
            torch.nn.utils.clip_grad_norm_(
                [p for g in opt.param_groups for p in g["params"]], cfg.GRAD_CLIP_NORM)
            opt.step()
            out["predictor_updated"] = True
            out["prediction_loss"] = float(loss.detach().item())
        self.n_updates += 1
        self._pred = None
        self._target = None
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
                "value_updated_only_after_terminal_event": True,
                "scored_and_trained_tensor_identical": True}


# ---------------------------------------------------------------------------
# One bout.
# ---------------------------------------------------------------------------

@dataclass
class EpisodeTrace:
    """What one learned bout produced. God's-eye summary plus agent-side series."""

    outcome: EP.EpisodeOutcome
    residuals: List[float] = field(default_factory=list)
    beliefs: List[np.ndarray] = field(default_factory=list)
    z_left: List[np.ndarray] = field(default_factory=list)
    z_right: List[np.ndarray] = field(default_factory=list)
    decisions: List[Dict[str, Any]] = field(default_factory=list)
    backward_pass: Optional[Dict[str, Any]] = None
    ordering: Dict[str, Any] = field(default_factory=dict)
    fallback_reasons: Dict[str, int] = field(default_factory=dict)

    def as_record(self, *, keep_decisions: int = 3) -> Dict[str, Any]:
        rec = self.outcome.as_record()
        rec.update({
            "mean_residual": (round_field(float(np.mean(self.residuals)))
                              if self.residuals else None),
            "n_transitions_scored": len(self.residuals),
            "backward_pass": self.backward_pass,
            "fallback_reasons": dict(self.fallback_reasons),
            "decisions_sample": self.decisions[:int(keep_decisions)],
            "ordering_proof": self.ordering,
        })
        return rec


def _encode_pair(encoder, renderer, distances: Tuple[np.ndarray, np.ndarray]) -> np.ndarray:
    """Render and encode both eyes through the SAME pipeline, ordered (left, right)."""
    z_l = encoder.encode(renderer.render(distances[0]))
    z_r = encoder.encode(renderer.render(distances[1]))
    return np.concatenate([z_l, z_r]).astype(np.float32)


def run_foraging_episode(agent: ForagingAgent, env: EP.ForagingEnvironment, *, encoder,
                         renderer_for, role: str, episode: int, learning: bool,
                         bootstrap: bool,
                         epsilon: float = cfg.EXPLORATION_EPSILON,
                         keep_belief_samples: bool = False,
                         forced: Optional[EP.ForcedOutcome] = None,
                         record_kind: str = cfg.PROBE_RECORD_KIND,
                         observer: Optional[Any] = None) -> EpisodeTrace:
    """One energy-bounded foraging bout under the enforced causal order.

    ``bootstrap`` selects the natural-exposure regime: while it is true the agent moves by the
    unchanged non-directional patrol and **learns from the perceptual trajectory it lives**,
    but its actions never depend on a learned food direction. Afterwards it selects among the
    registered candidates, with probability ``epsilon`` of drawing from the same patrol.

    ``renderer_for`` maps a world to its strip renderer; the perception world changes every
    episode because the source moves.

    ``observer`` is an optional strictly passive reader
    (:mod:`seed_world.phase3f_energy_retention`). While it is ``None`` — which is every
    historical call site — the executed path is byte-for-byte the registered one. When it is
    present it is *told* what the loop already computed and never asked for anything, so it
    cannot reach the selected action, the trajectory or the terminal verdict.
    """
    EP.assert_forced_outcome_allowed(forced, record_kind)
    energy = EP.resolve_start_energy(forced)
    max_transitions = EP.resolve_horizon(forced)
    BD.assert_horizon_matches_energy(max_transitions, energy)
    loop = CausalLoop(agent, learning=learning)
    agent.buffer.reset()

    pol_rng = S.rng(S.DOMAIN_POLICY, role=role, world_seed=env.world_seed,
                    layout_id=env.layout_id, episode=int(episode))
    exp_rng = S.rng(S.DOMAIN_EXPLORE, role=role, world_seed=env.world_seed,
                    layout_id=env.layout_id, episode=int(episode), condition=agent.condition)
    # The evaluation fallback draws from a manifest-fixed stream (amendment O10), so a frozen
    # policy's residual stochasticity is reproducible rather than incidental.
    eval_rng = S.rng(S.DOMAIN_EVALUATION, role=role, world_seed=env.world_seed,
                     layout_id=env.layout_id, episode=int(episode))
    patrol_rng = eval_rng if (not learning and role == cfg.ROLE_EVALUATION) else pol_rng

    pose = env.start_pose(role=role, episode=int(episode))
    food = env.place(role=role, episode=int(episode), start=pose)
    world = env.perception_world(food)
    renderer = renderer_for(world)

    start_distance = env.food_distance(food, pose)
    action_prev = (0.0, 0.0)
    error_prev = 0.0
    belief = agent.integrator.initial(1)
    z_lr = torch.as_tensor(
        _encode_pair(encoder, renderer, env.distances(world, pose))).reshape(1, -1)

    trace = EpisodeTrace(outcome=None)      # type: ignore[arg-type]
    contact_at: Optional[int] = None
    energy_at_contact: Optional[float] = None
    n_collisions = n_zero = 0
    n_fallback = n_learned = n_explore = 0
    path = 0.0
    hunger_auc = 0.0
    outcome_name: Optional[str] = None
    fed = False
    t = -1

    for t in range(int(max_transitions)):
        hunger = BD.hunger_of(energy)
        hunger_auc += hunger

        # 2. integrate — fast accommodation, every transition, no weight change needed.
        intero = IN.pack_interoceptive(hunger, action_prev, error_prev)
        belief = agent.integrator.step(z_lr, intero, belief.detach())

        # 3. choose a NOMINAL action, causally.
        fallback_reason: Optional[str] = None
        margin: Optional[float] = None
        scored: List[ScoredCandidate] = []
        if bootstrap:
            nominal = random_walk_action(patrol_rng)
            source = SOURCE_FALLBACK
            fallback_reason = FALLBACK_BOOTSTRAP
        elif float(epsilon) > 0.0 and float(exp_rng.uniform(0.0, 1.0)) < float(epsilon):
            nominal = random_walk_action(patrol_rng)
            source = SOURCE_EXPLORE
        else:
            scored = score_candidates(agent, belief=belief.detach(), z_lr_t=z_lr,
                                      energy=energy, prev_error=error_prev)
            choice, fallback_reason, margin = select_candidate(scored)
            if choice is None:
                nominal = random_walk_action(patrol_rng)
                source = SOURCE_FALLBACK
            else:
                nominal = (choice.nominal_turn, choice.nominal_forward)
                source = SOURCE_LEARNED
        nominal = BD.assert_not_idle(nominal)

        # 4. the EFFECTIVE action the body can actually execute at this energy.
        applied = BD.apply_energy(nominal, energy)
        action_tensor = torch.tensor(
            [[float(applied.effective_turn), float(applied.effective_forward)]],
            dtype=torch.float32)

        # 5. predict with the CURRENT parameters, from the EFFECTIVE action.
        loop.predict(belief, z_lr, action_tensor)

        # 6. act; the environment resolves contact from privileged state.
        nxt, collided, realized = env.step_body(pose, applied.effective_turn,
                                                applied.effective_forward)
        contact = env.is_contact(food, nxt)
        if forced is not None and forced.kind == cfg.OUTCOME_FED \
                and t == int(forced.at_transition or 0):
            contact = True
        if forced is not None and forced.kind == cfg.OUTCOME_STARVED:
            contact = False

        # 7. observe the consequence.
        z_lr_next = torch.as_tensor(
            _encode_pair(encoder, renderer, env.distances(world, nxt))).reshape(1, -1)

        # 8. score the PRE-UPDATE prediction.
        residual = loop.score(z_lr_next)

        # 9. update the predictor once, from this transition alone.
        update_rec = loop.update()

        # 10. store the lived transition. The value head is NOT updated here.
        transition = BD.step(energy, contact=contact)
        agent.buffer.append(CR.LivedTransition(
            belief=belief.detach(), energy_t=transition.energy_t,
            hunger_t=transition.hunger_t,
            nominal_action=(applied.nominal_turn, applied.nominal_forward),
            effective_action=(applied.effective_turn, applied.effective_forward),
            prediction_error=residual))
        if observer is not None:
            # After the store, and before ``z_lr``/``error_prev`` advance below, so the
            # retained landmark inputs are exactly those the live selector consumed at t.
            observer.note_transition(t, belief=belief.detach(), z_lr=z_lr, energy=energy,
                                     prev_error=error_prev, nominal=nominal, source=source)

        decision = {"timestep": t, "source": source,
                    "residual": round_field(residual),
                    "energy_t": round_field(transition.energy_t),
                    "hunger_t": round_field(transition.hunger_t),
                    "action": applied.as_record(),
                    "collision": bool(collided),
                    "realized_translation": round_field(realized),
                    "fallback_reason": fallback_reason,
                    "value_margin": (None if margin is None or not np.isfinite(margin)
                                     else round_field(margin)),
                    "n_candidates": len(scored), **update_rec}
        if scored and source == SOURCE_LEARNED:
            decision["candidates"] = [s.as_record() for s in scored]
        trace.decisions.append(decision)
        trace.residuals.append(residual)
        if keep_belief_samples:
            z_flat = z_lr.detach().numpy().reshape(-1)
            half = len(z_flat) // 2
            trace.beliefs.append(belief.detach().numpy().reshape(-1).copy())
            trace.z_left.append(z_flat[:half].copy())
            trace.z_right.append(z_flat[half:].copy())

        n_collisions += int(collided)
        n_zero += int(realized <= 0.0)
        n_fallback += int(source == SOURCE_FALLBACK)
        n_learned += int(source == SOURCE_LEARNED)
        n_explore += int(source == SOURCE_EXPLORE)
        if fallback_reason is not None:
            trace.fallback_reasons[fallback_reason] = \
                trace.fallback_reasons.get(fallback_reason, 0) + 1
        path += realized
        action_prev = (applied.effective_turn, applied.effective_forward)
        error_prev = residual
        pose = nxt
        z_lr = z_lr_next

        if transition.fed:
            contact_at = t
            energy_at_contact = transition.energy_t
            outcome_name = cfg.OUTCOME_FED
            fed = True
            energy = transition.energy_t1
            break
        energy = transition.energy_t1
        if transition.starved:
            outcome_name = cfg.OUTCOME_STARVED
            break

    if outcome_name is None:
        raise AgentError(
            f"episode {episode} of {env.layout_id} ended after {t + 1} transitions with "
            "neither FED nor STARVED; there is no neutral timeout, so this is a defect in "
            "the derived horizon rather than a third outcome")

    # 11. exactly one bounded backward Monte Carlo pass over the lived bout.
    lived = agent.buffer.close()
    if learning and lived:
        # ``natural`` is the firewall between the scientific path and the forced fixtures the
        # smoke mode uses: a forced or synthetic outcome is passed through the update it
        # always had, and is refused entry to any memory downstream of it.
        trace.backward_pass = agent.credit.learn_from_episode(
            lived, fed=fed, outcome=outcome_name, natural=bool(forced is None),
            phase=str(role), episode_index=int(episode)).as_record()

    trace.outcome = EP.EpisodeOutcome(
        role=role, layout_id=env.layout_id, world_seed=env.world_seed, episode=int(episode),
        max_transitions=int(max_transitions), n_transitions=len(trace.residuals),
        outcome=outcome_name, fed=fed, transition_of_contact=contact_at,
        n_collisions=n_collisions, n_zero_displacement=n_zero, path_length=path,
        energy_at_contact=energy_at_contact, final_energy=energy,
        final_hunger=BD.hunger_of(energy), hunger_auc=hunger_auc,
        start_distance_to_food=start_distance, n_fallback=n_fallback,
        n_learned_selection=n_learned, n_epsilon_explore=n_explore,
        forced=(None if forced is None else forced.kind))
    trace.ordering = loop.ordering_proof()
    return trace


__all__ = [
    "PHASE_PREDICT", "PHASE_SCORE", "PHASE_UPDATE", "BPTT_TRUNCATION",
    "SOURCE_FALLBACK", "SOURCE_LEARNED", "SOURCE_EXPLORE",
    "FALLBACK_BOOTSTRAP", "FALLBACK_TIE", "FALLBACK_NON_FINITE",
    "CausalOrderViolation", "AgentError", "ForagingAgent", "build_agent", "clone_agent",
    "freeze", "ScoredCandidate", "score_candidates", "select_candidate", "CausalLoop",
    "EpisodeTrace", "run_foraging_episode",
]
