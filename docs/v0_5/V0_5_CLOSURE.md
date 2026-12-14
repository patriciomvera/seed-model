# Seed Model v0.5 · What survives a change of experience?

**Closed on 14 December 2026 · Santiago**  
[Experiment guide](README.md) · [Full EXP-005 replay](https://github.com/patriciomvera/seed-model/raw/0cded0220a3147b696dcb51bcfb0b5289b4bc3dd/v0_5/experiments/exp_005_memory_relay/Seed-EXP005.html) · [L3-035 close-up](https://github.com/patriciomvera/seed-model/raw/7c1c2dfbfa98ab7ef34e6f0818a534cbf66f3c87/v0_5/experiments/exp_005_memory_relay/Seed-L3-035.html) · [Verification and provenance](../../v0_5/experiments/exp_005_memory_relay/provenance/README.md)

**A feeding experience can affect a later movement even after the remembered place has been replaced.** In the final experiment, only A encountered obstacles. The experimenter copied food records from A to B and later from B to C. Changing A's environment changed at least one of C's first 64 commands in 55 of 64 matched sets. In 54 sets both B donors passed on a place each had acquired during its own life. C still changed a command in 45 of those sets.

## Evidence across v0.5

| Question | Observation | Limit |
| --- | --- | --- |
| [Do other larvae interrupt a hunt?](../../v0_5/experiments/five_larvae/foraging_analysis/RESULTS.md) | Early captures fell with visible peers in all four pairs. Hiding peers at 20 clean pauses left the next command unchanged. | The pilot cannot establish distraction, recognition or coordinated travel. |
| [Does the first meal decide who survives?](../../v0_5/experiments/exp_002_first_meal/RESULTS.md) | In the visible-peer, random-return condition, the focal larva survived 4 of 20 times in each arm. Survivor identities changed in 17 comparisons. | An opportunity to feed can change outcomes for several competitors. |
| [Do reserves change what gets stored?](V05_OBS_001_MEMORY_AND_ACTION.md) | In E14 the two larvae followed the same path before a return. Changing the remembered coordinates changed a turn and one survival outcome. | E14 was selected after inspection. |
| [Can the larva feed after a memory exchange?](../../v0_5/experiments/exp_004_crossed_lines/RESULTS.md) | Of 120 recipients, 99 recovered rapidly. Six survived only after the exchange and nine only with their own memories. | Resumed feeding leaves open whether the larva learned the feeding axis. |
| [What persists after obstacles disappear?](../../v0_5/analyses/obstacle_transfer/README.md) | Food locations and an unfinished recovery turn could influence later movement. A narrower search sometimes delayed feeding. | A loop around a former barrier site is insufficient evidence of an obstacle map. |
| [How often did the E14 survival effect recur?](../../v0_5/experiments/exp_005_memory_relay/results/transfers.csv) | Among 128 fresh worlds, 86 qualified. For the up-front recipient, R002 and R078 survived only after the coordinate swap and R044 survived only with its own coordinates. | The 42 ineligible worlds received no primary intervention. Three switches leave the direction of any general benefit uncertain. |
| [Can an earlier environment affect a third larva?](../../v0_5/experiments/exp_005_memory_relay/RESULTS.md) | C changed a command in 55 of 64 sets. In 52 sets the paths separated by more than one body length within 64 steps. | Researchers aligned birth frames and transferred records. Genetic inheritance and spontaneous communication remain untested. |

## What C used later

The [one-step checks](../../v0_5/experiments/exp_005_memory_relay/results/probes.csv) reused the same sensory input and random draw. We removed records from one decision, discarded the modified branch and returned to the original life.

Between steps 65 and 256, imported records were still available in only 14 of 12,288 decisions. Removing them changed nine commands. Removing records last updated by C changed 6,615 commands across all 64 sets. Those records were available on 11,203 steps. The two availability counts can overlap. A cue updated by C can retain part of an older association. The result shows how the available records changed during life. A learned preference for personal experience remains an open question.

## L3-035 · Two turns within reach of food

The violet larva entered approach mode twice. The movement selector assigned a 95% probability to advancing, and both draws exceeded the threshold. The larva turned in place. Replacing only the first draw produced a capture at step 255. Replacing only the second produced a capture at 256. The unmodified larva caught a different prey at 281.

[Inspect the decision code](../../v0_5/experiments/exp_005_memory_relay/two_turns.py) or [watch the three paths](https://github.com/patriciomvera/seed-model/raw/7c1c2dfbfa98ab7ef34e6f0818a534cbf66f3c87/v0_5/experiments/exp_005_memory_relay/Seed-L3-035.html). The original study ended at 256. The two interventions and later continuation are exploratory. Only the observer had access to the alternative outcomes. The case illustrates a stochastic decision under a reproducible rule.

## Boundary between v0.5 and v0.6

**The body in v0.5 stays fixed.** The EXP-005 [geometry exporter](../../v0_5/experiments/exp_005_memory_relay/morphology.py) uses the [simulator body](../../v0_4/seed_model/embodiment.py) for the contact outline, both eye positions and the mouth. The [geometry tests](../../v0_5/experiments/exp_005_memory_relay/test_morphology.py) compare the drawing against the physical polygon, including a second body profile. Colors, marker sizes and camera motion are presentation choices. Earlier illustrative silhouettes remain in their historical replays.

The first growth study should preserve that connection between code and animation.

1. **Configure each larva.** Give the starting dimensions, eye and mouth parameters, growth rule, units and parameter sources a versioned profile. Keep the arena and prey dimensions in world units. The current prey radius depends on body length, so separate those quantities before varying length.
2. **Update the simulated body.** At an explicit transition, development computes the new dimensions and the energy budget records the cost. Use the same resulting geometry for sensing, occlusion, contact, movement and capture. A change in capacity must never register as food intake.
3. **Record every change.** Save the starting profile and each change with its effective step and individual identifier. A replay must reconstruct the body used by that transition. Changing camera zoom or playback speed must leave all physical measurements unchanged.
4. **Test the fixed-body control first.** With growth disabled, recover the v0.5 reference behavior. Compare a shared schedule with growth funded by each larva's own energy under matched food opportunities. Track actual feeding, body size, hunger and survival separately, including deaths before later observations.

Growth rates and biological time units remain open. The [development plan](README.md#development-during-a-lifetime) describes the profiles and calibration questions. The organism's own counterfactual reasoning, learned value of future options and recognition of individuals also remain open.
