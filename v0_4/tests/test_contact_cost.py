"""Engineering seeds and deterministic contact fixtures only; no evaluation tuning."""
from copy import deepcopy
from dataclasses import asdict,replace
import hashlib
from types import SimpleNamespace
import numpy as np
import pytest
from v0_4.experiments.exp_004_contact_cost import run,adapter,analyze
from v0_4.reference.geometry import World,Polygon,square
from v0_4.reference.pose import BodyPose
from v0_4.seed_model import world as base
from v0_4.seed_model.controller import choose_action,complete
from v0_4.reference.orientation import BodilyMotion


def engineering(horizon=8,cases=1):
    c=run.config();c.update(horizon=horizon,cases=cases,seed_domain=c['engineering_domain'])
    return c,run.prior.prior.make_case(c,0,c['engineering_domain'])


def setup_motion(polygons=(),poses=(BodyPose(2,2),BodyPose(8,8)),actions=((0,1),(0,0))):
    c,case=engineering();sc,state,*_=run.initial_world(c,case,'K0')
    sc=replace(sc,world=World(12,10,tuple(polygons)))
    state=replace(state,poses=poses)
    properties=tuple(adapter.Interaction(f'object-{j}',j,1/64,True) for j in range(len(polygons)))
    proposals={i:SimpleNamespace(effective=a) for i,a in enumerate(actions)}
    return sc,state,properties,proposals


def test_historical_bytes_configuration_pairing_and_independent_state():
    c,case=engineering();old=run.prior.config()
    for key in ('world','prey','initial','metabolic_cost','moving','body','memory','contact_substeps','added_obstacles','terminal_body'):
        assert c[key]==old[key]
    assert run.config()['cases']==32 and run.config()['horizon']==1024
    assert c['conditions']=={'K0':0,'K1':1/64}
    import subprocess
    for path,digest in run.prior.source_hashes().items():
        assert hashlib.sha256(subprocess.check_output(['git','show',f'7c9a134:{path}'],cwd=run.ROOT)).hexdigest()==digest,path
    a=run.initial_world(c,case,'K0');b=run.initial_world(c,case,'K1')
    assert a[1]==b[1] and a[1] is not b[1] and a[0]==b[0]
    assert all(x is not y and x.bit_generator.state==y.bit_generator.state for x,y in zip(a[3],b[3]))
    assert all(isinstance(x,int) for x in case['controller_seeds'])
    assert all(x.contact_cost==0 for x in a[-1])


@pytest.mark.parametrize('case_index',[0,1])
def test_zero_cost_exact_trace_state_rng_and_terminal_parity(case_index):
    c,case=engineering(horizon=256);case=run.prior.prior.make_case(c,case_index,c['engineering_domain'])
    r=run.life(c,case,'K0');sc,state,ctrls,rngs,alloc,_=run.prior.initial_world(c,case,'C_O2_U')
    for row in r['trace']:
        state,old=base.transition(state,sc,ctrls,rngs,alloc,True)
        for key,value in old.items():
            if key=='organisms':
                assert run.sha([{k:o[k] for k in value[i]} for i,o in enumerate(row[key])])==run.sha(value)
            else: assert run.sha(row[key])==run.sha(value)
    assert run.sha(r['final_signature'])==run.sha({'state':asdict(state),'organism_rngs':[g.bit_generator.state for g in rngs],'allocation_rng':alloc.bit_generator.state})


