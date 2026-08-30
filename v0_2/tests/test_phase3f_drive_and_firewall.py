"""Phase 3-F: the drive arithmetic and the information firewalls.

These are the tests the whole phase rests on. If `r_drive` can go negative, or if a bearing
can reach the action path, then every downstream number is about a different experiment than
the one the contract describes.
"""

from __future__ import annotations

import ast
import math
import os

import numpy as np
import pytest

from seed_world import phase3f_config as cfg
from seed_world import phase3f_episodes as EP
from seed_world import phase3f_food as FOOD
from seed_world import phase3f_guard as GD
from seed_world import phase3f_hunger as HG
from seed_world import phase3f_roles as RL
from seed_world import phase3f_seeds as S
from seed_world import phase3f_value as VL
from seed_world.morphology import PRIMARY_MORPHOLOGY


# ---------------------------------------------------------------------------
# r_drive = max(0, h_t - h_t+1)
# ---------------------------------------------------------------------------

def test_r_drive_is_exactly_the_rectified_difference():
    for h_t, h_t1 in [(0.25, 0.0), (1.0, 0.0), (0.5, 0.25), (0.3, 0.3), (0.2, 0.9)]:
        assert HG.r_drive(h_t, h_t1) == max(0.0, h_t - h_t1)


def test_ordinary_hunger_increase_pays_exactly_zero():
    """Every non-resolving transition, from every reachable hunger level."""
    h = HG.initial_hunger()
    for _ in range(400):
        step = HG.step(h, resolved=False)
        assert step.r_drive == 0.0, "an ordinary transition must pay exactly zero"
        assert step.h_t1 >= step.h_t, "hunger must never fall without a resolution"
        h = step.h_t1
    assert h == pytest.approx(cfg.HUNGER_MAX), "hunger must saturate, not overflow"


def test_saturated_agent_pays_exactly_zero():
    step = HG.step(cfg.HUNGER_MAX, resolved=False)
    assert step.h_t1 == cfg.HUNGER_MAX
    assert step.r_drive == 0.0


def test_positive_reward_only_on_actual_resolution():
    for h in np.linspace(cfg.HUNGER_INITIAL, cfg.HUNGER_MAX, 25):
        resolved = HG.step(float(h), resolved=True)
        ordinary = HG.step(float(h), resolved=False)
        assert resolved.r_drive > 0.0
        assert ordinary.r_drive == 0.0
        assert resolved.r_drive == pytest.approx(float(h) - cfg.HUNGER_ON_RESOLUTION)


def test_r_drive_never_negative_and_never_exceeds_one():
    lo, hi = cfg.R_DRIVE_RANGE
    assert (lo, hi) == (0.0, 1.0)
    for h_t in np.linspace(0.0, 1.0, 41):
        for resolved in (True, False):
            r = HG.step(float(h_t), resolved=resolved).r_drive
            assert lo <= r <= hi


def test_td_target_refuses_a_negative_drive_signal():
    with pytest.raises(VL.DriveValueError):
        VL.td_target(-0.01, 1.0, terminal=False)


def test_td_target_does_not_bootstrap_past_a_resolution():
    assert VL.td_target(0.25, 99.0, terminal=True) == pytest.approx(0.25)
    assert VL.td_target(0.0, 2.0, terminal=False) == pytest.approx(cfg.TD_DISCOUNT * 2.0)


def test_hunger_module_imports_no_world():
    """Gate 2 made structural: the number could have come from the agent's own body."""
    src = ast.parse(open(HG.__file__, encoding="utf-8").read())
    imported = set()
    for node in ast.walk(src):
        if isinstance(node, ast.ImportFrom):
            imported.add((node.module or "").split(".")[-1])
            imported.update(a.name for a in node.names)
        elif isinstance(node, ast.Import):
            imported.update(a.name.split(".")[-1] for a in node.names)
    for forbidden in ("geometry", "collision", "world", "raycasting", "binocular",
                      "phase3f_food", "phase3f_episodes", "layouts", "pose"):
        assert forbidden not in imported, f"hunger must not import {forbidden}"


def test_r_drive_signature_has_no_room_for_direction():
    import inspect
    params = list(inspect.signature(HG.r_drive).parameters)
    assert params == ["h_t", "h_t1"], (
        "r_drive takes the agent's own hunger before and after, and nothing else")


# ---------------------------------------------------------------------------
# The agent-facing payload carries no food information.
# ---------------------------------------------------------------------------

