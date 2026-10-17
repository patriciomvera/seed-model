"""Engineering-only sensory/key, inheritance and executable-checkpoint tests."""
from copy import deepcopy
from dataclasses import replace,asdict
import hashlib
import subprocess
import numpy as np
import pytest
from v0_4.experiments.exp_005_color_association import run,sensor,controller,adapter
from v0_4.reference.geometry import World,square
from v0_4.reference.pose import BodyPose
from v0_4.seed_model.embodiment import Body,sample
from v0_4.reference import associative_memory as am
from v0_4.reference.instinct import new_state,read_local_field,eye_bearings


def fixture(horizon=5):
    c=run.config();c.update(horizon=horizon,cases=2,seed_domain=c['engineering_domain'])
    return c,{**run.prior.prior.prior.make_case(c,0,c['engineering_domain']),'food_hue':'green'}


def profiles():
    rays=[]
    for axis in (np.pi/6,-np.pi/6):
        bearings=eye_bearings(77,axis);ray=np.full(77,20.)
        ray[(bearings>-.6)&(bearings<-.4)]=3;ray[(bearings>.4)&(bearings<.6)]=4;rays.append(ray)
    return tuple(rays)


def test_frozen_history_and_exact_fixed_configuration():
    c=run.config();old=run.prior.config()
    for key in ('world','prey','body','initial','metabolic_cost','moving','contact_substeps','added_obstacles','release_distance_body_lengths'):
        assert c[key]==old[key]
    for key,value in old['memory'].items():
        if key!='representation':assert c['memory'][key]==value
    assert c['contact_cost']==1/64 and c['cases']==32 and c['horizon']==1024
    for path,digest in run.prior.source_hashes().items():
        assert hashlib.sha256(subprocess.check_output(['git','show',f'f0342e3:{path}'],cwd=run.ROOT)).hexdigest()==digest


@pytest.mark.parametrize('reflection',[False,True])
def test_exact_depths_occlusion_color_inversion_and_support(reflection):
    c,case=fixture();case['reflection']=reflection
    sc,state,_,_,_,_=run.initial_world(c,case,'C+')
    for i in (0,1):
        depth,color,prov=sensor.observe(state,sc,i,run.appearance(c,case))
        expected=run.prior.adapter.base.observe(state,sc,i,True)
        assert all(np.array_equal(a,b) for a,b in zip(depth,expected))
        rev=sensor.observe(state,sc,i,run.appearance(c,{**case,'food_hue':'red'}))
        assert all(np.array_equal(a,-b) for a,b in zip(color,rev[1]))
        assert prov==rev[2]
    body=Body();pose=BodyPose(2,3.5);near=square((3,3.5),.3);far=square((5,3.5),.3)
    world=World(12,10,(near,far));properties=[sensor.Reflectance(),sensor.Reflectance((1,0,0)),sensor.Reflectance((0,1,0))]
    a=sensor.sample(world,pose,body,properties)
    properties[-1]=sensor.Reflectance((1,0,0));b=sensor.sample(world,pose,body,properties)
    assert all(np.array_equal(x,y) for x,y in zip(a[1],b[1]))
    assert all(np.array_equal(x,y) for x,y in zip(a[0],sample(world,pose,body)))
    properties=[sensor.Reflectance(),sensor.Reflectance((0,1,0))]
    depths,contrasts,origins=sensor.sample(World(12,10,(square((3.1,3.5),.01),)),pose,body,properties)
    assert any((x==-1).any() for x in contrasts)
    assert all(np.array_equal(x,np.where(z==1,-1.,0.)) for x,z in zip(contrasts,origins))


