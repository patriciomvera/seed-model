"""Tests for the deterministic v0.1 confirmatory layout + evaluation infrastructure.

These validate the committed manifests (`experiment/manifests/*.json`) and the generator
in `seed_world.confirmatory`. They NEVER build/train/evaluate a predictor and never touch
DINOv2 or substrate sensitivity. Heavy generation is done once (the committed manifests);
tests mostly load-and-check, with light regeneration to prove determinism.
"""

import json
import math
import pathlib

import numpy as np
import pytest

from seed_world import confirmatory as C
from seed_world.world import DEMO_SCENE, Agent, Polygon, World

MANIFEST_DIR = pathlib.Path(__file__).resolve().parents[1] / "manifests"
LAYOUT_MANIFEST = json.loads((MANIFEST_DIR / "layout_manifest.json").read_text(encoding="utf-8"))
EVAL_MANIFEST = json.loads(
    (MANIFEST_DIR / "evaluation_transition_manifest.json").read_text(encoding="utf-8"))

LC = LAYOUT_MANIFEST["content"]
EC = EVAL_MANIFEST["content"]
LAYOUTS = LC["layouts"]


# ======================================================================
# Layout bank (1-11)
# ======================================================================

def test_01_exactly_40_layouts():
    assert LC["n_layouts"] == 40
    assert len(LAYOUTS) == 40


def test_02_exact_ids_000_to_039():
    assert [L["layout_id"] for L in LAYOUTS] == [f"layout_{i:03d}" for i in range(40)]


def test_03_split_counts_28_6_6():
    from collections import Counter
    counts = Counter(L["split"] for L in LAYOUTS)
    assert counts == {"train": 28, "validation": 6, "test": 6}
    assert LC["split_design"] == {"train_pct": 70, "validation_pct": 15, "test_pct": 15,
                                  "train": 28, "validation": 6, "test": 6}


def test_04_demo_scene_excluded():
    assert LC["demo_scene_excluded"] is True
    demo_hash = C.geometry_sha256(DEMO_SCENE.world)
    assert LC["demo_scene_geometry_sha256"] == demo_hash
    assert demo_hash not in {L["geometry_sha256"] for L in LAYOUTS}
    # DEMO_SCENE is never a confirmatory layout id.
    assert "demo" not in {L["layout_id"] for L in LAYOUTS}


def test_05_forty_unique_geometry_hashes():
    hashes = [L["geometry_sha256"] for L in LAYOUTS]
    assert len(set(hashes)) == 40


def test_06_deterministic_regeneration_of_geometry_and_manifest_hash():
    bank = C.build_layout_bank()
    regen = {s.name: C.geometry_sha256(s.world) for s in bank}
    committed = {L["layout_id"]: L["geometry_sha256"] for L in LAYOUTS}
    assert regen == committed
    # content-hash reproduces from the committed content (provenance excluded).
    assert C.sha256_of(LC) == LAYOUT_MANIFEST["manifest_sha256"]


def test_07_no_invalid_or_overlapping_geometry():
    for L in LAYOUTS:
        w = World(width=L["world"]["width"], height=L["world"]["height"],
                  objects=tuple(Polygon(vertices=tuple((x, y) for x, y in o["vertices"]),
                                        kind=o["kind"]) for o in L["object_inventory"]))
        assert w.width == 20.0 and w.height == 20.0
        objs = w.objects
        for obj in objs:
            for (x, y) in obj.vertices:
                assert 0.0 <= x <= 20.0 and 0.0 <= y <= 20.0
        # no object's vertex lies inside another object (convex, non-overlapping).
        for a in range(len(objs)):
            for b in range(len(objs)):
                if a == b:
                    continue
                for (x, y) in objs[a].vertices:
                    assert not objs[b].contains_point(x, y), "overlapping objects"


def test_08_valid_spawn_per_layout():
    for L in LAYOUTS:
        assert L["validity"]["inside_world_spawn"] is True
        assert L["validity"]["spawn_outside_objects"] is True


def test_09_all_three_regimes_reachable_per_layout():
    for L in LAYOUTS:
        reach = L["regime_reachability"]
        for r in ("interior", "near_surface", "border"):
            assert reach[r] >= 1, f"{L['layout_id']} missing regime {r}"


