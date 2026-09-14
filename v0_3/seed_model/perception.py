"""Historical ``full_strip_v1`` pixel preprocessing without encoder inference.

The historical path uses Hugging Face's ``BitImageProcessor`` to convert each complete RGB
strip to a 224 by 224 tensor with bicubic resizing, no centre crop, 1/255 rescaling, and
the actual inherited Bit processor normalization. This module constructs that processor locally
and never downloads weights. Pixel-preprocessing equivalence does not establish encoder or
latent equivalence.
"""

from __future__ import annotations

from typing import Any

import numpy as np

FULL_STRIP_V1 = "full_strip_v1"
INPUT_HEIGHT = 224
INPUT_WIDTH = 224
RESAMPLE_BICUBIC = 3
# These are the actual defaults of the inherited BitImageProcessor, retained by the historical
# configure_processor() call. The v0.2 pipeline record only changes resize/crop switches.
IMAGE_MEAN = (0.48145466, 0.4578275, 0.40821073)
IMAGE_STD = (0.26862954, 0.26130258, 0.27577711)


def validate_full_strip(strip: np.ndarray) -> np.ndarray:
    """Validate and copy an HWC strip; this helper does not resize or normalize pixels."""
    array = np.asarray(strip)
    if array.ndim != 3 or array.shape[2] not in (1, 3, 4):
        raise ValueError("a full strip must be an H x W x {1,3,4} image array")
    if array.shape[0] < 1 or array.shape[1] < 1:
        raise ValueError("a full strip requires non-empty image dimensions")
    return array.copy()


def _to_rgb_uint8(image: np.ndarray) -> np.ndarray:
    """Apply the historical encoder's channel and numeric conversion before processing."""
    array = validate_full_strip(image)
    if array.shape[-1] == 1:
        array = np.repeat(array, 3, axis=-1)
    elif array.shape[-1] == 4:
        array = array[..., :3]
    if np.issubdtype(array.dtype, np.floating):
        array = np.nan_to_num(array)
        if array.size and array.max() <= 1.0:
            array = array * 255.0
    return np.clip(array, 0, 255).astype(np.uint8)


def create_full_strip_processor() -> Any:
    """Create the historical processor configuration without requesting model resources."""
    try:
        from transformers import BitImageProcessor
    except ImportError as exc:
        raise RuntimeError(
            "full_strip_v1 preprocessing requires the optional 'preprocess' dependency "
            "(transformers and Pillow); encoder weights are not required"
        ) from exc
    return BitImageProcessor(
        do_resize=True,
        size={"height": INPUT_HEIGHT, "width": INPUT_WIDTH},
        resample=RESAMPLE_BICUBIC,
        do_center_crop=False,
        crop_size={"height": INPUT_HEIGHT, "width": INPUT_WIDTH},
        do_rescale=True,
        rescale_factor=1.0 / 255.0,
        do_normalize=True,
        image_mean=list(IMAGE_MEAN),
        image_std=list(IMAGE_STD),
        do_convert_rgb=True,
    )


def preprocess_full_strip(strip: np.ndarray, *, processor: Any | None = None) -> np.ndarray:
    """Return historical full-strip pixel values as a normalized ``(3, 224, 224)`` array."""
    active_processor = create_full_strip_processor() if processor is None else processor
    pixel_values = active_processor(images=_to_rgb_uint8(strip), return_tensors="np")["pixel_values"]
    output = np.asarray(pixel_values[0], dtype=np.float32)
    if output.shape != (3, INPUT_HEIGHT, INPUT_WIDTH):
        raise RuntimeError(f"full_strip_v1 produced unexpected pixel shape {output.shape}")
    return output
