"""Observer-only spacing, membership, displacement and life summaries."""

from collections import Counter
import csv
from itertools import combinations
import math
from statistics import mean
from time import perf_counter

from v0_4.reference.pose import BodyPose
from v0_4.seed_model.embodiment import overlaps, valid_pose

from .run import ARMS, CONFIG, encoded, initial_world, peak_memory, write_json


def groups(alive, distances, cutoff):
    sets = [{i} for i in alive]
    for (i, j), distance in distances.items():
        if distance <= cutoff:
            left = next(s for s in sets if i in s)
            right = next(s for s in sets if j in s)
            if left is not right:
                left.update(right)
                sets.remove(right)
    return sorted(tuple(sorted(s)) for s in sets)


def alignment(indices, directions):
    vectors = [directions[i] for i in indices if i in directions]
    if len(vectors) < 2:
        return None
    return math.hypot(*map(sum, zip(*vectors))) / len(vectors)


def observe(frames, length):
    rows = []
    cutoffs = [CONFIG['group_distance_bl'], *CONFIG['sensitivity_distance_bl']]
    for step, frame in enumerate(frames):
        bodies = frame['bodies']
        alive = [i for i, b in enumerate(bodies) if b[4]]
        distances = {(i, j): math.dist(bodies[i][:2], bodies[j][:2]) / length for i, j in combinations(alive, 2)}
        nearest = {i: min(d for pair, d in distances.items() if i in pair) for i in alive} if distances else {}
        memberships = [groups(alive, distances, d) for d in cutoffs]
        memberships_main = memberships[0]
        directions = {}
        if step:
            for i in alive:
                moved = [a-b for a, b in zip(bodies[i][:2], frames[step-1]['bodies'][i][:2])]
                speed = math.hypot(*moved)
                if speed / length > CONFIG['movement_epsilon_bl']:
                    directions[i] = [d / speed for d in moved]
        pair_blocks = sorted({i for event in frame.get('contacts', []) if event['phase'] == 'translation'
                              for pair in event['pairs'] for i in pair if i in alive
                              and abs(frame['actions'][i]['effective'][1]) - math.dist(
                                  bodies[i][:2], frames[step-1]['bodies'][i][:2]) > 1e-6 * length})
        rows.append({'step': step, 'alive': alive, 'nearest_bl': nearest, 'groups': memberships_main,
                     'sizes': [sorted(map(len, g), reverse=True) for g in memberships],
                     'moving': sorted(directions), 'whole_alignment': alignment(alive, directions),
                     'group_alignment': [alignment(g, directions) for g in memberships_main],
                     'pair_blocked': pair_blocks})
    return rows


def average(values):
    valid = [v for v in values if v is not None]
    return mean(valid) if valid else None


def summarize(rows):
    active = sum(len(r['alive']) for r in rows)
    moving = sum(len(r['moving']) for r in rows)
    return {'transitions': len(rows), 'nearest_bl': average([average(r['nearest_bl'].values()) for r in rows]),
            'partitions': dict(Counter('+'.join(map(str, r['sizes'][0])) or 'none' for r in rows)),
            'sensitivity': {str(d): dict(Counter('+'.join(map(str, r['sizes'][i])) or 'none' for r in rows))
                            for i, d in enumerate(CONFIG['sensitivity_distance_bl'], 1)},
            'whole_alignment': average([r['whole_alignment'] for r in rows]),
            'within_alignment': average([a for r in rows for a in r['group_alignment']]),
            'whole_alignment_frames': sum(r['whole_alignment'] is not None for r in rows),
            'within_alignment_components': sum(a is not None for r in rows for a in r['group_alignment']),
            'moving_body_transitions': moving, 'nonmoving_body_transitions': active - moving,
            'movement_coverage': moving / active if active else None,
            'pair_blocked_body_transitions': sum(len(r['pair_blocked']) for r in rows)}


