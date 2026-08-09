"""Manifest-ordered ``f_self`` checkpoint loading, verification, and freezing.

Phase 3-D evaluates predictors it did not train. The whole scientific weight of that rests on
three things being true and *provable*: the weights are the ones the closed campaign selected,
they are frozen, and their identity survives into every number reported downstream.

**Manifest-ordered, never hard-coded.** The loader is built around an explicit, ordered list
of checkpoints supplied by a hashed manifest. There is no single-checkpoint default anywhere:
:func:`load_manifest_ordered` returns a list, callers iterate it, and the checkpoint block is
a first-class field on every cell, contrast, CSV row and figure. The preferred candidate is
all **five** formally selected binocular checkpoints used as checkpoint-level blocks; using a
smaller subset requires Pato's explicit approval, an outcome-independent selection rule, a
documented resource justification, and preservation of the unused checkpoint identities in
provenance — all of which the manifest has fields for, and none of which this module will
invent.

**What "frozen" means here.** :class:`FrozenPredictor` puts the module in ``eval()``, clears
``requires_grad`` on every parameter, refuses to expose ``train()``, evaluates under
``torch.inference_mode``, and fingerprints parameters *and* buffers so a change to a running
statistic would be caught as readily as a change to a weight. Nothing in Phase 3-D constructs
an optimizer over these parameters, and nothing fine-tunes on autonomous motion.

**The missing-artifact case is a blocker, not a workaround.** :func:`expected_formal_entries`
returns the five checkpoints the campaign selected with their identities preserved and their
hashes empty, and :func:`assert_provenance_complete` refuses them. Nothing loads on faith. When
the real artifacts *are* supplied out of band, they are registered through
``phase3d_import.py``, which recomputes both hashes and cross-checks them against the
campaign's own selection records.

**Two hashes, never conflated** (:data:`HASH_SEMANTICS`). ``file_sha256`` certifies the
serialized bytes arrived intact; ``checkpoint_sha256`` certifies the *weights* and is the value
the online bridge's selection records carry. A re-serialized checkpoint changes the first and
keeps the second — which is precisely the case where only one of them answers the question that
matters.
"""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import torch

from seed_world import phase3d_config as cfg
from seed_world import stage_b_config as sbcfg
from seed_world import stage_b_model as M
from seed_world.encoder_guard import COMMITTED_ENCODER_PARAM_SHA256
from seed_world.provenance import sha256_of

#: Availability markers. The distinction matters: a *missing* artifact blocks a real run, a
#: *fixture* artifact is fine for infrastructure tests and must never enter a discovery index.
AVAILABILITY_PRESENT: str = "PRESENT"
AVAILABILITY_MISSING: str = "UNAVAILABLE_IN_THIS_REPOSITORY"
AVAILABILITY_FIXTURE: str = "SIGNED_TEST_FIXTURE"

#: Provenance fields every entry must carry before a real discovery run may start.
REQUIRED_PROVENANCE_FIELDS: Tuple[str, ...] = (
    "file_sha256", "checkpoint_sha256", "encoder_param_sha256",
    "morphology_manifest_sha256", "perception_pipeline_manifest_sha256",
    "training_manifest_sha256", "selection_record_sha256",
)

#: **Two hashes, and they are not interchangeable.**
#:
#: ``file_sha256``
#:     SHA-256 of the serialized ``.pt`` bytes. It certifies the artifact was transported
#:     intact, and it changes with the torch serialization format, the zip container, and any
#:     re-save — so it is a *custody* check, not an identity.
#: ``checkpoint_sha256``
#:     SHA-256 over the model state itself (``stage_b_model.state_dict_sha256``: parameter
#:     names in sorted order, then their raw bytes). This is the **identity** the online
#:     bridge's own selection records carry, and it is what travels into every Phase 3-D cell,
#:     contrast, CSV row and figure.
#:
#: The two are never equal, and conflating them is a real failure mode: a re-serialized
#: checkpoint has a different ``file_sha256`` and the *same* ``checkpoint_sha256``, which is
#: exactly the case where only one of the two answers "are these the same weights?".
HASH_SEMANTICS: Dict[str, str] = {
    "file_sha256": "SHA-256 of the serialized .pt bytes (transport custody)",
    "checkpoint_sha256": ("SHA-256 over the model state via stage_b_model.state_dict_sha256 "
                          "(weight identity; the value the campaign's selection records use)"),
    "expected_to_be_equal": "false",
}


