# Seed Model v0.5 · EXP-004 | Crossed lines

Exploratory paired simulation, 12 December 2026. Parent revision 32d7bf8b2e2f5531becae2f3539d2b7777ec68dc on the v0.5 pilot branch. Earlier experiments, including the E14 place intervention, are known. Record the design before evaluating the new cases.

**Question.** If A has fed along a vertical line and B along a horizontal line, how well does each feed in its original world after the two exchange what they learned?

## Worlds

Use 64 new pairs L00–L63. Generate two cases per partition using the pilot seed generator, exp004-eval-00 through exp004-eval-31, red then green. Use one solitary larva per world. Start both members at (5, 5) in separate empty 10 × 10 squares with identical birth headings, food hue, initial controller state, role-one RNG and allocation RNG within pair. A uses x = 5 and B uses y = 5. Use the same first 53 high bits of SHA-256 divided by 2^53 for matching uniform draws, with UTF-8 keys seed/v05/exp004/L00/heading for a heading over a full circle and seed/v05/exp004/L00/0/0 for a distance in [0.8, 4). Substitute case, source and source-specific appearance ordinal starting at zero. Source 0 has negative offset, source 1 positive. Two stationary prey at birth. After each capture the source is absent for eight transitions, then appears at its next point. The lines are invisible to the organism. The intersection never contains food. Draws match by appearance index, so later availability and times can differ with behavior.

Reuse EXP-003 profile Y with prey immediately available, 0.75 usable energy, 0.25 yolk, basal cost 1/256, 0.25 offered per prey, the inherited body, sensors, L controller, mouth physics, memory updates and terminal rule. Only arena, birth geometry and prey schedule change before exchange. No inherited axis, classifier, growth or forced meal.

## Exchange

Measure original performance over steps 1–512. At the end of 512 save both states before drawing either continuation. If both live, branch each recipient in its own world. Preserve age, usable energy, body, pose, position estimate, working reflexes, ongoing return timer, RNG states, prey and appearance counters. Never rotate or translate a memory between the common birth frames.

| Branch | Acquired state at the fork | Subsequent updates |
| --- | --- | --- |
| own | Independent copy with own memory | Normal |
| swap | Donor associative memory including eligibility trace, and donor food-place record including gain and timestamp | Normal |
| place | Donor food-place record only | Normal |
| no_store | Same exchange as swap | Discard each newly acquired place immediately after the usual update. Leave association, energy and working-state updates intact. |

The last two are mechanism checks. The inherited place register holds one position of the body at a positive net gain. It can expire. Include transfers of absent records and count them explicitly. Run own for any unpaired survivor. Never revive a larva or replace a pair. Stop each branch on exhaustion or after step 1,024.

## Outcomes

Report original survival, captures and energy by axis across all assigned lives. Count both pre-exchange losses and the number of pairs eligible. The primary comparison is swap against own within the same recipient. Define **functional recovery** prospectively as a positive net energy gain in steps 513–576, at least one capture in 897–1,024 and survival through 1,024. Report all components, including slower recoveries and failures. The 64-step threshold equals one prey's nominal maintenance budget. It is a descriptive criterion, not a biological cutoff.

Report first post-exchange capture and first positive gain separately, number of captures over the entire second half and in equal 128-step windows ending at 512, 640 and 1,024. Count zero captures after exhaustion. Report time to first gain among successes with missing events counted separately. Compare paired changes, including directions per recipient, retaining pair as the sampling unit. Report use of donor place before replacement or expiry, first differing issued action, and whether the two regular transfer branches separate. Compare no_store with swap to test a contribution of writing new places after transfer. Treat any additional subgroups as descriptive.

Recovery of feeding, causal influence on a particular action, and learning the orientation of a line are distinct claims. This test can establish the first two in this simulator. A single stored point cannot by itself encode a fitted line. Avoid interpreting similar averages as proof of equivalence or a general claim about biological larvae.
