"""Frozen-encoder integrity guard (contract discipline; Stage A = check only).

This certifies that the frozen DINOv2-small weights v0.2 inherits are BIT-IDENTICAL to the
ones v0.1 committed. It is the anchor that keeps v0.2 comparable to v0.1 and to the Lexical
Consensus work: the encoder is the shared perceptual prior, and if its weights drifted, no
cross-version comparison would be sound.

It is a DIFFERENT artifact from the morphology / layout / evaluation manifests: those hash
*geometry and design*; this hashes the *encoder weights themselves*. The committed value is
v0.1's ``param_sha256``:

    COMMITTED_ENCODER_PARAM_SHA256 =
        "00d67c46744d443a117fb5fd8ddbd2fef3b9430862a1b6ddb4f65bb5952409a4"

The ``param_sha256`` procedure is reproduced verbatim from v0.1's
``predictor.assert_encoder_frozen``: iterate the model parameters in order, assert every
one has ``requires_grad == False`` (no gradients can leak), and SHA-256 the concatenation
of each parameter's ``.detach().cpu().numpy().tobytes()``. A matching digest proves the
WEIGHTS are identical (device- and framework-version-independent).

Stage A does the CHECK ONLY. No image is rendered, no strip is encoded, no inference is run
— that is out of scope for Stage A. torch / transformers are imported lazily so importing
this module never pulls in a heavy ML stack.
"""

from __future__ import annotations

import hashlib
from typing import Dict, Optional

# v0.1's committed encoder weight checksum — the value v0.2 must match (do NOT edit).
COMMITTED_ENCODER_PARAM_SHA256: str = (
    "00d67c46744d443a117fb5fd8ddbd2fef3b9430862a1b6ddb4f65bb5952409a4"
)

# The frozen perceptual prior (facebook/dinov2-small, 384-D CLS). Same id v0.1 loaded.
MODEL_ID: str = "facebook/dinov2-small"


class EncoderIntegrityError(RuntimeError):
    """Raised when the loaded encoder weights do not match the committed checksum."""


def compute_param_sha256(model) -> str:
    """SHA-256 over the model's parameters, in order (the v0.1 ``param_sha256`` procedure).

    Asserts every parameter has ``requires_grad == False`` (a frozen encoder can leak no
    gradients), then hashes the concatenation of each parameter's raw bytes. ``model`` is
    any object exposing ``.parameters()`` yielding torch tensors in a stable order.
    """
    plist = list(model.parameters())
    if not plist:
        raise EncoderIntegrityError("encoder exposes no parameters to hash.")
    for p in plist:
        if getattr(p, "requires_grad", False):
            raise EncoderIntegrityError(
                "encoder parameter has requires_grad=True (gradients would leak).")
    h = hashlib.sha256()
    for p in plist:
        h.update(p.detach().cpu().numpy().tobytes())
    return h.hexdigest()


def load_frozen_encoder_weights(device: Optional[str] = None,
                                revision: Optional[str] = None):
    """Load the frozen DINOv2-small weights for hashing — NO inference (contract, Stage A).

    Mirrors v0.1's ``DINOv2Encoder`` load path exactly (``transformers.AutoModel``,
    ``.eval()``, ``requires_grad_(False)``) so the parameter order — and therefore the
    ``param_sha256`` — matches. torch / transformers are imported lazily. Returns the torch
    model; this function runs no forward pass.
    """
    import torch  # lazy
    from transformers import AutoModel

    dev = torch.device(device if device is not None
                       else ("cuda" if torch.cuda.is_available() else "cpu"))
    model = AutoModel.from_pretrained(MODEL_ID, revision=revision).to(dev)
    model.eval()
    model.requires_grad_(False)
    return model


def verify_encoder_frozen(device: Optional[str] = None, revision: Optional[str] = None,
                          *, expected: str = COMMITTED_ENCODER_PARAM_SHA256) -> Dict[str, str]:
    """Load the frozen encoder weights, hash them, and fail loudly on mismatch.

    Returns a small provenance record ``{"model_id", "param_sha256", "committed",
    "match"}`` on success. Raises :class:`EncoderIntegrityError` if the computed
    ``param_sha256`` differs from the committed value. CHECK ONLY — no inference.
    """
    model = load_frozen_encoder_weights(device=device, revision=revision)
    digest = compute_param_sha256(model)
    if digest != expected:
        raise EncoderIntegrityError(
            "frozen encoder weights do not match the committed checksum: "
            f"computed {digest}, committed {expected}. The encoder has drifted; v0.2 is no "
            "longer comparable to v0.1 until this is resolved.")
    return {"model_id": MODEL_ID, "param_sha256": digest,
            "committed": expected, "match": "true"}


__all__ = [
    "COMMITTED_ENCODER_PARAM_SHA256", "MODEL_ID", "EncoderIntegrityError",
    "compute_param_sha256", "load_frozen_encoder_weights", "verify_encoder_frozen",
]
