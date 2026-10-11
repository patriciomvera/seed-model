# V04-OBS-001 — First exploratory finding: joint movement without coordination rules

**Recorded:** 2026-10-11 (America/Santiago)  
**Status:** Qualitative, post-inspection observation; a candidate emergent collective pattern.  
**Origin:** Patricio Vera's visual inspection and discussion of the corrected EXP-001 trajectories.  
**Scope:** Documentation of an observation and new research questions, not a formal hypothesis verdict.

## 1. The finding

> The corrected pilot produces joint trajectories that can look like accompaniment,
> stalking, or coordinated movement to an external observer, although the individual
> controller contains no explicit rule for social following, alignment, cohesion,
> or a shared objective.

The observation concerns the **form of movement together**. The author's initial
reading was that curved, sometimes concentric-looking individual paths acquire
an apparent relational structure when two organisms occupy the same world.
In the inspected visible-companion sequences, remaining near one another can
look like accompaniment or stalking. These are descriptions of appearance,
not labels assigned to an organism's intention or target.

Each organism continues to use the inherited individual perception/action
repertoire, with its own state, memory, energy and random stream. In condition C,
the other body enters ordinary visual geometry; it is not presented as a
recognized companion. Shared resources and physical contact also change the
environment in which the individual rules operate.

The recorded trajectories are real outputs of the model. Whether their apparent
organization qualifies as coordination under a defined behavioral measure remains
open. **An explicit coordination instruction is absent; this does not establish
that dynamical coupling is absent.** Nor does an observer's recognition of a
pattern establish that either organism represents that pattern.

“Without extra code” means without adding a coordination-specific behavioral
rule. The shared-world simulator, visibility intervention and embodiment
adaptations did require implementation, as documented in the
[corrected provenance record](../../v0_4/experiments/exp_001_shared_world_pilot/corrected/README.md).

## 2. Evidence and inspection context

This note concerns the corrected pilot at results commit
`4811b983d97ab064c30789ab57d7006e8634d850`, executed from
`db46a6bf96c5d7dcd8a5d443090247a11b0cbd37`.

Input identity:
`2cf823311e90e44f625fdca58d631f8eaac5ce91ebedca7d5fa6749f9f7a4077`.

The cohort contains eight case bundles, 32 worlds and 48 organism lives, with
a 1,024-transition horizon. The visual discussion included **case 000**, the
upper-median-ranked representative under the predeclared C-minus-B reserve
selection rule. Its selection was fixed by that rule; the interpretation recorded
here arose after inspection. This note does not claim systematic behavioral
coding across all eight cases or a measured frequency of the apparent pattern.

Reviewable evidence:

- [All-case trajectory atlas](../../v0_4/experiments/exp_001_shared_world_pilot/corrected/results/2cf823311e90e44f625fdca58d631f8eaac5ce91ebedca7d5fa6749f9f7a4077/views/overview.svg).
- [Synchronized playback of all conditions](../../v0_4/experiments/exp_001_shared_world_pilot/corrected/results/2cf823311e90e44f625fdca58d631f8eaac5ce91ebedca7d5fa6749f9f7a4077/views/synchronized.html).
- [Detailed representative cases](../../v0_4/experiments/exp_001_shared_world_pilot/corrected/results/2cf823311e90e44f625fdca58d631f8eaac5ce91ebedca7d5fa6749f9f7a4077/views/representatives.html).
- [Case 000 A1 record](../../v0_4/experiments/exp_001_shared_world_pilot/corrected/results/2cf823311e90e44f625fdca58d631f8eaac5ce91ebedca7d5fa6749f9f7a4077/checkpoints/000_A1.json.gz),
  [A2 record](../../v0_4/experiments/exp_001_shared_world_pilot/corrected/results/2cf823311e90e44f625fdca58d631f8eaac5ce91ebedca7d5fa6749f9f7a4077/checkpoints/000_A2.json.gz),
  [B record](../../v0_4/experiments/exp_001_shared_world_pilot/corrected/results/2cf823311e90e44f625fdca58d631f8eaac5ce91ebedca7d5fa6749f9f7a4077/checkpoints/000_B.json.gz), and
  [C record](../../v0_4/experiments/exp_001_shared_world_pilot/corrected/results/2cf823311e90e44f625fdca58d631f8eaac5ce91ebedca7d5fa6749f9f7a4077/checkpoints/000_C.json.gz).
- [Existing results and limitations](../../v0_4/experiments/exp_001_shared_world_pilot/corrected/RESULTS.md).

Open downloaded HTML views locally; GitHub displays their source. Preserve
synchronized time when inspecting movement: complete path overlays can place
visits made at different times beside one another.

The eligible joint-alive B/C comparison lasts only 191–255 transitions across
the cohort, including 191 in case 000. Later footage can describe a particular
condition while both organisms remain alive, but cannot extend that matched
comparison. Proximity must also be read alongside actual displacement and
contact: the installed polygon rollback can impede both bodies. Shared prey
motion, visual occlusion and angular support remain possible contributors to
the observed appearance.

## 3. What this adds to the research program

This is a first qualitative finding about joint movement in v0.4: it makes
collective-looking behavior an observable question before installing a social
instinct or a companion-recognition mechanism.

The motivating conjecture is:

> Under some conditions, individual behavioral rules operating in a common
> environment may be sufficient to produce persistent collective-looking
> organization that was not explicitly requested.

“Under some conditions” matters. The pilot does not establish that any repeated
individual pattern in any shared space must yield coordination, nor does this
visual observation demonstrate herd or shoal behavior, cooperation, or a survival
benefit. Emergence is the interpretation to investigate, not a new success
criterion imposed on the completed pilot.

## 4. Questions opened by the observation

1. **Common environment:** How much of the apparent organization is reproduced
   by matched solitary A1/A2 trajectories exposed to the same initial world
   profile? Their overlay is descriptive: independent consumption and absent
   contact prevent treating it as a pure causal null.
2. **Interaction channels:** What changes between B and C, and what could be
   explained by food occlusion, body geometry, contact or resource history?
   C-minus-B estimates the total visibility intervention, not each mechanism.
3. **Temporal structure:** Do close passages or similar headings persist, recur,
   or show lagged turning relationships while both bodies are actually moving?
   Distinguish simultaneous organization from cumulative path overlap and
   collision-induced immobility.
4. **Responsiveness and recognition:** Is apparent following sustained by a
   partner's contingent responses, and can it occur without learned recognition
   of a similar organism? A future live-versus-replay test would need the
   contact, resource and relative-view semantics specified in D3 section 9.
5. **Larger groups and robustness:** Does the pattern survive different starting
   states and resource layouts, and what changes with more individuals?
   Two organisms motivate these questions but do not answer them.

Before a formal follow-up, specify the behavioral event definitions, observation
windows, comparison, case-selection rule and criteria that could count against
the conjecture. A separate evaluation cohort is needed for a confirmatory claim
selected from this pilot. Further inspection of existing traces remains useful
as explicitly exploratory work.

## 5. Disposition

Retain this observation as **V04-OBS-001** and a reason to broaden the questions
about collective behavior. Keep the original reserve and spacing results and
the canonical D3 comparison intact. This entry introduces no controller change,
new simulation, resource tuning, group-size expansion or revision of the sealed
execution record.
