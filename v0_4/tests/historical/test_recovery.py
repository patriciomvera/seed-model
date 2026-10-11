"""Engineering checks for opt-in bounded blocked-locomotion recovery."""
from __future__ import annotations
import math
import numpy as np
import pytest
from dataclasses import replace
from v0_4.reference.orientation import BodilyMotion
from v0_4.reference.recovery import RECOVERY_STEPS, active, new_recovery_state, update
from v0_4.reference.pose import BodyPose
from v0_4.reference.static_foraging import StaticForagingConfig, new_lifetime, transition
from v0_4.reference.geometry import World

def test_recovery_requires_two_blocked_attempts_commits_and_exits_on_progress():
    state = new_recovery_state()
    state = update(state, expected_forward=.2, issued_turn=0.0, motion=BodilyMotion(0, 0, 0))
    assert state.blocked_count == 1 and not active(state)
    state = update(state, expected_forward=.2, issued_turn=0.0, motion=BodilyMotion(0, 0, 0))
    assert active(state) and state.turn_sign == -1 and state.remaining == RECOVERY_STEPS
    state = update(state, expected_forward=.2, issued_turn=-.3, motion=BodilyMotion(.2, 0, 0))
    assert not active(state) and state.blocked_count == 0

def test_recovery_does_not_confuse_weakened_progress_and_is_bounded():
    state = new_recovery_state()
    state = update(state, expected_forward=.1, issued_turn=.1, motion=BodilyMotion(.05, 0, 0))
    assert state.blocked_count == 0
    for _ in range(2): state = update(state, expected_forward=.2, issued_turn=-.1, motion=BodilyMotion(0, 0, 0))
    for _ in range(RECOVERY_STEPS): state = update(state, expected_forward=.2, issued_turn=.3, motion=BodilyMotion(0, 0, 0))
    assert not active(state)

def test_opt_in_recovery_lifecycle_requires_orientation_and_preserves_legacy():
    config = StaticForagingConfig(World(12, 10), (), metabolic_cost=0.0)
    with pytest.raises(ValueError, match="requires"):
        new_lifetime(config, BodyPose(2, 2), recovery_enabled=True)
    state = new_lifetime(config, BodyPose(.500001, 2, math.pi), orientation_enabled=True, recovery_enabled=True)
    for _ in range(2): state = transition(state, config, action=(0.0, .2)).state
    assert state.recovery is not None and active(state.recovery)
    newborn = new_lifetime(config, BodyPose(2, 2), orientation_enabled=True, recovery_enabled=True)
    assert newborn.recovery == new_recovery_state() and newborn.orientation is not None

@pytest.mark.parametrize('x,y,heading', ((.500001,.500001,225),(11.499999,.500001,315),
                                          (11.499999,9.499999,45),(.500001,9.499999,135)))
def test_real_controller_recovery_escapes_all_four_corners(x,y,heading):
    config=StaticForagingConfig(World(12,10),(),metabolic_cost=0)
    state=new_lifetime(config,BodyPose(x,y,math.radians(heading)),orientation_enabled=True,recovery_enabled=True)
    generator=np.random.default_rng(123); authorities=[]; resumed=False
    for _ in range(64):
        result=transition(state,config,controller_rng=generator); state=result.state
        authorities.append(result.observer.motor_authority)
        resumed |= math.hypot(*result.observer.realized_displacement)>1e-6
    pose=state.organism.physical_pose; radius=config.morphology.radius
    assert 'recovery' in authorities and resumed
    assert min(pose.x,12-pose.x,pose.y,10-pose.y)>radius+.15
