"""Focused engineering evidence, including exact historical-disc transition parity."""
from copy import deepcopy
from dataclasses import fields, replace
import hashlib
import inspect
import math
from pathlib import Path
import subprocess
import numpy as np
import pytest

from v0_4.reference import moving_prey as historical
from v0_4.reference.associative_memory import AssociativeMemoryConfig
from v0_4.reference.memory_controller import AssociativeController
from v0_4.reference.geometry import World, equilateral_triangle
from v0_4.reference.morphology import MorphologyConfig
from v0_4.reference.pose import BodyPose
from v0_4.reference.orientation import BodilyMotion
from v0_4.reference.instinct import read_local_field
from v0_4.reference.static_foraging import StaticForagingConfig
from v0_4.seed_model import controller as local
from v0_4.seed_model.embodiment import Body, overlaps, valid_pose, sample
from v0_4.seed_model.world import WorldConfig,WorldState,observe,scene,transition,allocate,resolve_motion
from v0_4.experiments.exp_001_shared_world_pilot.corrected import run

ROOT=Path(__file__).resolve().parents[2]
HISTORICAL='e090753800d40ac90189357daa967de6edc546fe'


def test_historical_source_port_only_changes_import_namespace():
    for path in (ROOT/'v0_4/reference').glob('*.py'):
        historical_path='v0_3/seed_model/'+path.name
        source=subprocess.check_output(['git','show',f'{HISTORICAL}:{historical_path}'],cwd=ROOT).decode()
        expected=source.replace('from seed_model.','from v0_4.reference.').replace('import seed_model.','import v0_4.reference.')
        assert path.read_text(encoding='utf-8').strip()==expected.strip(),path.name


@pytest.mark.parametrize('seed',[7,17,41,113])
def test_legacy_disc_parity_256_transitions(seed):
    c=run.config(); controller=AssociativeController(memory_config=AssociativeMemoryConfig(**c['memory']))
    world=World(12,10,(equilateral_triangle((4,5),.45),))
    prey=tuple(historical.MovingPrey(f'p{i}',center,.75,.4+i,1 if i==0 else -1,.05,.25) for i,center in enumerate(((5,3.5),(6,6.5))))
    morph=MorphologyConfig(); static=StaticForagingConfig(world,(),morph)
    legacy=historical.MovingPreyConfig(world,prey,static,True)
    pose=BodyPose(2,5,math.radians(seed%20-10))
    hs=historical.new_lifetime(legacy,pose,controller=controller,spatial_memory_enabled=True)
    sc=WorldConfig(world,morph,1/256,True,True)
    ss=WorldState((pose,),(local.birth(controller,.75),),prey)
    hg,sg=np.random.default_rng(seed),np.random.default_rng(seed)
    for _ in range(256):
        if hs.terminal: break
        hr=historical.transition(hs,legacy,controller_rng=hg,controller=controller);hs=hr.state
        ss,row=transition(ss,sc,(controller,),(sg,),np.random.default_rng(3),False); cs=ss.controllers[0]
        assert ss.poses[0]==hs.organism.physical_pose
        assert cs.energy==hs.organism.energy
        assert cs.instinct==hs.organism.instinct_state
        assert cs.memory==hs.memory_state
        assert cs.orientation==hs.orientation and cs.recovery==hs.recovery
        assert cs.anchor==hs.anchor and cs.return_state==hs.return_state
        assert cs.terminal==hs.terminal and ss.prey==hs.prey
        assert row['organisms'][0]['authority']==hr.observer.motor_authority
        assert row['organisms'][0]['issued']==hr.observer.issued_action
        assert row['organisms'][0]['effective']==hr.observer.effective_action
    assert hg.bit_generator.state==sg.bit_generator.state


def test_controller_locality_and_experienced_anchor():
    names={f.name for f in fields(local.ControllerState)}
    assert names=={'energy','instinct','memory','orientation','recovery','anchor','return_state','completed','terminal'}
    source=inspect.getsource(local)
    assert 'physical_pose' not in source and 'prey' not in source
    assert list(inspect.signature(local.choose_action).parameters)==['state','rays','controller','rng']
    ctrl=AssociativeController(memory_config=AssociativeMemoryConfig(representation='candidate_local_v1'))
    state=local.birth(ctrl,.75); rays=(np.full(77,20.),np.full(77,20.))
    proposal=local.choose_action(state,rays,ctrl,np.random.default_rng(4))
    after,_=local.complete(state,proposal,ctrl,BodilyMotion(.3,.1,.2),.25,1/256)
    assert after.anchor.x==pytest.approx(.3) and after.anchor.y==pytest.approx(.1)
    assert after.anchor.gain==pytest.approx(after.energy-state.energy)
    negative,_=local.complete(state,proposal,ctrl,BodilyMotion(.3,.1,.2),0,1/256)
    assert negative.anchor is None


