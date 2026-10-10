"""Atomically assemble the completed compatible EXP-007 checkpoint payload."""
import gzip,json,os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE));import run
c=run.cfg();m=json.loads((HERE/'evaluation_manifest.json').read_text());ident=run.identity(c,m);root=HERE/'results'/'evaluation_attempts'/ident/'checkpoints';records=[]
for k in m['cases']:
 for q in m['conditions']:
  for a in m['arms']:
   p=root/f'{k["case_id"]}_{q}_{a}.json';need={'experiment_id':'EXP-007','mode':'evaluation','case_id':k['case_id'],'condition':q,'arm':a,'horizon':m['horizon'],'input_identity':ident,'config_hash':run.sha(c),'manifest_hash':m['manifest_hash']};r=run.valid(json.loads(p.read_text()),need);records.append(r)
if len(records)!=384:raise RuntimeError('incomplete checkpoint coverage')
out={'records':records,'input_identity':ident,'config_hash':run.sha(c),'manifest_hash':m['manifest_hash'],'environment':run.env(),'executable_commit':os.popen('git rev-parse HEAD').read().strip()};tmp=HERE/'results'/'evaluation.json.tmp.gz'
with gzip.open(tmp,'wt',encoding='utf-8',newline='\n')as f:json.dump(out,f,separators=(',',':'))
tmp.replace(HERE/'results'/'evaluation.json.gz');print(ident,len(records))
