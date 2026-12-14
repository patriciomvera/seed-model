from pathlib import Path
import gzip,json,hashlib
here=Path(__file__).resolve().parent
base=here.parent
raw=gzip.decompress((base/'data/traces/O48.json.gz').read_bytes())
r=json.loads(raw)
def fmt(f):
    return [*[round(n,6) for n in f['pose']],f['mode'],round(f['energy'],6),1 if f['caught'] else 0,*[round(p[1],5) if p else 0 for p in f['prey']],round(f['issued'][0]*57.2957795),round(f['issued'][1],3), f['anchor']['updated_transition'] if f['anchor'] else 0]
db={'blocks':r['case']['blocks'],'hash':hashlib.sha256(raw).hexdigest()}
for g in 'BC':
    z=r['runs'][g]
    for arm in ('own','swap','cue','place','one'):
        seg=z[arm] if arm!='one' else json.loads((here/(g+'_one.json')).read_bytes())
        pre=z['pre']['frames'][-1]
        df=[fmt(f) for f in seg['frames']]
        start=seg['initial']['state']['controllers'][0]['anchor']
        f=fmt(pre)
        init=f[:3]+['ready',f[4],0]+df[0][6:8]+[0,0,start['updated_transition'] if start else 0]
        db[g+arm]=[init,*df]
src=(here/'probe.py').read_text(encoding='utf-8')
db['script']=src
output=(here/'canvas.html').read_text(encoding='utf-8').replace('/*DATA*/',json.dumps(db,separators=(',',':')).replace('</','<\\/'))
(here/'Seed-O48.html').write_text(output, encoding='utf-8', newline='\n')
