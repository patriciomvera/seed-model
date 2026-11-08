# EXP-007B — Does seeing the other larva change the next turn?

Part B of EXP-007. Prospective local protocol, 2026-11-08. Authority:
docs/v0_4/EXP_007B_PEER_VISIBILITY_CODEX_HANDOFF.md at 9b2556a. Work directly
on main in C:\seed-world-model, preserving unrelated changes and completed
EXP-007. All simulation, engineering, validation, analysis and playback are local
Windows operations. GitHub is source control only.

## Inheritance and world

Read-only EXP-007 sources are fixed at ec62185f7255053150fd2864333431e5bb9cec9a.
Verify its existing seal, config and manifest and preserve all original raw and
artifact bytes. Never prepare, reseal, replace or append to its records. All new
code, tests, protocol, records and playback live in the sibling directory
v0_4/experiments/exp_007b_peer_visibility, outside EXP-007's source-hash traversal.

Use the actual retained Part A CandidateController L/L and D/D, original
choose_action/complete, original forward-moving recovery and 10-degree hunting
alignment. D disables associative acquisition/retrieval only. Preserve all motor,
body/mouth, memory, orientation, place-memory, exploration, energy and solver
settings. No Part B recovery pivot, new cue, social label, penalty or tuning.

Construct the inherited world and remove all three static polygons and their
interaction properties before sensing, movement, charges and drawing. The arena
and boundary walls remain, as does original neutral-peer sensing and pair
collision/rollback with 32 substeps. The original static metadata in config is
retained solely as inherited provenance; runtime world.objects and interaction
properties are empty. No replacement obstacle or peer-contact charge is added.

The two moving prey are the exact inherited objects, including centers, radii,
speed, phases, directions, reflection, colors, geometry, yield .25 and allocator.
Their positions match the original clock for every equal transition time. Actual
new catches determine availability: a capture at t leaves a source unavailable
at t+1 through t+8, returning at t+9. Do not force historical capture times.
Keep reserve .75/cap 1, metabolism 1/256, unique uniform simultaneous allocation
and no tie RNG draw without a tie. Dead bodies disappear from senses/physics;
individual zero-reserve tails remain through the fixed horizon.

## Fixed assignments and streams

Use every original case 000 through 015 unchanged: eight red-food/eight green-food,
counterbalanced role sides, original poses/headings, reflection, prey phases,
private seeds and allocation seeds. One visible physical base per arm per case:
32 worlds, 64 lives, horizon 1,024; two local CPU workers. These are new
obstacle-free lives on reused cases, not historical replays or an independent
replication. No extra cohort, mixed dyads, sweep or optional stopping.

Evaluation intentionally reuses the 83 original evaluation component assignments.
Engineering uses two cases from v04/exp007b/engineering, with separate mapping,
role-assignment, initial/reflection, prey, controller1/controller2 and allocation
components; horizon 128. New engineering and analysis streams must be disjoint
from all original streams and evaluation assignments. Actual constructor RNG
states and L/D births are checked. Counterfactuals use independent exact clones
of the base RNG state, never new branch seeds.

Analysis uses v04/exp007b/analysis and bootstrap_seed 202611080709, with the
inherited SHA256 seed derivation and unchanged root_seed 202611080707. Freeze
20,000 whole-case draws, eight cases with replacement within each mapping, using
the committed deterministic generator and seed. Save the actual draw indices
and canonical digest with results. No other stochastic analysis.

## Encounter definition before observing consequences

For each living focal role, a visibility onset is the first visible-peer surface
transition after at least one transition with zero peer surface bins. The birth
predecessor is treated as invisible, including a peer visible at birth. Visibility
comes from actual first-surface provenance. Update the previous-visible flag on
every base transition, including onsets that fail the encounter filters.

A qualifying onset requires both bodies alive at transition start and not already
in body contact at that start. Operational start contact is minimum full-polygon
separation <= 1e-8 inherited world-length units, including overlap/touch. This is
geometric contact, not proximity, a predicted collision or a future-step filter.
Record raw onsets, geometric separation, filters and all qualifications for both
roles on every transition. Do not exclude an onset because a collision, override,
death or failed rotation occurs next. Cases and roles with no qualifying onset
remain in the report with a missing fraction, never zero visual effect.

## Exact one-step intervention

Save full pre-decision world/controller state, both private RNGs, allocation RNG
and environment. Capture the actual simultaneous proposals. For every qualifying
focal role, restore independent copies and execute one inherited transition in:

1. Visible: actual scene and controller, reproducing the actual step exactly.
2. Hidden: re-render with the peer removed only from the focal sensor. Re-render
   geometry completely, revealing surfaces it occluded rather than blanking rays.

Hold both physical bodies, pre-step positions, food, private state and peer action
fixed. The peer receives its ordinary visible scene and its actual proposal;
verify equality before forcing that proposal. Physical resolution can change the
peer's resulting movement because of the focal response. Each branch receives
identical starting RNG states; scene-dependent draw consumption may then differ.
Allocation and any energy consequences use cloned RNGs and are discarded.

In L, also run visible and hidden zero-value rescores. Run the actual query and
preserve its queried memory, retention metadata and retrieval flag. Recompute the
same eligible choice with value zero, approach probability .75 and the same draw;
keep ordinary arbitration, recovery and return overrides. Do not wipe memory or
change the base controller. Branch completion uses retained ordinary acquisition
and is discarded. No zero-value independent life is ever run. D is the matched
baseline; no additional D variant is needed.

