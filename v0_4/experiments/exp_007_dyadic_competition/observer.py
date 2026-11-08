"""EXP-007: passive exposure/action/contact/resource accounting."""
from dataclasses import asdict
import math

EPS=1e-6


def transition_context(before,after,records,events,claims,sensory,roles):
    n=len(records);both=n==2 and all(not s.terminal for s in before.controllers)
    replenished=[p.identifier for p,q in zip(before.prey,after.prey)
                 if not p.available and p.reappears_at_step is not None and p.reappears_at_step<=before.completed]
    own=[]
    for i,record in enumerate(records):
        active=not before.controllers[i].terminal
        local_events=[e for e in events if e['role']==i+1]
        al=record.get('action_learning');changed=bool(al and ((al['draw']<.75)!=(al['selected']=='approach')))
        issued=changed and record['authority']=='proposal'
        motion=record.get('body_motion',{})
        provenance=sensory.get(i,{}).get('provenance',{})
        bins=provenance.get('contribution_bins',{})
        credit=record.get('memory_update');reward=(record.get('memory_credit') or {}).get('reward')
        own.append({'role':roles[i],'active':active,'joint_alive':both,
            'peer_visible_bins':sum(v for k,v in bins.items() if k.startswith('body-')),
            'food_visible_bins':sum(v for k,v in bins.items() if k.startswith('prey-')),
            'static_visible_bins':sum(v for k,v in bins.items() if k.startswith('static-')),
            'retrieval':bool(al and al['retrieval']),'changed_proposal':changed,
            'eligible_selector':al is not None,
            'positive_credit':bool(credit and credit['credited_key_count'] and reward is not None and reward>EPS),
            'negative_credit':bool(credit and credit['credited_key_count'] and reward is not None and reward<-EPS),
            'changed_final_action':issued,'overridden_change':changed and not issued,
            'changed_realized_turn':bool(issued and al['selected']=='reorientation' and abs(motion.get('rotation_rad',0))>EPS),
            'changed_realized_translation':bool(issued and al['selected']=='approach' and math.hypot(motion.get('forward',0),motion.get('lateral',0))>EPS),
            'moving':math.hypot(motion.get('forward',0),motion.get('lateral',0))>EPS,
            'peer_contact':any(e['pair'] for e in local_events),
            'peer_translation_rejected':any(e['pair'] and e['phase']=='translation' and record.get('effective',[0,0])[1]>EPS for e in local_events),
            'peer_rotation_rejected':any(e['pair'] and e['phase']=='turn' and abs(record.get('effective',[0,0])[0])>EPS for e in local_events),
            'static_translation_rejected':any((e['wall'] or e['object_ids']) and e['phase']=='translation' and record.get('effective',[0,0])[1]>EPS for e in local_events),
            'static_rotation_rejected':any((e['wall'] or e['object_ids']) and e['phase']=='turn' and abs(record.get('effective',[0,0])[0])>EPS for e in local_events),
            'contest_eligible':sum(len(c['eligible'])>1 and i in c['eligible'] for c in claims),
            'contest_wins':sum(len(c['eligible'])>1 and i==c['winner'] for c in claims),
            'other_claimant':sum(len(c['eligible'])>1 and i in c['eligible'] and i!=c['winner'] for c in claims)})
    return {'organisms':own,'joint_alive':both,'replenishments':replenished,
        'contests':sum(len(c['eligible'])>1 for c in claims)}


def outcomes(c,rows,roles):
    result=[]
    for i,role in enumerate(roles):
        own=[r['organisms'][i] for r in rows];active=[r for r in rows if r['organisms'][i]['authority']!='terminal']
        fed=[r['step'] for r in rows if r['organisms'][i]['fed_ids']]
        gaps=[fed[0]-1]+[b-a-1 for a,b in zip(fed,fed[1:])]+[c['horizon']-fed[-1]] if fed else [c['horizon']]
        death=next((r['step'] for r in rows if r['organisms'][i]['terminal']),None)
        context=[r['context']['organisms'][i] for r in active]
        partner_death=next((r['step'] for r in rows if len(roles)==2 and r['organisms'][1-i]['terminal']),None)
        windows={}
        for name,subset in [('all',active),('early',[r for r in active if r['step']<=128]),
                            ('joint_alive',[r for r in active if r['context']['joint_alive']]),
                            ('before_partner_death',[r for r in active if partner_death is not None and r['step']<=partner_death]),
                            ('after_partner_death',[r for r in active if partner_death is not None and r['step']>partner_death])]:
            n=len(subset);counts={k:sum(r['context']['organisms'][i][k] for r in subset) for k in
                ('moving','peer_contact','peer_translation_rejected','peer_rotation_rejected','static_translation_rejected','static_rotation_rejected',
                 'eligible_selector','positive_credit','negative_credit','retrieval','changed_proposal','changed_final_action','overridden_change','changed_realized_turn','changed_realized_translation',
                 'contest_eligible','contest_wins','other_claimant')}
            counts.update({'peer_visible_transitions':sum(r['context']['organisms'][i]['peer_visible_bins']>0 for r in subset),
                'food_visible_transitions':sum(r['context']['organisms'][i]['food_visible_bins']>0 for r in subset)})
            windows[name]={'active_transitions':n,'scheduled_window':128 if name=='early' else c['horizon'],
                'counts':counts,'per_100_active':{k:100*v/n if n else None for k,v in counts.items()}}
        result.append({'role':role,'R':sum(o['energy'] for o in own)/c['horizon'],
            'captures':sum(len(o['fed_ids']) for o in own),'absorbed_energy':sum(o['absorbed_energy'] for o in own),
            'longest_capture_free':max(gaps),'late_captures':sum(len(r['organisms'][i]['fed_ids']) for r in rows if r['step']>=769),
            'survivor':death is None,'terminal_step':death,'final_energy':own[-1]['energy'],'active_transitions':len(active),
            'moving_rate':sum(x['moving'] for x in context)/len(active) if active else None,
            'early_survivor':death is None or death>128,'partner_death':partner_death,
            'metabolic_applied':sum(o['ledger']['metabolic_applied'] for o in own),
            'contact_applied':sum(o['ledger']['contact_applied'] for o in own),'cap_loss':sum(o['ledger']['cap_loss'] for o in own),
            'windows':windows})
    return result


def world_summary(record):
    lives=record['outcomes'];rows=record['trace']
    return {'role_mean':{k:None if any(o[k] is None for o in lives) else sum(float(o[k]) for o in lives)/len(lives) for k in
                ('R','captures','absorbed_energy','longest_capture_free','late_captures','survivor','moving_rate')},
        'survivors':sum(o['survivor'] for o in lives),
        'absolute_capture_difference':abs(lives[0]['captures']-lives[1]['captures']) if len(lives)==2 else None,
        'joint_alive_transitions':sum(r['context']['joint_alive'] for r in rows),
        'joint_alive_early':sum(r['context']['joint_alive'] for r in rows if r['step']<=128),
        'contests':sum(r['context']['contests'] for r in rows),
        'replenishments':sum(len(r['context']['replenishments']) for r in rows),
        'unavailable_prey_transitions':{p['identifier']:sum(not next(x for x in r['prey_before'] if x['id']==p['identifier'])['available'] for r in rows) for p in record['geometry']['prey']}}
