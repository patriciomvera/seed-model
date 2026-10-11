"""Synchronous simulator; observer pose and IDs never enter controller functions."""
from dataclasses import dataclass, replace, asdict
import math
from v0_4.reference.geometry import World, point_segment_distances
from v0_4.reference.pose import BodyPose
from v0_4.reference.binocular import sample_binocular
from v0_4.reference.collision import swept_forward
from v0_4.reference.moving_prey import swept_mouth_contact
from v0_4.reference.orientation import bodily_motion
from v0_4.reference.instinct import read_local_field
from v0_4.reference.static_foraging import StaticFood, _food_polygon
from v0_4.reference.food import Food
from .controller import choose_action, complete
from .embodiment import valid_pose, overlaps, sample


@dataclass(frozen=True)
class WorldState:
    poses: tuple
    controllers: tuple
    prey: tuple
    completed: int = 0


@dataclass(frozen=True)
class WorldConfig:
    world: World
    body: object
    metabolic_cost: float
    moving: bool = True
    legacy_disc: bool = False
    mouth_radius: float = .1
    mouth_forward: float = .5
    contact_substeps: int = 32


def scene(state, config, focal, visible):
    polygons=[]
    for p in state.prey:
        if p.available:
            position=p.position(state.completed,config.moving)
            if config.legacy_disc:
                polygons.append(_food_polygon(StaticFood(Food(*position,.05,p.identifier),p.energy_yield),12))
            else:
                angle=p.phase+p.sign*p.angular_speed*state.completed if config.moving else p.phase
                polygons.append(config.body.prey_polygon(position,angle))
    if visible:
        for i,(pose,controller) in enumerate(zip(state.poses,state.controllers)):
            if i!=focal and not controller.terminal:
                polygons.append(config.body.polygon(pose))
    return World(config.world.width,config.world.height,config.world.objects+tuple(polygons))


def observe(state, config, focal, visible):
    w=scene(state,config,focal,visible)
    if config.legacy_disc:
        return sample_binocular(w,state.poses[focal],config.body).ordered_distances()
    return sample(w,state.poses[focal],config.body)


def resolve_motion(state, config, proposals):
    active=[i for i,s in enumerate(state.controllers) if not s.terminal]
    poses=list(state.poses); contacts=set()
    if config.legacy_disc:
        if len(poses)!=1: raise ValueError('legacy disc parity path is solitary only')
        turned=poses[0].turned(proposals[0].effective[0])
        return (turned,), (swept_forward(config.world,turned,proposals[0].effective[1],config.body),), []
    # A conservative enclosing-circle clearance proves that the whole turn and
    # translation are contact-free; direct kinematics then avoid needless substeps.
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
        return tuple(turned),tuple(moved),[]
    def resolve(candidates):
        blocked={i for i in active if not valid_pose(config.world,candidates[i],config.body)}
        if len(active)==2:
            a,b=active
            # Check candidates, and recheck against any static rollback before accepting.
            if overlaps(config.body.polygon(candidates[a]),config.body.polygon(candidates[b])):
                blocked.update(active); contacts.add('pair')
            for i in active:
                j=1-i
                if j in blocked and overlaps(config.body.polygon(candidates[i]),config.body.polygon(poses[j])):
                    blocked.update(active); contacts.add('pair')
        for i in blocked:
            candidates[i]=poses[i]
            if not valid_pose(config.world,poses[i],config.body): raise RuntimeError('invalid previous body pose')
        return candidates
    # Rotation changes the polygon; resolve it as a physical turn, then translation.
    for _ in range(config.contact_substeps):
        candidates=list(poses)
        for i in active: candidates[i]=poses[i].turned(proposals[i].effective[0]/config.contact_substeps)
        poses=resolve(candidates)
    turned=tuple(poses)
    for _ in range(config.contact_substeps):
        candidates=list(poses)
        for i in active:
            d=proposals[i].effective[1]/config.contact_substeps
            candidates[i]=poses[i].translated(d*math.cos(poses[i].heading),d*math.sin(poses[i].heading))
        poses=resolve(candidates)
    return turned,tuple(poses),sorted(contacts)