def test_geometry_eye_origins_contact_and_visual_scene_are_same_polygon():
    body=Body();pose=BodyPose(3,5,.4)
    local_vertices=body.local_vertices()
    assert max(x for x,y in local_vertices)-min(x for x,y in local_vertices)==pytest.approx(body.length)
    assert max(y for x,y in local_vertices)-min(y for x,y in local_vertices)==pytest.approx(body.width)
    for eye in body.eyes():
        assert any(abs(eye.forward-x)<1e-10 and abs(eye.lateral-y)<1e-10 for x,y in local_vertices)
    ctrl=AssociativeController(); states=(local.birth(ctrl,.75),local.birth(ctrl,.75))
    companion=BodyPose(4,5,.4); state=WorldState((pose,companion),states,())
    config=WorldConfig(World(12,10),body,1/256)
    assert scene(state,config,0,True).objects[-1]==body.polygon(companion)
    assert overlaps(body.polygon(BodyPose(3,5)),body.polygon(BodyPose(3.7,5)))
    assert not overlaps(body.polygon(BodyPose(3,5)),body.polygon(BodyPose(3,5.4)))
    assert not valid_pose(config.world,BodyPose(.2,5),body)


@pytest.mark.parametrize('distance',[.65,1.2,2.5,4.0])
@pytest.mark.parametrize('bearing',[-20,0,20])
def test_small_prey_actual_downstream_candidate_and_decision(distance,bearing):
    body=Body();pose=BodyPose(2,5);a=math.radians(bearing)
    p=body.prey_polygon((2+distance*math.cos(a),5+distance*math.sin(a)),0)
    empty=World(12,10);rays=sample(World(12,10,(p,)),pose,body); baseline=sample(empty,pose,body)
    assert any((x+1e-8<y).any() for x,y in zip(rays,baseline))
    compact,_,segments=read_local_field(rays)
    assert compact is not None,[(s.width_rad,s.min_distance) for s in segments]
    ctrl=AssociativeController(memory_config=AssociativeMemoryConfig(representation='candidate_local_v1'))
    decision=local.choose_action(local.birth(ctrl,.75),rays,ctrl,np.random.default_rng(1))
    assert decision.decision.mode=='approach'


def test_fixed_scene_B_C_visibility_and_food_occlusion():
    c=run.config(); case=run.make_case(c,0);sc,state,controllers,rngs,alloc,indices=run.initial_world(c,case,'C')
    poses=(BodyPose(2,5),BodyPose(3.1,5,math.pi/2))
    prey=(historical.MovingPrey('p',(3.5,5),.75,0,1,0,.25,prey_radius=.025),)
    state=replace(state,poses=poses,prey=prey); sc=replace(sc,world=World(12,10),moving=False)
    b=observe(state,sc,0,False);cv=observe(state,sc,0,True)
    assert any((x+1e-9<y).any() for x,y in zip(cv,b))
    removed=replace(state,prey=())
    c_without=observe(removed,sc,0,True)
    assert all(np.array_equal(x,y) for x,y in zip(cv,c_without))
    assert any(not np.array_equal(x,y) for x,y in zip(b,observe(removed,sc,0,False)))


def test_independent_state_and_private_rngs():
    c=run.config();case=run.make_case(c,0);sc,state,ctrls,rngs,alloc,roles=run.initial_world(c,case,'B')
    assert ctrls[0] is not ctrls[1] and state.controllers[0].memory is not state.controllers[1].memory
    assert rngs[0] is not rngs[1]
    right=rngs[1].bit_generator.state; rngs[0].random(); assert rngs[1].bit_generator.state==right
    left=local.choose_action(state.controllers[0],observe(state,sc,0,False),ctrls[0],rngs[0])
    updated,_=local.complete(state.controllers[0],left,ctrls[0],BodilyMotion(.2,0,0),.25,1/256)
    assert state.controllers[1].anchor is None and state.controllers[1].memory.completed_transitions==0
    assert updated.anchor is not None


