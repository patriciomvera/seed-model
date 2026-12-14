"""Offline synchronized playback. No simulator dependencies for the replay."""
from pathlib import Path
import argparse,json,gzip,hashlib,csv,math
import measure as m
HERE=Path(__file__).resolve().parent
def unpack(root):
    for key,h in json.loads((root/'digests.json').read_bytes()).items():
        raw=gzip.decompress((root/(key+'.json.gz')).read_bytes())
        assert hashlib.sha256(raw).hexdigest()==h
        yield key,json.loads(raw)
def compress(f,lookup):
    def row(g):
        p=lookup[g['place']]['pose'][:2] if g['place'] else [None,None]
        return [round(z,6) if type(z)==float else z for z in (*g['pose'],g['energy'],g['mode'],*[a[1] if a else 0 for a in g['prey']],
          int(g['caught'][-1])+1 if g['caught'] else 0,*p,g['place'])]
    return [row(z) for z in f]
def build(root,out):
    db={};extras=dict(unpack(root/'speed'))
    first=dict((x['case'],x) for x in m.read(root/'data'))
    fresh=dict(unpack(root/'fresh'))
    assert len(first)==len(fresh)==64 and set(first)==set(extras)
    for k,z in {**first,**fresh}.items():
        ent={'meal':z['first']}
        source={**z,**extras.get(k,{})}
        prefix=m.original(z)[:z['first']+1] if k in first else [m.start(z['pre'])]+z['pre']['frames']+z['lead']['frames']
        for arm in ['keep','drop','keep_fallback','drop_short']:
            a=source[arm];f=[m.start(a)]+a['frames']
            assert len(f)==89 and f[0]['t']==z['first']
            ent[arm]=compress(f,prefix+f[1:])
        if k=='G04':
            path=m.original(z)
            for lab,t in [('birth',0),('refresh',192),('wide',226),('late',936),('expire',256)]:
                arr=path[t:t+89]
                ent[lab]=compress(arr,path)
                ent[lab][0][7]=0
            f=z['extended']['frames'];ent['extend']=compress(f,path[:256]+f)
        db[k]=ent
    files={'original':root/'data/windows.csv','advance':root/'speed/advance.csv','fresh':root/'fresh/windows.csv'}
    payload=dict(db=db,files={n:p.read_text(encoding='utf-8') for n,p in files.items()})
    s=(HERE/'viewer.html').read_text(encoding='utf-8')
    out.write_text(s.replace('/*DATA*/',json.dumps(payload,separators=(',',':'))),encoding='utf-8')
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--root',type=Path,default=HERE);a.add_argument('--out',type=Path,required=True)
    x=a.parse_args();build(x.root,x.out)
