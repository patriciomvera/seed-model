"""EXP-006B — Part B of EXP-006: identical passive observer for both modes."""
from dataclasses import asdict
from itertools import groupby
import math
from v0_4.experiments.exp_006_feeding_conditioning import run as part_a

LABEL = 'EXP-006B — Part B of EXP-006'
EPS = 1e-6


def translation(own):
    motion = own.get('body_motion', {})
    return math.hypot(motion.get('forward', 0), motion.get('lateral', 0))


def failed_forward(own):
    expected = own.get('effective', [0, 0])[1]
    return expected > EPS and translation(own) < max(EPS, .10*expected)


def runs(rows, predicate, minimum):
    result = []
    for flag, items in groupby(rows, key=lambda r:predicate(r['organisms'][0])):
        span = list(items)
        if flag and len(span) >= minimum:
            result.append((span[0]['step'], span[-1]['step']))
    return result


def hit_sites(row, sc):
    """Only attempted, rejected movement counts; proximity never becomes a hit."""
    own = row['organisms'][0];sites = set();counts = {'translation':0, 'turn':0}
    for event in row['solver_events']:
        phase = event['phase']
        issued = own.get('effective', [0,0])[1 if phase=='translation' else 0]
        if abs(issued) <= EPS or not (event['wall'] or event['object_ids']):
            continue
        counts[phase] += 1
        sites.update('object:'+identifier for identifier in event['object_ids'])
        if event['wall']:
            vertices = sc.body.polygon(part_a.BodyPose(*event['candidate'])).vertices
            if any(x < 1e-8 for x,y in vertices):sites.add('wall:left')
            if any(x > sc.world.width-1e-8 for x,y in vertices):sites.add('wall:right')
            if any(y < 1e-8 for x,y in vertices):sites.add('wall:bottom')
            if any(y > sc.world.height-1e-8 for x,y in vertices):sites.add('wall:top')
    return sorted(sites), counts


def nearest_point(point, polygon):
    px,py = point;best = None
    for (x,y),(u,v) in polygon.segments():
        dx,dy = u-x,v-y
        t = min(1,max(0,((px-x)*dx+(py-y)*dy)/(dx*dx+dy*dy)))
        q = (x+t*dx,y+t*dy);distance = math.hypot(q[0]-px,q[1]-py)
        if best is None or distance < best[0]:best = (distance,q)
    return best[1]


def site_geometry(sites, onset, sc, properties):
    objects = {p.object_id:sc.world.objects[p.polygon_index] for p in properties}
    bearings = {};geometry = {}
    for site in sites:
        kind,name = site.split(':',1)
        if kind == 'object':
            polygon = objects[name];target = nearest_point(onset[:2],polygon)
            geometry[site] = polygon.vertices
        else:
            target = {'left':(0,onset[1]),'right':(sc.world.width,onset[1]),
                      'bottom':(onset[0],0),'top':(onset[0],sc.world.height)}[name]
            geometry[site] = {'boundary':name,'closest_point':target}
        angle = math.atan2(target[1]-onset[1],target[0]-onset[0])-onset[2]
        bearings[site] = math.degrees((angle+math.pi)%(2*math.pi)-math.pi)
    walls = {s.split(':')[1] for s in sites if s.startswith('wall:')}
    adjacent = len(walls)==2 and bool(walls & {'left','right'}) and bool(walls & {'bottom','top'})
    close_corner = (min(onset[0],sc.world.width-onset[0])<=sc.body.length and
                    min(onset[1],sc.world.height-onset[1])<=sc.body.length)
    resolved = len(sites)==1 or (len(sites)==2 and adjacent and close_corner)
    return {'resolved':resolved,'classification':'verified corner' if adjacent and close_corner else
        'frontal bearing supported' if len(sites)==1 and abs(next(iter(bearings.values())))<=10 else
        'contact verified; frontal/corner unresolved' if sites else 'unverified contact/site',
        'bearings_degrees':bearings,'geometry':geometry}


