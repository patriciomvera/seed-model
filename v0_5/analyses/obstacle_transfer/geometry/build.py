"""Pack recorded frames into an offline, dependency-free viewer."""
import hashlib,gzip,json,argparse,math,struct,base64,csv
from pathlib import Path
from analyze import records,inside
HERE=Path(__file__).resolve().parent
MODES=['start','approach','avoid','explore','persist','return','recovery']
def segment(r,c):
    s=r['initial']['state'];ctrl=s['controllers'][0];p=s['poses'][0]
    opening=dict(pose=[p[k] for k in ('x','y','heading')],mode='start',energy=ctrl['energy'],
        prey=r['frames'][0]['prey'],caught=None,place=ctrl['anchor']['updated_transition'] if ctrl['anchor'] else None,limited=False,seen=0)
    buf=bytearray();events=[];hits={'T':[],'H':[]}
    last=opening
    for f in [opening,*r['frames']]:
        x,y,h=f['pose']
        meal=0 if not f['caught'] else 8 if f['caught']=='prey-0' else 16
        if meal:events.append(f['t'])
        for k,pos in c['sites'].items():
            if inside(pos,f['pose']) and not inside(pos,last['pose']):hits[k].append(f['t'])
        last=f
        flags=MODES.index(f['mode'])+meal+32*int(f['limited'])+64*int(f['seen']>0)
        food=[round(p[1]*4000) if p else 0 for p in f['prey']]
        buf.extend(struct.pack('<HHhHHHHB',round(x*4000),round(y*4000),round(math.remainder(h,math.tau)*1e4),
            round(f['energy']*256),*food,f['place'] or 0,flags))
    return dict(frames=base64.b64encode(buf).decode(),alive=r.get('alive',True),end=r['frames'][-1]['t'],
        meals=events,sites=hits)
def build(root,out,blank,recovery):
    extra=json.loads((recovery/'digests.json').read_bytes())
    selected={v['case']:v for v in csv.DictReader((recovery/'recovery.csv').open()) if v['arm']=='R'}
    checks=json.loads((blank/"digests.json").read_bytes())
    db={};rows=list(csv.DictReader((root/'sites.csv').open()))
    for r in records(root):
        c=r['case'];id=c['case_id']
        db[id]=dict(sites=c['sites'],side=c['side'],pre={g:segment(seg,c) for g,seg in r['pre'].items()},
            post={g:segment(seg,c) for g,seg in r['post'].items()},stats={x['comparison']:x for x in rows if x['case']==id})
        raw=gzip.decompress((blank/(id+'.json.gz')).read_bytes())
        assert hashlib.sha256(raw).hexdigest()==checks[id]
        db[id]['post']['X']=segment(json.loads(raw),c)
        if id in extra:
            raw=gzip.decompress((recovery/(id+'.json.gz')).read_bytes())
            assert hashlib.sha256(raw).hexdigest()==extra[id]
            for g,v in json.loads(raw).items():
                db[id]['post'][g]=segment(v,c)
            db[id]['stats']['recovery']={'ever_pose':selected[id]['pose']}
    payload={'db':db,'csv':{p.stem:p.read_text() for p in sorted(root.glob('*.csv'))},'summary':json.loads((root/'summary.json').read_bytes())}
    payload['csv']['blank']=(blank/'blank.csv').read_text()
    payload['csv']['recovery']=(recovery/'recovery.csv').read_text()
    text=(HERE/'viewer.html').read_text(encoding='utf-8')
    out.write_text(text.replace('/*DATA*/',json.dumps(payload,separators=(',',':'))),encoding='utf-8')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',required=True,type=Path);p.add_argument('--out',required=True,type=Path)
    p.add_argument('--blank',required=True,type=Path);p.add_argument('--recovery',required=True,type=Path);a=p.parse_args();build(a.data,a.out,a.blank,a.recovery)
