# EXP-003 prospective exploratory protocol — 2026-10-12 (America/Santiago)

Authority: `docs/v0_4/FOOD_VALUE_OBSTACLES_CODEX_HANDOFF.md`, origin/main
`5ea416a`. Decisions follow inspected EXP-002/OBS-001/OBS-002 and feeding graphs,
but precede all EXP-003 evaluation seeds. No biological recognition hypothesis
or precision promise is registered. Completion is not v0.4 closure.

## Design and continuity

64 new independent bundles, 12 worlds and 24 lives each: B/C × O0/O2 × U/H0/H1.
Fixed stopping at 768 worlds, 1536 lives, horizon 1024. No optional stopping,
resource compensation, solitary arm, winner assignment, social rule or sweep.
Root 202610120403; domains v04/exp003/evaluation, v04/exp003/engineering,
v04/exp003/analysis. Starts, reflection, role assignment, phases, 64-bit private
seeds and allocation seeds use the unchanged corrected sampling algorithm.
All 12 cells share sampled initial values but own newborn states and generators.

The complete configuration is config.json. The corrected organism, perception,
embodiment and world transition are reused byte-for-byte. Only new scene and
observer code reside here. U yields (.25,.25); H0 (.4375,.0625); H1 (.0625,.4375).
Appearance/motion/capture do not change with yield. No controller sees those IDs
or values. Retain two orbiting prey, arena 12×10, initial .75, cap 1, cost 1/256,
orbit .75, speed .05, delay eight unavailable transitions and the original triangle.
O2 adds solid inert octagons at (3.5,3.5),(7.5,6.5), radius .10L, vertices
center+.10L*(cos(k*pi/4),sin(k*pi/4)), k=0..7, reflecting full vertices with the case.
They never feed, disappear or replenish. Geometry is shared by sensor/contact/views.

## Reserve and feeding summaries

R=sum(post energy 1..1024)/1024 with terminal zero tails. M is the pair mean.
H(v,o)=(M(v,o,H0)+M(v,o,H1))/2-M(v,o,U); principal D is the equal average of
the four H contexts. Report D and every H; H0-minus-U and H1-minus-U separately,
O2-minus-O0 for each visibility/food and C-minus-B for each obstacle/food.
20,000 whole-bundle index draws, reused for all paired contrasts; seed 2026101204993,
SHA-256 domain/seed first16 hex → NumPy default_rng; linear 2.5/97.5 percentiles.
Report achieved half-widths. Nominal intervals are not simultaneous guarantees;
an interval spanning zero is unresolved, not equivalence. Cases are the independent
units; do not bootstrap organisms, frames or captures.
For single/multiple-target response summaries, eligible opportunities are restricted
to scenes with respectively one or more than one contributing target; the all-scenes
summary retains zero-contribution scenes. Report each restriction's denominator.

Every individual's reserve, death, survival, final energy, captures and first
capture by recurring source, offered/absorbed energy, cap loss and energy ledger
are retained. Source IDs denote renewable slots, not unique prey individuals.
Window source counts and feeding shares use early 1..128 and full 1..1024.
Pair organism shares divide each organism's capture count by the pair total;
source shares divide by the organism total. No captures gives null, never zero
preference. Pair absolute R gap and zero/one/two survivors remain explicit.
Absorption is credited only to an organism/transition, never artificially to a
source during simultaneous captures. Full records preserve simultaneous events.
Validate alive reserve >=.25 at 128 for every life. Longer responses describe
pre-transition available-life exposure, not full-horizon behavioral proximity.

## Passive observer definitions, fixed before collection

For every active organism in early transitions 1..128, build the actual scene
after due prey activation, before the decision. Use the unchanged sensor on the
full scene and on a copy omitting exactly one available prey or added octagon.
Count bins with full+1e-9<omitted, retaining every other surface and common angular
support. Retain zero-contribution targets; unavailable prey are not eligible.
Single versus multiple contributing targets refers only to these four target
objects; walls, original triangle and companion can still provide cues.

For each eligible target record boundary distance, relative center bearing,
pre-transition center and target displacement, ordinary and issued mode, authority,
energy-dependent intended forward distance, realized norm and projection onto
the vector from the pre-transition body center to the target's pre-transition
center. Direction is stationary/null if norm<=1e-6L; a zero target-center vector
also gives null. Positive/negative projections beyond 1e-6L are approach-directed/
retreat-directed movement; smaller values are tangential, not inferred intentions.
Target movement never enters the organism displacement numerator. Ordinary mode
under recovery/return is reconstructed with copied private RNG and immutable own
state; the live streams are never advanced by diagnostics.

