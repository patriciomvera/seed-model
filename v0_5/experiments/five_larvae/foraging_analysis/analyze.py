"""Build the five-larva foraging evidence tables without modifying the pilot."""

import argparse
from collections import Counter
import csv
import gzip
import hashlib
import json
import math
from pathlib import Path
import platform
import re
from statistics import median
from time import perf_counter

import numpy as np
import scipy
from v0_5.experiments.five_larvae import run

from .reconstruct import EPSILON, replay, require


EXPECTED = {'000': (53, 42, 2, 1), '001': (55, 38, 2, 1), '002': (52, 39, 2, 1), '003': (46, 32, 1, 1)}


def hashes(root, paths):
    return {p: hashlib.sha256((root / p).read_bytes()).hexdigest() for p in paths}


def csv_file(path, rows):
    fields = list(dict.fromkeys(k for row in rows for k in row))
    with path.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def verify(pilot):
    results = pilot / 'results'
    inputs = ['PROTOCOL.md', 'RESULTS.md', 'run.py', 'world.py', 'analysis.py', 'replay.html', 'config.json',
              *[f'results/{name}' for name in ('freeze.json', 'traces.json.gz', 'simulation.json', 'render.json',
                                              'individuals.csv', 'cases.json', 'playback.html', 'browser-qa.json')]]
    manifest = {'sha256_file_bytes': hashes(pilot, inputs)}
    traces = json.loads(gzip.decompress((results / 'traces.json.gz').read_bytes()))
    freeze = json.loads((results / 'freeze.json').read_bytes())
    frozen = run.source_receipt()
    require(frozen == {k: freeze[k] for k in frozen}, 'Frozen configuration, cases or source hashes differ')
    simulation = json.loads((results / 'simulation.json').read_bytes())
    manifest['freeze_canonical_sha256'] = run.digest(freeze)
    manifest['trace_canonical_sha256'] = run.digest(traces)
    manifest['frozen_baseline'] = frozen['config']['baseline']
    require(manifest['trace_canonical_sha256'] == simulation['trace_sha256'], 'Canonical trace hash differs')
    case_records = freeze['cases']['pilot']
    require(set(traces) == {f'{case}-{arm}' for case in EXPECTED for arm in 'BC'}, 'Case/arm keys differ')
    text = (results / 'playback.html').read_text(encoding='utf-8')
    match = re.search(r'^const data=(.+);$', text, re.MULTILINE)
    require(match is not None, 'Original playback payload is missing')
    viewer = json.loads(match[1])
    require(viewer['horizon'] == 1024, 'Playback horizon differs')
    viewers = {e['id']: e['arms'] for e in viewer['cases']}
    windows = {}
    role_map = []
    for case in case_records:
        ident = case['case_id']
        b, c = (traces[f'{ident}-{a}'] for a in 'BC')
        require(b['initial_digest'] == c['initial_digest'] and b['frames'][0] == c['frames'][0], f'{ident} births differ')
        caps, alive, windows[ident] = [], [], {}
        for a, record in zip('BC', (b, c)):
            raw = record['frames']
            require(len(raw) == 1025 and record['ids'] == list('12345'), f'{ident}-{a} roles or transitions differ')
            require(all(len(row['bodies']) == 5 for row in raw), f'{ident}-{a} body count differs')
            view = viewers[ident][a]['frames']
            require(len(view) == len(raw), f'{ident}-{a} playback length differs')
            catches = [0] * 5
            for step, (source, screen) in enumerate(zip(raw, view)):
                require(source.get('claims', []) == screen['claims'], f'{ident}-{a} playback claims differ at {step}')
                for claim in screen['claims']:
                    catches[claim['winner']] += 1
                for i, own in enumerate(source['bodies']):
                    require(screen['bodies'][i] == [round(v, 6) for v in own[:4]] + [own[4], catches[i]],
                            f'{ident}-{a} playback body differs at {step}')
                require(screen['prey'] == [[round(x, 6), round(y, 6), av, wait] for x, y, av, wait in source['prey']],
                        f'{ident}-{a} playback prey differs at {step}')
            caps.append(sum(catches))
            alive.append(sum(o[4] for o in raw[-1]['bodies']))
            windows[ident][a] = next((t-1 for t, f in enumerate(raw) if not all(o[4] for o in f['bodies'])), 1024)
        require(tuple(caps + alive) == EXPECTED[ident], f'{ident} handoff totals differ: {caps + alive}')
        windows[ident]['common'] = min(windows[ident].values())
        for i, pose in enumerate(case['poses']):
            role_map.append({'case': ident, 'id': i+1, 'raw_index': i, 'x': pose[0], 'y': pose[1],
                             'heading_rad': pose[2], 'private_seed': str(case['controller_seeds'][i]),
                             'paired_allocation_seed': str(case['allocation_seed']), 'food': case['food_hue']})
    require(all(w['common'] == 191 for w in windows.values()), f'Common exposure differs: {windows}')
    manifest['verified_windows'] = windows
    manifest['seed_role_mapping'] = role_map
    manifest['runtime_versions'] = {'python': platform.python_version(), 'numpy': np.__version__, 'scipy': scipy.__version__}
    return case_records, traces, manifest, inputs


