# Codex handoff — EXP-003 food value and inert obstacles

Date: 2026-10-12 (America/Santiago).
Status: implementation and execution brief; this handoff has not executed the experiment.
Reviewed baseline: `04af717b56a48cabaa50c71b494841e7158de5f6`.

## Objective and authority

Implement, prospectively freeze, run, analyze and render the next shared-world
experiment. Keep the existing organism unchanged. Compare three food-energy
assignments, with and without two additional stationary obstacles, in B and C.
Complete the work directly on `main`, commit scoped changes and push normally.
This task includes execution and usable results, not implementation alone.

This is a prospectively specified exploratory comparison motivated by inspected
EXP-002 results and subsequent observations. It is not a retroactive extension
of that formal evaluation. This handoff resolves the open planning choices in
[the canonical design, section 15](README.md).

Read applicable `AGENTS.md` instructions and write project content in English.
Reconcile current `origin/main` safely before work. Do not create a review
branch, force-push, reset, broadly stage, or stash unrelated local work.
Preserve the author's v0.3 modifications and all historical experiments.
Proceed through routine engineering choices without repeated confirmations.

## Sources and strict continuity

Read the canonical design and section 15, V04-OBS-001, V04-OBS-002, and:
- `v0_4/experiments/exp_002_shared_world_evaluation/`: protocol, configuration,
  runner, validation, analysis, renderer, source hashes and execution record.
- `v0_4/experiments/exp_001_shared_world_pilot/corrected/`: the reused scene,
  sampling, life and checkpoint implementation.
- `v0_4/seed_model/controller.py`, `world.py`, `embodiment.py`, and the
  inherited modules under `v0_4/reference/`.
- `v0_3/experiments/exp_004_s0_food_value_response/PROTOCOL.md` and its report.
- `docs/v0_4/exploratory_feeding_graphs/README.md` for event/graph semantics.

Use a new directory:
`v0_4/experiments/exp_003_food_value_obstacles/`.

Keep all existing reference modules, controller, perception, embodiment,
world transition code, historical runners, configurations and sealed records
byte-for-byte unchanged. The current world already accepts inert polygons and
per-prey yields. Put the new scene builder, orchestration and observer analysis
in the new experiment; reuse existing primitives without global monkeypatches
or an alternate simplified controller. Include all imported dependencies in
the new execution identity.

In particular, `v0_4/seed_model/shared_world.py` belongs to the original
simplified pilot and is not the corrected runtime to use. Do not add DINOv2,
a learned latent predictor, a social rule, a food-value lookup in the controller,
new sensory labels, memory changes, or a third organism.

## Conditions and exact environment

Each independent bundle contains 12 worlds and 24 organism lives:

| Factor | Levels |
|---|---|
| Companion visibility | B: absent from the ordinary visual scene; C: present |
| Added obstacles | O0: inherited arena; O2: arena plus two inert obstacles |
| Food yield, resource 0 / resource 1 | U: 0.25 / 0.25; H0: 0.4375 / 0.0625; H1: 0.0625 / 0.4375 |

All worlds contain two independent organisms, the original inert triangle and
the two moving prey. B retains body contact and shared depletion. Obstacles are
visible and physical in both B and C. H0/H1 swap yields between matched worlds,
not during a life. Keep prey appearance, movement and capture geometry identical
across yield assignments; the organism learns only through its existing inputs
and bodily consequences.

Retain the EXP-002 configuration otherwise: 12 by 10 arena, horizon 1,024,
initial energy 0.75, cap 1, metabolism 1/256, prey orbit radius 0.75 and speed
0.05, and eight fully unavailable replenishment transitions after capture.
Keep morphology, common angular support, conservative contact resolution,
private states/RNGs, allocation semantics and terminal-body removal unchanged.

For O2, add two identical regular octagons, circumradius `0.10 L`, centered
at `(3.5, 3.5)` and `(7.5, 6.5)` in the unreflected arena, with `L = 1`.
Vertices are `center + 0.10 * (cos(k*pi/4), sin(k*pi/4))`, k=0..7.
Reflect their full geometry with the existing case reflection, just as the
triangle and prey geometry are reflected. Preserve stable observer-only IDs.
Use those exact polygons for sensing, collision and rendering. These are solid
world objects, never prey: no yield, consumption, replenishment or disappearance.

These small obstacles are an engineering choice for this new task, not a
biological calibration or a choice selected from observed trajectories. Check
world bounds, initial-body validity, obstacle/triangle separation, full prey-orbit
clearance including prey extent, traversable space for the body and ordinary
sensor detection in synthetic probe scenes before evaluation. Do not change
size or position to obtain an interesting behavioral response. If a genuine
geometry or runtime defect blocks execution, document it and any necessary
prospective correction before running evaluation seeds.

