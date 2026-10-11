"""Analysis accepts only the complete, validated corrected cohort."""
from statistics import mean
from .run import collect, atomic


def analyze():
    c,frozen,root,records=collect(); grouped={}
    for r in records: grouped.setdefault(r['case_id'],{})[r['condition']]=r
    cases=[]
    for cid,worlds in sorted(grouped.items()):
        reserve={k:mean(o['R'] for o in r['outcomes']) for k,r in worlds.items()}
        separation_b=[]; separation_c=[]
        for b,cv in zip(worlds['B']['trace'],worlds['C']['trace']):
            if any(o['terminal'] for o in b['organisms']+cv['organisms']): break
            def spacing(row):
                a,b=row['organisms']; return ((a['pose'][0]-b['pose'][0])**2+(a['pose'][1]-b['pose'][1])**2)**.5/c['body']['length']
            separation_b.append(spacing(b));separation_c.append(spacing(cv))
        cases.append({'case_id':cid,'pair_reserve':reserve,'C_minus_B':reserve['C']-reserve['B'],
            'B_minus_A_mean':reserve['B']-(reserve['A1']+reserve['A2'])/2,
            'joint_alive_prefix':len(separation_b),'B_separation':mean(separation_b) if separation_b else None,
            'C_separation':mean(separation_c) if separation_c else None,
            'C_minus_B_separation':mean(separation_c)-mean(separation_b) if separation_b else None,
            'imbalance':{k:abs(r['outcomes'][0]['R']-r['outcomes'][1]['R']) for k,r in worlds.items() if k in ('B','C')}})
    ranked=sorted(cases,key=lambda r:(r['C_minus_B'],r['case_id']))
    selected={'minimum':ranked[0]['case_id'],'median_ranked':ranked[len(ranked)//2]['case_id'],'maximum':ranked[-1]['case_id']}
    individuals=[{'case_id':r['case_id'],'condition':r['condition'],**{k:v for k,v in o.items() if k!='energy_history'}} for r in records for o in r['outcomes']]
    analysis={'status':'complete; exploratory','counts':{'bundles':8,'worlds':len(records),'lives':len(individuals)},
        'executable_commit':frozen['executable_commit'],'input_identity':frozen['input_identity'],
        'effective_configuration':c,'case_summaries':cases,'individual_outcomes':individuals,'representatives':selected,
        'mean_C_minus_B':mean(r['C_minus_B'] for r in cases),
        'mean_B_minus_A_mean':mean(r['B_minus_A_mean'] for r in cases),
        'missing_separation_cases':[r['case_id'] for r in cases if r['joint_alive_prefix']==0],
        'mean_C_minus_B_separation':mean(r['C_minus_B_separation'] for r in cases if r['joint_alive_prefix'])}
    atomic(root/'analysis.json',analysis)
    lines=['# Corrected EXP-001 — exploratory feasibility report','',
        f'Executable snapshot: `{frozen["executable_commit"]}`. Input identity: `{frozen["input_identity"]}`.',
        '', 'Completed **8/8 bundles, 32/32 worlds, 48/48 organism lives**, each with a 1,024-step recorded horizon.',
        'Terminal exhaustion is an outcome; terminal records contribute zero reserve and the partner continues.',
        '', '## Inheritance and configuration','',
        'The historical source port is verified against EXP-005 executable `e090753800d40ac90189357daa967de6edc546fe`.',
        'Namespace import changes are the only edits in `v0_4/reference`. A legacy-disc parity check compares 256 transitions',
        'per case in four cases against the inherited transition, including energy, pose, RNG, memory, orientation, recovery, anchor and authority.',
        'The rounded body and common angular sensing support are explicit adaptations; historical trajectories are not expected under this embodiment.',
        '', 'Effective resource profile: 12×10 arena, triangle (4,5), radius .45, two .75-radius prey orbits at speed .05,',
        '.25 energy per capture, eight completed unavailable transitions, initial reserve .75, metabolism 1/256,',
        'inherited energy-dependent translation and reserve cap 1.0. Prey length .05L and width .03L; body L=1, width .36L.',
        'No resource tuning was performed. `analysis.json` includes every effective setting; `execution_record.json` records source hashes.',
        '', '## Outcomes','',
        f'Mean case C−B reserve: {analysis["mean_C_minus_B"]:+.6f}. Mean B−matched A: {analysis["mean_B_minus_A_mean"]:+.6f}.',
        f'Mean eligible case C−B separation: {analysis["mean_C_minus_B_separation"]:+.6f} L.',
        'Case bundles are the independent units. These eight exploratory bundles do not support a formal hypothesis verdict.',
        '', '| Case | A1 R | A2 R | B pair R | C pair R | C−B | B−A | Joint alive | C−B spacing (L) |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for row in cases:
        p=row['pair_reserve'];sp=row['C_minus_B_separation']
        lines.append(f'| {row["case_id"]} | {p["A1"]:.5f} | {p["A2"]:.5f} | {p["B"]:.5f} | {p["C"]:.5f} | {row["C_minus_B"]:+.5f} | {row["B_minus_A_mean"]:+.5f} | {row["joint_alive_prefix"]} | {"missing" if sp is None else f"{sp:+.5f}"} |')
    lines += ['', '## Individual lives and exhaustion accounting','',
        '| Case / condition / role | R | Terminal step | Captures | First / last capture | Absorbed energy | Contact steps | Exposure rays |',
        '|---|---:|---:|---:|---|---:|---:|---:|']
    for o in individuals:
        fed=o['feeding_steps'];death=o['terminal_step']
        lines.append(f'| {o["case_id"]}/{o["condition"]}/{o["role"]} | {o["R"]:.5f} | {death if death else "survived"} | {o["captures"]} | {fed[0] if fed else "none"} / {fed[-1] if fed else "none"} | {o["absorbed_energy"]:.5f} | {o["contact_transitions"]} | {o["exposure_rays"]} |')
    exhausted=[o for o in individuals if o['terminal_step']];unfed=[o for o in exhausted if not o['feeding_steps']]
    lines += ['',f'{len(exhausted)}/48 lives exhausted; {len(unfed)} of these had no capture. Unfed lives exhaust at 192 transitions',
        'because .75 / (1/256) = 192. For fed lives the recorded energy ledger follows cost subtraction,',
        'capped absorption and post-transition reserve; finite capture gaps and the final feeding times are retained above.',
        'The complete histories and every feeding/contact/authority event are in atomic world checkpoints and synchronized views.',
        'These histories identify lack of sustained absorbed energy as the proximal exhaustion mechanism; they do not uniquely',
        'identify whether geometry, exploration coverage, angular perception, occlusion or anchor return caused missed feeding.',
        '', '## Interpretation and next step','',
        'A/B combines shared resource use and physical space. C/B is the total visibility intervention, including occlusion',
        'and inherited geometric responses. Neither learning, recognition nor social coordination is causally established.',
        'Assess the joint-alive durations in the case table before specifying formal evaluation. The next step should be a',
        'prospective protocol using fresh evaluation seeds, a meaningful effect margin and case-level variance to justify sample size.',
        'This pilot alone does not justify choosing 64 cases by multiplication. If longer joint-alive observation is needed,',
        'a common shorter observation window or a common prospective energy/resource change must be specified and justified',
        'from these feeding histories before any new execution. No such change or additional run was made here.',
        '', '## Views and Emergence Ledger','',
        f'Predeclared representatives: minimum {selected["minimum"]}, median-ranked {selected["median_ranked"]}, maximum {selected["maximum"]}.',
        '`views/overview.svg` covers all bundles; `views/synchronized.html` provides all-case synchronized playback;',
        '`views/representatives.html` provides the three declared detailed cases. Time, energy, availability, capture,',
        'contact, exposure and authority use the same completed-transition timestamp.',
        '', '| Observation | Established origin / attribution limit |','|---|---|',
        '| Contact, capture, depletion, occlusion, exhaustion | Hard-coded world physics |',
        '| Approach, avoidance, recovery, return/local search | Hard-coded instinct |',
        '| Anchor acquisition and bounded associations | Experience-acquired state under installed update rules; no isolated benefit claim |',
        '| A/B and C/B trajectory differences | Inter-agent intervention effects; specific behavioral causation unresolved |',
        '| Exposure counts, paths, proximity | Observer/artifact measurements; no controller access |',
        '| Learned predictor | Absent |','']
    (root/'REPORT.md').write_text('\n'.join(lines),encoding='utf-8',newline='\n')
    return {k:analysis[k] for k in ('counts','mean_C_minus_B','mean_B_minus_A_mean','mean_C_minus_B_separation','representatives')}
