# Codex handoff — EXP-004 local contact cost

Date: 2026-10-17 (America/Santiago).  
Status: prospective implementation and execution brief; no EXP-004 run has
been performed by this handoff.  
Reviewed baseline: `a3efcb6ada5cb6cd66aa39899b9341688d71a001`.

## Objective and authority

Implement, freeze, run, analyze, and render one bounded exploratory comparison:
**does an environmental contact cost, experienced through the existing energy
channel, change feeding, persistence near obstacles, and reserve under the
current organism?**

Work directly on `main`, commit scoped changes, and push normally to
`origin/main`. Deliver completed results and synchronized animation. Read
applicable `AGENTS.md`; write project content in English. Reconcile the current
remote safely and preserve unrelated local work, especially v0.3 changes.
Do not create a review branch, force-push, reset, or broadly stage/stash.

This task follows the [feeding scope decision](FEEDING_DISCRIMINATION_SCOPE.md).
The priority is a functional minimal laboratory and continued iteration. Run
the two conditions below, not a sweep or a comprehensive feeding investigation.
Routine implementation choices do not require repeated confirmation.

The environment owns interaction properties; the organism receives only
body-mediated consequences. Food already supplies energy. Here an added solid
object can impose an energetic cost on a solver-detected bodily encounter.
This is an energetic interaction model, not an implemented smell, taste,
pleasure, or pain sensor. No semantic object label enters the organism.

## Scope and continuity

Create `v0_4/experiments/exp_004_contact_cost/` and focused tests under
`v0_4/tests/`. Read EXP-003's protocol, configuration, runner and results;
the corrected pilot/EXP-002 reused helpers; and
`v0_4/seed_model/{controller,world,embodiment}.py`.

Preserve all historical reference modules, controller, sensors, morphology,
instinct, memory configuration, orientation, recovery and food-place arbitration.
Keep their files, prior experiment sources/configurations, seals and results
byte-for-byte unchanged. The archived simplified `shared_world.py` is not the
authoritative runtime.

Add an experiment-local environment transition adapter. Reuse the real
controller's `choose_action` and `complete`, sensing, allocation, geometry and
motion primitives. If instrumentation requires a local version of the motion
resolver or transition, preserve its operation order and numerical behavior
apart from the declared events/debit; record provenance and prove zero-cost
parity. Do not substitute a simplified organism or monkeypatch historical code.

The adapter may pass the aggregate bodily debit through the existing
`complete(..., metabolic_cost=...)` argument; distinguish actual metabolism
from contact cost in the new observer ledger. This reuses the existing
energy consequence update, not a new controller input.

Do not add rejection/veto rules, increase memory retention, directly edit
learned values, introduce social rules, or add senses. The current memory ranks
approach candidates but cannot reject all of them. Report that limit if relevant;
do not automatically launch a controller variant after seeing results.

## Two matched conditions

Use the EXP-003 **C / O2 / U** profile in both arms: two mutually visible
organisms, two moving prey with yield 0.25 each, the original triangle, and the
two additional octagons.

| Condition | Added-octagon requested cost per new contact episode |
|---|---:|
| K0 | 0 |
| K1 | 1/64 = 0.015625 |

This cost equals four ordinary metabolic transitions and one sixteenth of a
uniform prey yield. It is a fixed engineering choice for a small feasibility
comparison, not a biological calibration or a parameter to optimize.

Retain the exact EXP-003 geometry and reflection, body and capture geometry,
common angular support, 32 contact substeps, collision rollback, prey movement
and eight-transition replenishment, initial reserve 0.75, cap 1, metabolism
1/256, and horizon 1,024. The arena remains 12 by 10. Added octagons retain
circumradius 0.10 L and unreflected centers (3.5, 3.5) and (7.5, 6.5).

Store contact cost as a world-object interaction property with default zero.
Assign it to both added octagons in K1; walls, the original triangle, and
organism-organism contacts remain zero-cost. Do not key a controller response
to object names or kinds. Internal object IDs may identify geometry, episode
state and records within the environment, but must not cross into perception,
memory keys or controller arguments.

All geometry and ordinary visual signals are identical across arms at the
same state. Cost is not triggered by seeing, approaching, or being near an
object. No distant field, visual repulsion, extra food, or survival compensation
is introduced. Keep stationary obstacles stationary. Do not add B visibility,
heterogeneous food, solitary, or three-organism arms in this task.