def test_10_collision_behavior_unchanged_via_apply_action():
    # A committed transition must reproduce exactly under the existing world dynamics.
    lay = EC["layouts"][0]
    scene = C.generate_layout(int(lay["layout_id"].split("_")[1]))
    rec = lay["transitions"][0]
    src = Agent(rec["source"][0], rec["source"][1], rec["source"][2])
    target, collided = C.apply_action(scene.world, src, tuple(rec["action"]))
    # Reconstructed from the 9-decimal-rounded source, so match within float tolerance.
    assert target.x == pytest.approx(rec["target"][0], abs=1e-6)
    assert target.y == pytest.approx(rec["target"][1], abs=1e-6)
    assert target.heading == pytest.approx(rec["target"][2], abs=1e-6)
    assert bool(collided) == rec["collided"]
    # end pose respects the world invariants (inside world, outside objects).
    assert scene.world.contains(target.x, target.y)
    assert not scene.world.point_inside_any_object(target.x, target.y)


def test_11_world_semantics_unchanged():
    from seed_world.world import DEFAULT_FOV_DEG, DEFAULT_N_RAYS
    assert DEFAULT_FOV_DEG == 100.0 and DEFAULT_N_RAYS == 64
    assert C.WORLD_W == 20.0 and C.WORLD_H == 20.0
    # DEMO_SCENE untouched (still its own 2-object geometry).
    assert len(DEMO_SCENE.world.objects) == 2


# ======================================================================
# Action bins (12-18)
# ======================================================================

def test_12_exactly_six_bins():
    assert len(C.ACTION_BINS) == 6
    assert set(C.ACTION_BINS) == {"left_slow", "left_fast", "straight_slow",
                                  "straight_fast", "right_slow", "right_fast"}


def test_13_complete_coverage_of_valid_support():
    rng = np.random.default_rng(0)
    for _ in range(5000):
        turn = float(rng.uniform(-C.TURN_SUPPORT_RAD, C.TURN_SUPPORT_RAD))
        fwd = float(rng.uniform(C.FORWARD_MIN_SUPPORT, C.FORWARD_MAX_SUPPORT))
        assert C.classify_action_bin((turn, fwd)) in C.ACTION_BINS


def test_14_mutual_exclusivity_and_out_of_support_rejected():
    # classification is a single-valued function over the support ...
    rng = np.random.default_rng(1)
    for _ in range(2000):
        a = (float(rng.uniform(-C.TURN_SUPPORT_RAD, C.TURN_SUPPORT_RAD)),
             float(rng.uniform(C.FORWARD_MIN_SUPPORT, C.FORWARD_MAX_SUPPORT)))
        labels = [b for b in C.ACTION_BINS if C.classify_action_bin(a) == b]
        assert len(labels) == 1
    # ... and out-of-support actions are not valid (raise, never silently binned).
    for bad in [(math.radians(25.0), 0.4), (0.0, 0.1), (0.0, 0.7), (-math.radians(30.0), 0.5)]:
        with pytest.raises(ValueError):
            C.classify_action_bin(bad)


def test_15_boundary_classification():
    r = math.radians
    assert C.classify_action_bin((r(-5.0), 0.3)) == "straight_slow"   # -5 inclusive -> straight
    assert C.classify_action_bin((r(-5.0001), 0.3)) == "left_slow"
    assert C.classify_action_bin((r(5.0), 0.3)) == "straight_slow"    # +5 inclusive -> straight
    assert C.classify_action_bin((r(5.0001), 0.3)) == "right_slow"
    assert C.classify_action_bin((r(-20.0), 0.3)) == "left_slow"      # support edge
    assert C.classify_action_bin((r(20.0), 0.3)) == "right_slow"
    assert C.classify_action_bin((0.0, 0.2)) == "straight_slow"       # forward 0.2 -> slow
    assert C.classify_action_bin((0.0, 0.39999)) == "straight_slow"
    assert C.classify_action_bin((0.0, 0.4)) == "straight_fast"       # 0.4 -> fast
    assert C.classify_action_bin((0.0, 0.6)) == "straight_fast"       # 0.6 -> fast


def test_16_deterministic_classification():
    a = (math.radians(-8.3), 0.51)
    assert C.classify_action_bin(a) == C.classify_action_bin(a) == "left_fast"


def test_17_degree_to_radian_constants():
    assert C.TURN_SUPPORT_RAD == pytest.approx(math.radians(20.0))
    assert C.TURN_STRAIGHT_HALF_RAD == pytest.approx(math.radians(5.0))
    # boundaries derive from the implemented support (instinct), not from data.
    from seed_world.instinct import MAX_FORWARD, MAX_TURN_DEG, MIN_FORWARD
    assert C.TURN_SUPPORT_DEG == MAX_TURN_DEG == 20.0
    assert C.FORWARD_MIN_SUPPORT == MIN_FORWARD == 0.2
    assert C.FORWARD_MAX_SUPPORT == MAX_FORWARD == 0.6