@pytest.mark.parametrize('kind',['translation','turn','miss','wall','pair','wall_object','multiple'])
def test_exact_solver_attribution_and_rollback_parity(kind):
    kwargs={};polygons=()
    if kind=='translation':polygons=(square((3,2),.15),)
    if kind=='turn':
        polygons=(square((2.1,2.45),.12),);kwargs['actions']=((np.pi/2,0),(0,0))
    if kind=='miss':polygons=(square((3,3),.15),)
    if kind in ('wall','wall_object'):
        kwargs.update(poses=(BodyPose(.6,2,np.pi),BodyPose(8,8)),actions=((0,1),(0,0)))
        if kind=='wall_object':polygons=(Polygon(((-.1,1.9),(0,1.9),(0,2.1),(-.1,2.1))),)
    if kind=='pair':kwargs.update(poses=(BodyPose(2,2),BodyPose(3.1,2,np.pi)),actions=((0,1),(0,1)))
    if kind=='multiple':polygons=(square((3,1.95),.15),square((3,2.05),.15))
    sc,state,props,proposals=setup_motion(polygons,**kwargs)
    turned,moved,contacts,events=adapter.resolve_motion(state,sc,proposals,props)
    assert (turned,moved,contacts)==base.resolve_motion(state,sc,proposals)
    hits=[e for e in events if e['object_ids']]
    if kind in ('translation','turn','wall_object','multiple'):
        assert hits and all(e['phase']==('turn' if kind=='turn' else 'translation') for e in hits)
    else: assert not hits
    if kind=='miss':assert not events
    if kind=='wall':assert any(e['wall'] for e in events)
    if kind=='pair':assert any(e['pair'] for e in events)
    if kind=='wall_object':assert any(e['wall'] and e['object_ids'] for e in events)
    if kind=='multiple':assert any(len(e['object_ids'])==2 for e in events)
    for e in hits:
        assert all(adapter.overlaps(sc.body.polygon(BodyPose(*e['candidate'])),sc.world.objects[int(k.split('-')[-1])]) for k in e['object_ids'])
    reversed_state=replace(state,poses=state.poses[::-1],controllers=state.controllers[::-1])
    r=adapter.resolve_motion(reversed_state,sc,{1-i:p for i,p in proposals.items()},props)
    assert r[0]==turned[::-1] and r[1]==moved[::-1]
    assert sorted((3-e['role'],e['phase'],e['substep'],e['object_ids'],e['wall'],e['pair']) for e in r[-1])==sorted((e['role'],e['phase'],e['substep'],e['object_ids'],e['wall'],e['pair']) for e in events)


def test_episode_persistence_rearm_death_multiple_and_full_polygon_separation():
    sc,state,props,_=setup_motion((square((3,2),.15),square((3,2),.15)))
    env=adapter.new_environment(2,props);hits=[{'role':1,'object_ids':['object-0','object-1']}]*64
    env,starts,requests=adapter.start_episodes(env,hits,props,1)
    assert len(starts)==2 and sum(e['requested_cost'] for e in requests[0])==1/32
    still,starts,_=adapter.start_episodes(env,hits,props,2);assert not starts and still==env
    # Center distance exceeds .1, but full-body separation is only .025.
    near=(BodyPose(2.4,2),BodyPose(8,8));assert adapter.separation(sc.body.polygon(near[0]),sc.world.objects[0])==pytest.approx(.025)
    still,ends,_=adapter.finish_episodes(env,near,[False,False],sc,props,2,.1);assert not ends and still==env
    released,ends,_=adapter.finish_episodes(env,state.poses,[False,False],sc,props,3,.1)
    assert len(ends)==2 and all(e['ending']=='release' for e in ends)
    reentered,starts,_=adapter.start_episodes(released,hits,props,4);assert all(e['sequence']==2 for e in starts)
    _,ends,_=adapter.finish_episodes(reentered,state.poses,[True,False],sc,props,4,.1)
    assert all(e['ending']=='death' for e in ends)


