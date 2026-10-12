"""Engineering-only fixtures for exact scene extension and passive instrumentation."""
from copy import deepcopy
from dataclasses import replace
import hashlib
import math
import subprocess
import numpy as np
import pytest
from v0_4.experiments.exp_003_food_value_obstacles import run,observer,analyze,render
from v0_4.reference.geometry import World,Polygon
from v0_4.reference.pose import BodyPose
from v0_4.reference.moving_prey import orbit_clearance
from v0_4.seed_model.embodiment import valid_pose,overlaps,sample
from v0_4.seed_model.controller import choose_action,complete
from v0_4.reference.orientation import BodilyMotion


def fixture(horizon=4,cases=1):
    c=run.config(); c.update(horizon=horizon,cases=cases,seed_domain=c['engineering_domain'])
    return c,run.prior.make_case(c,0,c['engineering_domain'])


def test_frozen_sources_and_configuration_continuity():
    for path,digest in run.prior.source_hashes().items():
        data=subprocess.check_output(['git','show',f'5ea416a:{path}'],cwd=run.ROOT)
        assert hashlib.sha256(data).hexdigest()==digest,path
    c=run.config(); old=run.prior.config()
    for key in ('world','body','memory','initial','metabolic_cost','moving','contact_substeps','prey','horizon','terminal_body'):
        assert c[key]==old[key]
    assert c['root_seed']==202610120403 and len(run.cells(c))==12


def test_exact_octagons_reflection_yield_swaps_and_prey_clearance():
    c,case=fixture(); case['reflection']=False
    sc,prey,objects=run.scene(c,case,'B_O2_H0')
    assert len(sc.world.objects)==3 and [p.energy_yield for p in prey]==[.4375,.0625]
    for center,polygon in zip(c['added_obstacles']['centers'],sc.world.objects[1:]):
        expected=tuple((center[0]+.1*math.cos(k*math.pi/4),center[1]+.1*math.sin(k*math.pi/4)) for k in range(8))
        assert polygon.vertices==expected and all(0<x<12 and 0<y<10 for x,y in expected)
        assert not overlaps(polygon,sc.world.objects[0])
    assert not overlaps(sc.world.objects[1],sc.world.objects[2])
    reflected,ref_prey,_=run.scene(c,{**case,'reflection':True},'C_O2_H1')
    assert [p.energy_yield for p in ref_prey]==[.0625,.4375]
    for p,q in zip(sc.world.objects[1:],reflected.world.objects[1:]):
        assert q.vertices==tuple((x,10-y) for x,y in p.vertices)
    for configuration,items in ((sc,prey),(reflected,ref_prey)):
        for item in items:
            assert orbit_clearance(item,configuration.world,samples=4096)-item.radius*math.pi/4096 > 0
        assert all(valid_pose(configuration.world,BodyPose(*p),configuration.body) for p in run.prior.make_case(c,0)['poses'])
    assert run.scene(c,case,'C_O0_U')[0].world==run.prior.scene(c,case)[0].world


def test_traversable_routes_for_full_body():
    c,case=fixture(); sc,_,_=run.scene(c,{**case,'reflection':False},'B_O2_U')
    routes=[((2,5),(2,2)),((2,2),(10,2)),((10,2),(10,8)),((10,8),(2,8)),
            ((5,2),(5,3.5)),((6,8),(6,6.5))]
    for a,b in routes:
        heading=math.atan2(b[1]-a[1],b[0]-a[0])
        for q in np.linspace(0,1,100):
            assert valid_pose(sc.world,BodyPose(a[0]+q*(b[0]-a[0]),a[1]+q*(b[1]-a[1]),heading),sc.body)


