"""Whole-case reserve inference, planned spatial summaries and exploratory movement."""
from __future__ import annotations
import hashlib
import math
from statistics import mean
import numpy as np
from .run import collect, read, atomic


def reserve(record):
    return [sum(row['organisms'][i]['energy'] for row in record['trace'])/record['horizon']
            for i in range(len(record['roles']))]


def bootstrap_indices(n, settings):
    digest = hashlib.sha256(f"{settings['bootstrap_domain']}/{settings['bootstrap_seed']}".encode()).hexdigest()
    rng = np.random.default_rng(int(digest[:16], 16))
    return rng.integers(n, size=(settings['bootstrap_resamples'], n))


def estimate(values, indices):
    a = np.asarray([np.nan if v is None else v for v in values], dtype=float)
    valid = np.isfinite(a); n = int(valid.sum())
    if not n:
        return {'mean': None, 'ci95': None, 'half_width': None, 'contributing_cases': 0, 'missing_cases': len(a)}
    if n != len(a):
        # Reuse whole-bundle index draws; missing cases remain absent, never zero.
        sampled = a[indices]; count = np.isfinite(sampled).sum(axis=1)
        draws = np.nansum(sampled, axis=1)[count > 0]/count[count > 0]
    else:
        draws = a[indices].mean(axis=1)
    lo, hi = np.quantile(draws, [.025, .975], method='linear')
    return {'mean': float(a[valid].mean()), 'ci95': [float(lo), float(hi)],
            'half_width': float((hi-lo)/2), 'contributing_cases': n, 'missing_cases': len(a)-n}


def dyadic_trace(left, right, starts, length, threshold):
    result = []; previous = [np.asarray(p[:2], dtype=float) for p in starts]
    for l, r in zip(left, right):
        own = [l, r]; pos = [np.asarray(o['pose'][:2]) for o in own]
        delta = [p-q for p, q in zip(pos, previous)]; norms = [float(np.linalg.norm(d)) for d in delta]
        previous = pos
        alive = not any(o['terminal'] for o in own)
        moving = alive and all(v > threshold*length for v in norms)
        alignment = float(np.clip(np.dot(*delta)/(norms[0]*norms[1]), -1, 1)) if moving else None
        result.append({'step': len(result)+1, 'eligible': alive,
            'separation': float(np.linalg.norm(pos[0]-pos[1])/length) if alive else None,
            'heading_cosine': math.cos(l['pose'][2]-r['pose'][2]) if alive else None,
            'displacement_body_lengths': [v/length for v in norms], 'both_moving': moving,
            'movement_alignment': alignment, 'pair_contact': any(o['contact'] for o in own),
            'energy': [o['energy'] for o in own], 'feeding': [o['fed_ids'] for o in own],
            'authority': [o['authority'] for o in own], 'exposure_rays': [o['exposure_rays'] for o in own]})
    return result


def movement_summary(rows, window, contact_free=False):
    window_rows = rows[:window]; alive = [r for r in window_rows if r['eligible']]
    eligible = [r for r in alive if not (contact_free and r['pair_contact'])]
    moving = [r for r in eligible if r['both_moving']]
    return {'window_timestamps': window, 'joint_alive_timestamps': len(alive),
        'contact_excluded_timestamps': len(alive)-len(eligible), 'eligible_timestamps': len(eligible),
        'both_moving_timestamps': len(moving), 'stationary_direction_timestamps': len(eligible)-len(moving),
        'both_moving_fraction': len(moving)/len(eligible) if eligible else None,
        'mean_separation': mean(r['separation'] for r in eligible) if eligible else None,
        'mean_heading_cosine': mean(r['heading_cosine'] for r in eligible) if eligible else None,
        'mean_movement_alignment': mean(r['movement_alignment'] for r in moving) if moving else None}


