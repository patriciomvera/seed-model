"""Perception: raw distance percept -> image -> embedding (Seed World Model v0.1).

This module produces the geometry H1 rests on (see README / PREREGISTRATION):
the frozen encoder turns the agent's first-person view into the latent space in
which prediction error is measured. It is built as TWO cleanly separated layers
with a seam between them, because the halves run in different places:

    Layer 1 -- RENDER  (this laptop, today):  Percept.distances -> 2D image
    Layer 2 -- ENCODE  (Colab, later):        image -> 1D embedding

The seam is the :class:`Encoder` interface. The render layer is pure NumPy and
MUST NOT import torch or any heavy ML dependency; the real DINOv2 encoder plugs
in behind the interface later without touching Layer 1.

Contract compliance
-------------------
The renderer consumes a :class:`~seed_world.world.Percept` and reads only its
frozen field ``distances`` (raw world units, ordered right/CW -> left/CCW per
SCHEMA v0.1 section 1.1). Ordering is respected explicitly: the agent's LEFT is
drawn on the LEFT of the image, so ``distances[0]`` (the agent's rightmost ray)
lands on the RIGHT image column. Render the array naively and the horizon comes
out mirrored -- the silent failure SCHEMA warns about.

Normalization happens here, at the point of use (never at the source): distance
is mapped to a [0, 1] "nearness" against a fixed reference distance
``render_range``. It is fixed (not per-frame) on purpose -- a forward model
compares latents ACROSS frames, so a near wall must render identically in every
frame. ``perceive_embedding`` sets ``render_range`` to the world diagonal.
"""

from __future__ import annotations

import math
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional, Union

import numpy as np

from seed_world.world import (
    Agent,
    DEFAULT_SENSOR,
    Percept,
    Sensor,
    World,
    perceive,
)

# ---------------------------------------------------------------------------
# Named defaults -- every magic number lives here, all overridable.
# ---------------------------------------------------------------------------

DEFAULT_IMAGE_HEIGHT: int = 64        # rows of the horizon strip
DEFAULT_IMAGE_WIDTH: int = 224        # columns (DINOv2-friendly; still a strip)
DEFAULT_MAPPING: str = "log"          # distance -> nearness nonlinearity
DEFAULT_KNEE_FRAC: float = 0.1        # knee k = knee_frac * render_range
DEFAULT_RENDER_RANGE: float = 32.0    # standalone fallback; perceive_embedding
                                      # overrides with the world diagonal
DEFAULT_MIN_THICKNESS: float = 0.06   # far surfaces stay faintly visible (band
                                      # half-height floor, fraction of H/2)
DEFAULT_MIN_OPACITY: float = 0.05     # intensity floor for far surfaces
DEFAULT_EDGE_SOFTNESS: float = 0.15   # far = softer/blurrier band edge

DEFAULT_STUB_DIM: int = 128           # StubEncoder output dimensionality
DEFAULT_STUB_POOL: int = 8            # StubEncoder pools images to POOL x POOL
DEFAULT_STUB_SEED: int = 0            # StubEncoder projection seed

MAPPINGS = ("linear", "log", "inverse")
_EPS: float = 1.0e-12


# ===========================================================================
# LAYER 1 -- RENDER: distances -> image. PURE NUMPY. NO TORCH.
# ===========================================================================

def distance_to_nearness(distances: np.ndarray, render_range: float,
                         mapping: str = DEFAULT_MAPPING,
                         knee_frac: float = DEFAULT_KNEE_FRAC) -> np.ndarray:
    """Map raw distances (world units) to a [0, 1] nearness (near=1, far=0).

    Fixed reference ``render_range`` = the distance that renders as far/faint.
    All three mappings are monotonically DECREASING in distance. ``knee_frac``
    sets the compression knee ``k = knee_frac * render_range`` for the nonlinear
    curves.

    - linear:  n = 1 - d / R
    - log:     n = 1 - ln(1 + d/k) / ln(1 + R/k)     (exact 1 at 0, 0 at R)
    - inverse: n = k / (k + d)                        (soft floor at R)
    """
    if mapping not in MAPPINGS:
        raise ValueError(f"mapping must be one of {MAPPINGS}, got {mapping!r}")
    if render_range <= 0:
        raise ValueError("render_range must be positive.")

    R = float(render_range)
    d = np.clip(np.asarray(distances, dtype=float), 0.0, R)
    k = max(knee_frac * R, _EPS)

    if mapping == "linear":
        n = 1.0 - d / R
    elif mapping == "log":
        n = 1.0 - np.log1p(d / k) / np.log1p(R / k)
    else:  # inverse
        n = k / (k + d)

    return np.clip(n, 0.0, 1.0)


