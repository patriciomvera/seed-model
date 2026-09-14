"""Prepare and execute the frozen EXP-001 S0 pilot without a general experiment framework."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import platform
import sys
from dataclasses import asdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
V03 = HERE.parents[1]
if str(V03) not in sys.path:
    sys.path.insert(0, str(V03))

from seed_model.associative_memory import AssociativeMemoryConfig
from seed_model.food import Food
from seed_model.geometry import World, equilateral_triangle, point_segment_distances
from seed_model.memory_controller import AssociativeController
from seed_model.pose import BodyPose
from seed_model.randomness import derive_seed, rng
from seed_model.static_foraging import StaticFood, StaticForagingConfig, new_lifetime, observe, transition


def canonical_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def read_config():
    return json.loads((HERE / "config.json").read_text(encoding="utf-8"))


def make_case(config, case_id):
    generator = rng("exp001-initial-state", config["root_seed"], case_id)
    initial = config["initial"]
    x = float(generator.uniform(*initial["x_range"]))
    y = float(generator.uniform(*initial["y_range"]))
    heading = math.radians(float(generator.uniform(*initial["heading_degrees_range"])))
    reflected = bool(case_id % 2)
    if reflected:
        y, heading = config["world"]["height"] - y, -heading
    controller_seed = derive_seed("exp001-controller-pair", config["root_seed"], case_id)
    return {"case_id": f"{case_id:03d}", "reflection": reflected,
            "pose": {"x": x, "y": y, "heading": heading}, "controller_seed": controller_seed}


def world_config(config, case):
    world_data, food_data = config["world"], config["food"]
    reflected = case["reflection"]
    triangle_y = world_data["height"] - world_data["triangle_center"][1] if reflected else world_data["triangle_center"][1]
    triangle_angle = -world_data["triangle_orientation_rad"] if reflected else world_data["triangle_orientation_rad"]
    world = World(world_data["width"], world_data["height"], (
        equilateral_triangle((world_data["triangle_center"][0], triangle_y),
                             world_data["triangle_circumradius"], triangle_angle, kind="inert_triangle"),))
    sites = [(x, world_data["height"] - y) if reflected else (x, y) for x, y in food_data["sites"]]
    foods = tuple(StaticFood(Food(x, y, food_data["radius"], f"site-{index}"), food_data["energy_yield"],
                             reappearance_delay=food_data["reappearance_delay"])
                  for index, (x, y) in enumerate(sites))
    return StaticForagingConfig(world, foods), sites


def validate_case(config, case):
    scenario, sites = world_config(config, case)
    pose_data = case["pose"]
    pose = BodyPose(**pose_data)
    clearance = float(np.min(point_segment_distances(pose.x, pose.y, scenario.base_world.segment_array())))
    body_clear = clearance >= scenario.morphology.radius
    within = scenario.base_world.contains(pose.x, pose.y, margin=scenario.morphology.radius)
    reachable = all(math.hypot(pose.x - x, pose.y - y) > scenario.morphology.radius + config["food"]["radius"] for x, y in sites)
    controller = AssociativeController(enabled=False)
    state = new_lifetime(scenario, pose, energy=config["initial"]["energy"], controller=controller)
    decision = controller.decide(ray_profiles=observe(state, scenario).ray_profiles, energy=state.organism.energy,
                                 instinct_state=state.organism.instinct_state, rng=np.random.default_rng(case["controller_seed"]),
                                 memory_state=state.memory_state)
    keys = {entry.key for entry in decision.candidate_scores}
    actions = {entry.key[-3:-1] for entry in decision.candidate_scores}
    opportunity = (decision.rom_decision.mode == "approach" and len(decision.candidate_scores) >= 2
                   and len(keys) >= 2 and len(actions) >= 2)
    return {"case_id": case["case_id"], "within_bounds": within, "clearance": clearance,
            "body_clear": body_clear, "food_not_initially_contacting": reachable,
            "compact_candidates": len(decision.candidate_scores), "distinct_keys": len(keys),
            "distinct_actions": len(actions),
            "opportunity": opportunity}


def prepare(config):
    cases = [make_case(config, index) for index in range(config["cases"])]
    checks = [validate_case(config, case) for case in cases]
    # The proposed geometry must supply an opportunity in every declared independent start.
    if not all(item["within_bounds"] and item["body_clear"] and item["food_not_initially_contacting"] and item["opportunity"] for item in checks):
        raise RuntimeError(f"frozen geometry/start validation failed: {checks}")
    manifest = {"experiment_id": config["experiment_id"], "config_hash": canonical_hash(config),
                "root_seed": config["root_seed"], "namespace": {"initial": "exp001-initial-state",
                "controller_pair": "exp001-controller-pair", "smoke": config["smoke"]["namespace"],
                "analysis": config["analysis_seed"]}, "cases": cases, "validation": checks}
    manifest["manifest_hash"] = canonical_hash(manifest)
    (HERE / "frozen_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def run_life(config, case, enabled, horizon):
    scenario, _sites = world_config(config, case)
    controller = AssociativeController(enabled=enabled, memory_config=AssociativeMemoryConfig(**config["memory"]))
    state = new_lifetime(scenario, BodyPose(**case["pose"]), energy=config["initial"]["energy"], controller=controller)
    generator = np.random.default_rng(case["controller_seed"])
    trace, first_feed = [], None
    metrics = {"feeding_transitions": 0, "food_instances": 0, "offered_energy": 0.0, "absorbed_energy": 0.0,
               "metabolic_energy": 0.0, "approach_multi": 0, "distinct_actions": 0, "distinct_keys": 0,
               "lookup_hits": 0, "score_differences": 0, "selected_changes": 0, "issued_changes": 0,
               "updates": 0, "peak_entries": 0, "peak_trace": 0}
    for step in range(1, horizon + 1):
        result = transition(state, scenario, controller=controller, controller_rng=generator)
        observer, memory = result.observer, result.state.memory_state
        scores = observer.candidate_scores
        if result.decision and result.decision.mode == "approach" and len(scores) >= 2:
            metrics["approach_multi"] += 1
            metrics["distinct_keys"] += int(len({item.key for item in scores}) >= 2)
            # Action keys encode candidate action; distinct keys are a conservative permitted proxy.
            metrics["distinct_actions"] += int(len({item.key[-3:-1] for item in scores}) >= 2)
        if enabled and memory is not None:
            metrics["lookup_hits"] += observer.retrieval_hits
            metrics["score_differences"] += int(len({item.score for item in scores}) > 1)
            metrics["selected_changes"] += int(observer.selection_source == "memory")
            metrics["issued_changes"] += int(observer.rom_action is not None and observer.issued_action != observer.rom_action)
            metrics["updates"] = memory.update_count
            metrics["peak_entries"] = max(metrics["peak_entries"], len(memory.entries))
            metrics["peak_trace"] = max(metrics["peak_trace"], len(memory.trace))
        if observer.consumed_identifiers:
            metrics["feeding_transitions"] += 1
            metrics["food_instances"] += len(observer.consumed_identifiers)
            first_feed = step if first_feed is None else first_feed
        metrics["offered_energy"] += observer.offered_food_energy
        metrics["absorbed_energy"] += observer.absorbed_food_energy
        metrics["metabolic_energy"] += observer.metabolic_cost
        trace.append({"step": step, "mode": result.decision.mode if result.decision else "external",
                      "energy": observer.final_energy, "fed": len(observer.consumed_identifiers),
                      "selection_source": observer.selection_source, "rom_action": observer.rom_action,
                      "issued_action": observer.issued_action, "terminal": observer.terminal})
        state = result.state
        if state.terminal:
            break
    return {"case_id": case["case_id"], "arm": "enabled" if enabled else "disabled", "reflection": case["reflection"],
            "T": step, "horizon_survivor": not state.terminal and step == horizon, "first_feed": first_feed,
            "final_energy": state.organism.energy, "metrics": metrics, "trace": trace}


def execute(config, manifest, *, smoke=False):
    selected = manifest["cases"][:config["smoke"]["pairs"]] if smoke else manifest["cases"]
    horizon = config["smoke"]["horizon"] if smoke else config["horizon"]
    records = []
    for case in selected:
        for enabled in (True, False):
            records.append(run_life(config, case, enabled, horizon))
        print(f"completed case pair {case['case_id']}", flush=True)
    return records


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--evaluate", action="store_true")
    arguments = parser.parse_args()
    config = read_config()
    manifest_path = HERE / "frozen_manifest.json"
    manifest = prepare(config) if arguments.prepare else json.loads(manifest_path.read_text(encoding="utf-8"))
    if arguments.smoke:
        (HERE / "results" / "smoke.json").parent.mkdir(exist_ok=True)
        (HERE / "results" / "smoke.json").write_text(json.dumps(execute(config, manifest, smoke=True), indent=2) + "\n")
    if arguments.evaluate:
        records = execute(config, manifest)
        payload = {"manifest_hash": manifest["manifest_hash"], "config_hash": canonical_hash(config),
                   "python": sys.version, "platform": platform.platform(), "records": records}
        output = HERE / "results" / "evaluation.json.gz"; output.parent.mkdir(exist_ok=True)
        with gzip.open(output, "wt", encoding="utf-8") as handle:
            json.dump(payload, handle)


if __name__ == "__main__":
    main()
