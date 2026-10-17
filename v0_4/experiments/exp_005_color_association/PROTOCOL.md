# EXP-005 prospective color-association protocol — 2026-10-17

Authority: docs/v0_4/COLOR_ASSOCIATION_CODEX_HANDOFF.md at main f0342e3.
Read AGENTS.md, canonical design/amendments, EXP-004 protocol and actual code,
feeding scope, OBS-003 and its extraction, actual sensor/instinct/memory/controller.
This record precedes evaluation. No improvement, avoidance or recognition is
required for completion, and v0.4 remains open.

## Fixed scope, representations and inheritance

32 fresh matched bundles, G+/C+/C0: 96 worlds, 192 lives, horizon 1,024.
Root 202610170505; disjoint v04/exp005/evaluation, /mapping, /engineering and
/analysis domains. Mapping list has sixteen food-green and sixteen food-red
entries; shuffle once using the corrected seeded(c,mapping_domain,0) generator,
independently of all case pose/role/reflection/private/allocation draws. The
corrected integer-seed sampling is unchanged. Arms start with identical values
and separate states/generators. Both engineering mappings use distinct engineering
cases. No sweep, optional extension, pair-blocking repair or extra evaluation arm.

config.json is the full effective configuration. Every arm retains EXP-004 K1:
uniform .25 prey, same 12×10 world, body/sensing geometry, capture/replenishment,
initial .75/cap1/metabolism1/256, octagon cost1/64 and .10L release, same conservative
32-substep static/pair rollback. Historical files/seals/results are immutable.
The real EXP-004 resolver/episodes/ledger and actual choose_action/complete
arbitration, recovery, orientation, food-place update are imported unchanged.
adapter.py is a local transition port changing only the observation/selection
interface and passive diagnostics; there is no monkeypatch of historical modules.

This is explicitly a sensor and memory representation extension, not an unchanged
organism/environment-only intervention. RGB is owned by environment surfaces:
both prey share one hue, all three inert polygons the opposite; walls/bodies are
gray(1/3,1/3,1/3). Red(1,0,0), green(0,1,0) have equal sum, not calibrated luminance.
The original triangle remains zero-cost. No hue changes during a life.

sensor.py preserves the actual distance arithmetic: 77 bins/eye, nine subrays,
one-bin neighboring minimum support. It carries the winning first-surface index
through every reduction. Segment ties use first geometric segment; subray ties
use first subray; support ties retain the existing bin, then inherited left/right
shift order, never hue/kind. At maximum range a genuine intersection precedes
invalid segment placeholders; no-hit samples are neutral. Only local distances
and c=(R-G)/(R+G+B), or zero denominator→0, cross the organism boundary.
World surface labels/provenance remain separate observer records.

The merged contrast sort is exactly merged_horizon's stable bearing order.
Candidate median uses inclusive segment indices; bins are -1 below -1/3, +1
above +1/3, else0. Mixed samples stay mixed. Color neither creates candidates
nor changes ROM mode. candidate_local_chroma_v1 is the inherited six geometric/
action/energy fields plus this seventh field. Separate representation validation
rejects old/invalid keys. A local configuration wrapper validates historical
numerical fields with the real config, then assigns the new representation.
Actual bounded score/update functions are reused, not replaced by a new learner.

G+ zeros every contrast before LocalView/decide, including all candidate queries.
C+ receives actual contrast with learning. C0 receives contrast but acquisition/
retrieval are disabled, scores always neutral; working instinct/recovery/place
mechanisms remain. LocalView carries only numeric contrasts into the actual
choose_action call. Only net energy/body feedback enters complete, once per active
transition. Capacity16, rate.5, trace3, decay.5, retention12 and all tie-breaks,
commands and authority are unchanged. No color preference initialization or veto.
Constant-zero suffix is a bijection preserving G+ historical ordering. An omitted
masked/no-learning arm must match C0 exactly in engineering, not be evaluated.

## Fixed analysis and transparency

R=sum post reserve1..1024 /1024 with terminal zero tails. Pair mean M. Principal
D=M(C+)−M(G+), supporting L=M(C+)−M(C0). The latter also includes geometric
learning, not a pure color-only effect. 20,000 whole-bundle percentile resamples,
linear 2.5/97.5% quantiles; RNG seed is first sixteen hex characters of
SHA256('v04/exp005/analysis/2026101705995') converted to int. Independently draw
16 cases with replacement inside each mapping stratum per replicate, concatenate
the two groups; reuse draws for D/L. Report overall and both stratum estimates,
intervals and achieved half-width. N is fixed practical workload, not power or
precision-derived; no multiplicity-adjusted confirmatory interpretation.

Retain all case/individual outcomes, first/source captures, energy/feeding
histories, offered/absorbed food, cap loss and contact requests/applied debit.
Report zero/one/two survivors, no-contact and no-capture lives. Windows1..128
and1..1024 use actual start-active transitions (including terminal transition).
Within-case rate=100*sum over roles counts/sum active exposure; then equal-case
means with contributing/missing counts. Early survival is measured, not enforced.
Episode/release/death/32-follow-up definitions reuse EXP-004 unchanged.