def test_18_no_empirical_quantile_behavior():
    d = C.action_bin_definitions()
    assert "NOT empirical quantiles" in d["method"]
    # fixed semantic split points, independent of any sampled data
    assert d["turn_split_deg"] == 5.0
    assert d["forward_split"] == 0.4
    # the eval manifest records the same fixed definition.
    assert EC["action_bin_definitions"]["turn_split_deg"] == 5.0
    assert EC["action_bin_definitions"]["forward_split"] == 0.4


# ======================================================================
# Evaluation manifest (19-30)
# ======================================================================

def test_19_exactly_900_transitions_per_eval_layout():
    for lay in EC["layouts"]:
        assert lay["n_transitions"] == 900
        assert len(lay["transitions"]) == 900


def test_20_exactly_50_per_regime_x_bin_cell():
    for lay in EC["layouts"]:
        from collections import Counter
        cc = Counter((t["source_regime"], t["action_bin"]) for t in lay["transitions"])
        assert len(cc) == 18                        # 3 regimes x 6 bins
        assert set(cc.values()) == {50}
        # the recorded cell_counts agree
        assert all(v == 50 for v in lay["cell_counts"].values())
        assert len(lay["cell_counts"]) == 18


def test_21_exact_totals_validation_and_test():
    val = [l for l in EC["layouts"] if l["split"] == "validation"]
    test = [l for l in EC["layouts"] if l["split"] == "test"]
    assert len(val) == 6 and len(test) == 6
    assert sum(l["n_transitions"] for l in val) == 6 * 900 == 5400
    assert sum(l["n_transitions"] for l in test) == 6 * 900 == 5400
    assert EC["totals"] == {"validation": 5400, "test": 5400}


def test_22_unique_transition_ids_globally():
    ids = [t["transition_id"] for lay in EC["layouts"] for t in lay["transitions"]]
    assert len(ids) == 10800
    assert len(set(ids)) == 10800


def test_23_deterministic_hashes_and_regeneration():
    lay = EC["layouts"][0]
    scene = C.generate_layout(int(lay["layout_id"].split("_")[1]))
    recs, _ = C.build_layout_eval_transitions(scene, lay["split"])
    assert [r["transition_id"] for r in recs] == [t["transition_id"] for t in lay["transitions"]]
    # transition_id is the SHA-256 of the canonical core (id independent of stored order).
    t = lay["transitions"][0]
    core = {k: t[k] for k in ("layout_id", "split", "source", "action", "target",
                              "source_regime", "action_bin")}
    assert C.sha256_of(core) == t["transition_id"]
    # eval manifest content-hash reproduces.
    assert C.sha256_of(EC) == EVAL_MANIFEST["manifest_sha256"]


def test_24_source_regime_labels_match_frozen_classifier():
    lay = EC["layouts"][0]
    scene = C.generate_layout(int(lay["layout_id"].split("_")[1]))
    walls_only = World(width=scene.world.width, height=scene.world.height)
    for t in lay["transitions"][::37]:            # sample across the layout
        src = Agent(t["source"][0], t["source"][1], t["source"][2])
        assert C.regime_of_pose(scene.world, src, walls_only) == t["source_regime"]


def test_25_action_bin_labels_match_fixed_classifier():
    for lay in EC["layouts"][:2]:
        for t in lay["transitions"][::29]:
            assert C.classify_action_bin(tuple(t["action"])) == t["action_bin"]


def test_26_transitions_use_existing_world_dynamics():
    lay = EC["layouts"][-1]
    scene = C.generate_layout(int(lay["layout_id"].split("_")[1]))
    for t in lay["transitions"][::53]:
        src = Agent(t["source"][0], t["source"][1], t["source"][2])
        target, collided = C.apply_action(scene.world, src, tuple(t["action"]))
        assert target.x == pytest.approx(t["target"][0], abs=1e-6)
        assert target.y == pytest.approx(t["target"][1], abs=1e-6)
        assert target.heading == pytest.approx(t["target"][2], abs=1e-6)
        assert bool(collided) == t["collided"]


