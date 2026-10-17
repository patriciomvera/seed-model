"""Local instrumented port of seed_model.world at 7c9a134; no controller changes.

The exact fast path, candidate order, static/pair rollback and capture order
are retained. Only environment events, episode state and the aggregate bodily
debit differ. Metadata never crosses choose_action/complete boundaries.
"""
from copy import deepcopy
from dataclasses import dataclass, replace, asdict
from functools import lru_cache
import math
import numpy as np
from v0_4.seed_model import world as base
from v0_4.seed_model.embodiment import valid_pose, overlaps
from v0_4.seed_model.controller import choose_action, complete
from v0_4.reference.geometry import point_segment_distances
from v0_4.reference.orientation import bodily_motion
from v0_4.reference.instinct import read_local_field
from v0_4.reference.moving_prey import swept_mouth_contact


@dataclass(frozen=True)
class Interaction:
    object_id: str
    polygon_index: int
    contact_cost: float = 0.0
    episode_enabled: bool = False


@lru_cache(maxsize=16384)
def separation(a, b):
    """Minimum full convex polygon separation; zero on inherited overlap."""
    if overlaps(a, b): return 0.0
    def directed(p, q):
        edges=np.array([(x,y,u,v) for (x,y),(u,v) in q.segments()])
        return min(float(point_segment_distances(x,y,edges).min()) for x,y in p.vertices)
    return min(directed(a,b),directed(b,a))


def resolve_motion(state, config, proposals, interactions):
    if config.legacy_disc: raise ValueError('EXP-004 requires the unchanged polygon embodiment')
    active=[i for i,s in enumerate(state.controllers) if not s.terminal]
    poses=list(state.poses); contacts=set(); events=[]
    radius=max(math.hypot(x,y) for x,y in config.body.local_vertices())
    clear=True
    for i in active:
        pose=poses[i]; margin=radius+abs(proposals[i].effective[1])+1e-8
        if config.world.point_inside_any_object(pose.x,pose.y) or float(point_segment_distances(
            pose.x,pose.y,config.world.segment_array()).min())<=margin: clear=False
    if len(active)==2:
        a,b=active
        if math.hypot(poses[a].x-poses[b].x,poses[a].y-poses[b].y)<=2*radius+abs(proposals[a].effective[1])+abs(proposals[b].effective[1])+1e-8:
            clear=False
    if clear:
        turned=list(poses);moved=list(poses)
        for i in active:
            turned[i]=poses[i].turned(proposals[i].effective[0]); d=proposals[i].effective[1]
            moved[i]=turned[i].translated(d*math.cos(turned[i].heading),d*math.sin(turned[i].heading))
        return tuple(turned),tuple(moved),[],events
    identifiers={o.polygon_index:o.object_id for o in interactions}
    def resolve(candidates, phase, substep):
        blocked={i for i in active if not valid_pose(config.world,candidates[i],config.body)}
        static={}; walls={}; pair=set()
        for i in active:
            polygon=config.body.polygon(candidates[i])
            static[i]=[identifiers[j] for j,o in enumerate(config.world.objects) if overlaps(polygon,o)]
            walls[i]=not all(1e-8<=x<=config.world.width-1e-8 and 1e-8<=y<=config.world.height-1e-8 for x,y in polygon.vertices)
        if len(active)==2:
            a,b=active
            if overlaps(config.body.polygon(candidates[a]),config.body.polygon(candidates[b])):
                blocked.update(active); contacts.add('pair'); pair.update(active)
            for i in active:
                j=1-i
                if j in blocked and overlaps(config.body.polygon(candidates[i]),config.body.polygon(poses[j])):
                    blocked.update(active); contacts.add('pair'); pair.update(active)
        for i in active:
            if static[i] or walls[i] or i in pair:
                events.append({'role':i+1,'phase':phase,'substep':substep,'object_ids':static[i],
                    'wall':walls[i],'pair':i in pair,'candidate':list(asdict(candidates[i]).values()),
                    'accepted_before':list(asdict(poses[i]).values())})
        for i in blocked:
            candidates[i]=poses[i]
            if not valid_pose(config.world,poses[i],config.body): raise RuntimeError('invalid previous body pose')
        return candidates
    for k in range(config.contact_substeps):
        candidates=list(poses)
        for i in active: candidates[i]=poses[i].turned(proposals[i].effective[0]/config.contact_substeps)
        poses=resolve(candidates,'turn',k)
    turned=tuple(poses)
    for k in range(config.contact_substeps):
        candidates=list(poses)
        for i in active:
            d=proposals[i].effective[1]/config.contact_substeps
            candidates[i]=poses[i].translated(d*math.cos(poses[i].heading),d*math.sin(poses[i].heading))
        poses=resolve(candidates,'translation',k)
    return turned,tuple(poses),sorted(contacts),events