Verify a visible clone's complete row, post-state, environment, private RNGs and
allocation RNG against the actual step. Check the unaltered base snapshot after
branching. Only that visible base advances; branches stop after exactly one step.

## Frozen analysis

Primary per arm: sum of qualifying onsets with an absolute wrapped visible-minus-
hidden issued steering difference > 1e-6 rad, divided by qualifying onsets.
Report numerator/denominator per case/arm and role, qualifying cases/16 and roles/32,
every empty assignment, and pooled fraction. Also report equal-weight mean of
nonempty case fractions as descriptive, explicitly conditional on exposure.
L/D may encounter different scenes; their raw rate difference does not isolate
learning. Survival and capture outcomes describe lives and are not this test.

Nominal 95% percentile intervals resample whole cases in the fixed mapping strata.
For each draw aggregate changed counts divided by onset counts. Undefined sampled
denominators remain missing; report number of defined draws. Reuse draws across
readouts. No onset-level pseudo-replication, significance gate or generalization.

Observer peer bearing is wrapped atan2(peer center minus focal center) minus focal
pre-step heading. Compare absolute residual bearing after each issued turn:
abs(wrap(bearing-visible_turn)) minus abs(wrap(bearing-hidden_turn)). Below -1e-6
means visibility steered more toward; above +1e-6 more away; otherwise equal.
This uses the stationary pre-step bearing, not future peer movement. Separately
report both actual body rotations, body-rotated flags, wrapped difference,
recovery/return authorities, verified wall interference and same-step peer contact.

Food masking is at least one aligned binocular output bin where the actual peer
wins the visible first surface and a prey wins the hidden first surface. Save
visible/hidden total food bins and newly revealed food bins. Report primary counts
and fractions separately with/without masking; re-rendering is observer analysis,
never a new controller channel.

For L, report visibility effects at zero value separately from retrieved-value
effects within each visible/hidden scene. Retrieval effects compare original
versus zero-value issued steering among eligible choices, retaining denominator,
counts and overrides. Save every event's full snapshot, sensor provenance,
branches, actions, physical results and measurements. A neutral peer supplies no
signed hue key by itself; removing costly obstacles removes that adverse source.

Report all 64 individual captures, absorbed energy, reserve, capture-free gaps,
late feeding, exhaustion/survival and ledgers, plus 0/1/2 survivors per dyad.
No comparison to original EXP-007 as if it were an independent matched replication.
An immediate visual steering effect cannot establish recognition, intentional
pursuit, biting, or their absence in other conditions. No migration claim.

## Engineering, freeze, checkpoints and playback

Before collection require local full applicable regression and focused fixtures:
no static surfaces/collisions/charges; walls and pair rollback remain; exact prey
clock and own-capture replenishment; real focal-only occlusion reveal; both roles
and L/D on disjoint engineering cases; visible-clone identity; exact snapshot/RNG
cloning; held peer action; neutral-value same-draw rescoring without memory wipe;
recovery overrides; wrapped steering versus realized rotation; no future-contact
onset filtering; no-encounter missingness; base instrumentation-off parity; exact
inherited adapter parity on the obstacle-free engineering world; corruption
rejection. Fix any defect before freezing; no evaluation trajectories for design.

Commit protocol, config, source/tests/analysis/playback, manifests, actual stream
audit, checks and prepared identity on main before any evaluation outcome. Seal
independently against committed bytes, then collect. Verify source/config/manifest/
runtime and inherited identities on each resume, analysis and rendering. Atomic
complete gzip envelopes carry assignment and canonical record hashes. Invalid
evidence raises an error and is preserved; missing worlds restart at their fixed
assignments. Successful full validation is memoized only within the current
process by complete record/config/case/arm hashes, with envelope integrity always
checked. Reconstruct every encounter snapshot and one-step comparison, as well
as full inherited passive physical/resource/energy/memory validation.

All-case synchronized playback starts at 008 for illustration, never promising
an encounter there. Default: common snapshot followed by visible/hidden one-step
results for the selected arm and focal onset, both larvae in both panels. Indicate
food occlusion, role, individual energies/captures, authorities and physical
flags. A case with no onset displays an explicit no-comparison message and birth
snapshot. Allow L/D and encounter selection and an L zero-value toggle. A separate
full-life mode shows actual L/L versus D/D base lives. Trails default off and are
full-life only. Never animate a branch beyond one step or draw removed obstacles.

Run generated JavaScript/data/control/canvas checks on every case/arm/onset at
snapshot/result, L zero-value views, and every base life at 0/1/128/1024. Inspect
drawing-command PNGs for engineering cases and final 008, both mappings and empty
cases if present. These are isolated DOM/canvas checks, not native-browser layout,
accessibility or trusted-input QA; disclose the limit. No outcome-selected cohort.

Push scoped commits normally to origin/main. Keep large checkpoints and playback
local with hash manifests. Return freeze/results commits, counts, findings,
limitations and exact Windows report/playback paths and PowerShell open/resume
commands. Historical EXP-007 files and unrelated edits stay untouched.

```powershell
Set-Location 'C:\seed-world-model'
python -m v0_4.experiments.exp_007b_peer_visibility.run --smoke
python -m v0_4.experiments.exp_007b_peer_visibility.run --prepare
# Commit prospective freeze on main, then:
python -m v0_4.experiments.exp_007b_peer_visibility.run --seal
python -m v0_4.experiments.exp_007b_peer_visibility.run --evaluate --workers 2
python -m v0_4.experiments.exp_007b_peer_visibility.run --validate --analyze --render
```
