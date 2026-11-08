"""Disjoint preflight; never inspect an assigned evaluation trajectory."""
from copy import deepcopy
from dataclasses import asdict
import time
from . import run
from .validation import validate_record


def smoke():
    c=run.config();c['horizon']=128;checks=[];start=time.perf_counter()
    for i,hue in enumerate(('red','green')):
        case={**run.prior.prior.prior.prior.make_case(c,i,c['engineering_domain']),'food_hue':hue}
        records={arm:run.bundle_arm(c,case,arm) for arm in c['conditions']}
        for arm,r in records.items():
            validate_record(c,case,arm,r)
            path=run.HERE/'engineering_smoke'/f'{i}_{arm}.json.gz'
            run.atomic(path,r)
        # Actual inherited C+ transition in the same solitary world, including RNG/state.
        sc,state,controllers,rngs,alloc,properties=run.initial_world(c,case,'R')
        env=run.physical.new_environment(1,properties)
        for candidate in records['R']['autonomous']['trace']:
            state,env,row=run.prior.adapter.transition(state,sc,controllers,rngs,alloc,env,properties,
                c['release_distance_body_lengths'],run.prior.appearance(c,case),c['conditions']['R'])
            for key,value in row.items():
                if key=='organisms':
                    for k,v in value[0].items():
                        if k!='memory_credit' and run.sha(v)!=run.sha(candidate[key][0][k]):raise RuntimeError('reference inheritance '+k)
                elif run.sha(value)!=run.sha(candidate[key]):raise RuntimeError('reference inheritance '+key)
        if run.sha(asdict(state))!=run.sha(records['R']['autonomous']['final_state']):raise RuntimeError('reference final state parity')
        for sign in ('favorable','unfavorable'):
            for phase in ('familiarization','pre'):
                a=records['L']['conditioning'][sign][phase];b=records['D']['conditioning'][sign][phase]
                if run.sha(a)!=run.sha(b):raise RuntimeError('no-evidence enabled/disabled parity')
        checks.append({'case':i,'food_hue':hue,'all_records_valid':True,'reference_trace_state_rng_parity':True,
                       'candidate_no_evidence_parity':True})
        print('engineering bundle',i,'passed',flush=True)
    run.atomic(run.HERE/'smoke_checks.json',{'partition':c['engineering_domain'],'checks':checks,'seconds':time.perf_counter()-start})
