# V04-OBS-004 — Experience changes turns during autonomous foraging

**Recorded:** 2026-11-08 (America/Santiago), after inspecting EXP-006 playback.  
**Decision:** close EXP-006 as a completed experiment. The registered feeding prerequisite remains open and migration remains blocked. This is a post-hoc observation about how the architecture worked, separate from the prospective decision.

## What changed in the organism's behavior

In EXP-005 a learned value could rank approaches, but the learner could not reject a sole approach. In EXP-006 the candidate L could use an acquired value to turn instead. Across the [32 autonomous L lives][data], **26 produced at least one such realized turn**: 14 of 16 red-food cases and 12 of 16 green-food cases. There were **307 realized changed turns** across the cohort. These are decisions where the same random draw would have selected approach with a neutral value, the learned choice survived final arbitration, and the body actually rotated. The comparison is at that instant, holding the current state fixed; it does not reconstruct a lifetime without learning.

These counts demonstrate an acquired influence on action. They do not mean 307 obstacles were avoided. They also do not mean learning always helped: the non-learning candidate D retained the same motor alternative and stochastic exploration.

## The trace that prompted the observation

![Recorded case 020 at transition 1024: cumulative trails for R, L and D; red food and green inert polygons.](figures/V04_OBS_004_CASE_020_T1024.png)

*Original playback screenshot supplied for this review, with trails on. Panels are separate solitary lives. The upper-right green point relative to the triangle is the second costly octagon, centered at (7.5, 6.5) body lengths. The lower-left point is the other costly octagon. The larger green triangle is inert but has no contact debit.*

Look at **L**, near the upper-right green octagon. Multiple sweeps flank the point and return to the foraging area. There are large excursions, tight turns, and overlapping loops rather than a single repeating figure eight. L captured 23 prey, five in transitions 769–1,024, and reached the horizon. Its record contains 20 memory-changed commands followed by 20 realized turns, as well as 28 costly contact episodes across the two octagons. The trail therefore shows continued foraging in the vicinity of hazards, not blanket avoidance of green.

As a check on the visual reading, the closest visible purple trail lies roughly 10 screen pixels from the center of this point in L, 10–11 in R and 13–14 in D. These approximate image distances are from the supplied screenshot, using the green dot centroid and the nearest trail pixel (blue minus green intensity greater than 10 or 22, red greater than green by more than 1, and blue minus red greater than half the threshold). They are **not** body-to-obstacle gaps or evidence that L maintained a larger clearance. Trails represent body centers; even a contacting body can leave space around a dot. R and D also had much less time to draw a path: 176 and 244 active transitions versus L's 1,024.

“More freedom of movement” is a useful description of the wider repertoire seen in playback. No figure-eight frequency or trajectory-diversity metric was registered. To identify a particular anticipatory turn, we need its time, the preceding learned value, which surfaces were visible, the issued turn, realized rotation, and solver hits before and after the encounter. The screenshot preserves the spatial pattern but not that temporal order. Even a contact-free turn near an object does not prove that a collision would otherwise have occurred.

## Case contrasts

| Case | Autonomous record | Interpretation |
| --- | --- | --- |
| 007 | L: 24 captures, six late, alive at 1,024, 17 realized memory-changed turns. D: eight captures, exhausted at 605. | Learned turns and sustained hunting coexist in one life. The counts do not assign individual captures to these turns. |
| 020 | L: 23 captures and 20 realized changed turns. D: one capture; R: none. | A registered representative case, selected by reserve contrast rather than trail shape. The local avoidance reading was made after viewing it. |
| 026 | Food red, inert polygons green. L: six captures, six negative and zero positive credited updates, four realized changed turns; exhaustion at 464. D: five captures, exhausted at 434. | The observer saw approach to green followed by passes around it during pursuit of red prey. At step 86 a green-scene approach earned negative credit. At 87, retrieval lowered approach probability from .75 to .625; the draw (.936) would have produced a turn under either probability. Four other decisions actually changed. L hunted red prey, but this life contains no positive credit for a learned red–food association. |
| 030 | L and D: no captures, 39 translating steps out of 188 active, one costly episode, **zero eligible learning decisions**. R captured twice. | The observer saw corner trapping. The associative selector had no opportunity to act in either candidate arm. The summaries alone do not identify the cause of the immobility or show that all non-translating steps were contiguous. |
| 031 | D: 20 captures, two late, alive at 1,024. L: 14 captures, 16 realized changed turns, exhausted at 742. | The non-learning candidate can hunt successfully. Experience changing the route does not guarantee a better outcome. |

L survived in 007, 008, 020 and 029, with 24, 18, 23 and 20 captures respectively; all four fed late. D survived in 012, 017, 024 and 031. Equal survivor counts masked different life histories. Across all cases L averaged 8.625 captures versus 2.750 for the inherited R and 7.594 for D. The paired L–D capture difference was +1.031 (nominal 95% interval −1.781 to +3.875); the reserve difference was also unresolved. Survival and late feeding in L were each 4/32 against floors of 16/32.

## Inspecting the exact events locally

The [checkpoint reader](exploratory_exp006_traces/inspect_traces.py) reads the retained autonomous records on the original Windows machine, checks compressed-file hashes against the published manifest, and writes a **separate** HTML report. It imports no simulator. From the repository root, choose a new output filename outside the experiment directory:

```powershell
python docs/v0_4/exploratory_exp006_traces/inspect_traces.py --out "$env:TEMP/seed-exp006-trace-review.html"
Start-Process "$env:TEMP/seed-exp006-trace-review.html"
```

The maps mark realized memory-changed turns by transition. The tables show both costly obstacles' visible bins, body gaps, solver-hit steps around each turn and the next capture. A second table locates runs of at least eight active steps with no translation, preserving actual rotation and forward commands. These post-hoc inspection windows are aids to finding events, not new learning criteria. The local checkpoints were not available during this review; no event-level avoidance labels from this tool are reported here.

## Closure and next engineering question

EXP-006 is closed on its original cohort. It demonstrated that an organism's prior experience can change its physical action and that some individuals sustained autonomous hunting under this architecture. The controlled probes remain exploratory because engineering and evaluation streams overlapped in cases 000/001; autonomous streams were disjoint. These observations do not reverse the [audited decision][audit] or establish general food recognition.

Carry forward **corner and head-on immobilization** as a distinct engineering issue. Start with the onset of the 030 corner stall and the reported frontal encounters in 007/026: did perception fail to offer a choice, did the motor command continue forward, or did a valid turn fail under collision resolution? Compare the issued and realized movement and separate wall, triangle and octagon hits. The narrow frontal mouth and alignment-dependent approach are relevant hypotheses, not established causes of immobilization. Any correction belongs to a new versioned test, without widening the capture envelope or changing the EXP-006 seal to improve past outcomes.

[data]: ../../v0_4/experiments/exp_006_feeding_conditioning/results/2b5e2158c3ea350412f6c0e0dda09b12e817ad5379b306826d9012fb1163384b/analysis.json
[audit]: ../../v0_4/experiments/exp_006_feeding_conditioning/PROVENANCE_AUDIT.md
