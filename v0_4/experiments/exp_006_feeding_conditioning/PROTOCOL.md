# EXP-006 executable prospective protocol

Date: 2026-11-08 (America/Santiago). Authority: handoff at
570101066c7468f3276490efcdfb5f948bba58d9 and section 7 of the feeding
conditioning design registration. This annex is prospective, not a result.
Implementation, engineering, collection, validation, analysis and playback run
on the owner's local Windows machine. GitHub is source control only.

## 1. Exact intervention, controls and rationale

One comparison, no sweep: R is actual EXP-005 C+ in a new solitary world;
L is the candidate with learning; D is the identical candidate with associative
acquisition and retrieval disabled. D retains instinct, recovery, orientation,
food-place anchoring, alternatives and the same exploration rule and RNG draws.
Inherited runtimes/configurations/seals/findings are not edited.

The v0.3 relative_motion_selector was reviewed. Its explicit alternatives,
deterministic neutral fallback and separation from final arbitration are reused
as design patterns. Its tracking-dependent machinery is not duplicated. The
new alternative is a legal 20-degree rotation away from the inherited target's
bearing (zero bearing chooses negative turn), with zero forward command. This
is a physical turn, not a renamed approach or a wait. The inherited effective
action weakens translation; turning, polygon rollback, contact and capture
limits are unchanged. No peer is present.

L/D first run neutral EXP-005 candidate ranking, preserving the inherited
nearest-distance/segment-order tie. If ROM is not in approach mode or there is
no compact segment, execute that inherited proposal. If approaching, pool the
existing ordered binocular contrasts across the local field: discard samples
whose absolute contrast is <=1/3; require at least two remaining samples all
of the same sign. Otherwise abstain and execute inherited approach with no
selector draw. Both hue signs together are ambiguous even if one dominates.
This explicitly coarse scene context can alias incidental cues. It is not an
object label, a candidate's semantic hue, or complete recognition. Engineering
showed that fused depth segments can exclude a small food cue because of
binocular disparity; the scene-context rule is the declared final design.
No new sensory input is supplied and the reference's median rule is unchanged.

Eligible L/D decisions offer inherited approach and reorientation. Memory key
is `(scene_hue_sign, issued_approach_category=0)`, representation
`hue_issued_approach_v1`. Query its Q (unknown/expired is zero); D never queries
or updates memory. Draw one private RNG uniform U. Approach iff
`U < clamp(.75 + 16*Q, .10, .95)`, otherwise reorient. Thus the shared
no-evidence exploratory fallback is 75% inherited approach and 25% turn;
positive evidence can raise approach above this baseline and negative evidence
can inhibit even a sole candidate. There is no hard-coded hue meaning. The
slope makes one inherited contact debit materially detectable without making
metabolism a veto; clamps retain some exploration. These are engineering
choices, not optimized values or biological estimates.

Credit follows only an actually issued, non-overridden approach selected by
this path. Reward is own reserve change plus `min(own prior reserve, known
basal cost)`; algebraically absorbed food minus applied contact debit. Ordinary
metabolism alone is zero, including terminal truncation. No contact identity,
yield label or observer debit enters the controller. An absolute reward <=1e-12
has no eligible key, preventing repeated ordinary pursuit from erasing an
association. Reorientation, recovery and return earn no approach credit.
When favorable and adverse bodily effects coincide, their net non-metabolic
effect is credited; observer ledgers retain both components separately.

Use actual bounded inherited associative update with capacity16, alpha .5,
trace horizon1 (immediate issued action only), decay .5 (irrelevant with horizon1),
retention64 completed transitions since last acquisition. Retrieval does not
refresh age. Expiry, oldest-update/key eviction, sorted updates and zero initial
values use inherited arithmetic. There are at most two occupied keys and one
trace occurrence, within the declared cap. Zero-reward transitions age state
without updating an entry. D's associative state is frozen/empty. The intervention
combines attribution, representation, retention and stochastic selection;
L-R cannot isolate selector authority. Recovery still preempts the candidate;
return arbitration is unchanged. Overrides are reported, not executed effects.

## 2. Assays and unchanged autonomous environment

config.json is the full effective configuration. All arms share the inherited
12x10 world, triangle, two radius .10 octagons at the inherited sites, two moving
prey with yield .25 and replenishment delay8, initial reserve .75, cap1,
basal cost1/256, octagon episode cost1/64, .10L release, 32 contact substeps,
body and 77-ray/eye sensing with nine subrays and inherited support filtering.
Use the first assigned body/start/private stream of each fresh inherited case;
remove the second organism entirely. Matched arms start identically, with
independent generator instances initialized from the same assigned seeds.
Counterbalance food-red/inert-green versus food-green/inert-red: 16 each,
shuffled in an independent mapping domain. Gray walls; no resource tuning,
sensory expansion, migration drive or nonlocal controller information.

