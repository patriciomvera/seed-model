"""Validate the world-space reconstruction used for the viewer's food memories."""
from analyze import read
import math, argparse
from pathlib import Path

def verify(folder):
    total = 0
    largest = 0.
    for record in read(folder):
        runs = record['runs']
        for side, segments in runs.items():
            start = segments['pre']['initial']['state']['poses'][0]
            heading = start['heading']
            for arm, r in segments.items():
                opening = r['initial']['state']['controllers'][0]
                for f in [opening, *r['frames']]:
                    a = f['anchor']
                    if a is None:
                        continue
                    total += 1
                    t = a['updated_transition']
                    source = side
                    if t <= 512 and arm in ('place', 'swap'):
                        source = 'C' if side == 'B' else 'B'
                    seg = 'pre' if t <= 512 else arm
                    offset = 0 if t <= 512 else 512
                    remembered = runs[source][seg]['frames'][t-offset-1]
                    assert remembered['t'] == t and remembered['gain'] > 0
                    x = start['x'] + a['x'] * math.cos(heading) - a['y'] * math.sin(heading)
                    y = start['y'] + a['x'] * math.sin(heading) + a['y'] * math.cos(heading)
                    largest = max(largest, math.dist((x,y),remembered['pose'][:2]))
    print('Place records', total, 'largest distance', largest)
    assert largest < 1e-8

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', type=Path, required=True)
    verify(parser.parse_args().data)
