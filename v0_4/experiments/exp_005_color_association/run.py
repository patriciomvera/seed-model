"""Fresh stratified color cohort, full trace/checkpoint validation and immutable seal."""
from __future__ import annotations
import argparse
from concurrent.futures import ProcessPoolExecutor,as_completed
from copy import deepcopy
from dataclasses import asdict,replace
import hashlib
from pathlib import Path
import subprocess
import sys
import time
import numpy as np

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];sys.path.insert(0,str(ROOT))
from v0_4.experiments.exp_004_contact_cost import run as prior
from v0_4.experiments.exp_005_color_association import adapter,sensor
from v0_4.experiments.exp_005_color_association.controller import ChromaConfig,ChromaController,REPRESENTATION,validate as validate_memory
from v0_4.seed_model.controller import birth
from v0_4.reference.pose import BodyPose
from v0_4.seed_model.embodiment import valid_pose,overlaps

SCHEMA=7
_VALIDATED_RECORDS=set()
atomic,read,sha=prior.atomic,prior.read,prior.sha
outcomes=prior.outcomes


def config():return read(HERE/'config.json')


def appearance(c,case):
    return {'food':c['appearance'][case['food_hue']],
            'obstacles':c['appearance']['red' if case['food_hue']=='green' else 'green'],
            'neutral':c['appearance']['neutral']}


def initial_world(c,case,arm):
    inherited=deepcopy(c);inherited['memory']['representation']='candidate_local_v1';inherited['conditions']={'K1':c['contact_cost']}
    sc,state,_,rngs,allocation,properties=prior.initial_world(inherited,case,'K1')
    controllers=tuple(ChromaController(ChromaConfig(**c['memory']),c['conditions'][arm]['learning']) for _ in range(2))
    state=replace(state,controllers=tuple(birth(controller,c['initial']['energy']) for controller in controllers))
    return sc,state,controllers,rngs,allocation,properties


def geometry(c,case,arm):
    sc,state,_,_,_,properties=initial_world(c,case,arm);colors=appearance(c,case)
    return {'objects':[{**asdict(p),'vertices':sc.world.objects[p.polygon_index].vertices,'rgb':colors['obstacles']} for p in properties],
            'prey':[{**asdict(p),'rgb':colors['food']} for p in state.prey],'wall_rgb':colors['neutral'],'body_rgb':colors['neutral']}


def life(c,case,arm):
    sc,state,controllers,rngs,alloc,properties=initial_world(c,case,arm)
    env=prior.adapter.new_environment(2,properties);rows=[]
    for _ in range(c['horizon']):
        state,env,row=adapter.transition(state,sc,controllers,rngs,alloc,env,properties,
            c['release_distance_body_lengths']*sc.body.length,appearance(c,case),c['conditions'][arm]);rows.append(row)
    g=geometry(c,case,arm)
    return {'case_id':case['case_id'],'condition':arm,'mapping':case['food_hue'],'representation':REPRESENTATION,
        'roles':[1,2],'horizon':c['horizon'],'geometry':g,'geometry_hash':sha(g),'trace':rows,'outcomes':outcomes(c,rows),
        'final_environment':env,'final_signature':{'state':asdict(state),'organism_rngs':[g.bit_generator.state for g in rngs],
                                               'allocation_rng':alloc.bit_generator.state}}


