"""Full inherited mechanics plus exact onset/snapshot/branch reconstruction."""
from dataclasses import asdict, replace
from . import run, adapter, counterfactual as cf
from .base_validation import validate_record as validate_base

_VALIDATED=set()


def validate_record(c,case,arm,mode,r):
    key=(run.sha(r),run.sha(c),run.sha(case),arm,mode)
    if key in _VALIDATED: return
    validate_base(c,case,arm,mode,r)
    sc,state,controllers,rngs,allocation,properties,roles=run.initial_world(c,case,arm)
    if properties or sc.world.objects or r['geometry']['objects']: raise RuntimeError('static geometry remains')
    previous=[False,False];preposes=state.poses;dead=[False,False];expected=[];previous_signatures=None
    for row in r['trace']:
        before=replace(state,poses=preposes,controllers=tuple(replace(s,terminal=dead[i]) for i,s in enumerate(state.controllers)))
        screen=cf.screen(before,sc,row,previous,c['analysis']['start_contact_tolerance'])
        if run.sha(screen)!=run.sha(row['encounter_screen']): raise RuntimeError('onset screening mismatch')
        expected.extend((row['step'],i+1) for i,s in enumerate(screen) if s['qualifies'])
        if previous_signatures and previous_signatures!=row['controller_signatures_before']: raise RuntimeError('private state/RNG chain broken')
        previous_signatures=row['controller_signatures_after']
        for o in row['organisms']:
            if o['ledger']['contact_applied'] or o['ledger']['contact_requested'] or o['contact_requests']: raise RuntimeError('static cost remains')
            if o.get('sensory') and any(s.startswith('static-') for s in o['sensory']['provenance']['surface_labels']): raise RuntimeError('static surface remains')
        if row['episode_starts'] or row['episode_ends'] or any(e['object_ids'] for e in row['solver_events']): raise RuntimeError('static event remains')
        previous=[s['visible'] for s in screen];preposes=tuple(run.BodyPose(*o['pose']) for o in row['organisms']);dead=[o['terminal'] for o in row['organisms']]
    if expected!=[(e['step'],e['role']) for e in r['encounters']]: raise RuntimeError('encounters omitted or selected using future outcomes')
    for e in r['encounters']:
        saved=e['snapshot'];before,rs,allocation,env=cf.restore(saved);i=e['role']-1;row=r['trace'][e['step']-1]
        if before.completed!=e['step']-1 or run.sha(saved)!=e['snapshot_hash']: raise RuntimeError('snapshot clock/hash mismatch')
        signatures=[run.sha({'state':asdict(s),'rng':g.bit_generator.state}) for s,g in zip(before.controllers,rs)]
        if signatures!=row['controller_signatures_before']: raise RuntimeError('counterfactual private state/RNG differs')
        previous_poses=r['initial']['state']['poses'] if e['step']==1 else [dict(zip(('x','y','heading'),o['pose'])) for o in r['trace'][e['step']-2]['organisms']]
        if run.sha([asdict(p) for p in before.poses])!=run.sha(previous_poses): raise RuntimeError('counterfactual preposes differ')
        proposals={}
        after,env,replay=adapter.transition(before,sc,controllers,rs,allocation,env,(),c['release_distance_body_lengths']*sc.body.length,
            run.part_a.prior.appearance(c,case),c['conditions'][arm],c['world_modes']['C'],roles,captured_proposals=proposals)
        post=cf.snapshot(after,rs,allocation,env)
        expected_event=cf.encounter(c,case,arm,sc,controllers,saved,i,proposals,row,post)
        if run.sha(expected_event)!=run.sha(e): raise RuntimeError('one-step branch or effect does not reproduce')
        signatures=[run.sha({'state':asdict(s),'rng':g.bit_generator.state}) for s,g in zip(after.controllers,rs)]
        if signatures!=row['controller_signatures_after']: raise RuntimeError('visible clone post-state/RNG differs')
        for name,b in e['branches'].items():
            if b['post']['state']['completed']!=e['step']: raise RuntimeError('branch advanced more than one step')
            for o in b['row']['organisms']:
                if o['ledger']['contact_applied']: raise RuntimeError('branch static cost remains')
            peer=1-i
            if run.sha(b['row']['organisms'][peer]['issued'])!=run.sha(row['organisms'][peer]['issued']): raise RuntimeError('peer action not fixed')
        if arm=='D' and any('zero_value' in k for k in e['branches']): raise RuntimeError('unexpected D retrieval variant')
    _VALIDATED.add(key)