def summarize_case(c, case, worlds):
    h = c['horizon']; window = c['analysis']['early_window']; length = c['body']['length']
    if any(len(w['trace']) != h for w in worlds.values()):
        raise RuntimeError('missing synchronized timestamps')
    for w in worlds.values():
        for row in w['trace'][:window]:
            if any(o['terminal'] or o['energy'] < c['initial']['energy']-row['step']*c['metabolic_cost']-1e-12
                   for o in row['organisms']):
                raise RuntimeError('early-window survival/energy invariant violated')
    if window != 128 or c['initial']['energy']-window*c['metabolic_cost'] != .25:
        raise RuntimeError('fixed early energy invariant configuration changed')
    r = {k: mean(reserve(w)) for k, w in worlds.items()}
    traces = {}
    threshold = c['analysis']['movement_threshold_body_lengths']
    for condition in ('B', 'C'):
        rows = worlds[condition]['trace']
        traces[condition] = dyadic_trace([row['organisms'][0] for row in rows],
            [row['organisms'][1] for row in rows], case['poses'], length, threshold)
    traces['A_overlay'] = dyadic_trace([row['organisms'][0] for row in worlds['A1']['trace']],
        [row['organisms'][0] for row in worlds['A2']['trace']], case['poses'], length, threshold)
    prefix = next((i for i, (b, cv) in enumerate(zip(traces['B'], traces['C']))
                   if not b['eligible'] or not cv['eligible']), h)
    early = {k: {'all': movement_summary(v, window), 'contact_free': movement_summary(v, window, True)}
             for k, v in traces.items()}
    prefix_means = {k: mean(row['separation'] for row in traces[k][:prefix]) if prefix else None for k in ('B', 'C')}
    summary = {'case_id': case['case_id'], 'pair_reserve': r, 'C_minus_B': r['C']-r['B'],
        'B_minus_A_mean': r['B']-(r['A1']+r['A2'])/2, 'C_minus_A_mean': r['C']-(r['A1']+r['A2'])/2,
        'imbalance': {k: abs(reserve(worlds[k])[0]-reserve(worlds[k])[1]) for k in ('B', 'C')},
        'early_movement': early, 'early_C_minus_B_separation': early['C']['all']['mean_separation']-early['B']['all']['mean_separation'],
        'joint_alive_prefix': prefix, 'prefix_separation': prefix_means,
        'prefix_C_minus_B_separation': prefix_means['C']-prefix_means['B'] if prefix else None}
    return summary, traces