class CheckpointError(RuntimeError):
    """A checkpoint failed verification, or its provenance is incomplete."""


class MissingCheckpointArtifacts(CheckpointError):
    """The real formal checkpoints are not available; a real discovery run is blocked."""


class FrozenPredictorViolation(RuntimeError):
    """A frozen predictor changed, or was asked to leave evaluation mode."""


def file_sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


# ---------------------------------------------------------------------------
# One checkpoint's identity.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class CheckpointEntry:
    """One ``f_self`` checkpoint, with the identity Phase 3-D must carry everywhere.

    ``block_index`` is the Phase 3-D checkpoint block (its replicate unit).
    ``formal_replicate`` and ``selected_update`` are the *closed campaign's* identities and
    are preserved verbatim — they are provenance, not a renaming opportunity.
    """

    block_index: int
    formal_replicate: int
    selected_update: int
    relative_path: str
    #: Weight identity — see :data:`HASH_SEMANTICS`. This is the value the campaign's own
    #: selection records call ``checkpoint_sha256``, and the one that travels downstream.
    checkpoint_sha256: Optional[str] = None
    #: Transport custody — the serialized ``.pt`` bytes. Never equal to the above.
    file_sha256: Optional[str] = None
    availability: str = AVAILABILITY_MISSING
    arm: str = cfg.ARM
    latent_dim: int = sbcfg.BINOCULAR_LATENT_DIM
    encoder_param_sha256: Optional[str] = None
    morphology_manifest_sha256: Optional[str] = None
    perception_pipeline_manifest_sha256: Optional[str] = None
    training_manifest_sha256: Optional[str] = None
    selection_record_sha256: Optional[str] = None
    source_experiment_id: str = cfg.BRIDGE_EXPERIMENT_ID
    source_protocol_version: str = cfg.BRIDGE_PROTOCOL_VERSION

    @property
    def right_censored(self) -> bool:
        """True when this checkpoint sits on the closed campaign's registered ceiling.

        A right-censored checkpoint could not be bracketed on its right within the allocated
        budget. The flag travels with the checkpoint so no downstream reader can describe it
        as a converged predictor.
        """
        return int(self.selected_update) == cfg.BRIDGE_TOTAL_UPDATE_CEILING

    @property
    def block_id(self) -> str:
        return f"block-{self.block_index:02d}"

    def identity(self) -> Dict[str, Any]:
        """The compact identity stamped onto every cell, contrast, CSV row and figure."""
        return {
            "block_index": int(self.block_index),
            "block_id": self.block_id,
            "formal_replicate": int(self.formal_replicate),
            "selected_update": int(self.selected_update),
            "checkpoint_sha256": self.checkpoint_sha256,
            "right_censored": self.right_censored,
            "source_experiment_id": self.source_experiment_id,
        }

    def as_record(self) -> Dict[str, Any]:
        return {
            **self.identity(),
            "relative_path": self.relative_path,
            "file_sha256": self.file_sha256,
            "hash_semantics": HASH_SEMANTICS,
            "availability": self.availability,
            "arm": self.arm,
            "latent_dim": int(self.latent_dim),
            "encoder_param_sha256": self.encoder_param_sha256,
            "morphology_manifest_sha256": self.morphology_manifest_sha256,
            "perception_pipeline_manifest_sha256": self.perception_pipeline_manifest_sha256,
            "training_manifest_sha256": self.training_manifest_sha256,
            "selection_record_sha256": self.selection_record_sha256,
            "source_protocol_version": self.source_protocol_version,
        }

    def missing_provenance(self) -> List[str]:
        return [f for f in REQUIRED_PROVENANCE_FIELDS if not getattr(self, f)]


