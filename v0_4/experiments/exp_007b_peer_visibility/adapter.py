"""EXP-007B: inherited transition with focal-only one-step diagnostic hooks.
Controllers own the declared learning changes; passive diagnostics never enter them.
"""
from copy import deepcopy
from dataclasses import replace,asdict
import numpy as np
from v0_4.experiments.exp_004_contact_cost.adapter import (
    base,resolve_motion as inherited_resolve_motion,start_episodes,finish_episodes,ledger,
    swept_mouth_contact,read_local_field,bodily_motion)
from v0_4.seed_model.controller import choose_action,complete
from v0_4.experiments.exp_005_color_association import sensor
from v0_4.experiments.exp_006_feeding_conditioning.controller import LocalView
from .observer import transition_context


def resolve_motion(state, config, proposals, interactions, peer_contact):
    if peer_contact or len(state.poses)==1:
        return inherited_resolve_motion(state,config,proposals,interactions)
    # P: resolve each body through the actual inherited static-world solver,
    # without the other body participating in clearance, collision or rollback.
    turned=list(state.poses);moved=list(state.poses);events=[]
    for i,s in enumerate(state.controllers):
        if s.terminal:continue
        local=replace(state,poses=(state.poses[i],),controllers=(s,))
        t,m,contacts,e=inherited_resolve_motion(local,config,{0:proposals[i]},interactions)
        if contacts:raise RuntimeError('peer-free resolver emitted pair contact')
        turned[i]=t[0];moved[i]=m[0]
        events.extend({**event,'role':i+1} for event in e)
    return tuple(turned),tuple(moved),[],events


def transition(state, config, controllers, rngs, allocation_rng, environment, interactions, release_distance, appearance, arm, mode, roles, *, instrument=True, hidden_focal=None, zero_focal=None, fixed_peer=None, captured_proposals=None):
    prey=tuple(replace(p,available=True,reappears_at_step=None)
        if not p.available and p.reappears_at_step is not None and p.reappears_at_step<=state.completed else p for p in state.prey)
    current=replace(state,prey=prey); proposals={}; exposures={}; counts={}; sensory={}
    for i,s in enumerate(current.controllers):
        if not s.terminal:
            rays,chroma,provenance=sensor.observe(current,config,i,appearance,i!=hidden_focal and mode['peer_visible'])
            baseline=base.observe(current,config,i,False)
            inputs=chroma if arm['color'] else tuple(np.zeros_like(x) for x in chroma)
            sensory[i]={'distances':[x.tolist() for x in rays],'contrasts':[x.tolist() for x in inputs],
                        'world_contrasts':[x.tolist() for x in chroma],'provenance':provenance}
            exposures[i]=sum(int((a+1e-9<b).sum()) for a,b in zip(rays,baseline))
            counts[i]=sum(x.is_compact for x in read_local_field(rays)[2])
            ctrl=controllers[i]
            if i==zero_focal:
                from .counterfactual import ZeroValueController
                ctrl=ZeroValueController(ctrl)
            proposals[i]=choose_action(s,rays,LocalView(ctrl,inputs),rngs[i])
            if fixed_peer and i in fixed_peer:
                from .run import sha
                if sha(asdict(proposals[i]))!=sha(asdict(fixed_peer[i])):raise RuntimeError('peer proposal changed in focal-only branch')
                proposals[i]=fixed_peer[i]
    if captured_proposals is not None:captured_proposals.update(proposals)
    turned,moved,contacts,events=resolve_motion(current,config,proposals,interactions,mode['peer_contact'])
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
                'ledger':ledger(0,0,0,0),'contact_requests':[],'ordinary_mode':'terminal','candidate_scores':[],'representation':controllers[i].memory_config.representation,'sensory':None,'chromatic_decision':None,'memory_credit':None})
            continue
        proposal=proposals[i]; motion=bodily_motion(current.poses[i],moved[i])
        requested=sum(e['requested_cost'] for e in requests[i])
        after,diagnostic=complete(s,proposal,controllers[i],motion,offered[i],config.metabolic_cost+requested)
        diagnostic['metabolic_cost']=config.metabolic_cost
        credit={'enabled':controllers[i].enabled, 'before':asdict(s.memory),
            'queried':asdict(proposal.associative.memory_state), 'after':asdict(after.memory),
            'reward': None if after.memory.representation!='hue_issued_approach_v1' else after.energy-s.energy+min(s.energy,config.metabolic_cost)}
        cd=proposal.associative
        neutral_action=cd.chroma_candidates[cd.neutral_index]['action'] if cd.neutral_index is not None else cd.decision.action
        changed_action=tuple(cd.decision.action)!=tuple(neutral_action)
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
            'ledger':ledger(s.energy,config.metabolic_cost,requested,offered[i]),
            'representation':controllers[i].memory_config.representation,'sensory':sensory[i],'memory_credit':credit,
            'action_learning':getattr(cd,'action_learning',None),
            'chromatic_decision':{'candidates':cd.chroma_candidates,'neutral_index':cd.neutral_index,'chosen_index':cd.chosen_index,
                'ranking_changed':cd.ranking_changed,'proposal_action_changed':changed_action,
                'executed_action_changed':changed_action and proposal.authority=='proposal'},**diagnostic})
    environment,ends,gaps=finish_episodes(environment,moved,[s.terminal for s in states],config,interactions,step,release_distance)
    next_state=base.WorldState(moved,tuple(states),tuple(updated),step)
    context=transition_context(state,next_state,records,events,claims,sensory,roles) if instrument else None
    return next_state,environment,{'context':context,'step':step,'organisms':records,'claims':claims,'contacts':contacts,
        'solver_events':events,'episode_starts':starts,'episode_ends':ends,'environment':deepcopy(environment),'polygon_separations':gaps,
        'prey_before':[{'id':p.identifier,'position':p.position(state.completed,config.moving),'available':p.available} for p in prey],
        'prey_after':[{'id':p.identifier,'position':p.position(next_state.completed,config.moving),'available':p.available,
                      'reappears_at_step':p.reappears_at_step} for p in updated]}