def spells(rows):
    ongoing = {}
    for row in rows:
        members = {g for g in row['groups'] if len(g) > 1}
        for group in sorted(ongoing.keys() - members):
            start = ongoing.pop(group)
            yield {'roles': [i+1 for i in group], 'start': start, 'end': row['step']-1,
                   'duration': row['step']-start}
        for group in sorted(members - ongoing.keys()):
            ongoing[group] = row['step']
    for group, start in ongoing.items():
        end = rows[-1]['step']
        yield {'roles': [i+1 for i in group], 'start': start, 'end': end, 'duration': end-start+1}


def capture_index(frames, rows, length):
    items = []
    cutoff = CONFIG['group_distance_bl'] * length
    for step, frame in enumerate(frames[1:], 1):
        for claim in frame['claims']:
            winner = claim['winner']
            at_capture = frame['bodies'][winner][:2]
            neighbors = [i for i in rows[step]['alive'] if i != winner and
                         math.dist(frame['bodies'][i][:2], at_capture) <= cutoff]
            if not neighbors:
                continue
            end = min(step + CONFIG['capture_review_transitions'], len(rows)-1)
            nearby_after = {}
            for i in neighbors:
                duration = 0
                for next_frame in frames[step+1:end+1]:
                    a, b = next_frame['bodies'][winner], next_frame['bodies'][i]
                    if not (a[4] and b[4] and math.dist(a[:2], b[:2]) <= cutoff):
                        break
                    duration += 1
                nearby_after[str(i+1)] = duration
            items.append({'step': step, 'prey': claim['prey'], 'winner': winner+1,
                          'contenders': [i+1 for i in claim['eligible']], 'neighbors': [i+1 for i in neighbors],
                          'followup_available': end-step, 'continuous_after': nearby_after})
    return items


def verify_frames(frames, config):
    """Audit biological bookkeeping and physical state independently of rendering."""
    assert len(frames) == CONFIG['horizon'] + 1
    unavailable_until = [None] * 2
    for step, frame in enumerate(frames):
        assert len(frame['bodies']) == 5 and len(frame['prey']) == 2
        live = [BodyPose(*b[:3]) for b in frame['bodies'] if b[4]]
        assert all(valid_pose(config.world, p, config.body) for p in live)
        for a, b in combinations(live, 2):
            if math.dist(a.center, b.center) <= 2 * config.body.length:
                assert not overlaps(config.body.polygon(a), config.body.polygon(b))
        if not step:
            continue
        claims = frame['claims']
        assert len({c['prey'] for c in claims}) == len(claims)
        prior = frames[step-1]['bodies']
        for c in claims:
            assert c['winner'] in c['eligible'] and len(set(c['eligible'])) == len(c['eligible'])
            assert all(prior[i][4] for i in c['eligible'])
        for j, (_, _, available, respawn) in enumerate(frame['prey']):
            at_start = unavailable_until[j] is None or unavailable_until[j] <= step-1
            captured = any(c['prey'] == f'prey-{j}' for c in claims)
            assert not captured or at_start
            if at_start:
                unavailable_until[j] = step + 8 if captured else None
            assert available == (unavailable_until[j] is None) and respawn == unavailable_until[j]
        for i, (a, b) in enumerate(zip(prior, frame['bodies'])):
            offers = sum(c['winner'] == i for c in claims) * .25
            expected = min(1., max(0., a[3] - config.metabolic_cost) + offers)
            assert b[3] == expected and b[4] == (b[3] > 0)
            assert (frame['actions'][i] is not None) == a[4]
            if not a[4]:
                assert a == b


