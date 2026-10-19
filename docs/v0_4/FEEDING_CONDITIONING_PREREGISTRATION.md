# Feeding, conditioning and the v0.4 migration gate

**Registered decision date:** 2026-10-18 (America/Santiago)  
**Status:** prospective design registration. Scope, hypotheses, required
measurements and the migration gate are recorded now. The executable protocol
is **not yet frozen**; the finite checklist in section 7 must be completed in a
prospective commit before evaluation. This document contains no new results.

**Baseline:** completed EXP-005 at
`ceb751e79445e4a4e1334c72c2de6d46d346449d).  
**Related record:** [learning authority and larval conditioning](LEARNING_AUTHORITY_AND_ZEBRAFISH_NOTE.md).

## 1. Decision and reason

Patricio Vera requires the functional feeding limitation to be addressed within
v0.4 before feeding-dependent migration experiments begin. The project must not
carry the unresolved inability to disengage from unproductive approaches into
a longer journey and then interpret starvation as a migration result.

Closure means reliable food acquisition and effective use of favorable and
unfavorable experience **within a declared world profile**. It does not mean
perfect food recognition, universal survival, or a complete biological account
of feeding. The commitment is to resolve or explicitly block this dependency,
not to guarantee that the next candidate will succeed.

The benchmark has two purposes: test a bounded memory/selector intervention and
compare its behavioral direction with larval conditioning findings. The latter
is a computational analogue, not a replication of a particular animal protocol
or evidence of biological equivalence. Simulation transitions and body lengths
have no established conversion into larval days, seconds or kilometers.

## 2. Fixed scope and comparison

Start with one organism, available food and costly inert obstacles. This removes
competition and mutual blocking from the first feeding test. Keep food appearance
counterbalanced so that a fixed color preference cannot satisfy the learning
claim. Favorable and unfavorable consequences must be learned through local
sensory inputs, issued actions and bodily feedback, without food/obstacle labels
or observer information crossing into the organism.

The principal implementation comparison is the current EXP-005 color-enabled,
learning-enabled selector against one prospectively specified candidate
memory/selector intervention, with matched initial worlds and random streams.
Both receive the same resources, geometry, sensing, physical motor limits and
environmental consequences within the new assay. This is a new one-organism
comparison, not a rerun of the historical paired-organism EXP-005.

A matched learning-disabled control for the candidate is required to distinguish
the effect of acquired experience from any newly installed action rule. It keeps
the candidate's available actions and all declared non-associative mechanisms;
only the specified acquisition/retrieval pathway is disabled. It must not be
described as a completely memoryless organism.

The intervention may need to change authority, attribution, or both. Its exact
delta must be explicit before evaluation. If several components change, the
comparison estimates their combined effect; it cannot isolate the selector alone.
Review the implemented v0.3 relative-action path before adding a duplicate.

No resource increase, sensory expansion, migration drive, peer-recognition rule,
parameter sweep or result-driven cohort extension is bundled into this test.
Retain the reference energy/resource settings unless a separately dated
prospective amendment explicitly changes the question. The assay must provide
actual opportunities to encounter and obtain food; a world that cannot support
the required behavior is not evidence against learning.

## 3. Registered hypotheses and claim boundaries

| Construct | Required behavioral measurement | Expected direction and interpretation |
| --- | --- | --- |
| Favorable conditioning | Change in approach/choice toward a cue after an experienced favorable consequence, relative to its pre-experience behavior and the matched learning-disabled condition. | Favorable experience increases the relevant tendency. An increased stored score without changed behavior is mechanism evidence only. A baseline ceiling makes this test uninformative; it does not count as success. |
| Unfavorable conditioning | Change in repeated approach to a cue after a relevant adverse consequence, followed by the issued alternative action and realized movement. | Repeated harmful approach decreases and the organism can leave or redirect. Fewer contacts caused by death, immobility, loss of exposure or a first-encounter hard-coded rule do not demonstrate learned avoidance. |
| Functional feeding | Captures, absorbed energy, capture gaps, reserve, survival and late-horizon feeding in autonomous evaluation. | The candidate meets the predeclared adequacy floor and preserves useful feeding while improving the registered behavior. A successful artificial choice task alone is insufficient. |

A cue–outcome association and an action–outcome association are different
constructs. The executable assay must identify which contingency it tests.
Acquisition must precede the later decision used as evidence. A test without an
immediate consequence, or an equivalent matched probe fixed in advance, must
separate an acquired response from an immediate reaction to a current debit.
The familiarization, acquisition and assessment schedule is fixed before data.

## 4. What will be measured and retained

Keep the following levels separate in both the report and replay:

1. Sensory exposure: what the organism could detect, including ambiguous or mixed
   cues and opportunities to choose.
2. Experience: actual food gain, requested/applied obstacle debit, ordinary
   metabolism, cap loss and net reserve change.
3. Memory: credited keys, values before/after update, expiry and later retrieval.
4. Decision: available alternatives, proposed choice, final authority and issued
   command. A proposed change overridden by recovery is not an executed change.
5. Movement: actual translation/rotation, verified contact episodes, repeat
   approaches and successful disengagement.
6. Function: every individual's captures, absorbed energy, reserve history,
   exhaustion/survival and continued feeding late in the trial.

Observer identities may be used for analysis but never as controller inputs.
A candidate containing food pixels is not automatically a verified food target,
and a nearby blocked movement is not automatically obstacle contact.

Report pre/post changes together with the matched control, not as unadjusted
before/after evidence alone. Use independent case bundles as the unit of
replication; transitions and repeated encounters within a life are not independent
organisms. Preserve all assigned cases, including no-capture lives, no-contact
lives, insufficient-exposure cases and deaths. Conditional summaries must show
their denominators and cannot replace full-cohort outcomes.

Retain the autonomous horizon of 1,024 transitions and restricted mean reserve
`R = sum(E[t], t=1..1024) / 1024`, with terminal zero tails. Report paired-case
contrasts and uncertainty. Restricted reserve is a functional supporting measure,
not proof of recognition. Report late feeding over transitions 769–1,024 and
longest capture-free intervals, including terminal tails, so early feeding cannot
conceal later starvation.

The decision rule must distinguish ordinary metabolic loss from evidence of an
adverse interaction. A negative net update or an unsuccessful pursuit is not by
itself proof of inedibility. Likewise, positive credit to an incidental obstacle
cue is not evidence that the obstacle was nutritious.

## 5. Closure and migration gate

All three requirements below must be met in the registered evaluation:

- **Bidirectional behavioral effect:** the favorable and unfavorable learning
  criteria both pass, with the control and actual-action evidence required above.
- **Autonomous feeding adequacy:** the prospectively declared feeding/survival
  floor and non-degradation criteria pass in the declared profile.
- **Valid evidence:** the complete assigned cohort, sensory/credit/action
  provenance and energy ledgers pass the registered integrity checks.

| Outcome | Decision |
| --- | --- |
| Both learning directions and autonomous feeding pass | Close the bounded feeding issue for this profile. A separate migration protocol may then be prepared. |
| Avoidance improves but feeding or activity deteriorates | Do not close feeding or enable migration. Record the tradeoff. |
| Feeding improves without demonstrated acquired bidirectional behavior | Record a functional improvement; withhold the conditioning claim and this combined closure. |
| Memory changes but final actions do not, or opportunities are insufficient | Mechanism evidence or an uninformative assay; feeding remains open. |
| Null, harmful or imprecise behavioral result | Report it at the fixed stopping point. Migration remains blocked; any revision needs a new prospective record. |
| Integrity failure | Preserve affected evidence and disclose the defect; do not interpret it as a biological/behavioral finding. |

An inconclusive result does not become success because a representative animation
looks convincing. Thresholds cannot be relaxed, resource supply increased, or
cases added after inspection to obtain closure.

Passing this one-organism test does not resolve OBS-003 pair blocking. Group
migration also requires a bounded compatibility check showing that the declared
population can feed and move under its shared-world conditions. Its design is
separate; it cannot be inferred from solitary success. Migration experiments
must declare resource spacing and travel costs in simulation units. Some later
mortality may be an intended ecological outcome, but an unresolved basic feeding
defect must not be silently carried into that interpretation.

## 6. Biological comparison

The [literature note](LEARNING_AUTHORITY_AND_ZEBRAFISH_NOTE.md) supplies the
verified primary references. The comparison is to the direction of learned
approach and avoidance, the dependence on experience, and the preservation of
effective behavior. Different sensory systems, tasks, timescales and embodiments
prevent direct comparison of numerical effect sizes without a separately
justified mapping.

Replicability limits in the biological studies are part of the motivation for
transparent exposure, mobility and individual-outcome reporting. They are not
a reason to lower Seed's criteria after seeing its results.

## 7. Required executable freeze before evaluation

The following items are deliberately identified as pending. This design
registration must not be presented as an already executable or sealed protocol.

| Required item | What must be committed before evaluation |
| --- | --- |
| Intervention and controls | Exact candidate change, unchanged components, credit rule, available actions, fallback/authority, and disabled-control behavior. |
| Assay and environment | Exact world/configuration, cue counterbalancing, familiarization/acquisition/assessment schedule, probe semantics and autonomous initialization. |
| Sampling and workload | Fixed bundle count justified by target precision or an explicit feasibility limit; fresh seeds, disjoint engineering cases, exclusions and stopping rule. |
| Metric algorithms | Encounter/exposure denominators, approach and disengagement definitions, handling of ambiguous cues, pre/post adjustment, inactivity, missing opportunities and terminal events. |
| Numerical decision thresholds | Minimum meaningful favorable/adverse effects, uncertainty rule, feeding/survival floor, tolerated non-degradation margins and minimum informative exposure. |
| Analysis and provenance | Primary/supporting endpoints, estimator and uncertainty procedure, treatment of multiple claims, source hashes, runtime/config/manifest hashes and exact replay selection rule. |

These are finite implementation decisions for one bounded experiment, not a
request for an exhaustive research program. Engineering checks may use only the
declared disjoint cases; their use and any development changes must be disclosed.
No final-cohort outcome may be viewed before this complete freeze. Failure to
complete it leaves execution blocked.

This document fixes the purpose and closure dependency now. The later executable
annex may instantiate these details but may not silently reverse the registered
scope or success logic. Any substantive change requires an append-only dated
amendment before a new evaluation, retaining the earlier version and its reason.

## 8. Scope of this registration

This is a new prospective record following EXP-005 and its inspection. It does
not relabel historical analyses as preregistered, edit execution seals, run a
simulation or select a candidate from unseen results. Work remains on main.

Taste, smell, texture, shells, defenses, exhaustive food recognition and broad
ecological generalization remain future modules under the
[feeding scope](FEEDING_DISCRIMINATION_SCOPE.md). The concrete feeding dependency
for v0.4 is no longer an item to carry indefinitely into later phases.