@pytest.mark.parametrize('energy,contact,food',[(.01,.03,0),(.001,.03,.25),(.99,.015625,.5),(.75,0,0)])
def test_clipped_debit_and_single_net_consequence_update(energy,contact,food):
    c,case=engineering();_,state,controllers,rngs,_,_=run.initial_world(c,case,'K0')
    own=replace(state.controllers[0],energy=energy);proposal=choose_action(own,(np.full(77,20.),)*2,controllers[0],rngs[0])
    calls=[]
    class Spy:
        def complete(self,*args,**kwargs):calls.append(kwargs);return controllers[0].complete(*args,**kwargs)
    after,d=complete(own,proposal,Spy(),BodilyMotion(0,0,0),food,c['metabolic_cost']+contact)
    ledger=adapter.ledger(energy,c['metabolic_cost'],contact,food)
    assert len(calls)==1 and calls[0]['energy_after']==after.energy
    assert set(calls[0])=={'selected_key','mode','energy_before','energy_after'}
    assert after.energy==pytest.approx(energy+ledger['food_absorbed']-ledger['metabolic_applied']-ledger['contact_applied'])
    assert 'object_applied' not in ledger and d['absorbed_energy']==ledger['food_absorbed']
    assert after.terminal==(after.energy<=0)


def test_controller_boundary_actual_adapter_and_no_visibility_charge(monkeypatch):
    c,case=engineering(3);sc,state,ctrls,rngs,alloc,props=run.initial_world(c,case,'K1')
    calls=[];updates=[]
    def decide(s,rays,controller,rng):
        assert not hasattr(s,'latches') and len(rays)==2 and all(isinstance(x,np.ndarray) for x in rays)
        calls.append(s.completed);return choose_action(s,rays,controller,rng)
    def consequence(s,p,controller,motion,offered,metabolic_cost):
        updates.append(s.completed);return complete(s,p,controller,motion,offered,metabolic_cost)
    monkeypatch.setattr(adapter,'choose_action',decide);monkeypatch.setattr(adapter,'complete',consequence)
    env=adapter.new_environment(2,props)
    state,env,row=adapter.transition(state,sc,ctrls,rngs,alloc,env,props,.1)
    assert calls==[0,0] and updates==[0,0] and not row['episode_starts']
    assert all(o['ledger']['contact_applied']==0 for o in row['organisms'])
    # Terminal bodies never decide, charge or feed, and their RNGs do not advance.
    state=replace(state,controllers=tuple(replace(s,energy=0,terminal=True) for s in state.controllers))
    rng_before=[deepcopy(g.bit_generator.state) for g in rngs]
    state,env,row=adapter.transition(state,sc,ctrls,rngs,alloc,env,props,.1)
    assert calls==[0,0] and all(o['energy']==0 and o['ledger']['metabolic_requested']==0 for o in row['organisms'])
    assert rng_before==[g.bit_generator.state for g in rngs]


def test_actual_contact_debit_with_food_clipping_and_persistent_latch(monkeypatch):
    c,case=engineering();sc,state,ctrls,rngs,alloc,_=run.initial_world(c,case,'K1')
    sc=replace(sc,world=World(12,10,(square((3,2),.15),)),moving=False)
    props=(adapter.Interaction('fixture-solid',0,1/64,True),)
    state=replace(state,poses=(BodyPose(2.4,2),BodyPose(8,8)),
        controllers=(replace(state.controllers[0],energy=.005),state.controllers[1]),
        prey=(replace(state.prey[0],center=(2.89,2),radius=.01,phase=0,speed=0),))
    def forced(s,rays,controller,rng):
        # Deterministic motion fixture only; the actual consequence path is unchanged.
        p=choose_action(s,rays,controller,rng)
        return replace(p,issued=(0,.2),effective=(0,.2))
    monkeypatch.setattr(adapter,'choose_action',forced)
    env=adapter.new_environment(2,props)
    state,env,row=adapter.transition(state,sc,ctrls,rngs,alloc,env,props,.1)
    own=row['organisms'][0]
    assert len(row['episode_starts'])==1 and own['fed_ids']==['prey-0']
    assert own['ledger']['contact_requested']==1/64
    assert own['ledger']['contact_applied']==pytest.approx(.005-1/256)
    assert own['energy']==.25 and not own['terminal']
    assert own['memory_update'] is None or own['memory_update']['reward']>0
    assert env['latches'][0]['fixture-solid'] is not None
    state,env,row=adapter.transition(state,sc,ctrls,rngs,alloc,env,props,.1)
    assert row['solver_events'] and not row['episode_starts']
    assert row['organisms'][0]['ledger']['contact_requested']==0


