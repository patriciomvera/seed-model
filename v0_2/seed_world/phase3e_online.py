"""Causal online accommodation: predict, score, then — and only then — update.

Two copies of the same formally selected ``f_self`` walk the same stream, see the same
observations, receive the same actions, and are scored against the same targets:

``f_anchor``
    permanently frozen. It is the counterfactual "what if nothing had been learned", and it
    is what makes a falling residual attributable to the update rather than to the world
    getting easier.
``f_online``
    plastic from the very first transition. One optimizer step per transition, on that
    transition alone.

**The order is the experiment**, so it is enforced by a state machine rather than trusted to
the reading order of the code (:class:`CausalOrderViolation`). Per transition:

    observe z_t -> receive a_t -> predict -> observe z_t+1 -> score -> update -> next

:class:`OnlineAccommodator` refuses to score twice, refuses to update before scoring, and
refuses to predict again before updating. It also records, for every transition, how many
optimizer updates had been applied when that prediction was made — a series that must equal
``0, 1, 2, ... n-1`` exactly. A single leaked update would shift it, and a single evaluation
performed after training on its own sample would shift it the other way.

**No future access of any kind.** The loop consumes the stream strictly left to right, one
transition at a time. There is no batch, no shuffle buffer, no replay, and no second pass.
The action-shuffle probes run on snapshots with learning disabled, and their model state is
hashed before and after to prove it.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import numpy as np
import torch

from seed_world import phase3d_checkpoints as CK
from seed_world import phase3d_factorial as FA
from seed_world import phase3e_config as cfg
from seed_world import stage_b_model as M
from seed_world.phase3e_world import AccommodationStream
from seed_world.provenance import round_field

#: The loop's phases, in the only order they may occur.
PHASE_PREDICT: str = "awaiting_predict"
PHASE_SCORE: str = "awaiting_score"
PHASE_UPDATE: str = "awaiting_update"


class CausalOrderViolation(RuntimeError):
    """The predict -> score -> update order was broken. Always a defect, never a result."""


class AccommodationError(RuntimeError):
    """An online-accommodation invariant broke."""


# ---------------------------------------------------------------------------
# Cheap, per-transition evidence that the weights actually moved.
# ---------------------------------------------------------------------------

def parameter_witness(module: torch.nn.Module) -> float:
    """A scalar that moves whenever any optimizer step touches the parameters.

    Hashing 1.07 M parameters once per transition would cost more than the experiment runs
    for; this is their total L1 mass, accumulated in float64, instead. ``AdamW`` applies
    decoupled weight decay to **every** parameter on **every** step, so the witness moves on
    every real update and on nothing else — which is the property the ordering proof needs at
    per-transition resolution. The full canonical state hash is still recorded at the
    stream's start and end, where it is affordable.
    """
    return float(sum(p.detach().abs().sum(dtype=torch.float64).item()
                     for p in module.parameters()))


def parameter_distance(a: torch.nn.Module, b: torch.nn.Module) -> Dict[str, Any]:
    """Parameter-space distance between two modules of identical topology."""
    sa = a.state_dict()
    sb = b.state_dict()
    if sorted(sa) != sorted(sb):
        raise AccommodationError("cannot compare modules with different state-dict keys")
    sq = 0.0
    ref = 0.0
    max_abs = 0.0
    per_tensor: Dict[str, float] = {}
    for k in sorted(sa):
        d = (sa[k].detach().double() - sb[k].detach().double())
        sq += float((d * d).sum().item())
        ref += float((sa[k].detach().double() ** 2).sum().item())
        m = float(d.abs().max().item()) if d.numel() else 0.0
        per_tensor[k] = round_field(m)
        max_abs = max(max_abs, m)
    l2 = sq ** 0.5
    return {"l2_distance": round_field(l2), "max_abs_distance": round_field(max_abs),
            "relative_l2": round_field(l2 / (ref ** 0.5)) if ref > 0 else None,
            "n_tensors": len(sa), "max_abs_per_tensor": per_tensor,
            "changed": bool(max_abs > 0.0)}


def state_hash(module: torch.nn.Module) -> str:
    """The canonical model-state hash — the same function the campaign's records use."""
    return M.state_dict_sha256(module.state_dict())


