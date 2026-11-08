# How experience changes action in Seed

**v0.4 · EXP-006 Part A · architecture retained in EXP-007.** In Seed, experience is what one organism carries from an earlier encounter into a later choice. The instinct proposes what to do now. Associative memory retains the consequence of an action in a sensory context. The selector gives that value a way to affect movement. These are separate responsibilities; experience is the loop they form, rather than another sense or a record of every past event.

![Experience loop: local perception and instinct, selection, motor arbitration, bodily outcome, signed credit, and private memory retrieved on a later eligible decision.](figures/EXPERIENCE_ACTION_LOOP.svg)

## Where the loop used to break

The [v0.3 experience–memory–decision contract](../v0_3/EXPERIENCE_MEMORY_DECISION_CONTRACT.md) already distinguished retaining a value from having permission to change an action. The practical question for v0.4 was what the active selector could do when a remembered outcome was unfavorable.

In [EXP-005](../../v0_4/experiments/exp_005_color_association/controller.py), memory could change which of several approaches ranked first. With a single candidate, even a negative value still left that approach in first place. Charging the organism for an obstacle gave it an adverse consequence; charging it again did not give it another action to choose.

[EXP-006A](../../v0_4/experiments/exp_006_feeding_conditioning/PROTOCOL.md) kept the inherited instinct. It changed what an association refers to, which event earns credit, how long the value persists, and which actions the selector may choose. The difference between the two architectures cannot be attributed to any one of those changes alone.

## Module boundaries

| Responsibility | What it receives and what it can do |
| --- | --- |
| **Perception and instinct** | Local binocular distance profiles and the organism's own reserve drive the inherited proposal. An approach to a compact segment is eligible for the new choice only when the local field supplies at least two strong chromatic samples of one sign and none of the opposite sign. An absent or ambiguous cue leaves the inherited proposal alone. Color serves as a coarse **scene cue**; it neither identifies the target nor means “food.” |
| **Associative memory** | One bounded store per organism, empty at birth. Its key is the observed contrast sign paired with the approach action. The stored number, `Q`, is an estimate of the signed consequence, not the hue itself. The two possible keys fit within the store's capacity of 16. An entry expires after more than 64 completed transitions without a credited update; reading it does not extend its life. |
| **Action selector** | On an eligible choice, use `p(approach) = clip(0.75 + 16Q, 0.10, 0.95)`. A private draw below that probability selects approach; otherwise propose a 20° turn away with zero forward command. An unknown or expired cue gives 75% approach and 25% turn. Favorable experience can strengthen approach; adverse experience can inhibit it **even when there is just one candidate**. |
| **Motor arbitration and world** | Recovery may take priority; the existing return policy can take over from exploration or persistence. The issued command is scaled by the body's energy, and world geometry determines actual motion. A selected turn, an issued turn and a body that actually rotated are three different observations. Orientation, place memory and recovery retain their own state. |
| **Consequence and credit** | After the step, an eligible approach that was actually issued can earn immediate credit. Use the organism's own change in reserve with basal metabolism added back. Pure metabolism gives no credit; a salient signed outcome updates `Q ← Q + 0.5(r − Q)`. A turn or an overridden approach earns no approach credit. An event at step *t* cannot alter the decision already taken at *t*. |
| **Observer and record** | Logs connect the local cue, value, random draw, proposal, issued command, realized motion and energy ledger. Ground-truth positions, object identities and event labels are available to the analyst; they are not inputs to the association. The organism learns from what happened to its body. |

In the matched comparison, **L** acquires and retrieves these values. **D** has the same neutral exploration, actions, instinct, orientation, place memory and recovery, but associative acquisition and retrieval are disabled. D can therefore turn away without any learned value. **R** in EXP-006 is the inherited EXP-005 learning controller, not a bare instinct.

## Reading one encounter

In [case 026/L](V04_OBS_004_EXPERIENCE_AND_TRAJECTORIES.md), an approach in a green scene earned negative credit at step 86. At step 87 the retrieved value lowered the probability of approach from **75% to 62.5%**. The actual draw was **0.936**, so even the neutral selector would have turned. This is evidence that the value was read; it is not a turn caused by learning. Four *other* decisions in that life did produce physically realized turns that the neutral selector would not have chosen with the same draw.

Across Part A, **307 such turns occurred in 26 of 32 L lives**. Each comparison holds the current sensory state and draw fixed; it does not reconstruct an entire alternative lifetime. Conversely, case 030 had **zero eligible choices** in L and D. A costly encounter alone could not teach this pathway anything there.

This establishes a route from acquired experience to movement. It does not establish reliable feeding, general food recognition, or recognition of another larva as a peer. Only 4/32 L lives fed late and 4/32 survived the full horizon. The controlled conditioning probes remain exploratory because engineering and evaluation streams overlapped in two cases; the autonomous streams were disjoint. Survival measures ecological outcome; the action trace measures whether experience changed a decision.

## Implementation and evidence

- [Part A selector and credit](../../v0_4/experiments/exp_006_feeding_conditioning/controller.py) · [bounded memory](../../v0_4/reference/associative_memory.py) · [motor arbitration](../../v0_4/seed_model/controller.py) · [world transition and record](../../v0_4/experiments/exp_006_feeding_conditioning/adapter.py).
- [Part A results](../../v0_4/experiments/exp_006_feeding_conditioning/RESULTS.md) · [provenance audit](../../v0_4/experiments/exp_006_feeding_conditioning/PROVENANCE_AUDIT.md) · [EXP-007 observations with two organisms](../../v0_4/experiments/exp_007_dyadic_competition/REPRESENTATIVE_OBSERVATIONS.md). The [Part B recovery modification](../../v0_4/experiments/exp_006_feeding_conditioning/part_b_recovery/README.md) was not retained.