def test_sensor_contribution_occlusion_and_due_prey_timing():
    c,case=fixture(); sc,state,ctrls,rngs,alloc,objects=run.initial_world(c,case,'B_O2_U')
    obstacle=sc.world.objects[1]; pose=BodyPose(2,3.5)
    with_object=sample(World(12,10,(obstacle,)),pose,sc.body); without=sample(World(12,10),pose,sc.body)
    assert sum(int((a+1e-9<b).sum()) for a,b in zip(with_object,without))>0
    wall=Polygon(((2.8,2),(2.9,2),(2.9,5),(2.8,5)))
    hidden=sample(World(12,10,(wall,obstacle)),pose,sc.body); baseline=sample(World(12,10,(wall,)),pose,sc.body)
    assert all(np.array_equal(a,b) for a,b in zip(hidden,baseline))
    prey=tuple(replace(p,available=False,reappears_at_step=0 if i==0 else 9) for i,p in enumerate(state.prey))
    state=replace(state,prey=prey)
    after,row=run.simulator.transition(state,sc,ctrls,rngs,alloc,False); row['ordinary_modes']=[o['mode'] for o in row['organisms']]
    ds=observer.diagnostics(state,sc,False,row,objects,c['analysis'])
    assert all(any(e['id']=='prey-0' for e in d['targets']) and not any(e['id']=='prey-1' for e in d['targets']) for d in ds)


@pytest.mark.parametrize('visibility',['B','C'])
def test_unchanged_U_O0_full_trace_state_and_rng(visibility):
    c,case=fixture(horizon=128)
    record=run.life(c,case,f'{visibility}_O0_U',include_signature=True)
    old=run.prior.life(c,case,visibility)
    assert [{k:v for k,v in row.items() if k not in ('ordinary_modes','object_diagnostics')} for row in record['trace']]==old['trace']
    sc,state,ctrls,rngs,alloc,_=run.prior.initial_world(c,case,visibility)
    for _ in range(128): state,_=run.simulator.transition(state,sc,ctrls,rngs,alloc,visibility=='C')
    from dataclasses import asdict
    assert record['signature']=={'state':asdict(state),'organism_rngs':[g.bit_generator.state for g in rngs],'allocation_rng':alloc.bit_generator.state}


def test_neutrality_yields_solid_objects_and_passive_replay():
    c,case=fixture(horizon=16)
    enabled=run.life(c,case,'C_O2_H1',include_signature=True)
    disabled=run.life(c,case,'C_O2_H1',False,include_signature=True)
    assert enabled['signature']==disabled['signature'] and enabled['outcomes']==disabled['outcomes']
    assert [{k:v for k,v in row.items() if k!='object_diagnostics'} for row in enabled['trace']]==disabled['trace']
    assert all(set(o['fed_ids'])<= {'prey-0','prey-1'} for row in enabled['trace'] for o in row['organisms'])
    passive=render.replay(c,case,'C_O2_H1',enabled)
    assert passive['diagnostics']==[row['object_diagnostics'] for row in enabled['trace']]
    assert passive['geometry_hash']==enabled['geometry_hash']


def test_capping_and_transition_credit_not_fictitious_source_absorption():
    c,case=fixture(); _,state,ctrls,rngs,_,_=run.initial_world(c,case,'B_O0_H0')
    own=replace(state.controllers[0],energy=.99)
    proposal=choose_action(own,(np.full(77,20.),)*2,ctrls[0],rngs[0])
    after,d=complete(own,proposal,ctrls[0],BodilyMotion(0,0,0),.5,1/256)
    assert after.energy==1 and d['absorbed_energy']==pytest.approx(1-(.99-1/256))
    assert .5-d['absorbed_energy']>0 and 'source_absorbed_energy' not in d


def test_stationary_and_moving_target_projection_and_visit_hysteresis():
    pose=BodyPose(0,0)
    assert observer.motion(pose,[0,0,0],[1,0],.2,1)['projected_displacement'] is None
    assert observer.motion(pose,[.2,0,0],[1,0],.2,1)['response']=='approach_directed'
    assert observer.motion(pose,[-.2,0,0],[1,0],.2,1)['response']=='retreat_directed'
    c,case=fixture();sc,_,objects=run.scene(c,{**case,'reflection':False},'B_O2_U')
    visits=observer.Visits((BodyPose(2.5,3.5),BodyPose(10,5)),objects,sc,c['analysis'])
    assert visits.records[0]['initially_inside']
    for step,x in enumerate((2.2,2.1,2.5),1):
        row={'step':step,'organisms':[{'pose':[x,3.5,0],'terminal':False},{'pose':[10,5,0],'terminal':False}],
             'object_diagnostics':[{'targets':[]},{'targets':[]}]}
        visits.update(row)
    assert visits.records[0]['end']==2 and visits.records[-1]['repeated_visit'] and not visits.records[-1]['initially_inside']


