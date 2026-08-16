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
    checksum and the training identity are one fact, and separating them is exactly how a
    checkpoint gets paired with the wrong pixels.
    """

    condition: str
    pipeline: str
    lineage_id: str
    perception_pipeline_sha256: str
    encoder_param_sha256: str
    belief_dim: int
    state_sha256: str
    init_seed: int
    training_role: str
    n_updates: int
    experiment_id: str = cfg.EXPERIMENT_ID
    protocol_version: str = cfg.PROTOCOL_VERSION

    def as_record(self) -> Dict[str, Any]:
        return {"schema": "phase3f_checkpoint_identity",
                "schema_version": cfg.SCHEMA_CHECKPOINT,
                "experiment_id": self.experiment_id,
                "protocol_version": self.protocol_version,
                "condition": self.condition,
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
                  n_updates: int, pipeline: str = PX.SELECTED_PIPELINE,
                  encoder_param_sha256: str = COMMITTED_ENCODER_PARAM_SHA256
                  ) -> CheckpointIdentity:
    """Bind a live module to its lineage."""
    return CheckpointIdentity(
        condition=condition, pipeline=PX.check_pipeline(pipeline),
        lineage_id=PX.lineage_id(pipeline),
        perception_pipeline_sha256=PX.build_pipeline_manifest(pipeline)["manifest_sha256"],
        encoder_param_sha256=encoder_param_sha256,
        belief_dim=int(getattr(module, "belief_dim", 0)),
        state_sha256=state_hash(module), init_seed=int(seed),
        training_role=training_role, n_updates=int(n_updates))


def assert_checkpoint_usable(identity: Dict[str, Any], *,
                             pipeline: str = PX.SELECTED_PIPELINE,
                             belief_dim: Optional[int] = None) -> Dict[str, Any]:
    """Refuse an unusable checkpoint by name, before it can produce a number.

    Three failures the contract calls out explicitly, each rejected here:

    * a **legacy checkpoint** paired with the new perception manifest;
    * a **new checkpoint** paired with the legacy manifest;
    * a checkpoint whose belief width does not match the condition it is being used for.
    """
    record = PX.assert_lineage_compatible(identity, pipeline=pipeline, what="checkpoint")
    if identity.get("inherits_legacy_weights"):
        raise PX.LineageError(
            "this checkpoint declares inherited legacy weights; Phase 3-F reuses the Stage B "
            "architecture and its loss discipline, never its trained weights (contract §9)")
    if belief_dim is not None and int(identity.get("belief_dim", -1)) != int(belief_dim):
        raise PredictorError(
            f"checkpoint belief width {identity.get('belief_dim')} does not match the "
            f"condition's {belief_dim}; a predictor cannot be moved between conditions")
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