def publish(output, traces, receipt):
    started = perf_counter()
    all_cases = []
    individuals = []
    metrics = {}
    cases = receipt['cases']['pilot']
    assert set(traces) == {f'{case["case_id"]}-{arm}' for case in cases for arm in ARMS}
    for case in cases:
        ident = case['case_id']
        config, _, _, _, _, _ = initial_world(case)
        case_data = {'id': ident, 'hue': case['food_hue'], 'arms': {}}
        metrics[ident] = {'hue': case['food_hue']}
        windows = {}
        assert traces[f'{ident}-B']['initial_digest'] == traces[f'{ident}-C']['initial_digest']
        assert traces[f'{ident}-B']['frames'][0] == traces[f'{ident}-C']['frames'][0]
        for arm in ARMS:
            trace = traces[f'{ident}-{arm}']
            frames = trace['frames']
            verify_frames(frames, config)
            rows = observe(frames, config.body.length)
            windows[arm] = sum(len(row['alive']) == 5 for row in rows[1:])
            captures = capture_index(frames, rows, config.body.length)
            windows_by_alive = {str(n): summarize([r for r in rows[1:] if len(r['alive']) == n]) for n in range(6)}
            metrics[ident][arm] = {'exposure': windows[arm], 'by_alive': windows_by_alive,
                                   'lifetime': summarize(rows[1:]), 'spells': list(spells(rows[1:])),
                                   'nearby_captures': captures}
            for i in range(5):
                own = [frame['bodies'][i] for frame in frames[1:]]
                catches = [(step, c['prey']) for step, f in enumerate(frames[1:], 1) for c in f['claims'] if c['winner'] == i]
                individuals.append({'case': ident, 'arm': arm, 'role': i+1, 'captures': len(catches),
                    'prey_0': sum(p == 'prey-0' for _, p in catches), 'prey_1': sum(p == 'prey-1' for _, p in catches),
                    'exhaustion': next((step for step, b in enumerate(own, 1) if not b[4]), None),
                    'final_reserve': own[-1][3], 'mean_reserve': mean(b[3] for b in own),
                    'moving_transitions': sum(i in r['moving'] for r in rows[1:]),
                    'pair_blocked_transitions': sum(i in r['pair_blocked'] for r in rows[1:])})
            counts = [0] * 5
            replay_frames = []
            for f, row in zip(frames, rows):
                for c in f.get('claims', []):
                    counts[c['winner']] += 1
                replay_frames.append({'bodies': [[round(v, 6) for v in body[:4]] + [body[4], counts[i]]
                                                  for i, body in enumerate(f['bodies'])],
                                      'prey': [[round(x, 6), round(y, 6), av, wait] for x, y, av, wait in f['prey']],
                                      'groups': row['groups'], 'blocks': row['pair_blocked'], 'moving': row['moving'],
                                      'claims': f.get('claims', [])})
            case_data['arms'][arm] = {'frames': replay_frames, 'captures': captures}
            write_json(output / f'{ident}-{arm}-groups.json', rows)
        common = min(windows.values())
        metrics[ident]['common'] = {'transitions': common}
        for arm in ARMS:
            frames = traces[f'{ident}-{arm}']['frames']
            metrics[ident]['common'][arm] = summarize(observe(frames[:common+1], config.body.length)[1:])
        all_cases.append(case_data)
    write_json(output / 'cases.json', metrics)
    with (output / 'individuals.csv').open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(individuals[0]))
        writer.writeheader()
        writer.writerows(individuals)
    analysis_seconds = perf_counter() - started
    started = perf_counter()
    config, *_ = initial_world(cases[0])
    payload = {'cases': all_cases, 'horizon': CONFIG['horizon'], 'width': config.world.width,
               'height': config.world.height, 'vertices': config.body.local_vertices()}
    from .run import HERE
    template = (HERE / 'replay.html').read_text(encoding='utf-8')
    (output / 'playback.html').write_text(template.replace('@@DATA@@', encoded(payload).decode()), encoding='utf-8')
    write_json(output / 'render.json', {'analysis_seconds': analysis_seconds, 'html_seconds': perf_counter()-started,
                                        'html_bytes': (output / 'playback.html').stat().st_size, **peak_memory()})
    print(output / 'playback.html', flush=True)
