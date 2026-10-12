"""Exploratory feeding graphs from recorded EXP-002 capture events; no simulation."""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, median

import numpy as np
from scipy.stats import hypergeom

HERE = Path(__file__).resolve().parent
IDENTITY = 'c7616a2f68041446eb3e154cd7d2fcd957f903ffc54db778c538289cd18e3185'


def validate_events(source_analysis):
    source = json.loads(Path(source_analysis).read_text())
    events = json.loads((HERE/'feeding_events.json').read_text())
    assert source['input_identity'] == events['input_identity'] == IDENTITY
    lookup = {(w['case_id'],w['condition']):w for w in events['worlds']}
    assert len(lookup) == len(events['worlds']) == 176
    assert len(source['individual_outcomes']) == 264
    for row in source['individual_outcomes']:
        world = lookup[row['case_id'],row['condition']]
        own = [e for e in world['events'] if e[1] == row['role']]
        assert len(own) == row['captures']
        assert [e[0] for e in own] == row['feeding_steps']
        index = world['roles'].index(row['role'])
        assert world['terminal_steps'][index] == row['terminal_step']
        assert world['final_energy'][index] == row['final_energy']
    for world in events['worlds']:
        assert len({(e[0],e[2]) for e in world['events']}) == len(world['events'])
        assert all(e[2] in ['prey-0','prey-1'] for e in world['events'])
    return {'worlds':176,'lives':264,'captures':sum(len(w['events']) for w in events['worlds'])}


def overlap(matrix):
    sums = [sum(r) for r in matrix]
    if not all(sums):
        return None
    return sum(min(matrix[0][j]/sums[0], matrix[1][j]/sums[1]) for j in range(2))


def resource_null(matrix):
    r1, r2 = map(sum, matrix)
    if not r1 or not r2:
        return None
    c0 = matrix[0][0]+matrix[1][0]
    n = r1+r2
    result = 0.0
    for a in range(max(0, c0-r2), min(r1, c0)+1):
        m = [[a, r1-a], [c0-a, r2-c0+a]]
        result += hypergeom.pmf(a, n, c0, r1)*overlap(m)
    return float(result)


def cell(world, end):
    events = [e for e in world['events'] if e[0] <= end]
    matrix = [[0, 0], [0, 0]]
    groups = defaultdict(list)
    for t, role, prey in events:
        matrix[role-1][int(prey.rsplit('-', 1)[1])] += 1
        groups[t].append((role, prey))
    groups = [v for _, v in sorted(groups.items())]
    transition = [[0, 0], [0, 0]]
    resource_transitions = [[0, 0], [0, 0]]
    singleton_by_prey = defaultdict(Counter)
    for g in groups:
        if len(g) == 1:
            singleton_by_prey[g[0][1]][g[0][0]] += 1
    expected_conditioned = 0.0
    switched_actor_and_prey = 0
    for a, b in zip(groups, groups[1:]):
        # Do not impose an arbitrary order on simultaneous captures or bridge them.
        if len(a) == len(b) == 1:
            actor_a, prey_a = a[0]
            actor_b, prey_b = b[0]
            transition[actor_a-1][actor_b-1] += 1
            resource_transitions[int(prey_a[-1])][int(prey_b[-1])] += 1
            switched_actor_and_prey += actor_a != actor_b and prey_a != prey_b
            ca, cb = singleton_by_prey[prey_a], singleton_by_prey[prey_b]
            na, nb = sum(ca.values()), sum(cb.values())
            if prey_a == prey_b:
                expected_conditioned += sum(v*(v-1) for v in ca.values())/(na*(na-1))
            else:
                expected_conditioned += sum(ca[k]*cb[k] for k in [1,2])/(na*nb)
    labels = [g[0][0] for g in groups if len(g) == 1]
    n = len(labels)
    counts = Counter(labels)
    expected = sum(k*(k-1) for k in counts.values())/(n*(n-1)) if n > 1 else None
    edges = sum(map(sum, transition))
    repeats = transition[0][0]+transition[1][1]
    ov = overlap(matrix)
    enull = resource_null(matrix)
    return dict(case_id=world['case_id'], condition=world['condition'], end=end,
                captures=len(events), resource_weights=matrix,
                both_fed=all(map(sum, matrix)), resource_overlap=ov,
                resource_overlap_null=enull,
                resource_overlap_excess=ov-enull if ov is not None else None,
                succession_weights=transition, succession_edges=edges, repeat_edges=repeats,
                repeat_fraction=repeats/edges if edges else None,
                repeat_null=expected,
                repeat_resource_conditioned_null=expected_conditioned/edges if edges else None,
                repeat_resource_conditioned_excess=(repeats-expected_conditioned)/edges if edges else None,
                resource_succession_weights=resource_transitions,
                actor_switch_edges=edges-repeats,
                actor_and_resource_switch_edges=switched_actor_and_prey,
                repeat_excess=repeats/edges-expected if edges else None,
                succession_informative=bool(edges and counts[1] and counts[2]),
                simultaneous_capture_groups=sum(len(g)>1 for g in groups),
                singleton_counts=[counts[1], counts[2]])


