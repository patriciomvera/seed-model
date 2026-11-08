# EXP-007 — Two larvae competing for moving prey

Prospective local protocol, 2026-11-08 (America/Santiago). Authority:
docs/v0_4/EXP_007_DYADIC_COMPETITION_CODEX_HANDOFF.md at5c3cdd6. Work directly
on main in C:\seed-world-model. All simulation, engineering, validation, analysis
and rendering are local Windows work. GitHub is source control only.

Question: how do sharing a finite moving-prey supply, physical interference and
mutual visual access change individual feeding, reserve and movement? No animal
receives a competitor label, social rule, aggression reward or partner state.
No migration, controlled conditioning probes, R arm or Part B pivot is included.

## Organism, world and controls

Use the actual retained EXP-006 Part A CandidateController for L and identical D
with only associative acquisition/retrieval disabled. Both keep instinct,
exploration, reorientation alternative, original forward-moving recovery,
orientation and food-place memory. Freeze the original 10-degree post-turn
fast-approach threshold, turn/forward support, body/mouth geometry, sensing,
memory/credit/retention and every resource/energy/contact parameter.

Part A source identity is verified without editing or resealing it, with freeze
2f4631c4e272e838bd6068b9b3c76355548b4479. config.json copies its physical,
controller and resource fields exactly; prepare rejects a change. The original
two moving prey have yield .25, the inherited eight absent transitions after
capture, initial reserve .75/cap1, metabolism1/256, original triangle and two
costly octagons (1/64 at each new episode). Keep32 contact substeps. Neither
pair supply nor capture envelope is enlarged.

| Mode | Roles/world | Shared prey | Peer contact | Peer sensing/occlusion |
| --- | --- | --- | --- | --- |
| S1 | role1 | its own full pool | absent | absent |
| S2 | role2 | separate full pool | absent | absent |
| P | roles1/2 | one original pool | off | absent |
| B | roles1/2 | one original pool | inherited pair rollback | absent |
| C | roles1/2 | one original pool | inherited pair rollback | living neutral peer present |

S is the average of the two role-matched solitary lives, not a half-supply world.
P resolves each body separately through the actual inherited static-wall/object
resolver; the partner is absent even from clearance/rollback decisions. B/C call
the actual inherited two-body resolver. The local adapter is a port of Part A's
transition with these two independent mode switches and passive context only.
It imports original choose_action/complete, never Part B. P/B sensor scenes omit
the peer entirely from depths, silhouettes and occlusion; C inserts the neutral
living body via the actual inherited scene/sensor. Bodies are always drawn for
the observer in P/B/C; this is not a controller input.

All active proposals precede movement/capture. Both private memories and energy
ledgers advance independently from their own perceptions/actions/consequences.
Available prey are processed once in fixed original source order. The inherited
allocator awards exactly one uniformly selected eligible claimant, draws once
only for a simultaneous tie, and draws nothing for zero/one eligible. One
capture removes that shared opportunity. A capture at t leaves the source absent
for t+1..t+8 and it can reappear at the start of t+9, exactly as inherited.
Body contact transfers no energy and carries no contact debit of its own.
Terminal organisms stop acting/sensing/capturing; their bodies are excluded from
peer collision and visual scenes, while pose records and zero reserve tails remain.

## Fixed cohort, stream assignments and stopping

Exactly16 fresh matched exploratory bundles: eight food-red/inert-green and
eight food-green/inert-red. Each bundle runs S1/S2/P/B/C in L and D once:
160 worlds,256 individual lives, horizon1,024 (163,840 scheduled world steps;
262,144 scheduled individual transitions). Fixed feasible local workload, no
precision or power guarantee, no optional extension or sweep. All16 bundles remain
in denominators. Two CPU workers by default. Invalid/missing records are retained
and disclosed; analysis/render reject an incomplete assigned collection.

Root seed202611080707. Each component seed is the first16 hex characters of
SHA256 of the slash-separated domain/root/component/parts, converted to int.
Evaluation domain `v04/exp007/evaluation`; engineering domain
`v04/exp007/engineering`; analysis domain `v04/exp007/analysis`.