def expected_formal_entries(arm: str = cfg.ARM) -> List[CheckpointEntry]:
    """The five checkpoints the closed campaign selected, as they stand in this repository.

    Every entry carries its formal replicate and selected update — which *are* known and are
    recorded in ``phase3d_config`` — and a ``checkpoint_sha256`` of ``None``, because the
    files themselves are not here. That asymmetry is deliberate: the identity is preserved so
    provenance survives, and the hash stays empty so nothing can be loaded on faith.
    """
    updates = cfg.BRIDGE_SELECTED_UPDATES[arm]
    return [
        CheckpointEntry(
            block_index=i, formal_replicate=int(rep), selected_update=int(update),
            relative_path=(f"provenance/f_self_checkpoints/{arm}_replicate{rep}.pt"),
            availability=AVAILABILITY_MISSING, arm=arm,
            encoder_param_sha256=COMMITTED_ENCODER_PARAM_SHA256)
        for i, (rep, update) in enumerate(zip(cfg.BRIDGE_REPLICATES, updates))
    ]


# ---------------------------------------------------------------------------
# The hashed checkpoint manifest.
# ---------------------------------------------------------------------------

def build_checkpoint_manifest(entries: Sequence[CheckpointEntry], *,
                              approved_subset: bool = False,
                              unused_entries: Sequence[CheckpointEntry] = (),
                              subset_rule: Optional[str] = None,
                              resource_justification: Optional[str] = None,
                              source_commit: str = "UNRECORDED",
                              creation_timestamp: str = "UNRECORDED") -> Dict[str, Any]:
    """Assemble the hashed, **ordered** checkpoint manifest.

    ``unused_entries`` preserves the identities of checkpoints a smaller approved subset
    leaves out — required so a subset decision cannot quietly erase the checkpoints it
    declined to use.
    """
    entries = list(entries)
    blocks = [e.block_index for e in entries]
    if len(set(blocks)) != len(blocks):
        raise CheckpointError(f"duplicate checkpoint block indices: {blocks}")
    formal = [(e.formal_replicate, e.selected_update) for e in entries]
    if len(set(formal)) != len(formal):
        raise CheckpointError(f"duplicate formal replicate/update identities: {formal}")

    uses_all_five = len(entries) == len(cfg.BRIDGE_REPLICATES)
    content = {
        "schema": "phase3d_f_self_checkpoint_manifest",
        "schema_version": cfg.SCHEMA_CHECKPOINTS,
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "protocol_status": cfg.PROTOCOL_STATUS,
        "arm": cfg.ARM,
        "order_is_authoritative": True,
        "order_rule": "manifest order; loaders iterate it and never re-sort",
        "n_checkpoints": len(entries),
        "checkpoints": [e.as_record() for e in entries],
        "unused_checkpoint_identities": [e.identity() for e in unused_entries],
        "source_campaign": {
            "experiment_id": cfg.BRIDGE_EXPERIMENT_ID,
            "protocol_version": cfg.BRIDGE_PROTOCOL_VERSION,
            "campaign_date": cfg.BRIDGE_CAMPAIGN_DATE,
            "selected_updates": list(cfg.BRIDGE_SELECTED_UPDATES[cfg.ARM]),
        },
        "right_censoring": cfg.bridge_right_censoring(),
        "freezing": {
            "all_parameters_frozen": True,
            "evaluation_mode": True,
            "optimizer_constructed": False,
            "trained_in_phase_3d": False,
            "fine_tuned_on_autonomous_motion": False,
        },
        "replicate_unit": {
            "unit": "f_self checkpoint block",
            "not_replicate_units": ["transitions", "episodes", "layouts", "factorial cells"],
            "note": ("transitions, episodes, layouts and factorial cells are NOT independent "
                     "model replicates and are never treated as such"),
        },
        "checkpoint_set_decision": {
            "decision_key": cfg.DECISION_CHECKPOINT_SET,
            "status": cfg.APPROVAL_APPROVED if approved_subset else cfg.APPROVAL_PENDING,
            "uses_all_five_selected_checkpoints": uses_all_five,
            "subset_selection_rule": subset_rule,
            "subset_selection_rule_is_outcome_independent": bool(subset_rule) or None,
            "resource_justification": resource_justification,
            "requirements_for_a_smaller_set": cfg.CANDIDATE_DECISIONS[
                cfg.DECISION_CHECKPOINT_SET]["alternative_requires"],
        },
        "availability": {
            "counts": {a: sum(1 for e in entries if e.availability == a)
                       for a in (AVAILABILITY_PRESENT, AVAILABILITY_MISSING,
                                 AVAILABILITY_FIXTURE)},
            "note": ("a real discovery run requires every entry PRESENT with complete "
                     "provenance; SIGNED_TEST_FIXTURE entries exercise the loading contract "
                     "and may never enter a discovery index"),
        },
    }
    return {"content": content, "manifest_sha256": sha256_of(content),
            "provenance": {"source_commit": source_commit,
                           "creation_timestamp": creation_timestamp,
                           "note": "provenance excluded from manifest_sha256 (content only)."}}