Each arm/bundle has an independent 1,024-transition autonomous life AND two
independent controlled assays, favorable and unfavorable. Assay state never
transfers into the autonomous life or across signs/arms. Controlled assays
test a scene cue/issued-approach outcome contingency (not general Pavlovian
cue-only conditioning). An isolated inherited prey or costly octagon is placed
ahead of a body at (2,5), heading0, in an otherwise empty inherited-size arena.
Food takes its assigned hue, obstacle the opposite. Shapes, yield, body, sensing,
motor limits, energy debit and mouth contact remain real inherited primitives.
The two cue shapes need not have identical raw geometry; the paired pre/post
control compares the same sign-specific geometry and mapping.

Schedule, in order: one consequence-free familiarization; sixteen pre-experience
one-step choices; sixteen one-step acquisition trials; sixteen later
consequence-free one-step choices. Each trial starts with fresh non-associative
state and reserve .75, fresh available cue, fresh contact latches and reset pose.
Only acquired memory transfers between acquisition trials and to post choices.
Familiarization and pre choices disable acquisition/retrieval. Acquisition uses
arm-specific learning. Post permits retrieval but freezes acquisition; every
post trial starts from the same final acquisition memory. No other state is
transferred. This standardized transfer isolates acquired information from
immediate debits/recovery and is a limitation versus continuous experience.

Acquisition cue distance1.0 lets an issued approach physically capture food or
start an octagon contact episode in that transition. Assessment distance1.6
places the same cue beyond immediate mouth/contact range; assert no capture
or contact debit in familiarization/pre/post. Choices and acquisition actions
are autonomous: the experiment does not force approach or inject reward.
Each trial uses a fixed seed derived from root/domain/case/sign/phase/trial;
pre/post reuse the `choice` phase seed, without advancing previous trial streams.
Arms use matched draws. Assay allocation is uncontested and consumes no RNG.

## 3. Fixed sampling, workload and stopping

32 fresh independent bundles, chosen as a conservative fixed local feasibility
budget, not a power calculation. This follows the prior feasible 32-bundle
scale but changes seeds/domains. Root202611080606; final evaluation domain is
`v04/exp006/evaluation-frozen-v1`. Engineering, mapping and analysis domains are
distinct `v04/exp006/...` strings in config.
The seed manifest is committed before evaluation. No final outcomes are sampled
for design. Engineering uses ONLY two cases from /engineering, both mappings,
128-transition lives, plus synthetic focused tests. No evaluation case is used
as smoke. Engineering refinements and checks are recorded in ENGINEERING.md.
Before freeze, a resume test accidentally generated a four-transition D life
and its controlled trials from case000 of the provisional, never-frozen
`v04/exp006/evaluation` domain. No outcome values were printed or used to choose
parameters. That domain is retired, its test artifact is not pooled, and this
fresh final domain is committed without running its outcomes. The resume test
now explicitly uses `/engineering/resume`. This is a disclosed pre-freeze
provenance correction, not a post-evaluation cohort extension or rescue.

Workload: 96 autonomous lives (98,304 scheduled transitions, including terminal
zero tails); 192 controlled sign/arm assays, each49 scheduled one-step trials
(9,408 transitions). Fixed total107,712 transitions. An atomic arm checkpoint
contains one autonomous life and both assays. Two local CPU workers by default;
completed compatible arms resume after full passive validation; incomplete arms
restart from fixed seeds. Session bounds do not change the stopping rule.

Retain all32 assigned bundles and all96 arms. No capture, no contact, no acquired
credit, insufficient cue exposure, immobility, overrides and exhaustion remain
in the denominator. Never extend the cohort or relax thresholds after inspection.
Invalid records are retained and reported as integrity failures; no behavioral
closure from an incomplete/invalid cohort. A failed preflight stops collection.

## 4. Metric algorithms and denominators

For every sign/arm/bundle, approach fraction is the proportion of all16 scheduled
choices whose final authority is proposal, final mode approach, issued forward>0.
Reorientation has zero forward and is excluded. Primary favorable contrast is
`(post-pre)L - (post-pre)D`; primary unfavorable improvement is its negative.
All bundles enter the estimators regardless of informativeness. No pooled
transition-level inference. R pre/post changes are descriptive, including ceiling.

Informative L bundle, per sign: >=4 acquisition trials with actual sign-specific
absorbed food/applied contact debit AND a credited issued key; >=12/16 eligible
candidate choices in each pre and post. Favorable also requires >=2 non-approach
pre choices (no baseline ceiling). Unfavorable also requires >=2 actual post
reorientations with proposal authority and abs(realized rotation)>1e-6 radians.
Missing exposure is uninformative, never a pass or an exclusion.

Autonomous endpoints per life: restricted reserve `sum(E[1..1024])/1024` with
zero tails; captures (source count), absorbed food, survivor at1024, exhaustion
transition, late captures at769..1024, longest consecutive capture-free interval
(initial/pre-capture and between-capture gaps exclude the capture transition;
terminal tail includes every remaining transition). No capture gives1024.
Activity is realized translation norm>1e-6L per active start-transition;
realized rotation is separately reported. Death retains scheduled zeros rather
than being an escape/avoidance success.

