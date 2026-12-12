"""Post hoc E14 trajectories. Keep these six branches outside all planned totals."""
from dataclasses import replace
import argparse
import gzip
import json
from pathlib import Path
from unittest.mock import patch
from .simulate import HERE, pilot, world, cases, life


def follow(folder):
    original = json.loads(gzip.decompress((folder / "traces/E14.json.gz").read_bytes()))
    observed = {r["arm"]: r for r in original if r["delay"] == 0}
    case = cases()[14]
    normal = world.transition
    anchors, summary, traces = {}, [], []
    for intervention in ("factual", "location", "whole_anchor"):
        for arm, other in (("Y", "U"), ("U", "Y")):
            def transition(state, *args):
                if state.completed == 26:
                    own = state.controllers[0]
                    if intervention == "factual":
                        anchors[arm] = own.anchor
                    else:
                        assert own.anchor == anchors[arm]
                        src = anchors[other]
                        incoming = src if intervention == "whole_anchor" else replace(
                            own.anchor, x=src.x, y=src.y)
                        state = replace(state, controllers=(replace(own, anchor=incoming),))
                return normal(state, *args)

            with patch.object(world, "transition", transition):
                result = life(case, arm, 0)
            frames = result["frames"]
            if intervention == "factual":
                assert pilot.encoded(result) == pilot.encoded(observed[arm])
            else:
                assert pilot.encoded(frames[:26]) == pilot.encoded(observed[arm]["frames"][:26])
                assert list(frames[26]["issued"]) == observed[other]["frames"][26]["issued"]
                traces.append(dict(intervention=intervention, run=result))
            summary.append(dict(arm=arm, intervention=intervention, turn27=frames[26]["issued"][0],
                                next_capture=next((f["t"] for f in frames[26:] if f["captured"]), None),
                                captures=sum(len(f["captured"]) for f in frames), active=len(frames),
                                survived=frames[-1]["energy"] > 0, final=result["final"]))
    pilot.write_json(folder / "followup.json", summary)
    raw = pilot.encoded(traces)
    (folder / "E14-branches.json.gz").write_bytes(gzip.compress(raw, compresslevel=6, mtime=0))
    for s in summary:
        print(s)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=HERE / "results")
    follow(parser.parse_args().out)