def test_pairing_integer_seeds_reserve_bootstrap_and_null_allocation():
    c,case=fixture(); states=[]
    for cell in run.cells(c):
        sc,state,ctrls,rngs,alloc,objects=run.initial_world(c,case,cell); states.append(state)
        assert [g.bit_generator.state for g in rngs]==[np.random.default_rng(seed).bit_generator.state for seed in case['controller_seeds']]
    assert all(state.poses==states[0].poses and state.controllers==states[0].controllers for state in states)
    assert all(isinstance(seed,int) for seed in case['controller_seeds'])
    values={cell:({'U':.2,'H0':.4,'H1':.6}[cell.split('_')[-1]]) for cell in run.cells(c)}
    assert analyze.reserve_contrasts(values)['D']==pytest.approx(.3)
    indices=analyze.bootstrap_indices(64,c['analysis']); assert indices.shape==(20000,64)
    assert analyze.estimate([.3]*64,indices)['ci95']==pytest.approx([.3,.3])
    record={'trace':[{'organisms':[{'fed_ids':[],'offered_energy':0,'absorbed_energy':0,'authority':'proposal'}]*2}]}
    assert analyze.allocation(record,128)['role_shares']==[None,None]


def test_single_multiple_opportunity_denominators_and_empty_diagnostics():
    def target(bins):
        return {'kind':'prey','affected_bins':bins,'projected_displacement':None,'response':'stationary','nearby_blocked_motion':False}
    record={'trace':[{'object_diagnostics':[{'eligible':True,'contributing_targets':n,'targets':[target(2),target(2 if n==2 else 0)]}]} for n in (1,2)]}
    summary=analyze.responses(record,128)
    assert summary['prey/single']['eligible_object_opportunities']==2
    assert summary['prey/single']['contributing_object_observations']==1
    assert summary['prey/multiple']['contributing_object_observations']==2
    assert summary['obstacle/all']['contribution_fraction'] is None


def test_dynamic_checkpoint_resume_corruption_and_analysis_no_simulation(tmp_path,monkeypatch):
    c,case=fixture(); m=run.manifest(c); frozen={'input_identity':'engineering','executable_commit':'fixture'}
    monkeypatch.setattr(run,'verified_inputs',lambda:(c,m,frozen));monkeypatch.setattr(run,'root_for',lambda f:tmp_path)
    run.run(max_worlds=1,workers=1); path=tmp_path/'checkpoints/000_B_O0_U.json.gz'; first=path.read_bytes()
    with pytest.raises(RuntimeError,match='missing'):run.collection()
    run.run(workers=2); assert path.read_bytes()==first
    assert sum(len(worlds) for _,worlds in run.bundles())==12
    expected=run.required(c,m,frozen,case,'B_O0_U')
    with pytest.raises(RuntimeError,match='incompatible'):run.validate(path,{**expected,'schema':4},c)
    payload=run.read(path);payload['record']['geometry']['objects'][0]['center'][0]+=1
    payload['record_integrity']=run.sha(payload['record']);run.atomic(path,payload)
    with pytest.raises(RuntimeError,match='geometry integrity'):run.validate(path,expected,c)
    monkeypatch.setattr(run,'life',lambda *args:pytest.fail('analysis cannot launch missing simulations'))
    missing_root=tmp_path/'missing';monkeypatch.setattr(run,'root_for',lambda f:missing_root)
    with pytest.raises(RuntimeError,match='missing'):analyze.analyze()