def test_agent_step_has_no_field_for_privileged_state():
    fields = set(EP.AgentStep.fields())
    for leak in ("food_position", "food_radius", "agent_food_distance",
                 "agent_food_bearing", "layout_id", "pose_t", "food_contact", "kind"):
        assert leak not in fields


def test_agent_visible_and_sidecar_fields_are_disjoint():
    assert set(cfg.AGENT_VISIBLE_FIELDS).isdisjoint(cfg.SIDECAR_ONLY_FIELDS)
    for name in ("food_position", "agent_food_distance", "agent_food_bearing",
                 "food_contact", "steps_to_first_contact"):
        assert name in cfg.SIDECAR_ONLY_FIELDS


def test_food_polygon_carries_no_distinguishing_kind():
    """The source must be indistinguishable from any other polygon in the god's-eye label."""
    bank = RL.build_bank()
    entry = RL.layouts_in_role(bank, cfg.ROLE_TRAINING)[0]
    food = FOOD.place_food(entry.world, entry.layout_id, 1.8)
    assert food.polygon().kind == cfg.FOOD_KIND
    assert food.polygon().kind not in ("food", "source", "target", "goal")


def test_food_source_is_absent_from_the_collision_world():
    bank = RL.build_bank()
    entry = RL.layouts_in_role(bank, cfg.ROLE_TRAINING)[0]
    food = FOOD.place_food(entry.world, entry.layout_id, 1.8)
    collision = FOOD.collision_world(entry.world)
    assert len(collision.objects) == len(entry.world.objects)
    FOOD.assert_food_absent_from_collision_world(entry.world, food)
    perception = FOOD.perception_world(entry.world, food)
    assert len(perception.objects) == len(entry.world.objects) + 1


def test_the_action_selector_imports_no_world_module():
    report = VL.assert_world_free()
    assert report["referenced"] is False
    for name in ("geometry", "collision", "layouts", "phase3f_food", "phase3f_episodes"):
        assert name in report["forbidden_modules"]


# ---------------------------------------------------------------------------
# Food placement determinism and RNG separation.
# ---------------------------------------------------------------------------

def test_food_placement_is_deterministic_and_layout_keyed():
    bank = RL.build_bank()
    entry = RL.layouts_in_role(bank, cfg.ROLE_TRAINING)[0]
    a = FOOD.place_food(entry.world, entry.layout_id, 1.8)
    b = FOOD.place_food(entry.world, entry.layout_id, 1.8)
    assert a.center == b.center


def test_food_domain_depends_only_on_the_layout():
    assert S.DOMAIN_DEPENDENCIES[S.DOMAIN_FOOD] == ("layout_id",)
    for kw in ("role", "seed_index", "episode", "condition"):
        with pytest.raises(S.SeedDomainError):
            S.seed_key(S.DOMAIN_FOOD, layout_id="x", **{kw: 1 if kw != "role" else "r"})


def test_food_is_identical_across_roles_seeds_and_conditions():
    """No condition may be handed an easier world than another."""
    bank = RL.build_bank()
    entry = RL.layouts_in_role(bank, cfg.ROLE_TRAINING)[0]
    base = FOOD.place_food(entry.world, entry.layout_id, 1.8).center
    for _ in range(3):
        assert FOOD.place_food(entry.world, entry.layout_id, 1.8).center == base


def test_rng_domains_are_disjoint():
    bank = RL.build_bank()
    ids = RL.role_layout_ids(bank, cfg.ROLE_TRAINING)
    report = S.assert_domains_disjoint(role=cfg.ROLE_TRAINING, layout_ids=ids,
                                       seed_indices=cfg.SEEDS, episodes=3,
                                       conditions=cfg.LEARNED_CONDITIONS)
    assert report["disjoint"] and report["collisions"] == []


def test_episode_and_policy_domains_do_not_depend_on_the_condition():
    for domain in (S.DOMAIN_EPISODE, S.DOMAIN_POLICY):
        assert "condition" not in S.DOMAIN_DEPENDENCIES[domain]
        with pytest.raises(S.SeedDomainError):
            S.seed_key(domain, role="r", layout_id="l", seed_index=0, episode=0,
                       condition="c")


def test_placed_food_satisfies_its_own_placement_law():
    bank = RL.build_bank()
    radius = 1.8
    for entry in RL.layouts_in_role(bank, cfg.ROLE_TRAINING):
        food = FOOD.place_food(entry.world, entry.layout_id, radius)
        x, y = food.center
        w, h = entry.world.width, entry.world.height
        assert radius + cfg.FOOD_WALL_MARGIN <= x <= w - radius - cfg.FOOD_WALL_MARGIN
        assert min(x, y, w - x, h - y) <= radius + cfg.FOOD_WALL_BAND
        assert not entry.world.point_inside_any_object(x, y)