# ---------------------------------------------------------------------------
# Building the two copies.
# ---------------------------------------------------------------------------

def build_online_copy(anchor: CK.FrozenPredictor) -> torch.nn.Module:
    """A plastic copy of the anchor's weights: same topology, same values, gradients on.

    Built by deep-copying the anchor's ``state_dict`` into a freshly constructed model rather
    than by un-freezing the anchor, so the anchor cannot be mutated by accident and the two
    modules share no storage.
    """
    module = M.BinocularResidualActionForwardModel(latent_dim=int(anchor.entry.latent_dim))
    module.load_state_dict(copy.deepcopy(anchor.module.state_dict()))
    module.train()
    for p in module.parameters():
        p.requires_grad_(True)
        p.grad = None
    if M.parameter_count(module) != M.parameter_count(anchor.module):
        raise AccommodationError("the online copy has a different parameter count")
    if state_hash(module) != state_hash(anchor.module):
        raise AccommodationError(
            "the online copy does not start from the anchor's exact weights")
    return module


def build_optimizer(module: torch.nn.Module) -> torch.optim.Optimizer:
    """A fresh optimizer, per stream, at the one fixed online learning rate.

    Same family, same weight decay and same gradient-clipping convention as formal ``f_self``
    training; the only change is the learning rate, fixed at ``0.1 x`` the authoritative
    offline base rate. There is no scheduler and no sweep.
    """
    return torch.optim.AdamW(module.parameters(), lr=cfg.ONLINE_LEARNING_RATE,
                             weight_decay=cfg.WEIGHT_DECAY)


# ---------------------------------------------------------------------------
# The ordered loop.
# ---------------------------------------------------------------------------

class OnlineAccommodator:
    """One plastic predictor walking one stream under an enforced predict/score/update order.

    The class holds no data beyond the current transition. It cannot look ahead because it is
    never given anything to look ahead at: :meth:`predict` receives one ``(z_t, a_t)`` and
    :meth:`score_and_update` receives one ``z_t+1``.
    """

    def __init__(self, module: torch.nn.Module, optimizer: torch.optim.Optimizer):
        self.module = module
        self.optimizer = optimizer
        self.phase = PHASE_PREDICT
        self.n_predictions = 0
        self.n_updates = 0
        self._pred: Optional[torch.Tensor] = None
        self.updates_at_prediction: List[int] = []
        self.witness_at_prediction: List[float] = []

    # -- step 3: predict with the CURRENT parameters ------------------------------

    def predict(self, z_t: np.ndarray, action: np.ndarray) -> torch.Tensor:
        if self.phase != PHASE_PREDICT:
            raise CausalOrderViolation(
                f"predict() called while {self.phase}; the order is predict -> score -> update")
        self.updates_at_prediction.append(self.n_updates)
        self.witness_at_prediction.append(parameter_witness(self.module))
        zt = torch.as_tensor(np.asarray(z_t, dtype=np.float32)).reshape(1, -1)
        ac = torch.as_tensor(np.asarray(action, dtype=np.float32)).reshape(1, -1)
        self._pred = self.module(zt, ac)
        self.n_predictions += 1
        self.phase = PHASE_SCORE
        return self._pred

    # -- steps 5 and 6: score the PRE-UPDATE prediction, then update once ----------

    def score_and_update(self, z_t1: np.ndarray) -> Dict[str, Any]:
        """Score this transition, then apply exactly one update from it.

        The scored prediction and the trained-on prediction are the **same tensor**, computed
        before any of this transition's gradient existed. That is what makes "never evaluate a
        sample after training on it" structural rather than procedural.
        """
        if self.phase != PHASE_SCORE:
            raise CausalOrderViolation(
                f"score_and_update() called while {self.phase}; the current transition has "
                "not been predicted yet")
        assert self._pred is not None
        target = torch.as_tensor(np.asarray(z_t1, dtype=np.float32)).reshape(1, -1)

        # 5. score the pre-update prediction.
        residual = float(FA.per_transition_error(
            self._pred.detach().numpy(), target.numpy())[0])
        loss = M.binocular_loss(self._pred, target)
        if not torch.isfinite(loss):
            raise AccommodationError("non-finite online prediction loss")

        # 6. update exactly once, from this transition alone.
        self.phase = PHASE_UPDATE
        self.optimizer.zero_grad(set_to_none=True)
        loss.backward()
        grads = [p.grad for p in self.module.parameters() if p.grad is not None]
        if not all(torch.isfinite(g).all() for g in grads):
            raise AccommodationError("non-finite gradient in the online update")
        grad_norm = float(torch.nn.utils.clip_grad_norm_(
            self.module.parameters(), cfg.GRAD_CLIP_NORM).item())
        self.optimizer.step()
        self.n_updates += 1
        self._pred = None
        self.phase = PHASE_PREDICT
        return {"residual": residual, "loss": float(loss.detach().item()),
                "grad_norm_before_clip": grad_norm}

    # -- the ordering proof -------------------------------------------------------

    def ordering_proof(self) -> Dict[str, Any]:
        """Assert the recorded update counts prove the causal order, and return them.

        ``updates_at_prediction`` must be exactly ``0, 1, ..., n-1``. Any update leaked into
        the scored transition would make an entry too large; any prediction reused across two
        transitions would make one too small.
        """
        expected = list(range(self.n_predictions))
        if self.updates_at_prediction != expected:
            first = next(i for i, (a, b) in enumerate(
                zip(self.updates_at_prediction, expected)) if a != b)
            raise CausalOrderViolation(
                f"prediction {first} was made after {self.updates_at_prediction[first]} "
                f"updates, expected {expected[first]}; the predict/score/update order broke")
        if self.n_updates != self.n_predictions:
            raise CausalOrderViolation(
                f"{self.n_updates} updates for {self.n_predictions} predictions; every "
                "transition must contribute exactly one update")
        moved = sum(1 for a, b in zip(self.witness_at_prediction[:-1],
                                      self.witness_at_prediction[1:]) if a != b)
        return {
            "n_predictions": self.n_predictions,
            "n_updates": self.n_updates,
            "updates_before_each_prediction": "0, 1, ..., n-1 (verified elementwise)",
            "updates_at_prediction_head": self.updates_at_prediction[:8],
            "updates_at_prediction_tail": self.updates_at_prediction[-8:],
            "one_update_per_transition": True,
            "scored_prediction_is_the_pre_update_prediction": True,
            "n_consecutive_predictions_with_moved_parameters": moved,
            "n_consecutive_prediction_pairs": max(self.n_predictions - 1, 0),
            "parameters_moved_between_every_consecutive_prediction": bool(
                moved == max(self.n_predictions - 1, 0)),
        }


