"""EXP-007: deterministic resource/contact/visibility fixtures; no evaluation lives."""
from copy import deepcopy
from dataclasses import replace,asdict
from types import SimpleNamespace
import math
import numpy as np
import pytest
from v0_4.experiments.exp_007_dyadic_competition import run,adapter,observer
from v0_4.experiments.exp_007_dyadic_competition.validation import validate_record
from v0_4.experiments.exp_006_feeding_conditioning.controller import CandidateController,CandidateConfig
from v0_4.experiments.exp_005_color_association import sensor
from v0_4.reference.geometry import World,square
from v0_4.reference.instinct import APPROACH_ALIGN_DEG
from v0_4.reference import recovery


def fixture():
    c=run.config();case=run.manifest(c,'engineering',2)['cases'][0]
    sc,state,controllers,rngs,allocation,properties,roles=run.initial_world(c,case,'D','P')
    sc=replace(sc,world=World(12,10),moving=False)
    prey=replace(state.prey[0],center=(1.75,2),phase=0,speed=0,available=True,reappears_at_step=None)
    state=replace(state,poses=(run.BodyPose(2,2,0),run.BodyPose(3,2,math.pi)),prey=(prey,))
    return c,case,sc,state,controllers,rngs,allocation


class Hold(CandidateController):
    """Deterministic motor fixture, not an evaluation organism or global patch."""
    def decide(self,**inputs):
        cd=super().decide(**inputs)
        return replace(cd,decision=replace(cd.decision,turn_rad=0.0,forward=0.0,mode='explore'),selected_key=None)


def test_uniform_contest_unique_award_and_exact_eight_absent_transitions():
    c,case,sc,state,controllers,rngs,allocation=fixture()
    controllers=tuple(Hold(ctrl.memory_config,False) for ctrl in controllers)
    before=deepcopy(allocation.bit_generator.state);expected=np.random.default_rng();expected.bit_generator.state=deepcopy(before)
    winner=int(expected.integers(2));env=run.part_a.physical.new_environment(2,())
    state,env,row=adapter.transition(state,sc,controllers,rngs,allocation,env,(),.1,run.part_a.prior.appearance(c,case),c['conditions']['D'],c['world_modes']['P'],(1,2))
    assert row['claims']==[{'prey_id':state.prey[0].identifier,'eligible':[0,1],'winner':winner,'allocation_draw':True}]
    assert sum(len(o['fed_ids']) for o in row['organisms'])==1
    assert sum(o['offered_energy'] for o in row['organisms'])==.25
    assert allocation.bit_generator.state==expected.bit_generator.state
    for o in row['organisms']:
        assert o['energy']==.75-o['ledger']['metabolic_applied']+o['ledger']['food_absorbed']
    for _ in range(8):
        state,env,row=adapter.transition(state,sc,controllers,rngs,allocation,env,(),.1,run.part_a.prior.appearance(c,case),c['conditions']['D'],c['world_modes']['P'],(1,2))
        assert not row['prey_before'][0]['available'] and not row['claims']
        assert allocation.bit_generator.state==expected.bit_generator.state
    state,env,row=adapter.transition(state,sc,controllers,rngs,allocation,env,(),.1,run.part_a.prior.appearance(c,case),c['conditions']['D'],c['world_modes']['P'],(1,2))
    assert row['step']==10 and row['prey_before'][0]['available']
    assert row['context']['replenishments']==[state.prey[0].identifier]


def test_no_tie_no_allocation_draw_and_dead_body_not_awarded():
    c,case,sc,state,controllers,rngs,allocation=fixture()
    dead=replace(state.controllers[1],energy=0.0,terminal=True)
    state=replace(state,controllers=(state.controllers[0],dead))
    controllers=tuple(Hold(ctrl.memory_config,False) for ctrl in controllers)
    before=deepcopy(allocation.bit_generator.state)
    state,env,row=adapter.transition(state,sc,controllers,rngs,allocation,run.part_a.physical.new_environment(2,()),(),.1,
        run.part_a.prior.appearance(c,case),c['conditions']['D'],c['world_modes']['C'],(1,2))
    assert row['claims'][0]['eligible']==[0] and row['claims'][0]['winner']==0
    assert allocation.bit_generator.state==before
    assert row['organisms'][1]['energy']==0 and row['organisms'][1]['absorbed_energy']==0
    assert not any(e['pair'] for e in row['solver_events'])
    assert not any(k.startswith('body-') for k in row['organisms'][0]['sensory']['provenance']['surface_labels'])


