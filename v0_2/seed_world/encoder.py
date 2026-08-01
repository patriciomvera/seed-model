"""Frozen DINOv2-small encoder inference — exact v0.1 inheritance (v0.2).

A SELF-CONTAINED, byte-for-byte port of v0.1's ``DINOv2Encoder``
(`experiment/seed_world/perception.py`), applied SEPARATELY to each eye with the same
shared frozen weights. Every preprocessing and token-selection detail is inherited exactly:
``_to_pil`` conversion, ``AutoImageProcessor``/``AutoModel`` for ``facebook/dinov2-small``,
the CLS token (`last_hidden_state[:, 0, :]`), the 384-D float32 output, and
``torch.inference_mode``.

The Stage A hash guard runs at LOAD, before any inference: the loaded weights' param_sha256
must equal the committed ``00d67c46…`` or construction fails loudly. No gradients ever reach
the encoder (``eval`` + ``requires_grad_(False)`` + ``inference_mode``). torch / transformers
/ PIL are imported lazily inside methods so importing this module pulls in no heavy stack.

Fusion is NOT this module's job and never happens here — each eye is encoded independently;
combining the two latents belongs to the learned forward model, downstream of Stage B.
"""

from __future__ import annotations

from typing import Dict, Optional

import numpy as np

from seed_world.encoder_guard import (
    COMMITTED_ENCODER_PARAM_SHA256,
    MODEL_ID,
    EncoderIntegrityError,
    compute_param_sha256,
)
from seed_world.provenance import sha256_of

EMBEDDING_DIM: int = 384
EMBEDDING_TYPE: str = "CLS"          # token index 0 of last_hidden_state
CLS_TOKEN_INDEX: int = 0
OUTPUT_DTYPE: str = "float32"        # the encoder's native output dtype (v0.1)


