# Seed Model v0.5 · After the last barrier

Local exploratory plan, 14 December 2026. Written before collecting outcomes. No external registration or official experiment number.

## Question

Does the path in clear water preserve information about the geometry of an earlier obstacle field? A shape-specific prediction is that a larva preferentially avoids the position where the movable square actually stood, relative to the alternative position. A general difference in trajectories has a weaker interpretation.

## Layout and assignment

Use 64 new, matched sets G00–G63, with one simulated larva per arena. Each set starts three histories from exactly the same body, reserve, heading, learned state, prey and private random streams. Use the v0.5 EXP-004 organism, fixed body, Y profile (0.75 usable plus 0.25 yolk), maintenance of 1/256 per step, two stationary prey and eight absent steps after a catch. Start at (5,5) in a 10 by 10 arena. The food hue and mirrored orientation are balanced in blocks of four. All trials keep the exterior walls.

The same two squares at x = 3.8 and 6.2 share a horizontal line 1.4 units above or below the center. Move just the middle square at x = 5. In H it completes a horizontal row. In T it reflects across the center to form a triangle. C always has clear water. Each square has side 0.70, blocks the body and occludes rays. Both food sources are on x = 5, one on either side, 2.35 to 3.85 units from center. Use the same hash-based sequence by phase and replacement ordinal on both sides, with a matched initial distance. Catches can change later availability. Never reveal the condition to the organism.

## Branches

- Original histories T, H and C run through 192. This cut keeps all larvae available for the same 64-step test even if they catch nothing. Remove all internal squares and refresh both prey together in every branch. Keep bodies, reserve, memory, reflexes and random streams. Continue until exhaustion or step 1,024. The first open-water decision is 193.
- Primary memory test. Copy the same C checkpoint twice. One copy receives T's acquired state and one receives H's. The acquired state is exactly the last food-place record and the learned hue/action associations with eligibility trace, including absent records. Compare with unmodified C. Keep all other recipient fields fixed. Continue learning. Also exchange just place or just associations for 64 steps to assess sensitivity. This tests transferable memory. Direct releases include starting position, working state, hunger and history.
- Order check. At 96, fork T into H (TH) and H into T (HT), without changing food, bodies or controller. If the new square would overlap the body, mark that order unavailable before any outcome and never relocate the larva. Remove all obstacles at 192 as above. Keep both original histories regardless. Compare orders where both switches are possible. This check is secondary.

## Readouts

The primary window is steps 193–256. For each path, score any entry of the body center from outside to strictly inside each of the two possible middle-square footprints. A start inside is reported separately. Re-entry counts. A crossing is sample based and uses completed poses. The shared flanking sites are excluded.

For T and H donors on a common C recipient, compare the average chance of entering the site occupied in the donor history with the average chance of entering the alternate site. Compute one difference per set as [(T visits T minus T visits H) + (H visits H minus H visits T)] / 2. A negative value favors avoidance. Pair bootstrap with 10,000 whole-set resamples, seed 319264. Report descriptive 95% percentile intervals. Also report the two parts, ties, first changes in command and pose, and how often paths change while retaining the same site scores. Repeat descriptively for original histories, partial transfers and the latest layout in the order check. Tabulate C as a reference, early captures and end survival. Include a sensitivity analysis excluding starts inside either site. No set is replaced.

The observer records proximity without adding cues. An entry rules out perfect avoidance for that individual. A detour alone cannot identify an encoded map. Learned feeding places and hue associations, positioning, transient recovery and differing food access can all influence paths. Draw no conclusion about real animals from this simulation.