def encounter(row, length):
    target = row['ongoing']
    dx, dy = (v - c for v, c in zip(row['positions'][target], row['center']))
    bearing = abs(math.degrees(math.remainder(math.atan2(dy, dx) - row['heading'], math.tau)))
    winner = row['claims'].get(target)
    if winner is not None:
        outcome = 'capture' if winner == row['role'] else 'competitor_capture'
    elif target == row['target']:
        outcome = 'continue'
    elif row['target']:
        outcome = 'switch'
    elif row['positive_approach']:
        outcome = 'unresolved'
    else:
        outcome = 'interrupt'
    clean = (target in row['visible'] and not (row['peer_contact'] or row['wall_contact'] or row['wall_avoid'])
             and row['authority'] == 'proposal' and outcome != 'competitor_capture')
    retained = ('step', 'role', 'issued_forward', 'issued_turn', 'actual_turn', 'displacement_bl', 'closing_bl', 'mode',
                'policy_source', 'authority', 'peer_block', 'peer_contact', 'wall_contact', 'wall_avoid')
    return {**{k: row[k] for k in retained}, 'prior_target': target, 'directed_target': row['target'],
            'realized_target': row['realized'], 'target_bins': row['visible'].get(target, 0), 'outcome': outcome,
            'target_capture_winner': winner, 'clean': clean, 'reserve_before': row['before_reserve'],
            'distance_bl': math.hypot(dx, dy) / length, 'unsigned_bearing_deg': bearing,
            'new_peers': '|'.join(str(i+1) for i in sorted(row['onsets'])), 'simultaneous': len(row['onsets']) > 1,
            'occlusion': row.get('occlusion'), **row.get('branch', {})}


def delays(event, timeline):
    if event['outcome'] != 'interrupt':
        return
    step = event['step']
    target = event['prior_target']
    future = timeline[step:]
    for suffix in ('any', 'same'):
        found = None
        for row in future:
            own = {p for p, winner in row['claims'].items() if winner == row['role']}
            if row['realized'] is not None:
                own.add(row['realized'])
            if own and (suffix == 'any' or target in own):
                found = row['step'] - step
                break
        event[f'return_{suffix}_delay'] = found
        event[f'return_{suffix}_censored'] = found is None
        event[f'return_{suffix}_followup'] = len(future) if found is None else found


def match_controls(events, candidates, timeline):
    fields = {'distance_bl': 1., 'unsigned_bearing_deg': 30., 'reserve_before': .2}
    used, matched = set(), []
    for event in events:
        if not event['clean'] or event['outcome'] == 'unresolved':
            event['match_status'] = 'ineligible'
            continue
        scored = []
        for c in candidates:
            if c['step'] in used or c['prior_target'] != event['prior_target']:
                continue
            diffs = [abs(event[k] - c[k]) / caliper for k, caliper in fields.items()]
            if all(d <= 1 for d in diffs):
                scored.append((sum(d*d for d in diffs), c['step'], c))
        if not scored:
            event['match_status'] = 'no_match_within_calipers'
            continue
        score, step, control = min(scored)
        used.add(step)
        event['match_status'] = 'matched'
        event['matched_control_step'] = step
        event['matched_control_outcome'] = control['outcome']
        event['match_score'] = score
        control = {**control, 'matched_onset_step': event['step']}
        delays(control, timeline)
        matched.append(control)
    return matched


def rate(a, b):
    return a / b if b else None


