"""Build one offline replay. Drawing data are compacted, scientific tables are not."""
import argparse
import base64
import gzip
import json
import math
from pathlib import Path

from .morphology import DRAW_BODY_JS, fixed_geometry
from .replicate import HERE,sim,pilot
from .seeds import R,L
from v0_4.reference.spatial_memory import update, ReturnState
from v0_4.reference.orientation import OrientationState


def code(obj):
    raw=pilot.encoded(obj)
    return base64.b64encode(gzip.compress(raw,compresslevel=3,mtime=0)).decode()


def packed(life, origin, prey, config, fork=None, changed=None):
    # Millibody rendering resolution. Memory coordinates are rotated into the common birth frame.
    x,y,h=origin
    def project(anchor):
        if anchor is None:return None
        a,b=anchor['x'],anchor['y']
        return [round(1000*(x+a*math.cos(h)-b*math.sin(h))),round(1000*(y+a*math.sin(h)+b*math.cos(h)))]
    place=project(life.get('received',{}).get('anchor'))
    writer=(life.get('received',{}).get('anchor') or {}).get('updated_transition')
    places={}
    count=0
    data=[]
    def push(pose,prey,energy,action,mode):
        a,b,d=pose
        xy=[round(1000*i) if i is not None else -1 for p in prey for i in (p or [None,None])]
        data.append([round(a*1000),round(b*1000),round(math.remainder(d,math.tau)*1000),*xy,
            round(energy*1024),count,round(math.degrees(action[0]),2),mode,round(action[1],3)])
    if place:places[0]=[*place,writer]
    push(origin,prey,life['initial'].get('energy',.75),[0,0],'birth')
    held,working=None,ReturnState()
    previous=life['initial'].get('energy',.75)
    for f in life['frames']:
        j=f['t']
        if 'captured' in f:
            count+=len(f['captured'])
            held,working=update(held,working,orientation=OrientationState(*f['pose']),
                transition=j,gain=f['energy']-previous,used_return=f['mode']=='return')
            previous=f['energy']
            if not held and place:
                places[j]=None
                place=writer=None
            if f['anchor']:
                place=[round(z*1000) for z in f['pose'][:2]]
                writer=j
                places[j]=[*place,j]
            if changed and j==fork-1:
                place=project(changed)
                places[j]=[*place,writer]
        else:
            a=f['anchor']
            tw=a['updated_transition'] if a else None
            if tw!=writer:
                writer=tw
                place=project(a)
                places[j]=[*place,writer] if place else None
            count+=int(bool(f['caught']))
        push(f['pose'],f['prey'],f['energy'],f['issued'],f['mode'])
    return dict(f=data,places=places,inputs=life.get('received'),outputs=life.get('leaving'),
                body=fixed_geometry(config),w=config.world.width,h=config.world.height)


def pack_rep(d):
    c=d['case']
    starts={arm:sim.setup(c,arm,0)[:2] for arm in ('U','Y')}
    runs={}
    for k,v in {**d['base'],**d['branches']}.items():
        cfg,s=starts[k[0]]
        t=int(k[1:]) if len(k)>1 else None
        z=d['tests'][str(t)]['U' if k[0]=='Y' else 'Y'] if t else None
        runs[k]=packed(v,c['poses'][0],[p.position(0) for p in s.prey],cfg,t,z)
    return dict(runs=runs,p=d['primary'],h=d['historical'],ex=d['excluded'])


def pack_link(d,variants):
    runs={}
    from .relay import arena
    for k,v in {**d['lives'],**variants}.items():
        if k in variants:
            v['received']={'anchor':d['lives']['C'+k[0]]['received']['anchor'],
                           'entries':d['lives']['C'+k[1]]['received']['entries']}
        c=d['scenes']['C' if k in variants else k[0]]
        start=arena.birth(c,'B' if k=='AT' else 'C')
        runs[k]=packed(v,c['poses'][0],[p.position(0,False) for p in start[1].prey],start[0])
    probes=[[round(math.degrees(r['without_'+label][0]),2),round(r['without_'+label][1],3)]
            if r['without_'+label]!=r['issued'] else None for r in d['shadows'] for label in ('incoming','local')]
    return dict(runs=runs,blocks=d['scenes']['A']['blocks'],side=arena.SIDE,probe=probes)


# Selected after inspection. Keep the full denominators in the study summary.
EXAMPLES = {"L3-000", "L3-004", "L3-012", "L3-035", "R002", "R044", "R078"}


def make(raw,results,output,examples=False):
    study=json.loads((results/'summary.json').read_bytes())
    hashes=json.loads((results/'raw_sha256.json').read_bytes())
    packed_data={}
    ids={'L':[],'R':[]}
    for section,n in [('L',L),('R',R)]:
        for i in range(n):
            name=('R' if section=='R' else 'L3-')+f'{i:03}'
            if examples and name not in EXAMPLES:
                continue
            d=json.loads(gzip.decompress((raw/section/(name+'.json.gz')).read_bytes()))
            assert pilot.digest(d)==hashes[name]
            variants={}
            if section=='L':
                variants=json.loads(gzip.decompress((raw/'components'/(name+'.json.gz')).read_bytes()))
            rec=pack_rep(d) if section=='R' else pack_link(d,variants)
            def split(left,right):
                return next((a['t'] for a,b in zip(left['frames'],right['frames']) if a['issued']!=b['issued']),None)
            source={**d['base'],**d['branches']} if section=='R' else {**d['lives'],**variants}
            rec['splits']={x+'-'+y:split(source[x],source[y]) for x in source for y in source if x!=y}
            if section=='R':
                t=rec['p']
                if t:
                    f,g=[rec['runs'][k]['f'][-1] for k in ('U','U'+str(t))]
                    note='Rescue' if f[7]==0<g[7] else 'Loss' if g[7]==0<f[7] else 'Transfer'
                else:note='Screen only'
            else:
                note='Early split' if (rec['splits']['CT-CO'] or 257)<=64 else 'No early split'
            ids[section].append([name,note])
            packed_data[name]=code(rec)
    template=(HERE/'viewer.html').read_text(encoding='utf8').replace('/*DRAW_BODY*/', DRAW_BODY_JS)
    html=template.replace('/*STUDY*/',json.dumps(study)).replace('/*IDS*/',json.dumps(ids)).replace('/*DATA*/',json.dumps(packed_data,separators=(',',':')))
    if examples:
        assert set(packed_data) == EXAMPLES
        note = ('<p class="micro">Selected replay · Four relay sets and three survival switches. '
                'Summary figures cover the full study.</p>')
        html = html.replace('</header>', '</header>' + note, 1)
    output.write_text(html, encoding='utf8', newline='\n')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--raw',type=Path,required=True)
    p.add_argument('--results',type=Path,default=HERE/'results')
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--examples', action='store_true', help='Pack seven illustrative cases only')
    a=p.parse_args()
    make(a.raw,a.results,a.out,a.examples)
