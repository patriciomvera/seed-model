"""Engineering inheritance checks; these are not scientific experiments."""

from __future__ import annotations

import inspect
import os
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from v0_4.reference import binocular as current_binocular
from v0_4.reference import collision as current_collision
from v0_4.reference import geometry as current_geometry
from v0_4.reference import instinct as current_instinct
from v0_4.reference import morphology as current_morphology
from v0_4.reference import pose as current_pose
from v0_4.reference.energy import INITIAL_ENERGY, METABOLIC_DECREMENT, effective_action, step, translation_scale
from v0_4.reference.food import Food
from v0_4.reference.lifecycle import SimulationState, birth, decide_locally, resolve_feeding
from v0_4.reference.perception import FULL_STRIP_V1, INPUT_HEIGHT, INPUT_WIDTH, preprocess_full_strip
from v0_4.reference.randomness import derive_seed, rng


ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture(scope="module")
def historical_reference():
    """Load v0.2 only for equality checks, never for v0.3 package operation."""
    sys.path.insert(0, str(ROOT / "v0_2"))
    try:
        from seed_world import binocular, collision, geometry, morphology, pose
        from seed_world import encoder as historical_encoder
        from seed_world import phase3f_instinct as instinct
        from seed_world import phase3f_perception as perception
        yield {"binocular": binocular, "collision": collision, "geometry": geometry,
               "instinct": instinct, "morphology": morphology, "pose": pose,
               "encoder": historical_encoder, "perception": perception}
    finally:
        sys.path.remove(str(ROOT / "v0_2"))


def _world_pair(reference):
    old_geometry = reference["geometry"]
    old = old_geometry.World(width=12.0, height=10.0, objects=(old_geometry.square((7.0, 5.0), 2.0),))
    new = current_geometry.World(width=12.0, height=10.0, objects=(current_geometry.square((7.0, 5.0), 2.0),))
    return old, new


def test_geometry_rays_and_collision_match_v0_2(historical_reference):
    old_world, new_world = _world_pair(historical_reference)
    old_morphology = historical_reference["morphology"].PRIMARY_MORPHOLOGY
    new_morphology = current_morphology.PRIMARY_MORPHOLOGY
    old_pose = historical_reference["pose"].BodyPose(3.0, 5.0, 0.2)
    new_pose = current_pose.BodyPose(3.0, 5.0, 0.2)

    assert new_morphology.manifest_fields() == old_morphology.manifest_fields()
    old_rays = historical_reference["binocular"].sample_binocular(old_world, old_pose, old_morphology).ordered_distances()
    new_rays = current_binocular.sample_binocular(new_world, new_pose, new_morphology).ordered_distances()
    np.testing.assert_allclose(new_rays[0], old_rays[0], rtol=0.0, atol=1e-12)
    np.testing.assert_allclose(new_rays[1], old_rays[1], rtol=0.0, atol=1e-12)

    old_end = historical_reference["collision"].swept_disc_move(old_world, 3.0, 5.0, 8.0, 0.0, old_morphology.radius)
    new_end = current_collision.swept_disc_move(new_world, 3.0, 5.0, 8.0, 0.0, new_morphology.radius)
    np.testing.assert_allclose(new_end, old_end, rtol=0.0, atol=1e-12)


def _profiles(kind):
    far = np.full(77, 20.0)
    if kind == "explore" or kind == "persist" or kind == "expire":
        return far, far
    if kind == "approach":
        compact = far.copy()
        compact[35:40] = 5.0
        return compact, compact
    if kind == "avoid":
        near = np.full(77, 0.8)
        return near, near
    raise ValueError(f"unknown engineering fixture {kind!r}")


@pytest.mark.parametrize(
    ("kind", "expected_mode", "lost_age"),
    [("explore", "explore", 0), ("approach", "approach", 0), ("avoid", "avoid", 0),
     ("persist", "persist", 0), ("expire", "explore", 4)],
)
def test_instinct_modes_match_v0_2_with_actions_state_and_rng(
    historical_reference, kind, expected_mode, lost_age
):
    profiles = _profiles(kind)
    old_instinct = historical_reference["instinct"]
    old_state = old_instinct.new_state() if kind in ("explore", "approach", "avoid") else old_instinct.InstinctState(
        mode="persist", cue_offset_rad=0.3, lost_age=lost_age
    )
    new_state = current_instinct.new_state() if kind in ("explore", "approach", "avoid") else current_instinct.InstinctState(
        mode="persist", cue_offset_rad=0.3, lost_age=lost_age
    )
    old_rng, new_rng = np.random.default_rng(17), np.random.default_rng(17)
    old = old_instinct.decide(rng=old_rng, energy=0.75, ray_profiles=profiles, state=old_state)
    new = current_instinct.decide(rng=new_rng, energy=0.75, ray_profiles=profiles, state=new_state)
    assert old.mode == expected_mode, "fixture must exercise the historical reference mode"
    assert new.mode == old.mode
    assert new.action == old.action
    assert new.state.as_record() == old.state.as_record()
    assert new_rng.bit_generator.state == old_rng.bit_generator.state


