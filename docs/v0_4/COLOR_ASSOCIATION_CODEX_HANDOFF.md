# Codex handoff — EXP-005 visual color association with retained contact cost

Date: 2026-10-17 (America/Santiago).  
Status: prospective implementation and execution brief; this addition runs no experiment.  
Reviewed baseline: `bcf61d5e3e2de6c8204ede5475e4be64dd637599`.

## Objective and authority

Implement, freeze, run, analyze and animate one bounded exploratory comparison:
**does access to a local chromatic cue improve experience-dependent food/obstacle
discrimination when the EXP-004 obstacle contact cost remains present?**

The author selected color as a low-cost extension, with the environment owning
appearance and the organism acquiring associations from bodily consequences.
No color has an installed attractive or aversive meaning. This is an artificial
visual cue experiment, not a calibrated model of zebrafish color vision.

Work directly on `main`, preserve unrelated local work, commit scoped changes
and push normally to `origin/main`. Read `AGENTS.md` and write project content
in English. Do not create a review branch, force-push, reset, or broadly stage
or stash. Routine implementation choices do not require repeated confirmation.

Create `v0_4/experiments/exp_005_color_association/` and focused v0.4 tests.
Read the [EXP-004 protocol][exp004], [feeding scope][scope], and
[OBS-003 pair-blocking observation][obs003]. Preserve every historical source,
configuration, seal, checkpoint and result byte-for-byte. The archived simplified
`shared_world.py` is not the runtime to extend.

This experiment explicitly changes the available visual representation and
memory key. It must not be described as an environment-only intervention or an
entirely unchanged organism. Use experiment-local, versioned extensions to the
actual inherited sensor/controller interfaces. Preserve the existing instinct,
update rule, action repertoire, recovery, orientation and food-place arbitration.
Do not substitute a simplified controller or monkeypatch historical modules.

## Fixed world and bodily consequences

Retain the complete EXP-004 **K1 / C / O2 / U** profile in every arm: two mutually
visible organisms; two moving prey with yield .25; original triangle and two
octagons; 12 by 10 arena; identical reflection, initial-state sampling and prey
motion; reserve .75, cap 1, metabolism 1/256, horizon 1,024. Retain all body,
mouth, angular-support, contact-substep and conservative collision settings.

Each new added-octagon contact episode requests **1/64 reserve**, once per latch,
with the existing .10 L polygon-separation release threshold. Walls, the original
triangle and organism-organism contacts retain zero cost. The inherited energy
ledger, clipping, capture/allocation, eight-transition prey replenishment and
transition order are unchanged. Do not add resource compensation or modify
pair collision to eliminate the observed impasse.

Add a numeric surface reflectance property to the environment: RGB values in
[0,1]. Use ideal red `(1,0,0)`, green `(0,1,0)`, and neutral gray `(1/3,1/3,1/3)`.
These have equal channel sum in this simplified sensor, not a claim of equal
biological luminance. Both prey share one hue; all three inert polygons share
the other. Walls and both organism bodies are neutral gray. The triangle's
color does not change its zero cost. No hue changes during a life.

Counterbalance two mappings across the 32 bundles: 16 food-green/obstacles-red,
16 food-red/obstacles-green. Shuffle the balanced mapping list with a separate
manifest RNG domain before execution, independent of pose/role/reflection draws.
Every arm of a bundle uses the same mapping. This is not a doubling of cases.

Color is a deliberately predictive experimental cue. It is available only via
local sensing, and its consequence is learned rather than supplied as a category
label. This distinction does not establish generalization to arbitrary colors,
textures, natural lighting or previously unseen object classes.

## Sensory and memory contract

Extend the actual binocular sampler with chromatic values accompanying its
distance samples. Preserve the historical distance calculation exactly:
77 bins per eye, nine angular subrays and the same adjacent-bin support.
The color must belong to the visible first surface that supplied the winning
depth. Carry its provenance internally through the subray and support minima;
never read the color of an occluded object or sample the segment center from a
global object lookup. Resolve equal-depth ties deterministically by geometric
sample/segment order, never by color or semantic kind. No hit has neutral color.

Return a local red-green contrast `c=(R-G)/(R+G+B)` (zero for a zero denominator).
Only binocular distances and these contrasts cross the sensory boundary.
Object IDs, types, energy yields, contact properties and other-agent state do not.
Environment/observer provenance may record which surfaces generated samples.
Keep that diagnostic mapping outside the organism.

