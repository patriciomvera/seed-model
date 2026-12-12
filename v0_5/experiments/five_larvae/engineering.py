"""Deterministic engineering fixtures kept separate from pilot collection."""

from dataclasses import replace
from itertools import combinations
import math
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from v0_4.experiments.exp_004_contact_cost.adapter import new_environment
from v0_4.experiments.exp_005_color_association import sensor
from v0_4.experiments.exp_007b_peer_visibility import adapter as reference
from v0_4.reference.pose import BodyPose
from v0_4.seed_model.embodiment import overlaps, valid_pose

from . import world
from .analysis import observe, spells
from .run import APPEARANCE, INHERITED, cases, digest, historical, initial_world, life


def state_with(state, poses):
    return replace(state, poses=tuple(poses), controllers=state.controllers[:len(poses)])


def assert_geometry(config, poses):
    assert all(valid_pose(config.world, pose, config.body) for pose in poses)
    assert not any(overlaps(config.body.polygon(a), config.body.polygon(b)) for a, b in combinations(poses, 2))


def parity(case):
    config, state, controllers, rngs, allocation, _, _ = historical.initial_world(INHERITED, case, 'L')
    appearance = APPEARANCE(INHERITED, case)
    checks = 0
    for count in (1, 2):
        for visible in (False, True):
            # The second fixture places two bodies head-to-head to exercise rollback.
            for poses in (state.poses[:count], (BodyPose(5, 5, 0), BodyPose(6.01, 5, math.pi))[:count]):
                current = previous = state_with(state, poses)
                streams = lambda: tuple(np.random.default_rng(s) for s in case['controller_seeds'][:count])
                new_rng, old_rng = streams(), streams()
                new_alloc, old_alloc = (np.random.default_rng(case['allocation_seed']) for _ in range(2))
                env = new_environment(count, ())
                for _ in range(60):
                    current, row = world.transition(current, config, controllers[:count], new_rng, new_alloc, appearance, visible)
                    previous, env, old = reference.transition(previous, config, controllers[:count], old_rng, old_alloc,
                        env, (), .1, appearance, INHERITED['conditions']['L'],
                        {'peer_contact': True, 'peer_visible': visible}, tuple(range(1, count + 1)), instrument=False)
                    assert current == previous
                    assert [a and a['issued'] for a in row['actions']] == [o.get('issued') for o in old['organisms']]
                    assert [(c['prey'], c['eligible'], c['winner']) for c in row['claims']] == [
                        (c['prey_id'], c['eligible'], c['winner']) for c in old['claims']]
                    assert [r.bit_generator.state for r in new_rng] == [r.bit_generator.state for r in old_rng]
                    assert new_alloc.bit_generator.state == old_alloc.bit_generator.state
                    checks += 1
    return checks


