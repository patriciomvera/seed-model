"""EXP-007: engineering-only inheritance, common-prefix and observer checks."""
from copy import deepcopy
from dataclasses import asdict
import time
from . import run
from .validation import validate_record


def solitary_case(case,role):
    value=deepcopy(case)
    if role==2:
        value['poses'].reverse();value['controller_seeds'].reverse()
    return value


def compare_common_prefix(pair,solo,index):
    count=0;boundary=None
    for p,s in zip(pair['trace'],solo['trace']):
        availability=[x['available'] for x in p['prey_before']]==[x['available'] for x in s['prey_before']]
        if not availability:boundary={'step':p['step'],'reason':'shared prey availability differs'};break
        a=p['organisms'][index];b=s['organisms'][0]
        for field in ('sensory','issued','effective','pose','body_motion'):
            if run.sha(a.get(field))!=run.sha(b.get(field)):raise RuntimeError('P differs from solitary before resource difference '+field)
        if p['controller_signatures_before'][index]!=s['controller_signatures_before'][0]:raise RuntimeError('P pre-decision state/RNG differs before resource difference')
        if a['fed_ids']!=b['fed_ids']:boundary={'step':p['step'],'reason':'current capture allocation differs'};break
        for field in ('energy','terminal','mode','authority','ordinary','ordinary_mode','selected_key','memory_credit','action_learning','anchor','orientation'):
            if run.sha(a.get(field))!=run.sha(b.get(field)):raise RuntimeError('P common-prefix science mismatch '+field)
        if p['controller_signatures_after'][index]!=s['controller_signatures_after'][0]:raise RuntimeError('P post-state/RNG mismatch')
        count+=1
    return {'identical_transitions':count,'first_resource_boundary':boundary}


def smoke():
    c=run.config();c['horizon']=128;m=run.manifest(c,'engineering',2);checks=[];start=time.perf_counter()
    for case in m['cases']:
        for arm in run.ARMS:
            records={mode:run.life(c,case,arm,mode) for mode in run.MODES}
            for mode,r in records.items():
                validate_record(c,case,arm,mode,r)
                run.atomic(run.HERE/'engineering_records'/f'{case["case_id"]}_{arm}_{mode}.json.gz',r)
            for role in (1,2):
                original=run.part_a.life(c,solitary_case(case,role),arm)
                current=records['S'+str(role)]
                for a,b in zip(current['trace'],original['trace']):
                    for key,value in b.items():
                        if run.sha(a[key])!=run.sha(value):raise RuntimeError('solitary inheritance '+key)
                for field in ('geometry','final_state','final_environment','rngs','allocation_rng'):
                    if run.sha(current[field])!=run.sha(original[field]):raise RuntimeError('solitary final state/RNG inheritance '+field)
            prefixes={str(role):compare_common_prefix(records['P'],records['S'+str(role)],role-1) for role in (1,2)}
            no_observer=run.life(c,case,arm,'C',instrument=False);normal=records['C']
            for field in ('final_state','final_environment','rngs','allocation_rng'):
                if run.sha(no_observer[field])!=run.sha(normal[field]):raise RuntimeError('observer interfered '+field)
            checks.append({'case_id':case['case_id'],'arm':arm,'mapping':case['food_hue'],
                'solitary_both_roles_exact_part_a_parity':True,'prey_only_prefixes':prefixes,'observer_non_interference':True,'all_modes_validated':True})
            print(run.LABEL,'engineering',case['case_id'],arm,'passed',flush=True)
    run.atomic(run.HERE/'engineering_checks.json',{'label':run.LABEL,'partition':'engineering','engineering_worlds':20,
        'part_a_solitary_verification_lives':8,'observer_off_verification_worlds':4,'checks':checks,'seconds':time.perf_counter()-start})
