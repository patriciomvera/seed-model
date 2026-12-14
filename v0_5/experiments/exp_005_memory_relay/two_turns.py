"""L3-035, CO. Exploratory single-draw interventions and continuation to step 281.

Rerun the open-water lineage from its seeds. Only steps 1–256 of the unmodified
C are part of EXP-005. The alternatives change one draw, never the controller.
"""
import argparse
from copy import deepcopy
import gzip
import json
from pathlib import Path
from unittest.mock import patch

from .relay import LENGTH, arena, block, install, scene
from .replicate import HERE, pilot

# Computed on the 256 archived CO frames, including commands, poses and memory.
# The original, full-precision case digest is in results/raw_sha256.json.
CO_DIGEST = "c99d6921d2b71c1ec76395cfd97c23c6844f4c0f2e00fe9e8c8578f1ddcfc544"


def _normalized(value):
    """Ignore last-bit floating-point differences across math libraries."""
    if isinstance(value, dict):
        return {k: _normalized(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [_normalized(v) for v in value]
    if isinstance(value, float):
        return round(value, 12) or 0.0
    return value


def _check_archive(frames, raw):
    original = _normalized(frames[:LENGTH["C"]])
    assert pilot.digest(original) == CO_DIGEST, "L3-035 CO differs from the archive"
    if raw is not None:
        case = json.loads(gzip.decompress((Path(raw) / "L/L3-035.json.gz").read_bytes()))
        hashes = json.loads((HERE / "results/raw_sha256.json").read_bytes())
        assert pilot.digest(case) == hashes["L3-035"]
        assert original == _normalized(case["lives"]["CO"]["frames"])


class _SingleDraw:
    """Consume one real variate at its normal position and substitute only its value."""

    def __init__(self, rng):
        self.rng = rng
        self.original = None

    def random(self):
        assert self.original is None, "Expected exactly one selector draw"
        self.original = float(self.rng.random())
        return 0.5


def _run(c, start, override, raw):
    choose = arena.w.choose_action
    log = {}

    def observe(state, rays, controller, rng):
        t = state.completed + 1
        substitute = _SingleDraw(rng) if t == override else None
        proposal = choose(state, rays, controller, substitute or rng)
        info = proposal.associative.action_learning or {}
        if substitute:
            assert substitute.original is not None and info["draw"] == 0.5
        log[t] = dict(draw=substitute.original if substitute else info.get("draw"),
                      used=info.get("draw"), probability=info.get("approach_probability"),
                      selected=info.get("selected"))
        return proposal

    # The branches consume the same generator stream up to the edited draw.
    # Subsequent actions can change *when* a later variate is needed.
    with patch.object(arena.w, "choose_action", observe):
        _, life = block(c, deepcopy(start), 281)
    frames = life["frames"]
    assert len(frames) == len(log) == 281
    if override is None:
        _check_archive(frames, raw)
    captures = 0
    for frame in frames:
        captures += int(frame["caught"] is not None)
        frame.update(log[frame["t"]], captures=captures)
    return frames


def probe(raw=None):
    """Return three ordered runs. Use raw=Path('records') for the full archive check."""
    if not __debug__:
        raise RuntimeError("Run the probe with assertions enabled.")
    a, b, c = (scene(35, who) for who in "ABC")
    end_a, _ = block(a, arena.birth(a, "C"), LENGTH["A"])
    start_b = install(arena.birth(b, "C"), end_a[1].controllers[0])
    end_b, _ = block(b, start_b, LENGTH["B"])
    start_c = install(arena.birth(c, "C"), end_b[1].controllers[0])

    original = _run(c, start_c, None, raw)
    for f in original[254:256]:
        assert f["mode"] == "approach" and f["selected"] == "reorientation"
        assert f["draw"] > f["probability"] == 0.95
        assert f["issued"][1] == 0 and f["pose"][:2] == original[253]["pose"][:2]
    runs = []
    for override in (None, 255, 256):
        frames = original if override is None else _run(c, start_c, override, raw)
        changed = [f["t"] for f in frames if f["used"] != f["draw"]]
        assert changed == ([] if override is None else [override])
        if override:
            i = override - 1
            assert frames[:i] == original[:i]
            assert frames[i]["draw"] == original[i]["draw"]
            assert frames[i]["selected"] == "approach"
        catches = [(f["t"], f["caught"]) for f in frames[254:] if f["caught"] is not None]
        assert catches == ([(override, "prey-0")] if override else [(281, "prey-1")])
        runs.append(dict(override=override, frames=frames[219:]))
    return dict(case="L3-035", arm="CO", runs=runs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, help="Directory containing L/L3-035.json.gz")
    for run in probe(parser.parse_args().raw)["runs"]:
        hit = next(f for f in run["frames"] if f["t"] >= 255 and f["caught"] is not None)
        print(run["override"] or "Original", hit["t"], hit["caught"])
