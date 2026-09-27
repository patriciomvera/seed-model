"""Focused EXP-006 Step 5 lifetime integration checks; no experiment cases are used."""

from dataclasses import replace

import numpy as np
import pytest

from seed_model.geometry import World
from seed_model.memory_controller import AssociativeController
from seed_model.moving_prey import MovingPrey, MovingPreyConfig, new_lifetime, transition
from seed_model.pose import BodyPose
from seed_model.static_foraging import StaticForagingConfig
from seed_model.visual_tracking import DEFAULT_VISUAL_TRACKING_CONFIG, VisualTrackingConfig


def scene(*, moving=True, speed=.2):
    world = World(12.0, 10.0)
    # Fixed controlled geometry: the visible surface remains ahead long enough for a second
    # current observation, without selecting an EXP-005 fixture or outcome.
    prey = MovingPrey("guide", (5.25, 5.0), .75, 0.0, 1, speed, .25)
    return MovingPreyConfig(world, (prey,), StaticForagingConfig(world, ()), moving)


def test_activation_requires_orientation_and_explicit_controller_and_disabled_is_legacy_equivalent():
    config = scene()
    with pytest.raises(ValueError, match="orientation"):
        new_lifetime(config, BodyPose(2, 5, 0), controller=AssociativeController(enabled=False),
                     orientation_enabled=False, guidance_enabled=True)
    with pytest.raises(ValueError, match="AssociativeController"):
        new_lifetime(config, BodyPose(2, 5, 0), guidance_enabled=True)
    controller = AssociativeController(enabled=False)
    legacy = new_lifetime(config, BodyPose(2, 5, 0), controller=controller)
    disabled = new_lifetime(config, BodyPose(2, 5, 0), controller=controller, guidance_enabled=False)
    left, right = np.random.default_rng(13), np.random.default_rng(13)
    a = transition(legacy, config, controller_rng=left, controller=controller)
    b = transition(disabled, config, controller_rng=right, controller=controller)
    assert a.decision == b.decision and a.observer == b.observer
    assert a.state == b.state and a.state.tracking is None and b.state.tracking is None
    assert left.bit_generator.state == right.bit_generator.state


def test_real_lifetime_path_reaches_match_and_issues_guided_action_without_associative_learning():
    config = scene(moving=True, speed=.2)
    controller = AssociativeController(enabled=False)
    guided = new_lifetime(config, BodyPose(2, 5, 0), controller=controller, guidance_enabled=True)
    plain = new_lifetime(config, BodyPose(2, 5, 0), controller=controller)
    generator, baseline_rng = np.random.default_rng(2), np.random.default_rng(2)
    first = transition(guided, config, controller_rng=generator, controller=controller)
    baseline_first = transition(plain, config, controller_rng=baseline_rng, controller=controller)
    assert first.state.tracking.last_processed_transition == 0
    second = transition(first.state, config, controller_rng=generator, controller=controller)
    baseline_second = transition(baseline_first.state, config, controller_rng=baseline_rng, controller=controller)
    diagnostic = second.state.guidance_diagnostics
    assert diagnostic.tracking_update.estimate.correspondence == "matched"
    assert diagnostic.prediction.available and diagnostic.selected_proposal_changed
    assert diagnostic.issued_guidance_action
    assert second.observer.issued_action != baseline_second.observer.issued_action
    assert second.state.tracking.last_processed_transition == 1


@pytest.mark.parametrize("moving", (False, True))
def test_static_and_moving_engine_variants_track_once_per_decision(moving):
    config = scene(moving=moving, speed=.05)
    controller = AssociativeController(enabled=True)
    state = new_lifetime(config, BodyPose(2, 5, 0), controller=controller, guidance_enabled=True)
    first = transition(state, config, controller_rng=np.random.default_rng(4), controller=controller)
    second = transition(first.state, config, controller_rng=np.random.default_rng(5), controller=controller)
    assert first.state.tracking.last_processed_transition == 0
    assert second.state.tracking.last_processed_transition == 1
    assert second.state.guidance_diagnostics.tracking_update.estimate.correspondence == "matched"


def test_untrackable_patch_remains_an_ordinary_visible_approach_candidate():
    config = scene(moving=False)
    controller = AssociativeController(enabled=False)
    strict = replace(DEFAULT_VISUAL_TRACKING_CONFIG, max_patch_spread=0.0)
    state = new_lifetime(config, BodyPose(2, 5, 0), controller=controller, guidance_enabled=True,
                         tracking_config=strict)
    result = transition(state, config, controller_rng=np.random.default_rng(8), controller=controller)
    diagnostic = result.state.guidance_diagnostics
    assert result.decision.mode == "approach"
    assert diagnostic.rejected_tracking_ordinals
    assert diagnostic.tracking_observation_count == 0
    assert diagnostic.tracking_update.estimate.correspondence == "missing"


def test_feeding_and_newborn_tracking_reset_preserve_lifetime_rules():
    config = scene(moving=False)
    controller = AssociativeController(enabled=False)
    state = new_lifetime(config, BodyPose(4.0, 5.0, 0), controller=controller, guidance_enabled=True)
    result = transition(state, config, controller_rng=np.random.default_rng(9), controller=controller)
    assert result.state.tracking.last_processed_transition == 0
    newborn = new_lifetime(config, BodyPose(2, 5, 0), controller=controller, guidance_enabled=True)
    assert newborn.tracking.last_processed_transition is None