Within each partition, separate components generate mapping shuffle, role-side
assignment within each hue, and each case's initial/reflection, prey phases,
private controller1/controller2 and tie-allocation streams. Initial draws create
left and right poses using inherited ranges and reflect y/headings as assigned.
The independent role-side shuffle fixes four role1-left and four role1-right
bundles inside EACH evaluation hue stratum; role2 occupies the other side.
Prey phases use their separate stream; signs remain[1,-1] with inherited reflection.
The complete poses/headings, reflection, phases, colors and integer private/tie
seeds are stored in case_manifest.json. No new random derivation occurs per mode.

Intentional matching: each role uses the same assigned birth and private stream
across S/P/B/C and L/D, with separate generator objects. Tie streams share the
bundle assignment across worlds; no draw synchronization is forced after paths
diverge. D/D switches both associative learners together, not only a focal body.
Actual seeds AND initialized RNG-state fingerprints for every component are
listed in stream_audit.json, including analysis. Check uniqueness across all
components/partitions and verify actual constructor private/allocation generators
and birth states across every assigned world/arm. Domain names alone are not
sufficient. No evaluation outcome is run or inspected during this check.

Engineering uses only ENG000/ENG001 from the engineering partition, both mappings,
with128-transition lives; no final case is a smoke. Deterministic resource/motor
fixtures are separately marked engineering and never used as evaluation organisms.

## Required engineering and independent freeze

Before collection require: exact solitary Part A scientific trajectory/final
state/private+allocation RNG parity for BOTH role starts and L/D on engineering
cases; P and each own solitary counterpart match inputs/state/RNG/actions/motion
through the common prefix before shared availability or capture allocation first
differs. At an allocation boundary, pre-decision/motor fields still match before
the award; do not expect post-consequence equality for the other claimant.

Test crossing bodies in P without peer rays/pixels/rejection, normal static/wall
limits, B collision without visibility, C neutral peer pixels and food occlusion,
simultaneous contested capture and uniform unique award, no non-tie allocation
draw, exact replenishment, independent memories, no peer energy transfer,
dead-body removal, energy ledgers and observer non-interference. Include actual
early exhaustion/zero tails and missing conditional rates rather than assuming
128-step survival. The real resource fixture must exercise an allocation boundary.
No global monkeypatch substitutes a world/controller for the cohort.

Commit protocol, config, manifest, stream audit, code/tests, engineering evidence,
analysis and playback rules plus prepared source/runtime hashes on main BEFORE
the first evaluation world. Seal EXP-007 independently against committed bytes
and record the snapshot SHA. Verify Part A identity and EXP-007 source/config/
manifest/runtime on collection/resume/analysis/render. Stop before collection if
mode isolation, inheritance, actual streams or the freeze cannot be verified.
Never prepare/reseal or run historical experiments as evaluation cohorts.

Atomic complete-world gzip checkpoints include full sensory/credit/action,
physics/episode/resource traces and final state/RNG signatures. Validate expected
case/arm/mode/source identity and canonical hash before reuse; incomplete worlds
restart from their fixed birth assignments. Preserve invalid evidence, never
silently replace its identity or pool incompatible sources. A successful full
passive validation is memoized only in the current process by complete record,
config, case, arm and mode digests; envelope/canonical integrity always reruns.
A changed field forces fresh validation. No persistent trust receipt or traces
are cached; this avoids rescanning identical validated data in validate/analyze/render.

## Endpoints and denominators

Each life: restricted reserve R=sum post-step E1..1024 /1024 with terminal zeros,
captures, absorbed food, longest capture-free run (initial and between-capture
gaps exclude captures; final tail includes every remaining transition), late
captures769..1024, survival/exhaustion transition, active coverage, actual translation
rate (norm>1e-6L per active start-transition), and all ledger components. A
terminal exhausting transition is active; later padding is not. No capture gives
gap1024. Keep every individual result and role/start side; do not let a healthy
partner hide exhaustion. Record0/1/2 survivors per dyad/bundle and survival by role.
For S, those counts combine two separate solitary lives and are labeled accordingly.

Case means first average the two roles within each condition. Primary exploratory
contrast: L C−S in R. Component contrasts: P−S, B−P, C−B for L and D; also C−S
for D and paired `(L C−S)−(D C−S)`. These are successive environmental contrasts
with downstream effects, not independent causal mechanisms or social recognition.
Supporting paired metrics: mean captures, absorbed energy, longest capture gap,
late captures, survivor fraction and active translation rate; within-pair absolute
capture difference `abs(captures_role1−captures_role2)` against the two matched
solitary lives. Retain all16 case contrasts and their mapping-stratum primary means.