## Local contact episodes

EXP-003 nearby blocking is insufficient to trigger a debit. Instrument the
actual polygon resolver to identify an **attempted body–object collision**:
a candidate turn/translation substep intersects that object's exact polygon
under the inherited overlap predicate, before static rollback. Use candidates
generated from the actual accepted intermediate poses, not an unrestricted
hypothetical trajectory. Preserve all existing static/pair rollback decisions.
Record whether another static surface or the companion also blocks that substep.

This is a discrete solver contact event; retain the conservative-contact
limitation rather than claiming exact continuous contact or mouth ingestion.
A broad-phase proximity test alone cannot charge energy.

Maintain one latch per organism and cost-bearing object in environment state,
including K0's matching objects for comparable diagnostics:

1. Initially armed. The first qualifying collision starts an episode and
   requests the object's cost once.
2. Further substeps and subsequent contacts while latched request no new cost.
3. Rearm only after an accepted end-of-transition body polygon has minimum
   separation at least 0.10 L from the object polygon. Rearming takes effect
   for the following transition. Use full polygon separation, not center distance.
4. Terminal bodies end an episode as death, not successful disengagement.

An organism can start at most one episode per object per transition. Simultaneous
new episodes with different objects contribute additive requested cost;
repeated contact with one object does not multiply it. Compute each organism's
events symmetrically. Persist latches in checkpoints. Episode state never enters
the organism.

Record episode start, qualifying substeps, release, duration, simultaneous
blockers and death/horizon censoring. The 0.10 L release distance is an
engineering hysteresis choice, fixed before execution.

## Transition order and energy ledger

Retain activation, observation, action proposal, motion resolution and prey
capture/allocation order. Determine contact episodes during motion resolution.
For each organism active at transition start, let E be prior reserve, m the
ordinary metabolic request, C the sum of newly requested contact costs, and F
the allocated food energy:

```text
metabolic_applied = min(E, m)
contact_applied = min(E - metabolic_applied, C)
after_debit = max(0, E - m - C)
E_next = min(1, after_debit + F)
food_absorbed = E_next - after_debit
```

Apply the unchanged consequence/memory update once with the final E_next.
Feed it no cause, ID, location or special aversion reward. Food and contact in
one transition may offset each other; preserve that net-energy credit behavior.
Terminal status is evaluated after the complete transition, as in the inherited
runtime. Do not introduce mid-transition death or charge inactive bodies.

Record requested and applied metabolism/contact cost separately, offered and
absorbed food, cap loss, net reserve change and event IDs. Validate per transition
and per life:

`E_next - E = food_absorbed - metabolic_applied - contact_applied`.

When clipping prevents collection of all simultaneous requested contact costs,
retain per-object requests and the aggregate applied debit; do not invent a
per-object applied attribution. Ordinary metabolic rate stays unchanged.

The historical guarantee that all organisms remain alive through transition
128 no longer follows when contact costs are enabled. Report actual early
coverage and retain terminal zero tails for reserve; do not force that invariant
or treat an early exhaustion as an execution failure.

## Cohort and execution

Use **32 fresh paired bundles: 64 worlds, 128 lives**. This is a practical,
fixed exploratory workload, not a formal power or precision calculation.

Root seed: `202610170404`. Use disjoint domains
`v04/exp004/evaluation`, `v04/exp004/engineering`, and
`v04/exp004/analysis`. Reuse the existing initial-pose sampling, reflection,
role randomization, prey phases and motion signs. Both arms of a bundle use
identical starting states and RNG seed values, but fresh instances of all states
and generators. Preserve exact integer seeds and worker/order independence.

Use two separate 128-transition engineering bundles plus deterministic contact
fixtures. Do not choose cost, geometry, release distance or seeds by observing
favorable behavior. Before evaluation, commit protocol, configuration, complete
manifest, analysis definitions and executable snapshot, then seal the actual
committed inputs once. Include the adapter and every imported runtime dependency
in the source identity.

Run all 32 bundles regardless of contacts, mortality or effect direction.
Use atomic resumable checkpoints; validate identity, hashes, latches and records
before reuse. Validation/analysis/rendering must not simulate missing worlds.
Keep the committed execution record at the results commit; never reseal old runs.
Actual engineering defects may be repaired prospectively before collection;
post-collection defects must be disclosed and evidence preserved, not silently
rewritten. No adaptive extension or follow-on variant is authorized here.