The nominal sum of prey yields is 0.5 in every food condition. This fixes neither
total delivered food nor absorbed energy: capture-dependent replenishment and
reserve capping remain part of the dynamics. No resources are added to offset
competition or an unfavorable outcome. No solitary arm is added here; historical
solitary results are context, not matched controls for these new worlds.

## Cohort, pairing and stopping rule

Use **64 fresh independent bundles: 768 worlds and 1,536 organism lives**.
This is a fixed exploratory cohort chosen here for case coverage and a bounded
execution workload. It is not derived from the old C-minus-B pilot variance,
not a power calculation for obstacle discrimination, and not a promise of a
0.05 interval half-width. Report achieved uncertainty.

Use root seed `202610120403` and disjoint domains
`v04/exp003/evaluation`, `v04/exp003/engineering` and
`v04/exp003/analysis`. Retain the existing manifest's random start sampling,
reflection, randomized role assignment, prey phases and motion signs.
Within a bundle all 12 worlds start with the same poses, resource phases,
private controller seed values and allocation seed value, but each world has
fresh state and independent generator instances. World order and worker
scheduling must not affect results. Preserve 64-bit seeds without lossy casts.

Use two separate engineering bundles for a 128-transition smoke across all
12 cells, plus focused deterministic geometry fixtures. Exclude them from
evaluation. Commit the protocol, configuration, complete evaluation manifest,
analysis definitions and executable snapshot before any evaluation run.
Seal once against the actual committed executable. Retain that seal at the
results commit; never reseal or relabel historical evidence.

Complete the fixed cohort regardless of survival, effect direction, uncertainty
or whether organisms encounter the obstacles. Do not extend it after inspecting
results. Resume valid completed worlds using compatible atomic checkpoints;
reject corrupt or mismatched ones. Validation, analysis and rendering must not
silently simulate missing worlds. If a run is interrupted, resume; if genuinely
blocked, report completed and missing cells and preserve the evidence.

## Reserve analysis and individual outcomes

For each organism, compute `R = sum(E_post[1..1024]) / 1024`, with zeros after
terminal exhaustion. Let `M_i(v,o,f)` be the mean of the two R values for case
i, visibility v, obstacle setting o and food assignment f.

The principal planned reserve contrast is heterogeneous versus uniform food:

`H_i(v,o) = (M_i(v,o,H0) + M_i(v,o,H1))/2 - M_i(v,o,U)`

`D_i = mean(H_i(v,o) over the four B/C by O0/O2 contexts)`.

Report the mean D, and all four H contrasts separately so an average cannot
hide differences between contexts. Also report H0 and H1 separately, O2-minus-O0
within visibility/food cells, and C-minus-B within obstacle/food cells. These
secondary comparisons describe environmental and total-visibility effects;
they do not isolate reciprocal responsiveness or learned recognition.

Use 20,000 whole-bundle bootstrap draws, with the same index draws across paired
contrasts, analysis seed `2026101204993`, the inherited SHA-256 domain/seed
derivation, and NumPy linear 2.5/97.5 percentile quantiles. Report nominal 95%
intervals and achieved half-widths; these are not simultaneous guarantees.
Do not resample organisms, frames or captures as independent cases. Missing
cells must be disclosed and cannot be replaced with terminal zero tails.

Report every individual's R, terminal transition, survivor status, final energy,
captures and first capture by source, offered/absorbed energy and cap loss.
Report within-pair absolute reserve gap `abs(R1-R2)`, feeding shares, and
zero/one/two survivor counts. Keep no-capture cases: undefined shares are null
with explicit counts, not fabricated zero preferences. Absorbed energy is an
organism/transition quantity; do not invent source-specific absorbed credit
when simultaneous captures make its attribution ambiguous.

Include the fixed early 1..128 window for food allocation and behavior, alongside
full-horizon outcomes. Check all organisms remain alive with energy at least
0.25 at 128 under the unchanged rules. Longer behavioral summaries must identify
living-organism or jointly-alive exposure and their denominators. Use equal case
weights rather than silently pooling more frames from long-lived organisms.

## Passive obstacle and food diagnostics

Retain enough observer data to reconstruct world geometry, object availability,
pre-transition sensory scenes, poses, actions, movement, contacts and feeding.
Keep geometry/configuration, source identity, events and states linked by hashes.
Existing inputs plus the new scene construction must make those records reusable
for later analyses without rerunning the organisms.