def summary(cells):
    both = [r for r in cells if r['both_fed']]
    seq = [r for r in cells if r['succession_edges']]
    informative = [r for r in seq if r['succession_informative']]
    edges = sum(r['succession_edges'] for r in seq)
    captures = sum(r['captures'] for r in cells)
    return dict(worlds=len(cells), captures=captures,
                no_feeders=sum(r['captures']==0 for r in cells),
                one_feeder=sum(sum(sum(x)>0 for x in r['resource_weights'])==1 for r in cells),
                both_fed=len(both),
                disjoint_resources=sum(r['resource_overlap']==0 for r in both),
                mean_resource_overlap=mean(r['resource_overlap'] for r in both) if both else None,
                mean_resource_overlap_null=mean(r['resource_overlap_null'] for r in both) if both else None,
                mean_resource_overlap_excess=mean(r['resource_overlap_excess'] for r in both) if both else None,
                sequence_worlds=len(seq), sequence_informative_worlds=len(informative),
                succession_edges=edges, same_capturer_edges=sum(r['repeat_edges'] for r in seq),
                pooled_repeat_fraction=sum(r['repeat_edges'] for r in seq)/edges if edges else None,
                pooled_repeat_null=sum(r['succession_edges']*r['repeat_null'] for r in seq)/edges if edges else None,
                pooled_repeat_resource_conditioned_null=sum(r['succession_edges']*r['repeat_resource_conditioned_null'] for r in seq)/edges if edges else None,
                mean_repeat_resource_conditioned_excess_informative=mean(r['repeat_resource_conditioned_excess'] for r in informative) if informative else None,
                actor_switch_edges=sum(r['actor_switch_edges'] for r in seq),
                actor_and_resource_switch_edges=sum(r['actor_and_resource_switch_edges'] for r in seq),
                mean_repeat_excess_informative=mean(r['repeat_excess'] for r in informative) if informative else None,
                informative_positive_excess=sum(r['repeat_excess']>1e-12 for r in informative),
                tied_groups=sum(r['simultaneous_capture_groups'] for r in cells))


def analyze():
    data = json.loads((HERE/'feeding_events.json').read_text())
    by = {(w['case_id'], w['condition']):w for w in data['worlds']}
    cells = {'early128':[], 'matched_coexistence':[]}
    limits = {}
    for cid in sorted({w['case_id'] for w in data['worlds']}):
        deaths = [d for c in ['B','C'] for d in by[cid,c]['terminal_steps'] if d is not None]
        end = min(deaths)-1 if deaths else 1024
        assert end >= 128
        limits[cid] = end
        for c in ['B','C']:
            cells['early128'].append(cell(by[cid,c], 128))
            cells['matched_coexistence'].append(cell(by[cid,c], end))
    summaries = {window:{c:summary([r for r in rows if r['condition']==c]) for c in ['B','C']}
                 for window, rows in cells.items()}
    rng = np.random.default_rng(202610120517)
    permutations = 2000
    for window, rows in cells.items():
        for condition in ['B', 'C']:
            selected = [r for r in rows if r['condition']==condition]
            shuffled_totals = np.zeros(permutations)
            edge_count = 0
            for result in selected:
                world = by[result['case_id'],condition]
                times = defaultdict(list)
                for event in world['events']:
                    if event[0] <= result['end']:
                        times[event[0]].append(event)
                groups = list(sorted(times.items()))
                singles = [v[0] for _,v in groups if len(v)==1]
                index = {e[0]:i for i,e in enumerate(singles)}
                edges = [(index[ta],index[tb]) for (ta,a),(tb,b) in zip(groups,groups[1:]) if len(a)==len(b)==1]
                if not edges:
                    continue
                edges = np.asarray(edges)
                labels = np.array([e[1] for e in singles])
                by_prey = [np.array([i for i,e in enumerate(singles) if e[2]==prey],dtype=int)
                           for prey in ['prey-0','prey-1']]
                for p in range(permutations):
                    shuffled = labels.copy()
                    for indices in by_prey:
                        shuffled[indices] = rng.permutation(labels[indices])
                    shuffled_totals[p] += np.sum(shuffled[edges[:,0]]==shuffled[edges[:,1]])
                edge_count += len(edges)
            reference = shuffled_totals / edge_count
            summaries[window][condition]['resource_conditioned_shuffle'] = {
                'draws':permutations,'seed':202610120517,
                'pooled_repeat_mean':float(reference.mean()),
                'pooled_repeat_reference_95':np.quantile(reference,[.025,.975]).tolist(),
                'note':'Reference distribution of reordered labels, not a confidence interval or causal counterfactual.'}
    return dict(source_commit=data['source_commit'], status='post-hoc exploratory; no causal or social-interaction inference',
                matched_horizon_range=[min(limits.values()), max(limits.values())],
                matched_horizon_median=median(limits.values()), matched_horizons=limits,
                summaries=summaries, cells=cells)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-analysis', type=Path, default=HERE.parents[2] /
                        'v0_4/experiments/exp_002_shared_world_evaluation/results' / IDENTITY / 'analysis.json')
    args = parser.parse_args()
    validation = validate_events(args.source_analysis)
    result=analyze()
    result['validation'] = validation
    (HERE/'analysis.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ['cells','matched_horizons']},indent=2))