# ---------------------------------------------------------------------------
# Action-sensitivity probes (learning disabled).
# ---------------------------------------------------------------------------

def _probe_permutation(n: int, *, split: str, layout_id: str, block: str) -> np.ndarray:
    perm, _record = FA.build_permutation(FA.SHUFFLE_FROM_SEED, int(n), split=split,
                                         layout_id=layout_id, block=block)
    return perm


def evaluate_probe(state: Dict[str, torch.Tensor], latent_dim: int, *,
                   z_t: np.ndarray, action: np.ndarray, z_t1: np.ndarray,
                   split: str, layout_id: str, block: str) -> Dict[str, Any]:
    """Correct-action vs shuffled-action error for one frozen snapshot. Never updates.

    The snapshot is loaded into a throwaway module in evaluation mode, run under
    ``torch.no_grad``, and hashed before and after — so "the probe did not train the model"
    is a measured fact rather than an argument about which function was called.
    """
    module = M.BinocularResidualActionForwardModel(latent_dim=int(latent_dim))
    module.load_state_dict(copy.deepcopy(state))
    module.eval()
    for p in module.parameters():
        p.requires_grad_(False)
        p.grad = None
    before = state_hash(module)

    n = int(np.asarray(z_t).shape[0])
    perm = _probe_permutation(n, split=split, layout_id=layout_id, block=block)
    shuffled = np.asarray(action)[perm]

    with torch.no_grad():
        pred_correct = module(torch.as_tensor(np.asarray(z_t, dtype=np.float32)),
                              torch.as_tensor(np.asarray(action, dtype=np.float32)))
        pred_shuffled = module(torch.as_tensor(np.asarray(z_t, dtype=np.float32)),
                               torch.as_tensor(np.asarray(shuffled, dtype=np.float32)))
    target = np.asarray(z_t1, dtype=np.float32)
    e_correct = M.nanmean(FA.per_transition_error(pred_correct.numpy(), target))
    e_shuffled = M.nanmean(FA.per_transition_error(pred_shuffled.numpy(), target))

    after = state_hash(module)
    if after != before:
        raise AccommodationError("the action-shuffle probe changed the model state")
    if any(p.grad is not None for p in module.parameters()):
        raise AccommodationError("the action-shuffle probe produced gradients")

    return {
        "n_transitions": n,
        "E_correct": e_correct,
        "E_shuffled": e_shuffled,
        "action_sensitivity": e_shuffled - e_correct,
        "action_sensitivity_positive": bool(e_shuffled > e_correct),
        "ADI": M.adi(e_correct, e_shuffled),
        "learning_disabled": True,
        "state_hash_unchanged": True,
        "state_sha256": after,
        "permutation_block": block,
    }