def entries_from_manifest(manifest: Dict[str, Any]) -> List[CheckpointEntry]:
    """Rebuild the ordered entry list from a manifest, verifying its hash first."""
    content = manifest["content"]
    if sha256_of(content) != manifest["manifest_sha256"]:
        raise CheckpointError("checkpoint manifest hash mismatch; the manifest changed")
    out: List[CheckpointEntry] = []
    for rec in content["checkpoints"]:
        out.append(CheckpointEntry(
            block_index=int(rec["block_index"]),
            formal_replicate=int(rec["formal_replicate"]),
            selected_update=int(rec["selected_update"]),
            relative_path=rec["relative_path"],
            checkpoint_sha256=rec.get("checkpoint_sha256"),
            file_sha256=rec.get("file_sha256"),
            availability=rec.get("availability", AVAILABILITY_MISSING),
            arm=rec.get("arm", cfg.ARM),
            latent_dim=int(rec.get("latent_dim", sbcfg.BINOCULAR_LATENT_DIM)),
            encoder_param_sha256=rec.get("encoder_param_sha256"),
            morphology_manifest_sha256=rec.get("morphology_manifest_sha256"),
            perception_pipeline_manifest_sha256=rec.get(
                "perception_pipeline_manifest_sha256"),
            training_manifest_sha256=rec.get("training_manifest_sha256"),
            selection_record_sha256=rec.get("selection_record_sha256"),
            source_experiment_id=rec.get("source_experiment_id", cfg.BRIDGE_EXPERIMENT_ID),
            source_protocol_version=rec.get("source_protocol_version",
                                            cfg.BRIDGE_PROTOCOL_VERSION)))
    return out


def assert_provenance_complete(entries: Sequence[CheckpointEntry], *,
                               allow_fixtures: bool = False) -> Dict[str, Any]:
    """Refuse to proceed while any checkpoint's provenance is incomplete or absent.

    This is one of the conditions that blocks a real discovery run. It is deliberately
    unforgiving: a partially provenanced checkpoint is not a smaller problem than a missing
    one, because both make the resulting numbers unattributable.
    """
    if not entries:
        raise CheckpointError("the checkpoint list is empty; Phase 3-D needs at least one "
                              "manifest-ordered f_self checkpoint")
    missing_files = [e for e in entries if e.availability == AVAILABILITY_MISSING]
    fixtures = [e for e in entries if e.availability == AVAILABILITY_FIXTURE]
    incomplete = {e.block_id: e.missing_provenance() for e in entries
                  if e.missing_provenance()}

    if missing_files:
        raise MissingCheckpointArtifacts(
            "the formally selected f_self checkpoint artifacts are not available in this "
            "repository: "
            + ", ".join(f"{e.block_id} (formal replicate {e.formal_replicate}, selected "
                        f"update {e.selected_update})" for e in missing_files)
            + ". A real discovery run is BLOCKED until they are supplied and hash-verified. "
              "No unverified weights are substituted; the loading contract is exercised "
              "against signed fixtures instead.")
    if fixtures and not allow_fixtures:
        raise CheckpointError(
            f"{len(fixtures)} signed test fixture(s) present; fixtures exercise the loading "
            "contract but may never enter a discovery index")
    if incomplete:
        raise CheckpointError(f"incomplete checkpoint provenance: {incomplete}")
    return {"n_checkpoints": len(entries), "all_present": True, "provenance_complete": True,
            "right_censored_blocks": [e.block_id for e in entries if e.right_censored]}


