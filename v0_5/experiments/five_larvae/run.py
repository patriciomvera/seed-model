"""Freeze, collect and reproduce the four matched five-larva worlds."""

import argparse
import ctypes
from dataclasses import asdict, replace
import gzip
import hashlib
import json
import math
from pathlib import Path
import platform
import sys
from time import perf_counter

import numpy as np
import scipy
from v0_4.experiments.exp_007b_peer_visibility import run as historical
from v0_4.reference.pose import BodyPose
from v0_4.seed_model.controller import birth

from .world import transition

HERE = Path(__file__).resolve().parent
INHERITED = historical.config()
CONFIG = json.loads((HERE / 'config.json').read_text(encoding='utf-8'))
ARMS = {'B': False, 'C': True}
APPEARANCE = historical.original.part_a.prior.appearance


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(encoded(value)).hexdigest()


def cases(partition):
    hues = CONFIG['food_assignments'] if partition == 'pilot' else ['red', 'green']
    result = []
    for index, hue in enumerate(hues):
        seeds = {key: int(hashlib.sha256(
            f"v05/five-larvae/{CONFIG['root_seed']}/{partition}/{index}/{key}".encode()
        ).hexdigest()[:16], 16) for key in ('initial', 'prey', 'allocation', *(f'role{i}' for i in range(1, 6)))}
        rng = np.random.default_rng(seeds['initial'])
        reflection = bool(rng.integers(2))
        centers = np.array(CONFIG['spawn_centers'], dtype=float)
        centers += rng.uniform(-CONFIG['spawn_jitter'], CONFIG['spawn_jitter'], size=centers.shape)
        headings = np.radians(rng.uniform(-CONFIG['heading_jitter_degrees'],
                                         CONFIG['heading_jitter_degrees'], len(centers)))
        headings[3:] = math.pi - headings[3:]
        if reflection:
            centers[:, 1] = INHERITED['world']['height'] - centers[:, 1]
            headings *= -1
        poses = np.column_stack((centers, headings))[rng.permutation(len(centers))].tolist()
        result.append({'case_id': f'{index:03d}' if partition == 'pilot' else f'ENG{index:03d}',
                       'food_hue': hue, 'reflection': reflection, 'poses': poses,
                       'phases': np.random.default_rng(seeds['prey']).uniform(0, 2 * math.pi, 2).tolist(),
                       'signs': [1, -1], 'seeds': seeds, 'allocation_seed': seeds['allocation'],
                       'controller_seeds': [seeds[f'role{i}'] for i in range(1, 6)]})
    return result


def initial_world(case):
    # Reuse EXP-007B construction of arena, prey and the retained L controller.
    config, state, reference, _, _, _, _ = historical.initial_world(INHERITED, case, 'L')
    poses = tuple(BodyPose(*pose) for pose in case['poses'])
    controllers = tuple(type(reference[0])(reference[0].memory_config, True, config.metabolic_cost)
                        for _ in poses)
    states = tuple(birth(controller, INHERITED['initial']['energy']) for controller in controllers)
    return (config, replace(state, poses=poses, controllers=states), controllers,
            tuple(np.random.default_rng(seed) for seed in case['controller_seeds']),
            np.random.default_rng(case['allocation_seed']), APPEARANCE(INHERITED, case))


def frame(state, config):
    return {'bodies': [[p.x, p.y, p.heading, own.energy, not own.terminal]
                       for p, own in zip(state.poses, state.controllers)],
            'prey': [[*p.position(state.completed, config.moving),
                      p.available, p.reappears_at_step] for p in state.prey]}


def life(case, arm, horizon, observer_ids=None):
    config, state, controllers, rngs, allocation, appearance = initial_world(case)
    initial = digest({'state': asdict(state), 'private_rngs': [r.bit_generator.state for r in rngs],
                      'allocation_rng': allocation.bit_generator.state})
    frames = [frame(state, config)]
    for _ in range(horizon):
        state, events = transition(state, config, controllers, rngs, allocation, appearance, ARMS[arm])
        frames.append({**frame(state, config), **events})
    final = digest({'state': asdict(state), 'private_rngs': [r.bit_generator.state for r in rngs],
                    'allocation_rng': allocation.bit_generator.state})
    return {'case_id': case['case_id'], 'arm': arm, 'initial_digest': initial, 'final_digest': final,
            'frames': frames, 'ids': observer_ids or [str(i + 1) for i in range(len(controllers))]}


def write_json(path, value):
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    temporary.replace(path)


