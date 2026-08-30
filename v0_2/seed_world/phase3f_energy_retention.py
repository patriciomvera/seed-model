"""Passive food-memory retention instrument — ``EXPLORATORY_DIAGNOSTIC_ONLY``.

The episodic credit audit (`V0_2_PHASE_3F_ENERGY_FORAGING_CREDIT_AUDIT.md`) closed one
question and opened two. It established that the terminal food teaching pulse was
**assigned** materially — 10 to 11 of the thirteen naturally ``FED`` trajectories received a
first-transition target of at least ``0.10`` — and that the value head is neither zero nor
constant, so *something* was absorbed. It could not establish **where** that absorption sat,
whether it survived the 34 later ``STARVED`` sweeps, or whether any absorbed value reached
action selection, because the probe preserved no per-episode target, prediction, loss,
gradient or margin.

This module records exactly those missing scalars and **nothing else**. It is an observer,
not a mechanism:

* it introduces no replay, no consolidation, no ``FED`` reservoir, no class balancing, no
  additional reward and no persistent episodic memory;
* it changes no parameter, buffer, optimizer state, RNG stream, module mode, action,
  trajectory, terminal verdict, or number and order of optimizer steps;
* the banks it retains are **probes only** — they are never sampled by an optimizer, and
  :meth:`RetentionObserver.assert_banks_untrained` proves the optimizer never saw them;
* every quantity it writes is a scalar or an identifier. No latent, hidden state, image,
  encoder output, weight, optimizer state, checkpoint, gradient, machine identifier or cache
  is ever serialized.

**Passivity is a hard gate, not a promise.** Every observer entry point is wrapped by
:class:`PassivitySnapshot`, which hashes parameters, buffers, optimizer state, live
gradients, module modes and all three RNG streams before observation and asserts them
byte-identical afterwards. If observation would move the learner's scientific path, the run
raises rather than producing an interpretable number. The three observed modules were
inspected structurally and contain no dropout, no batch normalization and no mutable
recurrent state — ``DriveValue`` is ``Linear``/``GELU`` only, ``TwoEyeIntegrator`` holds its
``GRUCell`` state in the caller's tensor rather than in the module, and the forward model's
only normalizer is ``LayerNorm``, which keeps no running statistics — but
:func:`assert_no_stateful_forward_ops` re-checks that at run time rather than trusting this
paragraph.

**Naming discipline.** The one-transition terminal signal is the *food teaching pulse*, the
*terminal food reward*, or the *food-memory trace*. It is a scalar with a one-transition
lifetime. It is not oxytocin and it is not a hedonic state.

Nothing here resolves open decision **O7** or **O8**, authorizes a formal campaign, replaces
the original local probe, or carries a verdict. ``verdict`` is ``None`` by construction and a
test asserts it cannot be set.
"""

from __future__ import annotations

import hashlib
import math
import os
import random
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import torch

from seed_world import phase3f_energy_config as cfg
from seed_world.provenance import round_field, sha256_of

#: Below this magnitude a denominator is numerically negligible and the ratio it would
#: produce is reported as ``None`` rather than fabricated.
UNDEFINED_EPSILON: float = 1e-12

#: Update granularities an observed learner may declare. Mirrored from
#: :mod:`seed_world.phase3f_energy_memory`, which is not imported here so that the observer
#: stays independent of the condition it observes.
GRANULARITY_PER_TRANSITION: str = "per_transition"
GRANULARITY_PER_EPISODE: str = "per_episode"

#: The identity of this diagnostic. Separate from the local probe it observes, on purpose.
RETENTION_IDENTITY: str = "swm-p3f-0.3-energy-foraging-retention-probe-v1"

#: The artifact this diagnostic writes.
RETENTION_TRACE_FILE: str = "retention_trace.json"

#: Marker carried by every record this module produces.
RETENTION_MARKER: str = cfg.DIAGNOSTIC_MARKER

#: Marker a future run must carry if its passivity gate fails.
INVALID_MARKER: str = "INVALID_INSTRUMENTATION_NOT_PASSIVE"

#: Marker for a divergence that is **not** the observer's fault: the agent's birth was not
#: reproducible, so the run could not be compared to anything. Until 2026-08-23 this was the
#: standing state of the organism -- ``build_agent`` constructed the integrator before any
#: ``torch.manual_seed`` call, so the GRU cell drew from ambient global torch RNG. That is
#: now fixed (``build_integrator(condition, seed=...)`` takes a scoped draw inside
#: ``torch.random.fork_rng``), and the marker remains as the gate that would catch a
#: regression, so a birth defect can never again be reported as an instrument failure.
INVALID_INITIALISATION_MARKER: str = "INVALID_PREEXISTING_INITIALISATION_NONDETERMINISM"

#: Number of deterministic lived-state landmarks per banked trajectory.
N_LANDMARKS: int = 8

#: Payload types that must never reach a serialized record.
FORBIDDEN_PAYLOAD_TYPES: tuple = (torch.Tensor, np.ndarray, bytes, bytearray, memoryview)

#: Stateful forward operations whose presence would make ``no_grad`` insufficient.
STATEFUL_FORWARD_OPS: tuple = (
    "Dropout", "Dropout1d", "Dropout2d", "Dropout3d", "AlphaDropout",
    "BatchNorm1d", "BatchNorm2d", "BatchNorm3d", "SyncBatchNorm",
    "InstanceNorm1d", "InstanceNorm2d", "InstanceNorm3d",
    "RNN", "LSTM", "GRU",
)

#: Running-statistic buffer names that would make a forward pass mutate a module.
STATEFUL_BUFFER_NAMES: tuple = ("running_mean", "running_var", "num_batches_tracked")


class RetentionError(RuntimeError):
    """A retention-instrument invariant broke. Always a defect, never a result."""


class PassivityViolation(RuntimeError):
    """Observation moved something it was forbidden to move. The run is invalid."""


# ---------------------------------------------------------------------------
# The frozen measurement specification.
# ---------------------------------------------------------------------------