def early_metrics(case, arm, length, series):
    outputs, evidence = [], []
    for timeline in zip(*series):
        idx = timeline[0]['role']
        candidates = [encounter(r, length) for r in timeline if 'ongoing' in r]
        onsets = [e for e in candidates if e['new_peers']]
        controls = [e for e in candidates if not e['new_peers'] and e['clean'] and e['outcome'] != 'unresolved']
        for event in onsets:
            delays(event, timeline)
        matched = match_controls(onsets, controls, timeline) if arm == 'C' else []
        evidence.extend({'case': case, 'arm': arm, 'row_type': label, **event}
                        for label, batch in (('peer_onset', onsets), ('matched_no_onset', matched)) for event in batch)
        classified = [e for e in onsets if e['clean'] and e['outcome'] != 'unresolved']
        first = timeline[0]
        early = {'case': case, 'arm': arm, 'id': idx, 'primary_exposure': len(timeline),
                 't1_visible_prey': len(first['visible']), 't1_nearest_visible_bl': first['nearest_visible_bl'],
                 'first_opportunity': next((r['step'] for r in timeline if r['visible']), None),
                 'opportunities_t1_20': sum(bool(r['visible']) for r in timeline[:20]),
                 'prey_opportunity_transitions': sum(bool(r['visible']) for r in timeline),
                 'prey_by_transition_opportunities': sum(len(r['visible']) for r in timeline),
                 'first_realized_pursuit': next((r['step'] for r in timeline if r['realized']), None),
                 'issued_approaches': sum(r['positive_approach'] for r in timeline),
                 'unresolved_issued_approaches': sum(r['positive_approach'] and not r['target'] for r in timeline),
                 'identified_pursuit_commands': sum(r['target'] is not None for r in timeline),
                 'realized_pursuits': sum(r['realized'] is not None for r in timeline),
                 'moving_transitions': sum(r['displacement_bl'] > EPSILON for r in timeline),
                 'pursuit_rate_per_opportunity': rate(sum(r['realized'] is not None for r in timeline), sum(bool(r['visible']) for r in timeline)),
                 'early_captures': sum(w == idx for r in timeline for w in r['claims'].values()),
                 'peer_blocks': sum(r['peer_block'] for r in timeline), 'common_end_reserve': timeline[-1]['reserve'],
                 'eligible_ongoing_hunts': len(candidates), 'peer_onsets': len(onsets), 'clean_denominator': len(classified),
                 'total_interruptions': sum(e['outcome'] == 'interrupt' for e in onsets),
                 'unresolved_onsets': sum(e['outcome'] == 'unresolved' for e in onsets),
                 'clean_interruptions': sum(e['outcome'] == 'interrupt' for e in classified),
                 'clean_switches': sum(e['outcome'] == 'switch' for e in classified),
                 'clean_interrupt_rate': rate(sum(e['outcome'] == 'interrupt' for e in classified), len(classified)),
                 'matched_controls': len(matched), 'clean_onsets_without_match': len(classified)-len(matched),
                 'matched_onset_interruptions': sum(e['match_status'] == 'matched' and e['outcome'] == 'interrupt' for e in classified),
                 'matched_control_interruptions': sum(e['outcome'] == 'interrupt' for e in matched)}
        for suffix in ('any', 'same'):
            for label, events in (('', onsets), ('clean_', classified)):
                observed = [e[f'return_{suffix}_delay'] for e in events if e.get(f'return_{suffix}_delay') is not None]
                early[f'{label}return_{suffix}_median_observed'] = median(observed) if observed else None
                early[f'{label}return_{suffix}_observed'] = len(observed)
                early[f'{label}return_{suffix}_censored'] = sum(e.get(f'return_{suffix}_censored', False) for e in events)
        outputs.append(early)
    return outputs, evidence


