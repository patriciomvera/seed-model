"""Strip rasterization — bit-exact inheritance of the v0.1 render layer (v0.2).

This is a SELF-CONTAINED, byte-for-byte port of v0.1's Layer-1 renderer
(`experiment/seed_world/perception.py`: ``distance_to_nearness`` + ``HorizonRenderer``).
It turns one eye's raw distance horizon into the 2-D strip image the frozen DINOv2 encoder
consumes. Pure NumPy — it imports no torch and no v0.1 code.

Why a verbatim port and not a redesign: the encoder ``param_sha256`` certifies the WEIGHTS,
not the pixels fed to them. If the rasterization drifted, the latents would move while every
hash stayed green. So the rasterization is inherited exactly, its constants are pinned here,
and the golden fixture asserts a v0.1-configured strip is bit-identical to v0.1's renderer
output for the same distance input.

The renderer is per-EYE and morphology-agnostic: it consumes a 1-D distance vector of any
length (64 for the v0.1-config fixture, 77 for a v0.2 eye) and lays it across a fixed-width
strip. The number of rays is therefore a property of the *input*, never recomputed here.

Ordering (inherited): ``distances[0]`` is the agent's RIGHTMOST ray; the strip is drawn
agent-left on the left, so the array is reversed before being laid across the columns.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

# ---------------------------------------------------------------------------
# Named defaults — the v0.1 constants, pinned verbatim (perception.py).
# ---------------------------------------------------------------------------

DEFAULT_IMAGE_HEIGHT: int = 64        # rows of the horizon strip
DEFAULT_IMAGE_WIDTH: int = 224        # columns (DINOv2-friendly; still a strip)
DEFAULT_MAPPING: str = "log"          # distance -> nearness nonlinearity
DEFAULT_KNEE_FRAC: float = 0.1        # knee k = knee_frac * render_range
DEFAULT_RENDER_RANGE: float = 32.0    # standalone fallback; callers set the world diagonal
DEFAULT_MIN_THICKNESS: float = 0.06   # far surfaces stay faintly visible (band half floor)
DEFAULT_MIN_OPACITY: float = 0.05     # intensity floor for far surfaces
DEFAULT_EDGE_SOFTNESS: float = 0.15   # far = softer/blurrier band edge

MAPPINGS = ("linear", "log", "inverse")
_EPS: float = 1.0e-12


def distance_to_nearness(distances: np.ndarray, render_range: float,
                         mapping: str = DEFAULT_MAPPING,
                         knee_frac: float = DEFAULT_KNEE_FRAC) -> np.ndarray:
    """Map raw distances (world units) to a [0, 1] nearness (near=1, far=0).

    Verbatim v0.1. Fixed reference ``render_range`` = the distance that renders as far/faint;
    all three mappings decrease monotonically in distance. ``knee_frac`` sets the compression
    knee ``k = knee_frac * render_range`` for the nonlinear curves.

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
    """Render one eye's :class:`Percept`-style distance vector into a 2-D strip image.

    Verbatim v0.1 (`perception.py::HorizonRenderer`). Each ray becomes a vertical band whose
    distance is encoded redundantly as thickness AND opacity AND edge sharpness — near =
    thick/opaque/sharp, far = thin/faint/soft. Output: a ``(height, width)`` grayscale image,
    ``float32`` in ``[0, 1]``.

    ``render_range`` must be FIXED across frames for cross-frame comparability (a forward
    model compares latents across time). Callers set it to the world diagonal, as v0.1 did.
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

    def render(self, distances: np.ndarray) -> np.ndarray:
        """Render one eye's distance vector into the horizon-strip image.

        Consumes the raw distance vector (the agent-facing contract). Returns a
        ``(height, width)`` ``float32`` array in ``[0, 1]``. Bit-identical to v0.1's
        ``HorizonRenderer.render`` for the same distances and parameters.
        """
        distances = np.asarray(distances, dtype=float)
        if distances.ndim != 1:
            raise ValueError("distances must be 1-D (n_rays,).")

        # Per-ray nearness, then respect ordering: distances[0] is the agent's RIGHTMOST
        # ray, so reverse to agent-left -> right before laying it across image columns.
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


__all__ = [
    "DEFAULT_IMAGE_HEIGHT", "DEFAULT_IMAGE_WIDTH", "DEFAULT_MAPPING",
    "DEFAULT_KNEE_FRAC", "DEFAULT_RENDER_RANGE", "DEFAULT_MIN_THICKNESS",
    "DEFAULT_MIN_OPACITY", "DEFAULT_EDGE_SOFTNESS", "MAPPINGS",
    "distance_to_nearness", "HorizonRenderer",
]