Blocked movement means intended forward>1e-6L and realized norm<max(1e-6L,.10
intended), matching the inherited recovery-scale convention. Nearby blocked
motion additionally requires target boundary distance<=1L. Pair rejection remains
separate. No passive collision replay is performed, so verified obstacle contact
is explicitly null; nearby blocking must not be called verified object contact.

Visit hysteresis uses post-transition center-to-boundary distance: enter<=1L,
exit>=1.25L. Mark initially inside at t=0 separately. Re-entry after exit counts
as repeated, not memory evidence. Active visits count post-transition residence
timestamps; that transition's pre-decision exposure and realized movement are
assigned to the active visit. Exit timestamps are excluded from residence;
terminal-ending and window-ending visits are censored. Early summaries stop at
128; full available-life diagnostics/visits are reconstructed passively for only
the three declared representatives using recorded states, without executing
controller decisions or world transitions again. Geometry/availability/terminal
timing and recorded ordinary modes suffice. Those longer views are supplementary.

Summaries report per-case target-contribution fractions among eligible object
opportunities, exposed bins/frames, moving-direction denominators, projected
movement, approach/retreat/stationary rates, single/multiple-target scenes, visits
and nearby-blocked counts. Give cases equal weight; null case responses report
explicit contributing/missing counts. Multiple target events in a timestamp are
object observations, not independent experiments. No later graph permutation or
learning claim is part of this comparison.

## Checks, snapshot, resumability and views

Before evaluation, geometry fixtures verify full reflected octagons, bounds,
triangle separation, full orbit clearance including prey radius, valid bodies,
traversable routes and genuine sensor contribution under occlusion. Do not tune
placement. Two separate engineering bundles run every cell for 128 transitions,
excluding evaluation. Verify U/O0 B/C exact trace/state/RNG parity and diagnostic
on/off neutrality. Check yields/capping/zero tails, stationary/target motion,
hysteresis, 12-cell pairing, reserve arithmetic, whole-case resampling and resume.
Run applicable v0.4 tests. Historical bytes and seals remain untouched.

Prepare manifest/source hashes and commit this protocol plus executable before
evaluation, then seal once to that commit. Identity covers all imported source
dependencies and Python/NumPy/SciPy versions. Atomic completed-world gzip includes
integrity, geometry hash and cell/config/executable identity. Analysis/validation/
rendering reject missing/incompatible records and never launch missing worlds.
Stream bundles to bound analysis memory. Do not reseal at results commits.

Rank D then case ID: detailed ranks 0,32,63. All-case overview and synchronized
playback have B/C, O0/O2, U/H0/H1 selectors, prey values clearly observer-only,
exact inert polygons, reserve/feed/pair-contact/authority and labeled diagnostics.
Detailed pages include full passive object/visit views; ordinary pages include
the planned early diagnostics and mark later missing diagnostics visibly.
Additional interesting examples are post hoc if selected. Both angular support
broadening and conservative polygon rollback remain limitations; prey and octagons
differ in motion/shape/size/contact, not a controlled learned-recognition test.

## Exact workflow from repository root

```powershell
python v0_4/experiments/exp_003_food_value_obstacles/run.py --smoke
python -m pytest v0_4/tests -q --basetemp=C:/seed-world-model/v0_4/.test-tmp-exp003-01
python v0_4/experiments/exp_003_food_value_obstacles/run.py --prepare
# Commit scoped protocol, runtime and prepared inputs, then:
python v0_4/experiments/exp_003_food_value_obstacles/run.py --seal
python v0_4/experiments/exp_003_food_value_obstacles/run.py --evaluate --workers 4
python v0_4/experiments/exp_003_food_value_obstacles/run.py --validate
python v0_4/experiments/exp_003_food_value_obstacles/run.py --analyze --render
```

Retain the seal and compatible checkpoints on interruption. --max-worlds N bounds
new cell writes during a session, not scientific stopping. At results commits
skip preparation/sealing; --evaluate reuses complete cells. Record actual counts,
test outcomes, runtime/storage, failed cells, exposure shortfalls and limitations.
