"""Passive validation of recorded energy, local credit, authority and motion."""
from dataclasses import asdict, replace
import math
import numpy as np
from . import run
from .controller import CandidateController
from v0_4.reference import associative_memory as am
from v0_4.experiments.exp_005_color_association.controller import merged_contrasts, chroma_summary
from v0_4.reference.instinct import read_local_field, _directed_action
from v0_4.reference.energy import effective_action


def equal(a,b,message):
    if run.sha(a)!=run.sha(b):raise RuntimeError(message)


def memory_state(d):
    return am.AssociativeMemoryState(**{**d,
        'entries':tuple(am.AssociationEntry(tuple(x['key']),x['value'],x['last_update_transition']) for x in d['entries']),
        'trace':tuple(am.TraceOccurrence(tuple(x['key']),x['age']) for x in d['trace'])})


def validate_memory(own,controller,energy,learning=True,acquire=True):
    credit=own['memory_credit'];before=memory_state(credit['before']);queried=before
    enabled=controller.enabled and learning
    rays=tuple(np.asarray(x) for x in own['sensory']['distances'])
    contrasts=own['sensory']['contrasts'];cd=own['chromatic_decision']
    segments=tuple(s for s in read_local_field(rays)[2] if s.is_compact) if own['ordinary_mode']=='approach' else ()
    if len(segments)!=len(cd['candidates']):raise RuntimeError('candidate segmentation mismatch')
    for seg,d in zip(segments,cd['candidates']):
        action=_directed_action(seg.center_bearing_rad);median,hue=chroma_summary(merged_contrasts(contrasts),seg)
        # Candidate neutral diagnostics remain the exact historical geometric representation.
        cfg=run.prior.ChromaConfig(representation=run.prior.REPRESENTATION) if isinstance(controller,CandidateController) else controller.memory_config
        key=am.association_key(rays,energy,seg,action,cfg)+(hue,)
        equal((d['key'],d['action'],d['median_contrast'],d['chroma_bin']), (key,action,median,hue),'candidate representation mismatch')
        value=0.0
        if enabled and not isinstance(controller,CandidateController):value,queried=am.score(queried,key,cfg)
        if d['score']!=value:raise RuntimeError('candidate score mismatch')
    al=own.get('action_learning')
    if isinstance(controller,CandidateController):
        colored=merged_contrasts(contrasts);colored=colored[np.abs(colored)>1/3]
        hue=int(np.sign(colored[0])) if len(colored)>=2 and np.all(np.sign(colored)==np.sign(colored[0])) else 0
        eligible=bool(segments and hue)
        if eligible!=(al is not None):raise RuntimeError('eligibility mismatch')
        if eligible:
            value,queried=am.score(before,(hue,0),controller.memory_config) if enabled else (0.0,before)
            entry=next((e for e in before.entries if e.key==(hue,0)),None)
            hit=enabled and entry is not None and before.completed_transitions-entry.last_update_transition<=controller.memory_config.retention_max_age
            p=min(.95,max(.10,.75+16*value))
            selected='approach' if al['draw']<p else 'reorientation'
            if not 0<=al['draw']<1:raise RuntimeError('invalid selector draw')
            equal((al['key'],al['value'],al['retrieval'],al['approach_probability'],al['selected']),((hue,0),value,hit,p,selected),'action score/selection mismatch')
            command=al['alternatives'][0 if selected=='approach' else 1]
            equal(own['ordinary'],command,'selected command mismatch')
            equal(own['selected_key'],(hue,0) if selected=='approach' else None,'issued key mismatch')
    elif segments:
        chosen=min(range(len(segments)),key=lambda j:(-cd['candidates'][j]['score'],segments[j].min_distance,j))
        if cd['chosen_index']!=chosen:raise RuntimeError('reference selection mismatch')
        equal(own['selected_key'],cd['candidates'][chosen]['key'],'reference selected key mismatch')
    equal(asdict(queried),credit['queried'],'retrieval state mismatch')
    actual_controller=replace(controller,enabled=enabled)
    after,_=actual_controller.complete(queried,selected_key=tuple(own['selected_key']) if own.get('selected_key') else None,
        mode=own['mode'],energy_before=energy,energy_after=own['energy']) if acquire else (queried,None)
    equal(asdict(after),credit['after'],'signed credit mismatch')
    if own['authority']=='proposal':equal(own['issued'],own['ordinary'],'proposal authority mismatch')
    equal(own['effective'],effective_action(own['issued'],energy),'effective action mismatch')
    return before,after


