Task: Seed Model v0.3 — integrated static foraging and foundations for controlled memory comparisons

Work directly on main, as agreed. Preserve unrelated changes and all historical code, contracts, and scientific records. Follow AGENTS.md. All new or modified project content, code, comments, tests, runtime messages, and commit messages must be in English.

Use the current repository as the source of truth. The last reported checkpoint was 63d129d2ed8ee2da4cd050c773530b4796ff560d; inspect subsequent changes if present rather than resetting to that checkpoint.

Objective

Complete the smallest integrated static foraging environment needed before implementing acquired memory. Start with uniform food as the engineering reference, while making food energy yield and availability independently configurable. Document how later comparisons will isolate memory effects and interactions with the environment.

This task implements infrastructure and engineering checks. It does not implement memory, select a winning architecture, or run scientific experiments.

1. Read the current implementation and contracts

Read:

- AGENTS.md and applicable local instructions.
- docs/v0_3/README.md.
- docs/v0_3/EXPERIENCE_MEMORY_DECISION_CONTRACT.md.
- v0_3/README.md and the relevant package, configuration, tool, and test READMEs.
- The reuse inventory and the existing energy, food, lifecycle, perception, collision, randomness, and ROM implementations and tests.

Confirm which integration gaps still exist. Reuse completed work. Preserve the distinction between the historical food-memory probe and the separate innate-closure condition.

2. Record the agreed comparison structure

Create docs/v0_3/SCENARIO_COMPARISON_PLAN.md, or update an existing equivalent document without creating competing canonical sources. Link it from the experience contract and relevant READMEs.

Describe this planned progression:

- S0: stationary food at fixed sites, with explicitly defined reappearance when enabled; only the agent moves.
- S1: food appears at randomly selected locations and remains stationary while available. Random appearance does not mean teleportation during pursuit.
- S2: moving food that must be captured.
- S3: moving food together with moving non-food distractors.

Energy yield and availability are independent dimensions applicable to every scenario. Low-yield abundant food versus high-yield rare food is one joint condition, not a separate scenario or an expected universal preference.

Keep uniform food as the initial reference. Future comparisons should distinguish yield-only changes, availability-only changes, and their combination. Specify whether abundance means initial count, density, reappearance interval, or another explicit mechanism; these are not interchangeable. Record changes in total supplied energy rather than silently confounding them with food quality.

Preserve multiple memory families and configurations as the eventual comparison target. Bounded associative memory remains a provisional first candidate, not a final architecture selection.

Document the requirements for later causal comparisons:

- Compare memory conditions within the same world condition while holding body, sensors, instinct, initial resources, action authority, and other learning components constant unless one is the declared intervention.
- Design a matched memory-disabled condition within the eventual decision mechanism. Comparing different selectors and different memories simultaneously cannot isolate a memory effect.
- Distinguish memory architecture from capacity and computational or energy costs. Declare the budget-matching rule rather than treating equal entry counts as equal resources.
- Use independent replicated lifetimes and controlled, reproducible environment realizations. A shared seed alone does not ensure comparable external randomness if controllers consume RNG differently.
- Separate configuration selection from held-out evaluation. Account for repeated observations within a lifetime; transitions are not independent organisms.
- Study interactions after simpler contrasts. Changing one factor at a time is useful for diagnosis but does not establish that the factors act independently.

Define the intended future report, without creating a reporting framework now: outcomes by world and memory configuration; independent replicate counts and uncertainty; survival, first and repeated captures, time and energy costs, and memory resource use. Distinguish encounter opportunity, choices between available alternatives, and consumption totals. Frequent consumption of abundant food alone is not evidence of preference.

Keep these expectations conditional and falsifiable. Do not prescribe preference for the highest-yield food, infer memory use from survival alone, or make 100% success an engineering acceptance criterion. Repeated feeding while remaining on a respawn site is not evidence of learned navigation.

3. Implement the integrated static transition

Build one small transition API from existing v0.3 components. Keep the independent seed_model package free of v0.2 runtime imports and sys.path dependencies.

Implement and document this causal sequence:

- Construct the current allowed local observation and body signals from the current simulation state.
- Obtain an issued action through the existing local ROM wrapper, or accept an externally supplied action for deterministic engineering checks.
- Resolve movement and collisions using the existing physical model.
- Resolve eligible food contacts and consume each available food instance at most once.
- Apply the documented metabolic and feeding update, determine exhaustion, and update availability according to explicit timing rules.
- Construct the next observation and body state.

Retain the experience contract's provision for future memory updates only after the completed transition. Do not add a memory interface or implementation now.