# ---------------------------------------------------------------------------
# The frozen predictor.
# ---------------------------------------------------------------------------

@dataclass
class FrozenPredictor:
    """A loaded ``f_self``, frozen, in evaluation mode, with its identity attached.

    Calling it runs under ``torch.inference_mode``, which makes an accidental gradient
    impossible rather than merely absent.
    """

    entry: CheckpointEntry
    module: torch.nn.Module
    fingerprint_at_load: str

    def __post_init__(self) -> None:
        self.assert_frozen()

    # -- freezing ------------------------------------------------------------------

    def assert_frozen(self) -> None:
        if self.module.training:
            raise FrozenPredictorViolation(
                f"{self.entry.block_id} is in training mode; Phase 3-D evaluates only")
        hot = [n for n, p in self.module.named_parameters() if p.requires_grad]
        if hot:
            raise FrozenPredictorViolation(
                f"{self.entry.block_id} has parameters with requires_grad=True: {hot}")
        grads = [n for n, p in self.module.named_parameters() if p.grad is not None]
        if grads:
            raise FrozenPredictorViolation(
                f"{self.entry.block_id} carries populated gradients: {grads}")

    def fingerprint(self) -> str:
        """Hash of every parameter AND buffer.

        Buffers are included so a change to a running statistic would be caught as readily as
        a change to a weight. The Stage B model uses ``LayerNorm`` and therefore has no
        running statistics today — hashing buffers anyway is what keeps that true tomorrow.
        """
        h = hashlib.sha256()
        for name, tensor in sorted(self.module.state_dict().items()):
            h.update(name.encode("utf-8"))
            h.update(tensor.detach().cpu().numpy().tobytes())
        for name, buf in sorted(self.module.named_buffers()):
            h.update(b"buffer:")
            h.update(name.encode("utf-8"))
            h.update(buf.detach().cpu().numpy().tobytes())
        return h.hexdigest()

    def assert_unchanged(self, *, since: Optional[str] = None) -> str:
        """Assert no parameter, buffer, or mode changed since load (or since a marker)."""
        self.assert_frozen()
        now = self.fingerprint()
        want = since or self.fingerprint_at_load
        if now != want:
            raise FrozenPredictorViolation(
                f"{self.entry.block_id} changed during evaluation: {want} -> {now}")
        return now

    # -- evaluation ----------------------------------------------------------------

    def predict(self, z_t: np.ndarray, action: np.ndarray) -> np.ndarray:
        """Predict the next ordered binocular latent. Never mutates the module."""
        self.assert_frozen()
        zt = torch.as_tensor(np.asarray(z_t, dtype=np.float32))
        ac = torch.as_tensor(np.asarray(action, dtype=np.float32))
        with torch.inference_mode():
            out = self.module(zt, ac)
        return np.asarray(out.cpu().numpy(), dtype=np.float32)

    def identity(self) -> Dict[str, Any]:
        return {**self.entry.identity(), "loaded_fingerprint": self.fingerprint_at_load}


def load_checkpoint(entry: CheckpointEntry, root: str, *,
                    verify_hash: bool = True) -> FrozenPredictor:
    """Load ONE checkpoint, hash-verified, frozen, in evaluation mode.

    ``verify_hash`` exists so the *absence* of a recorded hash is an explicit, deliberate act
    at a call site rather than a silent default. Production paths never pass ``False``.
    """
    path = entry.relative_path if os.path.isabs(entry.relative_path) \
        else os.path.join(root, entry.relative_path)
    if not os.path.isfile(path):
        raise MissingCheckpointArtifacts(
            f"{entry.block_id}: checkpoint file not found at {entry.relative_path}; a real "
            "discovery run is blocked until the formal artifact is supplied")

    # 1. Transport custody: did the bytes arrive intact?
    digest = file_sha256(path)
    if verify_hash and entry.file_sha256 and digest != entry.file_sha256:
        raise CheckpointError(
            f"{entry.block_id}: file_sha256 mismatch at {entry.relative_path}: "
            f"file {digest} != manifest {entry.file_sha256}. The serialized artifact was "
            "truncated, re-saved, or substituted.")

    state = torch.load(path, map_location="cpu", weights_only=True)
    module = M.BinocularResidualActionForwardModel(latent_dim=int(entry.latent_dim))
    module.load_state_dict(state)
    module.eval()
    for p in module.parameters():
        p.requires_grad_(False)
        p.grad = None

    # 2. Weight identity: are these the weights the campaign selected? This is the check that
    #    cannot be skipped, because it is the one that answers the scientific question.
    state_sha = M.state_dict_sha256(module.state_dict())
    if verify_hash:
        if not entry.checkpoint_sha256:
            raise CheckpointError(
                f"{entry.block_id}: no expected checkpoint_sha256 recorded; loading "
                "unverified weights is forbidden")
        if state_sha != entry.checkpoint_sha256:
            raise CheckpointError(
                f"{entry.block_id}: checkpoint_sha256 mismatch at {entry.relative_path}: "
                f"model state {state_sha} != manifest {entry.checkpoint_sha256}. These are "
                "not the weights the campaign selected.")

    predictor = FrozenPredictor(entry=entry, module=module, fingerprint_at_load="")
    object.__setattr__(predictor, "fingerprint_at_load", predictor.fingerprint())
    predictor.assert_frozen()
    return predictor


