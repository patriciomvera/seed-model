"""Recover decision-time evidence through the frozen simulator and verify replay."""

from copy import deepcopy
from dataclasses import asdict, replace
from functools import lru_cache
import math
from unittest.mock import patch

import numpy as np
from v0_4.reference.instinct import eye_bearings, read_local_field
from v0_5.experiments.five_larvae import run, world


OBSERVE = world.sensor.observe
CHOOSE = world.choose_action
EPSILON = 1e-6


@lru_cache
def bearing_order(count):
    offset = math.radians(30)
    return np.argsort(np.concatenate((eye_bearings(count, offset), eye_bearings(count, -offset))), kind='stable')


def signature(state, rngs, allocation):
    return run.digest({'state': asdict(state), 'private_rngs': [r.bit_generator.state for r in rngs],
                       'allocation_rng': allocation.bit_generator.state})


def prey_bins(observation):
    return {k: v for k, v in observation[2]['contribution_bins'].items() if k.startswith('prey-')}


def prey_layout(observation):
    provenance = observation[2]
    labels = provenance['surface_labels']
    return tuple(tuple(labels[i] if i >= 0 and labels[i].startswith('prey-') else None for i in eye)
                 for eye in provenance['winning_surfaces'])


def named_segment(observation, proposal):
    selected = proposal.associative.chosen_index
    if selected is None:
        return None
    candidate = proposal.associative.chroma_candidates[selected]
    record = observation[2]
    bins = np.asarray(record['winning_surfaces']).ravel()[bearing_order(len(observation[0][0]))]
    winners = bins[candidate['segment_start']:candidate['segment_end'] + 1]
    if len(winners) >= 2 and winners[0] >= 0 and np.all(winners == winners[0]):
        label = record['surface_labels'][winners[0]]
        if label.startswith('prey-'):
            return label
    return None


def wall_avoid(observation, action):
    if action['mode'] != 'avoid':
        return False
    _, obstacle, _ = read_local_field(observation[0])
    if obstacle is None:
        return False
    labels = observation[2]
    ordered = np.asarray(labels['winning_surfaces']).ravel()[bearing_order(len(observation[0][0]))]
    return labels['surface_labels'].index('walls') in ordered[obstacle.start_index:obstacle.end_index + 1]


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def verify_frame(state, config, events, original, key):
    frame = {**run.frame(state, config), **events}
    require(run.encoded(frame) == run.encoded(original), f'{key} factual trace differs at {state.completed}')


def describe(snapshot, config, observations, proposals, replay, events, previous):
    positions = {p.identifier: p.position(snapshot.completed, config.moving) for p in snapshot.prey if p.available}
    body_length = config.body.length
    rows = []
    for i, (obs, proposal, action) in enumerate(zip(observations, proposals, events['actions'])):
        pose = snapshot.poses[i]
        after = replay.poses[i]
        bins = prey_bins(obs)
        visible = {name: count for name, count in bins.items() if count}
        peers = {int(k[5:]) - 1 for k, count in obs[2]['contribution_bins'].items() if k.startswith('body-') and count}
        positive = action['mode'] == 'approach' and action['authority'] == 'proposal' and action['issued'][1] > 0
        target = named_segment(obs, proposal) if positive else None
        displacement = math.dist(pose.center, after.center) / body_length
        closing = ((math.dist(pose.center, positions[target]) - math.dist(after.center, positions[target]))
                   / body_length if target else None)
        peer_events = [e for e in events['contacts'] if any(i in pair for pair in e['pairs'])]
        wall_events = [e for e in events['contacts'] if i in e['walls']]
        blocked = (any(e['phase'] == 'translation' for e in peer_events)
                   and abs(action['effective'][1]) / body_length - displacement > EPSILON)
        rows.append({'step': replay.completed, 'role': i + 1, 'visible': visible, 'peers': peers,
                     'onsets': peers - previous[i]['peers'] if previous else set(), 'target': target,
                     'positive_approach': positive, 'realized': target if closing is not None and closing > EPSILON else None,
                     'displacement_bl': displacement, 'closing_bl': closing, 'issued_turn': action['issued'][0],
                     'issued_forward': action['issued'][1], 'actual_turn': after.heading - pose.heading,
                     'policy_source': proposal.decision.policy_source, 'mode': action['mode'], 'authority': action['authority'],
                     'peer_contact': bool(peer_events), 'wall_contact': bool(wall_events), 'wall_avoid': wall_avoid(obs, action),
                     'peer_block': bool(blocked), 'before_reserve': snapshot.controllers[i].energy,
                     'reserve': replay.controllers[i].energy, 'positions': positions, 'center': pose.center,
                     'heading': pose.heading, 'claims': {claim['prey']: claim['winner'] + 1 for claim in events['claims']},
                     'nearest_visible_bl': min((math.dist(pose.center, positions[p]) / body_length for p in visible), default=None)})
    return rows


