"""Focused frozen-input checks for EXP-004, without changing the organism."""
import json
from experiments.exp_004_s0_food_value_response import analyze, run

def config(): return run.read_config()

def test_yields_reflection_and_non_yield_invariance():
    c=config(); base=run.make_case(c,0,'evaluation'); reflected=run.make_case(c,1,'evaluation')
    for condition,expected in [('uniform',[.25,.25]),('far_high',[.0625,.4375]),('near_high',[.4375,.0625])]:
        for case in (base,reflected):
            s=run.world_config(c,case,condition)
            assert [x.food.identifier for x in s.foods]==['site-0','site-1']
            assert [x.energy_yield for x in s.foods]==expected
            assert [x.reappearance_delay for x in s.foods]==[8,8]
    assert run.world_config(c,base,'uniform').base_world==run.world_config(c,base,'far_high').base_world

def test_energy_accounting_yields_and_caps():
    cost=1/256
    for reserve in (.5,.75):
        gains=[min(1.0,reserve-cost+y)-(reserve-cost) for y in (.0625,.25,.4375)]
        assert gains[0] < gains[1] <= gains[2]
    assert min(1.0,.95-cost+.0625)==min(1.0,.95-cost+.4375)==1.0

def test_manifest_pairing_separation_checkpoint_and_prefix(tmp_path):
    c=config(); e=run.prepare(c,'evaluation',64); s=run.prepare(c,'smoke',2)
    run._validate_manifest(c,e,'evaluation',64); run._validate_manifest(c,s,'smoke',2)
    assert not ({x['initial_seed'] for x in e['cases']} & {x['initial_seed'] for x in s['cases']})
    case=s['cases'][0]; a=run.run_life(c,case,'uniform','recovery_local_spatial',32); b=run.run_life(c,case,'uniform','recovery_local_spatial',128)
    assert a['trace']==b['trace'][:32]
    records,_,_=run.execute(c,s,1,tmp_path); again,_,_=run.execute(c,s,1,tmp_path)
    assert records==again and len(records)==18
    path=next(tmp_path.glob('*.json')); saved=json.loads(path.read_text()); saved['input_identity']='bad'; path.write_text(json.dumps(saved))
    try: run.execute(c,s,1,tmp_path)
    except RuntimeError as exc: assert 'incompatible checkpoint' in str(exc)
    else: raise AssertionError('incompatible checkpoint accepted')

def test_window_arithmetic_including_terminal_and_no_feeding():
    trace=[{'step':1,'fed_ids':['site-1'],'energy':.5,'offered_energy':.4,'absorbed_energy':.4,'net_energy':.3}, {'step':513,'fed_ids':['site-0'],'energy':.2,'offered_energy':.1,'absorbed_energy':.1,'net_energy':-.1}]
    r={'trace':trace}; first=analyze.metric(r,'first'); second=analyze.metric(r,'second'); full=analyze.metric(r,'full')
    assert first['B']==1/512 and second['B']==-1/512 and full['B']==0
    assert first['R']==.5/512 and second['R']==.2/512 and full['R']==.7/1024
    assert analyze.metric({'trace':[]},'second')['far_share'] is None