def test_static_and_pair_blockers_can_cooccur():
    # A boundary-straddling fixture surface and a following companion collide in
    # the same inherited substep. The surface is not an evaluation geometry change.
    surface=Polygon(((-.1,1.8),(0,1.8),(0,2.2),(-.1,2.2)))
    sc,state,props,proposals=setup_motion((surface,),
        poses=(BodyPose(.51,2,np.pi),BodyPose(1.52,2,np.pi)),actions=((0,1),(0,2)))
    a=adapter.resolve_motion(state,sc,proposals,props)
    assert a[:3]==base.resolve_motion(state,sc,proposals)
    assert any(e['object_ids'] and e['wall'] and e['pair'] for e in a[-1])


def test_bootstrap_exposure_and_followup_arithmetic():
    c,_=engineering();estimate=analyze.bootstrap([.125]*32,c['analysis'])
    assert estimate['mean']==.125 and estimate['ci95']==[.125,.125]
    ep={'episode_id':'1/object-0/1','role':1,'object_id':'object-0','start':1,'sequence':1,'requested_cost':0}
    rows=[{'step':i,'episode_starts':[ep] if i==1 else [],'episode_ends':[], 'solver_events':[],
           'organisms':[{'authority':'proposal' if i<=2 else 'terminal','fed_ids':['prey-0'] if i==2 else []},{'authority':'proposal','fed_ids':[]}]} for i in range(1,5)]
    r={'trace':rows,'horizon':4};w=analyze.window(r,4)
    assert w['active_transitions']==6 and w['captures']==1 and w['episode_rate_per100']==pytest.approx(100/6)
    assert analyze.episodes(r)[0]['followup32']=='horizon_censored'
    rows[2]['episode_ends']=[{**ep,'end':3,'ending':'death'}]
    assert analyze.episodes(r)[0]['followup32']=='died_before_release'
    rows[2]['episode_ends'][0]['ending']='release'
    assert analyze.episodes(r)[0]['followup32']=='released'


def test_atomic_resume_ordering_latches_integrity_and_missing_analysis(tmp_path,monkeypatch):
    c,case=engineering(3);m=run.manifest(c);f={'input_identity':'engineering','executable_commit':'fixture'}
    monkeypatch.setattr(run,'verified_inputs',lambda:(c,m,f));monkeypatch.setattr(run,'root_for',lambda _:tmp_path)
    run.run(max_worlds=1,workers=1);p=tmp_path/'checkpoints/000_K0.json.gz';original=p.read_bytes()
    with pytest.raises(RuntimeError,match='missing'):run.collection()
    run.run(workers=2);assert p.read_bytes()==original
    worlds=list(run.bundles())[0][1]
    for arm in ('K1','K0'):assert run.sha(worlds[arm])==run.sha(run.life(c,case,arm))
    req=run.required(c,m,f,case,'K0')
    with pytest.raises(RuntimeError,match='incompatible'):run.validate(p,{**req,'schema':5},c,case)
    payload=run.read(p);payload['record']['final_environment']['counts'][0]['obstacle-0']=99
    payload['record_integrity']=run.sha(payload['record']);run.atomic(p,payload)
    with pytest.raises(RuntimeError,match='final episode'):run.validate(p,req,c,case)
    monkeypatch.setattr(run,'life',lambda *args:pytest.fail('must not simulate missing worlds'))
    monkeypatch.setattr(run,'root_for',lambda _:tmp_path/'missing')
    with pytest.raises(RuntimeError,match='missing'):analyze.analyze()