def source_receipt():
    inherited_paths = list((historical.ROOT / 'v0_4' / 'seed_model').rglob('*.py'))
    inherited_paths += list((historical.ROOT / 'v0_4' / 'reference').rglob('*.py'))
    for directory in historical.HERE.parent.iterdir():
        if directory.is_dir():
            inherited_paths.extend(directory.rglob('*.py'))
    sources = sorted({*inherited_paths, historical.HERE / 'config.json',
                      *HERE.glob('*.py'), HERE / 'config.json', HERE / 'PROTOCOL.md', HERE / 'replay.html'})
    return {'config': CONFIG, 'historical_config': INHERITED,
            'cases': {partition: cases(partition) for partition in ('pilot', 'engineering')},
            'sources': {str(path.relative_to(HERE.parents[2])).replace('\\', '/')
                        if path.is_relative_to(HERE.parents[2]) else str(path.relative_to(historical.ROOT)).replace('\\', '/'):
                        hashlib.sha256(path.read_bytes().replace(b'\r\n', b'\n')).hexdigest() for path in sources}}


def peak_memory():
    if sys.platform != 'win32':
        import resource
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return {'peak_rss_bytes': peak * (1 if sys.platform == 'darwin' else 1024)}

    class Counters(ctypes.Structure):
        _fields_ = [('size', ctypes.c_ulong), ('faults', ctypes.c_ulong)] + [
            (name, ctypes.c_size_t) for name in ('peak', 'working', 'quota_peak_paged', 'quota_paged',
                                                'quota_peak_nonpaged', 'quota_nonpaged', 'pagefile', 'page_peak')]

    counters = Counters()
    counters.size = ctypes.sizeof(counters)
    ctypes.windll.kernel32.GetCurrentProcess.restype = ctypes.c_void_p
    handle = ctypes.windll.kernel32.GetCurrentProcess()
    if ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(handle), ctypes.byref(counters), counters.size):
        return {'peak_working_set_bytes': counters.peak}
    return {}


def collect(output, receipt):
    results = {}
    timings = {}
    start = perf_counter()
    for case in receipt['cases']['pilot']:
        case_id = case['case_id']
        for arm in ARMS:
            key = f'{case_id}-{arm}'
            began = perf_counter()
            results[key] = life(case, arm, CONFIG['horizon'])
            timings[key] = perf_counter() - began
            print(f'{key} simulated in {timings[key]:.3f} s', flush=True)
    simulation = perf_counter() - start
    storage_start = perf_counter()
    temporary = output / 'traces.json.gz.tmp'
    temporary.write_bytes(gzip.compress(encoded(results), mtime=0))
    temporary.replace(output / 'traces.json.gz')
    write_json(output / 'simulation.json', {'seconds': simulation, 'world_seconds': timings,
               'trace_write_seconds': perf_counter() - storage_start, 'trace_sha256': digest(results),
               'workers': 1, 'python': platform.python_version(), 'numpy': np.__version__,
               'scipy': scipy.__version__, 'host': platform.platform(), **peak_memory()})


def main():
    from .analysis import publish
    from .engineering import validate

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['check', 'freeze', 'simulate', 'render'])
    parser.add_argument('--out', type=Path, default=HERE / 'results')
    args = parser.parse_args()
    output = args.out.resolve()
    if args.command == 'check':
        print(json.dumps(validate(), indent=2))
        return
    receipt = source_receipt()
    if args.command == 'freeze':
        output.mkdir(parents=True, exist_ok=True)
        receipt['engineering'] = validate()
        path = output / 'freeze.json'
        if path.exists() and json.loads(path.read_bytes()) != receipt:
            raise RuntimeError('Freeze differs. Use a new output directory.')
        write_json(path, receipt)
        print(f'Frozen {digest(receipt)}', flush=True)
        return
    frozen = json.loads((output / 'freeze.json').read_bytes())
    if receipt != {key: frozen[key] for key in receipt}:
        raise RuntimeError('Source or configuration differs from freeze')
    if args.command == 'simulate':
        if (output / 'traces.json.gz').exists():
            raise RuntimeError('Completed traces already exist. Use a new output directory to repeat.')
        collect(output, frozen)
    else:
        traces = json.loads(gzip.decompress((output / 'traces.json.gz').read_bytes()))
        simulation = json.loads((output / 'simulation.json').read_bytes())
        if digest(traces) != simulation['trace_sha256']:
            raise RuntimeError('Trace digest mismatch')
        publish(output, traces, receipt)


if __name__ == '__main__':
    main()
