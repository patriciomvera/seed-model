# EXP-006B — Part B of EXP-006

Prospective motor check, 2026-11-08 (America/Santiago), directly on local main in
C:\seed-world-model. Authority: docs/v0_4/EXP_006_PART_B_RECOVERY_CODEX_HANDOFF.md
at b56931c. This protocol precedes all modified selected-life outcomes. The cases
themselves were selected retrospectively after Part A observation. This is a
limited descriptive engineering follow-up, not EXP-007, a new conditioning study,
a fresh cohort for inference or a reopening of the feeding/migration gate.

## Fixed assignments and inheritance

Exactly cases 007, 026, 030, 020 and 031, in that order, each L then D. Ten stored
Part A autonomous comparators, ten modified autonomous lives, horizon 1,024.
No R lives, conditioning probes, additional cases, resets at stalls, sweeps or
second variant. Ten independent recovery-off replay lives are verification only,
retained separately and counted. They are not additional cases or comparators.

Use actual Part A initial_world with its original configuration and manifest,
commit 2f4631c4e272e838bd6068b9b3c76355548b4479, input identity
2b5e2158c3ea350412f6c0e0dda09b12e817ad5379b306826d9012fb1163384b.
Original manifest assignments, first body/heading, reflection, geometry, prey
phases/motion/colors, initial body/controller/energy state and RNG initialization
order/streams are identical. There is no new seed derivation. Later stream state
may diverge as behavior changes; do not force shared draws after divergence.

Keep the inherited 10-degree post-turn fast-approach alignment threshold and
all fast/slow forward values, sensors, learning, selectors, resource settings,
metabolism/contact cost, mouth, polygon body, solver substeps and collision
limits. Exhaustion and terminal zero padding are unchanged. All computation is
local on this Windows machine, with two conservative CPU workers; GitHub is for
normal source control only. No cloud, Actions, remote workers or migration runs.

## Exact single change and authority

Keep the inherited ordinary trigger: two qualifying failed forward attempts,
the same achieved/expected progress comparison (<max(1e-6, .10*expected) with
expected>1e-6), the same opposite-turn sign (zero-turn tie chooses negative),
recovery priority and a maximum four attempts per bout.

Only while recovery is active, replace its signed20-degree turn/small forward
command with that same signed20-degree turn and zero forward. Add only bounded
per-bout net rotation and attempt counters. After each completed pivot add
`committed_sign * actual_body_rotation` to net progress. Opposite rotation
subtracts; absolute rotation is not progress. A target is verified when progress
is at least radians(20)-1e-6. The next transition uses ordinary arbitration after
success, or after four attempts. Reset per-bout progress on exit. A death/horizon
can interrupt a bout; report it separately from a timeout.

Do not pass a deliberate zero-forward pivot to the old recovery update's
"not blocked" exit. Ordinary non-recovery updates call the actual inherited
update unchanged. The selector and inherited choose_action run once; recovery
issued/effective commands alone are replaced after inherited priority arbitration.
The completion path preserves exact inherited consequence/memory/orientation/
food-place arithmetic and replaces only its recovery update. The experiment-local
transition port calls actual Part A sensing, polygon resolution, episodes,
capture/allocation and ledger primitives. No global monkeypatch or simplified
world. The motor rule consumes only prior bounded recovery state, issued action
and actual permitted body motion, with no extra RNG draws, pose, wall/object IDs
or solver feedback. Such identities remain observer-only.

The off switch disables the Part B delta while keeping actual inherited recovery
enabled: delegate to the inherited choose_action and complete. Its scientific
per-transition fields, final world/controller state and RNG state must match all
ten original autonomous records exactly, removing only new observer metadata.
Never edit, prepare, reseal or regenerate Part A as the comparator.

## Baseline verification and prospective freeze

Verify each original compressed file SHA256/size against published raw_manifest,
then envelope assignments, original identity/snapshot and canonical record hash.
Passively validate autonomous sensory/memory/credit arithmetic, geometry/solver
hits, physical mouth captures, episodes, exact energy ledgers and terminal tails.
Do not rerun original probes. Inspect original incidents from these records.
baseline_hashes.json, baseline_parity.json and original_incidents.json are frozen
inputs. ORIGINAL_INCIDENTS.md is their compact human-readable inventory.

Deterministic engineering fixtures test the unchanged trigger, signed partial
progress, successful/partial/fully blocked physical turns using the actual
polygon resolver, four-attempt timeout, deliberate zero-forward semantics,
progress reset, off parity, identical non-recovery consequences/RNG draws,
nearest geometry, solver-only hit attribution and net escape with later feeding.
No fixture tunes parameters to fit selected-life outcomes. The engineering
playback uses original versus off replay, clearly labeled as not a pivot run.

Commit Part B code, tests, protocol/config, baseline hashes/parity/incidents and
prepared source/runtime identity on main before any selected modified life.
Seal Part B once against actual committed bytes and record its freeze SHA before
collection. Part A's source hash glob is non-recursive; nested Part B files do
not alter A's identity. Include inherited source hashes plus A's execution/raw
manifests and all Part B Python/CJS, protocol/config and baseline frozen inputs.
Verify identity before evaluation/resume/analysis/render. Abort on unexplained
scientific replay, input or pre-intervention mismatch; no case substitutions.

Record full initial state/RNG/environment signatures and a pre-step signature
for each modified/replay transition. Modified birth, all scientific rows before
first active recovery, and state/RNG/environment through the start of that first
intervention must equal the recovery-off replay. No variant outcome is inspected
before this freeze. Complete all assigned modified lives without result-driven
extension. Atomic compatible completed checkpoints resume; partial lives restart
at birth from their original assignments. No reseal or pooling incompatible runs.

