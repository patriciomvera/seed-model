Task: Seed Model v0.3 — implement, freeze, execute, and report the first controlled S0 memory pilot

Work directly on main. Follow AGENTS.md. Keep all instructions, code, documentation, output fields, reports, and commits in English. Preserve unrelated changes, historical versions, and existing result records.

The reviewed starting checkpoint is 8b333f9a6f8623dd254683987ad4b588fd15d787. Inspect subsequent changes if present; do not reset to this checkpoint.

Authorization and objective

This task authorizes one small scientific pilot, including its local execution and report. Previous engineering-only stopping points do not apply to this newly authorized experiment. Complete the run and analysis in this task; do not stop after creating a protocol or runner.

Question: in a declared static world with uniform food, does enabling the existing bounded associative mechanism change feeding and restricted lifetime relative to its matched disabled controller, and does the organism actually encounter opportunities to retrieve and use its experience?

This is an exploratory first pilot with a prospective, fixed protocol. It is not a powered confirmatory test, a comparison of all memory configurations, or a search for a winning setting. The experiment can show benefit, no observed benefit, harm, or insufficient opportunity for the mechanism to operate.

1. Inspect and preserve the tested organism

Read the canonical v0.3 design, experience contract, scenario comparison plan, current experiment README, associative-memory implementation, controller, S0 resolver, and relevant tests.

Keep the production memory equation, quantization, ROM hierarchy, authority boundary, morphology, perception, movement, feeding semantics, and reset behavior fixed. Use the current default associative configuration: capacity 16, trace horizon 3, trace decay 0.5, learning rate 0.5, and retention maximum age 12, with the existing representation defaults. Confirm these values from code and record the complete configuration.

Memory remains limited to ranking visible compact candidates during approach. Avoid, persist, and explore remain ROM-controlled. There is no learned navigation, new sense, predictor, integrator, or real-encoder requirement in this experiment.

2. Build the smallest explicit S0 setting

Use one base arena and its reflection across the horizontal midline. The reflection balances lateral geometry; it is not a second independent ecology.

Start from this concrete configuration, in the inherited simulation units:

- Rectangular world: width 12, height 10.
- Two stationary food sites: centers (5.0, 3.5) and (6.0, 6.5).
- Both food sites: radius 0.4, energy yield 0.25, initially available, deterministic reappearance delay 8 under the existing resolver's exact delay convention.
- One stationary solid equilateral-triangle object: center (4.0, 5.0), circumradius 0.45, orientation 0 radians, using the existing geometry helper. It is an ordinary inert object, not another food class.
- Existing body, binocular sensing, food visual polygon construction, and metabolic decrement 1/256.
- Initial body energy 0.75; empty acquired memory and newborn ROM working state.
- Initial pose sampled independently for each case: x uniform over [1.8, 2.2], y uniform over [4.8, 5.2], and heading uniform over [-10, 10] degrees.

For reflected cases, reflect geometry and the sampled starting pose using y -> 10-y and heading -> -heading. Sample each case independently before applying its assigned reflection. Do not generate both a base case and its reflected twin from one random draw and then count them as independent cases.

Uniform food means equal offered energy, size, visual construction, and reappearance rules across all food sites. Realized absorbed energy may differ because of saturation. All objects remain stationary throughout a life, apart from declared food depletion and fixed-site reappearance.

The inert object provides an ordinary local investigation alternative. The controller receives neither its identity nor its non-food status. Geometry and collision differences remain part of this specific world condition; do not claim abstract food-category recognition from performance in it.

Before freezing, check geometric validity, body clearance, food reachability, and whether the sampled starting observations offer at least two compact candidates with distinct permitted approach actions and distinguishable association keys. These are structural opportunity checks, not performance optimization. Preserve all sampled starts rather than selecting those with favorable learned outcomes.

If this proposed geometry is structurally invalid or provides no such decision opportunity, make the smallest documented geometric correction before the evaluation run. Do not change the memory configuration or redesign the arena based on which arm survives longer. Record the original proposal and the reason for any correction.

3. Freeze the protocol and run manifest

Create a small experiment directory, preferably:

v0_3/experiments/exp_001_s0_memory_pilot/

