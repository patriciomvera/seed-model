# Task: Seed Model v0.3 — internal orientation, acquired food-place memory, and EXP-003

Suggested repository location: `docs/v0_3/tasks/SEED_MODEL_V0_3_EXP_003_NAVIGATION_TASK.md`.

Known starting reference: `7308ec91df8387498141875976ba2ae87dbdb72f` in `patriciomvera/seed-world-model`.

## Authorization and objective

Implement and verify the capabilities below, document why the organism is changing, then define, freeze, execute, analyze, and report one bounded S0 experiment. The user authorizes completion through the experiment and a normal push to `main`; do not stop after implementation or request another confirmation to run the declared evaluation.

Work directly on `main`. Inspect applicable `AGENTS.md` instructions and actual local/remote state, preserve unrelated changes and compatible newer work, and use English for code, documentation, tests, reports, and commits. Do not reset the repository to the reference SHA. Use small commits and normal pushes; resolve remote divergence without overwriting work.

The architectural change is deliberate: give the organism a minimal bodily motion signal, an internal reference frame, a bounded innate escape response, and the ability to acquire and revisit a place associated with an experienced energy gain. Biological fidelity is not a prerequisite. Ideal odometry and an internal coordinate are explicitly authorized engineering abstractions.

The earlier exclusion of all realized displacement from organism inputs, and the restriction of all memory influence to visible-candidate ranking during approach, are superseded **for the new opt-in controller** as specified below. Preserve the historical controller and its contract as the legacy reference. Do not treat an already authorized contract change as a reason to leave this task unfinished.

## 1. Document the reason for adding these capabilities

Read the current v0.3 design record, experience-memory-decision contract, scenario comparison plan, reuse inventory, instinct documentation, implementation, tests, and both existing experiment protocols and reports. Locate files in their current repository paths.

Create `docs/v0_3/ORIENTATION_AND_FOOD_PLACE_MEMORY.md` and link it from the canonical v0.3 documentation. Explain the following distinctions:

- EXP-002 showed substantially more retrieval and action influence with candidate-local associations, without an aggregate reserve-maintenance advantage in its fixed S0 condition. Each arm had 62/64 organisms alive at the horizon.
- The existing association keys contain no remembered place, and their authority cannot direct the organism toward an out-of-sight location. More association hits therefore do not establish navigation.
- A subsequent reconstruction of EXP-002 cases `013`, `015`, `051`, and `058` found long stationary corner episodes in the six terminal arm-lifetimes, with avoid-mode turning and continuing energy loss. This motivates a generic recovery reflex. It does not establish that orientation explains every unfavorable outcome.
- The reconstruction matched the twelve published per-life reserve endpoints and the available smoke records. It did not establish full equality with the original compressed evaluation traces, which were unavailable to that review. Verify relevant records against repository artifacts where available; do not silently strengthen the historical claim.
- A new sensory capability, a hard-coded escape response, and a hard-coded return policy increase the organism's installed capabilities. The remembered destination is acquired during life. Distinguish that acquisition from the navigation algorithm supplied by the designer.

Use these as computational antecedents, with precise attribution:

