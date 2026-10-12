"""Separate, dynamic-count collection reusing the unchanged corrected simulator."""
from __future__ import annotations
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import hashlib
import json
import platform
from pathlib import Path
import subprocess
import sys
import time
import numpy as np
import scipy
from scipy.stats import t

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from v0_4.experiments.exp_001_shared_world_pilot.corrected import run as pilot

SCHEMA = 4
atomic, read, sha = pilot.atomic, pilot.read, pilot.sha
life, scene, make_case, initial_world = pilot.life, pilot.scene, pilot.make_case, pilot.initial_world


def config():
    return read(HERE / 'config.json')


def precision_n(s, half_width=.05):
    return next(n for n in range(2, 100000) if t.ppf(.975, n-1)*s/np.sqrt(n) <= half_width)


def planning():
    source = pilot.HERE / 'results/2cf823311e90e44f625fdca58d631f8eaac5ce91ebedca7d5fa6749f9f7a4077/analysis.json'
    values = [r['C_minus_B'] for r in read(source)['case_summaries']]
    s = float(np.std(values, ddof=1))
    sizes = {str(factor): precision_n(factor*s) for factor in (1., 1.25, 1.5)}
    if len(values) != 8 or abs(s-.16287140557029836) > 1e-12 or list(sizes.values()) != [44, 67, 95]:
        raise RuntimeError('pilot planning estimate does not match reviewed handoff')
    return {'pilot_values': values, 'pilot_sample_sd': s, 'target_half_width': .05,
            't_precision_sample_sizes': sizes, 'pilot_analysis_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
            'decision': '44 fresh bundles; pilot not pooled; no optional stopping'}


def manifest(c):
    value = {'schema': SCHEMA, 'config_hash': sha(c), 'seed_domain': c['seed_domain'],
             'cases': [make_case(c, i) for i in range(c['cases'])]}
    return {**value, 'manifest_hash': sha(value)}


def runtime():
    return {'python': platform.python_version(), 'numpy': np.__version__, 'scipy': scipy.__version__}