Use the same stable bearing sort as `merged_horizon` to align contrasts with
the distance segments. For each existing compact candidate, take the median
contrast over its inclusive segment indices. Quantize it to three symmetric
bins: -1 if below -1/3, +1 if above +1/3, otherwise 0. This operates on local
sensory samples, including mixed or neutral segments, not object identities.
Do not make color create a candidate or change the ROM approach/avoid decision.

Define a new local representation, `candidate_local_chroma_v1`: the inherited
six-field `candidate_local_v1` key plus this chromatic bin. Record and validate
the representation at state/checkpoint boundaries; never reuse historical
memory under a new key interpretation. In the color-ablated arm replace every
contrast with zero before it reaches the controller, including diagnostic
queries that might otherwise feed back.

Keep capacity 16, learning rate .5, credit horizon 3, trace decay .5 and retention
12, and retain all existing geometric quantization. Entries start absent with
neutral score. Keep the exact post-transition net-reserve update, including
metabolism, contact debit and absorbed food, once per completed transition.
No cause-specific reward, positive/negative color initialization, food ID or
direct edit of values is allowed. Preserve candidate ranking and nearest/stable
tie breaks; scores may change the selected approach candidate.

**Decision authority remains bounded:** the current memory cannot reject all
approach candidates. Do not add a veto, retreat primitive, escape rule, longer
retention or color-specific instinct in this experiment. The permitted result
is learned conditional scoring and any resulting choice changes; automatic
avoidance is not guaranteed. A learned value difference without successful
disengagement is an interpretable limitation, not permission for a follow-on
variant. This also avoids mixing the separate pair-blocking repair question
into the color comparison.

## Three matched arms and a bounded cohort

| Arm | Chromatic input to organism | Associative memory |
|---|---|---|
| G+ | All contrasts set to zero | Existing update/ranking enabled, extended key with constant zero suffix |
| C+ | Locally visible contrast | Same update/ranking enabled, chromatic suffix varies |
| C0 | Locally visible contrast | Disabled acquisition and retrieval; all scores remain zero |

All arms contain the same colored world and the same contact cost. G+ is a
sensory ablation, not a different arrangement of food and obstacles.
C0 receives the same sensory representation as C+ but has no acquired values;
it is not a pretrained or partially frozen learner. The usual working instinct,
recovery and food-place mechanism remain active in all arms.

The principal comparison **C+ minus G+** estimates the effect of making color
available to the current associative selector. **C+ minus C0** is a supporting
comparison for associative learning in the colored condition; it includes
learning of the geometric fields as well and is not a pure color-only effect.

A fourth color-ablated/no-learning evaluation arm is unnecessary only if
engineering parity proves it identical to C0: color cannot influence actions
when all associative scores are neutral. Verify that parity prospectively;
failure is a boundary defect to repair, not an extra scientific result.

Run **32 fresh matched bundles: 96 worlds, 192 lives**, horizon 1,024.
This is a fixed exploratory workload, not a power-derived sample or an adaptive
stopping rule. Root seed `202610170505`; separate domains
`v04/exp005/evaluation`, `v04/exp005/mapping`, `v04/exp005/engineering` and
`v04/exp005/analysis`. Match initial states and RNG seeds across arms with fresh
independent instances. Preserve exact seeds and worker-order independence.

Use two separate 128-transition engineering bundles and focused fixtures before
collection. Commit protocol, configuration, complete manifest, analysis plan and
executable snapshot before sealing and running evaluation. Include every actual
runtime dependency in the source identity. Use atomic, validated, resumable
checkpoints. Never reseal completed evidence; analysis must not simulate missing
worlds. Run every declared case, retaining deaths and no-contact/no-capture lives.
Do not add a sweep, alternate representation, new cohort or automatic extension.

## Analysis and criteria for interpretation

Keep restricted reserve as the principal functional endpoint:
`R=sum(E_post[1..1024])/1024`, with terminal zero tails. Average the two individual
R values within each world; calculate the paired bundle contrast C+ minus G+.
Report its mean, all case values and a nominal 95% percentile bootstrap interval
from 20,000 whole-bundle resamples, seed `2026101705995`, linear quantiles.
Bootstrap separately within each mapping stratum, retaining 16 bundles per
mapping in each replicate. Report achieved half-width without extending the run.
Apply the same descriptive procedure to C+ minus C0; make no multiplicity-adjusted
confirmatory claim. Keep both mapping strata visible in the report.

