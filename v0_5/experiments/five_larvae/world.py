"""Synchronous Part A lives in the obstacle-free EXP-007B arena."""

from dataclasses import replace
from itertools import combinations
import math

from v0_4.experiments.exp_005_color_association import sensor
from v0_4.experiments.exp_006_feeding_conditioning.controller import LocalView
from v0_4.reference.moving_prey import swept_mouth_contact
from v0_4.reference.orientation import bodily_motion
from v0_4.seed_model.controller import choose_action, complete
from v0_4.seed_model.embodiment import overlaps
from v0_4.seed_model.world import allocate


def resolve_motion(state, config, proposals):
    """Extend the inherited turn/translation rollback to all living pairs.

    Each substep first rejects candidate overlaps, then propagates rejection
    through collisions with restored poses until the accepted set is stable.
    """
    if config.legacy_disc or config.world.objects:
        raise ValueError('Five-larva solver requires the EXP-007B wall-only geometry')
    active = list(proposals)
    poses = list(state.poses)
    body = config.body
    width, height = config.world.width, config.world.height
    radius = max(math.hypot(x, y) for x, y in body.local_vertices())
    reach = {i: radius + abs(proposals[i].effective[1]) for i in active}
    near_walls = [i for i in active if min(poses[i].x, poses[i].y,
                  width - poses[i].x, height - poses[i].y) <= reach[i] + 1e-8]
    near_pairs = [(i, j) for i, j in combinations(active, 2)
                  if math.dist(poses[i].center, poses[j].center) <= reach[i] + reach[j] + 1e-8]

    def advance(pose, action, turning, divisor):
        if turning:
            return pose.turned(action[0] / divisor)
        distance = action[1] / divisor
        return pose.translated(distance * math.cos(pose.heading), distance * math.sin(pose.heading))

    events = []
    divisor = config.contact_substeps if near_pairs or near_walls else 1
    for turning in (True, False):
        phase = 'turn' if turning else 'translation'
        for substep in range(divisor):
            candidates = poses.copy()
            for i in active:
                candidates[i] = advance(poses[i], proposals[i].effective, turning, divisor)
            polygons = {i: body.polygon(candidates[i]) for i in set(near_walls).union(
                i for pair in near_pairs for i in pair)}
            walls = [i for i in near_walls if not all(
                1e-8 <= x <= width - 1e-8 and 1e-8 <= y <= height - 1e-8
                for x, y in polygons[i].vertices)]
            pairs = [(i, j) for i, j in near_pairs if overlaps(polygons[i], polygons[j])]
            blocked = set(walls).union(i for pair in pairs for i in pair)
            for i in blocked:
                polygons[i] = body.polygon(poses[i])
            while blocked:
                rollback_hits = [(i, j) for i, j in near_pairs if (i in blocked) != (j in blocked)
                                 and overlaps(polygons[i], polygons[j])]
                if not rollback_hits:
                    break
                pairs.extend(rollback_hits)
                new = {i for pair in rollback_hits for i in pair} - blocked
                blocked.update(new)
                for i in new:
                    polygons[i] = body.polygon(poses[i])
            if pairs or walls:
                events.append({'phase': phase, 'substep': substep, 'pairs': pairs, 'walls': walls})
            for i in blocked:
                candidates[i] = poses[i]
            poses = candidates
        if turning:
            turned = tuple(poses)
    return turned, tuple(poses), events


def allocate_prey(state, config, turned, moved, active, rng):
    offered = [0.0] * len(moved)
    claims = []
    prey = []
    for source in state.prey:
        eligible = []
        if source.available:
            before = source.position(state.completed, config.moving)
            after = source.position(state.completed + 1, config.moving)
            eligible = [i for i in active if swept_mouth_contact(
                turned[i], moved[i], before, after, source.prey_radius,
                mouth_radius=config.mouth_radius, mouth_forward=config.mouth_forward)]
        winner = allocate(eligible, rng)
        if winner is not None:
            offered[winner] += source.energy_yield
            claims.append({'prey': source.identifier, 'eligible': eligible, 'winner': winner})
            source = replace(source, available=False,
                             reappears_at_step=state.completed + source.reappearance_delay + 1)
        prey.append(source)
    return tuple(prey), offered, claims


def transition(state, config, controllers, rngs, allocation, appearance, visible):
    prey = tuple(replace(p, available=True, reappears_at_step=None)
                 if not p.available and p.reappears_at_step is not None
                 and p.reappears_at_step <= state.completed else p for p in state.prey)
    current = replace(state, prey=prey)
    proposals = {}
    for i, own in enumerate(current.controllers):
        if not own.terminal:
            rays, chroma, _ = sensor.observe(current, config, i, appearance, visible)
            proposals[i] = choose_action(own, rays, LocalView(controllers[i], chroma), rngs[i])
    turned, moved, contacts = resolve_motion(current, config, proposals)
    updated, offered, claims = allocate_prey(current, config, turned, moved, proposals, allocation)
    states = list(current.controllers)
    actions = [None] * len(moved)
    for i, proposal in proposals.items():
        motion = bodily_motion(current.poses[i], moved[i])
        states[i], _ = complete(states[i], proposal, controllers[i], motion, offered[i], config.metabolic_cost)
        actions[i] = {'issued': proposal.issued, 'effective': proposal.effective,
                      'mode': proposal.decision.mode, 'authority': proposal.authority}
    return replace(current, poses=moved, controllers=tuple(states), prey=updated,
                   completed=current.completed + 1), {'actions': actions, 'claims': claims, 'contacts': contacts}