def test_instinct_transitions_match_v0_2(historical_reference):
    old_instinct = historical_reference["instinct"]
    old_rng, new_rng = np.random.default_rng(41), np.random.default_rng(41)
    old_first = old_instinct.decide(rng=old_rng, energy=0.75, ray_profiles=_profiles("approach"), state=old_instinct.new_state())
    new_first = current_instinct.decide(rng=new_rng, energy=0.75, ray_profiles=_profiles("approach"), state=current_instinct.new_state())
    assert old_first.mode == new_first.mode == "approach"
    old_second = old_instinct.decide(rng=old_rng, energy=0.75, ray_profiles=_profiles("persist"), state=old_first.state)
    new_second = current_instinct.decide(rng=new_rng, energy=0.75, ray_profiles=_profiles("persist"), state=new_first.state)
    assert old_second.mode == new_second.mode == "persist"
    assert old_second.action == new_second.action
    assert old_second.state.as_record() == new_second.state.as_record()
    assert new_rng.bit_generator.state == old_rng.bit_generator.state


def test_instinct_decision_signature_is_restricted():
    assert tuple(inspect.signature(current_instinct.decide).parameters) == ("rng", "energy", "ray_profiles", "state")
    assert set(inspect.signature(current_instinct.decide).parameters) == {
        "rng", "energy", "ray_profiles", "state"
    }


def test_energy_contact_feeding_continuity_and_lifetime_reset():
    first = step(INITIAL_ENERGY, contact=False)
    assert first.after == pytest.approx(INITIAL_ENERGY - METABOLIC_DECREMENT)
    assert translation_scale(first.after) < translation_scale(INITIAL_ENERGY)
    assert effective_action((0.2, 1.0), first.after)[0] == 0.2

    state = birth(current_pose.BodyPose(4.0, 4.0, 0.0))
    approach = decide_locally(state, _profiles("approach"), np.random.default_rng(2))
    state = replace(state, instinct_state=approach.state)
    before_new_lifetime = state
    food = Food(4.0, 4.0)
    fed_state, event = resolve_feeding(state, current_morphology.PRIMARY_MORPHOLOGY, food)
    assert event.fed and fed_state.energy == 1.0
    assert fed_state.physical_pose == state.physical_pose
    assert fed_state.instinct_state == state.instinct_state
    assert fed_state.instinct_state.has_trace

    next_life = birth(current_pose.BodyPose(2.0, 2.0, 0.0))
    assert next_life.energy == INITIAL_ENERGY
    assert next_life.instinct_state == current_instinct.new_state()
    assert before_new_lifetime.instinct_state.has_trace
    assert before_new_lifetime == state


def test_full_strip_v1_matches_independent_historical_processor(historical_reference):
    from transformers import BitImageProcessor

    historical_processor = BitImageProcessor()
    historical_reference["perception"].configure_processor(historical_processor)
    strips = []
    for left_edge, right_edge in [((11, 33, 55), (29, 77, 121)), ((17, 41, 83), (31, 89, 137))]:
        strip = np.zeros((64, 224, 3), dtype=np.uint8)
        strip[:, 0, :] = left_edge
        strip[:, -1, :] = right_edge
        strips.append(strip)
    assert FULL_STRIP_V1 == "full_strip_v1"
    baseline = preprocess_full_strip(np.zeros_like(strips[0]))
    for strip in strips:
        historical_image = historical_reference["encoder"].DINOv2Encoder._to_pil(strip)
        expected = historical_processor(images=historical_image, return_tensors="np")["pixel_values"][0]
        result = preprocess_full_strip(strip)
        assert result.shape == (3, INPUT_HEIGHT, INPUT_WIDTH)
        np.testing.assert_allclose(result, expected, rtol=0.0, atol=1e-6)
        assert not np.allclose(result[:, :, 0], baseline[:, :, 0])
        assert not np.allclose(result[:, :, -1], baseline[:, :, -1])


def test_rng_is_reproducible_and_pose_is_not_a_controller_input():
    assert derive_seed("organism", 3) == derive_seed("organism", 3)
    np.testing.assert_array_equal(rng("organism", 3).integers(0, 100, size=5), rng("organism", 3).integers(0, 100, size=5))
    state_a = SimulationState(current_pose.BodyPose(1.0, 1.0, 0.0), 0.75, current_instinct.new_state())
    state_b = SimulationState(current_pose.BodyPose(99.0, -30.0, 2.0), 0.75, current_instinct.new_state())
    decision_a = decide_locally(state_a, _profiles("approach"), np.random.default_rng(9))
    decision_b = decide_locally(state_b, _profiles("approach"), np.random.default_rng(9))
    assert decision_a.action == decision_b.action
    assert decision_a.mode == decision_b.mode
    assert decision_a.state == decision_b.state


def test_v0_3_package_imports_without_v0_2_path():
    environment = dict(os.environ)
    environment["PYTHONPATH"] = str(ROOT)
    result = subprocess.run(
        [sys.executable, "-c", "import v0_4.reference; print(v0_4.reference.__file__)"],
        cwd=ROOT, env=environment, text=True, capture_output=True, check=True)
    assert "v0_4" in result.stdout
    assert "v0_2" not in result.stdout
