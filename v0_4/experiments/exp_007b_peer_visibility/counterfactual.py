"""Discarded one-step branches from exact private-state/PRNG snapshots."""
from copy import deepcopy
from dataclasses import asdict, dataclass, replace
import math
import numpy as np
from v0_4.experiments.exp_006_feeding_conditioning.controller import CandidateController
from v0_4.experiments.exp_006_feeding_conditioning.validation import memory_state
from v0_4.seed_model.controller import ControllerState
from v0_4.seed_model.world import WorldState
from v0_4.reference.instinct import InstinctState
from v0_4.reference.orientation import OrientationState, wrap_angle
from v0_4.reference.recovery import RecoveryState
from v0_4.reference.spatial_memory import FoodPlaceAnchor, ReturnState
from v0_4.reference.moving_prey import MovingPrey
from v0_4.reference.pose import BodyPose
from . import adapter


@dataclass(frozen=True)
class ZeroValueController:
    """Rescore the same eligible choice/draw at zero; preserve queried memory."""
    controller: object

    @property
    def enabled(self): return self.controller.enabled

    @property
    def memory_config(self): return self.controller.memory_config

    def decide(self, **inputs):
        neutral_inputs = {**inputs, 'rng': deepcopy(inputs['rng'])}
        actual = self.controller.decide(**inputs)
        if actual.action_learning is None: return actual
        neutral = CandidateController(self.memory_config, False, self.controller.basal_cost).decide(**neutral_inputs)
        if neutral.action_learning is None: raise RuntimeError('zero-value eligibility changed')
        if neutral.action_learning['draw'] != actual.action_learning['draw']: raise RuntimeError('zero-value draw changed')
        return replace(actual, decision=neutral.decision, selected_key=neutral.selected_key,
            selection_source=neutral.selection_source,
            action_learning={**neutral.action_learning, 'retrieval': actual.action_learning['retrieval'],
                'entry_age': actual.action_learning['entry_age']})

    def complete(self, state, **inputs): return self.controller.complete(state, **inputs)


def snapshot(state, rngs, allocation, environment):
    return {'state': asdict(state), 'rngs': [deepcopy(r.bit_generator.state) for r in rngs],
        'allocation_rng': deepcopy(allocation.bit_generator.state), 'environment': deepcopy(environment)}


def restore(value):
    from .run import sha
    d = value['state']; controllers = []
    for x in d['controllers']:
        controllers.append(ControllerState(**{**x, 'instinct': InstinctState(**x['instinct']),
            'memory': memory_state(x['memory']), 'orientation': OrientationState(**x['orientation']),
            'recovery': RecoveryState(**x['recovery']), 'return_state': ReturnState(**x['return_state']),
            'anchor': FoodPlaceAnchor(**x['anchor']) if x['anchor'] else None}))
    state = WorldState(tuple(BodyPose(**p) for p in d['poses']), tuple(controllers),
        tuple(MovingPrey(**{**p, 'center': tuple(p['center'])}) for p in d['prey']), d['completed'])
    rngs = [np.random.default_rng() for _ in value['rngs']]; allocation = np.random.default_rng()
    for r, s in zip(rngs, value['rngs']): r.bit_generator.state = deepcopy(s)
    allocation.bit_generator.state = deepcopy(value['allocation_rng'])
    env = deepcopy(value['environment'])
    if sha(snapshot(state, rngs, allocation, env)) != sha(value): raise RuntimeError('snapshot round trip changed state')
    return state, tuple(rngs), allocation, env


def screen(state, sc, row, previous_visible, tolerance):
    from .run import part_a
    gap = part_a.physical.separation(*(sc.body.polygon(p) for p in state.poses))
    both = all(not s.terminal for s in state.controllers)
    result = []
    for i, own in enumerate(row['organisms']):
        sensory = own.get('sensory')
        bins = sensory['provenance']['contribution_bins'] if sensory else {}
        visible = sum(v for k, v in bins.items() if k.startswith('body-')) > 0
        onset = visible and not previous_visible[i]
        result.append({'role': i+1, 'visible': visible, 'onset': onset, 'both_alive_at_start': both,
            'start_separation': gap, 'start_contact': gap <= tolerance,
            'qualifies': onset and both and gap > tolerance})
    return result


def branch(c, case, arm, sc, controllers, saved, focal, peer_proposal, *, hidden=False, zero=False):
    from .run import part_a
    state, rngs, allocation, env = restore(saved)
    state, env, row = adapter.transition(state, sc, controllers, rngs, allocation, env, (),
        c['release_distance_body_lengths']*sc.body.length, part_a.prior.appearance(c, case),
        c['conditions'][arm], c['world_modes']['C'], (1, 2), hidden_focal=focal if hidden else None,
        zero_focal=focal if zero else None, fixed_peer={1-focal: peer_proposal})
    return {'row': row, 'post': snapshot(state, rngs, allocation, env)}