def test_neutral_no_hit_ties_and_winning_segment_order():
    body=Body(max_range=.01);world=World(12,10);r=sensor.sample(world,BodyPose(6,5),body,[sensor.Reflectance((1,0,0))])
    assert all((x==0).all() for x in r[1]) and all((x==-1).all() for x in r[2])
    body=Body();p=square((3,3.5),.2);world=World(12,10,(p,p));red=sensor.Reflectance((1,0,0));green=sensor.Reflectance((0,1,0))
    a=sensor.sample(world,BodyPose(2,3.5),body,[sensor.Reflectance(),red,green])
    b=sensor.sample(world,BodyPose(2,3.5),body,[sensor.Reflectance(),green,red])
    assert all(np.array_equal(x,-y) for x,y in zip(a[1],b[1]))
    assert all(not (x==2).any() for x in a[2])
    with pytest.raises(ValueError):sensor.Reflectance((2,0,0))
    assert sensor.Reflectance((0,0,0)).contrast==0


def test_mixed_summary_thresholds_and_state_rejection():
    rays=profiles();segments=[s for s in read_local_field(rays)[2] if s.is_compact];assert len(segments)>=2
    seg=segments[0]
    for value,bin_ in [(-1,-1),(-1/3,0),(0,0),(1/3,0),(1,1)]:
        assert controller.chroma_summary(np.full(154,value),seg)==(value,bin_)
    ordered=np.zeros(154);ordered[seg.start_index:seg.end_index+1]=np.linspace(-1,1,seg.end_index-seg.start_index+1)
    assert controller.chroma_summary(ordered,seg)[1]==0
    c,_=fixture();cfg=controller.ChromaConfig(**c['memory'])
    with pytest.raises(ValueError):controller.validate(am.AssociativeMemoryState(representation='candidate_local_v1'),cfg)
    with pytest.raises(ValueError):controller.validate(am.AssociativeMemoryState(entries=(am.AssociationEntry((0,)*6,0,0),),representation=controller.REPRESENTATION),cfg)


def test_neutral_initial_scores_no_color_preference_and_disabled_freezing():
    c,_=fixture();cfg=controller.ChromaConfig(**c['memory']);ctrl=controller.ChromaController(cfg);rays=profiles()
    decisions=[ctrl.decide(ray_profiles=rays,contrasts=(np.full(77,v),)*2,energy=.75,instinct_state=new_state(),rng=np.random.default_rng(7)) for v in (-1,0,1)]
    assert len({d.decision.action for d in decisions})==1
    assert all(x.score==0 for d in decisions for x in d.candidate_scores)
    d=decisions[-1];state,_=ctrl.complete(d.memory_state,selected_key=d.selected_key,mode='approach',energy_before=.5,energy_after=.75)
    assert any(e.value>0 for e in state.entries)
    off=controller.ChromaController(cfg,False);nextd=off.decide(ray_profiles=rays,contrasts=(np.ones(77),)*2,energy=.75,instinct_state=new_state(),rng=np.random.default_rng(7),memory_state=state)
    assert all(x.score==0 for x in nextd.candidate_scores) and nextd.retrieval_hits==0
    assert off.complete(state,selected_key=d.selected_key,mode='approach',energy_before=.75,energy_after=.1)==(state,None)


def test_negative_credit_retrieval_ranking_and_once_per_transition_update():
    c,_=fixture();cfg=controller.ChromaConfig(**c['memory']);ctrl=controller.ChromaController(cfg);rays=profiles();contrast=(np.ones(77),)*2
    d=ctrl.decide(ray_profiles=rays,contrasts=contrast,energy=.75,instinct_state=new_state(),rng=np.random.default_rng(7))
    state,credit=ctrl.complete(d.memory_state,selected_key=d.selected_key,mode='approach',energy_before=.75,energy_after=.75-1/256-1/64)
    assert credit.reward==-(1/256+1/64) and state.completed_transitions==1
    assert state.entries[0].key[-1]==1 and state.entries[0].value<0
    later=ctrl.decide(ray_profiles=rays,contrasts=contrast,energy=.75,instinct_state=new_state(),rng=np.random.default_rng(7),memory_state=state)
    assert later.retrieval_hits>0 and any(d['score']<0 for d in later.chroma_candidates)
    assert later.ranking_changed
    expired=replace(state,completed_transitions=14)
    missing=ctrl.decide(ray_profiles=rays,contrasts=contrast,energy=.75,instinct_state=new_state(),rng=np.random.default_rng(7),memory_state=expired)
    assert missing.retrieval_hits==0 and all(x.score==0 for x in missing.candidate_scores)