def test_p_crossing_is_independent_b_rejects_and_static_limits_remain():
    c,case,sc,state,_,_,_=fixture();proposals={i:SimpleNamespace(effective=(0,.6)) for i in (0,1)}
    _,p,contacts,events=adapter.resolve_motion(state,sc,proposals,(),False)
    assert not contacts and not any(e['pair'] for e in events)
    assert run.overlaps(sc.body.polygon(p[0]),sc.body.polygon(p[1]))
    _,b,contacts,events=adapter.resolve_motion(state,sc,proposals,(),True)
    assert contacts==['pair'] and any(e['pair'] for e in events)
    assert not run.overlaps(sc.body.polygon(b[0]),sc.body.polygon(b[1]))
    state=replace(state,poses=(run.BodyPose(.500001,2,math.pi),state.poses[1]))
    _,p,_,events=adapter.resolve_motion(state,sc,proposals,(),False)
    assert any(e['wall'] and e['role']==1 for e in events)
    assert all(run.valid_pose(sc.world,q,sc.body) for q in p)


def test_p_b_no_peer_depth_pixels_and_c_neutral_peer_occludes_food():
    c,case,sc,state,_,_,_=fixture();colors=run.part_a.prior.appearance(c,case)
    prey=replace(state.prey[0],center=(3.25,2)) # Actual food at (4,2), behind the partner.
    state=replace(state,poses=(run.BodyPose(2,2,0),run.BodyPose(3,2,0)),prey=(prey,))
    invisible=sensor.observe(state,sc,0,colors,False)
    solo=replace(state,poses=(state.poses[0],),controllers=(state.controllers[0],))
    corresponding=sensor.observe(solo,sc,0,colors,True)
    assert all(np.array_equal(a,b) for a,b in zip(invisible[0],corresponding[0]))
    assert all(np.array_equal(a,b) for a,b in zip(invisible[1],corresponding[1]))
    assert not any(k.startswith('body-') for k in invisible[2]['surface_labels'])
    visible=sensor.observe(state,sc,0,colors,True)
    assert visible[2]['contribution_bins']['body-2']>0
    assert visible[2]['contribution_bins'][prey.identifier]<invisible[2]['contribution_bins'][prey.identifier]
    indices=np.array(visible[2]['winning_surfaces']);j=visible[2]['surface_labels'].index('body-2')
    assert (np.array(visible[1])[indices==j]==0).all()


def test_actual_seed_partitions_roles_and_retained_organism():
    c=run.config();m=run.manifest(c);audit=run.stream_audit(c)
    assert audit['actual_constructor_streams_verified']
    for hue in ('red','green'):
        cases=[x for x in m['cases'] if x['food_hue']==hue]
        assert len(cases)==8 and sum(x['role_1_side']=='left' for x in cases)==4
    assert APPROACH_ALIGN_DEG==10 and recovery.action(recovery.RecoveryState(remaining=4))[1]>.0
    assert not any('part_b' in x for x in run.part_a.source_hashes())


def test_private_memory_and_bodily_energy_do_not_transfer():
    c,case,sc,state,controllers,rngs,allocation=fixture()
    assert state.controllers[0] is not state.controllers[1]
    assert state.controllers[0].memory is not state.controllers[1].memory
    cfg=CandidateConfig(**c['candidate_memory']);learner=CandidateController(cfg,True)
    one,_=learner.complete(learner.new_memory_state(),selected_key=(1,0),mode='approach',energy_before=.75,energy_after=.75-1/256+.25)
    two=learner.new_memory_state()
    assert one.entries and not two.entries


def test_engineering_record_validation_and_corruption_rejection():
    c=run.config();c['horizon']=8;case=run.manifest(c,'engineering',2)['cases'][0]
    for mode in ('S2','P','B','C'):
        r=run.life(c,case,'L',mode);validate_record(c,case,'L',mode,r)
        bad=deepcopy(r);bad['trace'][0]['organisms'][0]['energy']+=.01
        with pytest.raises(RuntimeError,match='energy'):validate_record(c,case,'L',mode,bad)