def escape(rows, onset_step, onset_pose, length):
    later = [r for r in rows if r['step']>=onset_step]
    released = next((r['step'] for r in later if math.hypot(r['organisms'][0]['pose'][0]-onset_pose[0],
        r['organisms'][0]['pose'][1]-onset_pose[1])>=.5*length),None)
    next_feed = next((r['step'] for r in later if r['organisms'][0]['fed_ids']),None)
    feed_after = next((r['step'] for r in later if released is not None and r['step']>released and r['organisms'][0]['fed_ids']),None)
    return {'escape_step':released,'next_capture_from_onset':next_feed,'feeding_after_escape':feed_after,
        'without_escape_ending':None if released is not None else
            ('death' if rows and rows[-1]['organisms'][0]['terminal'] else 'horizon')}


def observe(life, case, arm, c):
    sc,initial,_,_,_,properties = part_a.initial_world(c,case,arm)
    rows = [r for r in life['trace'] if r['organisms'][0]['authority']!='terminal']
    poses = [list(asdict(initial.poses[0]).values())]+[r['organisms'][0]['pose'] for r in rows]
    hits = {r['step']:hit_sites(r,sc) for r in rows}
    stationary = runs(rows,lambda o:translation(o)<=EPS,8)
    failed = runs(rows,failed_forward,8)
    def interval(start,end,tags):
        span = rows[start-1:end];own = [r['organisms'][0] for r in span]
        sites = sorted({s for r in span for s in hits[r['step']][0]})
        return {'start':start,'end':end,'duration':end-start+1,'tags':tags,
            'onset_pose':poses[start-1], 'sites':sites, 'collision_associated':bool(sites),
            'rotation_radians':sum(o['body_motion']['rotation_rad'] for o in own),
            'absolute_rotation_radians':sum(abs(o['body_motion']['rotation_rad']) for o in own),
            'rejected_translation_events':sum(hits[r['step']][1]['translation'] for r in span),
            'rejected_rotation_events':sum(hits[r['step']][1]['turn'] for r in span),
            'first_issued':own[0]['issued'], 'first_actual_motion':own[0]['body_motion'],
            'first_solver_events':span[0]['solver_events'],
            'attribution':site_geometry(sites,poses[start-1],sc,properties),
            **escape(rows,start,poses[start-1],sc.body.length)}
    strict = [interval(s,e,['stationary']) for s,e in stationary]
    # Merge overlapping runs only for incident indexing; strict stationary counts
    # remain separate. Failed-forward runs preserve repeated tiny translations.
    candidates = sorted([(s,e,'stationary') for s,e in stationary]+[(s,e,'failed-forward') for s,e in failed])
    merged = []
    for s,e,tag in candidates:
        if merged and s<=merged[-1][1]:
            previous = merged[-1];previous[1]=max(previous[1],e);previous[2].add(tag)
        else:merged.append([s,e,{tag}])
    incidents = [interval(s,e,sorted(tags)) for s,e,tags in merged]
    bouts = [];current = None
    for row in rows:
        own = row['organisms'][0];d = own.get('part_b_recovery')
        if own['authority']=='recovery':
            if current is None:
                current = {'start':row['step'],'onset_pose':poses[row['step']-1],
                    'actual_rotation':0.0,'directed_rotation':0.0,'attempts':0,'sites':set(),
                    'verified_pivot':False,'timeout':False,'steps':[]}
            current['end']=row['step'];current['attempts']+=1;current['steps'].append(row['step'])
            current['actual_rotation']+=own['body_motion']['rotation_rad']
            sign = d['committed_sign'] if d else (1 if own['issued'][0]>=0 else -1)
            current['directed_rotation']+=sign*own['body_motion']['rotation_rad']
            current['sites'].update(hits[row['step']][0])
            if d:
                current['verified_pivot']|=d['verified_pivot'];current['timeout']|=d['timeout']
            if (d and not d['active_after']) or own['terminal']:
                current['ending']='exit' if d and not d['active_after'] else 'death'
                bouts.append(current);current=None
        elif current is not None:
            current['ending']='ordinary authority';bouts.append(current);current=None
    if current is not None:current['ending']='horizon';bouts.append(current)
    for bout in bouts:
        bout['sites']=sorted(bout['sites'])
        bout.update(escape(rows,bout['start'],bout['onset_pose'],sc.body.length))
    return {'label':LABEL,'stationary_intervals':strict,'incidents':incidents,
        'stationary_count':len(strict),'stationary_longest':max([x['duration'] for x in strict],default=0),
        'failed_forward_attempts':sum(failed_forward(r['organisms'][0]) for r in rows),
        'failed_forward_longest':max((e-s+1 for s,e in runs(rows,failed_forward,1)),default=0),
        'rejected_translation_events':sum(x[1]['translation'] for x in hits.values()),
        'rejected_rotation_events':sum(x[1]['turn'] for x in hits.values()),
        'recovery_bouts':bouts,'recovery_activations':sum(bool(r['organisms'][0].get('part_b_recovery',{}).get('activation')) for r in rows)
            if any('part_b_recovery' in r['organisms'][0] for r in rows) else len(bouts),
        'verified_pivots':sum(b['verified_pivot'] for b in bouts),'pivot_timeouts':sum(b['timeout'] for b in bouts),
        'outcomes':part_a.outcomes(c,life['trace'])}


