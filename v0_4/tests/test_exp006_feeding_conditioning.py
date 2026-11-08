"""Focused checks for the prospective feeding intervention and integrity boundary."""
from copy import deepcopy
from dataclasses import asdict, replace
import math
import numpy as np
import pytest
from v0_4.experiments.exp_006_feeding_conditioning import run
from v0_4.experiments.exp_006_feeding_conditioning.controller import CandidateController, CandidateConfig
from v0_4.experiments.exp_006_feeding_conditioning.validation import validate_record
from v0_4.experiments.exp_005_color_association import sensor
from v0_4.seed_model.controller import choose_action, complete
from v0_4.reference import associative_memory as am


def engineering_case(c,index=0):
    return {**run.prior.prior.prior.prior.make_case(c,index,c['engineering_domain']), 'food_hue':'red' if index==0 else 'green'}


def test_signed_credit_and_metabolism():
    ctrl=CandidateController(CandidateConfig(**run.config()['candidate_memory']))
    state=ctrl.new_memory_state()
    after,credit=ctrl.complete(state,selected_key=(1,0),mode='approach',energy_before=.75,energy_after=.75-1/256)
    assert not after.entries and not credit.credited_keys
    after,_=ctrl.complete(state,selected_key=(1,0),mode='approach',energy_before=.75,energy_after=.75-1/256-1/64)
    assert after.entries[0].value==-1/128
    positive,_=ctrl.complete(state,selected_key=(-1,0),mode='approach',energy_before=.75,energy_after=.75-1/256+.25)
    assert positive.entries[0].value==.125
    no_credit,_=ctrl.complete(state,selected_key=(1,0),mode='recovery',energy_before=.75,energy_after=.5)
    assert not no_credit.entries
    disabled=replace(ctrl,enabled=False)
    assert disabled.complete(state,selected_key=(1,0),mode='approach',energy_before=.75,energy_after=.5)==(state,None)


def test_expiry_and_no_query_refresh():
    ctrl=CandidateController(CandidateConfig(**run.config()['candidate_memory']))
    state,_=ctrl.complete(ctrl.new_memory_state(),selected_key=(1,0),mode='approach',energy_before=.75,energy_after=.75-1/256-.015625)
    for _ in range(65):
        _,state=am.score(state,(1,0),ctrl.memory_config)
        state,_=ctrl.complete(state,selected_key=None,mode='approach',energy_before=.75,energy_after=.75-1/256)
    assert not state.entries


def test_sole_candidate_changes_command_and_moves():
    c=run.config();case=engineering_case(c)
    sc,state,controllers,alloc,properties=run.probe_world(c,case,'L','unfavorable',1.6)
    ctrl=controllers[0]
    rays,colors,_=sensor.observe(state,sc,0,run.prior.appearance(c,case),True)
    # All coarse context evidence is adverse. A sole cue is sufficient even if
    # segmentation makes multiple background patches; no alternative target is needed.
    memory=replace(ctrl.new_memory_state(),entries=(am.AssociationEntry((-1,0),-.05,0),))
    state=replace(state,controllers=(replace(state.controllers[0],memory=memory),))
    class Fixed:
        def random(self):return .5
    from v0_4.experiments.exp_005_color_association.controller import LocalView
    proposal=choose_action(state.controllers[0],rays,LocalView(ctrl,colors),Fixed())
    assert proposal.associative.action_learning['selected']=='reorientation'
    assert proposal.issued[1]==0 and abs(proposal.issued[0])==math.radians(20)
    _,moved,_,_=run.physical.resolve_motion(state,sc,{0:proposal},properties)
    assert abs(run.bodily_motion(state.poses[0],moved[0]).rotation_rad)>0
    # Direct controller test with exactly one compact segment, independent of assay walls.
    from v0_4.reference.instinct import read_local_field, eye_bearings
    profiles=tuple(np.where(np.abs(eye_bearings(77,math.radians(offset)))<math.radians(15),3.,20.) for offset in (30,-30))
    compact=[s for s in read_local_field(profiles)[2] if s.is_compact]
    assert len(compact)==1
    d=ctrl.decide(ray_profiles=profiles,contrasts=(np.ones(77),np.ones(77)),energy=.75,
        instinct_state=state.controllers[0].instinct,rng=Fixed(),
        memory_state=replace(memory,entries=(am.AssociationEntry((1,0),-.05,0),)))
    assert len(d.chroma_candidates)==1 and d.decision.forward==0
    from v0_4.reference.recovery import RecoveryState, action
    recovering=replace(state.controllers[0],recovery=RecoveryState(remaining=2))
    proposal=choose_action(recovering,rays,LocalView(ctrl,colors),Fixed())
    assert proposal.authority=='recovery' and proposal.issued==action(recovering.recovery)