Include a readable protocol, machine-readable configuration/manifest, execution entry point, and analysis entry point using the repository's conventions. Avoid a general experiment framework.

Fix the evaluation budget:

- 32 independently sampled initial cases.
- 16 base-arena cases and 16 reflected-arena cases, assigned by case-index parity.
- Two controller arms per case: enabled and disabled.
- 64 organism lifetimes total, each ending at terminal exhaustion or after 512 completed transitions.
- No early stopping based on a favorable result and no additional cases selected after inspecting outcomes.

Use root seed 20260914, with documented independent namespaces for initial-state generation, controller randomness, any smoke checks, and analysis. Use the existing reproducibility utilities where appropriate. Both arms of a case start from the same sampled physical configuration and identical controller RNG state. Do not include the arm name in the seed used to create that paired initial RNG state.

Record all concrete sampled poses, source geometry, controller seeds/states, parameters, case IDs, and arm labels before evaluation. The 32 cases must contain independent initial draws, not repetitions of a deterministic trajectory presented as new evidence.

At most two separate smoke-case pairs, capped at 32 transitions per lifetime, may verify execution and output plumbing. They use a disjoint seed namespace, are labeled as engineering smoke checks, and are excluded from evaluation. Do not use them to choose the better memory setting or a winning world.

Run the relevant engineering checks, then commit the protocol, final configuration, runner, and analysis definition before running the 64 evaluation lifetimes. Record that full pre-run commit SHA and protocol/configuration hashes in every result manifest. The later result commit has a different SHA; keep these roles distinct.

4. Execute natural lifetimes through the existing controller path

Use AssociativeController(enabled=True) and AssociativeController(enabled=False) through the same integrated S0 transition machinery. Every organism begins with empty acquired state and learns only from its own completed transitions.

No injected associations, synthetic rewards, forced tutorial actions, teleportation, within-life resets, transferred memory between organisms, or pretraining from observer data are allowed in evaluation. Use the prepared post-activation observation before selection and exactly one memory update after each completed physical transition.

Keep the enabled and disabled initial states independent in memory ownership. A diagnostic or paired arm must not mutate the other's body, working state, RNG, food availability, or memory.

The same food rules apply in both arms. Because reappearance is triggered by consumption, realized schedules can diverge after actions diverge; this is an endogenous consequence of the intervention, not a reason to force identical later food states.

Run locally without downloading model weights or launching cloud campaigns. Emit concise progress by completed case pair. Do not tune parameters, change the horizon, or add other memory variants while the pilot is running.

5. Define outcomes and analysis before evaluation

Primary outcome per lifetime:

T = min(index of the first terminal transition, 512), counting completed transitions from one.

A lifetime still alive at the horizon has T=512 and a separate horizon-survival flag. Do not call its eventual lifespan known. For each case calculate delta_T = T_enabled - T_disabled. The primary effect estimate is the mean of the 32 paired differences, reported in transitions.

Report a descriptive 95% paired bootstrap interval using 10,000 resamples, resampling whole case pairs within the base/reflected strata and retaining their planned weights. Fix and record the analysis RNG seed before evaluation. Report the individual paired differences as well. Do not treat transitions, repeated meals, or the two arms of a pair as independent samples. This small pilot does not establish equivalence from a null result.

Prespecified secondary outcomes:

- Horizon survival count and proportion, with paired win/tie/loss counts for T.
- First feeding occurrence and its time; never-fed cases remain explicit rather than being silently dropped or assigned an observed feeding time.
- Number of feeding transitions and number of individual food instances consumed, kept distinct for simultaneous contacts.
- Offered and absorbed food energy, metabolic accounting, and final reserve.
- Total food obtained and repeated feeding within each life. Do not interpret feeding while remaining near a respawn site as learned navigation.

Include all 32 planned pairs in the primary comparison, whether or not memory is retrieved. Do not filter analysis to survivors, learners, action-changing organisms, or favorable seeds. Report missing/failed cases and mark an incomplete run as incomplete rather than silently changing the denominator.

6. Measure the opportunity to use memory

Collect passive, observer-only diagnostics without adding inputs to the organism or changing RNG consumption, memory ages, queries, or updates.