def load_manifest_ordered(manifest: Dict[str, Any], root: str, *,
                          verify_hash: bool = True,
                          allow_fixtures: bool = False) -> List[FrozenPredictor]:
    """Load every checkpoint **in manifest order**, verifying provenance first.

    Returns a list, never a single predictor: the infrastructure is designed around a set of
    checkpoint-level blocks, so a caller cannot accidentally build a one-checkpoint analysis
    by using the API as intended.
    """
    entries = entries_from_manifest(manifest)
    assert_provenance_complete(entries, allow_fixtures=allow_fixtures)
    return [load_checkpoint(e, root, verify_hash=verify_hash) for e in entries]


def assert_no_state_change(predictors: Sequence[FrozenPredictor],
                           before: Sequence[str]) -> Dict[str, Any]:
    """Assert every predictor is bit-identical to its pre-evaluation fingerprint."""
    if len(predictors) != len(before):
        raise FrozenPredictorViolation("fingerprint count does not match predictor count")
    after = [p.assert_unchanged(since=b) for p, b in zip(predictors, before)]
    return {"n_predictors": len(predictors), "unchanged": True,
            "fingerprints": {p.entry.block_id: f for p, f in zip(predictors, after)},
            "covers": ["parameters", "buffers", "evaluation mode", "gradient state"]}


# ---------------------------------------------------------------------------
# Signed test fixtures (infrastructure only).
# ---------------------------------------------------------------------------

def write_fixture_checkpoint(path: str, *, seed: int, latent_dim: int =
                             sbcfg.BINOCULAR_LATENT_DIM) -> Dict[str, Any]:
    """Write a deterministic, signed stand-in checkpoint for infrastructure tests.

    It is a **fixture** and is labelled as one: the entry it produces carries
    ``availability = SIGNED_TEST_FIXTURE``, which :func:`assert_provenance_complete` refuses
    unless a caller explicitly opts in. It exercises the real loading contract — real model
    class, real ``state_dict``, real SHA-256 verification — while claiming nothing about the
    formal campaign's weights.
    """
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    module = M.build_model(int(seed), latent_dim=int(latent_dim))
    state = {k: v.detach().clone() for k, v in module.state_dict().items()}
    torch.save(state, path)
    return {"path": path, "file_sha256": file_sha256(path),
            "checkpoint_sha256": M.state_dict_sha256(state),
            "latent_dim": int(latent_dim), "seed": int(seed)}


__all__ = [
    "AVAILABILITY_PRESENT", "AVAILABILITY_MISSING", "AVAILABILITY_FIXTURE",
    "REQUIRED_PROVENANCE_FIELDS", "CheckpointError", "MissingCheckpointArtifacts",
    "FrozenPredictorViolation", "file_sha256", "CheckpointEntry", "expected_formal_entries",
    "build_checkpoint_manifest", "entries_from_manifest", "assert_provenance_complete",
    "FrozenPredictor", "load_checkpoint", "load_manifest_ordered", "assert_no_state_change",
    "write_fixture_checkpoint",
]