def new_environment(n, interactions):
    return {'latches':[{o.object_id:None for o in interactions if o.episode_enabled} for _ in range(n)],
            'counts':[{o.object_id:0 for o in interactions if o.episode_enabled} for _ in range(n)]}


def start_episodes(environment, events, interactions, step):
    env=deepcopy(environment); starts=[]; requests=[[] for _ in env['latches']]
    properties={o.object_id:o for o in interactions if o.episode_enabled}
    for i,latches in enumerate(env['latches']):
        hits={identifier for e in events if e['role']==i+1 for identifier in e['object_ids']}
        for identifier in latches:
            if identifier in hits and latches[identifier] is None:
                env['counts'][i][identifier]+=1; sequence=env['counts'][i][identifier]
                episode={'episode_id':f'{i+1}/{identifier}/{sequence}','role':i+1,'object_id':identifier,
                         'start':step,'sequence':sequence,'requested_cost':properties[identifier].contact_cost}
                latches[identifier]=episode; starts.append(episode.copy()); requests[i].append(episode.copy())
    return env,starts,requests


def finish_episodes(environment, moved, terminals, config, interactions, step, release_distance):
    env=deepcopy(environment); ends=[]; gaps=[]
    objects={o.object_id:config.world.objects[o.polygon_index] for o in interactions if o.episode_enabled}
    for i,latches in enumerate(env['latches']):
        distances={key:separation(config.body.polygon(moved[i]),obj) for key,obj in objects.items()}
        gaps.append(distances)
        for key,episode in list(latches.items()):
            if episode is not None and (terminals[i] or distances[key]>=release_distance):
                ends.append({**episode,'end':step,'ending':'death' if terminals[i] else 'release',
                             'duration':step-episode['start']+1,'separation':distances[key]})
                latches[key]=None
    return env,ends,gaps


def ledger(energy, metabolism, contact, offered):
    metabolic_applied=min(energy,metabolism); contact_applied=min(energy-metabolic_applied,contact)
    after=max(0.0,energy-metabolism-contact); final=min(1.0,after+offered)
    return {'metabolic_requested':metabolism,'metabolic_applied':metabolic_applied,
            'contact_requested':contact,'contact_applied':contact_applied,
            'after_debit':after,'food_absorbed':final-after,'cap_loss':offered-(final-after),
            'net_reserve_change':final-energy}