def validate_rows(c,case,arm,rows,sc,initial,controller,properties,phase=None):
    energy=initial.controllers[0].energy;dead=False;pose=initial.poses[0]
    env=run.physical.new_environment(1,properties);last_memory=initial.controllers[0].memory
    colors=run.prior.appearance(c,case);prey=initial.prey
    for row in rows:
        if len(row['organisms'])!=1:raise RuntimeError('solitary shape mismatch')
        own=row['organisms'][0];new_pose=run.BodyPose(*own['pose'])
        prey=tuple(replace(p,available=True,reappears_at_step=None)
            if not p.available and p.reappears_at_step is not None and p.reappears_at_step<=row['step']-1 else p for p in prey)
        equal(row['prey_before'],[{'id':p.identifier,'position':p.position(row['step']-1,sc.moving),'available':p.available} for p in prey],'prey schedule mismatch')
        turned=run.BodyPose(pose.x,pose.y,new_pose.heading)
        captured=[p.identifier for p in prey if not dead and p.available and run.physical.swept_mouth_contact(turned,new_pose,
            p.position(row['step']-1,sc.moving),p.position(row['step'],sc.moving),p.prey_radius,
            mouth_radius=sc.mouth_radius,mouth_forward=sc.mouth_forward)]
        equal(captured,own['fed_ids'],'physical capture mismatch')
        equal(row['claims'],[{'prey_id':identifier,'eligible':[0],'winner':0,'allocation_draw':False} for identifier in captured],'capture allocation mismatch')
        prey=tuple(replace(p,available=False,reappears_at_step=row['step']+p.reappearance_delay) if p.identifier in captured else p for p in prey)
        equal(row['prey_after'],[{'id':p.identifier,'position':p.position(row['step'],sc.moving),'available':p.available,'reappears_at_step':p.reappears_at_step} for p in prey],'post-capture schedule mismatch')
        if not run.valid_pose(sc.world,new_pose,sc.body):raise RuntimeError('invalid accepted pose')
        for event in row['solver_events']:
            if event['role']!=1 or event['pair'] or not 0<=event['substep']<sc.contact_substeps:raise RuntimeError('invalid solver event')
            polygon=sc.body.polygon(run.BodyPose(*event['candidate']))
            hits=[p.object_id for p in properties if run.overlaps(polygon,sc.world.objects[p.polygon_index])]
            wall=not all(1e-8<=x<=sc.world.width-1e-8 and 1e-8<=y<=sc.world.height-1e-8 for x,y in polygon.vertices)
            equal((event['object_ids'],event['wall']),(hits,wall),'false collision attribution')
        env,starts,requests=run.physical.start_episodes(env,row['solver_events'],properties,row['step'])
        equal(starts,row['episode_starts'],'episode start mismatch')
        offered=.25*len(own['fed_ids']);metabolism=0 if dead else c['metabolic_cost']
        ledger=run.physical.ledger(energy,metabolism,sum(r['requested_cost'] for r in requests[0]),offered)
        if ledger!=own['ledger']:raise RuntimeError('energy ledger mismatch')
        if own['energy']!=min(1,ledger['after_debit']+offered) or own['terminal']!=(own['energy']<=0):raise RuntimeError('reserve mismatch')
        if own['absorbed_energy']!=ledger['food_absorbed'] or own['offered_energy']!=offered:raise RuntimeError('feeding ledger mismatch')
        if dead:
            if own['sensory'] is not None or own['authority']!='terminal' or offered:raise RuntimeError('terminal resurrection')
        else:
            equal(asdict(run.bodily_motion(pose,new_pose)),own['body_motion'],'realized motion mismatch')
            sensory=own['sensory'];distances=np.array(sensory['distances']);values=np.array(sensory['contrasts'])
            if distances.shape!=(2,c['body']['n_rays_per_eye']) or not np.isfinite(distances).all() or (distances<0).any() or (distances>sc.body.max_range).any():raise RuntimeError('invalid sensor shape')
            equal(values.tolist(),sensory['world_contrasts'],'sensory input mismatch')
            labels=['walls']+[f'static-{j}' for j in range(len(sc.world.objects))]+[p['id'] for p in row['prey_before'] if p['available']]
            provenance=sensory['provenance'];equal(labels,provenance['surface_labels'],'surface label mismatch')
            idx=np.array(provenance['winning_surfaces']);palette=[0.0]+[run.prior.sensor.Reflectance(tuple(colors['food' if label.startswith('prey') else 'obstacles' if label.startswith('static') else 'neutral'])).contrast for label in labels]
            if idx.shape!=distances.shape or (idx<-1).any() or (idx>=len(labels)).any():raise RuntimeError('invalid surface provenance')
            equal(np.array(palette)[idx+1].tolist(),values.tolist(),'color provenance mismatch')
            before,last_memory=validate_memory(own,controller,energy,learning=phase not in ('pre','familiarization'),acquire=phase in (None,'acquisition'))
            equal(asdict(before),asdict(initial.controllers[0].memory) if phase else asdict(previous_memory if 'previous_memory' in locals() else initial.controllers[0].memory),'memory chain mismatch')
            previous_memory=last_memory
        env,ends,gaps=run.physical.finish_episodes(env,(new_pose,),(own['terminal'],),sc,properties,row['step'],c['release_distance_body_lengths'])
        equal((env,ends,gaps),(row['environment'],row['episode_ends'],row['polygon_separations']),'episode release mismatch')
        energy=own['energy'];dead=own['terminal'];pose=new_pose
    return last_memory


