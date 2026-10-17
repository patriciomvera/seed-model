# EXP-004 completed local contact-cost comparison — 2026-10-17

Completed **32/32 fresh paired bundles, 64/64 worlds and 128/128 lives**, horizon
1,024. Every completed world passed geometry, integrity, energy and episode-state
validation. The final cohort has no failed or missing worlds; no sweep, resource
adjustment, controller variant or optional extension was run. Four engineering
worlds/eight lives are excluded from evaluation.

Final prospective snapshot: `ecd58a6df5cd2a3d992ce2a48eca20d2c6bb3e5b`.
Input identity: `c3e4f94c3bb534f4d11a1df2eebb417190f0132db1d434224c0fa9c6ac4e127a`.
See [protocol](PROTOCOL.md), [effective configuration](config.json),
[complete manifest](case_manifest.json), [actual seal](execution_record.json),
[adapter/provenance](adapter.py) and [engineering evidence](ENGINEERING.md).

## Review artifacts

- [Report with every individual outcome](results/c3e4f94c3bb534f4d11a1df2eebb417190f0132db1d434224c0fa9c6ac4e127a/REPORT.md)
- [Machine-readable case/individual outcomes, exposure, rates and episodes](results/c3e4f94c3bb534f4d11a1df2eebb417190f0132db1d434224c0fa9c6ac4e127a/analysis.json)
- [All-case trajectory overview](results/c3e4f94c3bb534f4d11a1df2eebb417190f0132db1d434224c0fa9c6ac4e127a/views/overview.html)
- [Synchronized K0/K1 playback](results/c3e4f94c3bb534f4d11a1df2eebb417190f0132db1d434224c0fa9c6ac4e127a/views/synchronized.html)

Download the views directory and open synchronized.html locally; GitHub displays
HTML source. Case selection, play/pause, speed and completed-transition controls
keep both arms synchronized. Body/obstacle geometry, trails, prey, energy,
captures, episode starts, requested/applied debit and action authority are shown.
All object labels/cause diagnostics belong to the observer, not the organism.

## Scientific result and uncertainty

Mean paired K1-minus-K0 restricted reserve is **-.048185885**, nominal whole-bundle
percentile 95% interval **[-.090309046,-.009852113]**, achieved half-width
**.040228467**. Twenty case differences are negative and twelve positive.
The fixed 32 bundles were not selected for power or a precision threshold.
20,000 whole-bundle resamples use the predeclared domain/seed and linear quantiles.

This supports lower mean restricted reserve under this environmental cost profile
in the declared exploratory comparison. It includes direct energetic debit and
all downstream changes. It does not isolate learning, demonstrate failed learning,
or establish food recognition. Subtracting debit would not create a no-cost
counterfactual trajectory.

| Arm | Horizon survivors / lives | Captures | New episodes | No captures | No contacts | Contact requested / applied |
|---|---:|---:|---:|---:|---:|---:|
| K0 | 1/64 | 182 | 528 | 23 | 1 | 0 / 0 |
| K1 | 0/64 | 112 | 334 | 26 | 0 | 5.21875 / 5.21875 |

Both arms actually retained 64/64 lives through transition 128; this was measured,
not enforced as an invariant. All 127 final exhaustions remain in the endpoint
with zero tails. No-contact/no-capture lives are retained, not filtered away.
K0 absorbed 42.76171875 food energy and K1 26.8984375. Every K1 episode request
was fully applied in this cohort; synthetic clipping and simultaneous food were
nevertheless verified. Source-specific applied contact credit is not invented.
Within-pair individual outcomes and full energy/feeding histories remain visible;
the one K0 survivor does not conceal its companion's exhaustion.

## Contact persistence, feeding and exposure

The following rates are calculated within each paired case over both roles'
active transitions, then averaged equally across the 32 cases. Counts and
exposure are also retained for each role/case in analysis.json.

| Window / arm | Active transitions | Starts | Captures | Mean starts/100 | Mean captures/100 |
|---|---:|---:|---:|---:|---:|
| 1..128 / K0 | 8192 | 191 | 53 | 2.331543 | .646973 |
| 1..128 / K1 | 8192 | 164 | 47 | 2.001953 | .573730 |
| Full / K0 | 23000 | 528 | 182 | 2.178001 | .635028 |
| Full / K1 | 17838 | 334 | 112 | 1.782286 | .507234 |

Reduced episode counts coexist with shorter active exposure in K1. The lower
early rates persist under equal exposure, but do not identify avoidance: slower
energy-dependent motion and changed trajectories/consequences are not isolated.
Early minimum reserve was .25 in K0 and .15625 in K1. No early deaths occurred.

| Episode follow-up within 32 subsequent transitions | K0 (528 starts) | K1 (334 starts) |
|---|---:|---:|
| Released | 520 | 332 |
| Died before release | 5 | 1 |
| Still active/unreleased at 32 | 3 | 1 |
| Horizon-censored before 32 | 0 | 0 |

