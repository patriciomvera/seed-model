"""Focused engineering checks for the one-anchor opt-in spatial memory."""
from __future__ import annotations
import pytest
import numpy as np
from dataclasses import replace
from v0_4.reference.orientation import OrientationState
from v0_4.reference.spatial_memory import FoodPlaceAnchor, ReturnState, eligible, update, ANCHOR_MAX_AGE
from v0_4.reference.static_foraging import StaticFood, StaticForagingConfig, new_lifetime, transition
from v0_4.reference.food import Food
from v0_4.reference.geometry import World
from v0_4.reference.pose import BodyPose
from v0_4.reference.memory_controller import AssociativeController
from v0_4.reference.associative_memory import AssociativeMemoryConfig, CANDIDATE_LOCAL_V1
from v0_4.reference.recovery import RecoveryState
from v0_4.reference.spatial_memory import FoodPlaceAnchor, ReturnState, RETURN_MAX_STEPS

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

def test_controller_executed_anchor_return_and_refeeding_regression():
    food=StaticFood(Food(5,5,.4,'site'),energy_yield=.25,reappearance_delay=8)
    config=StaticForagingConfig(World(12,10),(food,),metabolic_cost=1/256)
    controller=AssociativeController(memory_config=AssociativeMemoryConfig(representation=CANDIDATE_LOCAL_V1))
    state=new_lifetime(config,BodyPose(3,5,0),energy=.75,controller=controller,orientation_enabled=True,
                       recovery_enabled=True,spatial_memory_enabled=True)
    generator=np.random.default_rng(123); fed=[]; returns=[]; reentered=None; outside=False
    for step in range(1,81):
        result=transition(state,config,controller=controller,controller_rng=generator); state=result.state
        if result.observer.consumed_identifiers: fed.append(step)
        if result.observer.motor_authority=='return': returns.append(step)
        if state.anchor is not None and step >= 3:
            distance=((state.orientation.x-state.anchor.x)**2+(state.orientation.y-state.anchor.y)**2)**.5
            outside = outside or distance > .5
            if outside and reentered is None and distance <= .5: reentered=step
    assert fed[:2] == [2,24] and returns and reentered == 19
    assert state.anchor is not None

def test_return_priority_timeout_and_empty_neutrality():
    config=StaticForagingConfig(World(12,10),(),metabolic_cost=0)
    controller=AssociativeController(memory_config=AssociativeMemoryConfig(representation=CANDIDATE_LOCAL_V1))
    base=new_lifetime(config,BodyPose(2,2,0),controller=controller,orientation_enabled=True,spatial_memory_enabled=True)
    anchor=FoodPlaceAnchor(4,2,.2,0)
    returning=replace(base,anchor=anchor,return_state=ReturnState())
    returned=transition(returning,config,controller=controller,controller_rng=np.random.default_rng(4))
    assert returned.observer.motor_authority=='return' and returned.decision.mode=='return'
    recovering=replace(returning,recovery=RecoveryState(turn_sign=-1,remaining=2))
    recovered=transition(recovering,config,controller=controller,controller_rng=np.random.default_rng(4))
    assert recovered.observer.motor_authority=='recovery' and recovered.decision.mode=='recovery'
    active=replace(returning,return_state=ReturnState(remaining=1,active=True))
    timed=transition(active,config,controller=controller,controller_rng=np.random.default_rng(4))
    assert timed.state.anchor is None and timed.state.return_state == ReturnState()
    empty=new_lifetime(config,BodyPose(2,2,0),controller=controller,orientation_enabled=True,spatial_memory_enabled=True)
    plain=new_lifetime(config,BodyPose(2,2,0),controller=controller)
    ra=transition(empty,config,controller=controller,controller_rng=np.random.default_rng(8))
    rb=transition(plain,config,controller=controller,controller_rng=np.random.default_rng(8))
    assert ra.observer.issued_action==rb.observer.issued_action and ra.state.organism==rb.state.organism
