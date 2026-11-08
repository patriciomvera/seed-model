"""Disjoint engineering fixtures for focal rendering, branching and steering."""
from copy import deepcopy
from dataclasses import asdict, replace
from types import SimpleNamespace
import math
import numpy as np
import pytest
from v0_4.experiments.exp_007b_peer_visibility import run, adapter, counterfactual as cf
from v0_4.experiments.exp_007b_peer_visibility.validation import validate_record
from v0_4.experiments.exp_005_color_association import sensor
from v0_4.reference import associative_memory as am
from v0_4.reference.instinct import eye_bearings
from v0_4.reference.recovery import RecoveryState, action
from v0_4.seed_model.controller import choose_action
from v0_4.experiments.exp_006_feeding_conditioning.controller import LocalView


def setup():
    c=run.config();case=run.engineering_cases(c)[0]
    sc,state,controllers,rngs,allocation,properties,roles=run.initial_world(c,case,'L')
    return c,case,sc,state,controllers,rngs,allocation


def test_all_initial_assignments_and_original_prey_clock():
    c=run.config()
    assert run.manifest(c)['cases']==run.read(run.original.HERE/'case_manifest.json')['cases']
    for case in run.manifest(c)['cases']+run.engineering_cases(c):
        old_sc,old,*_=run.original.initial_world(c,case,'L','C')
        sc,state,_,rngs,allocation,properties,_=run.initial_world(c,case,'L')
        assert not sc.world.objects and not properties and old_sc.world.objects
        assert state==old
        for p,q in zip(state.prey,old.prey):
            assert all(p.position(t)==q.position(t) for t in range(1025))
        assert all(g.bit_generator.state==np.random.default_rng(s).bit_generator.state for g,s in zip(rngs,case['controller_seeds']))


def test_hidden_sensor_reveals_occluded_food_and_keeps_peer_sensor():
    c,case,sc,state,*_=setup();sc=replace(sc,moving=False)
    state=replace(state,poses=(run.BodyPose(2,2,0),run.BodyPose(3,2,0)),
        prey=(replace(state.prey[0],center=(3.25,2),phase=0,speed=0),))
    colors=run.part_a.prior.appearance(c,case)
    visible=sensor.observe(state,sc,0,colors,True);hidden=sensor.observe(state,sc,0,colors,False)
    assert visible[2]['contribution_bins']['body-2']>0
    assert cf.food_bins({'provenance':hidden[2]}).sum()>cf.food_bins({'provenance':visible[2]}).sum()
    assert any(not np.array_equal(a,b) for a,b in zip(visible[0],hidden[0]))
    assert not any(k.startswith(('body-','static-')) for k in hidden[2]['surface_labels'])


def test_walls_and_peer_contact_remain_with_no_static_geometry():
    c,case,sc,state,*_=setup()
    proposals={i:SimpleNamespace(effective=(0,.6)) for i in (0,1)}
    state=replace(state,poses=(run.BodyPose(2,2,0),run.BodyPose(3,2,math.pi)))
    _,moved,contacts,events=adapter.resolve_motion(state,sc,proposals,(),True)
    assert contacts==['pair'] and any(e['pair'] for e in events)
    assert not run.overlaps(*(sc.body.polygon(p) for p in moved))
    state=replace(state,poses=(run.BodyPose(.500001,2,math.pi),run.BodyPose(8,8,0)))
    _,moved,_,events=adapter.resolve_motion(state,sc,proposals,(),True)
    assert any(e['wall'] for e in events) and not any(e['object_ids'] for e in events)


class Fixed:
    def random(self): return .5


def test_zero_value_rescore_preserves_memory_query_and_same_draw():
    c,case,sc,state,controllers,*_=setup();ctrl=controllers[0]
    profiles=tuple(np.where(np.abs(eye_bearings(77,math.radians(offset)))<math.radians(15),3.,20.) for offset in (30,-30))
    memory=replace(ctrl.new_memory_state(),entries=(am.AssociationEntry((1,0),-.05,0),))
    inputs={'ray_profiles':profiles,'contrasts':(np.ones(77),np.ones(77)),'energy':.75,
        'instinct_state':state.controllers[0].instinct,'rng':Fixed(),'memory_state':memory}
    actual=ctrl.decide(**inputs);zero=cf.ZeroValueController(ctrl).decide(**{**inputs,'rng':Fixed()})
    assert actual.action_learning['selected']=='reorientation' and zero.action_learning['selected']=='approach'
    assert actual.action_learning['draw']==zero.action_learning['draw']==.5
    assert zero.memory_state==actual.memory_state and zero.memory_state.entries==memory.entries
    assert zero.action_learning['value']==0 and zero.action_learning['approach_probability']==.75
    recovering=replace(state.controllers[0],memory=memory,recovery=RecoveryState(remaining=2))
    p=choose_action(recovering,profiles,LocalView(cf.ZeroValueController(ctrl),(np.ones(77),np.ones(77))),Fixed())
    assert p.authority=='recovery' and p.issued==action(recovering.recovery)


def test_snapshot_clone_round_trip_and_rng_independence():
    c,case,sc,state,ctrl,rngs,allocation=setup();saved=cf.snapshot(state,rngs,allocation,run.part_a.physical.new_environment(2,()))
    _,rs,ar,_=cf.restore(saved);rs[0].random();ar.random()
    assert run.sha(saved)==run.sha(cf.snapshot(state,rngs,allocation,run.part_a.physical.new_environment(2,())))