def branch(before, config, controllers, rngs, allocation, appearance, factual, actual_rngs, observations, index, hidden):
    trial_rngs, trial_allocation = deepcopy((rngs, allocation))
    ended = {}

    def focal_only(state, sc, i, view, visible):
        if i != index:
            return observations[i]
        controllers_in_view = tuple(replace(c, terminal=True) if j in hidden else c
                                    for j, c in enumerate(state.controllers))
        alternate = OBSERVE(replace(state, controllers=controllers_in_view), sc, i, view, visible)
        ended['observation'] = alternate
        return alternate

    def save_proposal(*args):
        proposal = CHOOSE(*args)
        if args[-1] is trial_rngs[index]:
            ended['proposal'] = proposal
        return proposal

    with patch.object(world.sensor, 'observe', focal_only), patch.object(world, 'choose_action', save_proposal):
        _, result = world.transition(before, config, controllers, trial_rngs, trial_allocation, appearance, True)
    for j in range(len(controllers)):
        if j != index:
            require(result['actions'][j] == factual['actions'][j], 'Nonfocal issued action changed')
            require(trial_rngs[j].bit_generator.state == actual_rngs[j].bit_generator.state, 'Nonfocal RNG changed')
    seen, alternative = prey_bins(observations[index]), prey_bins(ended['observation'])
    same_bins = prey_layout(observations[index]) == prey_layout(ended['observation'])
    old, new = factual['actions'][index], result['actions'][index]
    new_target = named_segment(ended['observation'], ended['proposal']) if new['mode'] == 'approach' and new['issued'][1] > 0 else None
    return {'branch_mode': new['mode'], 'branch_authority': new['authority'], 'branch_target': new_target,
            'branch_turn': new['issued'][0], 'branch_forward': new['issued'][1],
            'branch_changed_command': old['issued'] != new['issued'],
            'branch_same_prey_bins': same_bins,
            'branch_newly_revealed': sorted(p for p, n in alternative.items() if n > 0 and not seen.get(p)),
            'branch_steering_only_unchanged_bins': same_bins and old['issued'][0] != new['issued'][0]
                                                  and old['issued'][1] == new['issued'][1],
            'branch_same_focal_rng_exit': trial_rngs[index].bit_generator.state == actual_rngs[index].bit_generator.state,
            'branch_learning_draw': getattr(ended['proposal'].associative, 'action_learning', None) or {},
            'branch_focal_captures': [c['prey'] for c in result['claims'] if c['winner'] == index]}


def replay(case, trace, end):
    key = f"{trace['case_id']}-{trace['arm']}"
    visible = trace['arm'] == 'C'
    config, state, controllers, rngs, allocation, appearance = run.initial_world(case)
    require(signature(state, rngs, allocation) == trace['initial_digest'], f'{key} initial digest differs')
    verify_frame(state, config, {}, trace['frames'][0], key)
    decisions = []
    for step, original in enumerate(trace['frames'][1:], 1):
        previous = decisions[-1] if decisions else None
        before = state
        if step <= end:
            samples, proposals, snapshots = [], [], []

            def record_scene(snapshot, *args):
                sample = OBSERVE(snapshot, *args)
                samples.append(sample)
                snapshots.append(snapshot)
                return sample

            def record_proposal(*args):
                proposal = CHOOSE(*args)
                proposals.append(proposal)
                return proposal

            old_rngs, old_alloc = deepcopy((rngs, allocation)) if visible and previous else (None, None)
            with patch.object(world.sensor, 'observe', record_scene), patch.object(world, 'choose_action', record_proposal):
                state, events = world.transition(before, config, controllers, rngs, allocation, appearance, visible)
            verify_frame(state, config, events, original, key)
            rows = describe(snapshots[0], config, samples, proposals, state, events, previous)
            for i, row in enumerate(rows):
                if not previous or not previous[i]['realized']:
                    continue
                target = previous[i]['realized']
                if target in previous[i]['claims'] or target not in row['positions']:
                    continue
                row['ongoing'] = target
                if not row['onsets']:
                    continue
                no_peers = prey_bins(OBSERVE(snapshots[i], config, i, appearance, False))
                n = row['visible'].get(target, 0)
                row['occlusion'] = ('full' if not n else 'partial') if no_peers.get(target, 0) > n else 'not_detected'
                row['branch'] = branch(before, config, controllers, old_rngs, old_alloc, appearance,
                                       events, rngs, samples, i, row['onsets'])
                for field in ('branch_newly_revealed', 'branch_focal_captures'):
                    row['branch'][field] = '|'.join(row['branch'][field])
                draw = row['branch'].pop('branch_learning_draw').get('draw')
                factual_draw = (getattr(proposals[i].associative, 'action_learning', None) or {}).get('draw')
                if draw is not None and factual_draw is not None:
                    require(draw == factual_draw, f'{key} focal associative draw differed at {step}')
                row['branch']['branch_factual_association_draw'] = factual_draw
                row['branch']['branch_association_draw'] = draw
                row['branch']['branch_same_target_restored'] = row['branch']['branch_target'] == target
            decisions.append(rows)
        else:
            state, events = world.transition(before, config, controllers, rngs, allocation, appearance, visible)
            verify_frame(state, config, events, original, key)
    require(signature(state, rngs, allocation) == trace['final_digest'], f'{key} final digest differs')
    return config.body.length, decisions