def analyze():
    c, frozen, root, records = collect()
    cases_manifest = read(root.parents[1]/'case_manifest.json')['cases']
    grouped = {}
    for r in records: grouped.setdefault(r['case_id'], {})[r['condition']] = r
    cases = []; all_traces = {}; individuals = []
    for case in cases_manifest:
        worlds = grouped[case['case_id']]
        summary, traces = summarize_case(c, case, worlds); cases.append(summary); all_traces[case['case_id']] = traces
        for condition, record in worlds.items():
            for i, outcome in enumerate(record['outcomes']):
                own = [row['organisms'][i] for row in record['trace']]
                ledger = c['initial']['energy']+sum(o['absorbed_energy']-o['metabolic_cost'] for o in own)-own[-1]['energy']
                if abs(ledger) > 1e-12:
                    raise RuntimeError('energy ledger mismatch')
                individuals.append({'case_id': case['case_id'], 'condition': condition,
                    **{k: v for k, v in outcome.items() if k != 'energy_history'}, 'energy_ledger_residual': ledger})
    indices = bootstrap_indices(len(cases), c['analysis'])
    fields = ('C_minus_B', 'B_minus_A_mean', 'C_minus_A_mean', 'early_C_minus_B_separation', 'prefix_C_minus_B_separation')
    estimates = {field: estimate([case[field] for case in cases], indices) for field in fields}
    movement = {}
    for condition in ('A_overlay', 'B', 'C'):
        movement[condition] = {}
        for filter_name in ('all', 'contact_free'):
            rows = [case['early_movement'][condition][filter_name] for case in cases]
            movement[condition][filter_name] = {
                'estimates': {field: estimate([r[field] for r in rows], indices) for field in
                              ('both_moving_fraction', 'mean_heading_cosine', 'mean_movement_alignment', 'mean_separation')},
                'denominators': {field: sum(r[field] for r in rows) for field in
                                 ('joint_alive_timestamps', 'contact_excluded_timestamps', 'eligible_timestamps',
                                  'both_moving_timestamps', 'stationary_direction_timestamps')}}
    movement_contrasts = {}
    for filter_name in ('all', 'contact_free'):
        movement_contrasts[filter_name] = {}
        for field in ('both_moving_fraction', 'mean_heading_cosine', 'mean_movement_alignment'):
            differences = []
            for case in cases:
                b = case['early_movement']['B'][filter_name][field]
                cv = case['early_movement']['C'][filter_name][field]
                differences.append(cv-b if b is not None and cv is not None else None)
            movement_contrasts[filter_name][field] = estimate(differences, indices)
    coverage = {'common_B_C': [sum(case['joint_alive_prefix'] >= step for case in cases) for step in range(1, c['horizon']+1)]}
    for condition in ('A_overlay', 'B', 'C'):
        coverage[condition] = [sum(all_traces[case['case_id']][condition][step-1]['eligible'] for case in cases)
                               for step in range(1, c['horizon']+1)]
    ranked = sorted(cases, key=lambda r: (r['C_minus_B'], r['case_id']))
    reps = dict(zip(('minimum', 'median_ranked', 'maximum'), (ranked[i]['case_id'] for i in (0, len(ranked)//2, len(ranked)-1))))
    survivors = {condition: sum(o['survivor'] for o in individuals if o['condition'] == condition) for condition in c['conditions']}
    analysis = {'status': 'complete formal reserve comparison; exploratory joint movement',
        'counts': {'bundles': len(cases), 'worlds': len(records), 'lives': len(individuals),
                   'expected_bundles': c['cases'], 'expected_worlds': 4*c['cases'], 'expected_lives': 6*c['cases']},
        'failed_executions': read(root/'failure.json') if (root/'failure.json').exists() else [],
        'executable_commit': frozen['executable_commit'], 'input_identity': frozen['input_identity'],
        'effective_configuration': c, 'planning': frozen['planning'], 'case_summaries': cases,
        'individual_outcomes': individuals, 'estimates': estimates, 'exploratory_movement': movement,
        'exploratory_C_minus_B_movement': movement_contrasts,
        'coverage_over_time': coverage, 'representatives': reps, 'survivors': survivors,
        'bootstrap': {**c['analysis'], 'unit': 'whole independent case bundle', 'draws_sha256': hashlib.sha256(indices.tobytes()).hexdigest()},
        'early_energy_invariant': 'all six lives per case alive through 128 with reserve at least .25',
        'max_energy_ledger_residual': max(abs(o['energy_ledger_residual']) for o in individuals)}
    atomic(root/'analysis.json', analysis); atomic(root/'observer_traces.json.gz', all_traces)
    report(root, analysis)
    return {k: analysis[k] for k in ('counts', 'estimates', 'survivors', 'representatives', 'max_energy_ledger_residual')}


def report(root, a):
    n = a['counts']['bundles']; primary = a['estimates']['C_minus_B']; lo, hi = primary['ci95']
    verdict = 'supports a negative total-visibility reserve difference' if hi < 0 else (
        'supports a positive total-visibility reserve difference' if lo > 0 else 'leaves the reserve difference unresolved (not equivalence)')
    lines = ['# EXP-002 formal reserve comparison — completed evaluation', '',
        f"Executable snapshot: `{a['executable_commit']}`. Input identity: `{a['input_identity']}`.", '',
        f"Completed {n}/{n} bundles, {4*n}/{4*n} worlds, {6*n}/{6*n} lives, horizon 1,024; no optional stopping.",
        f"Recorded execution failures: {a['failed_executions']}. Max energy-ledger residual: {a['max_energy_ledger_residual']}.", '',
        '## Primary reserve inference', '',
        f"Mean C-minus-B = {primary['mean']:+.6f}; paired whole-case percentile 95% interval [{lo:+.6f}, {hi:+.6f}].",
        f"Achieved interval half-width {primary['half_width']:.6f}, planning target .05. The interval {verdict}.",
        '20,000 whole-bundle resamples; no frame/organism pseudo-replication. Zero reserve tails are included.',
        'The eight pilot cases informed planning SD, not the evaluation mean. Small-pilot uncertainty remains:',
        't-based N at s, 1.25s, 1.5s was 44, 67, 95; only 44 new bundles ran. Precision planning is not power or equivalence.', '',
        '| Endpoint | Mean | Nominal percentile 95% interval | Contributing / missing cases |',
        '|---|---:|---|---|']
    for name, result in a['estimates'].items():
        lines.append(f"| {name} | {result['mean']} | {result['ci95']} | {result['contributing_cases']} / {result['missing_cases']} |")
    lines += ['', '## Planned spatial results and coverage', '',
        'The fixed window uses post-transition 1..128, distinct from the retained D3 common joint-alive prefix.',
        'The early energy/survival invariant passed for every life. Cases have equal weight, not pooled frames.',
        f"Prefix lengths range {min(r['joint_alive_prefix'] for r in a['case_summaries'])}–{max(r['joint_alive_prefix'] for r in a['case_summaries'])}.",
        'All timestamp coverage counts are in analysis.json. Terminal bodies are excluded from behavioral proximity.',
        'Spatial and movement intervals are nominal, not simultaneous family-wide guarantees; they cannot rescue reserve inference.', '',
        '| Case | A1 R | A2 R | B R | C R | C-B | B imbalance | C imbalance | Early spacing C-B | Joint prefix |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in a['case_summaries']:
        p = r['pair_reserve']
        lines.append(f"| {r['case_id']} | {p['A1']:.5f} | {p['A2']:.5f} | {p['B']:.5f} | {p['C']:.5f} | {r['C_minus_B']:+.5f} | {r['imbalance']['B']:.5f} | {r['imbalance']['C']:.5f} | {r['early_C_minus_B_separation']:+.5f} | {r['joint_alive_prefix']} |")
    lines += ['', '## Exploratory dyadic movement', '',
        'Movement definitions were fixed before this fresh cohort, motivated by post-inspection V04-OBS-001.',
        'Heading similarity and realized displacement alignment are distinct. Stationary directions are undefined.',
        'Rows below average per-case summaries equally; raw denominators are reported, not used as independent replication.', '',
        '| Condition / filter | Both-moving fraction | Heading cosine | Moving alignment | Eligible / both moving / excluded contacts |',
        '|---|---|---|---|---|']
    for condition, filters in a['exploratory_movement'].items():
        for name, summary in filters.items():
            e, d = summary['estimates'], summary['denominators']
            lines.append(f"| {condition}/{name} | {e['both_moving_fraction']['mean']} | {e['mean_heading_cosine']['mean']} | {e['mean_movement_alignment']['mean']} | {d['eligible_timestamps']} / {d['both_moving_timestamps']} / {d['contact_excluded_timestamps']} |")
    positive = [r['case_id'] for r in a['case_summaries'] if r['C_minus_B'] > 0]
    nonaligned = [r['case_id'] for r in a['case_summaries']
                  if r['early_movement']['C']['all']['mean_movement_alignment'] is not None
                  and r['early_movement']['C']['all']['mean_movement_alignment'] <= 0]
    lines += ['', f"Counterexamples to a uniform reserve direction: positive C-B cases {positive}; other individual failures remain below.",
        f"Counterexamples to pervasive positive realized alignment in C: early mean alignment <= 0 in cases {nonaligned}.",
        'The minimum/median/maximum views and all-case atlas expose variation, not a uniform coordination verdict.',
        'Shared resources, geometric approach/avoidance, occlusion and mechanical obstruction remain unresolved explanations.',
        'Contact-free filtering conditions on an outcome; it is not a causal isolation of visibility.',
        'Matched solitary overlays lack shared depletion/contact, so they are a descriptive reference, not a pure null.',
        'Two organisms establish dyadic movement organization, not herd/shoal behavior. No recognition, cooperation,',
        'intentional following, learning contribution or adaptive benefit is identified. No post hoc quantitative analysis added.', '',
        '## Individual outcomes and exhaustion', '', f"Survivors: {a['survivors']}.", '',
        '| Case / condition / role | R | Terminal | Captures | First / last feeding | Absorbed | Contacts | Exposure |',
        '|---|---:|---|---:|---|---:|---:|---:|']
    for o in a['individual_outcomes']:
        fed = o['feeding_steps']
        lines.append(f"| {o['case_id']}/{o['condition']}/{o['role']} | {o['R']:.5f} | {o['terminal_step'] or 'survived'} | {o['captures']} | {fed[0] if fed else 'none'} / {fed[-1] if fed else 'none'} | {o['absorbed_energy']:.5f} | {o['contact_transitions']} | {o['exposure_rays']} |")
    exhausted = [o for o in a['individual_outcomes'] if not o['survivor']]
    unfed = [o for o in exhausted if not o['captures']]
    lines += ['', f"{len(exhausted)} exhausted; {len(unfed)} had no feeding. Unfed exhaustion is expected at .75/(1/256)=192.",
        'Fed lives must be read through absorbed energy, capped saturation and time since final feeding, not capture count alone.',
        'Complete energy histories and feed/contact/authority events remain in checkpoints and synchronized playback.', '',
        '## Effective configuration and limitations', '',
        'Unchanged corrected organism, arena 12×10, two prey, yield .25, delay eight unavailable transitions,',
        'initial energy .75, metabolism 1/256, cap 1, horizon 1024. Full settings/source/runtime hashes accompany the seal.',
        'Common angular support broadens silhouettes; conservative polygon rollback differs from historical disc sliding',
        'and can impede movement. Finite angular probes, no biological time calibration, mortality-dependent later',
        'coverage and unresolved perceptual categories limit interpretation. Contact marks pair rejection, not all wall obstruction.',
        'No resources changed, no pilot pooling, migration, new controller, social reward or sweep. This comparison does not close v0.4.', '',
        '## Reproduction and views', '',
        f"Declared representatives: {a['representatives']} (ranks 0, floor(N/2), N-1, ties by case ID).",
        'views/overview.svg: all-case paths; views/synchronized.html: all-case index; views/representatives.html: detailed cases.',
        'Open downloaded HTML locally. Each case page is self-contained; preserve its neighboring pages for index navigation.',
        'See PROTOCOL.md for commands. At the results commit retain execution_record.json and do not reseal.',
        'Run --evaluate --workers 4 to validate/reuse completed checkpoints, then --validate --analyze --render.',
        'collection_sessions.json records measured collection runtime and worker counts. Checkpoint gzip limits storage.', '']
    (root/'REPORT.md').write_text('\n'.join(lines), encoding='utf-8', newline='\n')