def food_bins(sensory):
    p = sensory['provenance']; labels = p['surface_labels']; indices = np.asarray(p['winning_surfaces'])
    return np.isin(indices, [i for i, s in enumerate(labels) if s.startswith('prey-')])


def effect(visible, hidden, focal, bearing, epsilon):
    v, h = (b['row']['organisms'][focal] for b in (visible, hidden))
    angle = wrap_angle(v['issued'][0]-h['issued'][0])
    residual = abs(wrap_angle(bearing-v['issued'][0]))-abs(wrap_angle(bearing-h['issued'][0]))
    actual = wrap_angle(v['body_motion']['rotation_rad']-h['body_motion']['rotation_rad'])
    def interference(b):
        events = [e for e in b['row']['solver_events'] if e['role']==focal+1]
        o = b['row']['organisms'][focal]
        return {'authority': o['authority'], 'recovery_override': o['authority']=='recovery',
            'return_override': o['authority']=='return', 'wall_interference': any(e['wall'] for e in events),
            'same_step_peer_contact': any(e['pair'] for e in events),
            'actual_rotation_rad': o['body_motion']['rotation_rad'],
            'body_rotated': abs(wrap_angle(o['body_motion']['rotation_rad']))>epsilon,
            'issued': o['issued'], 'effective': o['effective'], 'action_learning': o.get('action_learning')}
    return {'issued_angle_difference_rad': angle, 'changed_issued_steering': abs(angle)>epsilon,
        'peer_bearing_rad': bearing, 'visible_minus_hidden_residual_bearing_rad': residual,
        'direction': 'toward' if residual < -epsilon else 'away' if residual > epsilon else 'equal',
        'actual_rotation_difference_rad': actual, 'changed_actual_rotation': abs(actual)>epsilon,
        'visible': interference(visible), 'hidden': interference(hidden)}


def encounter(c, case, arm, sc, controllers, saved, focal, proposals, actual_row, actual_post):
    from .run import sha
    state, _, _, _ = restore(saved)
    peer = proposals[1-focal]
    branches = {name: branch(c, case, arm, sc, controllers, saved, focal, peer, hidden=hidden, zero=zero)
        for name, hidden, zero in [('visible', False, False), ('hidden', True, False)]+
            ([('visible_zero_value', False, True), ('hidden_zero_value', True, True)] if arm=='L' else [])}
    clean_row = {k:v for k,v in actual_row.items() if k not in ('controller_signatures_before', 'controller_signatures_after', 'encounter_screen')}
    if sha(branches['visible']['row'])!=sha(clean_row) or sha(branches['visible']['post'])!=sha(actual_post):
        raise RuntimeError('visible clone differs from actual base step')
    v = branches['visible']['row']['organisms'][focal]['sensory']
    h = branches['hidden']['row']['organisms'][focal]['sensory']
    prov = v['provenance']; idx = np.asarray(prov['winning_surfaces'])
    peer_bins = np.isin(idx, [i for i,s in enumerate(prov['surface_labels']) if s.startswith('body-')])
    revealed = int((peer_bins & food_bins(h)).sum())
    a, b = state.poses[focal], state.poses[1-focal]
    bearing = wrap_angle(math.atan2(b.y-a.y,b.x-a.x)-a.heading)
    epsilon = c['analysis']['steering_epsilon_rad']
    metrics = {'visibility': effect(branches['visible'], branches['hidden'], focal, bearing, epsilon)}
    if arm=='L':
        metrics.update(visibility_zero_value=effect(branches['visible_zero_value'],branches['hidden_zero_value'],focal,bearing,epsilon),
            retrieval_visible=effect(branches['visible'],branches['visible_zero_value'],focal,bearing,epsilon),
            retrieval_hidden=effect(branches['hidden'],branches['hidden_zero_value'],focal,bearing,epsilon))
    return {'step': actual_row['step'], 'role': focal+1, 'snapshot': saved,
        'snapshot_hash': sha(saved), 'visible_clone_matches_actual': True,
        'food_occlusion': {'visible_food_bins': int(food_bins(v).sum()), 'hidden_food_bins': int(food_bins(h).sum()),
            'revealed_food_bins': revealed, 'masked_food': revealed>0},
        'metrics': metrics, 'branches': branches}
