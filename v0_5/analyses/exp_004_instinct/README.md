# Seed Model v0.5 | Instinct after memory exchange

Exploratory follow-up, 12 December 2026. This independent supplement leaves EXP-004 and its protocol unchanged. The question arose from inspecting the L57 replay. Results use the 120 living recipients of the 60 complete pairs. Every branch shares the original history through step 512. Each continuation stays in its original world. The first possible new action is at 513.

| Commands allowed after 512 | Caught again | Median delay to catch | Captures | Alive at 1,024 | Rapid recovery |
| --- | ---: | ---: | ---: | ---: | ---: |
| Own memory | 117 | 18 | 1,465 | 112 | 108 |
| Full exchange | 117 | 23 | 1,437 | 109 | 99 |
| Full exchange, spatial return disabled | 117 | 9 | 1,671 | 110 | 100 |
| Inherited policy commands only | 118 | 8 | 1,844 | 111 | 106 |

Median delays include recipients that caught prey again. Rapid recovery uses the original definition of gain within 64 steps, a catch in steps 897–1,024 and survival through the horizon. Captures cover only the continuation. Paired branches share histories and results are descriptive.

## Interventions and limits

- own reads the original continuation. swap reproduces the full transferred continuation, including its final state and random streams. The script checks every eligible opening history and exchange against the archived trace.
- no_return masks the spatial record at each action selection. All other arbitration and associative updates remain active. This also masks newly acquired locations. It differs from the original no_store arm which allows the donor location and later discards new place writes.
- rom issues the original instinct.py proposal at each decision, retaining its short-lived cue trace and energy-dependent movement. Downstream selections are computed to preserve normal within-step random consumption, but their alternatives, spatial return and separate motor recovery cannot override the command. No selected key is credited. The body can still store a point after a gain, but it has no command authority. Different trajectories can change later random consumption and prey timing.

The experiment does not erase prior physical history or test naive larvae from birth. Performance with inherited commands demonstrates sufficiency for many hunts in these worlds. A match to an instinct command alone cannot establish that the action was independent of earlier memory-guided motion. Nothing here establishes an explicit novelty detector.

## L57

A takes its first meal 8 steps after transfer, compared with 31 under inherited commands only. Its return commands at 513, 514 and 516 differ from the instinct proposals. At 517–520 the controller issues exactly the proposed approach commands. B takes 33 steps after transfer and 24 with inherited commands only. Its first post-transfer catch occurs during persistence at 545.

Across all recipients, 109 of 117 first capture commands in the full exchange branch match the inherited proposal exactly. Only 12 of the 117 match continuously from 513 through the first catch. This is a comparison at each visited state. Pure-policy trajectories are evaluated independently.

## Verification

The original experiment was kept intact. A repeat of this analysis with a different worker count reproduced all three tables byte for byte. The 120 recipients come from 60 pairs. Decisions are nested within trajectories. The comparison begins after selection for two living partners and never measures a lifetime of instinct from birth.

## Reproduction

Use this branch with [the original EXP-004 evidence](../../experiments/exp_004_crossed_lines/RESULTS.md) from revision 9d511fb10e780174c41b34870f8a61018efc16b5, with Python 3.12, NumPy 2.3.5 and SciPy 1.17.0. Run from that root in PowerShell with a new output folder.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
python -B -m v0_5.experiments.exp_004_crossed_lines.verify
python -B v0_5/analyses/exp_004_instinct/check_instinct.py --workers 2 --out instinct-repeat
```

The [summary](run/summary.csv), [individual outcomes](run/recipients.csv) and [first hunt](run/first_hunt.csv) are included. The run directory contains aggregate counts, recipient outcomes and a step-by-step comparison of the executed command with the inherited proposal through the first catch or exhaustion of each exchanged copy. The comparison uses both turn and forward movement before energy scaling. The scripts use no remote service.