Every active transition logs binocular distance/input contrasts, observer world
contrast and winning-surface provenance, each candidate's median/bin/key/score/
retrieval/entry age/action, chosen and neutral indices. Log whether ranking and
actual proposal command differ from neutral ranking at that same observation;
count changed executed commands only with proposal authority. Recovery overrides
are separate. A changed key without a changed command is not changed movement.
Credit logging passively expands the actual normalized trace update: reward,
keys/fractions, values before/after, expiry and sequential evictions. Its retained
entries must exactly match actual state; it does not call complete again or
feed diagnostic metadata back. Disabled memory remains empty/frozen.

Observer mixture counts use the same stable merged winning-surface indices in
each inclusive candidate segment. Report raw food/inert bin fractions, not a
single assigned target. For changed rankings/commands count larger/smaller
food-contribution fractions relative to the neutral choice; do not label these
as intentions or verified bites. They are descriptive opportunities, not new
inferential endpoints. Keys remain conditional on geometry/action/energy/hue.

For each world retain the first later retrieved chain per role and sign of the
last credited value: credit transition/reward/key/value, later sensed median,
entry age/score, mixture, choice/authority/issued/effective/realized movement,
capture/debit. Missing chains/expired keys and sparse retrieval are explicit.
Detailed selected-case event pages show the first three update events per positive
and negative value sign per arm, plus those first retrieval chains. These bounded
chronological examples do not replace full stored traces or acquire causal status.

Include OBS-003 pair diagnostics for all arms: per-role transitions with at least
one solver pair event, actual rotations>1e-6rad, recovery authority and body visual
exposure. Joint stationary runs require both start-active, both pair events and
both actual translation norms<=1e-6L; inclusive longest run with first tie retained.
Report its actual rotations/recovery/exposure as well. These are not octagon
episodes and do not imply aggression or identify a collision aggressor.

Detectability, acquired value, retrieval, changed choice, actual action/movement
and functional reserve/feeding are reported separately. Conditional scores without
effective disengagement remain a valid limitation. No context-free food concept,
general color vision, biological equivalence or repaired arbitration is claimed.

## Verification, snapshot and reproducibility

Two 128-transition engineering bundles run all three arms, plus masked disabled
control only for prospective omission parity. G+ matches EXP-004 K1 scientific
traces and full controller/RNG state after removing only zero key suffix and
new representation/observer fields. Prove actual distances, occlusion, surface/
subray/support tie provenance, neutral/no-hit and mixed bins, map inversion,
initial neutrality, representation rejection, net credit/expiry/eviction and
disabled scores. Retain inherited contact/ledger/terminal checks. Check stratified
arithmetic, pair diagnostics, atomic resume/integrity/worker order and missing
collection rejection. Run applicable v0.4 tests and focused new checks before data.

Prepare manifest/source hashes, commit executable/protocol/config/analysis plan,
then seal once against actual committed bytes. Identity covers prior imported
Python dependencies, all new Python/CJS, config/manifest/protocol and runtime
versions. Atomic completed-world gzip includes complete sensory/memory traces,
geometry, latches, final controller/RNG state and canonical integrity hash.
Validate geometry/energy/latches and passive sensory/key/credit arithmetic before
reuse; validation does not simulate scenes/actions or missing worlds. Analysis
and rendering require all96 records. Preserve evidence on any defect, never
silently relabel/reseal old records or pool incompatible source identities.
Within one process only, a successful full validation is memoized by canonical
record hash plus complete expected/config/case hashes. File/record integrity,
shape and base terminal checks always rerun; any changed field forces full
validation. This bounded digest set retains no traces and creates no persistent
trust receipt. It avoids repeating identical geometry/memory checks in the
validate/analyze/render sequence without changing scientific data or acceptance.

Representative ranks0,16,31 of D then case ID; three-arm synchronized full-horizon
playback for all32 cases, same actual RGB mapping, gray body fill and blue/purple
observer outlines, trails/energy/capture/debit/pair/authority. G+ visibly says
color input masked. Include case/time/speed/play controls, all-case overview,
and declared positive/negative credit/retrieval event pages. Browser QA includes
both mappings in engineering, plus all representatives after execution. Speed
is not biological time; prey markers are readability approximations only.

```powershell
python v0_4/experiments/exp_005_color_association/run.py --smoke
python -m pytest v0_4/tests -q --basetemp=C:/seed-world-model/v0_4/.test-tmp-exp005-color-review-01
python v0_4/experiments/exp_005_color_association/run.py --prepare
# Commit the scoped prospective snapshot, then:
python v0_4/experiments/exp_005_color_association/run.py --seal
python v0_4/experiments/exp_005_color_association/run.py --evaluate --workers 4
python v0_4/experiments/exp_005_color_association/run.py --validate --analyze --render
```

Keep the actual seal at the results commit, never prepare/reseal there. Compatible
completed worlds are reused; --max-worlds bounds new work per session, not the
stopping rule. Partial interrupted worlds restart from fixed seeds. Report actual
counts, measured runtime/storage, uncertainty, individual failures, acquisition/
action evidence and limits. Append actual findings to canonical docs and push
normally on main, preserving unrelated work and every historical record.
