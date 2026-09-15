"""Focused engineering checks for the one-anchor opt-in spatial memory."""
from __future__ import annotations
import pytest
from seed_model.orientation import OrientationState
from seed_model.spatial_memory import FoodPlaceAnchor, ReturnState, eligible, update, ANCHOR_MAX_AGE
from seed_model.static_foraging import StaticFood, StaticForagingConfig, new_lifetime, transition
from seed_model.food import Food
from seed_model.geometry import World
from seed_model.pose import BodyPose

def test_anchor_acquires_replaces_expires_and_times_out():
    anchor,state=update(None,ReturnState(),orientation=OrientationState(1,2),transition=1,gain=.2,used_return=False)
    assert (anchor.x,anchor.y,anchor.gain)==(1,2,.2) and not state.active
    replacement,state=update(anchor,state,orientation=OrientationState(3,4),transition=2,gain=.1,used_return=False)
    assert (replacement.x,replacement.y)==(3,4)
    assert eligible(replacement,2+ANCHOR_MAX_AGE) and not eligible(replacement,3+ANCHOR_MAX_AGE)
    anchor,state=update(replacement,ReturnState(),orientation=OrientationState(),transition=3,gain=0,used_return=True)
    for step in range(4,68): anchor,state=update(anchor,state,orientation=OrientationState(),transition=step,gain=0,used_return=False)
    assert anchor is None and not state.active

def test_integrated_positive_feeding_acquires_post_motion_anchor_and_birth_resets():
    food=StaticFood(Food(2.2,2,0.4,'site'),energy_yield=.5)
    config=StaticForagingConfig(World(12,10),(food,),metabolic_cost=.1)
    state=new_lifetime(config,BodyPose(2,2,0),orientation_enabled=True,spatial_memory_enabled=True,energy=.5)
    result=transition(state,config,action=(0,0))
    assert result.state.anchor is not None and result.state.anchor.gain == pytest.approx(.4)
    assert new_lifetime(config,BodyPose(2,2,0),orientation_enabled=True,spatial_memory_enabled=True).anchor is None
