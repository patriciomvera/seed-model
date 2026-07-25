"""Generate the v0.1-config golden fixture for the perception-inheritance test (§1).

QUARANTINED regeneration tool. This is the ONLY place that imports the frozen v0.1
``experiment/seed_world`` tree — deliberately, because the golden fixture's whole purpose is
to certify that the v0.2 pipeline reproduces v0.1's exact output. The v0.2 *package* never
imports v0.1; this script lives under ``tools/`` and is run by hand, not by the package.

It feeds a fixed synthetic 64-ray / 100° distance vector through v0.1's real renderer and
encoder (in the current environment) and commits:

  * ``golden_distances.npy`` — the synthetic input (64,)
  * ``golden_strip.npy``     — v0.1 HorizonRenderer output (64, 224) float32
  * ``golden_latent.npy``    — v0.1 DINOv2Encoder CLS latent (384,) float32
  * ``golden_meta.json``     — render params + the generating environment

The test (`tests/test_golden_fixture.py`) then asserts the v0.2 pipeline, configured with
these v0.1 parameters, reproduces the strip bit-identically everywhere (pure NumPy) and the
latent bit-identically when the current environment matches the recorded one (encoder
numerics are stack/device-specific — see the determinism scope).

Run:  python tools/gen_golden_fixture.py    (from the v0_2/ directory)
"""

from __future__ import annotations

import json
import math
import os
import sys

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_V0_2 = os.path.dirname(_HERE)
_REPO = os.path.dirname(_V0_2)
_EXPERIMENT = os.path.join(_REPO, "experiment")
_FIXTURES = os.path.join(_V0_2, "tests", "fixtures")

# v0.1 parameters (the fixture must run in v0.1 configuration — a 77-ray strip is a
# different input and admits no comparison).
FOV_DEG = 100.0
N_RAYS = 64
IMAGE_HEIGHT = 64
IMAGE_WIDTH = 224
MAPPING = "log"
KNEE_FRAC = 0.1
WORLD_W = WORLD_H = 20.0
RENDER_RANGE = math.hypot(WORLD_W, WORLD_H)   # v0.1 default_renderer: the world diagonal
INPUT_SEED = 20260725


def main() -> None:
    # Import v0.1 ONLY here (quarantined). Prepend experiment/ so 'seed_world' resolves to v0.1.
    sys.path.insert(0, _EXPERIMENT)
    from seed_world.perception import HorizonRenderer as V1Renderer  # v0.1
    from seed_world.world import Percept as V1Percept                # v0.1
    import torch
    import transformers

    # A fixed synthetic 64-ray / 100° distance horizon (world units), independent of any
    # morphology — this isolates the pipeline from the Stage A ray-angle change.
    rng = np.random.default_rng(INPUT_SEED)
    distances = rng.uniform(0.3, 26.0, size=N_RAYS).astype(np.float64)

    # v0.1 render.
    v1_renderer = V1Renderer(height=IMAGE_HEIGHT, width=IMAGE_WIDTH, mapping=MAPPING,
                             render_range=RENDER_RANGE, knee_frac=KNEE_FRAC)
    percept = V1Percept(distances=distances, ray_angles=np.zeros(N_RAYS),
                        hit_mask=np.ones(N_RAYS, dtype=bool),
                        hit_points=np.zeros((N_RAYS, 2)))
    strip = v1_renderer.render(percept)

    # v0.1 encode (build the encoder inline to avoid the notebook; perception.py's
    # DINOv2Encoder is the committed exact port). Hash-guard is implicit via its load.
    from seed_world.perception import DINOv2Encoder as V1Encoder      # v0.1
    encoder = V1Encoder()
    latent = encoder.encode(strip)

    os.makedirs(_FIXTURES, exist_ok=True)
    np.save(os.path.join(_FIXTURES, "golden_distances.npy"), distances)
    np.save(os.path.join(_FIXTURES, "golden_strip.npy"), strip)
    np.save(os.path.join(_FIXTURES, "golden_latent.npy"), latent)

    meta = {
        "description": "v0.1-config perception golden fixture (64-ray/100 deg synthetic input).",
        "input_seed": INPUT_SEED,
        "n_rays": N_RAYS,
        "fov_deg": FOV_DEG,
        "render": {"height": IMAGE_HEIGHT, "width": IMAGE_WIDTH, "mapping": MAPPING,
                   "knee_frac": KNEE_FRAC, "render_range": RENDER_RANGE},
        "strip_shape": list(strip.shape), "strip_dtype": str(strip.dtype),
        "latent_shape": list(latent.shape), "latent_dtype": str(latent.dtype),
        "env": {
            "torch_version": torch.__version__,
            "transformers_version": transformers.__version__,
            "device": "cuda" if torch.cuda.is_available() else "cpu",
            "numpy_version": np.__version__,
        },
        "note": "Strip is pure-NumPy and portable; latent is stack/device-specific and is "
                "bit-checked only when the current env matches 'env' above.",
    }
    with open(os.path.join(_FIXTURES, "golden_meta.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=2)

    print("Wrote golden fixture to", _FIXTURES)
    print("  strip", strip.shape, strip.dtype, "| latent", latent.shape, latent.dtype)
    print("  env", meta["env"])


if __name__ == "__main__":
    main()