| Source | Relevant contribution and reuse boundary |
|---|---|
| [Virtual Fly Brain: central complex](https://www.virtualflybrain.org/docs/anatomy-diagrams/anatomy-of-the-central-complex/) and [Hulse et al., 2021](https://elifesciences.org/articles/66039) | Anatomical and connectivity context for navigation and action selection. VFB is a knowledge resource; do not describe it as a drop-in Seed navigation module. |
| [Goulard et al., 2021](https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1009383), with [author code](https://github.com/RomanGoulard/ModelCX_code-data) | A model connecting innate and learned landmark guidance, compass-related processing, and steering. Use relevant principles; Seed's Cartesian implementation is our abstraction, not a replication of this neural model. |
| [InsectRobotics/path-integration](https://github.com/InsectRobotics/path-integration), accompanying [Stone et al., 2017](https://pubmed.ncbi.nlm.nih.gov/28988858/) | A computational reference for heading, self-motion integration, and steering. This is related insect/bee work, not a VFB-owned fly module. |

Inspect the relevant small source modules/equations before deciding what to reuse. Record whether reuse is conceptual, an equation adaptation, or copied code. For copied portions, record source commit/path and applicable license. Prefer a small implementation of the published computational idea over importing a GUI simulator or an entire neural model. VFB/MCP connectivity is optional research support, not a runtime dependency or an implementation blocker.

## 2. Add a versioned bodily signal and internal frame

Keep the historical ROM implementation/default behavior intact. Add separately identifiable, opt-in components; use clear names such as `bodily_motion`, `orientation`, `recovery`, and `spatial_memory`, adapting to existing package conventions. Avoid a general controller framework refactor.

Separate these state categories in code and documentation:

1. Simulator-owned physical pose, geometry, food availability, and schedules.
2. Organism-owned orientation state and bodily motion feedback.
3. Bounded innate working state, including recovery and return-bout execution state.
4. Acquired associations and the acquired food-place anchor.
5. Observer history and diagnostics.

At birth, internal position is `(0, 0)` and internal heading is `0`, relative to the organism's initial body orientation. Neither is an absolute world reference. After each resolved transition, the simulator supplies an explicitly declared **ideal bodily motion measurement**:

- Actual translation expressed in the body's **pre-transition** axes.
- Actual signed rotation during that transition.

Deriving these measurements from simulator poses is allowed. Keep that conversion in the simulator/sensor adapter; do not pass the physical pose or simulator state object to the controller. With `R(theta)` denoting a planar rotation, integrate:

```text
p_next = p_current + R(theta_current) * measured_body_translation
theta_next = wrap(theta_current + measured_rotation)
```

The body-frame translation already includes the effect of the simulator's turn-before-translation convention. Do not apply that rotation twice. Use collision-resolved, weakness-adjusted movement, not the intended forward command. A blocked translation leaves internal position unchanged while a real turn updates heading.

The new controller may use the integrated internal position/heading, these completed bodily measurements, its issued actions, current local rays, energy/hunger, and its own bounded state. It still receives no food coordinates, food IDs, availability, future schedules, world dimensions, obstacle map, observer records, or true target vector. A vector computed from its own acquired anchor is permitted.

Document ideal precision and absence of sensor noise/drift correction as modeling assumptions. Do not implement visual odometry, a neural ring attractor, or a global localization service in this task. This odometry integrator is distinct from the still-pending v0.2 predictor/integrator integration.

## 3. Add bounded innate recovery from failed locomotion

Implement a generic response to repeated attempted locomotion without effective translation. Detection uses previous issued commands, bodily movement feedback, and bounded recent working state. It must not query a global corner coordinate or recognize an EXP-002 case ID.

Use a short finite blocked-progress counter and a finite recovery bout that commits to a turn direction instead of reversing at every avoid decision. Prefer the existing motor support, including its turn limits and forward commands. Preserve collision resolution, weakening, and metabolic cost. Do not teleport, alter food contact, provide free motion, or reset the organism.

Select one simple deterministic rule and document its exact blocked-progress threshold, number of consecutive observations, turn-sign tie rule, bout limit, exit-on-progress rule, and retry behavior. Set values through small geometric engineering fixtures, not a parameter search over survival outcomes. No new recovery RNG is needed if a deterministic rule suffices.

Recovery is a new innate motor capability. Its active, finite turn commitment takes priority over the ordinary avoid turn that caused the oscillation; physical collision protection remains in force. Ordinary avoidance resumes when recovery ends. Merely placing recovery below an always-active avoid rule would leave the observed failure unresolved.

A nonempty recovery state must survive ordinary feeding and reset independently at birth. The state stores only a fixed number of counters/signs/scalars, not a trajectory.

## 4. Add one acquired food-place anchor and functional return behavior

Implement the first spatial candidate as **one replaceable anchor**, not a map or a route history. This is a minimal first configuration, not a claim that one anchor is optimal.

Acquisition rule:

- Start empty at birth.
- Use the existing experienced outcome `energy_after - energy_before`.
- After a strictly positive outcome, store the organism's **updated internal position**, that experienced outcome, and its acquisition/update age. Replace the previous anchor deterministically.
- In the current S0 energy model, a positive net energy change indicates an experienced energetic benefit. Do not read the contacted source's identity, center, nominal yield, or respawn timer to construct the anchor.
- Keep the rule's limitation explicit: a meal that produces zero net reserve change at saturation does not refresh the anchor. No claim of innate food classification follows from this trigger.

Use a maximum anchor age of **256 completed transitions** for this first configuration, measured since positive-outcome acquisition. This is a declared engineering choice, separate from the associative memory's existing age limit of 12. At the inherited metabolic decrement it corresponds to the nominal depletion period of a full reserve without feeding; it is not an empirically optimized retention period. Retrieval alone never refreshes either memory. Count the anchor's logical storage separately; this experiment is not matched for total memory capacity.

The return policy must actually influence actions when no compact target is visible. Use the vector `anchor_position - internal_position` and current internal heading to generate a legal directed action. Do not obtain a route or direction from the world. Keep the current energy-derived hunger rule; do not add a clock or a newly tuned hunger threshold for return. Return is an additional way to pursue the existing food-seeking priority when current sensory approach cannot supply a target.

Use this arbitration order in the new controller:

1. Terminal state: no further action.
2. Triggered/active bounded recovery.
3. Ordinary local obstacle avoidance.
4. Visible compact-candidate approach, with the existing associative ranking when enabled.
5. An eligible remembered-place return/search bout.
6. Existing pursuit persistence and exploration fallback.

Thus memory can supply a direction outside visible approach while remaining subordinate to bodily safety. It does not change the instinct's survival objective. When a remembered location produces no renewed benefit, the organism must be able to abandon it.

Bound a return attempt to **64 completed transitions**, including interruptions by higher-priority rules. Positive energetic evidence ends/replaces the attempt and refreshes the anchor. Arrival is not automatically success: provide a bounded local reacquisition/search phase within that same budget, using local signals, before treating the attempt as unsuccessful. Declare the arrival tolerance and search behavior before evaluation. They must use body/motor geometry and the internal anchor, not a source's true radius or location. The attempt must be able to run across a temporary food absence without reading the respawn schedule.

On an unsuccessful attempt, invalidate the anchor and resume the ordinary controller until new positive evidence is acquired. This simple revision rule avoids endless obedience to an obsolete target. The local search and return policy are installed rules; no learned route, food identity, or calorie preference is being claimed.

Keep the existing candidate-local association representation, quantization, update equation, trace, expiry, and eviction unchanged. Call post-transition association completion exactly once. Credit only an actually issued associative approach key; an overridden approach proposal must not be inserted into the trace. Existing eligible older trace occurrences may still receive delayed credit under the unchanged rule.

Evaluate the legacy proposal once per transition. Define how executed recovery/return affects ROM pursuit working state; clear stale pursuit state on such overrides rather than retaining a trace for an action that was never issued. Keep proposals, issued actions, and their state transitions distinguishable. Do not advance state or RNG through extra diagnostic decisions.

Use this causal order:

```text
activate due food -> observe -> retrieve prior state and arbitrate -> issue action
-> resolve movement/contact/energy -> deliver bodily motion and energy consequence
-> integrate orientation -> update executed-action associations and food-place anchor once
```

All state persists through feeding. Birth resets orientation, recovery, return state, associations, and anchor independently. Process the final exhausted transition's consequences once; do not act after exhaustion.

## 5. Verify the mechanism and preserve historical behavior

Add focused deterministic tests that address real integration risks:

- Correct odometry for straight, turning, weakened, partially blocked, and fully blocked movement; angle wrapping; and no double rotation. State the numerical tolerance.
- Equivalent internal updates/actions under a rigid change of the world's reference frame when observations and bodily movement are equivalent. Rotating/translating world coordinates must not reveal an absolute frame to the new controller.
- Recovery detects lack of progress, commits a direction, exits on restored movement, and has bounded working state. Exercise all four corner orientations and ordinary movement that should not trigger recovery. Verify geometric escape, not a desired scientific survival rate.
- Empty anchor at birth; positive-outcome acquisition at post-movement internal position; deterministic replacement, expiry, unsuccessful-return invalidation, and independent lifetime reset. Feeding must not erase working or acquired state.
- A continuous, controller-executed history acquires an anchor and later changes an out-of-sight action toward it. Show actual geometric return and reacquisition in a controlled fixture, including temporary absence and a permanently unsuccessful return. Synthetic setup/inputs are engineering evidence, never evaluation data.
- Recovery and avoidance preempt return; visible approach keeps its declared authority; return cannot bypass collision/energy rules. No nonexecuted approach key receives new credit. Final updates and delayed credit occur once.
- With spatial memory empty or disabled, the corresponding new controller produces the same actions, state, and RNG consumption as its matched nonspatial control. With every new capability disabled, preserve the legacy path.
- Instrumentation enabled versus truly disabled does not change decisions, organism/environment state, or RNG. An unused instrumentation argument is not evidence of neutrality.
- Import independence and existing historical preprocessing/controller safeguards remain valid.

Replay EXP-002 evaluation case `000` for its three historical arms under the compatibility path and compare canonical saved scientific records, excluding only explicitly identified nondeterministic execution metadata. Keep the existing EXP-001 compatibility safeguards. Do not rerun an entire historical campaign or edit old results.

The four previously inspected EXP-002 cases may be used for bounded diagnostic reconstruction and corner fixtures. They are development evidence, not held-out EXP-003 organisms. Keep new diagnostic outputs outside frozen EXP-002 directories, and qualify case IDs by experiment and phase.

Do not turn the current task into a general framework rewrite or a tuning exercise. Resolve implementation defects exposed by these checks, then proceed to the authorized experiment.

## 6. Define EXP-003 with four paired arms

Create `v0_3/experiments/exp_003_s0_navigation/` with an experiment-specific protocol, full configuration, manifests, runner, analysis, report, and results. Reuse suitable EXP-002 runner/analysis logic by provenance without modifying its frozen files.

| Arm ID | Recovery and ideal bodily orientation | Candidate-local associations | Acquired food-place anchor and return |
|---|---|---|---|
| `legacy_rom` | Off; historical disabled path | Disabled | Disabled |
| `recovery_rom` | On | Disabled | Disabled |
| `recovery_local` | On | Enabled | Disabled |
| `recovery_local_spatial` | On | Enabled, same settings | Enabled |

The three recovery arms share the same body signal, odometry implementation, recovery rule, and arbitration code. Without spatial memory they cannot use an unacquired food destination. Disable acquisition, retention, and navigation in nonspatial arms, not merely the output label. All legacy/default modes remain available for historical reproduction.

The primary comparison is **`recovery_local_spatial - recovery_local`**: the incremental effect of adding an acquired place anchor and its return policy to the otherwise matched contemporary organism. It evaluates that capability package, including its extra state and motor authority, not representation quality at equal memory budget.

Prespecified secondary comparisons:

- `recovery_rom - legacy_rom`: the new recovery capability with its bodily sensing support.
- `recovery_local - recovery_rom`: existing candidate-local associations on the new innate baseline.
- `recovery_local_spatial - recovery_rom`: the combined memory contribution on that same baseline.

A separate scene-memory arm is not required: EXP-002 already compared the two associative representations, and EXP-003 asks a different question. Do not attribute the recovery benefit to memory or claim that this design independently estimates every internal component's effect.

## 7. Preserve EXP-002 ecology and use a fresh bounded cohort

Copy the ecological/body configuration from the frozen EXP-002 definition and verify every shared field. In particular:

- World `12 x 10`; inert equilateral triangle at `(4, 5)`, circumradius `0.45`, orientation `0`.
- Food sites `(5, 3.5)` and `(6, 6.5)`; radius `0.4`; uniform finite yield `0.25`; initially available; fixed-site reappearance delay `8` under the inherited resolver convention.
- Same morphology, local binocular rays, visual-only food geometry, collision rules, motor limits, weakening, and finite additive/capped feeding.
- Initial energy `0.75`; metabolic decrement `1/256`; horizon **512 completed transitions** or terminal exhaustion.
- Initial x uniform `[1.8, 2.2]`, y uniform `[4.8, 5.2]`, heading uniform `[-10, 10]` degrees.
- **64 independent cases**, 32 base and 32 reflected about the horizontal midline using EXP-002's exact convention. Draw each case independently; do not count reflected twins of a single draw as independent organisms.
- Four arms per case: **256 evaluation lifetimes**. Every life starts with newborn state and empty acquired memories.
- Candidate-local settings unchanged: capacity `16`, trace horizon `3`, trace decay `0.5`, learning rate `0.5`, retention maximum age `12`, distance maximum `20`, distance bins `8`, bearing bins `12`, width bins `8`, energy/forward bins `4`, and inherited pooling configuration.

Use root seed `2026091503` and analysis seed `202609150301`. Derive initial-state and controller seeds with distinct `exp003/evaluation/...` and `exp003/smoke/...` namespaces and the case index. Freeze concrete seed integers, initial poses, reflection assignments, and arm order in manifests. Preserve integer precision. All four arms of a case start with the same controller RNG state but own independent generators and all mutable state.

Use two separate smoke cases, one per stratum, capped at 32 transitions for each arm. Replay one of these smoke cases for all four arms with instrumentation genuinely disabled. These twelve short smoke executions are excluded from evaluation. Test actual seed/record disjointness from evaluation and from prior experiments; different labels alone are insufficient.

Retain every planned evaluation draw. Check structural validity without rejecting a valid difficult start or selecting on memory opportunities. Consumption and reappearance timing can diverge endogenously after arm behavior diverges.

Keep EXP-002 as a historical table/figure comparison using its reported definitions. EXP-003's new draws are not pair-matched to EXP-002 case numbers. Pairing and causal comparisons are within EXP-003. The preserved `legacy_rom` arm provides a contemporary historical-policy reference under the same ecology; do not pool the experiments or claim a paired cross-experiment treatment effect.

## 8. Freeze outcomes, diagnostics, and figures before evaluation

Primary per-life endpoint: the EXP-002 restricted mean energy reserve:

```text
H = 512
R = sum(post_transition_energy[t] for t = 1..H) / H
```

Initial energy is excluded; use zero only for the unobserved remainder after terminal exhaustion. Do not execute or fabricate post-terminal transitions. Maximum reserve remains `1`. Use all 64 cases for the paired primary contrast, regardless of whether a return was attempted.

Report the mean paired primary difference, median, positive/zero/negative case counts, and a descriptive 95% percentile bootstrap interval. Use 10,000 whole-four-arm-case resamples within the two reflection strata, fixed equal stratum weights, the frozen analysis seed, and NumPy's linear quantile method. Apply the same case resamples to the secondary contrasts. Transitions, meals, and arms are not independent replicates. This is a prospective exploratory experiment informed by earlier work, not a powered confirmatory study.

Secondary bodily outcomes: restricted lifetime; alive-at-horizon and terminal-at-horizon separately; first feeding and never-fed cases; feeding transitions versus food instances consumed; offered/absorbed energy; final energy; total actual path length; longest stationary episode and total blocked-motion transitions. Freeze the stationary/blocked definitions and tolerances before the run, distinguishing translational stasis from rotation and from deliberate local search.

Preserve a compact observer-only record for every executed transition containing enough information to recompute the outcomes and render trajectories:

- Physical x/y/heading, internal x/y/heading, and bodily motion feedback.
- Energy before/after, feeding/accounting, terminal state, and available-source geometry/state for visualization.
- ROM proposal, final action, actual motor authority, recovery state/events, and realized motion.
- Associative queries/hits and executed-key updates, distinguishing positive, negative, retained zero, unknown, and not queried.
- Anchor acquisition/replacement/expiry/invalidation, stored internal location and age, return start/interruption/arrival/timeout, and whether an action actually used the anchor.
- Refeeding during a return attempt, distinguished from simple geometric arrival and from incidental feeding elsewhere. Observer food IDs may identify same-source revisits, but cannot become controller inputs.

Never refresh state or call the learner again to log it. Distinguish energy-outcome update objects from actual nonempty credited association updates. Report per-life peak memory usage and its maximum/distribution; a sum of per-life peaks is not a capacity maximum. Separate bodily/orientation state, innate working state, acquired memory, and unbounded observer logs. No new simulated memory-energy charge is introduced.

Generate reproducible scientific figures with standard plotting tools:

1. All primary paired reserve differences, with every extreme inside the plotting range and aggregate uncertainty visible.
2. Mean energy trajectories and horizon-survival summaries for all four arms.
3. Paired trajectories for the **two lowest primary differences and two highest primary differences**, resolving ties by case ID. Show all four arms for the union of selected cases, with fixed world aspect, obstacles, food, start/end, feeding, recovery, and return events. State that selection is outcome-based illustration, not additional inferential evidence.
4. A compact account of the natural chain: acquired anchor -> later return action -> arrival -> renewed energy benefit, including failures and denominators. Do not equate an action change or a same-site revisit with proven benefit.

Use observer reconstruction of internal anchors in world coordinates only for plotting/error checks. The controller never receives that reconstruction. If no return occurs naturally, report that result rather than adding training or cases.

An observed 64/64 horizon-survival result is a sample outcome under this finite horizon, not a guarantee of 100% success or unlimited survival. Improvement, no observed improvement, harm, and ceiling effects are all reportable outcomes; none triggers retuning.

## 9. Freeze, execute, and finish

Before full evaluation:

1. Finish implementation, documentation, protocol, exact new parameter values, manifests, observer schema, analysis, and meaningful engineering tests. Predeclare age/bout boundary conventions and every remaining recovery/arrival/search setting; mark them as engineering choices.
2. Run the relevant v0.3 suite, compatibility checks, and bounded smoke. Include runner tests for the fixed-horizon endpoint, four-arm completeness/pairing, seed separation, and correct event accounting.
3. Commit and normally push the executable definition. Record its full SHA and hashes of protocol, configuration, manifests, and executable inputs after the commit, without a self-referential SHA inside that commit.
4. Verify frozen inputs match; execute all **256** declared lifetimes locally. Include progress reporting from the outset so a foreground timeout does not require changing the frozen runner.

Save a run manifest, runtime/dependency versions, per-life summaries, compressed observer traces, analysis, and figures under EXP-003. Make interruption/resume deterministic using independent life seeds and checked frozen inputs. Do not silently overwrite an attempt or mix results from incompatible executable versions. If a genuine defect requires a change, preserve the affected attempt, document it, freeze the correction, and consistently rerun the same declared cohort as necessary. Do not add cases or tune for a favorable outcome.

Write an English `REPORT.md` answering:

- What was added by design, what was acquired from lived consequences, and what was actually used?
- Did the recovery package reduce stationary traps on new cases?
- Did the spatial capability improve reserve maintenance beyond the matched nonspatial arm?
- What happened to first feeding, revisits, return failures, lifetime, and remaining corner problems?
- How do the results relate to EXP-002 under the shared ecology, and what changed in the organism/input/authority contract?
- What limitations remain, including ideal odometry, one anchor, extra memory capacity, installed steering, abundant uniform food, finite horizon, and absence of new memory-energy cost?

Recompute aggregates from saved records, check complete case/arm coverage, and replay predeclared EXP-003 case `000` once for all four arms to compare canonical deterministic scientific records. Those replays are verification, not additional independent organisms.

Update current READMEs, the experience contract, reuse inventory, scenario plan/status, and hypothesis discussion as needed. Preserve the original V03-H1-H4 wording/history and explain what this experiment can address. Replace stale pending statements where work is now completed. Record source/destination, changes, and verification per reused component. Keep files inside the frozen EXP-001/EXP-002 experiment directories, and their existing errata, unchanged; add cross-links from current documents instead. Shared v0.3 implementation may be extended with the opt-in path while preserving legacy behavior through the compatibility checks.

Review the diff, validate modified local Markdown links, and run `git diff --check`. Commit the task record, implementation, protocol, and results in small coherent steps; push `main` normally. Report conflicts that actually require a decision without overwriting other work.

Deliver: implemented components and rationale, installed-versus-acquired capability table, test/replay results, frozen execution SHA, final full SHA, completion counts, primary and secondary contrasts with uncertainty, historical comparison, trajectory/report paths, remaining limitations, and push status.

Stop after this experiment and report. Do not add parameter sweeps, alternative spatial architectures, full circadian cycles, calorie/scarcity interventions, moving food, S1-S3 campaigns, real encoder weights, predictor integration, or public web/API/MCP infrastructure in this task.
