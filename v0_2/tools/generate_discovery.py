"""Generate the v0.2 first-look discovery transition dataset (Small config).

Resolved generation-contract values (checkpoint): 8 discovery / 4 held-out layouts,
4 trajectories/layout, 100 steps/trajectory, both morphology arms, latents float32, run on
this CPU (matches the committed golden). Writes payload .npz + provenance .json per arm plus
the layout and dataset manifests under datasets/discovery_small_v1/.

Run:  python tools/generate_discovery.py    (from the v0_2/ directory)
"""

from __future__ import annotations

import datetime
import os
import subprocess
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
_V0_2 = os.path.dirname(_HERE)
sys.path.insert(0, _V0_2)

from seed_world.dataset import GenerationConfig, generate
from seed_world.encoder import DINOv2Encoder

OUT_DIR = os.path.join(_V0_2, "datasets", "discovery_small_v1")


def main() -> None:
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"]).decode().strip()
    except Exception:
        commit = "UNRECORDED"
    ts = datetime.datetime.now(datetime.timezone.utc).isoformat()

    print("Loading frozen DINOv2-small encoder (hash guard runs at load)...")
    encoder = DINOv2Encoder()   # verifies param_sha256 == committed before any inference
    print("  encoder param_sha256:", encoder.param_sha256)

    cfg = GenerationConfig()    # Small defaults
    print(f"Generating: {cfg.n_discovery} discovery / {cfg.n_heldout} held-out layouts, "
          f"{cfg.trajectories_per_layout} traj x {cfg.steps_per_trajectory} steps, "
          f"latents {cfg.latent_dtype}")
    t0 = time.time()
    manifest = generate(OUT_DIR, config=cfg, encoder=encoder,
                        source_commit=commit, creation_timestamp=ts)
    dt = time.time() - t0

    print(f"\nDone in {dt/60:.1f} min. Wrote to {OUT_DIR}")
    for arm in manifest["arms"]:
        print(f"  arm {arm['name']:9s} b={arm['interocular_ratio']}  "
              f"n_transitions={arm['n_transitions']}  -> {arm['payload']}")
    print("  layout_manifest_sha256:", manifest["manifests"]["layout_manifest_sha256"])
    print("  discovery layouts:", manifest["discovery_layout_ids"])
    print("  held-out (untouched):", manifest["held_out_layout_ids"])


if __name__ == "__main__":
    main()
