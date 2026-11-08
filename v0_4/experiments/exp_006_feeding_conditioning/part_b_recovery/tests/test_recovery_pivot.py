"""EXP-006B — Part B of EXP-006: deterministic engineering fixtures only."""
from dataclasses import asdict,replace
import math
from types import SimpleNamespace
import numpy as np
import pytest
from v0_4.experiments.exp_006_feeding_conditioning.part_b_recovery import controller,observer,run
from v0_4.reference.orientation import BodilyMotion
from v0_4.reference import recovery as old
from v0_4.seed_model.embodiment import Body,valid_pose
from v0_4.reference.geometry import World
from v0_4.reference.pose import BodyPose
from v0_4.seed_model import controller as inherited
from v0_4.experiments.exp_006_feeding_conditioning.controller import CandidateConfig,CandidateController,LocalView
from v0_4.reference.instinct import APPROACH_ALIGN_DEG


def update(state,rotation=0,forward=0,expected=0,turn=0):
    return controller.update_recovery(state,expected_forward=expected,issued_turn=turn,
        motion=BodilyMotion(forward,0,rotation))


def test_inherited_trigger_and_direction_are_unchanged():
    state=old.RecoveryState()
    for _ in range(2):
        before=state;state=update(state,expected=.2,turn=.1)
        assert state==old.update(before,expected_forward=.2,issued_turn=.1,motion=BodilyMotion(0,0,0))
    assert state.remaining==4 and state.turn_sign==-1
    assert APPROACH_ALIGN_DEG==10
    assert update(old.RecoveryState(),expected=.1,forward=.05).blocked_count==0


def test_signed_partial_progress_and_success_reset():
    state=old.RecoveryState(turn_sign=-1,remaining=4)
    state=update(state,rotation=-math.radians(7))
    assert state.remaining==3 and state.pivot_attempts==1
    assert state.pivot_rotation==math.radians(7)
    state=update(state,rotation=math.radians(2))
    assert state.pivot_rotation==pytest.approx(math.radians(5))
    state=update(state,rotation=-math.radians(15))
    assert state==old.RecoveryState(turn_sign=-1)
    assert not hasattr(state,'pivot_rotation')


def test_deliberate_zero_forward_does_not_exit_old_not_blocked_rule():
    state=old.RecoveryState(turn_sign=1,remaining=4)
    for attempt in range(4):
        before=state;state=update(state)
        d=controller.diagnostic(before,state,BodilyMotion(0,0,0),True)
        assert d['timeout']==(attempt==3)
        assert not d['verified_pivot']
        assert old.active(state)==(attempt<3)
    assert state==old.RecoveryState(turn_sign=1)


def physical_pivot(y):
    body=Body(**run.part_a.config()['body'])
    sc=SimpleNamespace(world=World(12,10),body=body,contact_substeps=32,legacy_disc=False)
    pose=BodyPose(2,y,0);assert valid_pose(sc.world,pose,body)
    state=SimpleNamespace(poses=(pose,),controllers=(SimpleNamespace(terminal=False),))
    proposals={0:SimpleNamespace(effective=(-controller.TARGET,0.0))}
    _,moved,_,events=run.part_a.physical.resolve_motion(state,sc,proposals,())
    return run.part_a.bodily_motion(pose,moved[0]),events,sc,moved[0]


@pytest.mark.parametrize('y,kind',[(2,'success'),(.24,'partial'),(.180001,'blocked')])
def test_actual_unchanged_polygon_resolver(y,kind):
    motion,events,sc,pose=physical_pivot(y)
    assert valid_pose(sc.world,pose,sc.body)
    assert math.hypot(motion.forward,motion.lateral)==0
    if kind=='success':
        assert motion.rotation_rad==pytest.approx(-controller.TARGET);assert not events
    elif kind=='partial':
        assert 0<abs(motion.rotation_rad)<controller.TARGET;assert any(e['wall'] for e in events)
    else:
        assert motion.rotation_rad==0;assert any(e['wall'] for e in events)