def test_manifest_balance_pairing_and_disjoint_mapping_stream():
    c=run.config();m=run.manifest(c)
    assert sum(x['food_hue']=='green' for x in m['cases'])==16
    case=m['cases'][0];worlds=[run.initial_world(c,case,a) for a in c['conditions']]
    assert all(w[1].poses==worlds[0][1].poses for w in worlds)
    assert all(w[1] is not worlds[0][1] for w in worlds[1:])
    assert all([g.bit_generator.state for g in w[3]]==[g.bit_generator.state for g in worlds[0][3]] for w in worlds)
    other=deepcopy(c);other['mapping_domain']+='-fixture';n=run.manifest(other)
    assert [{k:v for k,v in x.items() if k!='food_hue'} for x in m['cases']]==[{k:v for k,v in x.items() if k!='food_hue'} for x in n['cases']]


def test_ablated_and_disabled_interfaces_have_no_hidden_mapping_input():
    c,case=fixture(8)
    assert set(controller.LocalView.__dataclass_fields__)=={'controller','contrasts'}
    for arm in ('G+','C0'):
        a=run.life(c,case,arm);b=run.life(c,{**case,'food_hue':'red'},arm)
        assert run.sha(a['final_signature'])==run.sha(b['final_signature'])
        if arm=='G+':
            assert all(x['chroma_bin']==0 for r in a['trace'] for o in r['organisms'] for x in o['chromatic_decision']['candidates'])


def test_terminal_checkpoint_and_episode_energy_validation(tmp_path):
    c,case=fixture(8);c['initial']['energy']=1/256;m=run.manifest(c);f={'input_identity':'engineering','executable_commit':'fixture'}
    for arm in c['conditions']:
        r=run.life(c,case,arm);req=run.required(c,m,f,case,arm);path=tmp_path/(arm+'.json.gz')
        run.atomic(path,{**req,'complete':True,'record_integrity':run.sha(r),'record':r});run.validate(path,req,c,case)
        assert all(o['terminal_step']==1 for o in r['outcomes'])
        payload=run.read(path);payload['record']['trace'][0]['organisms'][0]['representation']='candidate_local_v1'
        payload['record_integrity']=run.sha(payload['record']);run.atomic(path,payload)
        with pytest.raises(RuntimeError,match='representation'):run.validate(path,req,c,case)


def test_resume_worker_order_corruption_and_missing_collection(tmp_path,monkeypatch):
    c,case=fixture(3);m=run.manifest(c);f={'input_identity':'engineering','executable_commit':'fixture'}
    monkeypatch.setattr(run,'verified_inputs',lambda:(c,m,f));monkeypatch.setattr(run,'root_for',lambda _:tmp_path)
    run.run(max_worlds=1,workers=1);p=tmp_path/'checkpoints/000_G+.json.gz';original=p.read_bytes()
    with pytest.raises(RuntimeError,match='missing'):run.collection()
    run.run(workers=2);assert p.read_bytes()==original
    assert sum(len(w) for _,w in run.bundles())==6
    for case,worlds in run.bundles():
        for arm,r in worlds.items():assert run.sha(r)==run.sha(run.life(c,case,arm))
    payload=run.read(p);payload['record']['trace'][0]['organisms'][0]['sensory']['contrasts'][0][0]=1
    payload['record_integrity']=run.sha(payload['record']);run.atomic(p,payload)
    with pytest.raises(RuntimeError,match='ablation'):run.validate(p,run.required(c,m,f,m['cases'][0],'G+'),c,m['cases'][0])
    from v0_4.experiments.exp_005_color_association import analyze,render
    monkeypatch.setattr(run,'root_for',lambda _:tmp_path/'missing')
    monkeypatch.setattr(run,'life',lambda *args:pytest.fail('analysis/rendering cannot simulate missing worlds'))
    with pytest.raises(RuntimeError,match='missing'):analyze.analyze()
    with pytest.raises(RuntimeError,match='missing'):render.render()


