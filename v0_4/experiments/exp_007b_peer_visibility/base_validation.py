"""EXP-007B: passive allocation, visibility, contact, energy and memory validation."""
from dataclasses import asdict,replace
from collections import defaultdict
import numpy as np
from . import run,observer
from v0_4.experiments.exp_006_feeding_conditioning.validation import validate_memory,equal
from v0_4.reference import recovery
from v0_4.reference.orientation import BodilyMotion

_VALIDATED=set()


def validate_record(c,case,arm,mode,r):
    key=(run.sha(r),run.sha(c),run.sha(case),arm,mode)
    if key in _VALIDATED:return
    sc,initial,controllers,rngs,allocation,properties,roles=run.initial_world(c,case,arm,mode)
    settings=c['world_modes'][mode];n=len(roles);rows=r['trace']
    equal((r['label'],r['case_id'],r['partition'],r['arm'],r['mode'],r['mapping'],r['roles'],r['horizon']),
          (run.LABEL,case['case_id'],case['partition'],arm,mode,case['food_hue'],roles,c['horizon']),'record assignment mismatch')
    if len(rows)!=c['horizon'] or [x['step'] for x in rows]!=list(range(1,c['horizon']+1)):raise RuntimeError('horizon mismatch')
    equal(r['initial'],{'state':asdict(initial),'rngs':[g.bit_generator.state for g in rngs],'allocation_rng':allocation.bit_generator.state},'initial state/stream mismatch')
    equal(r['geometry'],run.part_a.geometry(sc,initial,properties,c,case),'geometry changed')
    state=initial;prey=initial.prey;energies=[s.energy for s in initial.controllers];dead=[False]*n
    memories=[s.memory for s in initial.controllers];recoveries=[s.recovery for s in initial.controllers]
    poses=initial.poses;env=run.part_a.physical.new_environment(n,properties);colors=run.part_a.prior.appearance(c,case)
    for row in rows:
        step=row['step'];own=row['organisms']
        if len(own)!=n:raise RuntimeError('role shape mismatch')
        due=[p.identifier for p in prey if not p.available and p.reappears_at_step is not None and p.reappears_at_step<=step-1]
        prey=tuple(replace(p,available=True,reappears_at_step=None) if p.identifier in due else p for p in prey)
        equal(row['prey_before'],[{'id':p.identifier,'position':p.position(step-1,sc.moving),'available':p.available} for p in prey],'prey availability/schedule mismatch')
        moved=tuple(run.BodyPose(*o['pose']) for o in own)
        if not all(run.valid_pose(sc.world,p,sc.body) for p in moved):raise RuntimeError('invalid accepted static pose')
        if settings['peer_contact'] and n==2 and not any(dead) and run.overlaps(sc.body.polygon(moved[0]),sc.body.polygon(moved[1])):
            raise RuntimeError('accepted peer penetration')
        groups=defaultdict(dict)
        for event in row['solver_events']:
            i=event['role']-1
            if not 0<=i<n or dead[i] or event['phase'] not in ('turn','translation') or not 0<=event['substep']<sc.contact_substeps:raise RuntimeError('invalid solver event')
            polygon=sc.body.polygon(run.BodyPose(*event['candidate']))
            hits=[p.object_id for p in properties if run.overlaps(polygon,sc.world.objects[p.polygon_index])]
            wall=not all(1e-8<=x<=sc.world.width-1e-8 and 1e-8<=y<=sc.world.height-1e-8 for x,y in polygon.vertices)
            equal((event['object_ids'],event['wall']),(hits,wall),'false static/wall attribution')
            if not run.valid_pose(sc.world,run.BodyPose(*event['accepted_before']),sc.body):raise RuntimeError('invalid accepted-before pose')
            if event['pair'] and (not settings['peer_contact'] or n!=2 or any(dead)):raise RuntimeError('peer contact mode leak')
            groups[(event['phase'],event['substep'])][i]=event
        for group in groups.values():
            if any(e['pair'] for e in group.values()):
                if set(group)!={0,1} or not all(e['pair'] for e in group.values()):raise RuntimeError('incomplete pair event')
                polygons=[sc.body.polygon(run.BodyPose(*group[i]['candidate'])) for i in (0,1)]
                accepted=[sc.body.polygon(run.BodyPose(*group[i]['accepted_before'])) for i in (0,1)]
                supported=run.overlaps(*polygons) or any((group[j]['wall'] or group[j]['object_ids']) and run.overlaps(polygons[i],accepted[j]) for i,j in ((0,1),(1,0)))
                if not supported:raise RuntimeError('unverified peer rollback')
        if ('pair' in row['contacts'])!=any(e['pair'] for e in row['solver_events']):raise RuntimeError('pair contact summary mismatch')
        env,starts,requests=run.part_a.physical.start_episodes(env,row['solver_events'],properties,step)
        equal(starts,row['episode_starts'],'episode starts mismatch')
        offered=[0.0]*n;fed=[[] for _ in range(n)];claims=[];updated=[]
        for p in prey:
            eligible=[]
            if p.available:
                for i in range(n):
                    if not dead[i]:
                        turned=run.BodyPose(poses[i].x,poses[i].y,moved[i].heading)
                        if run.part_a.physical.swept_mouth_contact(turned,moved[i],p.position(step-1,sc.moving),p.position(step,sc.moving),p.prey_radius,mouth_radius=sc.mouth_radius,mouth_forward=sc.mouth_forward):eligible.append(i)
            winner=run.part_a.physical.base.allocate(eligible,allocation)
            if winner is not None:
                offered[winner]+=p.energy_yield;fed[winner].append(p.identifier)
                claims.append({'prey_id':p.identifier,'eligible':eligible,'winner':winner,'allocation_draw':len(eligible)>1})
                updated.append(replace(p,available=False,reappears_at_step=step+p.reappearance_delay))
            else:updated.append(p)
        equal(claims,row['claims'],'unique uniform allocation mismatch')
        if len({x['prey_id'] for x in claims})!=len(claims):raise RuntimeError('duplicate prey allocation')
        equal(row['prey_after'],[{'id':p.identifier,'position':p.position(step,sc.moving),'available':p.available,'reappears_at_step':p.reappears_at_step} for p in updated],'post-allocation resource mismatch')
        for i,o in enumerate(own):
            equal(fed[i],o['fed_ids'],'capture winner mismatch')
            metabolism=0 if dead[i] else c['metabolic_cost'];contact=sum(x['requested_cost'] for x in requests[i])
            ledger=run.part_a.physical.ledger(energies[i],metabolism,contact,offered[i])
            if o['ledger']!=ledger or o['energy']!=min(1,ledger['after_debit']+offered[i]) or o['terminal']!=(o['energy']<=0):raise RuntimeError('energy ledger mismatch')
            if o['absorbed_energy']!=ledger['food_absorbed'] or o['offered_energy']!=offered[i] or o['metabolic_cost']!=metabolism:raise RuntimeError('consequence mismatch')
            if abs(o['energy']-energies[i]+ledger['metabolic_applied']+ledger['contact_applied']-ledger['food_absorbed'])>1e-12:raise RuntimeError('unbalanced individual energy')
            equal(requests[i],o['contact_requests'],'contact debit identity mismatch')
            if dead[i]:
                if o['authority']!='terminal' or o['sensory'] is not None or contact or offered[i]:raise RuntimeError('dead body fed, charged or sensing')
                if moved[i]!=poses[i]:raise RuntimeError('dead body moved')
                continue
            equal(asdict(run.part_a.bodily_motion(poses[i],moved[i])),o['body_motion'],'body feedback mismatch')
            sensory=o['sensory'];rays=np.array(sensory['distances']);contrasts=np.array(sensory['contrasts']);prov=sensory['provenance']
            if rays.shape!=(2,c['body']['n_rays_per_eye']) or not np.isfinite(rays).all() or (rays<0).any() or (rays>sc.body.max_range).any():raise RuntimeError('invalid raw distances')
            equal(sensory['world_contrasts'],sensory['contrasts'],'chromatic input changed')
            labels=['walls']+[f'static-{j}' for j in range(len(sc.world.objects))]+[p.identifier for p in prey if p.available]
            if settings['peer_visible']:
                labels += [f'body-{j+1}' for j in range(n) if j!=i and not dead[j]]
            equal(labels,prov['surface_labels'],'visibility/occlusion mode leak')
            idx=np.array(prov['winning_surfaces'])
            if idx.shape!=rays.shape or (idx<-1).any() or (idx>=len(labels)).any():raise RuntimeError('invalid surface provenance')
            palette=[0.0]+[run.part_a.prior.sensor.Reflectance(tuple(colors['food' if name.startswith('prey') else 'obstacles' if name.startswith('static') else 'neutral'])).contrast for name in labels]
            equal(np.array(palette)[idx+1].tolist(),contrasts.tolist(),'surface hue provenance mismatch')
            equal({name:int((idx==j).sum()) for j,name in enumerate(labels)},prov['contribution_bins'],'visible-surface denominator mismatch')
            before,after=validate_memory(o,controllers[i],energies[i])
            equal(asdict(before),asdict(memories[i]),'private memory chain mismatch');memories[i]=after
            active=recovery.active(recoveries[i])
            if (o['authority']=='recovery')!=active:raise RuntimeError('inherited recovery priority changed')
            if active:equal(o['issued'],recovery.action(recoveries[i]),'original recovery motor changed')
            recoveries[i]=recovery.update(recoveries[i],expected_forward=o['effective'][1],issued_turn=o['issued'][0],motion=BodilyMotion(**o['body_motion']))
        # Passive context uses only recorded measurements; no controller/world update.
        before=replace(initial,poses=poses,prey=tuple(replace(p,available=False) if p.identifier in due else p for p in prey),
            controllers=tuple(replace(initial.controllers[i],terminal=dead[i]) for i in range(n)),completed=step-1)
        # Preserve the true prior schedule for replenishment; current prey retains due fields
        # only until activation, so compare replenishment explicitly below.
        expected_context=observer.transition_context(before,replace(before,poses=moved,prey=tuple(updated)),own,row['solver_events'],claims,
            {i:o['sensory'] for i,o in enumerate(own) if not dead[i]},roles)
        expected_context['replenishments']=due
        equal(expected_context,row['context'],'passive observer interference/arithmetic mismatch')
        env,ends,gaps=run.part_a.physical.finish_episodes(env,moved,[o['terminal'] for o in own],sc,properties,step,c['release_distance_body_lengths']*sc.body.length)
        equal((env,ends,gaps),(row['environment'],row['episode_ends'],row['polygon_separations']),'episode release mismatch')
        energies=[o['energy'] for o in own];dead=[o['terminal'] for o in own];poses=moved;prey=tuple(updated)
    equal(r['outcomes'],observer.outcomes(c,rows,roles),'individual outcomes mismatch')
    equal(env,r['final_environment'],'final environment mismatch');equal(allocation.bit_generator.state,r['allocation_rng'],'tie RNG consumed without the prescribed contests')
    for i,o in enumerate(r['outcomes']):
        if abs(c['initial']['energy']+o['absorbed_energy']-o['metabolic_applied']-o['contact_applied']-o['final_energy'])>1e-12:raise RuntimeError('life energy imbalance')
        equal(asdict(memories[i]),r['final_state']['controllers'][i]['memory'],'final private memory mismatch')
        equal(asdict(recoveries[i]),r['final_state']['controllers'][i]['recovery'],'final original recovery mismatch')
        if r['final_state']['controllers'][i]['energy']!=o['final_energy']:raise RuntimeError('final reserve mismatch')
    _VALIDATED.add(key)