@dataclass
class HorizonRenderer:
    """Render a :class:`Percept` into a 2D horizon-strip image (Layer 1).

    A Flatland inhabitant's line-of-sight view: each ray becomes a vertical band
    whose distance is encoded REDUNDANTLY as thickness AND opacity AND edge
    sharpness -- near = thick / opaque / sharp, far = thin / faint / soft. The
    redundancy is deliberate for v0.1: it gives the downstream encoder more
    visual structure to latch onto.

    Output: a ``(height, width)`` grayscale image, ``float32`` in ``[0, 1]``.

    Parameters (all named, all configurable)
    ----------------------------------------
    height, width:
        Output image dimensions in pixels.
    mapping:
        Distance -> nearness nonlinearity: "linear" | "log" | "inverse".
    render_range:
        Fixed reference distance R (world units) that maps to far/faint. Must be
        the SAME across frames for cross-frame comparability. ``perceive_embedding``
        sets this to the world diagonal; standalone it defaults to a constant and
        you should set it to your world's scale.
    knee_frac:
        Compression knee as a fraction of ``render_range`` (nonlinear mappings).
    min_thickness, min_opacity:
        Floors so far (but real) surfaces remain faintly visible rather than
        vanishing.
    edge_softness:
        How much the band edge blurs with distance (0 = always sharp).
    """

    height: int = DEFAULT_IMAGE_HEIGHT
    width: int = DEFAULT_IMAGE_WIDTH
    mapping: str = DEFAULT_MAPPING
    render_range: float = DEFAULT_RENDER_RANGE
    knee_frac: float = DEFAULT_KNEE_FRAC
    min_thickness: float = DEFAULT_MIN_THICKNESS
    min_opacity: float = DEFAULT_MIN_OPACITY
    edge_softness: float = DEFAULT_EDGE_SOFTNESS

    def __post_init__(self) -> None:
        if self.height < 1 or self.width < 1:
            raise ValueError("height and width must be >= 1.")
        if self.mapping not in MAPPINGS:
            raise ValueError(f"mapping must be one of {MAPPINGS}.")
        if self.render_range <= 0:
            raise ValueError("render_range must be positive.")

    def nearness(self, distances: np.ndarray) -> np.ndarray:
        """Per-ray nearness in ray order (index 0 = agent's rightmost ray)."""
        return distance_to_nearness(distances, self.render_range,
                                    self.mapping, self.knee_frac)

    def render(self, percept: Percept) -> np.ndarray:
        """Render a Percept's distance vector into the horizon-strip image.

        Reads only ``percept.distances`` (the frozen contract). Returns a
        ``(height, width)`` ``float32`` array in ``[0, 1]``.
        """
        distances = np.asarray(percept.distances, dtype=float)
        if distances.ndim != 1:
            raise ValueError("percept.distances must be 1-D (n_rays,).")

        # Per-ray nearness, then respect SCHEMA ordering: distances[0] is the
        # agent's RIGHTMOST ray, so reverse to get left(agent) -> right(agent)
        # before laying it across image columns (col 0 = leftmost on screen).
        n_ray_order = self.nearness(distances)          # index 0 = agent right
        n_left_to_right = n_ray_order[::-1]             # index 0 = agent left

        # Expand n_rays samples across `width` columns (linear interpolation).
        n_rays = n_left_to_right.shape[0]
        if n_rays == 1:
            col_n = np.full(self.width, float(n_left_to_right[0]))
        else:
            ray_pos = (np.arange(n_rays) + 0.5) / n_rays
            col_pos = (np.arange(self.width) + 0.5) / self.width
            col_n = np.interp(col_pos, ray_pos, n_left_to_right)

        # Per-column visual params.
        half = self.min_thickness + (1.0 - self.min_thickness) * col_n   # (W,)
        intensity = self.min_opacity + (1.0 - self.min_opacity) * col_n  # (W,)
        edge = self.edge_softness * (1.0 - col_n) + 2.0 / self.height    # (W,)

        # Vertical coordinate in [-1, 1], band centered on the horizon midline.
        y = (np.arange(self.height) + 0.5) / self.height * 2.0 - 1.0
        y_abs = np.abs(y)[:, None]                                        # (H,1)

        # Soft-edged band: ~intensity inside |y|<half, falling off over `edge`.
        band = 0.5 * (1.0 - np.tanh((y_abs - half[None, :]) / edge[None, :]))
        img = intensity[None, :] * band                                  # (H,W)

        return np.clip(img, 0.0, 1.0).astype(np.float32)