## Analysis: a small, interpretable report

Keep restricted reserve as the principal total-effect endpoint:

`R = sum(E_post[1..1024])/1024`, with zero after terminal exhaustion.  
`M_i(K) = mean(R of the two organisms in case i, arm K)`.  
`D_i = M_i(K1) - M_i(K0)`.

Report mean D and a nominal paired-bundle 95% percentile bootstrap interval:
20,000 resamples, seed `2026101704994`, NumPy linear quantiles. Resample whole
bundles, not organisms or transitions. Report achieved half-width without a
target-triggered extension.

This contrast includes the direct energetic debit and all downstream effects.
A lower reserve does not establish failed learning; a higher reserve does not
establish food recognition. Do not subtract accumulated debit and call the
remainder a counterfactual no-cost trajectory.

For every individual retain reserve, terminal time, survival, captures and first
capture by source, offered/absorbed food, cap loss, requested/applied contact
cost, and complete energy/feeding histories. Report zero/one/two survivors per
world and retain no-contact and no-capture lives.

For behavior, report new contact episodes and repeated episodes per object,
episode duration and release, and both episode-start and capture rates per
100 active transitions in fixed 1..128 and full-horizon windows. Show raw counts and active exposure for every
case; compute rates within each case before equal-case summaries. Death is
never successful release. Fewer contacts can result from earlier death or slower
movement and must not be labeled avoidance by count alone.

For each episode classify the first 32 subsequent transitions as released,
died before release, still active/unreleased at 32, or horizon-censored with
fewer than 32 observations. Report these descriptive counts with their actual
denominators, plus event timelines and ordinary/issued modes, authority,
memory scores/retrievals where available, and realized movement. These
conditional encounter summaries are not causal learning estimates.

No new inference suite, graph analysis, biological validation, or long-term
food-recognition claim is required. If the response is unchanged, exposure is
insufficient, or the current arbitration prevents disengagement, report that
as the result and identify one next development option without implementing it.

## Focused verification and deliverables

Before evaluation verify:

- K0 exactly reproduces EXP-003 C/O2/U actions, poses, controller states, feeding,
  energy, RNG progression and terminal timing on the same engineering cases.
  Extra observer/episode fields may differ.
- Actual per-object collision attribution: turn/translation contacts,
  near misses, wall-only/pair-only blocking, simultaneous blockers, and symmetry.
  No remote or visibility-only charge.
- One debit for persistent contact; release/re-entry permits another; multiple
  objects, clipping, simultaneous feeding and terminal tails balance correctly.
- Controller boundary: no event/object metadata reaches its inputs; the existing
  net-energy memory update occurs once. Zero-cost diagnostics are behavior-neutral.
- Checkpoint reuse preserves episode state and results; serial/worker ordering,
  bundle pairing and analysis arithmetic are correct.

Run applicable existing v0.4 tests and targeted adapter tests. Fix concrete
defects without altering historical scientific inputs or weakening checks.
Avoid broad additional testing unrelated to a remaining risk.

Deliver protocol/configuration/manifest, provenance and execution record,
compressed complete traces, machine-readable case/individual results, an English
report, reproducibility commands and measured runtime/storage. Preserve body
geometry, actions, movement, food/contact events and costs so later analysis
does not require rerunning organisms.

Deliver an all-case overview and synchronized K0/K1 animation with play/pause,
time slider, speed and case selection. Show actual bodies and obstacles,
trajectory trails, prey/captures, each organism's reserve, contact-episode markers,
requested/applied cost and action authority. Distinguish world configuration and
observer labels from organism inputs. Respect diagnostic coverage.

Choose detailed cases by D then case ID at zero-based ranks 0, 16, 31. Show both
arms throughout the horizon and label selection; any extra example is post hoc.
Verify playback/navigation in a browser when available, and report any unavailable
visual QA honestly. Usable animation is part of completion.

Update the dated canonical record with actual findings, limitations and links.
Commit only scoped work and push normally to main. Report actual SHAs, cohort
counts, tests, total reserve effect, contact/feeding observations, playback links,
and exact resume commands. Completion means an auditable implementation and
bounded comparison, not a required improvement or closure of v0.4/EXP-003 analysis.