def test_real_one_step_clones_hold_peer_and_reveal_food_without_advancing_base():
    c,case,sc,state,controllers,rngs,allocation=setup();sc=replace(sc,moving=False)
    state=replace(state,poses=(run.BodyPose(2,2,0),run.BodyPose(3.2,2,0)),
        prey=(replace(state.prey[0],center=(3.25,2),phase=0,speed=0),))
    env=run.part_a.physical.new_environment(2,());saved=cf.snapshot(state,rngs,allocation,env);proposals={}
    after,env,row=adapter.transition(state,sc,controllers,rngs,allocation,env,(),.1,
        run.part_a.prior.appearance(c,case),c['conditions']['L'],c['world_modes']['C'],(1,2),captured_proposals=proposals)
    post=cf.snapshot(after,rngs,allocation,env)
    e=cf.encounter(c,case,'L',sc,controllers,saved,0,proposals,row,post)
    assert e['visible_clone_matches_actual'] and e['food_occlusion']['masked_food']
    for b in e['branches'].values():
        assert b['post']['state']['completed']==1
        assert b['row']['organisms'][1]['issued']==row['organisms'][1]['issued']
    assert run.sha(post)==run.sha(cf.snapshot(after,rngs,allocation,env))


def test_birth_onset_no_future_contact_selection_and_death_filter():
    c,case,sc,state,*_=setup()
    def own(visible): return {'sensory':{'provenance':{'contribution_bins':{'body-2':visible}}}}
    row={'organisms':[own(3),own(2)],'contacts':['pair']}
    s=cf.screen(state,sc,row,[False,False],1e-8)
    assert all(x['qualifies'] for x in s) # Future same-step contact does not exclude.
    assert not any(x['qualifies'] for x in cf.screen(state,sc,row,[True,True],1e-8))
    dead=replace(state,controllers=(state.controllers[0],replace(state.controllers[1],terminal=True,energy=0)))
    assert not any(x['qualifies'] for x in cf.screen(dead,sc,row,[False,False],1e-8))
    overlap=replace(state,poses=(state.poses[0],state.poses[0]))
    assert not any(x['qualifies'] for x in cf.screen(overlap,sc,row,[False,False],1e-8))


def test_steering_wrap_direction_and_realized_motion_are_separate():
    def b(angle,motion):
        return {'row':{'solver_events':[],'organisms':[{'issued':[angle,0],'effective':[angle,0],
            'authority':'proposal','body_motion':{'rotation_rad':motion}}]}}
    x=cf.effect(b(.2,0),b(0,0),0,.3,1e-6)
    assert x['changed_issued_steering'] and x['direction']=='toward' and not x['changed_actual_rotation']
    assert cf.effect(b(-.2,-.1),b(0,0),0,.3,1e-6)['direction']=='away'
    assert not cf.effect(b(2*math.pi,0),b(0,0),0,.3,1e-6)['changed_issued_steering']


def test_engineering_life_exact_clones_no_static_and_corruption_rejected():
    c=run.config();c['horizon']=16;case=run.engineering_cases(c)[0]
    r=run.life(c,case,'L');validate_record(c,case,'L','C',r)
    assert not r['geometry']['objects']
    plain=run.life(c,case,'L',instrument=False)
    for key in ('final_state','rngs','allocation_rng','final_environment'): assert run.sha(r[key])==run.sha(plain[key])
    damaged=deepcopy(r);damaged['trace'][0]['organisms'][0]['energy']+=.01
    with pytest.raises(RuntimeError): validate_record(c,case,'L','C',damaged)


def test_disjoint_engineering_streams_and_intentional_original_matching():
    a=run.stream_audit(run.config());assert len(a['streams'])==97
    assert a['actual_constructor_states_verified'] and a['new_partitions_disjoint']


def test_no_encounters_is_missing_not_zero_effect():
    from v0_4.experiments.exp_007b_peer_visibility.analyze import fraction, estimate
    assert fraction(0,0) is None
    x=estimate([(0,0)]*16,np.tile(np.arange(16),(20,1)))
    assert x['fraction'] is None and x['ci95']==[None,None] and x['bootstrap_defined']==0


class Hold(run.original.CandidateController):
    """Engineering motor fixture only."""
    def decide(self,**inputs):
        d=super().decide(**inputs)
        return replace(d,decision=replace(d.decision,turn_rad=0.0,forward=0.0,mode='explore'),selected_key=None)


def test_own_capture_schedule_unique_uniform_award_and_no_absent_draw():
    c,case,sc,state,controllers,rngs,allocation=setup();sc=replace(sc,moving=False)
    controllers=tuple(Hold(x.memory_config,False) for x in controllers)
    state=replace(state,poses=(run.BodyPose(2,2,0),run.BodyPose(3.1,2,math.pi)),
        prey=(replace(state.prey[0],center=(1.8,2),phase=0,speed=0),))
    env=run.part_a.physical.new_environment(2,());expected=deepcopy(allocation);winner=int(expected.integers(2))
    def step(state,env):
        return adapter.transition(state,sc,controllers,rngs,allocation,env,(),.1,
            run.part_a.prior.appearance(c,case),c['conditions']['D'],c['world_modes']['C'],(1,2))
    state,env,row=step(state,env)
    assert row['claims'][0]['eligible']==[0,1] and row['claims'][0]['winner']==winner
    assert sum(len(o['fed_ids']) for o in row['organisms'])==1 and allocation.bit_generator.state==expected.bit_generator.state
    for _ in range(8):
        state,env,row=step(state,env)
        assert not row['prey_before'][0]['available'] and not row['claims']
        assert allocation.bit_generator.state==expected.bit_generator.state
    state,env,row=step(state,env)
    assert row['step']==10 and row['prey_before'][0]['available'] and row['context']['replenishments']