def test_27_no_validation_test_layout_overlap():
    eval_ids = [l["layout_id"] for l in EC["layouts"]]
    assert len(eval_ids) == len(set(eval_ids)) == 12
    # geometry hashes of the eval layouts are all distinct.
    committed = {L["layout_id"]: L["geometry_sha256"] for L in LAYOUTS}
    ghashes = [committed[i] for i in eval_ids]
    assert len(set(ghashes)) == 12


def test_28_no_demo_scene_transition():
    demo_hash = C.geometry_sha256(DEMO_SCENE.world)
    committed = {L["layout_id"]: L["geometry_sha256"] for L in LAYOUTS}
    for lay in EC["layouts"]:
        assert lay["layout_id"] != "demo"
        assert committed[lay["layout_id"]] != demo_hash


def test_29_no_predictor_dependency():
    src = (MANIFEST_DIR.parents[0] / "seed_world" / "confirmatory.py").read_text(encoding="utf-8")
    assert "import torch" not in src
    assert "forward_model" not in src.replace("f_theta", "")
    # no predictor OUTPUT keys anywhere in either manifest.
    forbidden = {"pss", "adi", "loss", "prediction", "embedding", "latent", "training"}
    for manifest in (LAYOUT_MANIFEST, EVAL_MANIFEST):
        text = C.canonical_json(manifest["content"]).lower()
        for key in forbidden:
            assert f'"{key}"' not in text, f"forbidden predictor key {key!r} in manifest"


def test_30_no_dinov2_or_substrate_sensitivity_dependency():
    src = (MANIFEST_DIR.parents[0] / "seed_world" / "confirmatory.py").read_text(encoding="utf-8")
    for mod in ("perception", "torch", "dinov2"):
        assert f"import {mod}" not in src.lower()
    # sampling provenance explicitly records the exclusion.
    assert "No predictor/DINOv2/substrate-sensitivity input" in EC["sampling_note"]


# ======================================================================
# Documentation agreement (31-33, 35-36; 34/37 covered in test_docs_consistency.py)
# ======================================================================

ROOT = pathlib.Path(__file__).resolve().parents[2]
PREREG = (ROOT / "PREREGISTRATION.md").read_text(encoding="utf-8")
README = (ROOT / "README.md").read_text(encoding="utf-8")
PROTOCOL = (ROOT / "PROTOCOL.md").read_text(encoding="utf-8")


def test_31_split_and_manifest_commitments_agree_across_docs():
    for doc in (PREREG, README, PROTOCOL):
        assert "28" in doc and "layout_manifest" in doc
    # the 28/6/6 realization of 70/15/15 is stated.
    assert "28" in PREREG and "6 validation" in PREREG and "6 test" in PREREG
    assert "40" in PREREG and "layout_manifest_sha256" in PREREG
    assert "evaluation_transition_manifest" in PREREG


def test_32_six_action_bins_documented_consistently():
    for doc in (PREREG, README):
        for label in ("left_slow", "right_fast", "straight_slow"):
            assert label in doc
    assert "six" in PREREG.lower() and "action bin" in PREREG.lower()


def test_33_random_walk_training_distinct_from_confirmatory_evaluation():
    assert "random-walk" in PREREG.lower()
    # the separation is explicitly documented
    assert "separate" in PREREG.lower()
    assert "training" in PREREG.lower() and "evaluation" in PREREG.lower()
    assert "50" in PREREG and "900" in PREREG


def test_35_predictor_present_and_test_split_locked():
    # Superseded by the predictor-freeze phase: the final predictor IS now implemented, and
    # the test-split evaluation is LOCKED behind an explicit confirmation flag.
    pkg = ROOT / "experiment" / "seed_world"
    names = {p.name for p in pkg.glob("*.py")}
    for expected in ("predictor.py", "predictor_config.py", "predictor_data.py",
                     "train_predictor.py", "evaluate_predictor.py"):
        assert expected in names, f"missing predictor module {expected}"
    evalsrc = (pkg / "evaluate_predictor.py").read_text(encoding="utf-8")
    assert "--confirm-frozen-preregistration" in evalsrc
    assert "TestLockError" in evalsrc


def test_36_h1_thresholds_unchanged():
    import re
    assert re.search(r"PSS_test\s*>=\s*0\.10", PREREG)
    assert re.search(r"ADI\s*>=\s*0\.05", PREREG)
    assert ">= 0.05" in PREREG        # adjacent PSS minimum effects
    # thresholds unchanged by the freeze; the document is now FROZEN.
    assert "FROZEN" in PREREG
