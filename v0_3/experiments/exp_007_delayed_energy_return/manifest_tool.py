"""Deterministic prospective EXP-007 manifests."""
import argparse, hashlib, json, math
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
def sha(x): return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def cfg(): return json.loads((HERE/'config.json').read_text())
def case(c,phase,i):
 seed=int.from_bytes(hashlib.sha256(f"{c['smoke_namespace'] if phase=='smoke' else c['case_namespace']}/{c['root_seed']}/{i}".encode()).digest()[:8],'big'); rng=np.random.default_rng(seed); reflected=bool(i%2); pr=np.random.default_rng(int.from_bytes(hashlib.sha256(f'exp007/pose/{phase}/{c["root_seed"]}/{i}'.encode()).digest()[:8],'big')); x=float(pr.uniform(*c['initial']['x_range'])); y=float(pr.uniform(*c['initial']['y_range'])); h=math.radians(float(pr.uniform(*c['initial']['heading_degrees_range'])));
 if reflected: y=c['world']['height']-y;h=-h
 return {'case_id':f'{phase[0]}{i:03d}','reflection':reflected,'pose':{'x':x,'y':y,'heading':h},'controller_seed':int(rng.integers(0,2**63)),'phases':[float(rng.uniform(0,2*math.pi)) for _ in range(2)],'signs':[1 if i%2==0 else -1,-1 if i%2==0 else 1]}
def manifest(c,phase):
 m={'experiment_id':'EXP-007','phase':phase,'config_hash':sha(c),'arms':c['arms'],'conditions':c['conditions'],'horizon':c['smoke_horizon'] if phase=='smoke' else c['horizon'],'cases':[case(c,phase,i) for i in range(c['smoke_cases'] if phase=='smoke' else c['evaluation_cases'])]};m['manifest_hash']=sha(m);return m
def main():
 a=argparse.ArgumentParser();a.add_argument('--write',action='store_true');a.add_argument('--validate',action='store_true');x=a.parse_args();c=cfg()
 for phase in ('evaluation','smoke'):
  p=HERE/f'{phase}_manifest.json'
  if x.write:p.write_text(json.dumps(manifest(c,phase),indent=2)+'\n',encoding='utf-8',newline='\n')
  if x.validate and json.loads(p.read_text())!=manifest(c,phase):raise ValueError(f'{phase} manifest differs')
 if x.validate:print('EXP-007 manifests validated')
if __name__=='__main__':main()