## One observer for both recovery modes

Active means authority is not terminal, including an exhausting transition.
A stationary interval is a maximal run of at least eight active transitions with
translation norm<=1e-6. Include signed and absolute actual rotation; never include
terminal padding. A qualifying failed-forward run is at least eight consecutive
active failures under the unchanged inherited progress test; this preserves tiny
translations missed by strict stationarity. Report every failed-forward attempt
and longest run separately. Merge overlapping stationary/failed-forward intervals
only for incident indexing; retain strict counts/longest stationary duration.

A collision-associated interval must include an attempted translation or turn
rejected by a wall/static polygon in actual solver events. Reject zero-command
phase events as evidence of an attempted motion. Count rejected translation and
rotation solver substeps separately, and retain contacted IDs/boundaries. An
in-place rotation with no rejected movement is reported as such, not a collision
stall. Proximity alone never establishes a hit.

For wall hits derive boundaries from the rejected candidate body's actual
vertices using inherited validity tolerances. A verified corner requires two
adjacent wall boundaries in the original incident and onset center within one
body length of each relevant world edge. A single verified object/boundary is
a resolved site. Other multi-object/mixed sites are location ambiguous. Retain
original polygon/boundary geometry and bearing from onset body heading to nearest
polygon edge/wall point. A single-site absolute bearing<=10 degrees supports an
incoming frontal label; otherwise leave frontal/corner classification unresolved.
This observer angle is not a motor adjustment. A reported incident with no
qualifying recorded run is explicitly unverified under these definitions.

Matched-site visits use actual body-polygon separation<=.10L (the inherited
contact release distance) to the original object or body-boundary gap<=.10L for
the original wall. A corner requires both gaps simultaneously. Search the whole
modified active life, not the original time window; the first modified arrival
counts as revisiting the original comparison site. This is a site comparison,
not a claim about an organism's memory of that place.

For every original incident classify: location ambiguous; site not revisited;
revisited without stalling; or stall recurred. A recurrence requires a modified
qualifying collision-associated incident, hits on the original site identities,
and a recorded near-site active pose within that interval. Report all matched
recurrent spans and their longest duration. Unvisited sites are not successes.
Lives with no original qualifying incident receive that explicit label rather
than an invented site-recurrence judgment. 020/L and 031/D are useful-hunt controls.

Functional escape is the first later active post-step pose at least .5L net from
the incident-onset pre-step center. Record death/horizon without escape. For a
modified recurrence use its own onset, not A's coordinates; for a revisit without
a stall anchor its first near-site post-step pose and label this visit clearance.
Report next capture from onset and first capture strictly after escape separately.
No escape implies no demonstrated resumed feeding after escape. A verified pivot
is never substituted for displacement or feeding. Every recovery bout retains
attempts, signed/net actual rotation, verified target, timeout versus interrupted
ending, local hits, net escape and subsequent feeding.

## Output and descriptive analysis

Label every authored artifact EXP-006B — Part B of EXP-006. Produce the ten-row
original→pivot table: stationary count/longest, rejected translation/rotation,
failed-forward attempts, recovery activations, actually rotating bouts, verified
pivots/timeouts, captures, late captures (769–1024), exhaustion/horizon survival.
An additional incident table records every original site, recurrence category,
modified recurrent spans, actual site rotation, escape and later feeding. Full
JSON retains geometry/bearings and every bout. CSV adds the numerical fields.
No significance tests, population claims or reopening Part A's feeding decision.
Report worse outcomes, no changes and physically blocked pivots plainly.

Synchronize original versus pivot for each of the ten case/arm pairs at the same
transition. Trails off by default. Show actual mapping/geometry, body, energy,
captures, authority, issued/effective command, actual turn/translation and verified
solver hits. Include pause, step, time, speed and pair selection. Keep large raw
records and self-contained playback local; commit compressed-byte and artifact
hash manifests. Playback selection includes all ten pairs; inspect each first
recovery frame and t128 plus both mappings. Verify actual generated JS controls/
canvas data in an isolated Node harness and visually inspect its rasterized
drawing commands. This is not native-browser layout/input QA; disclose that limit.

## Exact local commands

```powershell
Set-Location C:\seed-world-model
python -m pytest v0_4/experiments/exp_006_feeding_conditioning/part_b_recovery/tests v0_4/tests/historical/test_recovery.py v0_4/tests/test_contact_cost.py -q --basetemp=C:/seed-world-model/v0_4/.test-tmp-exp006b-regression-final
python v0_4/experiments/exp_006_feeding_conditioning/part_b_recovery/run.py --baseline
python v0_4/experiments/exp_006_feeding_conditioning/part_b_recovery/run.py --prepare
# Commit Part B's prepared snapshot on main, then:
python v0_4/experiments/exp_006_feeding_conditioning/part_b_recovery/run.py --seal
python v0_4/experiments/exp_006_feeding_conditioning/part_b_recovery/run.py --evaluate --workers 2
python v0_4/experiments/exp_006_feeding_conditioning/part_b_recovery/run.py --validate --analyze --render
# Open the exact generated local playback.html with Start-Process.
```

Publish only scoped Part B source, protocol, summary and provenance via normal
push to origin/main. Preserve unrelated local edits, Part A files and all assigned
records. No automatic second variant, even if the pivot times out or disrupts hunting.