Eventual endings differ from at-32 classification: K0 has 520 releases/eight
deaths, K1 333 releases/one death. None are horizon-censored. Death never counts
as successful disengagement. Mean inclusive episode durations are 5.5871 and
5.4222 transitions, respectively; this descriptive difference has no new causal
learning inference or biological time interpretation.

K0 obstacle-0/obstacle-1 starts are 202/326, including 151/265 repeated episodes. K1 starts
are 139/195, including 92/136 repeated episodes. Thus repeated encounters remain
present under contact cost; cost did not eliminate unproductive contacts. These
are environment episode identities, not organism-recognized objects.

## Declared detailed cases and exhaustion histories

Selection is by D then case ID, zero-based ranks 0, 16, 31:

- [Minimum 001](results/c3e4f94c3bb534f4d11a1df2eebb417190f0132db1d434224c0fa9c6ac4e127a/views/case_001.html), D=-.368536.
  K0 role 2 captures 20 times, absorbs 4.16796875 and survives with reserve .91796875;
  role 1 never feeds and exhausts at 192. In K1 both never feed, each pays one
  .015625 contact debit and exhausts at 188. This includes a large downstream
  feeding difference; it is not explained as a simple subtraction of the debit.
- [Upper median 011](results/c3e4f94c3bb534f4d11a1df2eebb417190f0132db1d434224c0fa9c6ac4e127a/views/case_011.html), D=-.026081.
  K0 roles exhaust at 192/256; role 2's only capture is at 54, absorbing .25.
  K1 never feeds, pays .046875/.03125 contact debit and exhausts at 180/184.
  The recorded energy balances explain those unfed exhaustion times exactly.
- [Maximum 008](results/c3e4f94c3bb534f4d11a1df2eebb417190f0132db1d434224c0fa9c6ac4e127a/views/case_008.html), D=+.175333.
  Both K0 roles never feed and exhaust at 192. K1 role 1 captures 11 times,
  absorbs 2.43359375, pays .359375 and exhausts at 723 after its last capture at 635.
  Its companion never feeds and exhausts at 180. This positive counterexample
  does not make either organism a horizon survivor or establish learned avoidance.

All selected views retain both arms through 1,024, including terminal zero tails.
No extra visually interesting case replaces this rule.

## Interpretation limits and next option

The organism and all historical reference/controller/sensor/morphology/memory/
orientation/recovery/arbitration files remain unchanged. Exact zero-cost trace,
controller-state and RNG parity establish inherited behavior on engineering
cases. New world-object properties and episode latches never enter choose_action
or memory keys. The real complete performs one net-energy consequence update,
including cases where food offsets contact cost.

Solver contact means actual attempted polygon overlap before conservative
rollback, not exact continuous contact, mouth ingestion, pain or a new sense.
The fixed .10 L hysteresis and 1/64 cost are engineering choices, not biological
calibration. Geometry/appearance/movement differ between prey and inert objects.
No learned-edibility or recognition result follows from contact responses here.

The current memory can rank approach candidates but cannot reject every
candidate. The observation of contact or persistent approach does not uniquely
identify that constraint as its cause; mortality, speed and trajectory changes
also affect counts. Conditional episode follow-up is descriptive, not an
independent causal learning estimate. Transition speed has no biological time
calibration. This comparison closes neither EXP-003 analysis nor v0.4.

One next development option is a separately authorized, minimal candidate-
disengagement authority experiment with an explicit learning control. It was
not implemented or run in this task.

## Preserved technical attempt and verification

The first snapshot `a554ab441cdeaa732af4dd6a052d4aabc6318bef` produced one K0
checkpoint, then rejected terminal integer/float zeros as different ledger hashes.
See [the disclosed deviation](DEVIATIONS.md). Its snapshot, actual seal, raw
checkpoint and failure record remain under the original identity, excluded from
the completed cohort. Only numeric ledger validation changed; no tolerance or
scientific setting changed. The first K0 was re-executed under the new snapshot
and its entire scientific record exactly matches the preserved attempt. It was
not relabeled. The new checkpoint remained byte-identical after collection resume.

Before evaluation, 137 applicable v0.4 tests passed (two existing Pillow warnings).
After the validator-only repair, all 22 focused adapter tests passed. The full
137-test result is not presented as a post-repair full-suite run. Engineering
smoke includes two separate 128-transition bundles in both arms, with exact K0
trace/state/RNG parity. Checkpoint reuse, actual cost-bearing latches, corrupted
debits, terminal tails, simultaneous contact/food and controller locality are
covered by real checks.