def transition(state, config, controllers, rngs, allocation_rng, environment, interactions, release_distance):
    prey=tuple(replace(p,available=True,reappears_at_step=None)
        if not p.available and p.reappears_at_step is not None and p.reappears_at_step<=state.completed else p for p in state.prey)
    current=replace(state,prey=prey); proposals={}; exposures={}; counts={}
    for i,s in enumerate(current.controllers):
        if not s.terminal:
            rays=base.observe(current,config,i,True); baseline=base.observe(current,config,i,False)
            exposures[i]=sum(int((a+1e-9<b).sum()) for a,b in zip(rays,baseline))
            counts[i]=sum(x.is_compact for x in read_local_field(rays)[2])
            proposals[i]=choose_action(s,rays,controllers[i],rngs[i])
    turned,moved,contacts,events=resolve_motion(current,config,proposals,interactions)
    environment,starts,requests=start_episodes(environment,events,interactions,state.completed+1)
    offered=[0.0]*len(moved); fed=[[] for _ in moved]; claims=[]; updated=[]
    for p in prey:
        eligible=[]
        if p.available:
            for i in proposals:
                if swept_mouth_contact(turned[i],moved[i],p.position(state.completed,config.moving),
                    p.position(state.completed+1,config.moving),p.prey_radius,
                    mouth_radius=config.mouth_radius,mouth_forward=config.mouth_forward): eligible.append(i)
        winner=base.allocate(eligible,allocation_rng)
        if winner is not None:
            offered[winner]+=p.energy_yield; fed[winner].append(p.identifier)
            updated.append(replace(p,available=False,reappears_at_step=state.completed+p.reappearance_delay+1))
            claims.append({'prey_id':p.identifier,'eligible':eligible,'winner':winner,'allocation_draw':len(eligible)>1})
        else: updated.append(p)
    states=[]; records=[]; step=state.completed+1
    for i,s in enumerate(current.controllers):
        if s.terminal:
            states.append(s); records.append({'energy':0.0,'terminal':True,'pose':list(asdict(moved[i]).values()),
                'mode':'terminal','authority':'terminal','fed_ids':[],'exposure_rays':0,'contact':False,
                'metabolic_cost':0.0,'offered_energy':0.0,'absorbed_energy':0.0,'net_energy':0.0,
                'ledger':ledger(0,0,0,0),'contact_requests':[],'ordinary_mode':'terminal','candidate_scores':[]})
            continue
        proposal=proposals[i]; motion=bodily_motion(current.poses[i],moved[i])
        requested=sum(e['requested_cost'] for e in requests[i])
        after,diagnostic=complete(s,proposal,controllers[i],motion,offered[i],config.metabolic_cost+requested)
        diagnostic['metabolic_cost']=config.metabolic_cost
        states.append(after)
        records.append({'energy':after.energy,'terminal':after.terminal,'pose':list(asdict(moved[i]).values()),
            'mode':proposal.decision.mode,'authority':proposal.authority,'issued':proposal.issued,
            'effective':proposal.effective,'ordinary':proposal.associative.decision.action,
            'ordinary_mode':proposal.associative.decision.mode,'selected_key':proposal.associative.selected_key,
            'candidate_scores':[asdict(x) for x in proposal.associative.candidate_scores],
            'selection_source':proposal.associative.selection_source,'compact_candidates':counts[i],
            'fed_ids':fed[i],'exposure_rays':exposures[i],'contact':'pair' in contacts,
            'body_motion':asdict(motion),'anchor':None if after.anchor is None else asdict(after.anchor),
            'orientation':asdict(after.orientation),'contact_requests':requests[i],
            'ledger':ledger(s.energy,config.metabolic_cost,requested,offered[i]),**diagnostic})
    environment,ends,gaps=finish_episodes(environment,moved,[s.terminal for s in states],config,interactions,step,release_distance)
    next_state=base.WorldState(moved,tuple(states),tuple(updated),step)
    return next_state,environment,{'step':step,'organisms':records,'claims':claims,'contacts':contacts,
        'solver_events':events,'episode_starts':starts,'episode_ends':ends,'environment':deepcopy(environment),'polygon_separations':gaps,
        'prey_before':[{'id':p.identifier,'position':p.position(state.completed,config.moving),'available':p.available} for p in prey],
        'prey_after':[{'id':p.identifier,'position':p.position(next_state.completed,config.moving),'available':p.available,
                      'reappears_at_step':p.reappears_at_step} for p in updated]}