# ===========================================================================
# LAYER 2 -- ENCODE: image -> embedding. Behind the Encoder seam.
# ===========================================================================

class Encoder(ABC):
    """Abstract image -> embedding encoder. THE SEAM between the layers.

    Two things make the stub and the real DINOv2 truly interchangeable:
      1. ``encode(image) -> (embedding_dim,)`` 1-D vector.
      2. ``embedding_dim`` is a QUERYABLE PROPERTY of the encoder.

    Everything downstream reads ``encoder.embedding_dim`` -- never a hardcoded
    size. That is what lets a caller swap encoders without changing a line.
    """

    @property
    @abstractmethod
    def embedding_dim(self) -> int:
        """Dimensionality of the vector returned by :meth:`encode`."""

    @abstractmethod
    def encode(self, image: np.ndarray) -> np.ndarray:
        """Encode a 2-D image into a 1-D embedding of length ``embedding_dim``."""

    @property
    def is_reference_geometry(self) -> bool:
        """Whether this encoder IS the real frozen perceptual geometry H1 is about.

        This is a STRUCTURAL caution, not a comment, so it cannot be forgotten:
        smoothness / coherence results from a non-reference encoder carry **no
        evidential weight for H1** -- they only validate plumbing. The reference
        DINOv2 encoder overrides this to ``True``; every stub leaves it ``False``.
        Downstream diagnostics query this and refuse to interpret their output as
        evidence when it is ``False``.
        """
        return False


def _avg_pool2d(img: np.ndarray, out_h: int, out_w: int) -> np.ndarray:
    """Average-pool a 2-D image to (out_h, out_w). Size-agnostic, dependency-free."""
    rows = np.array_split(np.arange(img.shape[0]), out_h)
    cols = np.array_split(np.arange(img.shape[1]), out_w)
    pooled_rows = np.stack([img[r].mean(axis=0) for r in rows])          # (out_h, W)
    pooled = np.stack([pooled_rows[:, c].mean(axis=1) for c in cols], 1)  # (out_h,out_w)
    return pooled


class StubEncoder(Encoder):
    """Trivial, deterministic, dependency-free encoder to close the loop today.

    Average-pools the image to a fixed ``pool x pool`` grid, flattens, and applies
    a fixed seeded random linear projection to ``embedding_dim``. Size-agnostic
    (works for any image dimensions) and fully deterministic (same image -> same
    embedding). It carries no learned meaning -- its only job is to make the full
    chain world -> agent -> percept -> image -> embedding run end-to-end on a
    laptop before the real DINOv2 encoder exists.
    """

    def __init__(self, embedding_dim: int = DEFAULT_STUB_DIM,
                 pool: int = DEFAULT_STUB_POOL, seed: int = DEFAULT_STUB_SEED):
        if embedding_dim < 1 or pool < 1:
            raise ValueError("embedding_dim and pool must be >= 1.")
        self._embedding_dim = int(embedding_dim)
        self._pool = int(pool)
        self._seed = int(seed)
        # Fixed projection matrix (pool*pool -> embedding_dim); frozen by seed.
        rng = np.random.default_rng(seed)
        n_in = pool * pool
        self._proj = (rng.standard_normal((n_in, embedding_dim))
                      / math.sqrt(n_in)).astype(np.float32)

    @property
    def embedding_dim(self) -> int:
        return self._embedding_dim

    @property
    def is_reference_geometry(self) -> bool:
        return False  # explicit: a stub is plumbing, never evidence for H1

    def encode(self, image: np.ndarray) -> np.ndarray:
        img = np.asarray(image, dtype=np.float32)
        if img.ndim != 2:
            raise ValueError("StubEncoder expects a 2-D (H, W) image.")
        pooled = _avg_pool2d(img, self._pool, self._pool).astype(np.float32)
        return (pooled.reshape(-1) @ self._proj).astype(np.float32)