def test_stratified_bootstrap_and_pair_blocking_definitions():
    from v0_4.experiments.exp_005_color_association import analyze
    c,_=fixture();cases=[{'food_hue':'green' if j<16 else 'red','C_plus_minus_G_plus':1 if j<16 else -1,'C_plus_minus_C0':.25} for j in range(32)]
    result=analyze.intervals(cases,c['analysis'])['contrasts']
    assert result['C_plus_minus_G_plus']['ci95']==[0,0]
    assert result['C_plus_minus_C0']['ci95']==[.25,.25]
    assert result['C_plus_minus_G_plus']['mapping_strata']['green']['mean']==1
    rows=[{'step':j,'solver_events':[{'pair':True,'role':1},{'pair':True,'role':2}],
        'organisms':[{'authority':'recovery','exposure_rays':i*5,'body_motion':{'forward':0 if j<4 else 2e-6,'lateral':0,'rotation_rad':.1}} for i in range(2)]} for j in range(1,5)]
    pair=analyze.pair_blocking({'trace':rows,'horizon':4})
    assert pair['longest_run']==[1,3] and pair['longest_run_length']==3
    assert pair['longest_run_roles'][0]['body_exposure_bins']==0 and pair['longest_run_roles'][1]['body_exposure_bins']==15


def test_eviction_credit_audit_and_local_update_formula():
    from types import SimpleNamespace
    c,_=fixture();c['memory']['capacity']=1;cfg=controller.ChromaConfig(**c['memory'])
    old=am.AssociativeMemoryState(entries=(am.AssociationEntry((0,)*6+(-1,),-.1,0),),
        trace=(am.TraceOccurrence((0,)*6+(-1,),0),),representation=controller.REPRESENTATION)
    key=(1,)*6+(1,);after,_=am.update_after_transition(old,issued_approach_key=key,energy_before=.5,energy_after=.75,config=cfg)
    proposal=SimpleNamespace(associative=SimpleNamespace(memory_state=old,selected_key=key),decision=SimpleNamespace(mode='approach'))
    audit=controller.credit_record(old,after,proposal,True,cfg,.25)
    assert audit['evicted'] and sum(x['weight'] for x in audit['credits'])==pytest.approx(1)
    assert len(after.entries)==1 and all(len(x['key'])==7 for x in audit['credits'])


def test_independent_subray_support_color_reference():
    import math
    from v0_4.reference.geometry import cast_ray
    body=Body(n_rays_per_eye=7);pose=BodyPose(2,3.5)
    world=World(12,10,(square((3,3.2),.12),square((3.5,4),.2)))
    properties=[sensor.Reflectance(),sensor.Reflectance((1,0,0)),sensor.Reflectance((0,1,0))]
    _,contrasts,provenance=sensor.sample(world,pose,body,properties)
    segments=world.segment_array();owners=[0]*4+[1]*4+[2]*4
    for eye_index,eye in enumerate(pose.eyes(body)):
        raw=[]
        for k in range(7):
            hits=[]
            for q in range(9):
                angle=eye.axis_angle-body.eye_fov_rad/2+(k*9+q+.5)*body.eye_fov_rad/63
                for j in range(len(segments)):
                    d=cast_ray(*eye.origin,math.cos(angle),math.sin(angle),segments[j:j+1],body.max_range)
                    hits.append((d,q,j))
            d,q,j=min(hits);raw.append((min(d,body.max_range),owners[j] if d<=body.max_range else -1))
        for k in range(7):
            order=[k]+([k-1] if k else [])+([k+1] if k<6 else [])
            winner=min(order,key=lambda j:raw[j][0]);owner=raw[winner][1]
            assert provenance[eye_index][k]==owner
            assert contrasts[eye_index][k]==(properties[owner].contrast if owner>=0 else 0)