Observed contests require both mouths geometrically eligible for the same
available prey in that completed transition. Record winner/other claimant,
exclusive awards and unique source IDs. Sequential depletion is capture,
unavailability and actual reappearance. World resource counters use the full
recorded horizon and are separate from active sensory exposure; never describe
an organism as seeing/wanting/losing a vanished prey without trace evidence.

Movement provenance separates actual first-surface food/static/peer bins,
eligible selector calls, signed credited updates, retrieval, changed proposal,
recovery/return override, changed final action against the SAME neutral draw
threshold .75, realized turn/translation, and solver-verified peer versus static
blocking. Body contact includes recorded peer rejection even for a passive body;
blocked translation/rotation additionally requires that body's nonzero attempted
phase command. Static and peer blocking may co-occur and are not exclusive.
No proximity-only hit or strategic intention is inferred.

Exposure windows: all active steps; early1..128 with actual coverage; joint-alive
start-transitions; steps up to and including the first partner-death transition;
and strictly later focal-active transitions. Solitary partner-death/joint windows
are missing, not zero exposure success. Report counts, contributing/missing lives,
denominators, and equal-contributing-life means of per100-active-transition rates.
Undefined rates stay null. Before/after-death summaries condition on survival and
are descriptive; no no-obstacle128-step survival invariant is assumed.

## Estimators, uncertainty and claim boundaries

Equal-weight means of all16 paired case contrasts.20,000 whole-bundle percentile
bootstrap replicates: independently sample eight cases with replacement inside
each food-color stratum, concatenate them, reuse the same draws across endpoints,
and take linear .025/.975 quantiles of replicate means. Generator seed derives
from analysis domain/root/`bootstrap`/202611080799 using the seed rule above.
No transition/life pseudo-replication, no pooling historical cohorts and no
post-result reweighting, extension, parameter tuning or representative selection.
Intervals are nominal, exploratory and not simultaneous family coverage.
No numerical pass/fail feeding, conditioning or migration claim is attached.
Report negative, null, imprecise and individual adverse outcomes at fixed stopping.

## Playback and publication

All-case synchronized playback defaults to C L/L beside C D/D, both live organisms
at once in each panel. Trails off. Distinct role outlines, individual reserve/
capture counters, actual RGB mapping, verified contact, contest and replenishment
markers; pause/step/time/speed/case controls and P/B/C/S1/S2 switching. S1/S2 are
separate full-supply worlds. Body rendering in P/B is explicitly observer-only.
Inspection shows selected/issued/effective actions, realized body motion and
memory retrieval/draw. Food readability halos do not change geometry or senses.

Numerical representatives fixed before collection: IDs000/007/015, independent
of results. QA additionally includes the first numerical case of each mapping;
all cases remain available. Engineering preview uses only stored engineering
worlds. Execute actual generated JavaScript/data/control/canvas checks in an
isolated Node harness for every case/mode at0/1/128/1024 (engineering horizon128),
and inspect representative drawing-command PNGs for both mappings and controls.
This is not native-browser layout/accessibility/trusted-input QA; disclose that
limit. Label any later trajectory interpretation post-hoc.

Commit scoped source/protocol, summary, all256 individual rows,16 paired rows,
source/runtime/execution provenance and raw/artifact hashes. Keep large gzip
records and self-contained playback local. Push normally to origin/main;
no remote simulation. Preserve unrelated local changes and all historical files.

```powershell
Set-Location C:\seed-world-model
python v0_4/experiments/exp_007_dyadic_competition/run.py --smoke
python -m pytest v0_4/tests v0_4/experiments/exp_007_dyadic_competition/tests -q --basetemp=C:/seed-world-model/v0_4/.test-tmp-exp007-full
python v0_4/experiments/exp_007_dyadic_competition/run.py --prepare
# Commit EXP-007 snapshot on main, then:
python v0_4/experiments/exp_007_dyadic_competition/run.py --seal
python v0_4/experiments/exp_007_dyadic_competition/run.py --evaluate --workers 2
python v0_4/experiments/exp_007_dyadic_competition/run.py --validate --analyze --render
# Open the exact generated local playback.html with Start-Process.
```