def manifest(c):
    if c['cases']%2:raise ValueError('balanced mapping requires an even number of cases')
    hues=['green']*(c['cases']//2)+['red']*(c['cases']//2)
    prior.prior.prior.pilot.seeded(c,c['mapping_domain'],0).shuffle(hues)
    value={'schema':SCHEMA,'config_hash':sha(c),'seed_domain':c['seed_domain'],'mapping_domain':c['mapping_domain'],
        'conditions':list(c['conditions']),'cases':[{**prior.prior.prior.make_case(c,i),'food_hue':hues[i]} for i in range(c['cases'])]}
    return {**value,'manifest_hash':sha(value)}


def source_hashes():
    hashes=prior.source_hashes();paths=list(HERE.glob('*.py'))+list(HERE.glob('*.cjs'))+[HERE/n for n in ('config.json','case_manifest.json','PROTOCOL.md')]
    hashes.update({p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
    return dict(sorted(hashes.items()))


def identity(c,m):return sha({'schema':SCHEMA,'configuration':c,'manifest':m,'sources':source_hashes(),'runtime':prior.prior.prior.runtime()})


def prepare():
    c=config();m=manifest(c);atomic(HERE/'case_manifest.json',m)
    for case in m['cases']:
        sc,state,*_=initial_world(c,case,'G+')
        if not all(valid_pose(sc.world,p,sc.body) for p in state.poses):raise RuntimeError('invalid initial body')
    atomic(HERE/'execution_snapshot.json',{'schema':SCHEMA,'config':c,'manifest_hash':m['manifest_hash'],
        'source_hashes':source_hashes(),'runtime':prior.prior.prior.runtime(),'input_identity':identity(c,m),
        'stopping_rule':f"{c['cases']} bundles; {3*c['cases']} worlds; {6*c['cases']} lives; horizon {c['horizon']}"})


def seal():
    if (HERE/'execution_record.json').exists():raise RuntimeError('seal exists; never reseal completed evidence')
    f=read(HERE/'execution_snapshot.json');c=config();m=read(HERE/'case_manifest.json')
    if f['input_identity']!=identity(c,m):raise RuntimeError('prepared sources changed')
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    for path,digest in f['source_hashes'].items():
        if hashlib.sha256(subprocess.check_output(['git','show',f'{commit}:{path}'],cwd=ROOT)).hexdigest()!=digest:raise RuntimeError('uncommitted source '+path)
    atomic(HERE/'execution_record.json',{'executable_commit':commit,**f});return commit


def verified_inputs():
    c=config();m=read(HERE/'case_manifest.json');f=read(HERE/'execution_record.json')
    if m!=manifest(c) or f['input_identity']!=identity(c,m):raise RuntimeError('incompatible executable/configuration/manifest/runtime')
    return c,m,f


def root_for(f):return HERE/'results'/f['input_identity']


def required(c,m,f,case,arm):
    return {'schema':SCHEMA,'input_identity':f['input_identity'],'executable_commit':f['executable_commit'],
        'config_hash':sha(c),'manifest_hash':m['manifest_hash'],'case_id':case['case_id'],'condition':arm,'horizon':c['horizon']}


def validate_chromatic_record(c,case,r):
    """Passive replay of recorded arithmetic only: no scene/action/RNG simulation."""
    from types import SimpleNamespace
    from v0_4.experiments.exp_005_color_association.controller import merged_contrasts,chroma_summary,credit_record
    from v0_4.reference import associative_memory as am
    from v0_4.reference.instinct import read_local_field,_directed_action
    if r['representation']!=REPRESENTATION or r['mapping']!=case['food_hue']:raise RuntimeError('representation/mapping mismatch')
    cfg=ChromaConfig(**c['memory']);settings=c['conditions'][r['condition']]
    memories=[am.new_memory_state(cfg) for _ in range(2)];energy=[c['initial']['energy']]*2;dead=[False]*2
    for row in r['trace']:
        for i,own in enumerate(row['organisms']):
            if own['representation']!=REPRESENTATION:raise RuntimeError('organism representation mismatch')
            if dead[i]:
                if own['sensory'] is not None or own['memory_credit'] is not None:raise RuntimeError('terminal sensory/credit fabricated')
                continue
            sensory=own['sensory'];rays=tuple(np.array(x) for x in sensory['distances']);colors=tuple(np.array(x) for x in sensory['contrasts'])
            world_colors=np.array(sensory['world_contrasts']);provenance=sensory['provenance']
            if any(x.shape!=(c['body']['n_rays_per_eye'],) or not np.isfinite(x).all() or (x<0).any() or (x>c['body']['max_range']).any() for x in rays):raise RuntimeError('invalid distances')
            ordered=merged_contrasts(colors)
            if np.array(colors).shape!=(2,c['body']['n_rays_per_eye']) or world_colors.shape!=np.array(colors).shape:raise RuntimeError('invalid sensory shape')
            if not np.array_equal(np.array(colors),world_colors if settings['color'] else np.zeros_like(world_colors)):raise RuntimeError('chromatic ablation leak')
            labels=['walls','static-0','static-1','static-2']+[p['id'] for p in row['prey_before'] if p['available']]
            if not dead[1-i]:labels.append(f'body-{2-i}')
            if provenance['surface_labels']!=labels:raise RuntimeError('surface provenance mismatch')
            idx=np.array(provenance['winning_surfaces']);values=[0.0]+[sensor.Reflectance(tuple(appearance(c,case)['food' if label.startswith('prey') else 'obstacles' if label.startswith('static') else 'neutral'])).contrast for label in labels]
            if idx.shape!=world_colors.shape or (idx<-1).any() or (idx>=len(labels)).any() or not np.array_equal(np.array(values)[idx+1],world_colors):raise RuntimeError('surface color provenance leak')
            if provenance['contribution_bins']!={label:int((idx==j).sum()) for j,label in enumerate(labels)}:raise RuntimeError('surface contribution count mismatch')
            cd=own['chromatic_decision'];candidates=cd['candidates'];segments=tuple(s for s in read_local_field(rays)[2] if s.is_compact) if own['ordinary_mode']=='approach' else ()
            if len(candidates)!=len(segments):raise RuntimeError('color changed candidate creation')
            before=memories[i];queried=before
            for d,seg in zip(candidates,segments):
                median,bin_=chroma_summary(ordered,seg);action=_directed_action(seg.center_bearing_rad)
                key=am.association_key(rays,energy[i],seg,action,cfg)+(bin_,)
                entry=next((e for e in queried.entries if e.key==key),None)
                hit=settings['learning'] and entry is not None and queried.completed_transitions-entry.last_update_transition<=cfg.retention_max_age
                value=0.0
                if settings['learning']:value,queried=am.score(queried,key,cfg)
                if (d['segment_start'],d['segment_end'],d['median_contrast'],d['chroma_bin'],tuple(d['key']),d['score'],d['retrieval'],tuple(d['action']))!=(seg.start_index,seg.end_index,median,bin_,key,value,hit,action):raise RuntimeError('candidate score/cue mismatch')
                if d['entry_age']!=(queried.completed_transitions-entry.last_update_transition if entry else None):raise RuntimeError('retrieval age mismatch')
            if candidates:
                chosen=min(range(len(candidates)),key=lambda j:(-candidates[j]['score'],segments[j].min_distance,j));neutral=min(range(len(candidates)),key=lambda j:(segments[j].min_distance,j))
                changed=tuple(candidates[chosen]['action'])!=tuple(candidates[neutral]['action'])
                if cd['chosen_index']!=chosen or cd['neutral_index']!=neutral or cd['ranking_changed']!=(chosen!=neutral) or cd['proposal_action_changed']!=changed or cd['executed_action_changed']!=(changed and own['authority']=='proposal'):
                    raise RuntimeError('ranking/authority mismatch')
                if tuple(own['selected_key'])!=tuple(candidates[chosen]['key']):raise RuntimeError('selected chromatic key mismatch')
            selected=tuple(own['selected_key']) if own.get('selected_key') is not None else None
            after,_=am.update_after_transition(queried,issued_approach_key=selected if own['mode']=='approach' else None,
                    energy_before=energy[i],energy_after=own['energy'],config=cfg) if settings['learning'] else (queried,None)
            proposal=SimpleNamespace(associative=SimpleNamespace(memory_state=queried,selected_key=selected),decision=SimpleNamespace(mode=own['mode']))
            credit=credit_record(before,after,proposal,settings['learning'],cfg,own['energy']-energy[i])
            if sha(credit)!=sha(own['memory_credit']):raise RuntimeError('once-per-transition credit mismatch')
            validate_memory(after,cfg);memories[i]=after;energy[i]=own['energy']
        dead=[o['terminal'] for o in row['organisms']]
    for i,state in enumerate(memories):
        if sha(asdict(state))!=sha(r['final_signature']['state']['controllers'][i]['memory']):raise RuntimeError('final acquired state mismatch')


def validate(path,expected,c,case):
    r=prior.prior.prior.validate(path,expected)
    # Memoize only a successful full validation of identical canonical data and
    # expected/config/case inputs, within this process. File/record integrity and
    # base shape/terminal checks above always rerun. No persistent trust receipt.
    validation_key=(sha(r),sha(expected),sha(c),sha(case))
    if validation_key in _VALIDATED_RECORDS:return r
    sc,state,_,_,_,properties=initial_world(c,case,r['condition'])
    expected_geometry=geometry(c,case,r['condition'])
    if r['geometry_hash']!=sha(r['geometry']) or sha(expected_geometry)!=r['geometry_hash']: raise RuntimeError('geometry mismatch')
    if sha(outcomes(c,r['trace']))!=sha(r['outcomes']): raise RuntimeError('individual outcomes mismatch')
    env=prior.adapter.new_environment(2,properties); energies=[s.energy for s in state.controllers]; terminals=[False,False]
    for row in r['trace']:
        step=row['step']; events=row['solver_events']; poses=[BodyPose(*o['pose']) for o in row['organisms']]
        for event in events:
            i=event['role']-1
            if terminals[i] or event['phase'] not in ('turn','translation') or not 0<=event['substep']<sc.contact_substeps:
                raise RuntimeError('invalid solver event')
            polygon=sc.body.polygon(BodyPose(*event['candidate']))
            hits=[o.object_id for o in properties if overlaps(polygon,sc.world.objects[o.polygon_index])]
            wall=not all(1e-8<=x<=sc.world.width-1e-8 and 1e-8<=y<=sc.world.height-1e-8 for x,y in polygon.vertices)
            if hits!=event['object_ids'] or wall!=event['wall']: raise RuntimeError('false polygon collision attribution')
            if not valid_pose(sc.world,BodyPose(*event['accepted_before']),sc.body): raise RuntimeError('invalid solver accepted pose')
        env,starts,requests=prior.adapter.start_episodes(env,events,properties,step)
        if sha(starts)!=sha(row['episode_starts']): raise RuntimeError('episode start mismatch')
        for i,own in enumerate(row['organisms']):
            offered=sum(.25 for identifier in own['fed_ids'] if identifier in ('prey-0','prey-1'))
            if len(set(own['fed_ids']))!=len(own['fed_ids']) or offered!=.25*len(own['fed_ids']): raise RuntimeError('invalid food identity')
            m=0 if terminals[i] else c['metabolic_cost']; contact=sum(e['requested_cost'] for e in requests[i])
            ledger=prior.adapter.ledger(energies[i],m,contact,offered)
            # Exact numeric equality treats JSON 0 and 0.0 identically; no tolerance
            # or skipped fields. Source and whole-record integrity hashes stay strict.
            if ledger!=own['ledger'] or sha(requests[i])!=sha(own['contact_requests']): raise RuntimeError('energy ledger mismatch')
            final=min(1,ledger['after_debit']+offered)
            if own['energy']!=final or own['terminal']!=(final<=0) or own['metabolic_cost']!=m or own['offered_energy']!=offered or own['absorbed_energy']!=ledger['food_absorbed']:
                raise RuntimeError('consequence mismatch')
            if abs(final-energies[i]-ledger['food_absorbed']+ledger['metabolic_applied']+ledger['contact_applied'])>1e-12: raise RuntimeError('unbalanced ledger')
            if terminals[i] and (offered or contact or own['authority']!='terminal'): raise RuntimeError('inactive body charged or fed')
            if not valid_pose(sc.world,poses[i],sc.body): raise RuntimeError('invalid accepted body')
            energies[i]=final; terminals[i]=own['terminal']
        env,ends,gaps=prior.adapter.finish_episodes(env,poses,terminals,sc,properties,step,c['release_distance_body_lengths']*sc.body.length)
        if sha(env)!=sha(row['environment']) or sha(ends)!=sha(row['episode_ends']) or sha(gaps)!=sha(row['polygon_separations']):
            raise RuntimeError('episode latch/release mismatch')
    if sha(env)!=sha(r['final_environment']): raise RuntimeError('final episode state mismatch')
    for i,o in enumerate(r['outcomes']):
        if abs(c['initial']['energy']+o['absorbed_energy']-o['metabolic_applied']-o['contact_applied']-o['final_energy'])>1e-12:
            raise RuntimeError('life ledger mismatch')
        if r['final_signature']['state']['controllers'][i]['energy']!=o['final_energy']: raise RuntimeError('final state mismatch')
    validate_chromatic_record(c,case,r)
    _VALIDATED_RECORDS.add(validation_key)
    return r


def write_world(c,case,arm,path,req):
    r=life(c,case,arm); atomic(path,{**req,'complete':True,'record_integrity':sha(r),'record':r}); validate(path,req,c,case)


def run(max_worlds=None,workers=4):
    c,m,f=verified_inputs(); root=root_for(f); jobs=[]; reused=0
    for case in m['cases']:
        for arm in c['conditions']:
            path=root/'checkpoints'/f'{case["case_id"]}_{arm}.json.gz'; req=required(c,m,f,case,arm)
            if path.exists(): validate(path,req,c,case); reused+=1
            else: jobs.append((case,arm,path,req))
    if max_worlds is not None: jobs=jobs[:max_worlds]
    start=time.perf_counter(); done=0
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures={pool.submit(write_world,c,case,arm,path,req):(case,arm) for case,arm,path,req in jobs}
        for future in as_completed(futures):
            case,arm=futures[future]
            try: future.result()
            except Exception as exc:
                atomic(root/'failure.json',{'case_id':case['case_id'],'arm':arm,'error':repr(exc)}); raise
            done+=1; print(f'completed {case["case_id"]}/{arm} ({done}/{len(jobs)} new; {reused} reused)',flush=True)
    log=root/'collection_sessions.json'; sessions=read(log) if log.exists() else []
    sessions.append({'new_worlds':done,'reused_worlds':reused,'workers':workers,'wall_seconds':time.perf_counter()-start})
    atomic(log,sessions)


def collection():
    c,m,f=verified_inputs(); root=root_for(f)
    missing=[f'{case["case_id"]}_{arm}' for case in m['cases'] for arm in c['conditions'] if not (root/'checkpoints'/f'{case["case_id"]}_{arm}.json.gz').exists()]
    if missing: raise RuntimeError(f'missing {len(missing)} completed worlds: {missing[:5]}')
    return c,m,f,root


def bundles():
    c,m,f,root=collection()
    for case in m['cases']:
        yield case,{arm:validate(root/'checkpoints'/f'{case["case_id"]}_{arm}.json.gz',required(c,m,f,case,arm),c,case) for arm in c['conditions']}


def strip_chroma(value):
    """Engineering parity: bijectively remove only the declared zero key suffix."""
    if isinstance(value,dict):
        return {k:('candidate_local_v1' if k=='representation' and v==REPRESENTATION else
            strip_chroma(v[:-1]) if k in ('key','selected_key') and v is not None and len(v)==7 else strip_chroma(v)) for k,v in value.items()}
    if isinstance(value,(list,tuple)):return [strip_chroma(x) for x in value]
    return value


def smoke():
    c=config();c['horizon']=128;checks=[]
    for i in range(2):
        case={**prior.prior.prior.make_case(c,i,c['engineering_domain']),'food_hue':'green' if i==0 else 'red'}
        records={arm:life(c,case,arm) for arm in c['conditions']}
        oldc=deepcopy(c);oldc['memory']['representation']='candidate_local_v1';oldc['conditions']={'K1':c['contact_cost']}
        old=prior.life(oldc,case,'K1');new=records['G+']
        for row,oldrow in zip(new['trace'],old['trace']):
            for key,value in oldrow.items():
                candidate=[{k:o[k] for k in oldrow['organisms'][j]} for j,o in enumerate(row[key])] if key=='organisms' else row[key]
                if sha(strip_chroma(candidate))!=sha(value):raise RuntimeError('G+ trace parity failed '+key)
        if sha(strip_chroma(new['final_signature']))!=sha(old['final_signature']):raise RuntimeError('G+ final state/RNG parity failed')
        neutral=deepcopy(c);neutral['conditions']['C0']['color']=False
        gray=life(neutral,case,'C0');colored=records['C0']
        for row,other in zip(gray['trace'],colored['trace']):
            # All acquired scores are neutral; suffix and chromatic observer fields alone differ.
            for key in ('claims','contacts','prey_before','prey_after','solver_events','environment'):
                if sha(row[key])!=sha(other[key]):raise RuntimeError('disabled-color environment parity failed')
            for a,b in zip(row['organisms'],other['organisms']):
                for key in ('energy','terminal','pose','mode','authority','issued','effective','fed_ids','ledger','body_motion','anchor','orientation'):
                    if sha(a.get(key))!=sha(b.get(key)):raise RuntimeError('disabled-color action parity failed '+key)
        if sha(gray['final_signature'])!=sha(colored['final_signature']):raise RuntimeError('disabled-color state/RNG parity failed')
        for arm,r in records.items():
            atomic(HERE/'engineering_smoke'/f'{i:03d}_{arm}.json.gz',r)
            eng_manifest={'manifest_hash':sha({'engineering_domain':c['engineering_domain'],'case':case})}
            eng_seal={'input_identity':'engineering-unsealed-not-evaluation','executable_commit':'pre_snapshot_engineering'}
            req=required(c,eng_manifest,eng_seal,case,arm);path=HERE/'engineering_smoke/validated'/f'{i:03d}_{arm}.json.gz'
            atomic(path,{**req,'complete':True,'record_integrity':sha(r),'record':r});validate(path,req,c,case)
        atomic(HERE/'engineering_smoke'/f'{i:03d}_ablated_disabled.json.gz',gray)
        checks.append({'case':i,'food_hue':case['food_hue'],'G_plus_K1_trace_state_rng_parity':True,
                       'disabled_color_trace_state_rng_parity':True})
        print('engineering bundle',i,'parity passed',flush=True)
    atomic(HERE/'smoke_checks.json',{'bundles':2,'declared_arm_worlds':6,'omitted_control_engineering_worlds':2,'checks':checks})


def main():
    p=argparse.ArgumentParser()
    for flag in ('prepare','seal','smoke','evaluate','validate','analyze','render'):p.add_argument('--'+flag,action='store_true')
    p.add_argument('--workers',type=int,default=4);p.add_argument('--max-worlds',type=int);a=p.parse_args()
    if a.smoke:smoke()
    if a.prepare:prepare()
    if a.seal:print('sealed',seal(),flush=True)
    if a.evaluate:run(a.max_worlds,a.workers)
    if a.validate:print('validated',sum(len(w) for _,w in bundles()),'worlds',flush=True)
    if a.analyze:
        from v0_4.experiments.exp_005_color_association.analyze import analyze
        print(analyze(),flush=True)
    if a.render:
        from v0_4.experiments.exp_005_color_association.render import render
        render()


if __name__=='__main__':main()