def allocate(eligible, rng):
    """Uniform contested claim; exclusive claims consume no allocation randomness."""
    if not eligible: return None
    return eligible[0] if len(eligible)==1 else eligible[int(rng.integers(len(eligible)))]


def transition(state, config, controllers, rngs, allocation_rng, visible):
    prey=tuple(replace(p,available=True,reappears_at_step=None)
        if not p.available and p.reappears_at_step is not None and p.reappears_at_step<=state.completed else p
        for p in state.prey)
    current=replace(state,prey=prey); proposals={}; exposures={}; counts={}
    for i,s in enumerate(current.controllers):
        if not s.terminal:
            rays=observe(current,config,i,visible)
            baseline=observe(current,config,i,False) if visible else rays
            exposures[i]=sum(int((a+1e-9<b).sum()) for a,b in zip(rays,baseline))
            counts[i]=sum(x.is_compact for x in read_local_field(rays)[2])
            proposals[i]=choose_action(s,rays,controllers[i],rngs[i])
    turned,moved,contacts=resolve_motion(current,config,proposals)
    offered=[0.0]*len(moved); fed=[[] for _ in moved]; claims=[]; updated=[]
    for p in prey:
        eligible=[]
        if p.available:
            for i in proposals:
                if swept_mouth_contact(turned[i],moved[i],p.position(state.completed,config.moving),
                    p.position(state.completed+1,config.moving),p.prey_radius,
                    mouth_radius=config.mouth_radius,mouth_forward=config.mouth_forward): eligible.append(i)
        winner=allocate(eligible,allocation_rng)
        if winner is not None:
            offered[winner]+=p.energy_yield; fed[winner].append(p.identifier)
            updated.append(replace(p,available=False,reappears_at_step=state.completed+p.reappearance_delay+1))
            claims.append({'prey_id':p.identifier,'eligible':eligible,'winner':winner,'allocation_draw':len(eligible)>1})
        else: updated.append(p)
    states=[]; records=[]
    for i,s in enumerate(current.controllers):
        if s.terminal:
            states.append(s); records.append({'energy':0.0,'terminal':True,'pose':list(asdict(moved[i]).values()),
                'mode':'terminal','authority':'terminal','fed_ids':[],'exposure_rays':0,'contact':False,
                'metabolic_cost':0.0,'offered_energy':0.0,'absorbed_energy':0.0,'net_energy':0.0})
            continue
        proposal=proposals[i]; motion=bodily_motion(current.poses[i],moved[i])
        after,diagnostic=complete(s,proposal,controllers[i],motion,offered[i],config.metabolic_cost)
        states.append(after)
        records.append({'energy':after.energy,'terminal':after.terminal,'pose':list(asdict(moved[i]).values()),
            'mode':proposal.decision.mode,'authority':proposal.authority,'issued':proposal.issued,
            'effective':proposal.effective,'ordinary':proposal.associative.decision.action,
            'selection_source':proposal.associative.selection_source,'compact_candidates':counts[i],
            'fed_ids':fed[i],'exposure_rays':exposures[i],'contact':'pair' in contacts,
            'body_motion':asdict(motion),'anchor':None if after.anchor is None else asdict(after.anchor),
            'orientation':asdict(after.orientation),**diagnostic})
    next_state=WorldState(moved,tuple(states),tuple(updated),state.completed+1)
    return next_state, {'step':next_state.completed,'organisms':records,'claims':claims,'contacts':contacts,
        'prey_before':[{'id':p.identifier,'position':p.position(state.completed,config.moving),'available':p.available} for p in prey],
        'prey_after':[{'id':p.identifier,'position':p.position(next_state.completed,config.moving),'available':p.available,
                      'reappears_at_step':p.reappears_at_step} for p in updated]}
