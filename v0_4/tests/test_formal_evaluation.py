"""Engineering-only fixtures for the prospective EXP-002 observer and collector."""
from copy import deepcopy
from pathlib import Path
import numpy as np
import pytest
from v0_4.experiments.exp_002_shared_world_evaluation import run, analyze


def organism(x=0, y=0, h=0, energy=.75, terminal=False, contact=False):
    return {'pose': [x,y,h], 'energy': energy, 'terminal': terminal, 'contact': contact,
            'fed_ids': [], 'authority': 'fixture', 'exposure_rays': 0}


def engineering(cases=2, horizon=4):
    c = deepcopy(run.config()); c.update(cases=cases, horizon=horizon, seed_domain=c['engineering_domain'])
    return c


def test_precision_planning_and_unchanged_effective_dynamics():
    p = run.planning()
    assert p['t_precision_sample_sizes'] == {'1.0':44, '1.25':67, '1.5':95}
    c, pilot = run.config(), run.pilot.config()
    meta = {'experiment_id','root_seed','seed_domain','engineering_domain','future_evaluation_domain',
            'cases','representative_rule','analysis'}
    assert {k:v for k,v in c.items() if k not in meta} == {k:v for k,v in pilot.items() if k not in meta}
    assert c['seed_domain'] != pilot['seed_domain'] and c['root_seed'] != pilot['root_seed']


def test_restricted_reserve_zero_tails_and_not_survivor_average():
    r = {'horizon':4, 'roles':[1,2], 'trace':[{'organisms':[organism(energy=e), organism(energy=.75)]}
          for e in (.5,.25,0,0)]}
    assert analyze.reserve(r) == [.1875, .75]


def test_displacement_uses_initial_pose_and_stationary_is_undefined():
    left = [organism(x=1),organism(x=1),organism(x=2),organism(x=2,terminal=True,energy=0)]
    right = [organism(x=3),organism(x=4),organism(x=5),organism(x=6)]
    rows = analyze.dyadic_trace(left,right,[[0,0,0],[2,0,0]],1,1e-6)
    assert rows[0]['movement_alignment'] == 1
    assert rows[1]['movement_alignment'] is None and not rows[1]['both_moving']
    assert rows[3]['separation'] is None and not rows[3]['eligible']
    summary = analyze.movement_summary(rows,4)
    assert summary['eligible_timestamps'] == 3 and summary['both_moving_timestamps'] == 2


def test_contact_free_denominators_and_all_stationary_missing():
    rows = analyze.dyadic_trace([organism(contact=True),organism()], [organism(x=2),organism(x=2)],
                                [[0,0,0],[2,0,0]],1,1e-6)
    summary = analyze.movement_summary(rows,2,True)
    assert summary['contact_excluded_timestamps'] == 1 and summary['eligible_timestamps'] == 1
    assert summary['mean_movement_alignment'] is None and summary['both_moving_fraction'] == 0


def test_128_inclusive_pairing_and_prefix_are_distinct():
    c = run.config(); case = {'case_id':'fixture', 'poses':[[0,0,0],[2,0,0]]}; worlds = {}
    for condition in c['conditions']:
        roles = [1] if condition == 'A1' else [2] if condition == 'A2' else [1,2]
        rows = []
        for step in range(1,1025):
            energy = max(0,.75-step/256); terminal = step >= 192
            bodies = [organism(x=(0 if role==1 else (4 if condition=='C' else 2)),
                               energy=energy,terminal=terminal) for role in roles]
            if step == 128 and condition == 'C': bodies[1]['pose'][0] += 128
            rows.append({'step':step, 'organisms':bodies})
        worlds[condition] = {'roles':roles, 'horizon':1024, 'trace':rows}
    summary, traces = analyze.summarize_case(c,case,worlds)
    assert summary['early_C_minus_B_separation'] == 3  # Base 2 plus the single timestamp-128 increment /128.
    assert summary['joint_alive_prefix'] == 191
    worlds['B']['trace'][127]['organisms'][0]['terminal'] = True
    with pytest.raises(RuntimeError,match='invariant'): analyze.summarize_case(c,case,worlds)


def test_whole_case_bootstrap_deterministic_and_missing_not_zero():
    settings = run.config()['analysis']; idx = analyze.bootstrap_indices(3,settings)
    assert idx.shape == (20000,3) and np.array_equal(idx,analyze.bootstrap_indices(3,settings))
    result = analyze.estimate([1,2,3],idx)
    assert result['mean'] == 2 and result['contributing_cases'] == 3
    assert analyze.estimate([None,2,None],idx)['mean'] == 2
    assert analyze.estimate([None]*3,idx)['ci95'] is None


def test_engineering_matching_and_no_simulator_behavior_change():
    c = engineering(); case = run.make_case(c,0)
    for condition in c['conditions']:
        assert run.life(c,case,condition) == run.pilot.life(c,case,condition)
    _, a, _, _, _, roles = run.initial_world(c,case,'A2')
    _, b, _, _, _, _ = run.initial_world(c,case,'B')
    assert roles == [1] and a.poses[0] == b.poses[1] and a.controllers[0] == b.controllers[1]