For each life, distinguish:

- Acquired association updates and peak retained entries/trace occurrences.
- Approach decisions with multiple compact candidates.
- Decisions with distinct available approach actions and distinguishable candidate keys.
- Queries with a retained, unexpired association, including entries whose score is zero; a lookup hit is not the same as a nonzero score.
- Decisions where candidate scores differ.
- Changes in selected candidate versus the current ROM proposal.
- Actual issued-action differences versus observer.rom_action at that same decision. A selection_source label alone is insufficient evidence of a changed motor command.

The existing ROM proposal supplies the local neutral-action comparison on the enabled organism's current observation and working state. Do not mistake this diagnostic for an additional independent organism or a survival counterfactual.

Record enough to distinguish a choice supported by a learned positive outcome from a choice of an unknown zero-score alternative after the previous option acquired a negative score. The neutral initialization can encourage switching after metabolic loss; that must not be reported automatically as learned food recognition.

Aggregate diagnostics by lifetime/case. Report whether the acquisition-retention-retrieval-action chain occurs during natural S0 experience. A test fixture demonstrating action influence does not establish that this chain occurred in the pilot.

Keep logical retained storage and query/update counts separate from observer log size and execution wall time. No memory-to-body-energy conversion is introduced. Do not describe the primary effect as adjusted for a memory energy cost that was never charged.

7. Save auditable outputs and generate the report

Preserve the run manifest, pre-run source SHA, dependency/runtime information, configuration hashes, per-lifetime summaries, compact step traces, paired summaries, and analysis outputs. Use compressed traces if useful; do not save rendered frames or full ray arrays at every step when reconstruction from the recorded source/configuration is sufficient.

Observer records may include global pose and source IDs for auditing. Keep them outside controller and memory inputs. Do not modify production behavior merely to obtain diagnostics.

Create an English Markdown report and two reproducible figures:

- Paired restricted lifetimes, showing all 32 cases and the direction of each difference.
- Fraction of organisms alive over the common 512-transition horizon for both arms, with correct terminal and horizon handling.

The report must state the protocol and run IDs, actual completed sample counts, primary and secondary results, uncertainty, memory-use diagnostics, resource accounting, and any deviations or failures. Clearly separate observation from interpretation.

Interpret a result only for this mechanism, configuration, initial-state distribution, and S0 setting. If retrieval or meaningful decision opportunities are scarce, report the bottleneck; do not conclude that memory in general is useless. If performance improves, report the observed benefit without claiming food preferences, navigation, biological equivalence, or broad confirmation of V03-H1–H4.

Keep an unfavorable or null result. Do not run another configuration in the same task to obtain a positive headline.

8. Verification, publication, and stopping point

Add focused runner/analysis checks for pairing, independent resets, terminal/horizon accounting, denominators, complete case coverage, and reproducible summaries. Use hand-checkable synthetic records to validate aggregation; do not assert a desired scientific outcome in tests.

Run the v0.3 suite before evaluation and verify the final result artifacts against the frozen manifest afterward. Reproduce one predeclared case pair (case 000) from its initial seeds and compare deterministic scientific records, excluding wall-clock metadata. This is a reproducibility check, not another independent sample.

Never mix outputs from different code/configuration versions or overwrite a failed attempt silently. If a real implementation defect requires correction, preserve the invalid attempt, document the correction, freeze the revised source/configuration, and rerun the full declared comparison consistently.

Update the relevant experiment, results, and v0.3 README files to reflect that a first pilot was actually run. Preserve provisional hypotheses and all historical results. Include this task document in version control.

Review the diff, validate modified local Markdown links, run git diff --check, and push main normally using small commits. Resolve divergence without overwriting others' work.

Deliver the experiment/report paths, exact commands, frozen pre-run SHA, final result commit SHA, actual counts, primary effect and interval, memory-use findings, limitations, test/reproducibility results, and push status. If execution is blocked by an actual environment/access failure, report the exact blocker and completed work without fabricating results.

Stop after this one pilot and its report. Do not start S1–S3, calorie/abundance sweeps, another memory family, a memory retuning search, or a second scientific experiment.