Add available food to the local raycast scene. Preserve binocular ordering, occlusion by nearer objects, and the full_strip_v1 preprocessing contract. Food must be physically reachable for feeding; do not accidentally turn its visual geometry into an impassable obstacle. Document the food geometry and contact convention used.

Separate organism-accessible signals, simulator state, and observer records. Global pose, food IDs, energy-yield metadata, schedules, layouts, target distances, and realized displacement must not enter the controller observation. The agent may receive only the already permitted local sensory and body signals and its own issued actions.

Do not add a new sense, privileged food-type channel, or hardcoded preference. Document that future learned food-quality choices require distinguishable permitted cues or usable experience context. If cue-to-yield associations are introduced later, they must be controlled separately from visibility and capture difficulty.

Keep the historical ROM decision logic and bounded working state intact. This task does not introduce memory-versus-instinct arbitration.

4. Separate food yield, availability, and body capacity

For the integrated loop, implement a finite, configurable energy gain per consumed food instance, capped by the body's energy capacity. Keep the existing reserve bounds and other inherited parameters identified as engineering references. Use simulated energy units; do not claim biological calorie calibration.

The inherited restore-to-full feeding behavior must remain distinguishable from the new additive update. Preserve an explicit historical reference where needed and document this intentional difference. Do not claim behavioral equivalence between the two feeding rules.

Specify metabolic charging, feeding, clamping, and exhaustion order, including a transition where the remaining reserve is nearly depleted. Record metabolic cost, offered food energy, absorbed food energy, and final reserve for the observer. The controller must not receive the observer's accounting breakdown or unabsorbed food value.

Provide a small uniform-food reference configuration and deterministic fixtures with unequal yields. These values are engineering examples, not selected scientific parameters.

Keep availability separate from yield. Support explicit initial food placements and depletion. For repeated feeding, provide only a minimal optional deterministic reappearance rule at the same fixed site, with a declared delay. No random spawning or moving objects in this implementation.

Make reappearance boundaries explicit: an instance consumed during a transition cannot feed the agent repeatedly in that same transition. Define deterministic handling of simultaneous contacts. Food availability and reappearance state belong to the simulator, not to the organism.

Feeding must not reset the lifetime, controller working state, or controller RNG. A new lifetime must start with independent state and must not mutate a previous lifetime. Define terminal behavior explicitly; exhausted organisms must not resume acting or feeding without an explicit reset.

Keep RNG ownership explicit. Environment randomness must not depend on controller or future memory RNG consumption. Do not build a stochastic scheduling framework for this static task.

5. Add focused engineering verification

Extend the existing tests with small deterministic checks for:

- Visible, occluded, depleted, and reappearing food in the local observation, with no observer metadata exposed.
- Movement, collisions, contact, one-time consumption, and the next observation in a complete transition.
- Uniform and unequal food gains, saturation, metabolic cost, and near-exhaustion ordering.
- Simultaneous contacts and deterministic reappearance boundaries.
- Feeding continuity, terminal behavior, and independent lifetime reset.
- Controller input boundaries and unchanged ROM behavior for identical permitted inputs, working state, and RNG state.
- Reproducibility from the same initial configuration and owned RNG states.

Retain the existing package independence, ROM equivalence, and full_strip_v1 checks. Reuse historical comparison fixtures when relevant; do not modify or execute historical campaigns. Use synthetic preprocessing inputs and download no model weights.

Run the v0.3 test suite and only additional targeted checks justified by the changed dependencies. Distinguish exact equality from numeric tolerance. These checks validate implementation, not learning, memory utility, or V03-H1–H4.

6. Document and deliver

Update the experience contract, reuse inventory, and relevant READMEs to distinguish implemented behavior, intentional changes from inherited feeding, engineering checks, and pending scientific work. Include a minimal installation and transition example; avoid adding a campaign runner or notebook.

Keep these limitations explicit: acquired memory, decision arbitration, S1–S3 execution, real encoder and latent-lineage validation, and predictor/integrator integration remain pending. This static foundation is not the complete historical v0.2 organism or the finalized experimental memory-disabled control.

Identify the next task: implement a first bounded memory candidate and its matched decision control under the experience contract, after settling the cues and experience it can use. Preserve the ability to compare additional memory candidates later.

Review the diff, check modified local Markdown links, run the relevant tests and git diff --check. Make small commits and push main normally. Resolve remote divergence without overwriting work; report any conflict that requires a substantive decision.

Report implemented components, changed files, intentional behavioral differences, test commands and results, pending limitations, final full SHA, and push status. Do not report scientific outcomes from engineering fixtures.

Stop after this foundation and its documentation are complete. Do not add memory algorithms, an optimizer, parameter sweeps, new sensory channels, moving-world implementations, or scientific campaigns.