def test_complete_checkpoint_with_terminal_zero_numeric_types(tmp_path):
    c,case=engineering(256);c['initial']['energy']=1/256
    m=run.manifest(c);f={'input_identity':'terminal-engineering','executable_commit':'fixture'}
    for arm in ('K0','K1'):
        r=run.life(c,case,arm);req=run.required(c,m,f,case,arm);path=tmp_path/(arm+'.json.gz')
        assert all(o['terminal_step']==1 for o in r['outcomes'])
        run.atomic(path,{**req,'complete':True,'record_integrity':run.sha(r),'record':r})
        assert run.validate(path,req,c,case)['final_environment']==r['final_environment']
        payload=run.read(path);payload['record']['trace'][1]['organisms'][0]['ledger']['contact_applied']=.001
        payload['record']['outcomes']=run.outcomes(c,payload['record']['trace'])
        payload['record_integrity']=run.sha(payload['record']);run.atomic(path,payload)
        with pytest.raises(RuntimeError,match='ledger mismatch'):run.validate(path,req,c,case)


def contact_checkpoint_case():
    c = run.config()
    c['horizon'] = 128
    return c, run.prior.prior.make_case(c, 0, c['engineering_domain'])


def test_archived_contact_fixture_preserves_behavior():
    """Compare the historical run without treating it as a local resume file."""
    path = run.HERE / 'engineering_smoke/000_K1.json.gz'
    assert hashlib.sha256(path.read_bytes()).hexdigest() == (
        '0672391361affd8db1c36f70d3cca9956921648a24bec74f1dcdbde4265e6099'
    )
    old = run.read(path)
    config, case = contact_checkpoint_case()
    new = run.life(config, case, 'K1')
    assert len(new['trace']) == len(old['trace']) == 128
    for current, archived in zip(new['trace'], old['trace']):
        for field in ('step', 'solver_events', 'episode_starts', 'environment'):
            assert run.sha(current[field]) == run.sha(archived[field])
        # Only continuous, derived measurements may vary between math libraries.
        # Release decisions, counters, poses, actions and energy must agree exactly.
        for row in (current, archived):
            assert len(row['organisms']) == 2
        for own, ref in zip(current['organisms'], archived['organisms']):
            for key in ('pose', 'mode', 'authority', 'issued', 'effective', 'ledger',
                        'fed_ids', 'terminal', 'energy', 'contact_requests'):
                assert run.sha(own[key]) == run.sha(ref[key])
        assert len(current['episode_ends']) == len(archived['episode_ends'])
        for end, ref in zip(current['episode_ends'], archived['episode_ends']):
            assert end['separation'] == pytest.approx(ref['separation'], abs=1e-14, rel=0)
            assert {**end, 'separation': ref['separation']} == ref
        for gaps, ref in zip(current['polygon_separations'], archived['polygon_separations'], strict=True):
            assert gaps == pytest.approx(ref, abs=1e-14, rel=0)
    for field in ('outcomes', 'final_environment', 'geometry_hash'):
        assert run.sha(new[field]) == run.sha(old[field])
    for field in ('organism_rngs', 'allocation_rng'):
        assert run.sha(new['final_signature'][field]) == run.sha(old['final_signature'][field])


def test_actual_cost_episode_checkpoint_reuse_and_latch_corruption(tmp_path):
    # Resume validation requires exact hashes from the same numerical runtime.
    c, case = contact_checkpoint_case()
    r = run.life(c, case, 'K1')
    assert sum(len(row['episode_starts']) for row in r['trace'])>0
    m=run.manifest(c);f={'input_identity':'cost-engineering','executable_commit':'fixture'}
    req=run.required(c,m,f,case,'K1');path=tmp_path/'cost.json.gz'
    run.atomic(path,{**req,'complete':True,'record_integrity':run.sha(r),'record':r})
    original=path.read_bytes();run.validate(path,req,c,case);run.validate(path,req,c,case)
    assert path.read_bytes()==original
    payload=run.read(path)
    row=next(row for row in payload['record']['trace'] if row['episode_starts'])
    row['environment']['counts'][0]['obstacle-0']+=1
    payload['record_integrity']=run.sha(payload['record']);run.atomic(path,payload)
    with pytest.raises(RuntimeError,match='latch/release'):run.validate(path,req,c,case)