class DINOv2Encoder(Encoder):
    """Frozen DINOv2-small CLS encoder (facebook/dinov2-small, 384-D).

    EXACT port of the encoder defined inline in the Colab training notebook
    (``experiment/colab/swm_v01_predictor.ipynb``) that produced the five frozen
    checkpoints and the validation artifacts. The transform is reproduced verbatim:

      * weights: ``facebook/dinov2-small`` via ``transformers.AutoModel`` (Transformers),
        ``.eval()`` + ``requires_grad_(False)`` -- no gradients ever;
      * preprocessing: ``AutoImageProcessor.from_pretrained("facebook/dinov2-small")``;
      * image conversion (``_to_pil``): CHW->HWC when needed, grayscale->RGB, float
        images in [0, 1] scaled to [0, 255], clipped, cast to uint8, ``mode="RGB"``;
      * embedding: CLS token = ``outputs.last_hidden_state[:, 0, :]``, 384-D float32;
      * inference under ``torch.inference_mode()``.

    Layer-1 purity: torch / transformers / PIL are imported LAZILY inside the methods
    (never at module import) so the pure-NumPy render layer stays torch-free, exactly
    as the module contract requires.

    Reproducibility note (provenance gap, documented -- not silently fixed): the
    notebook did NOT pin a Hugging Face ``revision`` and did not record its
    Transformers version, and it ran on CUDA (torch 2.11.0+cu128). The recorded
    encoder weight checksum is ``param_sha256 =
    00d67c46744d443a117fb5fd8ddbd2fef3b9430862a1b6ddb4f65bb5952409a4`` (device- and
    version-independent -- verify it via ``predictor.assert_encoder_frozen``). Full
    embedding-level numerical identity to the training run additionally requires the
    same numerical environment (device / torch / Transformers / snapshot); a matching
    ``param_sha256`` proves only the WEIGHTS are identical. ``revision`` below lets a
    caller pin the snapshot for a reproducible run; it defaults to ``None`` (the exact
    notebook behavior).
    """

    embedding_dim = 384
    is_reference_geometry = True

    model_id = "facebook/dinov2-small"
    model_name = "facebook/dinov2-small"
    variant = "dinov2-small"
    embedding_type = "CLS"
    frozen = True

    def __init__(self, device=None, revision: Optional[str] = None):
        import torch  # lazy: keep the render layer torch-free
        from transformers import AutoImageProcessor, AutoModel

        self.revision = revision
        self.device = torch.device(
            device if device is not None
            else ("cuda" if torch.cuda.is_available() else "cpu"))

        self.processor = AutoImageProcessor.from_pretrained(
            self.model_id, revision=revision)
        self.model = AutoModel.from_pretrained(
            self.model_id, revision=revision).to(self.device)
        self.model.eval()
        self.model.requires_grad_(False)

        hidden_size = int(self.model.config.hidden_size)
        if hidden_size != self.embedding_dim:
            raise RuntimeError(
                f"Expected {self.embedding_dim}-D embeddings, but model reports {hidden_size}.")

    def parameters(self):
        return self.model.parameters()

    def named_parameters(self):
        return self.model.named_parameters()

    def provenance(self) -> dict:
        """Serializable record pinning the exact numerical environment (reproducibility)."""
        import torch
        import transformers
        return {"class": type(self).__name__, "model_id": self.model_id,
                "variant": self.variant, "embedding_type": self.embedding_type,
                "embedding_dim": int(self.embedding_dim), "revision": self.revision,
                "device": str(self.device), "torch_version": torch.__version__,
                "transformers_version": transformers.__version__}

    @staticmethod
    def _to_pil(image):
        from PIL import Image
        import torch
        if isinstance(image, Image.Image):
            return image.convert("RGB")
        if isinstance(image, torch.Tensor):
            image = image.detach().cpu().numpy()
        array = np.asarray(image)
        # Convert CHW to HWC when necessary.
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

    def encode(self, image: np.ndarray) -> np.ndarray:
        import torch  # lazy
        pil_image = self._to_pil(image)
        inputs = self.processor(images=pil_image, return_tensors="pt")
        inputs = {name: tensor.to(self.device) for name, tensor in inputs.items()}
        with torch.inference_mode():
            outputs = self.model(**inputs)
            # First token is CLS: one representation for the entire image.
            embedding = outputs.last_hidden_state[:, 0, :]
        embedding = embedding[0].detach().float().cpu().numpy().astype(np.float32, copy=False)
        if embedding.shape != (self.embedding_dim,):
            raise RuntimeError(f"Unexpected embedding shape: {embedding.shape}")
        if not np.isfinite(embedding).all():
            raise RuntimeError("DINOv2 produced a non-finite embedding.")
        return embedding


