# EXP-004 prospective protocol — 2026-10-17 (America/Santiago)

Authority: docs/v0_4/CONTACT_COST_CODEX_HANDOFF.md at main 7c9a134.
Read canonical D3, the feeding scope decision, EXP-003 protocol/configuration/
runner/results, corrected pilot and EXP-002 helpers, and actual controller,
embodiment and world code. No evaluation data inspected before this snapshot.

## Fixed comparison and inheritance

32 fresh independent bundles, two matched C/O2/U worlds K0 and K1, 128 lives,
1,024 transitions. Root 202610170404, domains v04/exp004/evaluation and
v04/exp004/engineering. Reuse corrected sampling/reflection/role randomization,
prey phases/signs and integer private/allocation seeds. Arms have identical
initial values but separate states and generators. No sweep, extension, resource
compensation, controller variant or biological validation is authorized.

config.json retains EXP-003 geometry, body, sensors, food, memory, movement,
capture, energy and regeneration. Only environmental octagon interaction cost
differs: K0=0, K1=1/64 per new solver-contact episode, both added objects.
Other surfaces remain zero-cost. This is an engineering choice, not calibration.
The two matching episode-bearing objects exist in K0 as well.

adapter.py is an experiment-local, documented port of seed_model/world.py at
7c9a134. It retains the fast-path arithmetic, 32 rotation then 32 translation
substeps, candidates from accepted intermediate poses, static/pair rollback,
activation, sensing and capture/allocation order. It calls the real choose_action
and complete once per active organism; no monkeypatching or controller edits.
New object properties and episode state belong only to the environment.

## Exact episodes and energy

Qualifying contact is inherited polygon overlap on an actual candidate before
rollback, not broad-phase distance or visibility. Record candidate and accepted
prior pose, phase/substep, all overlapping static object IDs, wall blocking and
pair blocking (including pair/static rollback interaction). Conservative discrete
solver events are not exact continuous contact or ingestion.

Per organism/object, initially armed. First hit starts an episode and requests
one object cost. Further substeps/transitions do not charge until an accepted
end-of-transition full body polygon has separation >=.10 L. Rearming is effective
next transition, never within substeps. Terminal death ends before release, even
if separation is large. Different simultaneous objects add requests. Costs are
world properties with default zero; labels are never perceptual/controller inputs.
Full convex separation is minimum vertex-to-edge distance both directions, zero
on inherited overlap. Persist environment latches/counters in every trace and
completed checkpoint, with qualifying substeps, starts, ends and final censoring.

For start-active bodies, metabolism applied=min(E,1/256), contact applied=
min(E-metabolism_applied,total requested contact). after_debit=max(0,E-m-C);
final=min(1,after_debit+allocated food). The existing complete receives only m+C
as its metabolic_cost argument and updates consequence/memory once using final
reserve. Ledger separates metabolism, aggregate contact, food absorption/cap loss,
net change and per-object requests. Never invent object-applied credit if clipped.
Terminal status is after food/consequence; no mid-transition death or inactive
charges. Early 128 survival is measured, not enforced. Retain terminal zero tails.

## Fixed analysis definitions

R=sum(post reserve at 1..1024)/1024. M is pair mean; D=M(K1)-M(K0).
Principal mean D uses 20,000 whole-bundle percentile resamples, NumPy default_rng
seeded by first 16 hex characters of SHA256('v04/exp004/analysis/2026101704994'),
linear 2.5/97.5% quantiles; report achieved half-width. N=32 is a fixed practical
workload, not power/precision-derived. No optional extension or inference suite.
This is the total environmental effect, including direct debit and downstream
changes. Debit-subtracted reserve is not a counterfactual. No learning attribution.

Retain every individual R, death/survival, energy history, captures/first capture
by source, offered/absorbed food, cap loss, metabolic and requested/applied contact
totals, no-contact and no-capture lives. Pair zero/one/two survivors are explicit.
Windows are transitions 1..128 and 1..1024, inclusive. Active exposure counts
start-active organisms, including their terminal transition. Case episode-start
and capture rates=100*pooled count within that case/window over both roles'
active transitions; summarize equal-weight case rates, never pooled population
rates alone. Also retain per-role raw counts/exposure and early survival/energy.