def test_resource_boundary_common_prefix_fixture():
    from v0_4.experiments.exp_007_dyadic_competition.engineering import compare_common_prefix
    # Explicit prefix boundary regression: availability alone may end matching;
    # a changed ray/command before that boundary must fail.
    own={'sensory':{},'issued':[0,.2],'effective':[0,.2],'pose':[2,2,0],'body_motion':{},'fed_ids':[],
         'energy':.75,'terminal':False,'mode':'approach','authority':'proposal','ordinary':[0,.2],
         'ordinary_mode':'approach','selected_key':None,'memory_credit':{},'action_learning':None,'anchor':None,'orientation':{}}
    row={'step':1,'prey_before':[{'available':True}],'organisms':[own], 'controller_signatures_before':['a'],'controller_signatures_after':['b']}
    pair={'trace':[deepcopy(row),{**deepcopy(row),'step':2,'prey_before':[{'available':False}]}]}
    solo={'trace':[deepcopy(row),{**deepcopy(row),'step':2}]}
    result=compare_common_prefix(pair,solo,0);assert result['identical_transitions']==1 and result['first_resource_boundary']['step']==2
    pair['trace'][0]['organisms'][0]['issued']=[.2,.2]
    with pytest.raises(RuntimeError,match='before resource'):compare_common_prefix(pair,solo,0)


def test_real_contested_transition_matches_each_solo_until_award_boundary():
    from v0_4.experiments.exp_007_dyadic_competition.engineering import compare_common_prefix
    c,case,sc,state,controllers,_,_=fixture()
    controllers=tuple(Hold(ctrl.memory_config,False) for ctrl in controllers)
    def step(indices):
        local=replace(state,poses=tuple(state.poses[i] for i in indices),controllers=tuple(state.controllers[i] for i in indices))
        ctrls=tuple(controllers[i] for i in indices);rngs=tuple(np.random.default_rng(case['controller_seeds'][i]) for i in indices)
        alloc=np.random.default_rng(case['allocation_seed'])
        before=[run.sha({'state':asdict(s),'rng':rng.bit_generator.state}) for s,rng in zip(local.controllers,rngs)]
        after,_,row=adapter.transition(local,sc,ctrls,rngs,alloc,run.part_a.physical.new_environment(len(indices),()),(),.1,
             run.part_a.prior.appearance(c,case),c['conditions']['D'],c['world_modes']['P'],tuple(i+1 for i in indices))
        row['controller_signatures_before']=before
        row['controller_signatures_after']=[run.sha({'state':asdict(s),'rng':rng.bit_generator.state}) for s,rng in zip(after.controllers,rngs)]
        return {'trace':[row]}
    pair=step((0,1));solos=[step((i,)) for i in (0,1)]
    results=[compare_common_prefix(pair,solos[i],i) for i in (0,1)]
    assert sorted(x['identical_transitions'] for x in results)==[0,1]
    assert sum(x['first_resource_boundary'] is not None for x in results)==1


def test_peer_contact_has_no_energy_transfer_or_contact_charge():
    class Forward(Hold):
        def decide(self,**inputs):
            cd=super().decide(**inputs);return replace(cd,decision=replace(cd.decision,forward=.2))
    c,case,sc,state,controllers,rngs,allocation=fixture()
    state=replace(state,prey=(),controllers=(state.controllers[0],replace(state.controllers[1],energy=.5)))
    controllers=tuple(Forward(ctrl.memory_config,False) for ctrl in controllers)
    _,_,row=adapter.transition(state,sc,controllers,rngs,allocation,run.part_a.physical.new_environment(2,()),(),.1,
        run.part_a.prior.appearance(c,case),c['conditions']['D'],c['world_modes']['B'],(1,2))
    assert any(e['pair'] for e in row['solver_events'])
    assert [o['energy'] for o in row['organisms']]==[.75-1/256,.5-1/256]
    assert all(o['ledger']['contact_applied']==o['absorbed_energy']==0 for o in row['organisms'])


def test_early_exhaustion_uses_actual_coverage_and_zero_tail():
    c,case,sc,state,controllers,rngs,allocation=fixture();c['horizon']=8
    sc=replace(sc,metabolic_cost=.5);state=replace(state,prey=())
    controllers=tuple(Hold(ctrl.memory_config,False) for ctrl in controllers)
    env=run.part_a.physical.new_environment(2,());rows=[]
    for _ in range(8):
        state,env,row=adapter.transition(state,sc,controllers,rngs,allocation,env,(),.1,
            run.part_a.prior.appearance(c,case),c['conditions']['D'],c['world_modes']['P'],(1,2));rows.append(row)
    outcomes=observer.outcomes(c,rows,(1,2))
    assert all(o['R']==.25/8 and o['terminal_step']==2 and o['longest_capture_free']==8 for o in outcomes)
    assert all(o['windows']['early']['active_transitions']==2 and not o['early_survivor'] for o in outcomes)
    assert all(o['windows']['after_partner_death']['per_100_active']['moving'] is None for o in outcomes)