# ===========================================================================
# Top-level convenience: close the whole loop in one call.
# ===========================================================================

@dataclass(frozen=True)
class PerceptEmbedding:
    """Everything produced by one turn of the perceptual loop.

    ``percept`` (raw distances, the contract), ``image`` (Layer-1 render), and
    ``embedding`` (Layer-2 output). ``len(embedding) == encoder.embedding_dim``.
    """

    percept: Percept
    image: np.ndarray
    embedding: np.ndarray


def perceive_embedding(world: World, agent: Agent,
                       sensor: Sensor = DEFAULT_SENSOR,
                       renderer: Optional[HorizonRenderer] = None,
                       encoder: Optional[Encoder] = None) -> PerceptEmbedding:
    """Run the full chain: world -> percept -> image -> embedding, in one call.

    If ``renderer`` is None, a default :class:`HorizonRenderer` is built with
    ``render_range`` = the world diagonal (auto-fits contrast to the scene). If
    ``encoder`` is None, a :class:`StubEncoder` is used. Pass your own to swap
    either layer; the call signature never changes across encoders.
    """
    percept = perceive(world, agent, sensor)

    if renderer is None:
        diagonal = math.hypot(world.width, world.height)
        renderer = HorizonRenderer(render_range=diagonal)

    image = renderer.render(percept)

    if encoder is None:
        encoder = StubEncoder()

    embedding = encoder.encode(image)
    return PerceptEmbedding(percept=percept, image=image, embedding=embedding)


# ===========================================================================
# DEBUG ONLY -- researcher-facing strip viewer. Lazy matplotlib import.
# ===========================================================================

def show_strip(image: np.ndarray, ax=None, cmap: str = "magma"):
    """DEBUG: display a rendered horizon strip. NOT part of the pipeline.

    For visual inspection on the laptop that the strip looks right. Left of the
    image is the agent's LEFT (SCHEMA ordering). Returns the matplotlib Axes.
    """
    import matplotlib.pyplot as plt

    if ax is None:
        _, ax = plt.subplots(figsize=(8, 2.5))
    ax.imshow(image, cmap=cmap, origin="upper", aspect="auto", vmin=0.0, vmax=1.0)
    ax.set_title("DEBUG: rendered horizon strip  (image left = agent's left)")
    ax.set_xlabel("agent left  <-- FOV -->  agent right")
    ax.set_yticks([])
    return ax


__all__ = [
    "DEFAULT_IMAGE_HEIGHT", "DEFAULT_IMAGE_WIDTH", "DEFAULT_MAPPING",
    "DEFAULT_RENDER_RANGE", "DEFAULT_STUB_DIM", "MAPPINGS",
    "distance_to_nearness", "HorizonRenderer",
    "Encoder", "StubEncoder", "DINOv2Encoder",
    "PerceptEmbedding", "perceive_embedding", "show_strip",
]
