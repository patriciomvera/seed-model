# Corrected EXP-001 handoff — 2026-10-11

The fresh exploratory pilot completed 8/8 bundles, 32/32 worlds and 48/48 lives
with 1,024 recorded transitions per world. No formal evaluation or sweep ran.
The original pilot remains archived as evidence about its simplified controller,
not validation of the intended inherited EXP-005 organism.

Execution snapshot: `db46a6bf96c5d7dcd8a5d443090247a11b0cbd37`.
Input identity: `2cf823311e90e44f625fdca58d631f8eaac5ce91ebedca7d5fa6749f9f7a4077`.
The [execution record](execution_record.json) binds the actual executable commit,
configuration, manifest and runtime source hashes. The [configuration](config.json)
is unchanged from preparation. See [inheritance and adaptations](README.md) and
[actual engineering checks](ENGINEERING.md). All 23 historical source modules
are checked against `e090753800d40ac90189357daa967de6edc546fe`, with namespace
changes only; four legacy-disc comparisons cover **up to** 256 transitions each.

## Evidence

- [Report with all 48 individual outcomes](results/2cf823311e90e44f625fdca58d631f8eaac5ce91ebedca7d5fa6749f9f7a4077/REPORT.md)
- [Machine-readable analysis and effective settings](results/2cf823311e90e44f625fdca58d631f8eaac5ce91ebedca7d5fa6749f9f7a4077/analysis.json)
- [All-case trajectory atlas](results/2cf823311e90e44f625fdca58d631f8eaac5ce91ebedca7d5fa6749f9f7a4077/views/overview.svg)
- [Synchronized playback](results/2cf823311e90e44f625fdca58d631f8eaac5ce91ebedca7d5fa6749f9f7a4077/views/synchronized.html)
- [Detailed representative cases](results/2cf823311e90e44f625fdca58d631f8eaac5ce91ebedca7d5fa6749f9f7a4077/views/representatives.html)

Survival through the horizon was A1 6/8, A2 6/8, B 8/16 and C 4/16:
24 survivors and 24 exhausted organisms overall. The common joint-alive prefix
for paired B/C spatial comparison was 191 transitions in cases 000, 003, 004,
005 and 007, and 255 in cases 001, 002 and 006. Later separation cannot support
the planned jointly alive comparison. Representatives are 007 (minimum), 000
(upper median rank) and 004 (maximum), selected by the fixed C-minus-B reserve rule.

Mean case C-minus-B restricted mean reserve was -0.192443; B-minus-matched-A was
-0.209570. Eligible-prefix C-minus-B separation was -0.994935 body lengths.
These are descriptive eight-bundle outcomes, not evidence identifying a learning,
social, competition or visibility mechanism in isolation.

## Exhaustion and limitations

Seven organisms never captured food and exhausted at transition 192, exactly
initial reserve .75 divided by metabolic cost 1/256. Seventeen others captured
food but exhausted. Every life satisfies initial reserve + absorbed food energy
- recorded metabolism = final reserve, with zero residual. Offered energy can
exceed absorbed energy because reserve is capped at 1. Feeding times, absorbed
energy and complete energy histories are retained in the checkpoints. For example,
case 000 C role 1 last fed at 268 and exhausted at 512: the following 244
unfed transitions consumed its remaining reserve. Capture count alone does not
explain endurance; timing and capping matter.

Resources were not adjusted: arena 12 by 10, two prey, orbit radius .75, speed
.05, yield .25 and eight unavailable transitions retain the reference rules.
Morphology and common angular support are explicit adaptations, and conservative
polygon collision rollback differs from historical disc sliding. Recorded
`contact_transitions` counts inter-organism collision rejection, not every wall
obstruction; body-frame feedback records the latter's movement consequence.
Finite angular resolution, limited probe coverage and short joint-alive exposure
remain limitations. Before any prospective resource change, inspect the recorded
feeding gaps and saturation alongside movement/authority traces. No particular
resource increase or 64-case sample size is justified by this pilot alone.

## Reproduction from repository root

```powershell
python -m pytest v0_4/tests -q --basetemp=C:/seed-world-model/v0_4/.test-tmp-review-01
python v0_4/experiments/exp_001_shared_world_pilot/corrected/run.py --pilot
python v0_4/experiments/exp_001_shared_world_pilot/corrected/run.py --analyze --render
```

Keep the committed execution record: do not reseal at the later results commit.
The pilot command validates and reuses compatible completed worlds; it performs
no new simulations when all 32 checkpoints are present. Analysis rejects incomplete
or incompatible collection and never launches simulations. Open the saved HTML
files locally for interactive playback; GitHub displays their source.