def test_four_physically_blocked_attempts_timeout():
    motion,_,_,_=physical_pivot(.180001)
    state=old.RecoveryState(turn_sign=-1,remaining=4)
    for _ in range(4):state=controller.update_recovery(state,expected_forward=0,issued_turn=-controller.TARGET,motion=motion)
    assert not old.active(state)


def test_off_switch_and_rng_no_extra_draws():
    c=run.part_a.config();candidate=CandidateController(CandidateConfig(**c['candidate_memory']),True)
    state=inherited.birth(candidate,.75);state=replace(state,recovery=old.RecoveryState(remaining=4,turn_sign=-1))
    rays=(np.full(77,20.),np.full(77,20.));view=LocalView(candidate,(np.zeros(77),np.zeros(77)))
    rngs=[np.random.default_rng(145) for _ in range(3)]
    ordinary=inherited.choose_action(state,rays,view,rngs[0])
    off=controller.choose_action(state,rays,view,rngs[1],pivot_enabled=False)
    pivot=controller.choose_action(state,rays,view,rngs[2],pivot_enabled=True)
    assert ordinary==off
    assert pivot.associative==ordinary.associative and pivot.authority=='recovery'
    assert pivot.issued==(-controller.TARGET,0.0)
    assert rngs[0].bit_generator.state==rngs[1].bit_generator.state==rngs[2].bit_generator.state
    motion=BodilyMotion(0,0,-controller.TARGET)
    assert controller.complete(state,off,candidate,motion,0,1/256,pivot_enabled=False)==inherited.complete(state,ordinary,candidate,motion,0,1/256)


def test_ordinary_unobstructed_path_exactly_unchanged():
    c=run.part_a.config();candidate=CandidateController(CandidateConfig(**c['candidate_memory']),True)
    states=[inherited.birth(candidate,.75),inherited.birth(candidate,.75)]
    rays=(np.full(77,20.),np.full(77,20.));view=LocalView(candidate,(np.zeros(77),np.zeros(77)))
    rngs=[np.random.default_rng(917) for _ in range(2)]
    for _ in range(12):
        proposals=[controller.choose_action(states[i],rays,view,rngs[i],pivot_enabled=bool(i)) for i in range(2)]
        assert proposals[0]==proposals[1]
        for i in range(2):
            p=proposals[i];motion=BodilyMotion(p.effective[1]*math.cos(p.effective[0]),p.effective[1]*math.sin(p.effective[0]),p.effective[0])
            states[i],_=controller.complete(states[i],p,candidate,motion,0,1/256,pivot_enabled=bool(i))
        assert states[0]==states[1]


def test_observer_does_not_call_pure_turn_a_failed_forward():
    assert not observer.failed_forward({'effective':[.3,0],'body_motion':asdict(BodilyMotion(0,0,.3))})
    assert observer.failed_forward({'effective':[0,.2],'body_motion':asdict(BodilyMotion(.001,0,0))})
    assert not observer.failed_forward({'effective':[0,.2],'body_motion':asdict(BodilyMotion(.021,0,0))})


def test_observer_escape_requires_net_half_length_and_later_capture():
    rows=[]
    for t,(x,fed) in enumerate([(0,[]),(.4,['prey-0']),(.2,[]),(.51,[]),(.6,['prey-0'])],1):
        rows.append({'step':t,'organisms':[{'pose':[x,0,0],'fed_ids':fed,'terminal':False}]})
    result=observer.escape(rows,1,[0,0,0],1)
    assert result['escape_step']==4 and result['feeding_after_escape']==5


def test_observer_verified_rotation_hit_and_nearest_geometry():
    motion,events,sc,_=physical_pivot(.24)
    row={'solver_events':events,'organisms':[{'effective':[-controller.TARGET,0]}]}
    sites,counts=observer.hit_sites(row,sc)
    assert sites==['wall:bottom'] and counts['turn']>0 and counts['translation']==0
    row['solver_events']=[]
    assert observer.hit_sites(row,sc)==([],{'translation':0,'turn':0})
    from v0_4.reference.geometry import square
    assert observer.nearest_point((0,2),square((2,2),.5))==(1.75,2.0)
