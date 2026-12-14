"""Build an offline replay entirely from recorded trajectories."""
from pathlib import Path
import json,base64,math,struct,argparse
from analyze import read,inside
HERE=Path(__file__).resolve().parent
modes=['start','approach','avoid','explore','persist','return','recovery']
def segment(r,c,pre):
    s=r['initial']['state']
    opening=dict(pose=[s['poses'][0][k] for k in ('x','y','heading')],mode='start',
        energy=s['controllers'][0]['energy'],yolk=r['initial']['dev']['yolk'],
        prey=r['frames'][0]['prey'],caught=None,anchor=s['controllers'][0]['anchor'],
        blocked=False,seen=0)
    buffer=bytearray()
    events=[]
    for f in [opening,*r['frames']]:
        x,y,h=f['pose']
        meal=0 if not f['caught'] else 8 if f['caught']=='prey-0' else 16
        if meal:events.append(f['t'])
        flags=modes.index(f['mode'])+meal+32*int(f['blocked'])+64*int(f['seen']>0)+128*int(inside(x,y,c))
        food=[round(p[c['axis']=='V']*4000) if p else 0 for p in f['prey']]
        stamp=f['anchor']['updated_transition'] if f['anchor'] else 0
        buffer.extend(struct.pack('<HHhHHHHHB',round(x*4000),round(y*4000),round(math.remainder(h,math.tau)*10000),
                       round(f['energy']*256),round(f['yolk']*256),*food,stamp,flags))
    return dict(frames=base64.b64encode(buffer).decode(),alive=r['alive'],meals=events,end=r['frames'][-1]['t'])
def build(folder,output):
    db={}
    for r in read(folder):
        c=r['case']; sides={}
        for g in ('B','C'):
            runs=r['runs'][g];sides[g]={}
            for a,b in runs.items():
                seg=segment(b,c,a=='pre')
                if a not in ('own','pre'):
                    seg['split']=next((p['t'] for p,q in zip(b['frames'],runs['own']['frames']) if p['pose']!=q['pose']),None)
                sides[g][a]=seg
        db[c['case_id']]=dict(blocks=c['blocks'],axis=c['axis'],both=r['both'],**sides)
    html=(HERE/'template.html').read_text(encoding='utf-8')
    rev=json.loads((folder/'design.json').read_text())['parent']
    html=html.replace('@BASE@','https://github.com/patriciomvera/seed-model/blob/'+rev)
    csv={n.stem:n.read_text() for n in sorted(folder.glob('*.csv'))}
    output.write_text(html.replace('@DATA@',json.dumps(dict(db=db,csv=csv),separators=(',',':'))),encoding='utf-8')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();build(a.data,a.out)
