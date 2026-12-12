"""Exploratory check on EXP-004. Run from the original experiment root."""
from pathlib import Path
import sys, csv, argparse
sys.path.insert(0,str(Path.cwd()))
from v0_5.experiments.exp_004_crossed_lines import simulate as e
from v0_4.reference.energy import effective_action
from dataclasses import replace
import json,gzip,collections,statistics
from concurrent.futures import ProcessPoolExecutor
base = e.world.choose_action
def probe(case):
    n = case["case_id"]
    hist = json.load(gzip.open(e.HERE/"results"/"traces"/(n+".json.gz")))
    if not hist['both']: return []
    checkpoints={}
    for a in e.AXES:
        checkpoints[a],pre=e.step_block(n,a,e.birth(case,a),512,"pre")
        assert e.pilot.encoded(pre)==e.pilot.encoded(hist["runs"][a]["pre"])
    rows=[]
    for a,b in [('V','H'),('H','V')]:
        x=hist["runs"][a]
        def run(policy):
            logged=[]
            def act(state,rays,controller,rng):
                if policy=='no_return':
                    state=replace(state,anchor=None)
                p=base(state,rays,controller,rng)
                rom=p.associative.rom_decision
                logged.append((p.decision.mode,rom.mode,p.issued==rom.action,p.authority,p.associative.selection_source))
                if policy!='rom': return p
                return replace(p,decision=rom, issued=rom.action, effective=effective_action(rom.action,state.energy),used_return=False,authority='proposal',associative=replace(p.associative,selected_key=None))
            start=e.intervene(checkpoints[a],checkpoints[b][1].controllers[0],'swap')
            e.world.choose_action=act
            try: _, record=e.step_block(n,a,start,1024,'swap')
            finally:e.world.choose_action=base
            if policy=='swap': assert e.pilot.encoded(record)==e.pilot.encoded(x["swap"])
            return record,logged
        swap,l=run('swap')
        rom,z=run('rom')
        no_return,_=run('no_return')
        def score(r):
            c=[f['t']-512 for f in r['frames'] if f['captured']]
            return (c[0] if c else None, len(c), r['alive'],bool(c and c[0]<=64 and c[-1]>384 and r['alive']))
        s=score(swap)
        rows.append((n+a,score(x["own"]),s,score(rom),score(no_return),l[:s[0]]))
    return rows

def save(path, table):
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(table[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(table)

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Keep assertions enabled')
    p=argparse.ArgumentParser()
    p.add_argument('--workers', type=int, default=2)
    p.add_argument('--out',type=Path,default=Path('instinct-check'))
    args=p.parse_args()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        pairs=[x for chunk in pool.map(probe,e.cases()) for x in chunk]
    assert len(pairs)==120
    args.out.mkdir(parents=True,exist_ok=False)
    stats=[]
    rows=[]
    steps=[]
    for i,arm in enumerate(('own','swap','rom','no_return'),1):
        times=[x[i][0] for x in pairs if x[i][0]]
        stats.append(dict(arm=arm,recipients=len(pairs),caught=len(times),
                     median_delay=statistics.median(times),gain_64=sum(t<=64 for t in times),
                     captures=sum(x[i][1] for x in pairs),alive=sum(x[i][2] for x in pairs),
                     recovery=sum(x[i][3] for x in pairs)))
        for x in pairs:
            delay,meals,alive,rec=x[i]
            rows.append(dict(recipient=x[0],arm=arm,delay=delay,meals=meals,alive=int(alive),recovered=int(rec)))
    for entry in pairs:
        for j,(mode,rom,matches,authority,source) in enumerate(entry[-1],1):
            steps.append(dict(recipient=entry[0],step=512+j,mode=mode,instinct=rom,
                    same_command=int(matches),authority=authority,selector=source,first_catch=int(j==entry[2][0])))
    save(args.out/'summary.csv',stats)
    save(args.out/'recipients.csv',rows)
    save(args.out/'first_hunt.csv',steps)
    print(stats)
    print('Exchange vs ROM survival',collections.Counter((x[2][2],x[3][2]) for x in pairs))
    print('L57',[(x[0],x[1:5]) for x in pairs if x[0].startswith('L57')])

