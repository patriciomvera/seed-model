"""Engineering partition only: inherited step parity and passive branches."""
from copy import deepcopy
from dataclasses import asdict
import time
from . import run
from .validation import validate_record


def smoke():
    c=run.config();c['horizon']=128;checks=[];start=time.perf_counter()
    for case in run.engineering_cases(c):
        for arm in run.ARMS:
            record=run.life(c,case,arm);validate_record(c,case,arm,'C',record)
            plain=run.life(c,case,arm,instrument=False)
            for k in ('final_state','rngs','allocation_rng','final_environment'):
                if run.sha(record[k])!=run.sha(plain[k]): raise RuntimeError('instrumentation changed base '+k)
            sc,state,controllers,rngs,allocation,properties,roles=run.initial_world(c,case,arm)
            env=run.part_a.physical.new_environment(2,())
            for actual in record['trace']:
                state,env,row=run.original.adapter.transition(state,sc,controllers,rngs,allocation,env,(),
                    c['release_distance_body_lengths']*sc.body.length,run.part_a.prior.appearance(c,case),c['conditions'][arm],c['world_modes']['C'],roles)
                clean={k:v for k,v in actual.items() if k not in ('controller_signatures_before','controller_signatures_after','encounter_screen')}
                if run.sha(row)!=run.sha(clean): raise RuntimeError('inherited adapter parity failed')
            if run.sha(asdict(state))!=run.sha(record['final_state']): raise RuntimeError('inherited final state mismatch')
            if run.sha([g.bit_generator.state for g in rngs])!=run.sha(record['rngs']): raise RuntimeError('inherited final RNG mismatch')
            run.atomic(run.HERE/'engineering_records'/f'{case["case_id"]}_{arm}.json.gz',record)
            checks.append({'case_id':case['case_id'],'arm':arm,'encounters':len(record['encounters']),
                'validated':True,'uninstrumented_equal':True,'original_adapter_parity':True})
            print(run.LABEL,'engineering',case['case_id'],arm,'passed',flush=True)
    run.atomic(run.HERE/'engineering_checks.json',{'label':run.LABEL,'partition':'engineering','instrumented_worlds':4,
        'uninstrumented_verification_worlds':4,'inherited_adapter_verification_worlds':4,'horizon':128,
        'checks':checks,'seconds':time.perf_counter()-start})