def join_outcomes(individuals, traces, pilot):
    with (pilot / 'results' / 'individuals.csv').open(newline='', encoding='utf-8') as stream:
        reference = {(r['case'], r['arm'], int(r['role'])): r for r in csv.DictReader(stream)}
    require(len(reference) == 40, 'Original individual table should have 40 rows')
    for row in individuals:
        key = (row['case'], row['arm'], row['id'])
        ident, arm, i = key
        frames = traces[f'{ident}-{arm}']['frames']
        totals = Counter()
        cutoff = row['primary_exposure']
        for step, f in enumerate(frames[1:], 1):
            if step > cutoff and frames[step-1]['bodies'][i-1][4]:
                totals['solo_transitions' if sum(b[4] for b in frames[step-1]['bodies']) == 1 else 'shared_transitions'] += 1
            for claim in f['claims']:
                if claim['winner'] + 1 != i:
                    continue
                totals[claim['prey']] += 1
                if step > cutoff:
                    totals['solo' if sum(b[4] for b in frames[step-1]['bodies']) == 1 else 'shared'] += 1
        end = frames[-1]['bodies'][i-1]
        row.update(final_reserve=end[3], survivor_1024=end[4], total_captures=totals['prey-0']+totals['prey-1'],
                   exhaustion=next((step for step, f in enumerate(frames) if not f['bodies'][i-1][4]), None),
                   later_alone_captures=totals['solo'], later_shared_captures=totals['shared'],
                   later_alone_exposure=totals['solo_transitions'], later_shared_exposure=totals['shared_transitions'])
        old = reference[key]
        require(row['early_captures'] + totals['solo'] + totals['shared'] == row['total_captures'], f'{key} interval totals differ')
        require(row['total_captures'] == int(old['captures']) and totals['prey-0'] == int(old['prey_0'])
                and totals['prey-1'] == int(old['prey_1']) and end[3] == float(old['final_reserve'])
                and (row['exhaustion'] or None) == (int(old['exhaustion']) if old['exhaustion'] else None),
                f'{key} original individual outcomes differ')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    pilot = run.HERE
    start = perf_counter()
    cases, traces, inputs, paths = verify(pilot)
    inputs['definition_file_sha256'] = hashes(Path(__file__).parent, ['DEFINITIONS.md'])['DEFINITIONS.md']
    run.write_json(out / 'inputs.json', inputs)
    print('Verified frozen source, retained traces, paired births, counts, windows and embedded playback frames.', flush=True)
    individuals, episodes, summaries = [], [], []
    for case in cases:
        ident = case['case_id']
        windows = inputs['verified_windows'][ident]
        for arm in 'BC':
            trace = traces[f'{ident}-{arm}']
            length, series = replay(case, trace, windows['common'])
            own, encounters = early_metrics(ident, arm, length, series)
            individuals.extend(own)
            episodes.extend(encounters)
            print(f'{ident}-{arm} exact through 1024; early rows exported to memory', flush=True)
    csv_file(out / 'early_individuals.csv', individuals)
    csv_file(out / 'episodes.csv', episodes)
    join_outcomes(individuals, traces, pilot)
    csv_file(out / 'individuals.csv', individuals)
    for case in cases:
        ident = case['case_id']
        for arm in 'BC':
            rows = [i for i in individuals if i['case'] == ident and i['arm'] == arm]
            aggregate = ('opportunities_t1_20', 'prey_opportunity_transitions', 'identified_pursuit_commands', 'realized_pursuits',
                         'early_captures', 'common_end_reserve', 'peer_blocks', 'eligible_ongoing_hunts', 'peer_onsets',
                         'unresolved_onsets', 'total_interruptions', 'clean_denominator', 'clean_interruptions',
                         'matched_controls', 'clean_onsets_without_match', 'matched_onset_interruptions',
                         'matched_control_interruptions', 'total_captures', 'later_alone_captures', 'later_shared_captures',
                         'later_alone_exposure', 'later_shared_exposure')
            summary = {'case': ident, 'arm': arm, 'food': case['food_hue'], 'own_all_alive': inputs['verified_windows'][ident][arm],
                       'common_all_alive': inputs['verified_windows'][ident]['common'],
                       **{field: sum(r[field] for r in rows) for field in aggregate},
                       'survivors': sum(r['survivor_1024'] for r in rows)}
            summary['mean_common_end_reserve'] = summary.pop('common_end_reserve') / 5
            summary['clean_interrupt_rate'] = rate(summary['clean_interruptions'], summary['clean_denominator'])
            summaries.append(summary)
    csv_file(out / 'cases.csv', summaries)
    require(hashes(pilot, paths) == inputs['sha256_file_bytes'], 'Original inputs changed during analysis')
    require(len(individuals) == 40 and len(summaries) == 8, 'Evidence table cardinality mismatch')
    run.write_json(out / 'verification.json', {'verified': True, 'exact_factual_transition_count': 8192,
                   'exact_terminal_state_and_rng_signatures': 8, 'individual_outcomes_verified': 40,
                   'playback_frames_verified': 8200, 'unchanged_original_input_hashes': True,
                   'elapsed_seconds': perf_counter() - start, 'episode_rows': len(episodes),
                   'clean_matches': sum(e['row_type'] == 'matched_no_onset' for e in episodes)})


if __name__ == '__main__':
    main()