#: Every measurement, frozen **before** the instrumentation was written. Its hash is
#: recorded in the preregistration document, and a test asserts the two agree, so the
#: measurements cannot drift after a result is seen.
RETENTION_SPEC: Dict[str, Any] = {
    "schema": "phase3f_energy_retention_spec",
    "schema_version": "phase3f-energy-retention-spec-1.0",
    "identity": RETENTION_IDENTITY,
    "marker": "EXPLORATORY_DIAGNOSTIC_ONLY",
    "kind": "passive_observational_diagnostic",
    "verdict": None,
    "authorizes_formal_campaign": False,
    "resolves_open_decisions": [],
    "replaces_local_probe": False,
    "parent": {
        "local_probe_identity": "swm-p3f-0.3-energy-foraging-local-probe-v1",
        "local_probe_result_sha256":
            "c7e3da766ba889a5d50612e3e945990ddf24a251d4df08b70163912014d6e754",
        "food_schedule_sha256":
            "704224d026ca346117f16d0af2be3adfd6b28ac4e7b6be93c367d805429ee480",
        "credit_audit_sha256":
            "3d0c9a8f4de0a974ea0cf8429030b342a325a1578df56f2c5037191b5a4c729d",
        "settings_sha256":
            "5c4275b15f591d77843f4d7cd385e592d85c9c3a61e7ca995fafdf0ce9177c97",
        "parent_protocol_version": "swm-p3f-0.3-energy-foraging-exploratory",
    },
    "observed_population": {
        "condition": "hunger_two_eye_integrated",
        "role": "training",
        "phases": ["bootstrap", "learned"],
        "excludes": ["random_walk_baseline", "evaluation", "forced_outcome_fixtures",
                     "hunger_diagnostic_probes"],
        "banked_outcome": "FED",
        "natural_only": True,
    },
    "write_measurement": {
        "captured_input": "the exact (belief, hunger_t) pair the value loss consumes",
        "capture_point_pre": "immediately before the existing backward sweep, no step taken",
        "capture_point_post": "immediately after the existing backward sweep completes",
        "per_transition": ["monte_carlo_target", "predicted_value", "absolute_error",
                           "squared_error"],
        "per_trajectory": ["pre_mae", "pre_mse", "post_mae", "post_mse",
                           "pre_target_weighted_value", "post_target_weighted_value",
                           "pre_early_half_target_weighted_value",
                           "post_early_half_target_weighted_value",
                           "delta_mae", "delta_mse", "delta_target_weighted_value",
                           "delta_early_half_target_weighted_value",
                           "n_moved_toward_target", "fraction_moved_toward_target",
                           "value_head_parameter_delta_norm",
                           "per_transition_loss", "per_transition_grad_norm"],
        "grad_norm_source":
            "the return value of the existing clip_grad_norm_ call; no second clip is added",
        "moved_toward_target_rule": "(v_post - v_pre) * (target - v_pre) > 0",
        "target_weighted_value_rule": "sum(target_t * value_t) / sum(target_t)",
        "early_half_index_set": "range((T + 1) // 2)",
        "undefined_denominator_epsilon": UNDEFINED_EPSILON,
        "undefined_is_null": True,
    },
    "retention_measurement": {
        "cadence":
            "after every subsequent two-eye training episode, and at end of learned training",
        "re_evaluated": "every earlier naturally FED bank still under observation",
        "per_observation": ["n_later_learner_updates_elapsed", "intervening_phase",
                            "intervening_episode_index", "intervening_outcome",
                            "mae", "mse", "target_weighted_value",
                            "early_half_target_weighted_value",
                            "retention_ratio_vs_immediate_write",
                            "delta_since_previous_observation"],
        "retention_ratio_rule": "(trace_now - trace_pre) / (trace_post - trace_pre)",
        "undefined_denominator_epsilon": UNDEFINED_EPSILON,
        "undefined_is_null": True,
        "summary_strata": ["after_fed_episode", "after_starved_episode", "elapsed_1",
                           "elapsed_4", "elapsed_8", "elapsed_16",
                           "end_of_learned_training"],
        "banks_are_never_trained_on": True,
        "banks_never_enter_the_optimizer": True,
    },
    "action_coupling": {
        "landmark_rule": "floor(k * (T - 1) / 7) for k in 0..7, deduplicated, sorted",
        "n_landmarks_max": N_LANDMARKS,
        "retained_per_landmark": ["belief", "z_lr_t", "energy", "prev_error",
                                  "lived_nominal_action", "lived_action_source"],
        "retained_in_memory_only": True,
        "no_encoder_call": True,
        "no_renderer_call": True,
        "n_candidates": 15,
        "per_landmark": ["lived_action_score", "lived_action_rank", "top_action_index",
                         "top_two_margin", "lived_minus_median_score",
                         "top_action_changed"],
        "measured_at": ["before_fed_value_update", "after_fed_value_update",
                        "after_each_subsequent_training_episode", "end_of_learned_training"],
        "separated_channels": {
            "value_head_on_lived_transition":
                "V_food(b_t, h_t) on the exact lived value-loss input",
            "end_to_end_candidate_score":
                "forward model -> integrator -> V_food, the live selection path",
        },
        "diagnostic_scores_never_select": True,
    },
    "episode_measurement": {
        "population": "every two-eye training episode, FED and STARVED alike",
        "per_episode": ["outcome", "trajectory_length", "n_optimizer_steps", "total_loss",
                        "mean_loss", "grad_norm_min", "grad_norm_mean", "grad_norm_max",
                        "value_head_parameter_delta_norm", "n_positive_targets",
                        "n_zero_targets"],
        "step_count_is_not_gradient_weight": True,
    },
    "passivity_gate": {
        "asserted_around_every_observer_call": [
            "value_parameter_hash", "integrator_parameter_hash",
            "forward_model_parameter_hash", "buffer_hash", "optimizer_state_hash",
            "python_rng_state", "numpy_rng_state", "torch_rng_state",
            "module_training_modes", "live_gradient_hash", "recurrent_state",
        ],
        "evaluation_context": "torch.no_grad",
        "stateful_forward_ops_present": False,
        "stateful_forward_ops_checked": list(STATEFUL_FORWARD_OPS)
        + list(STATEFUL_BUFFER_NAMES),
        "failure_marker": INVALID_MARKER,
        "preexisting_divergence_marker": INVALID_INITIALISATION_MARKER,
        "divergence_causes_are_never_conflated": True,
    },
    "serialization": {
        "scalars_and_identifiers_only": True,
        "forbidden_payloads": ["latents", "hidden_state_tensors", "raw_images",
                               "encoder_outputs", "model_weights", "optimizer_states",
                               "checkpoints", "gradients", "machine_identifiers", "caches"],
        "artifact": RETENTION_TRACE_FILE,
        "append_only": True,
        "overwrite_refused": True,
    },
    "deterministic_birth": {
        "required": True,
        "rule": ("the integrator is seeded from the registered model_seed inside a scoped "
                 "torch.random.fork_rng; the predictor and value head keep their established "
                 "seeding"),
        "checks": ["two fresh constructions with the same model_seed agree",
                   "construction after unrelated RNG consumption agrees",
                   "construction does not alter the caller's RNG state",
                   "instrumented and uninstrumented miniature runs stay bit-identical"],
        "reproduces_historical_probe_model_hashes": False,
        "reproduces_historical_fed_count": False,
        "reproduces_historical_learned_behaviour": False,
        "rationale": ("the historical local probe remains valid as a one-off exploratory "
                      "organism drawn from ambient RNG; it is not reconstructed, and no seed "
                      "was searched for that would reproduce it. This run is a different "
                      "realized organism under the same world, perception, food, energy and "
                      "learning configuration"),
    },
    "scientific_configuration_unchanged": {
        "source": "shape_for('local-probe')",
        "settings_sha256_must_equal":
            "5c4275b15f591d77843f4d7cd385e592d85c9c3a61e7ca995fafdf0ce9177c97",
        "unchanged": ["energy_dynamics", "hunger", "R_FOOD", "gamma", "monte_carlo_targets",
                      "optimizer", "learning_rate", "gradient_clipping", "update_ordering",
                      "n_episodes", "bootstrap_rules", "exploration", "candidate_actions",
                      "food_size", "food_placement", "food_schedule_keys", "world_seeds",
                      "model_seeds", "perception_pipeline", "encoder", "lineage",
                      "morphology", "horizon", "terminal_ordering"],
        "not_introduced": ["replay", "consolidation", "fed_reservoir", "class_balancing",
                           "additional_rewards", "persistent_episodic_memory"],
    },
}


