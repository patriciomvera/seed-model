"""The Phase 3-F forward predictor: inherited topology, new lineage, new weights.

The architecture is the Stage B ``BinocularResidualActionForwardModel`` carried forward
mechanically, adapted in exactly one place — the trunk consumes the **belief** ``b_t`` where
Stage B consumed the raw latent pair, because Phase 3-F's whole point is that the agent acts
from an integrated, temporally persistent state. Everything else is inherited unchanged:

* the action encoder ``Linear(2,32) GELU Linear(32,32) GELU`` and the frozen action
  normalization over the unchanged support;
* the trunk topology, activation, normalization and widths;
* the residual output convention ``predicted = z_lr_t + delta``, whose initialization is
  documented as it actually behaves (Stage B contract §14.4: the residual head does **not**
  start near zero, so an untrained model does not begin at copy-last);
* the training loss (equal-eye ``cosine + 0.10 * MSE``) and the reported residual (cosine
  only). The two intentionally differ and are never conflated.

**What is emphatically not inherited: the weights.** Step Zero moved the preprocessing, which
moves the latent geometry even though the encoder's ``param_sha256`` is bit-identical. A
legacy ``f_self`` checkpoint fed new full-strip latents is not a predictor of this world; it
is a category error that would produce a number. :class:`CheckpointIdentity` binds every
checkpoint to its pipeline, its perception-manifest hash, its encoder checksum, its condition
and its training identity, and :func:`assert_checkpoint_usable` refuses every mismatch by
name.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass
from typing import Any, Dict, Optional

import numpy as np
import torch
import torch.nn as nn

from seed_world import phase3f_config as cfg
from seed_world import phase3f_perception as PX
from seed_world import stage_b_model as M
from seed_world.encoder_guard import COMMITTED_ENCODER_PARAM_SHA256
from seed_world.provenance import round_field, sha256_of


class PredictorError(RuntimeError):
    """A predictor invariant broke. Always a defect, never a result."""


class Phase3FForwardModel(nn.Module):
    """belief + current ordered latent pair + action -> predicted next pair (residual).

    Identical to Stage B's model except that the trunk's first layer consumes ``belief_dim``
    instead of ``768``. The predicted pair is still ``z_lr_t + delta``, so the residual
    convention — and the Stage B §14.4 note about how it actually initializes — carry over
    unchanged.
    """

    def __init__(self, belief_dim: int, latent_dim: int = cfg.BINOCULAR_LATENT_DIM):
        super().__init__()
        self.belief_dim = int(belief_dim)
        self.latent_dim = int(latent_dim)
        h = cfg.ACTION_ENCODER_HIDDEN
        t = cfg.TRUNK_HIDDEN
        self.action_encoder = nn.Sequential(
            nn.Linear(cfg.ACTION_DIM, h), nn.GELU(),
            nn.Linear(h, h), nn.GELU(),
        )
        self.trunk = nn.Sequential(
            nn.Linear(self.belief_dim + h, t), nn.GELU(), nn.LayerNorm(t),
            nn.Linear(t, t), nn.GELU(), nn.LayerNorm(t),
            nn.Linear(t, self.latent_dim),
        )

    def forward(self, belief: torch.Tensor, z_lr_t: torch.Tensor,
                action: torch.Tensor) -> torch.Tensor:
        enc_a = self.action_encoder(M.normalize_action(action))
        delta = self.trunk(torch.cat([belief, enc_a], dim=-1))
        return z_lr_t + delta


def build_predictor(belief_dim: int, seed: int) -> Phase3FForwardModel:
    """Construct the predictor with deterministic, seed-controlled initialization."""
    torch.manual_seed(int(seed))
    return Phase3FForwardModel(belief_dim=int(belief_dim))


def parameter_count(module: nn.Module) -> int:
    return int(sum(p.numel() for p in module.parameters()))


def state_hash(module: nn.Module) -> str:
    """The canonical model-state hash — the same function every v0.2 record uses."""
    return M.state_dict_sha256(module.state_dict())


# ---------------------------------------------------------------------------
# Checkpoint identity and the lineage guards.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class CheckpointIdentity:
    """Everything a checkpoint must carry to be usable at all.

    Recorded together, on purpose: the pipeline, the perception manifest, the encoder
    checksum, the integrator family and the training identity are one fact, and separating
    them is exactly how a checkpoint gets paired with the wrong pixels or the wrong control.

    **Belief width alone is not identity.** Since the 2026-08-17 capacity amendment the
    recurrent two-eye condition and the stateless two-eye control both emit a 256-wide
    belief and agree on parameter count to 0.065% — which is the point of the amendment, and
    which is exactly why the *family* and the *stateless* flag are bound here. Two
    checkpoints that look interchangeable by shape are not interchangeable by design.
    """

    condition: str
    integrator_family: str
    stateless: bool
    integrator_input_dim: int
    integrator_parameters: int
    pipeline: str
    lineage_id: str
    perception_pipeline_sha256: str
    encoder_param_sha256: str
    belief_dim: int
    state_sha256: str
    init_seed: int
    training_role: str
    n_updates: int
    campaign_sha256: Optional[str] = None
    experiment_id: str = cfg.EXPERIMENT_ID
    protocol_version: str = cfg.PROTOCOL_VERSION
    protocol_sha256: Optional[str] = None

    def as_record(self) -> Dict[str, Any]:
        return {"schema": "phase3f_checkpoint_identity",
                "schema_version": cfg.SCHEMA_CHECKPOINT,
                "experiment_id": self.experiment_id,
                "protocol_version": self.protocol_version,
                "protocol_sha256": self.protocol_sha256,
                "campaign_sha256": self.campaign_sha256,
                "superseded_protocol_versions": list(cfg.SUPERSEDED_PROTOCOL_VERSIONS),
                "condition": self.condition,
                "integrator_family": self.integrator_family,
                "stateless": bool(self.stateless),
                "integrator_input_dim": int(self.integrator_input_dim),
                "integrator_parameters": int(self.integrator_parameters),
                "pipeline": self.pipeline,
                "lineage_id": self.lineage_id,
                "perception_pipeline_sha256": self.perception_pipeline_sha256,
                "encoder_param_sha256": self.encoder_param_sha256,
                "belief_dim": int(self.belief_dim),
                "state_sha256": self.state_sha256,
                "init_seed": int(self.init_seed),
                "training_role": self.training_role,
                "n_updates": int(self.n_updates),
                "inherits": ["Stage B architecture", "action-conditioning contract",
                             "loss discipline", "causal predict/score/update ordering"],
                "inherits_legacy_weights": False}


def make_identity(module: nn.Module, *, condition: str, seed: int, training_role: str,
                  n_updates: int, integrator=None, pipeline: str = PX.SELECTED_PIPELINE,
                  encoder_param_sha256: str = COMMITTED_ENCODER_PARAM_SHA256,
                  protocol_sha256: Optional[str] = None,
                  campaign_sha256: Optional[str] = None) -> CheckpointIdentity:
    """Bind a live module to its lineage, its condition and its integrator family."""
    if condition in cfg.RETIRED_CONDITIONS:
        raise PredictorError(
            f"{condition!r} was retired by the 2026-08-17 capacity amendment; no checkpoint "
            f"may be minted under it (superseded by {cfg.RETIRED_CONDITIONS[condition]!r})")
    family = cfg.INTEGRATOR_FAMILY.get(condition)
    if family is None:
        raise PredictorError(f"{condition!r} has no registered integrator family")
    input_dim = (cfg.SINGLE_EYE_INPUT_DIM if condition == cfg.CONDITION_SINGLE_EYE
                 else cfg.INTEGRATOR_INPUT_DIM)
    return CheckpointIdentity(
        condition=condition,
        integrator_family=family,
        stateless=cfg.is_stateless(condition),
        integrator_input_dim=input_dim,
        integrator_parameters=(0 if integrator is None
                               else int(integrator.parameter_count())),
        pipeline=PX.check_pipeline(pipeline),
        lineage_id=PX.lineage_id(pipeline),
        perception_pipeline_sha256=PX.build_pipeline_manifest(pipeline)["manifest_sha256"],
        encoder_param_sha256=encoder_param_sha256,
        belief_dim=int(getattr(module, "belief_dim", 0)),
        state_sha256=state_hash(module), init_seed=int(seed),
        training_role=training_role, n_updates=int(n_updates),
        protocol_sha256=protocol_sha256, campaign_sha256=campaign_sha256)


def assert_checkpoint_usable(identity: Dict[str, Any], *,
                             pipeline: str = PX.SELECTED_PIPELINE,
                             belief_dim: Optional[int] = None,
                             condition: Optional[str] = None,
                             protocol_sha256: Optional[str] = None,
                             campaign_sha256: Optional[str] = None) -> Dict[str, Any]:
    """Refuse an unusable checkpoint by name, before it can produce a number.

    The failures rejected here, each one a way a number could look like a result and not be:

    * a **legacy checkpoint** paired with the new perception manifest, or the reverse;
    * a checkpoint whose belief width does not match the condition it is used for;
    * a **recurrent checkpoint under the stateless condition**, or the reverse — the case
      belief width alone cannot catch since the 2026-08-17 amendment made both widths 256;
    * an **old zero-parameter-control artifact** under the corrected condition;
    * a checkpoint carrying no protocol or campaign identity, or carrying a superseded one.
    """
    record = PX.assert_lineage_compatible(identity, pipeline=pipeline, what="checkpoint")
    if identity.get("inherits_legacy_weights"):
        raise PX.LineageError(
            "this checkpoint declares inherited legacy weights; Phase 3-F reuses the Stage B "
            "architecture and its loss discipline, never its trained weights (contract §9)")

    got_condition = identity.get("condition")
    if got_condition in cfg.RETIRED_CONDITIONS:
        raise PredictorError(
            f"checkpoint carries the retired condition {got_condition!r}, which was a "
            "zero-parameter control; it is superseded by "
            f"{cfg.RETIRED_CONDITIONS[got_condition]!r} and is not a valid artifact of the "
            "corrected campaign")
    if condition is not None and got_condition != condition:
        raise PredictorError(
            f"checkpoint condition {got_condition!r} does not match {condition!r}; "
            "cross-condition checkpoint reuse is never valid")

    want_family = cfg.INTEGRATOR_FAMILY.get(condition) if condition else None
    got_family = identity.get("integrator_family")
    if want_family is not None:
        if got_family is None:
            raise PredictorError(
                "checkpoint carries no integrator family. Since the capacity amendment the "
                "recurrent and stateless two-eye conditions share a belief width, so family "
                "is load-bearing identity and its absence is refused rather than assumed.")
        if got_family != want_family:
            raise PredictorError(
                f"integrator family {got_family!r} cannot be used under a {want_family!r} "
                "condition; the two families differ in temporal persistence, which is the "
                "one variable the two-eye contrast isolates")
    if condition is not None and identity.get("stateless") is not None:
        if bool(identity["stateless"]) != cfg.is_stateless(condition):
            raise PredictorError(
                f"checkpoint stateless={identity['stateless']} does not match condition "
                f"{condition!r}; a stateful checkpoint under the stateless control (or the "
                "reverse) would silently reintroduce the variable being ablated")

    if belief_dim is not None and int(identity.get("belief_dim", -1)) != int(belief_dim):
        raise PredictorError(
            f"checkpoint belief width {identity.get('belief_dim')} does not match the "
            f"condition's {belief_dim}; a predictor cannot be moved between conditions")

    got_protocol = identity.get("protocol_version")
    if got_protocol in cfg.SUPERSEDED_PROTOCOL_VERSIONS:
        raise PredictorError(
            f"checkpoint was produced under superseded protocol {got_protocol!r}; the "
            f"current revision is {cfg.PROTOCOL_VERSION!r} and its condition definitions "
            "differ")
    if protocol_sha256 is not None:
        if identity.get("protocol_sha256") != protocol_sha256:
            raise PredictorError(
                f"checkpoint protocol hash {identity.get('protocol_sha256')} does not match "
                f"{protocol_sha256}")
    if campaign_sha256 is not None:
        if identity.get("campaign_sha256") != campaign_sha256:
            raise PredictorError(
                f"checkpoint campaign hash {identity.get('campaign_sha256')} does not match "
                f"{campaign_sha256}; no artifact may claim compatibility with two campaigns")
    return record


def assert_no_legacy_reuse(identity: Dict[str, Any]) -> None:
    """Refuse a Phase 3-D / online-bridge checkpoint outright."""
    pipeline = identity.get("pipeline")
    if pipeline == PX.PIPELINE_LEGACY:
        raise PX.LineageError(
            "a legacy centre-crop checkpoint may not be fed full-strip latents and treated "
            "as a valid predictor. Frozen encoder weights do not make latents comparable "
            "when preprocessing changes (contract §9): train a Phase 3-F predictor instead.")
    if identity.get("experiment_id") in ("online_random_walk_bridge_v1",
                                         "phase_3d_discovery_v1",
                                         "phase_3e_online_accommodation_v1"):
        raise PX.LineageError(
            f"checkpoint from {identity.get('experiment_id')!r} belongs to the legacy "
            "perceptual lineage and cannot be reused by Phase 3-F")


# ---------------------------------------------------------------------------
# Residual, in the authoritative metric family.
# ---------------------------------------------------------------------------

def per_transition_residual(pred_lr: np.ndarray, target_lr: np.ndarray) -> float:
    """The equal-eye mean cosine distance — the authoritative reported residual.

    Deliberately excludes the MSE term the loss carries, preserving the Stage B distinction
    between the training loss and the reported metric (contract §7.3/§7.4, §14.2).
    """
    from seed_world import phase3d_factorial as FA
    return float(FA.per_transition_error(np.asarray(pred_lr).reshape(1, -1),
                                         np.asarray(target_lr).reshape(1, -1))[0])


def build_predictor_manifest(belief_dim: int) -> Dict[str, Any]:
    """The hashed declaration of the predictor lineage."""
    module = build_predictor(belief_dim, seed=0)
    content = {
        "schema": "phase3f_predictor_manifest",
        "schema_version": cfg.SCHEMA_MANIFEST,
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "topology": "Stage B BinocularResidualActionForwardModel, belief-conditioned trunk",
        "belief_dim": int(belief_dim),
        "latent_dim": cfg.BINOCULAR_LATENT_DIM,
        "action_encoder_hidden": cfg.ACTION_ENCODER_HIDDEN,
        "trunk_hidden": cfg.TRUNK_HIDDEN,
        "parameters": parameter_count(module),
        "output_convention": cfg.PREDICTOR_OUTPUT_CONVENTION,
        "residual_head_starts_near_zero": False,
        "residual_head_note": ("Stage B §14.4: nothing zeroes the trunk's final layer, so an "
                               "untrained model does not begin at copy-last"),
        "training_loss": cfg.TRAINING_LOSS,
        "reported_residual": cfg.REPORTED_RESIDUAL,
        "optimizer": cfg.OPTIMIZER,
        "learning_rate": cfg.PREDICTOR_LEARNING_RATE,
        "weight_decay": cfg.WEIGHT_DECAY,
        "grad_clip_norm": cfg.GRAD_CLIP_NORM,
        "batch_size": cfg.ONLINE_BATCH_SIZE,
        "lr_scheduler": cfg.LR_SCHEDULER,
        "sweep": False,
        "lineage": {"pipeline": PX.SELECTED_PIPELINE,
                    "lineage_id": PX.lineage_id(),
                    "perception_pipeline_sha256":
                        PX.build_pipeline_manifest()["manifest_sha256"],
                    "encoder_param_sha256": COMMITTED_ENCODER_PARAM_SHA256,
                    "legacy_weights_reused": False,
                    "cross_lineage_residual_comparison_permitted": False},
    }
    return {"content": content, "manifest_sha256": sha256_of(content)}


__all__ = [
    "PredictorError", "Phase3FForwardModel", "build_predictor", "parameter_count",
    "state_hash", "CheckpointIdentity", "make_identity", "assert_checkpoint_usable",
    "assert_no_legacy_reuse", "per_transition_residual", "build_predictor_manifest",
]