def validate():
    engineering = cases('engineering')
    pilot = cases('pilot')
    old_seeds = {entry['seed'] for folder in (historical.HERE, historical.original.HERE)
                 for entry in historical.read(folder / 'stream_audit.json')['streams']}
    seeds = [value for case in engineering + pilot for value in case['seeds'].values()]
    assert len(set(seeds)) == len(seeds) and not set(seeds).intersection(old_seeds)
    fingerprints = set()
    for case in engineering + pilot:
        config, state, controllers, rngs, allocation, _ = initial_world(case)
        assert len({id(c) for c in controllers}) == len({id(s.memory) for s in state.controllers}) == 5
        assert all(not s.memory.entries and not s.memory.trace for s in state.controllers)
        assert_geometry(config, state.poses)
        for rng, seed in zip((*rngs, allocation), (*case['controller_seeds'], case['allocation_seed'])):
            assert rng.bit_generator.state == np.random.default_rng(seed).bit_generator.state
            fingerprints.add(digest(rng.bit_generator.state))
    assert len(fingerprints) == 36
    comparisons = parity(historical.engineering_cases(INHERITED)[0])

    case = engineering[0]
    config, state, controllers, rngs, allocation, appearance = initial_world(case)
    # The left pair collides in the candidate set. Restoring the middle pose
    # then blocks the right body, whose candidate was clear of the middle's.
    fixture = state_with(state, (BodyPose(3, 5, 0), BodyPose(4.01, 5, 0), BodyPose(5.02, 5, math.pi)))
    # Use a direct simultaneous candidate fixture to isolate the rollback cascade.
    one_step = replace(config, contact_substeps=1)
    # Moving the third body toward the old middle position, with the middle
    # candidate moving left, creates the one-way rollback dependency.
    proposals = {0: SimpleNamespace(effective=(0, .1)), 1: SimpleNamespace(effective=(0, -.1)),
                 2: SimpleNamespace(effective=(0, .05))}
    _, moved, events = world.resolve_motion(fixture, one_step, proposals)
    assert moved == fixture.poses and set(events[-1]['pairs']) == {(0, 1), (1, 2)}
    perm = (2, 0, 1)
    reordered = state_with(fixture, [fixture.poses[i] for i in perm])
    _, permuted, _ = world.resolve_motion(reordered, one_step, {j: proposals[i] for j, i in enumerate(perm)})
    assert permuted == tuple(moved[i] for i in perm)
    # Verify the same hidden-peer movement through the full transition. Record
    # the actual sensor switch without injecting any observer data into the controller.
    forced = [SimpleNamespace(effective=p.effective, issued=p.effective,
                decision=SimpleNamespace(mode='engineering'), authority='proposal') for p in proposals.values()]
    with patch.object(world, 'choose_action', side_effect=forced), patch.object(world, 'complete',
             side_effect=lambda own, *_: (own, {})), patch.object(sensor, 'observe', wraps=sensor.observe) as observe_sensor:
        blocked, row = world.transition(fixture, one_step, controllers, rngs, allocation, appearance, False)
        assert observe_sensor.call_count == 3
        assert all(call.args[-1] is False and call.args[0].poses == fixture.poses for call in observe_sensor.call_args_list)
    assert blocked.poses == fixture.poses and row['contacts']

    source = replace(state.prey[0], center=(5.75, 5), phase=0, speed=0)
    view = replace(state_with(state, (BodyPose(2, 5, 0), BodyPose(4, 5, 0), BodyPose(5.4, 5, 0))), prey=(source,))
    distances, contrasts, hits = sensor.observe(view, config, 0, appearance, True)
    hidden, hidden_color, hidden_hits = sensor.observe(view, config, 0, appearance, False)
    assert hits['contribution_bins']['body-2'] > 0 and hits['contribution_bins']['body-3'] == 0
    assert hits['contribution_bins'][source.identifier] == 0 < hidden_hits['contribution_bins'][source.identifier]
    assert any(np.any(a < b) for a, b in zip(distances, hidden))
    assert all(np.all(c == 0) for c in contrasts) and any(np.any(c != 0) for c in hidden_color)
    dead = replace(view.controllers[1], terminal=True, energy=0)
    after_death = replace(view, controllers=(view.controllers[0], dead, view.controllers[2]))
    assert sensor.observe(after_death, config, 0, appearance, True)[2]['contribution_bins']['body-3'] > 0
    assert 'body-2' not in sensor.observe(after_death, config, 0, appearance, True)[2]['surface_labels']
    _, moved, _ = world.resolve_motion(after_death, config, {0: SimpleNamespace(effective=(0, 2)),
                                                           2: SimpleNamespace(effective=(0, 0))})
    assert moved[0] == BodyPose(4, 5, 0)

    radial = tuple(BodyPose(6 + .58 * math.cos(a), 5 + .58 * math.sin(a), a + math.pi)
                   for a in (0, 2 * math.pi / 3, 4 * math.pi / 3))
    assert_geometry(config, radial)
    contest = replace(state_with(state, radial), prey=(replace(source, center=(5.25, 5)),))
    expected_rng = np.random.default_rng(841)
    actual_rng = np.random.default_rng(841)
    updated, offered, claims = world.allocate_prey(contest, config, radial, radial, range(3), actual_rng)
    assert claims == [{'prey': source.identifier, 'eligible': [0, 1, 2], 'winner': int(expected_rng.integers(3))}]
    assert actual_rng.bit_generator.state == expected_rng.bit_generator.state
    assert offered.count(.25) == 1 and sum(offered) == .25 and not updated[0].available
    assert updated[0].reappears_at_step == 9
    for arm in ('B', 'C'):
        replay = life(case, arm, 96)
        relabeled = life(case, arm, 96, ['*', '~', '/', '^', '_'])
        assert replay['ids'] != relabeled['ids'] and {**replay, 'ids': relabeled['ids']} == relabeled

    # A linked chain spans 3.8 body lengths. The tighter cutoff breaks it.
    sample = {'bodies': [[x, 3, 0, .75, True] for x in (1, 2.9, 4.8, 8, 9.5)]}
    a, b = observe([sample, sample], 1.)
    assert a['sizes'] == [[3, 2], [2, 1, 1, 1], [3, 2]]
    assert b['whole_alignment'] is None and all(x is None for x in b['group_alignment'])
    assert list(spells([a, b])) == [{'roles': [1, 2, 3], 'start': 0, 'end': 1, 'duration': 2},
                                    {'roles': [4, 5], 'start': 0, 'end': 1, 'duration': 2}]
    return {'historical_transition_parity_checks': comparisons, 'three_body_contact_and_permutation': True,
            'same_snapshot_and_hidden_physical_blocking': True, 'nearest_peer_and_occlusion': True,
            'terminal_removal': True, 'three_way_capture_one_award': True, 'actual_rng_fingerprints': len(fingerprints),
            'disjoint_new_streams': len(seeds), 'deterministic_with_relabeled_observers': True,
            'observer_group_chain_and_cutoff_sensitivity': True}