def validate_record(c,case,arm,r):
    equal((r['case_id'],r['condition'],r['mapping']),(case['case_id'],arm,case['food_hue']),'record assignment mismatch')
    sc,state,controllers,_,_,properties=run.initial_world(c,case,arm)
    a=r['autonomous'];rows=a['trace']
    if len(rows)!=c['horizon'] or [x['step'] for x in rows]!=list(range(1,c['horizon']+1)):raise RuntimeError('horizon mismatch')
    equal(a['geometry'],run.geometry(sc,state,properties,c,case),'autonomous geometry mismatch')
    final_memory=validate_rows(c,case,arm,rows,sc,state,controllers[0],properties)
    equal(asdict(final_memory),a['final_state']['controllers'][0]['memory'],'final memory mismatch')
    equal(a['outcomes'],run.outcomes(c,rows),'outcome mismatch')
    for sign,phases in r['conditioning'].items():
        retained=None
        for phase,count in [('familiarization',c['probe']['familiarization']),('pre',c['probe']['choices']),('acquisition',c['probe']['acquisition']),('post',c['probe']['choices'])]:
            if len(phases[phase])!=count:raise RuntimeError('probe schedule mismatch')
            for trial,item in enumerate(phases[phase]):
                distance=c['probe']['acquisition_distance' if phase=='acquisition' else 'assessment_distance']
                ps,initial,pc,_,pp=run.probe_world(c,case,arm,sign,distance,retained)
                equal((item['phase'],item['trial'],item['geometry']),(phase,trial,run.geometry(ps,initial,pp,c,case)),'probe assignment mismatch')
                after=validate_rows(c,case,arm,[item['row']],ps,initial,pc[0],pp,phase)
                own=item['row']['organisms'][0]
                if phase!='acquisition' and (own['fed_ids'] or own['ledger']['contact_requested']):raise RuntimeError('probe immediate outcome')
                if phase=='acquisition':retained=after