Retain all individual outcomes, captures and first capture by source, offered/
absorbed food, cap loss, contact debits and exact energy histories. Report zero,
one and two survivors per world. Keep the same fixed 1..128 and full-life windows
for contact-start/capture rates per 100 active transitions, with raw counts,
exposure and equal-case summaries. No-contact lives stay in denominators;
zero-exposure rates are missing, not invented zeros. Death is not avoidance.

To investigate acquisition rather than infer it from survival alone, log:

- Each candidate's sensed chromatic summary/bin, complete key, pre-decision
  score, retrieval status, chosen candidate and whether associative ranking
  changed the neutral-score choice at that same observation.
- Actual action authority and issued/effective action. A changed associative
  proposal overridden by recovery/return is not a changed executed action.
- The once-per-transition reward and credited keys/weights, value before/after,
  expiry/eviction, and whether the credited cue was chromatic or neutral.
- Observer-only visible surface contributions, capture/contact events and
  realized movement. Mixed segments must remain mixed; do not assign a hidden
  single-object target to a key. A visual candidate is not a verified bite.

Report the chronological chain from sensed cue through credit, later retrieval,
choice and executed movement where it exists, and the exposure/retention gaps
where it does not. In selected event timelines show negative-score entries as
well as positive ones. Explain that these values remain conditional on geometry,
action and energy; they are not a context-free concept of food or obstacle.

Different colors being detectable is not learned preference. Learned scoring is
not successful behavioral discrimination unless it changes choices/actions in
the expected direction. Fewer contacts alone can follow earlier death or slower
movement. A reserve difference alone is not recognition. Preserve each level
of evidence separately and report an inconclusive or unfavorable outcome plainly.

Include OBS-003's pair-blocking diagnostics in every arm: per-role transitions
with solver pair events; longest jointly active, pair-blocked stationary run
(translation <=1e-6 L); actual rotations; recovery authority and body visual
exposure. Do not conflate these with the added-octagon episode counters.

## Verification and deliverables

Before collection verify exact G+ scientific-trace/controller-state/RNG parity
with EXP-004 K1 on matched engineering cases, after removing only declared
new representation/observer fields. Verify the no-learning chromatic ablation
parity described above. Confirm that distance arrays are unchanged, hidden
surface colors cannot leak through occluders, angular support carries the
correct winning color, and neutral/mixed/tie cases are deterministic.

Check no initial color preference, map inversion, state-representation rejection,
post-transition credit and frozen/disabled score behavior with focused fixtures.
Retain contact-latch, energy-ledger, simultaneous contact/food, terminal-tail and
checkpoint validation. Run applicable existing v0.4 tests and the focused new
tests; do not weaken prior checks or broaden testing without a concrete risk.

Deliver provenance, protocol/config/manifest, execution record, complete compressed
traces including sensory and memory diagnostics, machine-readable results, all
individual outcomes, an English report, runtime/storage and exact resume commands.
Make evidence sufficient for later passive analysis without rerunning organisms.

Provide an all-case overview and synchronized three-arm playback with actual
surface colors, blue/purple observer body outlines, trails, play/pause, slider,
speed and case selection. Distinguish the world appearance from each arm's
sensory access; G+ must visibly say "color input masked". Label the active mapping,
and never present green as food in a reversed-mapping case. Show reserve,
captures, obstacle debit, pair blocking and action authority for each organism.
Observer body outlines must not enter the neutral body reflectance signal.

Select detailed cases by primary contrast then case ID at zero-based ranks
0, 16 and 31, retaining all arms through the full horizon. Any extra illustrative
example is labeled post hoc. Verify navigation/playback in a browser when
available and report unavailable visual QA honestly. Animation is a deliverable.

Append actual findings and links to the canonical record after completion.
Report actual commits, cohort counts, checks, contrasts, learned-value/action
evidence and limitations. Completion does not require improvement and does not
close v0.4. Color vision, associative discrimination, effective disengagement,
transparency and individual recognition remain distinct capabilities; this task
addresses the first two with the declared limited authority.

[exp004]: ../../v0_4/experiments/exp_004_contact_cost/PROTOCOL.md
[scope]: FEEDING_DISCRIMINATION_SCOPE.md
[obs003]: V04_OBS_003_PAIR_BLOCKING.md
