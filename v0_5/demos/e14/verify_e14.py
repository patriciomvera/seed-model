"""Verify the four E14 replays against a local Seed Model checkout.

Run with Python 3.12 and the dependencies listed in README.md. This script
reads local files only. The optional benchmark simulates one life on CPU.
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent


def require(condition, what):
    if not condition:
        raise SystemExit(f"Verification failed for {what}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Seed Model repository root")
    parser.add_argument("--benchmark", action="store_true", help="Run the original E14 Y life")
    args = parser.parse_args()
    sys.path.insert(0, str(args.source.resolve()))
    from v0_5.experiments.exp_003_yolk import simulate as sim

    case = sim.cases()[14]
    require(case["case_id"] == "E14", "case selection")
    if args.benchmark:
        try:
            import resource
        except ImportError:
            resource = None
        start = time.perf_counter()
        replay = sim.life(case, "Y", 0)
        elapsed = time.perf_counter() - start
        if resource and sys.platform.startswith("linux"):
            rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            print(f"Peak process RSS through simulation {rss / 1024:.2f} MiB")
        print(f"Simulation only {elapsed:.3f} seconds")

    from v0_5.experiments.exp_003_yolk import viewer
    folder = sim.HERE / "results"
    with gzip.open(folder / "traces/E14.json.gz", "rb") as stream:
        originals = json.load(stream)
    with gzip.open(folder / "E14-branches.json.gz", "rb") as stream:
        branches = json.load(stream)
    runs = {r["arm"]: r for r in originals if r["delay"] == 0 and r["arm"] in ("U", "Y")}
    runs.update({r["run"]["arm"] + "x": r["run"] for r in branches if r["intervention"] == "location"})
    if args.benchmark:
        require(sim.pilot.encoded(replay) == sim.pilot.encoded(runs["Y"]), "full E14 Y trace")
        print("Every frame and the final state signature match the original E14 Y run.")

    page = (HERE / "index.html").read_text(encoding="utf-8")
    data, _ = json.JSONDecoder().raw_decode(page.split("const DATA=", 1)[1])
    for name, run in runs.items():
        require(data[name] == viewer.pack(case, run), f"{name} encoded trajectory")
        frames = run["frames"]
        require(frames[:26] == runs[name[0]]["frames"][:26], f"{name} shared history")
        captures = sum(len(f["captured"]) for f in frames)
        print(f"{name:>2}   {len(frames):4} steps   {captures:2} captures")
    require(set(runs) == {"U", "Y", "Ux", "Yx"}, "branch identities")
    for t in (13, 26):
        require(data[f"f{t}"] == runs["U"]["frames"][t - 1]["pose"], "live panel coordinates")
    print("Verified all four replays and both live presets.")
    print("index.html SHA-256", hashlib.sha256((HERE / "index.html").read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
