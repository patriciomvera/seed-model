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
    """PLACEHOLDER -- the real frozen perceptual encoder. NOT implemented in v0.1.

    This is where the inherited Lexical Consensus DINOv2 encoder slots in. It will
    implement this exact :class:`Encoder` interface -- ``encode(image) -> 1-D``
    and an ``embedding_dim`` property -- so it drops in wherever ``StubEncoder``
    is used today, with zero downstream changes.

    Deliberately NOT built here (and torch is deliberately NOT imported):
      * It requires torch + the pinned frozen weights, and runs on Colab.
      * The DINOv2 variant (ViT-S/B/L) and the embedding type (CLS token vs
        patch-token mean, and which layer) are a DELIBERATE later decision, made
        for CONTINUITY WITH LEXICAL CONSENSUS -- not to be guessed here. Whatever
        is chosen, it must match the inherited artifact exactly (no gradients into
        the encoder; see the falsification controls).
      * Its ``embedding_dim`` will be whatever the chosen variant emits (e.g. 384
        / 768 / 1024) -- read from the property, never assumed.
    """

    def __init__(self, *args, **kwargs):
        raise NotImplementedError(
            "DINOv2Encoder is a v0.1 placeholder. Implement on Colab against the "
            "pinned Lexical Consensus weights; variant/embedding type are a "
            "deliberate later decision. Use StubEncoder to close the loop now."
        )

    @property
    def is_reference_geometry(self) -> bool:
        # True: THIS is the frozen geometry H1 is about. Only diagnostics run
        # against this encoder produce results with evidential weight for H1.
        return True

    @property
    def embedding_dim(self) -> int:  # pragma: no cover - placeholder
        raise NotImplementedError

    def encode(self, image: np.ndarray) -> np.ndarray:  # pragma: no cover
        raise NotImplementedError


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