# ---------------------------------------------------------------------------
# One (checkpoint, layout, stream) unit.
# ---------------------------------------------------------------------------

@dataclass
class StreamResult:
    """Everything one online-accommodation unit produced."""

    checkpoint_identity: Dict[str, Any]
    layout_id: str
    split: str
    stream_id: int
    onset_step: int
    residual_online: np.ndarray = field(repr=False, default_factory=lambda: np.zeros(0))
    residual_anchor: np.ndarray = field(repr=False, default_factory=lambda: np.zeros(0))
    loss_online: np.ndarray = field(repr=False, default_factory=lambda: np.zeros(0))
    grad_norm: np.ndarray = field(repr=False, default_factory=lambda: np.zeros(0))
    post_reset: np.ndarray = field(repr=False, default_factory=lambda: np.zeros(0, dtype=bool))
    #: Per transition: did the object's own motion alter a ray the frozen encoder receives?
    #: God's-eye, from raycasting alone, and never a predictor input.
    aperture_change: np.ndarray = field(repr=False,
                                        default_factory=lambda: np.zeros(0, dtype=bool))
    ordering: Dict[str, Any] = field(default_factory=dict)
    integrity: Dict[str, Any] = field(default_factory=dict)
    probes: Dict[str, Any] = field(default_factory=dict)

    @property
    def unit_id(self) -> str:
        return (f"{self.checkpoint_identity['block_id']}|{self.layout_id}|"
                f"stream-{self.stream_id}")


