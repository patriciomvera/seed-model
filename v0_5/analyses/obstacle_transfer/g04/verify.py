"""Standard-library checks for the archive and optional fresh computations."""
from pathlib import Path
import json,hashlib,gzip,argparse
root=Path(__file__).resolve().parent
a=argparse.ArgumentParser();a.add_argument('--rerun',type=Path)
x=a.parse_args()
def check(ok,detail):
    if not ok:raise SystemExit(str(detail))
for row in (root/'SHA256SUMS').read_text(encoding='utf-8').splitlines():
    h,name=row.split('  ',1);path=(root/name).resolve()
    check(path.is_relative_to(root) and hashlib.sha256(path.read_bytes()).hexdigest()==h,name)
for here in [root]+([x.rerun] if x.rerun else []):
    for group in ['data','speed','fresh']:
        expected=json.loads((root/group/'digests.json').read_bytes())
        check(json.loads((here/group/'digests.json').read_bytes())==expected and len(expected)==64,group)
        d=here/group/'traces' if group=='data' else here/group
        for k,h in expected.items():
            z=gzip.decompress((d/(k+'.json.gz')).read_bytes())
            check(hashlib.sha256(z).hexdigest()==h,k)
    print('Verified 192 compressed records in',here)
