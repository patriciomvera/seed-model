# Learning authority and larval zebrafish conditioning

Date: 2026-10-19  
Status: design note and targeted literature review; no executable protocol or runtime change.

## Agreed direction

Experience should modify behavior in both directions. A favorable consequence
should strengthen the relevant tendency; a sufficiently supported unfavorable
consequence should be able to inhibit that tendency and permit a different
action. When usable experience is absent, the inherited instinct remains the
baseline. This is the intended functional requirement for the next bounded
learning intervention, not a claim that effective discrimination has already
been achieved.

The organism must acquire these relations through its own sensory observations,
issued actions and bodily consequences. Environmental food/obstacle identities,
observer annotations and a predefined green-good/red-bad mapping must not become
controller inputs. The learned relation concerns a perceptible situation and an
action; it need not amount to a semantic food category or recognition of an
individual object.

Positive learning must remain useful: a change that suppresses contact while
also preventing feeding or general activity would not satisfy this requirement.

## Why this question is open in Seed

The completed [EXP-005 results](../../v0_4/experiments/exp_005_color_association/RESULTS.md)
show acquired values and changed actions, but do not establish effective food
recognition or disengagement. Its associative selector operates after an
inherited approach proposal and ranks the available approach candidates. It
cannot reject every approach: a sole negatively valued candidate can still be
selected. Other recovery mechanisms have separate authority.

This is a concrete restriction of the current intervention. It warrants a
bounded test before concluding that a substantially more complex organism is
necessary. It does not establish that selector authority alone explains the
observed outcomes; perceptual aliasing, credit assignment, short retention and
physical blocking remain possible contributors.

The reference for this reading is the
[EXP-005 controller at the completed commit](https://github.com/patriciomvera/seed-world-model/blob/ceb751e79445e4a4e1334c72c2de6d46d346449d/v0_4/experiments/exp_005_color_association/controller.py).
The [v0.3 experience-memory contract](../v0_3/EXPERIENCE_MEMORY_DECISION_CONTRACT.md)
also documents an implemented relative-motion action-learning path with
approach, reorientation and wait alternatives. That separate path is not the
active EXP-005 selector. Review this existing work before creating another
mechanism for action alternatives.

An energy decrement is not automatically evidence against a perceived object.
The existing update uses net reserve change, which includes ordinary metabolism.
Delayed credit can also associate a consequence with an incidental cue. A
blanket rule that rejects any negative estimate would therefore be premature.
The next implementation must declare how evidence is interpreted, which
alternative actions are available and how their authority interacts with
instinct and recovery. These choices are not fixed by this note.

## Relevant biological evidence

Here, the useful research terms are associative learning, appetitive
conditioning and aversive operant conditioning. Days post-fertilization are
abbreviated **dpf**. These are studies of biological larvae, not validation of
Seed's particular memory or selector.

| Primary study | Larval age and task | Finding and boundary |
| --- | --- | --- |
| Yang et al. (2019), [Visual Contrast Modulates Operant Learning Responses in Larval Zebrafish](https://doi.org/10.3389/fnbeh.2019.00004) | 7–10 dpf; freely swimming larvae encountered visual zones paired with electric shocks. | Some larvae subsequently avoided the associated zone, assessed through position and turning, with tests without shocks and unpaired controls. Learning depended strongly on visual contrast and was not universal. Detectability and the opportunity to leave matter; this does not imply an innate meaning for red or green. |
| Santacà et al. (2022), [Learning and visual discrimination in newly hatched zebrafish](https://doi.org/10.1016/j.isci.2022.104283) | Training began at 8 dpf; visual patterns were associated with food, with significant discrimination reported at 10 dpf. | The study reported appetitive visual learning, including color and shape discrimination. This is a direct precedent for learning a favorable visual association. It does not show that every visible edible and inedible object is automatically distinguished. Read together with the replication below. |
| Agrillo et al. (2024), [Assessment of Replicability and Efforts to Refine an Operant Conditioning Procedure for Larval Zebrafish](https://doi.org/10.3390/ani14243684) | Food-reward procedures at 8–12 dpf and a modified association procedure at 6–11 dpf. | Replication was limited and refinements produced weaker performance than the original report. Mobility, mortality, inclusion criteria and food spreading between compartments complicated interpretation. The modified procedures were not all equally action-contingent. Report all subjects and distinguish learned preference from access to food or ability to move. |
| Lagogiannis, Diana and Meyer (2020), [Learning steers the ontogeny of an efficient hunting sequence in zebrafish larvae](https://doi.org/10.7554/eLife.55119) | Hunting assessed at 7 dpf after different early feeding experience. | Experience with live prey was associated with more efficient hunting sequences, including changes in orienting and capture maneuvers. This complements the conditioning studies: an inherited feeding repertoire can be modified through experience. It is not a demonstration of learned obstacle avoidance. |

These examples support studying experience-dependent behavior in a minimal
larval benchmark. They do not supply a ready-made algorithm or imply that a
particular color, energetic penalty or number of experiences will work in Seed.
This is a targeted reading list, not an exhaustive review.

## Terminology for the design

- **Positive reinforcement:** a consequence increases the future occurrence of
  the behavior that produced it.
- **Punishment:** a consequence decreases that behavior. An imposed contact cost
  is only a candidate punishing consequence until such a behavioral effect is
  demonstrated.
- **Negative reinforcement:** removing or reducing an aversive condition
  strengthens the action that produces relief. It is not a synonym for a
  negative numerical reward.
- **Cue association and action learning:** associating a signal with an outcome
  and learning which action changes that outcome are related but distinct.
  Seed needs the acquired value to have an effective route to action selection.

## Bounded next step

The agreed direction is a small functional check of memory and selector
authority, starting with one organism, food and a costly obstacle. Preserve the
ability to acquire favorable associations while allowing an unfavorable
association to alter the next relevant choice. Define the comparison and
decision rule prospectively before new execution.

A useful demonstration should connect the lived consequence, memory update,
later retrieval, selected action and realized movement. It should distinguish
reduced repeat approach from immobility or exhaustion and report whether feeding
remains functional. Fewer contacts alone are insufficient.

This note does not require testing every sensory or ecological hypothesis.
Additional senses, shell handling, texture, predator defenses and broad
parameter searches remain deferred under the
[feeding-discrimination scope](FEEDING_DISCRIMINATION_SCOPE.md).
Historical results and execution seals retain their original scope. No new
simulation, resource adjustment or controller variant is executed here, and
v0.4 remains open.