Completed verification measures zero maximum energy-ledger residual per transition
and per life, across 131,072 post-state records. The independent analysis units
remain the 32 bundles. completed_verification.json and restart_verification.json
retain accounting and unchanged-checkpoint/re-execution evidence.

## Reproduce or resume

From repository root, retain the committed execution seal and checkpoints:

```powershell
python -m pytest v0_4/tests/test_contact_cost.py -q --basetemp=C:/seed-world-model/v0_4/.test-tmp-exp004-contact-review-01
python v0_4/experiments/exp_004_contact_cost/run.py --evaluate --workers 4
python v0_4/experiments/exp_004_contact_cost/run.py --validate --analyze --render
```

Valid completed worlds are reused; missing worlds alone are run. Analysis/rendering
never simulate missing worlds. --max-worlds N bounds new writes per collection
session, not scientific stopping. Never prepare/reseal at a results commit.
For a fresh numerical reproduction use a separate clean clone at execution
snapshot ecd58a6, seal there once, then evaluate/validate/analyze/render. The
prepared manifest is already committed there. The superseded original attempt
and its archived seal must not be substituted into the final cohort.

Successful collection took 544.32 seconds (9.07 minutes) over sessions of one and
63 new worlds, four workers, with the first checkpoint reused. This excludes the
earlier failed attempt and postprocessing; that attempt's wall time was not logged.
Python 3.13.0, NumPy 2.3.3 and SciPy 1.16.2 are recorded in the seal. Peak RAM was not
profiled. Source/configuration/runtime and completed-world integrity remain
available for future passive analysis without rerunning organisms.

Full-set validation took 212.54 seconds, analysis 214.99 seconds and rendering
307.66 seconds, measured separately in postprocessing_session.json. Completed
cohort artifacts occupy 157,987,545 bytes (157.99 MB decimal); the largest file
is 5,792,786 bytes. This includes 64 compressed complete worlds, full analysis,
32 playback pages/atlases and browser evidence, not the excluded original attempt.

Browser QA passed the 32-case index, first/last navigation and all three declared
representatives at transitions 1, 128 and 1,024: nine synchronized states, zero
JavaScript errors. Speed, play/pause, timestamps, cost/authority labels and panel
bounds passed; representative screenshots were inspected for readable layout.
No post-seal renderer/scientific-source change was needed. With Playwright and
Edge installed, repeat browser QA using:

```powershell
node v0_4/experiments/exp_004_contact_cost/verify_views.cjs v0_4/experiments/exp_004_contact_cost/results/c3e4f94c3bb534f4d11a1df2eebb417190f0132db1d434224c0fa9c6ac4e127a/views
```

On this host NODE_PATH pointed to the bundled Codex runtime's node_modules for
Playwright; this browser dependency is separate from numerical reproduction.

## Unexpected results addendum — 2026-10-17: persistent mutual blocking

This post-hoc addendum was prompted by Patricio Vera's inspection of the case
001 animation, where organism 2 appeared to attack or pin organism 1. The
original completed report above is preserved. The detailed observation and
reproduction method are in [V04-OBS-003](../../../docs/v0_4/V04_OBS_003_PAIR_BLOCKING.md).

Existing case 001/K1 records confirm that **both organisms undergo pair-blocking
events in 163 of their 188 active transitions and have exactly zero translation
for 148 consecutive transitions (34–181 inclusive)**. Some rotation is accepted;
both keep issuing positive forward commands, and each spends 98 of those 148
transitions under recovery authority. No static-object or wall blocking event
is recorded within that interval.

Sensory access is asymmetric: during all 148 stationary transitions, organism 2
has recorded visual exposure to the other body, while organism 1 has none.
This describes the recorded ray diagnostic, not an estimate of informational
benefit or evidence of a deliberate attack. The simultaneous conservative
resolver rejects conflicting movement for both bodies.

Neither organism feeds, and both exhaust at transition 188. **Pair contact has
zero energy cost**: each organism previously incurred one 1/64 octagon debit,
at transition 7 for role 1 and 21 for role 2. Each ledger closes exactly as
`0.75 - 1/64 - 188/256 = 0`. Their depletion accompanies persistent blocking and
continued metabolism; it is not direct energetic damage from the other body.

In matched K0, each organism has nine pair-blocked transitions, the longest
jointly stationary pair-blocking run is two transitions, and role 2 makes
20 captures and survives to 1,024. Role 1 never feeds and exhausts at 192.
The comparison documents divergent histories, not an isolated causal estimate
of blocking or a claim that removing it would rescue both organisms.

The headline 528/334 contact episodes count added-octagon episodes, not pair
blocking runs. Playback exposed a pattern already present in the raw solver
and state histories. This observation is specific to an inspected case already
selected by the declared representative-view rule; its windows and metrics are
post-hoc and do not establish cohort prevalence. No new simulation, controller
change, resealing or modification of the scientific records accompanies this
addendum.