Each episode records sequence/repeat per role/object. Duration is inclusive
start..ending; death is not release. Unended episodes are horizon-censored.
For the first 32 subsequent transitions (start+1..start+32), classify released
if release<=start+32 (including a start-transition release); otherwise died before
release if death<=start+32; otherwise horizon-censored if fewer than32 subsequent
transitions exist; else still active/unreleased at32. A later ending does not
change the at32 classification. Give actual episode denominators and separate
early/full starts, per-object repeated counts, duration/endings and timelines.
These conditional summaries are descriptive, not independent causal experiments.
Counts may fall because exposure/movement falls; do not call them avoidance.

All transitions retain ordinary/issued modes, authority, candidate-local scores,
selected keys/retrievals, realized bodily motion, food and solver events. These
are observer diagnostics, not additional inputs. No EXP-003 expensive visual
ablation diagnostics are required; no missing diagnostic is fabricated.

## Verification, identity and reproducibility

Two disjoint 128-transition engineering bundles run K0/K1. K0 must match EXP-003
C/O2/U actions, poses, energy/feeding, controller states, RNG and terminal timing
exactly, apart from extra observer/episode fields. Deterministic fixtures cover
turn/translation attribution, misses/wall/pair-only/simultaneous blocking, symmetry,
latches/re-entry/multiple objects/clipping/food/terminal tails and controller
boundary/consequence count. Check resumable integrity, episode state, worker/order
independence, paired starts and bootstrap arithmetic; run applicable v0.4 tests.

Before evaluation prepare full manifest/source identity, commit all executable
inputs, then seal once to that exact commit. Identity includes all imported
Python dependencies, new renderer/analysis/config/manifest/protocol and runtime
versions. Preserve historical bytes. Completed-world atomic gzip has integrity,
cell/config/manifest/source commit identity, full environment and final state/RNG.
Validate energy, geometry, events and episode progression before checkpoint reuse.
Analysis/rendering require all64 worlds and never simulate missing ones.

Detailed ranks 0,16,31 of D then case ID, both arms throughout horizon. All32
cases have synchronized K0/K1 playback, play/pause, time/speed/case selection,
actual bodies/geometry, trails, food, reserve, episode/cost and authority. Browser
QA checks navigation, controls, layout and synchronized time. Playback speed is
not biological time. No unplanned extra detailed selection or controller run.

```powershell
python v0_4/experiments/exp_004_contact_cost/run.py --smoke
python -m pytest v0_4/tests -q --basetemp=C:/seed-world-model/v0_4/.test-tmp-exp004-contact-01
python v0_4/experiments/exp_004_contact_cost/run.py --prepare
# Commit the scoped prospective executable, configuration, manifest and protocol.
python v0_4/experiments/exp_004_contact_cost/run.py --seal
python v0_4/experiments/exp_004_contact_cost/run.py --evaluate --workers 4
python v0_4/experiments/exp_004_contact_cost/run.py --validate --analyze --render
```

Retain committed seal and compatible checkpoints to resume. --max-worlds bounds
new work per session, not the fixed stopping rule. At results commits never
prepare/reseal. Report actual counts, runtime/storage, tests, limitations and
one next development option without implementing it. This does not close v0.4.

## Validator repair before the completed cohort — 2026-10-17

The first attempted K0 checkpoint under snapshot
`a554ab441cdeaa732af4dd6a052d4aabc6318bef`, identity
`d343dc8a8a23b704886da9aa11853de6b3e4422741f9ad0f86fbd9702d414c9c`,
failed validation at transition193: inactive ledger integers 0 and reconstructed
floats 0.0 hashed differently despite exact numeric equality. This is a validator
representation bug, not a dynamics/accounting discrepancy. Inspection was limited
to the failing ledger; no cohort effect was analyzed. The original checkpoint,
failure record, snapshot and seal are retained in their original identity/archive.

The repair compares every ledger field with exact numeric equality; no tolerance,
skipped field or relaxed source/checkpoint integrity. A focused completed-checkpoint
terminal-tail corruption regression is added. The adapter, settings, seeds,
sampling, analysis definitions and stopping rule do not change. A new prospective
commit/seal and identity collect all64 worlds; the original one-world attempt is
excluded and not relabeled. This disclosed technical restart is not optional
stopping or an outcome-driven setting change. Never overwrite/reseal old evidence.