Mechanism counts distinguish any visible nonneutral color, mixed signs,
eligible selector calls, actual signed credit, later retrieval, proposal change,
final authority, issued/effective commands, realized motion, episodes/captures.
At an eligible choice, neutral counterfactual uses the same U and threshold .75;
a proposal change means its approach/reorient category differs from that fallback.
An executed change additionally requires proposal authority. A realized changed
turn requires reorientation and abs(rotation)>1e-6. A favorable changed translation
requires approach and translation norm>1e-6. These are command/motion diagnostics,
not semantic target identification. Counts show active/eligible/changed-command
denominators. First later positive and negative acquired-key retrieval chains
per arm/life retain credit, retrieval, alternatives, authority, issued action,
movement, contact and feeding. No chains means no such evidence, not missing data.
Contact episodes use the inherited solver attribution/latch/release primitives,
not visual proximity. Food remains separate from inert-contact debit/metabolism/
cap loss in exact per-transition ledgers.

## 5. Numerical joint decision rule

Favorable AND unfavorable: mean oriented paired effect >=.10 absolute fraction,
nominal95% interval lower bound strictly>0, and >=24/32 informative L bundles
for each sign. A probe alone cannot close feeding.

Autonomous adequacy floors for L: >=16/32 horizon survivors, >=16/32 lives with
at least one late capture, and mean >=8 captures/life. Non-degradation versus
EACH of R and D: lower95% paired interval bound >=-.03 restricted reserve,
>=-2 captures/life, >=-.10 survivor fraction and >=-.10 active translation rate.
These margins and floors express a minimal functional benchmark for this profile,
not a guarantee of reliability in all worlds.

Valid evidence: complete assigned cohort, source/runtime/config/manifest seal,
checkpoint hashes, schedule, sensory/credit/action provenance, geometry, contact
episodes and exact energy closure must pass. All five gates (two learning,
floor, non-degradation, integrity) must pass for bounded closure. Null, imprecise,
harmful, insufficient-exposure or integrity failure keeps feeding open and
migration blocked. Even success cannot clear the separate pair-blocking issue.

## 6. Analysis, provenance and synchronized playback

Equal-weight case-bundle paired means. 20,000 percentile bootstrap resamples,
16 replacement cases per mapping stratum, concatenated, common draws across
endpoints; linear .025/.975 quantiles. Generator: first16 hex SHA256 of
`analysis_domain/root_seed/bootstrap_seed`, converted to integer for numpy
default_rng. Report mapping-stratum learning effects, all arm means, individual
outcomes, paired contrasts/uncertainty and informative counts. Intervals are
nominal; joint success is an intersection rule, not a simultaneous coverage claim.

Prepare manifest and source/runtime hashes, commit protocol/implementation/tests/
config/manifest/snapshot on main, THEN seal against committed bytes. Source hash
set includes actual imported historical dependencies, all new Python, test,
protocol, config and manifest. Validate identity before collection and every
resume. No reseal or replacement of incompatible evidence. Keep large compressed
raw/checkpoint/playback files local with compressed-byte SHA256 manifest;
commit analysis, report, execution seal, hashes and provenance. Interrupted
partial arms restart; complete arms require integrity and passive arithmetic
validation rather than renewed simulation. Report actual execution commit.

Playback includes all32 cases, all three arms synchronized to the same transition,
one organism/panel, actual shape/color mapping, reserve, capture/contact markers,
pause/step/time/speed/case controls, trails off by default, and issued versus
realized motion/credit inspection. It also exposes recorded conditioning trials.
Registered representatives: sort case L-R restricted reserve then case ID, ranks
0,16,31. Attempt local browser QA for both mappings and representatives. During
preflight, the in-app browser could not reach localhost and Computer Use stopped
because it could not verify Chrome's URL. Do not bypass this tool restriction.
If still unavailable, disclose absent live-browser/layout verification and use
the committed Node VM playback harness: execute the actual generated JavaScript
with an isolated DOM/canvas recording stub, verify every case and synchronized
frame/control state, and visually inspect actual canvas drawing commands rendered
to PNG. This tests source/data/control/drawing consistency, not native browser
layout, accessibility or user-input integration. It does not relax scientific
data-integrity gates and is not evidence of browser QA passing.

PowerShell (from C:\seed-world-model):

```powershell
python -m pytest v0_4/tests -q --basetemp=C:/seed-world-model/v0_4/.test-tmp-exp006-full-01
python v0_4/experiments/exp_006_feeding_conditioning/run.py --smoke
python v0_4/experiments/exp_006_feeding_conditioning/run.py --prepare
# Commit the scoped prospective snapshot before continuing.
python v0_4/experiments/exp_006_feeding_conditioning/run.py --seal
python v0_4/experiments/exp_006_feeding_conditioning/run.py --evaluate --workers 2
python v0_4/experiments/exp_006_feeding_conditioning/run.py --validate --analyze --render
```