def test_allocation_uniform_and_no_exclusive_draw():
    g=np.random.default_rng(4);before=deepcopy(g.bit_generator.state)
    assert allocate([7],g)==7 and g.bit_generator.state==before
    assert allocate([],g) is None and g.bit_generator.state==before
    victories=sum(allocate([0,1],np.random.default_rng(s))==0 for s in range(2000))
    reversed_victories=sum(allocate([1,0],np.random.default_rng(s))==0 for s in range(2000))
    assert .45<victories/2000<.55 and victories+reversed_victories==2000


def test_contested_single_consumption_reappearance_and_terminal_partner(monkeypatch):
    c=run.config();case=run.make_case(c,0);sc,state,ctrls,rngs,alloc,roles=run.initial_world(c,case,'B')
    sc=replace(sc,world=World(12,10),moving=False)
    # Opposed noses can claim one prey while their physical bodies remain disjoint.
    state=replace(state,poses=(BodyPose(2,5),BodyPose(3.2,5,math.pi)),
        prey=(historical.MovingPrey('p',(1.85,5),.75,0,1,0,.25,prey_radius=.025),))
    from v0_4.seed_model import world
    choose=world.choose_action
    def stationary(s,r,ctrl,g):
        p=choose(s,r,ctrl,g);return replace(p,issued=(0,0),effective=(0,0))
    monkeypatch.setattr(world,'choose_action',stationary)
    after,row=world.transition(state,sc,ctrls,rngs,alloc,False)
    assert row['claims'][0]['eligible']==[0,1] and row['claims'][0]['allocation_draw']
    assert sum(len(o['fed_ids']) for o in row['organisms'])==1
    assert after.prey[0].reappears_at_step==9
    for _ in range(8):
        after,row=world.transition(after,sc,ctrls,rngs,alloc,False)
        assert not row['claims']
    after,row=world.transition(after,sc,ctrls,rngs,alloc,False); assert len(row['claims'])==1
    dead=replace(after.controllers[0],energy=0.0,terminal=True)
    after=replace(after,controllers=(dead,after.controllers[1]))
    next_state,row=world.transition(after,sc,ctrls,rngs,alloc,True)
    assert next_state.controllers[0] is dead and row['organisms'][0]['energy']==0
    assert row['organisms'][0]['fed_ids']==[] and next_state.controllers[1].completed==after.controllers[1].completed+1
    assert scene(after,sc,1,True).objects==scene(after,sc,1,False).objects


def test_contact_blocks_symmetrically_and_role_order_is_neutral():
    c=run.config();case=run.make_case(c,0);sc,state,ctrls,rngs,alloc,roles=run.initial_world(c,case,'B')
    state=replace(state,poses=(BodyPose(2,5),BodyPose(3.1,5,math.pi)),prey=())
    sc=replace(sc,world=World(12,10))
    proposals={i:replace(local.choose_action(s,(np.full(77,20.),)*2,ctrls[i],rngs[i]),effective=(0,.6)) for i,s in enumerate(state.controllers)}
    _,moved,contacts=resolve_motion(state,sc,proposals)
    assert contacts==['pair'] and not overlaps(sc.body.polygon(moved[0]),sc.body.polygon(moved[1]))
    renamed=replace(state,poses=state.poses[::-1],controllers=state.controllers[::-1])
    _,reverse,other=resolve_motion(renamed,sc,{0:proposals[1],1:proposals[0]})
    assert moved==reverse[::-1] and contacts==other


