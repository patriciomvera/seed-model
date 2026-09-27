"""Synthetic acceptance checks for EXP-006 checkpoint envelopes; no lifetimes execute."""
import importlib.util
from pathlib import Path
import pytest

RUN = Path(__file__).parents[1] / 'experiments' / 'exp_006_relative_motion_action_learning' / 'run.py'
spec = importlib.util.spec_from_file_location('exp006_run', RUN); runner = importlib.util.module_from_spec(spec); spec.loader.exec_module(runner)
def valid():
 required={'experiment_id':'EXP-006','mode':'smoke','case_id':'s000','condition':'static_small','arm':'relative_adaptive','horizon':2,'input_identity':'x','config_hash':'c','manifest_hash':'m'}
 record={'case_id':'s000','condition':'static_small','arm':'relative_adaptive','T':2,'terminal':False,'trace':[{'step':1},{'step':2}]}
 return required,{**required,'record_schema':1,'complete':True,'record':record,'integrity':runner.sha(record),'provenance':{'environment':runner.environment()}}
def test_acceptance_rejects_incomplete_truncated_corrupt_and_mismatched():
 required,saved=valid(); assert runner.validate_checkpoint(saved,required)==saved['record']
 for change in ({'complete':False},{'integrity':'bad'},{'record':{**saved['record'],'T':1}},{'provenance':{'environment':{'python':'bad'}}}):
  candidate={**saved,**change}
  with pytest.raises(RuntimeError): runner.validate_checkpoint(candidate,required)