def near_site(pose, sites, sc, properties):
    vertices = sc.body.polygon(part_a.BodyPose(*pose)).vertices
    objects = {p.object_id:sc.world.objects[p.polygon_index] for p in properties}
    for site in sites:
        kind,name = site.split(':',1)
        if kind=='object':gap = part_a.physical.separation(sc.body.polygon(part_a.BodyPose(*pose)),objects[name])
        else:gap = {'left':min(x for x,y in vertices),'right':sc.world.width-max(x for x,y in vertices),
            'bottom':min(y for x,y in vertices),'top':sc.world.height-max(y for x,y in vertices)}[name]
        if gap>.10*sc.body.length+1e-12:return False
    return bool(sites)


def compare_sites(original, variant, variant_life, case, arm, c):
    sc,_,_,_,_,properties = part_a.initial_world(c,case,arm)
    rows = [r for r in variant_life['trace'] if r['organisms'][0]['authority']!='terminal'];results=[]
    for index,incident in enumerate(original['incidents']):
        value = {'original_incident':index,'original_start':incident['start'],'original_end':incident['end'],
                 'sites':incident['sites'],'original_escape':incident['escape_step'],
                 'original_feeding_after_escape':incident['feeding_after_escape']}
        if not incident['collision_associated'] or not incident['attribution']['resolved']:
            results.append({**value,'status':'location ambiguous','reason':'original site/contact is unresolved'});continue
        visits = [r for r in rows if near_site(r['organisms'][0]['pose'],incident['sites'],sc,properties)]
        recurrent = [x for x in variant['incidents'] if x['collision_associated'] and set(incident['sites'])<=set(x['sites'])
            and any(x['start']<=r['step']<=x['end'] for r in visits)]
        if not visits:results.append({**value,'status':'site not revisited'});continue
        start = recurrent[0]['start'] if recurrent else visits[0]['step']
        onset = recurrent[0]['onset_pose'] if recurrent else visits[0]['organisms'][0]['pose']
        release=escape(rows,start,onset,sc.body.length)
        local = [r for r in visits if r['step']>=start and
                 (release['escape_step'] is None or r['step']<=release['escape_step'])]
        results.append({**value,'status':'stall recurred' if recurrent else 'revisited without stalling',
            'first_visit':visits[0]['step'],'recurrent_intervals':[(x['start'],x['end']) for x in recurrent],
            'recurrent_longest':max([x['duration'] for x in recurrent],default=0),
            'actual_rotation_at_site':sum(r['organisms'][0]['body_motion']['rotation_rad'] for r in local),
            'absolute_rotation_at_site':sum(abs(r['organisms'][0]['body_motion']['rotation_rad']) for r in local),
            'rotating_steps_at_site':sum(abs(r['organisms'][0]['body_motion']['rotation_rad'])>EPS for r in local),
            **release})
    return results