def test_resume_reuses_only_valid_complete_arm(tmp_path,monkeypatch):
    c=run.config();c['horizon']=4;c['cases']=2
    c['seed_domain']=c['engineering_domain']+'/resume'
    m=run.manifest(c);case=m['cases'][0]
    f={'input_identity':'engineering-resume-test','executable_commit':'not-evaluation'}
    req=run.required(c,m,f,case,'D');path=tmp_path/'checkpoints'/f'{case["case_id"]}_D.json.gz'
    run.write_world(c,case,'D',path,req)
    original=path.read_bytes()
    monkeypatch.setattr(run,'verified_inputs',lambda:(c,m,f))
    monkeypatch.setattr(run,'root_for',lambda _:tmp_path)
    run.run(max_worlds=0,workers=1)
    assert path.read_bytes()==original and run.read(tmp_path/'collection_sessions.json')[-1]['reused']==1
    damaged=run.read(path);damaged['input_identity']='wrong';run.atomic(path,damaged)
    with pytest.raises(RuntimeError,match='identity'):run.run(max_worlds=0,workers=1)


@pytest.mark.parametrize('index',[0,1])
def test_counterbalanced_probe_and_passive_validation(index,tmp_path):
    c=run.config();c['horizon']=8;case=engineering_case(c,index)
    for arm in ('L','D','R'):
        r=run.bundle_arm(c,case,arm);validate_record(c,case,arm,r)
        for sign,p in r['conditioning'].items():
            assert any(x['row']['organisms'][0]['ledger']['food_absorbed' if sign=='favorable' else 'contact_applied']>0 for x in p['acquisition'])
            if arm!='R':
                assert any(x['row']['organisms'][0]['issued'][1]==0 for x in p['pre'])
        req={'case_id':case['case_id'],'condition':arm};path=tmp_path/(arm+'.json.gz')
        run.atomic(path,{**req,'complete':True,'record_integrity':run.sha(r),'record':r})
        assert run.sha(run.validate(path,req,c,case))==run.sha(r)
        damaged=deepcopy(run.read(path));damaged['record']['autonomous']['trace'][0]['organisms'][0]['energy']+=.01
        run.atomic(path,damaged)
        with pytest.raises(RuntimeError,match='integrity'):run.validate(path,req,c,case)
        damaged['record_integrity']=run.sha(damaged['record']);run.atomic(path,damaged)
        with pytest.raises(RuntimeError,match='reserve|ledger'):run.validate(path,req,c,case)


def test_observer_non_interference(monkeypatch):
    c=run.config();c['horizon']=8;case=engineering_case(c)
    a=run.life(c,case,'L');original=sensor.observe
    def altered(*args,**kwargs):
        rays,colors,diagnostics=original(*args,**kwargs)
        return rays,colors,{'arbitrary_observer_metadata':'never passed to controller'}
    monkeypatch.setattr(sensor,'observe',altered)
    b=run.life(c,case,'L')
    assert run.sha(a['final_state'])==run.sha(b['final_state'])
    assert a['rngs']==b['rngs']


def test_fresh_balanced_seeds():
    c=run.config();m=run.manifest(c)
    assert sum(x['food_hue']=='red' for x in m['cases'])==16
    assert all(x['controller_seeds']!=engineering_case(c,int(x['case_id'])%2)['controller_seeds'] for x in m['cases'])
