"""Passive unchanged-sensor diagnostics. No controller or allocation RNG is accepted."""
from dataclasses import replace
import math
import numpy as np
from v0_4.reference.geometry import World, point_segment_distances
from v0_4.seed_model.embodiment import sample
from v0_4.seed_model.world import scene


def activate(state):
    return replace(state, prey=tuple(replace(p, available=True, reappears_at_step=None)
        if not p.available and p.reappears_at_step is not None and p.reappears_at_step <= state.completed else p
        for p in state.prey))


def boundary_distance(pose, polygon):
    segments = np.array([[*a,*b] for a,b in polygon.segments()])
    return float(point_segment_distances(pose.x,pose.y,segments).min())


def motion(pose, after, center, intended, length, threshold=1e-6, blocked_ratio=.1):
    delta = np.array(after[:2])-np.array([pose.x,pose.y]); norm = float(np.linalg.norm(delta))
    toward = np.array(center)-np.array([pose.x,pose.y]); distance = float(np.linalg.norm(toward))
    projection = float(np.dot(delta,toward)/distance) if norm > threshold*length and distance > 1e-12 else None
    return {'actual_displacement': norm, 'projected_displacement': projection,
        'response': 'stationary' if norm <= threshold*length else ('undefined' if projection is None else
                     'approach_directed' if projection > threshold*length else
                     'retreat_directed' if projection < -threshold*length else 'tangential'),
        'intended_forward': intended, 'blocked_motion': intended > threshold*length and norm < max(threshold*length,blocked_ratio*intended)}


def diagnostics(state, sc, visible, row, objects, settings=None):
    settings = settings or {'contribution_tolerance':1e-9,'movement_threshold_body_lengths':1e-6,'blocked_ratio':.1}
    current = activate(state); result = []
    for i, controller in enumerate(current.controllers):
        if controller.terminal:
            result.append({'eligible': False, 'targets': [], 'contributing_targets': 0}); continue
        world = scene(current,sc,i,visible); full = sample(world,current.poses[i],sc.body)
        targets = [(o['id'],'obstacle',o['center'],sc.world.objects[j],j,[0.,0.])
                   for j,o in enumerate(objects) if o['id'].startswith('obstacle-')]
        offset = len(sc.world.objects)
        for p in current.prey:
            if p.available:
                position = p.position(current.completed,sc.moving)
                angle = p.phase+p.sign*p.angular_speed*current.completed if sc.moving else p.phase
                polygon = sc.body.prey_polygon(position,angle)
                velocity = np.array(p.position(current.completed+1,sc.moving))-np.array(position)
                targets.append((p.identifier,'prey',position,polygon,offset,velocity.tolist())); offset += 1
        own = row['organisms'][i]; entries = []
        for identifier,kind,center,polygon,index,target_delta in targets:
            omitted = World(world.width,world.height,world.objects[:index]+world.objects[index+1:])
            without = sample(omitted,current.poses[i],sc.body)
            bins = sum(int((a+settings['contribution_tolerance']<b).sum()) for a,b in zip(full,without))
            pose = current.poses[i]; bearing = (math.atan2(center[1]-pose.y,center[0]-pose.x)-pose.heading+math.pi)%(2*math.pi)-math.pi
            entry = {'id':identifier,'kind':kind,'affected_bins':bins,'relative_bearing':bearing,
                'boundary_distance':boundary_distance(pose,polygon),'pre_center':list(center),
                'target_displacement':target_delta,'ordinary_mode':row['ordinary_modes'][i],
                'issued_mode':own['mode'],'authority':own['authority'],
                **motion(pose,own['pose'],center,own.get('effective',[0,0])[1],sc.body.length,
                         settings['movement_threshold_body_lengths'],settings['blocked_ratio'])}
            entry['nearby_blocked_motion'] = entry['blocked_motion'] and entry['boundary_distance'] <= sc.body.length
            entry['verified_obstacle_contact'] = None
            entries.append(entry)
        count = sum(e['affected_bins']>0 for e in entries)
        result.append({'eligible':True,'contributing_targets':count,'multiple_targets':count>1,'targets':entries})
    return result


class Visits:
    """Post-transition boundary-distance hysteresis, with initially-inside/censored labels."""
    def __init__(self, poses, objects, sc, settings=None):
        settings = settings or {'visit_enter_body_lengths':1,'visit_exit_body_lengths':1.25,'movement_threshold_body_lengths':1e-6}
        self.objects = [(o,sc.world.objects[j]) for j,o in enumerate(objects) if o['id'].startswith('obstacle-')]
        self.length = sc.body.length; self.active = {}; self.records = []
        self.enter = settings['visit_enter_body_lengths']*self.length
        self.exit = settings['visit_exit_body_lengths']*self.length
        self.threshold = settings['movement_threshold_body_lengths']*self.length
        for role,pose in enumerate(poses):
            for o,polygon in self.objects:
                if boundary_distance(pose,polygon) <= self.enter:
                    self.start(role,o['id'],0,True)

    def start(self, role, identifier, step, initial=False):
        prior = sum(r['role']==role+1 and r['object_id']==identifier for r in self.records)
        record = {'role':role+1,'object_id':identifier,'start':step,'end':None,
            'initially_inside':initial,'repeated_visit':prior>0,'residence_transitions':0,'exposure_bins':0,
            'moving_transitions':0,'censored':True}
        self.active[role,identifier] = record; self.records.append(record)

    def update(self, row):
        from v0_4.reference.pose import BodyPose
        for role,own in enumerate(row['organisms']):
            for o,polygon in self.objects:
                key = role,o['id']; current = self.active.get(key)
                distance = boundary_distance(BodyPose(*own['pose']),polygon)
                if current is None and not own['terminal'] and distance <= self.enter:
                    self.start(role,o['id'],row['step']); current = self.active[key]
                if current is not None:
                    if own['terminal'] or distance >= self.exit:
                        current.update(end=row['step'],censored=own['terminal']); del self.active[key]
                    else:
                        current['residence_transitions'] += 1
                        entries = row['object_diagnostics'][role]['targets']
                        entry = next((e for e in entries if e['id']==o['id']),None)
                        if entry:
                            current['exposure_bins'] += entry['affected_bins']
                            current['moving_transitions'] += entry['actual_displacement'] > self.threshold