def run_stream_unit(anchor: CK.FrozenPredictor, stream: AccommodationStream) -> StreamResult:
    """Run one checkpoint on one stream: two copies, one pass, strict order.

    Both models are initialised from the same formal checkpoint, receive the identical
    ``(z_t, a_t, z_t+1)`` at every step, and are scored on the identical targets. The anchor's
    canonical state hash is taken before and after and must not have moved; the online model's
    must have.
    """
    batch = stream.batch
    z_t = batch.z_t()
    z_t1 = batch.z_t1()
    actions = np.asarray(batch.action_t)
    n = len(batch)

    anchor_before = state_hash(anchor.module)
    anchor_fingerprint_before = anchor.fingerprint()
    online = build_online_copy(anchor)
    online_init = state_hash(online)
    initial_module = copy.deepcopy(online).eval()
    optimizer = build_optimizer(online)
    loop = OnlineAccommodator(online, optimizer)

    residual_online = np.empty(n, dtype=float)
    residual_anchor = np.empty(n, dtype=float)
    loss_online = np.empty(n, dtype=float)
    grad_norm = np.empty(n, dtype=float)
    onset_state: Optional[Dict[str, torch.Tensor]] = None

    for i in range(n):
        if i == int(stream.onset_step):
            onset_state = copy.deepcopy(online.state_dict())
        z = z_t[i]
        a = actions[i]
        y = z_t1[i]

        # The anchor sees the identical observation, action and target, and never changes.
        residual_anchor[i] = float(FA.per_transition_error(
            anchor.predict(z.reshape(1, -1), a.reshape(1, -1)), y.reshape(1, -1))[0])

        loop.predict(z, a)
        scored = loop.score_and_update(y)
        residual_online[i] = scored["residual"]
        loss_online[i] = scored["loss"]
        grad_norm[i] = scored["grad_norm_before_clip"]

    if onset_state is None:
        onset_state = copy.deepcopy(online.state_dict())
    final_state = copy.deepcopy(online.state_dict())

    ordering = loop.ordering_proof()
    anchor.assert_unchanged(since=anchor_fingerprint_before)
    anchor_after = state_hash(anchor.module)

    integrity = {
        "anchor": {"state_sha256_initial": anchor_before, "state_sha256_final": anchor_after,
                   "unchanged": bool(anchor_before == anchor_after),
                   "frozen": True, "in_evaluation_mode": not anchor.module.training,
                   "requires_grad_parameters": sum(
                       1 for p in anchor.module.parameters() if p.requires_grad),
                   "fingerprint_covers": ["parameters", "buffers", "mode", "gradient state"]},
        "online": {"state_sha256_initial": online_init,
                   "state_sha256_final": state_hash(online),
                   "changed": bool(online_init != state_hash(online)),
                   "initialised_from_the_same_checkpoint": bool(online_init == anchor_before),
                   "n_updates": loop.n_updates,
                   "distance_from_initialisation": parameter_distance(online, initial_module),
                   "distance_from_anchor": parameter_distance(online, anchor.module)},
        "optimizer": {"family": cfg.OPTIMIZER, "learning_rate": cfg.ONLINE_LEARNING_RATE,
                      "weight_decay": cfg.WEIGHT_DECAY,
                      "grad_clip_norm": cfg.GRAD_CLIP_NORM,
                      "batch_size": cfg.ONLINE_BATCH_SIZE, "scheduler": cfg.LR_SCHEDULER,
                      "state_reset_for_this_stream": True,
                      "n_optimizer_state_entries": len(optimizer.state)},
        "identical_experience": {
            "same_z_t": True, "same_action": True, "same_z_t1": True,
            "same_world_trajectory": True,
            "note": ("the two models read the same arrays in the same order; there is one "
                     "encoded stream per (layout, stream) and both models index it identically"),
        },
    }
    if not integrity["anchor"]["unchanged"]:
        raise AccommodationError("f_anchor changed during the stream")
    if not integrity["online"]["changed"]:
        raise AccommodationError("f_online did not change during the stream")

    latent_dim = int(anchor.entry.latent_dim)
    onset = int(stream.onset_step)
    probes: Dict[str, Any] = {}
    for label, state in (("pre_accommodation", onset_state), ("post_accommodation",
                                                              final_state)):
        probes[label] = {}
        for window, lo, hi in (("static_world", 0, onset), ("moving_world", onset, n)):
            if hi <= lo:
                continue
            probes[label][window] = evaluate_probe(
                state, latent_dim, z_t=z_t[lo:hi], action=actions[lo:hi], z_t1=z_t1[lo:hi],
                split=stream.split, layout_id=stream.layout_id,
                block=f"p3e-probe|{stream.stream_id}|{window}")
    probes["definition"] = {
        "pre_accommodation": ("the online model's parameters at the moment of motion onset - "
                              "after the static phase, before any moving-phase update"),
        "post_accommodation": "the online model's parameters at the end of the stream",
        "learning_disabled_during_probe": True,
        "probe_sets_are_this_stream's_own_transitions": True,
    }

    return StreamResult(
        checkpoint_identity=anchor.identity(), layout_id=stream.layout_id,
        split=stream.split, stream_id=int(stream.stream_id), onset_step=onset,
        residual_online=residual_online, residual_anchor=residual_anchor,
        loss_online=loss_online, grad_norm=grad_norm,
        post_reset=np.asarray([bool(r["post_reset"]) for r in stream.annotations], dtype=bool),
        aperture_change=np.asarray([bool(r.get("encoded_aperture_change", False))
                                    for r in stream.annotations], dtype=bool),
        ordering=ordering, integrity=integrity, probes=probes)


__all__ = [
    "PHASE_PREDICT", "PHASE_SCORE", "PHASE_UPDATE", "CausalOrderViolation",
    "AccommodationError", "parameter_witness", "parameter_distance", "state_hash",
    "build_online_copy", "build_optimizer", "OnlineAccommodator", "evaluate_probe",
    "StreamResult", "run_stream_unit",
]
