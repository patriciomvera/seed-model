"""Bounded pre-run checks for EXP-003 passive observation and checkpoint integrity."""
from dataclasses import replace
from pathlib import Path
import json
import numpy as np
import pytest

from experiments.exp_003_s0_navigation import run
from seed_model.geometry import World
from seed_model.pose import BodyPose
from seed_model.spatial_memory import FoodPlaceAnchor, ReturnState
from seed_model.static_foraging import StaticForagingConfig, new_lifetime, transition


def config(): return run.read_config()


def test_manifest_validation_rejects_tampering():
    c=config(); manifest=run.prepare(c, 'smoke', 2); manifest['cases'][0]['case_id']='dup'
    with pytest.raises(RuntimeError, match='manifest'): run._validate_manifest(c, manifest, 'smoke', 2)


def test_first_acquisition_is_not_arrival_and_proposal_is_passive():
    c=config(); case=run.prepare(c, 'smoke', 2)['cases'][0]
    record=run.run_life(c, case, 'recovery_local_spatial', 32)
    acquired=next(x for x in record['trace'] if x['anchor_acquired_or_replaced'])
    assert not acquired['geometric_arrival']
    assert acquired['ordinary_proposal_action'] is not None


def test_return_uses_prior_anchor_distance_and_instrumentation_neutrality():
    c=config(); case=run.prepare(c, 'smoke', 2)['cases'][0]
    a=run.run_life(c,case,'recovery_local_spatial',32,True); b=run.run_life(c,case,'recovery_local_spatial',32,False)
    assert all(a[k]==b[k] for k in ('R','history_fingerprint','final_state_fingerprint','final_rng'))
    scenario=StaticForagingConfig(World(12,10),(),metabolic_cost=0)
    state=new_lifetime(scenario,BodyPose(2,2,0),orientation_enabled=True,spatial_memory_enabled=True)
    state=replace(state,anchor=FoodPlaceAnchor(4,2,.2,0),return_state=ReturnState(3,True))
    result=transition(state,scenario,controller_rng=np.random.default_rng(7)); item=run._trace_item(result,state)
    assert item['directed_return'] and not item['local_search']
    assert item['distance_to_prior_anchor_before'] > .5


def test_checkpoint_reuses_valid_and_rejects_conflict(tmp_path):
    c=config(); manifest=run.prepare(c,'smoke',2); root=tmp_path/'checkpoints'
    first,identity,_=run.execute(c,manifest,1,root); second,_,_=run.execute(c,manifest,1,root)
    assert first==second and len(list(root.glob('*.json')))==8
    path=next(root.glob('*.json')); saved=json.loads(path.read_text()); saved['input_identity']='wrong'; path.write_text(json.dumps(saved))
    with pytest.raises(RuntimeError, match='incompatible'): run.execute(c,manifest,1,root)
