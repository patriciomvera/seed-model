"""Discovery transition dataset — paired-arm rollout, per-eye encoding, emit (task §4,§7).

Rolls out static-world random-walk trajectories on the DISCOVERY layouts only, encodes each
pose through both morphology arms, and emits transitions with the agent-facing payload kept
STRUCTURALLY separate from the recorder-only provenance sidecar.

Paired intervention (task §4). The trajectory — spawn, action sequence, and body-pose
sequence — is built ONCE per (layout, trajectory), morphology-free: it depends only on the
policy RNG and the shared body radius (identical across arms), so no morphology-dependent
code consumes RNG state. Both arms then encode that one shared trajectory. Pairing therefore
holds by construction; the asserts here make a divergence a loud failure:

  * duplicated-channel arm (legacy identifier ``colocated``), every step:
    ``left_strip == right_strip`` and ``z_L == z_R`` bit-for-bit (one line exercising
    morphology derivation, rasterization, and encoder determinism);
  * across arms, every step: identical actions and identical body poses (shared trajectory).

Held-out layouts are never rolled out, encoded, or emitted here (task §6).

Payload vs provenance (task §7). The model-facing payload — ``transition_id, z_L_t, z_R_t,
action, z_L_t1, z_R_t1`` — is written to a ``.npz`` that contains NOTHING else. God's-eye
provenance — poses, layout ids, seeds, manifest hashes — lives only in a separate JSON
sidecar. The default payload loader (:class:`PayloadView`) exposes no API returning a pose,
layout geometry, or any other god's-eye field: the separation is structural, by file, not by
convention.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from seed_world import collision as C
from seed_world.binocular import sample_binocular
from seed_world.geometry import World
from seed_world.layouts import (
    BODY_RADIUS,
    LayoutSpec,
    build_layout_manifest,
    discovery_layout_ids,
    layout_spec_by_id,
)
from seed_world.morphology import MorphologyConfig
from seed_world.manifest import build_morphology_manifest
from seed_world.encoder import build_encoder_manifest
from seed_world.pipeline import (
    build_perception_pipeline_manifest,
    encode_binocular,
    renderer_for_world,
)
from seed_world.policy import POLICY_MANIFEST, manifest_hash as policy_manifest_hash
from seed_world.policy import random_walk_action
from seed_world.pose import BodyPose
from seed_world.provenance import round_field, sha256_of

SCHEMA_VERSION: str = "swm-v0.2-transitions-1.0"
POLICY_SEED_BASE: int = 770001


# ---------------------------------------------------------------------------
# Arms and generation config.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Arm:
    """One morphology arm: a name and its authoritative config."""
    name: str
    morphology: MorphologyConfig

    @property
    def is_colocated(self) -> bool:
        return self.morphology.eye_placement == "colocated"


def default_arms() -> Tuple[Arm, Arm]:
    """The two paired arms: primary binocular (b=0.5D) and the duplicated-channel capacity
    control (b=0, s=0, f=r, α=0, 120° union panorama, bit-identical channels).

    The arm name and ``eye_placement`` value ``"colocated"`` are **preserved legacy
    identifiers** for the duplicated-channel capacity control — both are hashed (morphology
    manifest; canonical core of every ``transition_id``), so neither is renamed. Neither
    denotes the *co-located divergent control*, which is reserved and was never generated
    (CONTRACT §9, §17).

    This pair is capacity-matched — channel count, left/right ordering, per-channel
    dimensionality, and total model-facing input dimensionality are identical — but it bundles
    five differences (separation/parallax, eye-axis orientation, 180° vs 120° panorama,
    inter-channel diversity, and eye-origin longitudinal position). It therefore does not
    isolate interocular separation (CONTRACT §17.3-§17.4).
    """
    return (
        Arm("primary", MorphologyConfig(interocular_ratio=0.5)),
        Arm("colocated", MorphologyConfig(interocular_ratio=0.0, eye_placement="colocated")),
    )


@dataclass(frozen=True)
class GenerationConfig:
    """Resolved generation-contract values (task checkpoint)."""
    n_discovery: int = 8
    n_heldout: int = 4
    trajectories_per_layout: int = 4
    steps_per_trajectory: int = 100
    policy_seed_base: int = POLICY_SEED_BASE
    latent_dtype: str = "float32"
    schema_version: str = SCHEMA_VERSION


# ---------------------------------------------------------------------------
# Morphology-free trajectory (shared across arms).
# ---------------------------------------------------------------------------

def trajectory_id(lid: str, traj_idx: int) -> str:
    return f"{lid}:t{traj_idx:03d}"


def build_trajectory(world: World, spawn: BodyPose, layout_idx: int, traj_idx: int,
                     steps: int, *, policy_seed_base: int = POLICY_SEED_BASE,
                     radius: float = BODY_RADIUS) -> Tuple[List[BodyPose], np.ndarray]:
    """Build one morphology-free trajectory: ``steps+1`` poses and ``steps`` actions.

    RNG depends only on ``(policy_seed_base, layout_idx, traj_idx)``; motion uses the shared
    body radius via swept-disc collision. Both arms consume this same trajectory, so the
    poses and actions are morphology-independent by construction.
    """
    rng = np.random.default_rng([policy_seed_base, layout_idx, traj_idx])
    poses: List[BodyPose] = [spawn]
    actions = np.empty((steps, 2), dtype=np.float64)
    for k in range(steps):
        turn, forward = random_walk_action(rng)
        actions[k] = (turn, forward)
        turned = poses[-1].turned(turn)
        hx, hy = turned.h
        nx, ny = C.swept_disc_move(world, turned.x, turned.y, hx * forward, hy * forward, radius)
        poses.append(BodyPose(nx, ny, turned.heading))
    return poses, actions


# ---------------------------------------------------------------------------
# Per-arm encoding of a shared trajectory.
# ---------------------------------------------------------------------------

def encode_trajectory(world: World, poses: List[BodyPose], morphology: MorphologyConfig,
                      renderer, encoder) -> List:
    """Encode each pose into a ``BinocularLatent`` for one arm.

    For the duplicated-channel capacity control (legacy identifier ``colocated``), asserts the
    two eyes' strips AND latents are bit-identical at every pose — the single line that
    verifies morphology derivation, rasterization, and encoder determinism together. The two
    casts are performed independently and coincidentally by ``sample_binocular``; neither
    channel is copied from the other (CONTRACT §17.1).
    """
    is_colocated = morphology.eye_placement == "colocated"
    latents = []
    for pose in poses:
        percept = sample_binocular(world, pose, morphology)
        if is_colocated:
            sL = renderer.render(percept.left.distances)
            sR = renderer.render(percept.right.distances)
            assert np.array_equal(sL, sR), "co-located control: left/right strips differ"
        lat = encode_binocular(percept, renderer, encoder)
        if is_colocated:
            assert np.array_equal(lat.z_L, lat.z_R), "co-located control: z_L != z_R"
        latents.append(lat)
    return latents


def _transition_id(arm: Arm, lid: str, tid: str, step: int,
                   pose_t: BodyPose, pose_t1: BodyPose, action: np.ndarray) -> str:
    core = {
        "interocular_ratio": arm.morphology.interocular_ratio,
        "eye_placement": arm.morphology.eye_placement,
        "layout_id": lid,
        "trajectory_id": tid,
        "step_index": step,
        "pose_t": [round_field(pose_t.x), round_field(pose_t.y), round_field(pose_t.heading)],
        "pose_t1": [round_field(pose_t1.x), round_field(pose_t1.y), round_field(pose_t1.heading)],
        "action": [round_field(float(action[0])), round_field(float(action[1]))],
    }
    return sha256_of(core)


# ---------------------------------------------------------------------------
# Payload / provenance containers (structurally separate).
# ---------------------------------------------------------------------------

@dataclass
class _ArmAccumulator:
    transition_id: List[str] = field(default_factory=list)
    z_L_t: List[np.ndarray] = field(default_factory=list)
    z_R_t: List[np.ndarray] = field(default_factory=list)
    action: List[np.ndarray] = field(default_factory=list)
    z_L_t1: List[np.ndarray] = field(default_factory=list)
    z_R_t1: List[np.ndarray] = field(default_factory=list)
    provenance: List[Dict[str, Any]] = field(default_factory=list)


class PayloadView:
    """Model-facing view of a transition payload — the ONLY fields a model may read.

    Exposes ``transition_id, z_L_t, z_R_t, action, z_L_t1, z_R_t1`` and nothing else. There
    is deliberately no method or attribute returning a pose, layout id, geometry, ray hit
    point, or any other god's-eye field: that information is not in the payload file at all
    (it lives only in the provenance sidecar), so the separation is structural.
    """

    _FIELDS = ("transition_id", "z_L_t", "z_R_t", "action", "z_L_t1", "z_R_t1")

    def __init__(self, arrays: Dict[str, np.ndarray]):
        missing = set(self._FIELDS) - set(arrays)
        extra = set(arrays) - set(self._FIELDS)
        assert not missing, f"payload missing fields: {missing}"
        assert not extra, f"payload has non-model-facing fields: {extra}"
        self._a = {k: arrays[k] for k in self._FIELDS}

    def __len__(self) -> int:
        return int(self._a["transition_id"].shape[0])

    @property
    def fields(self) -> Tuple[str, ...]:
        return self._FIELDS

    def __getitem__(self, name: str) -> np.ndarray:
        if name not in self._FIELDS:
            raise KeyError(f"{name!r} is not a model-facing field; provenance is separate.")
        return self._a[name]


def load_payload(path: str) -> PayloadView:
    """Load a payload ``.npz`` as a :class:`PayloadView` (model-facing fields only)."""
    with np.load(path, allow_pickle=False) as z:
        arrays = {k: z[k] for k in z.files}
    return PayloadView(arrays)


def load_provenance(path: str) -> Dict[str, Any]:
    """Load a provenance sidecar JSON (recorder-only; never a model input)."""
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


# ---------------------------------------------------------------------------
# Generation entry point.
# ---------------------------------------------------------------------------

def generate(out_dir: str, *, config: Optional[GenerationConfig] = None, encoder,
             arms: Optional[Tuple[Arm, ...]] = None,
             source_commit: str = "UNRECORDED",
             creation_timestamp: str = "UNRECORDED") -> Dict[str, Any]:
    """Generate the paired-arm discovery transition dataset and write all artifacts.

    Writes, per arm: ``<arm>_payload.npz`` (agent-facing) and ``<arm>_provenance.json``
    (recorder-only). Also writes ``layout_manifest.json`` and ``dataset_manifest.json``.
    Returns the dataset manifest. Discovery layouts only; held-out layouts are never touched.
    """
    cfg = config or GenerationConfig()
    arms = arms or default_arms()
    os.makedirs(out_dir, exist_ok=True)

    # Layout manifest (split assigned at generation time) + discovery ids.
    layout_manifest = build_layout_manifest(
        n_discovery=cfg.n_discovery, n_heldout=cfg.n_heldout,
        source_commit=source_commit, creation_timestamp=creation_timestamp)
    with open(os.path.join(out_dir, "layout_manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(layout_manifest, fh, indent=1)
    disc_ids = discovery_layout_ids(layout_manifest)
    held_ids = set(L["layout_id"] for L in layout_manifest["content"]["layouts"]
                   if L["split"] == "held_out")

    # Shared manifest hashes.
    encoder_manifest = build_encoder_manifest(revision=getattr(encoder, "revision", None))
    pipeline_manifest = build_perception_pipeline_manifest(latent_storage_dtype=cfg.latent_dtype)
    encoder_param_sha256 = getattr(encoder, "param_sha256", "UNVERIFIED")
    morph_manifests = {a.name: build_morphology_manifest(a.morphology) for a in arms}

    acc: Dict[str, _ArmAccumulator] = {a.name: _ArmAccumulator() for a in arms}

    for lid in disc_ids:
        assert lid not in held_ids, "held-out layout entered the discovery loop"
        spec: LayoutSpec = layout_spec_by_id(lid)
        layout_idx = int(lid.split("_")[1])
        world = spec.world
        renderer = renderer_for_world(world)
        for traj_idx in range(cfg.trajectories_per_layout):
            tid = trajectory_id(lid, traj_idx)
            poses, actions = build_trajectory(
                world, spec.spawn, layout_idx, traj_idx, cfg.steps_per_trajectory,
                policy_seed_base=cfg.policy_seed_base, radius=BODY_RADIUS)
            # Encode the ONE shared trajectory through every arm.
            arm_latents = {a.name: encode_trajectory(world, poses, a.morphology, renderer, encoder)
                           for a in arms}
            for a in arms:
                lat = arm_latents[a.name]
                acc_a = acc[a.name]
                mh = morph_manifests[a.name]["manifest_sha256"]
                for k in range(cfg.steps_per_trajectory):
                    p_t, p_t1 = poses[k], poses[k + 1]
                    tx = _transition_id(a, lid, tid, k, p_t, p_t1, actions[k])
                    acc_a.transition_id.append(tx)
                    acc_a.z_L_t.append(lat[k].z_L)
                    acc_a.z_R_t.append(lat[k].z_R)
                    acc_a.action.append(actions[k])
                    acc_a.z_L_t1.append(lat[k + 1].z_L)
                    acc_a.z_R_t1.append(lat[k + 1].z_R)
                    acc_a.provenance.append({
                        "transition_id": tx,
                        "pose_t": [round_field(p_t.x), round_field(p_t.y), round_field(p_t.heading)],
                        "pose_t1": [round_field(p_t1.x), round_field(p_t1.y), round_field(p_t1.heading)],
                        "layout_id": lid,
                        "trajectory_id": tid,
                        "step_index": k,
                        "seeds": {"policy_seed_base": cfg.policy_seed_base,
                                  "layout_idx": layout_idx, "traj_idx": traj_idx,
                                  "layout_generation_seed": spec.generation_seed},
                        "morphology_manifest_sha256": mh,
                        "encoder_manifest_sha256": encoder_manifest["manifest_sha256"],
                        "encoder_param_sha256": encoder_param_sha256,
                        "layout_manifest_sha256": layout_manifest["manifest_sha256"],
                        "perception_pipeline_manifest_sha256": pipeline_manifest["manifest_sha256"],
                    })

    # Cross-arm pairing check: identical actions across arms (shared trajectory).
    ref = arms[0].name
    for a in arms[1:]:
        assert np.array_equal(np.asarray(acc[a.name].action), np.asarray(acc[ref].action)), \
            "paired arms diverged in the action sequence"

    dtype = np.dtype(cfg.latent_dtype)
    arm_files: Dict[str, Dict[str, str]] = {}
    for a in arms:
        acc_a = acc[a.name]
        # Held-out guard: every emitted transition is from a discovery layout.
        emitted_layouts = {p["layout_id"] for p in acc_a.provenance}
        assert emitted_layouts <= set(disc_ids), "a held-out layout produced transitions"
        payload = {
            "transition_id": np.asarray(acc_a.transition_id, dtype=object).astype("U64"),
            "z_L_t": np.asarray(acc_a.z_L_t, dtype=dtype),
            "z_R_t": np.asarray(acc_a.z_R_t, dtype=dtype),
            "action": np.asarray(acc_a.action, dtype=np.float64),
            "z_L_t1": np.asarray(acc_a.z_L_t1, dtype=dtype),
            "z_R_t1": np.asarray(acc_a.z_R_t1, dtype=dtype),
        }
        PayloadView(payload)  # structural check: exactly the model-facing fields
        payload_path = os.path.join(out_dir, f"{a.name}_payload.npz")
        np.savez_compressed(payload_path, **payload)
        prov_path = os.path.join(out_dir, f"{a.name}_provenance.json")
        with open(prov_path, "w", encoding="utf-8") as fh:
            json.dump({"schema_version": cfg.schema_version, "arm": a.name,
                       "morphology_manifest_sha256": morph_manifests[a.name]["manifest_sha256"],
                       "n_transitions": len(acc_a.transition_id),
                       "transitions": acc_a.provenance}, fh, indent=1)
        arm_files[a.name] = {"payload": os.path.basename(payload_path),
                             "provenance": os.path.basename(prov_path)}

    # Environment provenance (records the pinned stack; determinism is within-stack only).
    env = {"numpy_version": np.__version__}
    if hasattr(encoder, "runtime_provenance"):
        try:
            env.update(encoder.runtime_provenance())
        except Exception:
            pass

    n_per_arm = cfg.n_discovery * cfg.trajectories_per_layout * cfg.steps_per_trajectory
    dataset_manifest = {
        "schema_version": cfg.schema_version,
        "static_world": True,
        "config": {"n_discovery": cfg.n_discovery, "n_heldout": cfg.n_heldout,
                   "trajectories_per_layout": cfg.trajectories_per_layout,
                   "steps_per_trajectory": cfg.steps_per_trajectory,
                   "policy_seed_base": cfg.policy_seed_base,
                   "latent_dtype": cfg.latent_dtype},
        "arms": [{"name": a.name, "interocular_ratio": a.morphology.interocular_ratio,
                  "eye_placement": a.morphology.eye_placement,
                  "morphology_manifest_sha256": morph_manifests[a.name]["manifest_sha256"],
                  **arm_files[a.name], "n_transitions": n_per_arm} for a in arms],
        "payload_fields": list(PayloadView._FIELDS),
        "provenance_only_fields": ["pose_t", "pose_t1", "layout_id", "trajectory_id",
                                   "step_index", "seeds", "morphology_manifest_sha256",
                                   "encoder_manifest_sha256", "encoder_param_sha256",
                                   "layout_manifest_sha256",
                                   "perception_pipeline_manifest_sha256"],
        "manifests": {
            "layout_manifest_sha256": layout_manifest["manifest_sha256"],
            "encoder_manifest_sha256": encoder_manifest["manifest_sha256"],
            "encoder_param_sha256": encoder_param_sha256,
            "perception_pipeline_manifest_sha256": pipeline_manifest["manifest_sha256"],
            "policy_manifest_hash": policy_manifest_hash(),
        },
        "discovery_layout_ids": disc_ids,
        "held_out_layout_ids": sorted(held_ids),
        "environment": env,
        "provenance": {"source_commit": source_commit, "creation_timestamp": creation_timestamp},
    }
    with open(os.path.join(out_dir, "dataset_manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(dataset_manifest, fh, indent=1)
    return dataset_manifest


__all__ = [
    "SCHEMA_VERSION", "POLICY_SEED_BASE", "Arm", "default_arms", "GenerationConfig",
    "trajectory_id", "build_trajectory", "encode_trajectory",
    "PayloadView", "load_payload", "load_provenance", "generate",
]