class DINOv2Encoder:
    """Frozen DINOv2-small CLS encoder (facebook/dinov2-small, 384-D). Exact v0.1 port.

    Construction loads the processor + model, then verifies the weight ``param_sha256``
    against the committed value BEFORE any inference is possible. ``encode(image)`` returns
    a 384-D float32 CLS embedding. One instance is shared by both eyes (identical weights).
    """

    embedding_dim = EMBEDDING_DIM
    is_reference_geometry = True
    model_id = MODEL_ID
    variant = "dinov2-small"
    embedding_type = EMBEDDING_TYPE
    frozen = True

    def __init__(self, device: Optional[str] = None, revision: Optional[str] = None,
                 *, verify_hash: bool = True):
        import torch  # lazy: keep the module import torch-free
        from transformers import AutoImageProcessor, AutoModel

        self.revision = revision
        self.device = torch.device(
            device if device is not None
            else ("cuda" if torch.cuda.is_available() else "cpu"))

        self.processor = AutoImageProcessor.from_pretrained(self.model_id, revision=revision)
        self.model = AutoModel.from_pretrained(self.model_id, revision=revision).to(self.device)
        self.model.eval()
        self.model.requires_grad_(False)

        hidden_size = int(self.model.config.hidden_size)
        if hidden_size != self.embedding_dim:
            raise RuntimeError(
                f"Expected {self.embedding_dim}-D embeddings, model reports {hidden_size}.")

        # Stage A hash guard — BEFORE any inference. The weights must be bit-identical to
        # v0.1's committed encoder or v0.2 is not comparable to it.
        self.param_sha256 = compute_param_sha256(self.model)
        if verify_hash and self.param_sha256 != COMMITTED_ENCODER_PARAM_SHA256:
            raise EncoderIntegrityError(
                "frozen encoder weights do not match the committed checksum: "
                f"computed {self.param_sha256}, committed {COMMITTED_ENCODER_PARAM_SHA256}. "
                "Refusing to run inference on a drifted encoder.")

    # -- passthroughs (parameter access for provenance / re-verification) --------------

    def parameters(self):
        return self.model.parameters()

    def named_parameters(self):
        return self.model.named_parameters()

    # -- image conversion (verbatim v0.1 ``_to_pil``) ----------------------------------

    @staticmethod
    def _to_pil(image):
        from PIL import Image
        import torch
        if isinstance(image, Image.Image):
            return image.convert("RGB")
        if isinstance(image, torch.Tensor):
            image = image.detach().cpu().numpy()
        array = np.asarray(image)
        if (array.ndim == 3 and array.shape[0] in (1, 3, 4)
                and array.shape[-1] not in (1, 3, 4)):
            array = np.transpose(array, (1, 2, 0))
        if array.ndim == 2:
            array = np.repeat(array[..., None], 3, axis=-1)
        if array.ndim != 3:
            raise ValueError(f"Expected a 2-D or 3-D image, got shape {array.shape}.")
        if array.shape[-1] == 1:
            array = np.repeat(array, 3, axis=-1)
        elif array.shape[-1] == 4:
            array = array[..., :3]
        elif array.shape[-1] != 3:
            raise ValueError(f"Expected 1, 3, or 4 channels, got shape {array.shape}.")
        if np.issubdtype(array.dtype, np.floating):
            array = np.nan_to_num(array)
            if array.size and array.max() <= 1.0:
                array = array * 255.0
        array = np.clip(array, 0, 255).astype(np.uint8)
        return Image.fromarray(array, mode="RGB")

    # -- inference (verbatim v0.1 ``encode``) ------------------------------------------

    def encode(self, image: np.ndarray) -> np.ndarray:
        """Encode one eye's strip image into its 384-D float32 CLS embedding (exact v0.1)."""
        import torch  # lazy
        pil_image = self._to_pil(image)
        inputs = self.processor(images=pil_image, return_tensors="pt")
        inputs = {name: tensor.to(self.device) for name, tensor in inputs.items()}
        with torch.inference_mode():
            outputs = self.model(**inputs)
            embedding = outputs.last_hidden_state[:, CLS_TOKEN_INDEX, :]
        embedding = embedding[0].detach().float().cpu().numpy().astype(np.float32, copy=False)
        if embedding.shape != (self.embedding_dim,):
            raise RuntimeError(f"Unexpected embedding shape: {embedding.shape}")
        if not np.isfinite(embedding).all():
            raise RuntimeError("DINOv2 produced a non-finite embedding.")
        return embedding

    def encode_batch(self, images) -> np.ndarray:
        """Encode several strips in ONE processor call and ONE model forward.

        Additive convenience for the online bridge, where 256-512 strips are produced per
        optimizer update and per-image calls dominate wall-clock. It is **not** a different
        pipeline: ``_to_pil`` is applied per image exactly as in :meth:`encode`, and the same
        processor performs the same resize / crop / rescale / normalize on each image (the
        HuggingFace processor maps over a list element-wise). Only the *batching* differs.

        Batched matmuls may still select different kernels than single-image ones, so
        equivalence with :meth:`encode` is **verified, never assumed** — see
        ``online_arms.verify_encoder_batch_equivalence``, which the runner calls before it
        enables this path and whose measured deviation it records.

        Returns ``(n, 384)`` float32.
        """
        import torch  # lazy
        pil = [self._to_pil(img) for img in images]
        if not pil:
            return np.empty((0, self.embedding_dim), dtype=np.float32)
        inputs = self.processor(images=pil, return_tensors="pt")
        inputs = {name: tensor.to(self.device) for name, tensor in inputs.items()}
        with torch.inference_mode():
            outputs = self.model(**inputs)
            embedding = outputs.last_hidden_state[:, CLS_TOKEN_INDEX, :]
        out = embedding.detach().float().cpu().numpy().astype(np.float32, copy=False)
        if out.shape != (len(pil), self.embedding_dim):
            raise RuntimeError(f"Unexpected batch embedding shape: {out.shape}")
        if not np.isfinite(out).all():
            raise RuntimeError("DINOv2 produced a non-finite embedding.")
        return out

    # -- provenance --------------------------------------------------------------------

    def runtime_provenance(self) -> Dict[str, object]:
        """The numerical environment pinning bit-level reproducibility (recorded, not hashed)."""
        import torch
        import transformers
        return {"class": type(self).__name__, "model_id": self.model_id,
                "revision": self.revision, "device": str(self.device),
                "torch_version": torch.__version__,
                "transformers_version": transformers.__version__}


def build_encoder_manifest(revision: Optional[str] = None,
                           param_sha256: str = COMMITTED_ENCODER_PARAM_SHA256) -> Dict[str, object]:
    """The hashed encoder manifest: model identity, weights, token rule, output, determinism.

    Distinct from the perception-pipeline manifest (which covers rasterization/preprocessing)
    and from the raw ``param_sha256`` (the weight checksum): this certifies HOW the frozen
    model is loaded and read into a latent. Follows the v0.1 ``{content, manifest_sha256}``
    idiom; provenance (the numerical environment) is recorded per-run in the sidecar, not
    hashed here, so the manifest is environment-independent.
    """
    content = {
        "schema": "encoder_manifest",
        "schema_version": "encoder-manifest-1.0",
        "model_id": MODEL_ID,
        "framework": "transformers.AutoModel + AutoImageProcessor",
        "revision": revision,
        "variant": "dinov2-small",
        "embedding_type": EMBEDDING_TYPE,
        "token_rule": "last_hidden_state[:, 0, :]  (CLS token)",
        "cls_token_index": CLS_TOKEN_INDEX,
        "embedding_dim": EMBEDDING_DIM,
        "output_dtype": OUTPUT_DTYPE,
        "encoder_param_sha256": param_sha256,
        "frozen": True,
        "requires_grad": False,
        "inference_mode": True,
        "applied": "separately per eye, shared weights (no fusion in the encoder)",
    }
    return {"content": content, "manifest_sha256": sha256_of(content)}


__all__ = [
    "EMBEDDING_DIM", "EMBEDDING_TYPE", "CLS_TOKEN_INDEX", "OUTPUT_DTYPE",
    "DINOv2Encoder", "build_encoder_manifest",
]