def source_hashes():
    hashes = pilot.source_hashes()  # Includes the unchanged reused runner and all of its frozen dependencies.
    files = list(HERE.glob('*.py')) + [HERE/n for n in ('config.json', 'case_manifest.json', 'PROTOCOL.md', 'planning.json')]
    hashes.update({p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    return dict(sorted(hashes.items()))


def identity(c, m):
    return sha({'schema': SCHEMA, 'configuration': c, 'manifest': m, 'sources': source_hashes(), 'runtime': runtime()})


def prepare():
    c = config(); plan = planning()
    if c['cases'] != plan['t_precision_sample_sizes']['1.0']:
        raise RuntimeError('configuration does not use fixed planning N')
    atomic(HERE/'planning.json', plan)
    m = manifest(c); atomic(HERE/'case_manifest.json', m)
    frozen = {'schema': SCHEMA, 'config': c, 'manifest_hash': m['manifest_hash'], 'source_hashes': source_hashes(),
              'runtime': runtime(), 'input_identity': identity(c, m), 'planning': plan,
              'stopping_rule': f"{c['cases']} bundles, {4*c['cases']} worlds, {6*c['cases']} lives, {c['horizon']} transitions"}
    atomic(HERE/'execution_snapshot.json', frozen)
    return frozen['input_identity']


def seal():
    frozen = read(HERE/'execution_snapshot.json'); c = config(); m = read(HERE/'case_manifest.json')
    if frozen['input_identity'] != identity(c, m):
        raise RuntimeError('prepared sources changed')
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    for path, digest in frozen['source_hashes'].items():
        data = subprocess.check_output(['git', 'show', f'{commit}:{path}'], cwd=ROOT)
        if hashlib.sha256(data).hexdigest() != digest:
            raise RuntimeError(f'uncommitted runtime input: {path}')
    atomic(HERE/'execution_record.json', {'executable_commit': commit, **frozen})
    return commit


def verified_inputs():
    c = config(); m = read(HERE/'case_manifest.json'); frozen = read(HERE/'execution_record.json')
    if m != manifest(c) or frozen['input_identity'] != identity(c, m):
        raise RuntimeError('incompatible executable/configuration/manifest/runtime identity')
    return c, m, frozen


def root_for(frozen):
    return HERE/'results'/frozen['input_identity']


def required(c, m, frozen, case, condition):
    return {**pilot.required(c, m, frozen, case, condition), 'schema': SCHEMA}


def validate(path, expected):
    record = pilot.validate(path, expected)
    if len(record['outcomes']) != len(record['roles']):
        raise RuntimeError('outcome role count mismatch')
    for i, outcome in enumerate(record['outcomes']):
        own = [r['organisms'][i] for r in record['trace']]
        energy = [o['energy'] for o in own]
        if not all(np.isfinite(e) and 0 <= e <= 1 for e in energy):
            raise RuntimeError('invalid energy')
        if any(o['terminal'] and o['energy'] != 0 for o in own):
            raise RuntimeError('nonzero terminal tail')
        first = next((j for j, o in enumerate(own) if o['terminal']), None)
        if first is not None and not all(o['terminal'] for o in own[first:]):
            raise RuntimeError('terminal state resurrected')
        if outcome['role'] != record['roles'][i] or abs(outcome['R']-sum(energy)/record['horizon']) > 1e-12:
            raise RuntimeError('restricted reserve or role mismatch')
        if energy != outcome['energy_history']:
            raise RuntimeError('energy history mismatch')
        if not all(len(o['pose']) == 3 and all(np.isfinite(v) for v in o['pose']) for o in own):
            raise RuntimeError('invalid pose')
    return record


def run(max_worlds=None, workers=1):
    c, m, frozen = verified_inputs(); root = root_for(frozen); jobs = []; reused = 0
    for case in m['cases']:
        for condition in c['conditions']:
            path = root/'checkpoints'/f'{case["case_id"]}_{condition}.json.gz'
            req = required(c, m, frozen, case, condition)
            if path.exists():
                validate(path, req); reused += 1
            else:
                jobs.append((case, condition, path, req))
    if max_worlds is not None:
        jobs = jobs[:max_worlds]
    start = time.perf_counter(); done = 0
    with ProcessPoolExecutor(max_workers=workers) as pool:
        pending = {pool.submit(life, c, case, cond): (case, cond, path, req) for case, cond, path, req in jobs}
        for future in as_completed(pending):
            case, condition, path, req = pending[future]
            try:
                record = future.result()
            except Exception as exc:
                atomic(root/'failure.json', {'case_id': case['case_id'], 'condition': condition, 'error': repr(exc)})
                raise
            atomic(path, {**req, 'complete': True, 'record': record, 'record_integrity': sha(record)})
            validate(path, req); done += 1
            print(f'completed {case["case_id"]}/{condition} ({done}/{len(jobs)} new; {reused} reused)', flush=True)
    elapsed = time.perf_counter()-start
    log = root/'collection_sessions.json'
    sessions = read(log) if log.exists() else []
    sessions.append({'new_worlds': done, 'reused_worlds': reused, 'workers': workers, 'wall_seconds': elapsed})
    atomic(log, sessions)
    return {'new_worlds': done, 'reused_worlds': reused, 'wall_seconds': elapsed}


def collect():
    c, m, frozen = verified_inputs(); root = root_for(frozen); records = []
    for case in m['cases']:
        for condition in c['conditions']:
            path = root/'checkpoints'/f'{case["case_id"]}_{condition}.json.gz'
            if not path.exists():
                raise RuntimeError(f'missing completed world: {path.name}')
            records.append(validate(path, required(c, m, frozen, case, condition)))
    n = c['cases']
    if len(records) != 4*n or sum(len(r['outcomes']) for r in records) != 6*n:
        raise RuntimeError(f'expected {4*n} worlds and {6*n} lives')
    return c, frozen, root, records


def main():
    parser = argparse.ArgumentParser()
    for flag in ('prepare', 'seal', 'evaluate', 'validate', 'analyze', 'render'):
        parser.add_argument('--'+flag, action='store_true')
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--max-worlds', type=int)
    args = parser.parse_args()
    if args.prepare: print('prepared', prepare())
    if args.seal: print('sealed executable', seal())
    if args.evaluate: print(run(args.max_worlds, args.workers))
    if args.validate:
        c, f, p, records = collect(); print('validated', len(records), 'worlds')
    if args.analyze:
        from v0_4.experiments.exp_002_shared_world_evaluation.analyze import analyze
        print(json.dumps(analyze(), indent=2))
    if args.render:
        from v0_4.experiments.exp_002_shared_world_evaluation.render import render
        render()


if __name__ == '__main__': main()
