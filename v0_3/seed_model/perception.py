"""The inherited ``full_strip_v1`` preprocessing boundary.

This module preserves the complete rendered binocular strip. It does not load an encoder or
claim validation of historical latent representations; encoder compatibility remains pending.
"""

from __future__ import annotations

import numpy as np

FULL_STRIP_V1 = "full_strip_v1"


def preprocess_full_strip(strip: np.ndarray) -> np.ndarray:
    """Return a validated copy of the complete binocular strip without centre cropping."""
    array = np.asarray(strip)
    if array.ndim != 3 or array.shape[2] not in (1, 3, 4):
        raise ValueError("full_strip_v1 expects an H x W x {1,3,4} image array")
    if array.shape[0] < 1 or array.shape[1] < 1:
        raise ValueError("full_strip_v1 requires non-empty image dimensions")
    return array.copy()
