"""Render compact, synchronized SVG trajectory views from persisted pilot output."""
from __future__ import annotations
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent

def color(condition): return {"A1":"#3676b8","A2":"#7b4fa3","B":"#e18432","C":"#239a72"}[condition]
def points(world, role):
    return " ".join(f"{25+45*o['x']:.1f},{25+45*(10-o['y']):.1f}" for r in world['records'] for o in r['organisms'] if o['role']==role)
def panel(world,x,y,w=540,h=490):
    svg=[f'<g transform="translate({x},{y})"><rect width="{w}" height="{h}" fill="white" stroke="#bbb"/>',f'<text x="10" y="18">case {world["case_id"]} {world["condition"]}</text>']
    svg.append('<rect x="25" y="25" width="540" height="450" fill="#f8fbfc" stroke="#ccd"/>')
    for r in world['records']:
        for p in r['prey']:
            if p['available']: svg.append(f'<circle cx="{25+45*p["x"]:.1f}" cy="{25+45*(10-p["y"]):.1f}" r="1.5" fill="#cc3b3b"/>')
    for o in world['organisms']:
        svg.append(f'<polyline points="{points(world,o["role"])}" fill="none" stroke="{color(world["condition"])}" stroke-width="1" opacity=".72"/>')
        last=world['records'][-1]['organisms'][world['organisms'].index(o)]
        svg.append(f'<circle cx="{25+45*last["x"]:.1f}" cy="{25+45*(10-last["y"]):.1f}" r="5" fill="{color(world["condition"])}"/>')
    cap=sum(o['captures'] for o in world['organisms']); exposure=sum(o['visual_exposure_rays'] for o in world['organisms'])
    svg.append(f'<text x="10" y="485">captures={cap}; C-only exposure rays={exposure}</text></g>')
    return ''.join(svg)
def main():
    payload=json.loads((HERE/'results'/'latest.json').read_text()); worlds=payload['worlds']; grouped={}
    for world in worlds: grouped.setdefault(world['case_id'],[]).append(world)
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="2240" height="2040"><style>text{font:14px sans-serif}</style><text x="10" y="18">EXP-001 synchronized all-case overview. Lines: organism centers; red dots: available prey positions.</text>']
    for i,(cid,bundle) in enumerate(sorted(grouped.items())):
        for j,world in enumerate(sorted(bundle,key=lambda q:q['condition'])): out.append(panel(world,(i%2)*1120+(j%2)*560,30+(i//2)*500+(j//2)*245,540,235))
    out.append('</svg>'); (HERE/'results'/'trajectory_overview.svg').write_text(''.join(out))
if __name__=='__main__': main()