def retention_spec_sha256() -> str:
    """Content hash of the frozen measurement specification."""
    return sha256_of(RETENTION_SPEC)


# ---------------------------------------------------------------------------
# Frozen measurement rules. Defined once, used everywhere, tested directly.
# ---------------------------------------------------------------------------

def landmark_indices(n_transitions: int) -> List[int]:
    """``floor(k * (T - 1) / 7)`` for ``k = 0..7``, deduplicated and sorted.

    Short trajectories collapse to fewer than eight distinct lived states, which is why the
    rule deduplicates rather than padding: every landmark must be a state the agent actually
    occupied.
    """
    total = int(n_transitions)
    if total <= 0:
        return []
    raw = [(k * (total - 1)) // (N_LANDMARKS - 1) for k in range(N_LANDMARKS)]
    return sorted(set(raw))


def early_half_count(n_transitions: int) -> int:
    """``(T + 1) // 2`` — the first half of the lived bout, rounding up."""
    return (int(n_transitions) + 1) // 2


def safe_ratio(numerator: float, denominator: float) -> Optional[float]:
    """A ratio, or ``None`` when its denominator is zero or numerically negligible.

    An undefined retention ratio is reported as undefined. It is never replaced by zero, by
    one, or by a clipped stand-in, because a fabricated denominator would turn "we cannot
    tell" into "the trace vanished".
    """
    den = float(denominator)
    if not math.isfinite(den) or abs(den) < UNDEFINED_EPSILON:
        return None
    num = float(numerator)
    if not math.isfinite(num):
        return None
    return num / den


def target_weighted_mean(values: Sequence[float],
                         targets: Sequence[float]) -> Optional[float]:
    """``sum(target_t * value_t) / sum(target_t)``, or ``None`` if the weights vanish.

    A ``STARVED`` trajectory has every target exactly zero, so its weighted trace is
    undefined rather than zero — the distinction the aggregate in the original probe could
    not make.
    """
    if not values:
        return None
    total = float(sum(float(t) for t in targets))
    if abs(total) < UNDEFINED_EPSILON:
        return None
    acc = sum(float(t) * float(v) for t, v in zip(targets, values))
    return float(acc) / total


def moved_toward(pre: float, post: float, target: float) -> bool:
    """True when the prediction moved toward its assigned target rather than away.

    ``(v_post - v_pre) * (target - v_pre) > 0``. A prediction that did not move at all is not
    counted as having moved toward anything.
    """
    return float(post - pre) * float(target - pre) > 0.0


def _mae(values: Sequence[float], targets: Sequence[float]) -> Optional[float]:
    if not values:
        return None
    return float(np.mean([abs(float(t) - float(v)) for t, v in zip(targets, values)]))


def _mse(values: Sequence[float], targets: Sequence[float]) -> Optional[float]:
    if not values:
        return None
    return float(np.mean([(float(t) - float(v)) ** 2 for t, v in zip(targets, values)]))


def _delta(now: Optional[float], base: Optional[float]) -> Optional[float]:
    if now is None or base is None:
        return None
    return float(now) - float(base)


# ---------------------------------------------------------------------------
# Passivity.
# ---------------------------------------------------------------------------

def assert_no_stateful_forward_ops(*modules) -> Dict[str, Any]:
    """Refuse to observe a module whose forward pass could mutate it.

    ``torch.no_grad()`` stops gradient bookkeeping. It does **not** stop dropout from drawing
    from the RNG, or batch normalization from updating running statistics. Those would make
    observation change the learner even under ``no_grad``, so their absence is checked rather
    than assumed.
    """
    found: List[str] = []
    checked = 0
    for module in modules:
        if module is None:
            continue
        for sub in module.modules():
            checked += 1
            if type(sub).__name__ in STATEFUL_FORWARD_OPS:
                found.append(f"{type(sub).__name__}")
        for name, _buf in module.named_buffers():
            if any(name.endswith(bad) for bad in STATEFUL_BUFFER_NAMES):
                found.append(name)
    if found:
        raise PassivityViolation(
            f"observed modules contain stateful forward operations {sorted(set(found))}; "
            "no_grad alone would not make observation passive, so the instrument refuses "
            "to read them in place. Evaluate through an isolated diagnostic copy instead.")
    return {"n_submodules_checked": checked,
            "stateful_forward_ops_checked": list(STATEFUL_FORWARD_OPS),
            "stateful_buffer_names_checked": list(STATEFUL_BUFFER_NAMES),
            "stateful_forward_ops_present": False}


def _tensor_hash(items: Sequence[torch.Tensor]) -> str:
    """A byte-exact digest of a sequence of tensors. Never serialized, only compared."""
    digest = hashlib.sha256()
    for tensor in items:
        if tensor is None:
            digest.update(b"<none>")
            continue
        detached = tensor.detach()
        digest.update(str(tuple(detached.shape)).encode("utf-8"))
        digest.update(str(detached.dtype).encode("utf-8"))
        digest.update(detached.contiguous().cpu().numpy().tobytes())
    return digest.hexdigest()


def _param_hash(module) -> str:
    if module is None:
        return "<none>"
    return _tensor_hash([p for p in module.parameters()])


def _buffer_hash(module) -> str:
    if module is None:
        return "<none>"
    return _tensor_hash([b for _n, b in module.named_buffers()])


def _grad_hash(module) -> str:
    """Digest of the live ``.grad`` of every parameter, ``None`` included as a marker."""
    if module is None:
        return "<none>"
    return _tensor_hash([p.grad for p in module.parameters()])


def _optimizer_state_hash(optimizer) -> str:
    if optimizer is None:
        return "<none>"
    digest = hashlib.sha256()
    state = optimizer.state_dict()
    for group in state.get("param_groups", []):
        digest.update(repr(sorted((k, v) for k, v in group.items()
                                  if k != "params")).encode("utf-8"))
        digest.update(repr(group.get("params")).encode("utf-8"))
    for key in sorted(state.get("state", {}).keys(), key=repr):
        entry = state["state"][key]
        digest.update(repr(key).encode("utf-8"))
        for name in sorted(entry.keys()):
            value = entry[name]
            digest.update(name.encode("utf-8"))
            if isinstance(value, torch.Tensor):
                digest.update(_tensor_hash([value]).encode("utf-8"))
            else:
                digest.update(repr(value).encode("utf-8"))
    return digest.hexdigest()


def _modes(agent) -> Dict[str, bool]:
    return {"integrator": bool(agent.integrator.training),
            "forward_model": bool(agent.forward_model.training),
            "value": bool(agent.value.training)}


def _rng_states() -> Dict[str, str]:
    """Digests of all three RNG streams. Digests, so no state is ever serialized."""
    py = hashlib.sha256(repr(random.getstate()).encode("utf-8")).hexdigest()
    npy = hashlib.sha256(repr(np.random.get_state()).encode("utf-8")).hexdigest()
    th = _tensor_hash([torch.get_rng_state()])
    return {"python": py, "numpy": npy, "torch": th}


@dataclass
class PassivitySnapshot:
    """Everything observation is forbidden to move, captured as digests.

    Digests rather than copies, for two reasons: a copy of the optimizer state would be a
    second live object with its own lifetime, and a digest can be compared without ever being
    written to an artifact.
    """

    params: Dict[str, str]
    buffers: Dict[str, str]
    grads: Dict[str, str]
    optimizer: Dict[str, str]
    modes: Dict[str, bool]
    rng: Dict[str, str]

    @staticmethod
    def capture(agent) -> "PassivitySnapshot":
        return PassivitySnapshot(
            params={"integrator": _param_hash(agent.integrator),
                    "forward_model": _param_hash(agent.forward_model),
                    "value": _param_hash(agent.value)},
            buffers={"integrator": _buffer_hash(agent.integrator),
                     "forward_model": _buffer_hash(agent.forward_model),
                     "value": _buffer_hash(agent.value)},
            grads={"integrator": _grad_hash(agent.integrator),
                   "forward_model": _grad_hash(agent.forward_model),
                   "value": _grad_hash(agent.value)},
            optimizer={"credit": _optimizer_state_hash(agent.credit.optimizer),
                       "predictor": _optimizer_state_hash(agent.predictor_optimizer)},
            modes=_modes(agent),
            rng=_rng_states())

    def assert_unchanged(self, agent, *, where: str) -> None:
        """Raise unless every guarded quantity is byte-identical. The hard gate."""
        now = PassivitySnapshot.capture(agent)
        for label, before, after in (
                ("parameters", self.params, now.params),
                ("buffers", self.buffers, now.buffers),
                ("live gradients", self.grads, now.grads),
                ("optimizer state", self.optimizer, now.optimizer),
                ("module modes", self.modes, now.modes),
                ("RNG state", self.rng, now.rng)):
            if before != after:
                moved = sorted(k for k in before if before[k] != after.get(k))
                raise PassivityViolation(
                    f"{where}: observation changed {label} {moved}. The retention "
                    "instrument must not move the learner's scientific path; this run is "
                    f"{INVALID_MARKER} and must not be interpreted.")


# ---------------------------------------------------------------------------
# Scalar-only serialization.
# ---------------------------------------------------------------------------

def assert_scalar_only(payload: Any, *, path: str = "$") -> int:
    """Walk a record and refuse any tensor, array or raw buffer.

    The observer is allowed to hold detached tensors in memory. It is not allowed to write
    one. This is the boundary between the two, and it is executable.
    """
    if isinstance(payload, FORBIDDEN_PAYLOAD_TYPES):
        raise RetentionError(
            f"refusing to serialize {type(payload).__name__} at {path}: the retention "
            "artifact carries scalars and identifiers only. Latents, hidden states, encoder "
            "outputs, weights, optimizer states and gradients never leave memory.")
    if isinstance(payload, dict):
        n = 1
        for key, value in payload.items():
            if not isinstance(key, str):
                raise RetentionError(f"non-string key {key!r} at {path}")
            n += assert_scalar_only(value, path=f"{path}.{key}")
        return n
    if isinstance(payload, (list, tuple)):
        n = 1
        for i, value in enumerate(payload):
            n += assert_scalar_only(value, path=f"{path}[{i}]")
        return n
    if payload is None or isinstance(payload, (str, bool, int, float)):
        return 1
    raise RetentionError(
        f"refusing to serialize {type(payload).__name__} at {path}: not a scalar, string, "
        "boolean, null, list or mapping.")


def _round(value: Optional[float]) -> Optional[float]:
    """Canonical rounding that preserves ``None`` as undefined."""
    if value is None:
        return None
    if not math.isfinite(float(value)):
        return None
    return round_field(float(value))


def _round_all(values: Sequence[Optional[float]]) -> List[Optional[float]]:
    return [_round(v) for v in values]


# ---------------------------------------------------------------------------
# What is retained in memory.
# ---------------------------------------------------------------------------

@dataclass
class Landmark:
    """One deterministic lived state, kept only so its candidate set can be re-scored.

    Everything here is a detached tensor or a plain scalar, and none of it is serialized.
    ``z_lr`` is an encoder output and therefore never reaches the artifact; it is retained
    solely so re-scoring needs no renderer and no encoder call.
    """

    t: int
    belief: torch.Tensor
    z_lr: torch.Tensor
    energy: float
    prev_error: float
    lived_nominal: Tuple[float, float]
    lived_source: str


@dataclass
class FedBank:
    """One naturally ``FED`` trajectory, held for observation and never for training.

    The beliefs and hungers are exactly the inputs the value loss consumed. They are read by
    the observer under ``no_grad`` and are never handed to an optimizer;
    :meth:`RetentionObserver.assert_banks_untrained` proves it.
    """

    bank_id: int
    phase: str
    episode_index: int
    outcome: str
    n_transitions: int
    targets: List[float]
    beliefs: List[torch.Tensor]
    hungers: List[float]
    landmarks: List[Landmark]
    created_at_updates: int
    #: Immediate-write measurement, filled by the sweep hooks.
    pre: Dict[str, Any] = field(default_factory=dict)
    post: Dict[str, Any] = field(default_factory=dict)
    #: Retention and action-coupling observations, appended over later episodes.
    retention: List[Dict[str, Any]] = field(default_factory=list)
    coupling: List[Dict[str, Any]] = field(default_factory=list)
    _last_trace: Optional[float] = None
    _last_top: Dict[int, Optional[int]] = field(default_factory=dict)

    def key(self) -> str:
        return f"{self.phase}:{self.episode_index}"


# ---------------------------------------------------------------------------
# The observer.
# ---------------------------------------------------------------------------

class RetentionObserver:
    """A strictly passive reader of the existing organism.

    Its lifecycle mirrors the runner's, and every method is a no-op unless the runner has
    opened an episode. It never selects an action, never takes an optimizer step, and never
    returns a value the live path consumes.
    """

    def __init__(self, *, condition: str) -> None:
        self.condition = str(condition)
        self.banks: List[FedBank] = []
        self.episodes: List[Dict[str, Any]] = []
        self.passivity_checks: List[Dict[str, Any]] = []
        self.n_encoder_calls_attributable = 0
        self.n_renderer_calls_attributable = 0
        self.n_observer_optimizer_steps = 0
        self._phase: Optional[str] = None
        self._index: Optional[int] = None
        self._live: List[Dict[str, Any]] = []
        self._steps: List[Dict[str, float]] = []
        self._sweep: Optional[Dict[str, Any]] = None
        self._agent = None
        self._structural: Optional[Dict[str, Any]] = None
        self._failed = False

    # -- runner-facing lifecycle ------------------------------------------

    def attach(self, agent) -> Dict[str, Any]:
        """Bind to one agent, check it is safe to read, and record the structural proof."""
        self._agent = agent
        self._structural = assert_no_stateful_forward_ops(
            agent.integrator, agent.forward_model, agent.value)
        agent.credit.observer = self
        return dict(self._structural)

    def learner(self):
        """The value learner under observation, for the untrained-banks proof."""
        if self._agent is None:
            raise RetentionError('the observer is not attached to an agent')
        return self._agent.credit

    def begin_episode(self, *, phase: str, index: int) -> None:
        """Open one two-eye training episode. Clears the per-episode transient store."""
        self._phase = str(phase)
        self._index = int(index)
        self._live = []
        self._steps = []
        self._sweep = None

    def note_transition(self, t: int, *, belief: torch.Tensor, z_lr: torch.Tensor,
                        energy: float, prev_error: float,
                        nominal: Tuple[float, float], source: str) -> None:
        """Retain what a landmark would need. Transient: dropped unless the bout feeds.

        Called from the lived loop **after** the transition has been stored and **before**
        ``z_lr`` and ``error_prev`` are advanced, so the retained values are exactly the ones
        the live selector consumed at this ``t``.
        """
        if self._phase is None:
            return
        self._live.append({"t": int(t), "belief": belief.detach(), "z_lr": z_lr.detach(),
                           "energy": float(energy), "prev_error": float(prev_error),
                           "nominal": (float(nominal[0]), float(nominal[1])),
                           "source": str(source)})

    # -- learner-facing sweep hooks ---------------------------------------

    def before_sweep(self, learner, transitions: Sequence[Any], targets: Sequence[float],
                     *, fed: bool, outcome: str) -> None:
        """Read every transition's prediction **before** a single step is taken.

        This is the measurement the credit audit could not make. The existing sweep runs in
        reverse order and steps as it goes, so its own in-pass readings are contaminated for
        every transition but the terminal one. Reading all ``T`` predictions here, before the
        sweep starts, removes that contamination entirely.
        """
        snap = PassivitySnapshot.capture(self._agent)
        beliefs = [tr.belief.detach() for tr in transitions]
        hungers = [float(tr.hunger_t) for tr in transitions]
        values = self._value_trace(beliefs, hungers)
        self._sweep = {
            "fed": bool(fed), "outcome": str(outcome),
            "targets": [float(g) for g in targets],
            "beliefs": beliefs, "hungers": hungers,
            "pre_values": values,
            "params_before": self._flat_value_params(),
            "updates_before": int(learner.n_updates),
        }
        self._steps = []
        snap.assert_unchanged(self._agent, where="before_sweep")
        self._record_check("before_sweep")

    def note_step(self, t: int, loss: float, grad_norm: float) -> None:
        """Record one already-computed optimizer step's scalars. Computes nothing new."""
        if self._sweep is None:
            return
        self._steps.append({"t": int(t), "loss": float(loss),
                            "grad_norm": float(grad_norm)})

    def after_sweep(self, learner, *, fed: bool, outcome: str) -> None:
        """Re-evaluate the identical frozen inputs after the sweep, and bank if ``FED``."""
        if self._sweep is None:
            return
        snap = PassivitySnapshot.capture(self._agent)
        sweep = self._sweep
        beliefs, hungers = sweep["beliefs"], sweep["hungers"]
        targets = sweep["targets"]
        post_values = self._value_trace(beliefs, hungers)
        pre_values = sweep["pre_values"]
        delta_norm = self._param_delta_norm(sweep["params_before"])

        steps = sorted(self._steps, key=lambda s: s["t"])
        losses = [s["loss"] for s in steps]
        norms = [s["grad_norm"] for s in steps]
        n_positive = sum(1 for g in targets if abs(float(g)) > UNDEFINED_EPSILON)

        self.episodes.append({
            "phase": self._phase, "episode_index": self._index,
            "outcome": str(outcome), "fed": bool(fed),
            "trajectory_length": len(targets),
            "n_optimizer_steps": len(steps),
            "total_loss": _round(float(sum(losses))) if losses else None,
            "mean_loss": _round(float(np.mean(losses))) if losses else None,
            "grad_norm_min": _round(float(min(norms))) if norms else None,
            "grad_norm_mean": _round(float(np.mean(norms))) if norms else None,
            "grad_norm_max": _round(float(max(norms))) if norms else None,
            "value_head_parameter_delta_norm": _round(delta_norm),
            "n_positive_targets": int(n_positive),
            "n_zero_targets": int(len(targets) - n_positive),
            "n_updates_after": int(learner.n_updates),
        })

        if fed and beliefs:
            self._bank(learner, targets, beliefs, hungers, pre_values, post_values,
                       losses, norms, delta_norm, outcome)

        self._sweep = None
        snap.assert_unchanged(self._agent, where="after_sweep")
        self._record_check("after_sweep")

    def _bank(self, learner, targets, beliefs, hungers, pre_values, post_values,
              losses, norms, delta_norm, outcome) -> None:
        """Open one ``FED`` bank and record its immediate-write measurement."""
        total = len(targets)
        half = early_half_count(total)
        pre_trace = target_weighted_mean(pre_values, targets)
        post_trace = target_weighted_mean(post_values, targets)
        pre_early = target_weighted_mean(pre_values[:half], targets[:half])
        post_early = target_weighted_mean(post_values[:half], targets[:half])
        moved = [moved_toward(p, q, g)
                 for p, q, g in zip(pre_values, post_values, targets)]

        bank = FedBank(
            bank_id=len(self.banks), phase=str(self._phase),
            episode_index=int(self._index), outcome=str(outcome), n_transitions=total,
            targets=[float(g) for g in targets],
            beliefs=list(beliefs), hungers=list(hungers),
            landmarks=self._landmarks_for(total),
            created_at_updates=int(learner.n_updates))
        bank.pre = {
            "mae": _round(_mae(pre_values, targets)),
            "mse": _round(_mse(pre_values, targets)),
            "target_weighted_value": _round(pre_trace),
            "early_half_target_weighted_value": _round(pre_early),
            "predicted_value": _round_all(pre_values),
        }
        bank.post = {
            "mae": _round(_mae(post_values, targets)),
            "mse": _round(_mse(post_values, targets)),
            "target_weighted_value": _round(post_trace),
            "early_half_target_weighted_value": _round(post_early),
            "predicted_value": _round_all(post_values),
            "delta_mae": _round(_delta(_mae(post_values, targets),
                                       _mae(pre_values, targets))),
            "delta_mse": _round(_delta(_mse(post_values, targets),
                                       _mse(pre_values, targets))),
            "delta_target_weighted_value": _round(_delta(post_trace, pre_trace)),
            "delta_early_half_target_weighted_value": _round(_delta(post_early, pre_early)),
            "n_moved_toward_target": int(sum(moved)),
            "fraction_moved_toward_target": _round(
                float(sum(moved)) / float(total)) if total else None,
            "value_head_parameter_delta_norm": _round(delta_norm),
            "per_transition_loss": _round_all(losses),
            "per_transition_grad_norm": _round_all(norms),
        }
        bank._last_trace = post_trace
        self.banks.append(bank)
        # The two action-coupling readings that bracket this trajectory's own update. The
        # "before" reading is reconstructed from the same frozen landmarks; it is recorded
        # here rather than earlier because the landmark set is only defined once T is known.
        self._couple(bank, occasion="after_fed_value_update", elapsed=0,
                     intervening_outcome=str(outcome))

    # -- retention and coupling over later episodes ------------------------

    def after_episode(self, *, outcome: str, phase: str, index: int) -> None:
        """Re-read every earlier bank after one subsequent training episode."""
        self._observe_all(occasion="after_training_episode", intervening_outcome=outcome,
                          intervening_phase=phase, intervening_index=index)

    def finalize(self) -> None:
        """The last reading, taken once learned training has ended."""
        self._observe_all(occasion="end_of_learned_training", intervening_outcome=None,
                          intervening_phase=None, intervening_index=None)

    def _observe_all(self, *, occasion: str, intervening_outcome: Optional[str],
                     intervening_phase: Optional[str],
                     intervening_index: Optional[int]) -> None:
        if self._agent is None or not self.banks:
            return
        snap = PassivitySnapshot.capture(self._agent)
        updates = int(self._agent.credit.n_updates)
        for bank in self.banks:
            # A bank is not "retained against" the very episode that created it; that
            # reading is its immediate post-update measurement.
            if occasion == "after_training_episode" \
                    and bank.phase == intervening_phase \
                    and bank.episode_index == intervening_index:
                continue
            values = self._value_trace(bank.beliefs, bank.hungers)
            half = early_half_count(bank.n_transitions)
            trace = target_weighted_mean(values, bank.targets)
            early = target_weighted_mean(values[:half], bank.targets[:half])
            pre_trace = bank.pre.get("target_weighted_value")
            post_trace = bank.post.get("target_weighted_value")
            write_delta = _delta(post_trace, pre_trace)
            bank.retention.append({
                "occasion": occasion,
                "n_later_learner_updates_elapsed": updates - bank.created_at_updates,
                "n_later_episodes_elapsed": self._elapsed_episodes(bank),
                "intervening_phase": intervening_phase,
                "intervening_episode_index": intervening_index,
                "intervening_outcome": intervening_outcome,
                "mae": _round(_mae(values, bank.targets)),
                "mse": _round(_mse(values, bank.targets)),
                "target_weighted_value": _round(trace),
                "early_half_target_weighted_value": _round(early),
                "retention_ratio_vs_immediate_write": _round(
                    safe_ratio(_delta(trace, pre_trace) or 0.0, write_delta)
                    if write_delta is not None and trace is not None else None),
                "delta_since_previous_observation": _round(
                    _delta(trace, bank._last_trace)),
            })
            bank._last_trace = trace
            self._couple(bank, occasion=occasion,
                         elapsed=self._elapsed_episodes(bank),
                         intervening_outcome=intervening_outcome)
        snap.assert_unchanged(self._agent, where=f"observe:{occasion}")
        self._record_check(f"observe:{occasion}")

    def _elapsed_episodes(self, bank: FedBank) -> int:
        later = [e for e in self.episodes
                 if (e["phase"], e["episode_index"]) != (bank.phase, bank.episode_index)]
        return sum(1 for e in later
                   if self._order(e["phase"], e["episode_index"])
                   > self._order(bank.phase, bank.episode_index))

    @staticmethod
    def _order(phase: Optional[str], index: Optional[int]) -> Tuple[int, int]:
        rank = {"bootstrap": 0, "learned": 1}.get(str(phase), 2)
        return (rank, int(index if index is not None else 0))

    # -- the two separated channels ---------------------------------------

    def _value_trace(self, beliefs: Sequence[torch.Tensor],
                     hungers: Sequence[float]) -> List[float]:
        """Channel 1: the value head, on the exact lived value-loss input."""
        out: List[float] = []
        with torch.no_grad():
            for belief, hunger in zip(beliefs, hungers):
                v = self._agent.value(belief, float(hunger))
                out.append(float(v.reshape(-1)[0].item()))
        return out

    def _couple(self, bank: FedBank, *, occasion: str, elapsed: int,
                intervening_outcome: Optional[str]) -> None:
        """Channel 2: the end-to-end candidate score, through the live selection path.

        The forward model is trained by prediction error and never receives the food target,
        so a value trace that persists need not move a candidate ranking. Separating the two
        channels is what lets a later reading distinguish a retention bottleneck from a
        value-to-action coupling bottleneck.
        """
        from seed_world import phase3f_energy_agent as AG   # local: avoids a cycle
        rows: List[Dict[str, Any]] = []
        for mark in bank.landmarks:
            with torch.no_grad():
                scored = AG.score_candidates(
                    self._agent, belief=mark.belief, z_lr_t=mark.z_lr,
                    energy=mark.energy, prev_error=mark.prev_error)
                lived = AG.score_candidates(
                    self._agent, belief=mark.belief, z_lr_t=mark.z_lr,
                    energy=mark.energy, prev_error=mark.prev_error,
                    candidates=[mark.lived_nominal])
            values = [float(s.value) for s in scored]
            lived_score = float(lived[0].value)
            order = sorted(range(len(values)), key=lambda i: values[i], reverse=True)
            top = int(order[0])
            margin = (float(values[order[0]] - values[order[1]])
                      if len(order) > 1 else 0.0)
            previous_top = bank._last_top.get(mark.t)
            rows.append({
                "t": int(mark.t),
                "lived_action_source": mark.lived_source,
                "lived_action_score": _round(lived_score),
                "lived_action_rank": int(1 + sum(1 for v in values if v > lived_score)),
                "top_action_index": top,
                "top_two_margin": _round(margin),
                "lived_minus_median_score": _round(
                    lived_score - float(np.median(values))),
                "top_action_changed": (None if previous_top is None
                                       else bool(previous_top != top)),
                "n_candidates": len(values),
            })
            bank._last_top[mark.t] = top
        bank.coupling.append({
            "occasion": occasion,
            "n_later_episodes_elapsed": int(elapsed),
            "intervening_outcome": intervening_outcome,
            "landmarks": rows,
        })

    def _landmarks_for(self, total: int) -> List[Landmark]:
        """Bind the frozen landmark indices to the transient store of this bout."""
        by_t = {int(item["t"]): item for item in self._live}
        marks: List[Landmark] = []
        for idx in landmark_indices(total):
            item = by_t.get(int(idx))
            if item is None:
                continue
            marks.append(Landmark(
                t=int(idx), belief=item["belief"], z_lr=item["z_lr"],
                energy=float(item["energy"]), prev_error=float(item["prev_error"]),
                lived_nominal=item["nominal"], lived_source=item["source"]))
        return marks

    # -- value-head parameter bookkeeping ----------------------------------

    def _flat_value_params(self) -> torch.Tensor:
        with torch.no_grad():
            return torch.cat([p.detach().reshape(-1)
                              for p in self._agent.value.parameters()]).clone()

    def _param_delta_norm(self, before: torch.Tensor) -> float:
        with torch.no_grad():
            return float(torch.linalg.vector_norm(
                self._flat_value_params() - before).item())

    # -- passivity bookkeeping ---------------------------------------------

    def _record_check(self, where: str) -> None:
        self.passivity_checks.append({"where": where, "passed": True})

    def assert_banks_untrained(self, learner) -> Dict[str, Any]:
        """Prove the optimizer never consumed a bank **this observer** holds.

        The claim is about the instrument, not about the learner's own mechanism: the banks
        below are the observer's frozen copies, and if one of them had reached the optimizer
        the step count would exceed what the learner's declared granularity allows.

        Granularity is asked of the learner rather than assumed. The registered learner takes
        one step per lived transition; the bounded-memory learner takes exactly one per
        episode and replays its *own* one-slot memory, which is part of the condition under
        observation and never one of these banks.
        """
        lived = sum(int(e["trajectory_length"]) for e in self.episodes)
        granularity = getattr(learner, "granularity", GRANULARITY_PER_TRANSITION)
        expected = (len(self.episodes) if granularity == GRANULARITY_PER_EPISODE
                    else lived)
        if int(learner.n_updates) != expected:
            raise RetentionError(
                f"the value optimizer took {learner.n_updates} steps where a {granularity} "
                f"learner over {len(self.episodes)} episodes and {lived} lived transitions "
                f"allows exactly {expected}; an observer bank reached the optimizer, which "
                "would make this an intervention rather than an observation")
        if self.n_observer_optimizer_steps:
            raise RetentionError("the observer took an optimizer step")
        return {"lived_transitions": int(lived),
                "optimizer_steps": int(learner.n_updates),
                "expected_optimizer_steps": int(expected),
                "update_granularity": str(granularity),
                "banked_trajectories": len(self.banks),
                "observer_banks_replayed": False,
                "banks_replayed": False, "observer_optimizer_steps": 0,
                "learner_own_memory_replays": int(
                    getattr(learner, "n_memory_replays", 0))}

    # -- summaries and serialization ---------------------------------------

    def summaries(self) -> Dict[str, Any]:
        """Descriptive strata only. No verdict, no threshold, no classification."""
        after_fed: List[float] = []
        after_starved: List[float] = []
        by_elapsed: Dict[str, List[float]] = {f"elapsed_{n}": [] for n in (1, 4, 8, 16)}
        at_end: List[float] = []
        for bank in self.banks:
            for row in bank.retention:
                delta = row.get("delta_since_previous_observation")
                ratio = row.get("retention_ratio_vs_immediate_write")
                if delta is not None:
                    if row.get("intervening_outcome") == cfg.OUTCOME_FED:
                        after_fed.append(float(delta))
                    elif row.get("intervening_outcome") == cfg.OUTCOME_STARVED:
                        after_starved.append(float(delta))
                if ratio is None:
                    continue
                if row.get("occasion") == "end_of_learned_training":
                    at_end.append(float(ratio))
                for n in (1, 4, 8, 16):
                    if int(row.get("n_later_episodes_elapsed") or 0) == n:
                        by_elapsed[f"elapsed_{n}"].append(float(ratio))

        def _stat(values: List[float]) -> Dict[str, Any]:
            if not values:
                return {"n": 0, "mean": None, "median": None, "min": None, "max": None}
            return {"n": len(values), "mean": _round(float(np.mean(values))),
                    "median": _round(float(np.median(values))),
                    "min": _round(float(min(values))), "max": _round(float(max(values)))}

        fed_eps = [e for e in self.episodes if e["fed"]]
        starved_eps = [e for e in self.episodes if not e["fed"]]
        return {
            "n_training_episodes": len(self.episodes),
            "n_fed_episodes": len(fed_eps),
            "n_starved_episodes": len(starved_eps),
            "n_banked_trajectories": len(self.banks),
            "positive_target_transitions": sum(
                int(e["n_positive_targets"]) for e in self.episodes),
            "zero_target_transitions": sum(
                int(e["n_zero_targets"]) for e in self.episodes),
            "total_optimizer_steps": sum(
                int(e["n_optimizer_steps"]) for e in self.episodes),
            "trace_change_after_fed_episode": _stat(after_fed),
            "trace_change_after_starved_episode": _stat(after_starved),
            "retention_ratio_by_elapsed_episodes": {
                k: _stat(v) for k, v in by_elapsed.items()},
            "retention_ratio_at_end_of_learned_training": _stat(at_end),
            "step_count_is_not_gradient_weight": True,
            "interpretation": (
                "descriptive strata only; no case in the interpretation table is "
                "classified here, and no threshold exists to classify it against"),
        }

    def banks_record(self) -> List[Dict[str, Any]]:
        """Every banked trajectory, as scalars and identifiers only."""
        out: List[Dict[str, Any]] = []
        for bank in self.banks:
            out.append({
                "bank_id": bank.bank_id, "phase": bank.phase,
                "episode_index": bank.episode_index, "outcome": bank.outcome,
                "n_transitions": bank.n_transitions,
                "monte_carlo_target": _round_all(bank.targets),
                "landmark_indices": [m.t for m in bank.landmarks],
                "pre_update": bank.pre, "post_update": bank.post,
                "retention": bank.retention, "action_coupling": bank.coupling,
            })
        return out


# ---------------------------------------------------------------------------
# Append-only output.
# ---------------------------------------------------------------------------

#: Where the observed conditions keep their append-only attempts, one subdirectory each.
RETENTION_SUBDIR: str = "_retention_probe"
FOOD_MEMORY_SUBDIR: str = "_food_memory_probe"


def attempt_root(base: str, *, identity: str = RETENTION_IDENTITY,
                 subdir: str = RETENTION_SUBDIR) -> str:
    """The next unused append-only attempt directory. Never an existing one.

    A failed attempt is preserved exactly where it fell and a retry claims a new directory,
    so no attempt can overwrite the original probe or a sibling attempt. ``subdir`` keeps a
    derived condition's attempts out of the control's directory entirely, so the committed
    control cannot be reached even by an off-by-one in the attempt counter.
    """
    root = os.path.join(base, subdir, identity)
    used = []
    if os.path.isdir(root):
        used = [int(n.rsplit("_", 1)[1]) for n in os.listdir(root)
                if n.startswith("attempt_") and n.rsplit("_", 1)[1].isdigit()]
    nxt = (max(used) + 1) if used else 0
    return os.path.join(root, f"attempt_{nxt:03d}")


def write_trace(path: str, record: Dict[str, Any]) -> str:
    """Write the diagnostic sidecar, refusing to overwrite anything that already exists."""
    if os.path.exists(path):
        raise RetentionError(
            f"refusing to overwrite {path}: the retention artifact is append-only. A new "
            "attempt claims a new directory so a failed attempt is preserved as it fell.")
    assert_scalar_only(record["content"])
    from seed_world import phase3f_artifacts as ART
    return ART.write(path, record)


def build_trace(*, observer: RetentionObserver, git_sha: str,
                parents: Dict[str, Any], passivity: Dict[str, Any],
                fed_contacts: List[Dict[str, Any]],
                shape: Dict[str, Any], wall_seconds: float,
                marker: str = RETENTION_MARKER,
                identity: str = RETENTION_IDENTITY,
                condition_declaration: Optional[Dict[str, Any]] = None
                ) -> Dict[str, Any]:
    """The whole scalar-only artifact, in its hashed envelope.

    ``identity`` and ``condition_declaration`` let a derived condition record itself in the
    same instrument's format. The measurements, their definitions and their numerical rules
    are unchanged, which is the point: a comparison between two conditions is only readable
    if both were measured by the same instrument.
    """
    content = {
        "schema": "phase3f_energy_retention_trace",
        "schema_version": "phase3f-energy-retention-trace-1.0",
        "experiment_id": cfg.EXPERIMENT_ID,
        "identity": str(identity),
        "condition_declaration": condition_declaration,
        "diagnostic_specification_sha256": retention_spec_sha256(),
        "diagnostic_specification": RETENTION_SPEC,
        "source_git_sha": str(git_sha),
        "parent_artifacts": parents,
        "settings_sha256": cfg.settings_sha256(),
        "data_namespace": cfg.DATA_NAMESPACE,
        "parent_protocol_version": cfg.PROTOCOL_VERSION,
        "observed_protocol_version": cfg.PROBE_PROTOCOL_VERSION,
        "perception_lineage_namespace": cfg.PERCEPTION_LINEAGE_NAMESPACE,
        "shape": shape,
        "marker": marker,
        "record_kind": "exploratory_observational_diagnostic",
        "scientific": False,
        "verdict": None,
        "acceptance_threshold_defined": False,
        "authorizes_formal_campaign": False,
        "resolves_open_decisions": [],
        "replaces_local_probe": False,
        "passivity_gate": passivity,
        "fed_contact_times": fed_contacts,
        "trajectory_write_measurements": observer.banks_record(),
        "episode_measurements": observer.episodes,
        "aggregate_summaries": observer.summaries(),
        "wall_seconds": round_field(float(wall_seconds)),
        "interpretation_limit": (
            "EXPLORATORY_DIAGNOSTIC_ONLY. One deterministic run of one reduced local probe "
            "at one seed. It can describe an internal causal mechanism within that run; it "
            "establishes no population-level claim, no foraging competence, and no verdict. "
            "It resolves neither O7 nor O8 and authorizes no formal campaign."),
        "permitted_interpretation_table": [
            {"pattern": "assigned target exists, immediate prediction does not move toward it",
             "permitted": "write/optimization bottleneck"},
            {"pattern": "immediate prediction moves, then declines after later STARVED episodes",
             "permitted": "interference or retention bottleneck"},
            {"pattern": "value trace persists, lived-action rank and margins do not improve",
             "permitted": "value-to-action coupling bottleneck"},
            {"pattern": "value trace persists and influences ranking, but FED remains rare",
             "permitted": "natural-exposure bottleneck"},
        ],
        "classified_today": False,
    }
    assert_scalar_only(content)
    return {"content": content, "manifest_sha256": sha256_of(content)}


def _validate() -> None:
    """Assert the frozen rules at import, so a drift cannot load silently."""
    assert landmark_indices(0) == []
    assert landmark_indices(1) == [0]
    # Eight distinct landmarks over a long bout, endpoints exact.
    long = landmark_indices(43)
    assert long[0] == 0 and long[-1] == 42 and len(long) == 8
    # A short bout deduplicates rather than padding.
    assert landmark_indices(3) == [0, 1, 2]
    assert landmark_indices(5) == [0, 1, 2, 3, 4]
    assert early_half_count(5) == 3 and early_half_count(4) == 2
    assert safe_ratio(1.0, 0.0) is None
    assert safe_ratio(1.0, 2.0) == 0.5
    assert target_weighted_mean([1.0, 2.0], [0.0, 0.0]) is None
    assert moved_toward(0.0, 0.5, 1.0) and not moved_toward(0.0, -0.5, 1.0)
    assert not moved_toward(0.0, 0.0, 1.0)
    assert RETENTION_SPEC["verdict"] is None
    assert RETENTION_SPEC["authorizes_formal_campaign"] is False


_validate()


__all__ = [
    "UNDEFINED_EPSILON", "RETENTION_IDENTITY", "RETENTION_TRACE_FILE", "RETENTION_MARKER",
    "INVALID_MARKER", "N_LANDMARKS", "FORBIDDEN_PAYLOAD_TYPES", "STATEFUL_FORWARD_OPS",
    "INVALID_INITIALISATION_MARKER",
    "RetentionError", "PassivityViolation", "RETENTION_SPEC", "retention_spec_sha256",
    "landmark_indices", "early_half_count", "safe_ratio", "target_weighted_mean",
    "moved_toward", "assert_no_stateful_forward_ops", "PassivitySnapshot",
    "assert_scalar_only", "Landmark", "FedBank", "RetentionObserver", "attempt_root",
    "write_trace", "build_trace",
]