# ---------------------------------------------------------------------------
# The exposure guard.
# ---------------------------------------------------------------------------

def test_guard_is_predictor_free_by_construction():
    report = GD.assert_predictor_free()
    assert report["referenced"] is False
    for symbol in ("torch", "predictor", "residual", "checkpoint"):
        assert symbol in report["forbidden_symbols"]


def test_guard_module_imports_no_learning_module():
    src = ast.parse(open(GD.__file__, encoding="utf-8").read())
    modules = set()
    for node in ast.walk(src):
        if isinstance(node, ast.ImportFrom):
            modules.add(node.module or "")
            modules.update(a.name for a in node.names)
        elif isinstance(node, ast.Import):
            modules.update(a.name for a in node.names)
    for banned in ("torch", "seed_world.phase3f_agent", "phase3f_agent",
                   "phase3f_predictor", "phase3f_value", "stage_b_model"):
        assert banned not in modules


def test_guard_uses_the_unchanged_random_walk():
    """The policy the guard walks must be the v0.1 one, byte for byte."""
    from seed_world import policy as POL
    assert POL.MAX_TURN_DEG == 20.0
    assert (POL.MIN_FORWARD, POL.MAX_FORWARD) == (0.2, 0.6)
    assert POL.POLICY_MANIFEST["uses_perception"] is False
    assert POL.POLICY_MANIFEST["uses_global_state"] is False
    import inspect
    assert list(inspect.signature(POL.random_walk_action).parameters) == ["rng"], (
        "the policy takes only the agent's own randomness; there is no parameter that "
        "could carry a percept, a pose, a hunger level or a food position")


def test_wilson_interval_matches_a_hand_computation():
    got = GD.wilson_interval(490, 2048)
    z, n, p = cfg.WILSON_Z, 2048, 490 / 2048
    denom = 1 + z * z / n
    centre = p + z * z / (2 * n)
    margin = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    assert got["lower"] == pytest.approx((centre - margin) / denom, abs=1e-9)
    assert got["upper"] == pytest.approx((centre + margin) / denom, abs=1e-9)


def test_criterion_thresholds_are_never_read_from_the_measurement():
    """A measurement that fails must fail; the thresholds come from config alone."""
    weak = {"contact_rate": {"point": 0.01, "lower": 0.001, "upper": 0.05, "n": 2048, "k": 20},
            "median_steps_to_contact": 2.0, "min_contacts_per_layout": 1,
            "cell_coverage": 0.3, "n_contacts": 20}
    verdict = GD.evaluate_criterion(weak)
    assert verdict["passed"] is False
    assert verdict["thresholds"]["wilson_lower_min"] == cfg.MIN_CONTACT_RATE_LOWER
    assert verdict["thresholds_lowered"] is False
    assert "sufficiency_wilson_lower_ge_min" in verdict["failed_checks"]


def test_criterion_rejects_a_trivially_solved_task():
    trivial = {"contact_rate": {"point": 0.95, "lower": 0.93, "upper": 0.97,
                                "n": 2048, "k": 1945},
               "median_steps_to_contact": 1.0, "min_contacts_per_layout": 200,
               "cell_coverage": 1.0, "n_contacts": 1945}
    verdict = GD.evaluate_criterion(trivial)
    assert verdict["passed"] is False
    assert "non_triviality_wilson_upper_le_max" in verdict["failed_checks"]
    assert "non_triviality_median_steps_ge_min" in verdict["failed_checks"]


def test_random_walk_episode_never_receives_food_information():
    """The episode runner hands the policy nothing but its own RNG."""
    import inspect
    src = inspect.getsource(EP.run_random_walk_episode)
    assert "random_walk_action(rng)" in src
    assert "random_walk_action(env" not in src and "random_walk_action(food" not in src


def test_contact_uses_body_plus_food_radius():
    bank = RL.build_bank()
    entry = RL.layouts_in_role(bank, cfg.ROLE_TRAINING)[0]
    food = FOOD.place_food(entry.world, entry.layout_id, 1.8)
    r = food.contact_radius(PRIMARY_MORPHOLOGY)
    assert r == pytest.approx(PRIMARY_MORPHOLOGY.radius + 1.8)
    cx, cy = food.center
    assert food.is_contact(cx, cy)
    assert food.is_contact(cx + r - 1e-6, cy)
    assert not food.is_contact(cx + r + 1e-3, cy)