Implement an observer-only object-contribution diagnostic using the unchanged
sensor: compare the ordinary pre-decision depth profiles with profiles from a
copy of that scene with one target object omitted. A target contributes where
`depth_full + 1e-9 < depth_without_target`; count affected bins across both eyes.
Apply the same angular support to all objects, retain all other geometry, and
respect availability, replenishment and terminal-body timing. This measures
object contribution to sensor depths, not a semantic label or exhaustive visual
recognition. Multiple objects can contribute in one frame; mark such scenes
explicitly. No diagnostic may consume controller/allocation randomness or alter
the real scene, decisions, controller state or consequences.

For each contributing object, record relative bearing, distance to its boundary,
ordinary/issued mode and authority, intended forward movement, actual displacement
and actual displacement projected toward the target's pre-transition center.
Keep target motion separate: a prey moving toward the organism is not evidence
that the organism approached it. Use the existing `1e-6 L` movement threshold;
stationary directions remain undefined. Report approach-directed and
retreat-directed actual movement as geometric responses, not inferred goals.
Analyze frames with a single contributing target (prey or added obstacle)
separately from frames with several, with coverage counts. Walls, the original
triangle and the companion may still supply other cues; these are not isolated
object trials. Do not infer an action target from a global mode alone.

Record obstacle-neighborhood visits using center-to-obstacle-boundary distance:
enter at <= `1 L`, leave at >= `1.25 L`; the gap supplies hysteresis.
Mark organisms initially inside separately; they have not made an observed
entry. Re-entry after an observed exit is a repeated visit, not proof of memory.
Count residence, exposure and movement per visit.

Distinguish existing pair-contact rejection flags from static obstruction.
Use intended versus realized movement for blocked-motion diagnostics. Attribute
a rejected movement to a specific obstacle only with a verified passive replay
of the existing collision checks; otherwise report nearby blocked motion without
calling it verified obstacle contact. Keep this limitation visible in views.

Compute the planned object-response summaries in the first 128 transitions.
Provide longer available-life views for the three selected representative cases;
full records remain available for later post-hoc extensions. Define any remaining
event implementation details in the prospective protocol before collection.
Show exposure counts and eligible cases, including insufficient-exposure results.
An empty diagnostic is an outcome, not permission to retune obstacles.

The moving prey and stationary octagons differ in motion, shape, size and contact
consequences. This probes responses to those stimuli and their ecological costs.
It does not establish learned food/non-food recognition or recognition of food
energy. Matched appearance/motion controls and a learning intervention belong
to a later mechanism experiment. Preserve both inherited embodiment limitations.

## Engineering acceptance and delivery

Use focused checks for:
- Byte-for-byte preservation of inherited modules and sealed inputs.
- Exact state/action/event parity for U/O0 B and C versus the EXP-002 runtime
  on the same engineering cases, including RNG progression.
- Instrumentation neutrality with observer diagnostics on/off.
- Correct per-resource yields and swaps, energy accounting/capping, zero tails,
  and obstacles that remain solid and never become food.
- Geometry/reflection, valid bodies, prey clearance, sensor contribution under
  occlusion, visit hysteresis and stationary/moving-target diagnostics.
- Complete 12-cell pairing, counts, checkpoint/resume compatibility, reserve
  arithmetic and whole-bundle bootstrap units.

Run applicable existing v0.4 tests. Fix concrete defects while preserving
historical runtime inputs; do not silently weaken checks to obtain a pass.
Record the complete energy ledger per life and validate every completed record.

Deliver protocol/configuration/manifest, source and execution identity, resumable
compressed records, machine-readable case and individual analysis, and an English
report separating planned results from post-hoc interpretation. Include
zero-capture lives, failed executions, null diagnostics and counterexamples.

Deliver an all-case overview and synchronized playback with selectors for B/C,
U/H0/H1 and O0/O2. Clearly show the original triangle and added obstacles, prey
energy values for the observer, organism trajectories, time, capture events,
reserve, action authority and labeled obstacle diagnostics. Observer labels
must not imply the controller had that information. Avoid overlapping panels.

Select detailed cases by D_i then case ID, at zero-based ranks 0, 32 and 63.
Show matched conditions for those cases; label any additional interesting examples
as post hoc. Verify browser navigation/playback and report any unavailable
browser validation honestly.

Document exact prepare, snapshot/seal, execute/resume, validate, analyze and
render commands from repository root. Measure runtime/storage. Update the
canonical dated record with actual completion and limitations, preserve earlier
decisions and all sealed evidence, then commit scoped artifacts and push normally
to `origin/main`. Report actual SHAs, counts, test results and review links.
Neither a favorable result nor v0.4 closure is a completion requirement.
