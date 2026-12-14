"""Draw G04 through its next catch from the archived paired trajectories."""
import gzip
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
data = json.loads(gzip.decompress((HERE / 'g04/data/traces/G04.json.gz').read_bytes()))
parts = ['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 555" width="1000" height="555" role="img" aria-labelledby="title desc">
<title id="title">G04. Two paths to the same next prey</title>
<desc id="desc">After the catch at 314, keeping the feeding place leads to a narrow path of 14.41 body lengths over 72 steps. Removing the place once leads to a wider path of 9.79 body lengths over 35 steps.</desc>
<rect width="1000" height="555" rx="16" fill="#0d3036"/>
<path d="M500 22V476" stroke="#416166"/>
<g font-family="Arial, Helvetica, sans-serif" text-anchor="middle" fill="#fcfbf5">''']
prey = []
for cx, key, color, label in [(250, 'keep', '#7ce5c6', 'Kept the feeding place'),
                              (750, 'drop', '#d4b6ff', 'Removed the place once')]:
    r = data[key]
    start = r['initial']['state']['poses'][0]
    path = [(start['x'], start['y'])]
    for frame in r['frames']:
        path.append(tuple(frame['pose'][:2]))
        if frame['caught']:
            prey.append(frame['prey'][int(frame['caught'][-1])])
            break
    n = len(path) - 1
    dist = sum(math.dist(a,b) for a,b in zip(path,path[1:]))
    def point(p):
        return cx + (p[0] - 5) * 35, 420 - p[1] * 35
    parts.append(f'<text x="{cx}" y="42" font-size="25" font-weight="bold" fill="{color}">{label}</text>')
    parts.append(f'<rect x="{cx-175}" y="70" width="350" height="350" fill="#102c32" stroke="#4a6769"/>')
    parts.append(f'<path d="M{cx} 70V420" stroke="#739693" stroke-dasharray="5 6"/>')
    for x in range(1,10):
        for y in range(1,10):
            u,v = point((x,y))
            parts.append(f'<circle cx="{u}" cy="{v}" r="1.3" fill="#456466"/>')
    for i in range(1,len(path)):
        u,v = point(path[i-1])
        x,y = point(path[i])
        parts.append(f'<path d="M{u:.2f} {v:.2f} L{x:.2f} {y:.2f}" stroke="{color}" stroke-width="3" stroke-linecap="round" opacity="{.35+.65*i/n:.3f}"/>')
    for i in (n//3,2*n//3):
        j=next(k for k in range(i,0,-1) if path[k]!=path[k-1])
        x,y = point(path[j])
        u,v = point(path[j-1])
        deg=math.degrees(math.atan2(y-v,x-u))
        parts.append(f'<path d="M7 0L-5 -5L-5 5Z" fill="{color}" transform="translate({x:.2f} {y:.2f}) rotate({deg:.1f})"/>')
    x,y = point(path[0])
    parts.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="6" fill="#0d3036" stroke="white" stroke-width="2.5"/>')
    x,y = point(prey[-1])
    parts.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="5.5" fill="#ff8553" stroke="#ffdfbd" stroke-width="2"/>')
    parts.append(f'<text x="{cx}" y="460" font-size="23" font-weight="bold">{n} steps · {dist:.2f} body lengths</text>')
assert prey[0] == prey[1]
parts.append('''<g font-size="19" fill="#e3f0ea">
<circle cx="179" cy="513" r="6" stroke="white" stroke-width="2" fill="none"/>
<text x="275" y="520">Start at step 314</text>
<circle cx="417" cy="513" r="6" fill="#ff8553" stroke="#ffdfbd" stroke-width="2"/>
<text x="520" y="520">Same next prey</text>
<path d="M665 513h30" stroke="#aac6c1" stroke-dasharray="5 4" stroke-width="2"/>
<text x="767" y="520">Food axis</text></g></g></svg>''')
(HERE / 'G04.svg').write_text('\n'.join(parts)+'\n',encoding='utf-8',newline='\n')