def test_dynamic_collection_resume_identity_integrity(tmp_path,monkeypatch):
    c = engineering(); m = run.manifest(c); frozen = {'input_identity':'engineering','executable_commit':'fixture'}
    monkeypatch.setattr(run,'verified_inputs',lambda:(c,m,frozen))
    monkeypatch.setattr(run,'root_for',lambda f:tmp_path)
    assert run.run(max_worlds=1,workers=1)['new_worlds'] == 1
    first = tmp_path/'checkpoints/000_A1.json.gz'; original = first.read_bytes()
    with pytest.raises(RuntimeError,match='missing'): run.collect()
    run.run(workers=2)
    _,_,_,records = run.collect()
    assert len(records) == 8 and sum(len(r['outcomes']) for r in records) == 12
    assert first.read_bytes() == original
    monkeypatch.setattr(run,'life',lambda *args:pytest.fail('must reuse completed worlds'))
    assert run.run(workers=1)['new_worlds'] == 0
    expected = run.required(c,m,frozen,m['cases'][0],'A1')
    with pytest.raises(RuntimeError,match='incompatible'): run.validate(first,{**expected,'schema':3})
    payload = run.read(first); payload['record']['outcomes'][0]['R'] += .1
    run.atomic(first,payload)
    with pytest.raises(RuntimeError,match='integrity'): run.validate(first,expected)


def test_analysis_requires_complete_collection_without_simulation(tmp_path,monkeypatch):
    c = engineering(); m = run.manifest(c); frozen = {'input_identity':'engineering','executable_commit':'fixture'}
    monkeypatch.setattr(run,'verified_inputs',lambda:(c,m,frozen)); monkeypatch.setattr(run,'root_for',lambda f:tmp_path)
    monkeypatch.setattr(run,'life',lambda *args:pytest.fail('analysis cannot simulate'))
    with pytest.raises(RuntimeError,match='missing completed world'): analyze.analyze()


def test_semantic_checkpoint_reserve_and_zero_tail_validation(tmp_path):
    c = engineering(); case = run.make_case(c,0); r = run.life(c,case,'A1')
    expected = {'schema':4,'case_id':case['case_id'],'condition':'A1','horizon':4}
    path = tmp_path/'fixture.json.gz'
    def save(): run.atomic(path,{**expected,'complete':True,'record':r,'record_integrity':run.sha(r)})
    save(); run.validate(path,expected)
    r['outcomes'][0]['R'] += 1; save()
    with pytest.raises(RuntimeError,match='reserve'): run.validate(path,expected)
    r['outcomes'][0]['R'] -= 1; r['trace'][0]['organisms'][0]['terminal'] = True; save()
    with pytest.raises(RuntimeError,match='nonzero terminal'): run.validate(path,expected)


def test_renderer_synthetic_engineering_views(tmp_path,monkeypatch):
    from v0_4.experiments.exp_002_shared_world_evaluation import render
    c = engineering(cases=3,horizon=1024); m = run.manifest(c)
    root = tmp_path/'results'/'fixture'; root.mkdir(parents=True)
    records = []; obs = {}
    for case in m['cases']:
        own_traces = {}
        for condition in c['conditions']:
            roles = [1] if condition=='A1' else [2] if condition=='A2' else [1,2]
            rows = []
            for step in range(1,1025):
                bodies = []
                for role in roles:
                    p = case['poses'][role-1]; energy = max(0,.75-step/256)
                    body = organism(*p,energy=energy,terminal=step>=192)
                    body.update(mode='fixture',issued=[0,0]); bodies.append(body)
                rows.append({'step':step,'organisms':bodies,'prey_after':[]})
            records.append({'case_id':case['case_id'],'condition':condition,'roles':roles,'trace':rows})
            own_traces[condition] = rows
        obs[case['case_id']] = {}
        for cond in ('B','C'):
            obs[case['case_id']][cond] = analyze.dyadic_trace([r['organisms'][0] for r in own_traces[cond]],
                [r['organisms'][1] for r in own_traces[cond]],case['poses'],1,1e-6)
        obs[case['case_id']]['A_overlay'] = deepcopy(obs[case['case_id']]['B'])
    run.atomic(tmp_path/'case_manifest.json',m)
    run.atomic(root/'analysis.json',{'representatives':dict(zip(('minimum','median_ranked','maximum'),('000','001','002')))})
    run.atomic(root/'observer_traces.json.gz',obs)
    monkeypatch.setattr(render,'collect',lambda:(c,{},root,records))
    render.render()
    assert all((root/'views'/f'case_{i:03d}.html').exists() for i in range(3))
    assert 'Matched A1/A2 independent-path overlay' in (root/'views/representatives.html').read_text(encoding='utf-8')