def test_configuration_changes_energy_scene_morphology_and_seeds():
    c=run.config();case=run.make_case(c,0);sc,state,ctrls,rngs,alloc,roles=run.initial_world(c,case,'A1')
    assert sc.metabolic_cost==1/256 and sc.world.objects
    changed=deepcopy(c);changed['metabolic_cost']=.02;changed['body']['length']=1.1
    altered,_=run.scene(changed,case); assert altered.metabolic_cost==.02 and altered.body.length==1.1
    changed['prey']['energy_yield']=.9;changed['prey']['speed']=.02;changed['world']['width']=14
    altered,prey=run.scene(changed,case)
    assert altered.world.width==14 and prey[0].energy_yield==.9 and prey[0].speed==.02
    for parameter in ('metabolic_cost','moving','initial'):
        assert parameter in c
    short=deepcopy(c);short['horizon']=16
    original=run.life(short,case,'A1'); higher=deepcopy(short);higher['metabolic_cost']=.02
    costly=run.life(higher,case,'A1');assert original['outcomes'][0]['R']>costly['outcomes'][0]['R']
    assert run.life(short,case,'C')==run.life(short,case,'C')
    assert run.make_case(c,0,c['engineering_domain'])!=case


def test_atomic_checkpoint_identity_integrity_incomplete_and_reuse(tmp_path):
    c=run.config();c['horizon']=8;case=run.make_case(c,0);record=run.life(c,case,'A1')
    expected={'case_id':case['case_id'],'condition':'A1','horizon':8,'input_identity':'one','schema':run.SCHEMA}
    path=tmp_path/'world.json.gz';payload={**expected,'complete':True,'record':record,'record_integrity':run.sha(record)}
    run.atomic(path,payload);assert run.validate(path,expected)==run.read(path)['record']
    assert not path.with_name(path.name+'.tmp').exists()
    with pytest.raises(RuntimeError,match='incompatible'):run.validate(path,{**expected,'input_identity':'two'})
    corrupt=deepcopy(payload);corrupt['record']['outcomes'][0]['R']+=1;run.atomic(path,corrupt)
    with pytest.raises(RuntimeError,match='integrity'):run.validate(path,expected)
    partial=deepcopy(payload);partial['record']['trace'].pop();partial['record_integrity']=run.sha(partial['record']);run.atomic(path,partial)
    with pytest.raises(RuntimeError,match='incomplete'):run.validate(path,expected)
    run.atomic(path,{**payload,'complete':False})
    with pytest.raises(RuntimeError,match='incompatible'):run.validate(path,expected)


def test_source_identity_covers_organism_and_manifest():
    # Checked after --prepare, and independently checks runtime selection rather than labels.
    hashes=run.source_hashes()
    assert 'v0_4/reference/instinct.py' in hashes and 'v0_4/reference/moving_prey.py' in hashes
    assert 'v0_4/seed_model/controller.py' in hashes and 'v0_4/seed_model/world.py' in hashes
    assert any(p.endswith('config.json') for p in hashes) and any(p.endswith('case_manifest.json') for p in hashes)
    c=run.config();m=run.manifest(c);other=deepcopy(c);other['metabolic_cost']+=.01
    assert run.identity(c,m)!=run.identity(other,m)


def test_runner_resume_preserves_completed_world_and_collection_rejects_shortfall(tmp_path,monkeypatch):
    c=run.config();c['horizon']=4; m=run.manifest(c)
    frozen={'input_identity':'engineering-test','executable_commit':'engineering-fixture'}
    monkeypatch.setattr(run,'verified_inputs',lambda:(c,m,frozen))
    monkeypatch.setattr(run,'root_for',lambda f:tmp_path)
    run.run(max_worlds=1)
    path=tmp_path/'checkpoints/000_A1.json.gz'; first=path.read_bytes()
    with pytest.raises(RuntimeError,match='missing completed world'):run.collect()
    run.run(max_worlds=1)
    assert path.read_bytes()==first and (tmp_path/'checkpoints/000_A2.json.gz').exists()
    # Seeding and records remain identical when new worlds resume after an interruption.
    saved=run.read(path)
    assert saved['record_integrity']==run.sha(run.life(c,m['cases'][0],'A1'))


def test_analysis_does_not_run_simulations_and_requires_complete_cohort(tmp_path,monkeypatch):
    from v0_4.experiments.exp_001_shared_world_pilot.corrected import analyze
    c=run.config(); m=run.manifest(c); frozen={'input_identity':'incomplete','executable_commit':'fixture'}
    monkeypatch.setattr(run,'verified_inputs',lambda:(c,m,frozen))
    monkeypatch.setattr(run,'root_for',lambda f:tmp_path)
    monkeypatch.setattr(run,'life',lambda *args:pytest.fail('analysis must not launch simulations'))
    with pytest.raises(RuntimeError,match='missing completed world'):analyze.analyze()
