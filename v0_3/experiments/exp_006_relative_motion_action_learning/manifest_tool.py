"""Generate and validate prospective EXP-006 manifests; this is not an evaluation runner."""
from __future__ import annotations
import argparse, hashlib, json, math
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
def sha(value): return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
def cfg(): return json.loads((HERE / "config.json").read_text(encoding="utf-8"))
def make_case(config, phase, index):
    namespace = config["case_namespace"] if phase == "evaluation" else config["smoke_namespace"]
    seed = int.from_bytes(hashlib.sha256(f"{namespace}/{config['root_seed']}/{index}".encode()).digest()[:8], "big")
    rng = np.random.default_rng(seed); reflected = bool(index % 2); initial = config["initial"]
    pose_seed = int.from_bytes(hashlib.sha256(f"exp006/{phase}/pose/{config['root_seed']}/{index}".encode()).digest()[:8], "big"); pose_rng = np.random.default_rng(pose_seed)
    x = float(pose_rng.uniform(*initial["x_range"])); y = float(pose_rng.uniform(*initial["y_range"])); heading = math.radians(float(pose_rng.uniform(*initial["heading_degrees_range"])))
    if reflected: y = config["world"]["height"] - y; heading = -heading
    return {"case_id": f"{phase[:1]}{index:03d}", "stratum": "reflected" if reflected else "original", "reflection": reflected, "pose": {"x": x, "y": y, "heading": heading}, "controller_seed": int(rng.integers(0, 2**63)), "phases": [float(rng.uniform(0, 2 * np.pi)) for _ in range(2)], "signs": [1 if index % 2 == 0 else -1, -1 if index % 2 == 0 else 1]}
def manifest(config, phase):
    count = config["evaluation_cases"] if phase == "evaluation" else config["smoke_cases"]
    value = {"experiment_id": config["experiment_id"], "phase": phase, "config_hash": sha(config), "arms": config["arms"], "conditions": config["conditions"], "horizon": config["horizon"] if phase == "evaluation" else config["smoke_horizon"], "cases": [make_case(config, phase, index) for index in range(count)]}
    value["manifest_hash"] = sha(value); return value
def validate(config, value, phase):
    if value != manifest(config, phase): raise ValueError(f"{phase} manifest differs from deterministic declaration")
    if len(value["cases"]) * 8 != len({(item["case_id"], condition, arm) for item in value["cases"] for condition in value["conditions"] for arm in value["arms"]}): raise ValueError("incomplete cell coverage")
def main():
    parser = argparse.ArgumentParser(); parser.add_argument("--write", action="store_true"); parser.add_argument("--validate", action="store_true"); args = parser.parse_args(); config = cfg()
    if args.write:
        for phase in ("evaluation", "smoke"):
            with (HERE / f"{phase}_manifest.json").open("w", encoding="utf-8", newline="\n") as output:
                output.write(json.dumps(manifest(config, phase), indent=2) + "\n")
    if args.validate:
        for phase in ("evaluation", "smoke"): validate(config, json.loads((HERE / f"{phase}_manifest.json").read_text(encoding="utf-8")), phase)
        print("EXP-006 manifests validated")
if __name__ == "__main__": main()
